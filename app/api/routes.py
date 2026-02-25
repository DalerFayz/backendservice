from datetime import datetime, timedelta
import json

from fastapi import APIRouter, Depends, HTTPException, Request, status, Header
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.db.session import get_db
from app.models import User, PaymentEvent, NetworkClientConfig, EventOutbox
from app.models.enums import SubscriptionStatus
from app.schemas.user import UserCreate, UserOut
from app.schemas.billing import WebhookPayload
from app.schemas.config import ConfigOut
from app.services.subscription import grant_trial, extend_subscription, expire_subscription
from app.services.provisioning import revoke_user
from app.utils.auth import admin_auth
from app.utils.webhook import verify_signature

router = APIRouter()


@router.post("/users", response_model=UserOut)
@limiter.limit("60/minute")
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_id == payload.telegram_id).first()
    if user:
        return user

    user = User(telegram_id=payload.telegram_id)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


@router.post("/subscription/trial", dependencies=[Depends(admin_auth)])
@limiter.limit("30/minute")
def subscription_trial(telegram_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    try:
        grant_trial(db, user)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return {"status": "ok", "access_until": user.access_until}


@router.post("/subscription/extend", dependencies=[Depends(admin_auth)])
@limiter.limit("60/minute")
def subscription_extend(telegram_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    extend_subscription(db, user)
    return {"status": "ok", "access_until": user.access_until}


@router.post("/subscription/cancel", dependencies=[Depends(admin_auth)])
@limiter.limit("30/minute")
def subscription_cancel(telegram_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    expire_subscription(db, user)
    revoke_user(db, user)
    return {"status": "ok"}


@router.post("/billing/webhook")
@limiter.limit("120/minute")
async def billing_webhook(
    request: Request,
    db: Session = Depends(get_db),
    x_signature: str | None = Header(default=None),
):
    body = await request.body()
    verify_signature(body, x_signature)

    payload = WebhookPayload.model_validate_json(body)

    existing = db.query(PaymentEvent).filter(PaymentEvent.provider_event_id == payload.event_id).first()
    if existing:
        return {"status": "ok", "idempotent": True}

    payment = PaymentEvent(
        provider=payload.provider,
        provider_event_id=payload.event_id,
        telegram_id=payload.telegram_id,
        amount=payload.amount,
        currency=payload.currency,
        raw_payload=body.decode("utf-8"),
    )
    db.add(payment)
    db.commit()

    user = db.query(User).filter(User.telegram_id == payload.telegram_id).first()
    if not user:
        user = User(telegram_id=payload.telegram_id)
        db.add(user)
        db.commit()
        db.refresh(user)

    extend_subscription(db, user)

    return {"status": "ok"}


@router.get("/config", response_model=ConfigOut)
@limiter.limit("60/minute")
def get_config(telegram_id: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.telegram_id == telegram_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    config = db.query(NetworkClientConfig).filter(NetworkClientConfig.user_id == user.id).first()
    if not config:
        raise HTTPException(status_code=404, detail="Config not found")

    return ConfigOut(config_data=config.config_data)


@router.get("/events/pull", dependencies=[Depends(admin_auth)])
@limiter.limit("120/minute")
def pull_events(limit: int = 100, db: Session = Depends(get_db)):
    items = (
        db.query(EventOutbox)
        .filter(EventOutbox.delivered == False)  # noqa: E712
        .order_by(EventOutbox.id.asc())
        .limit(limit)
        .all()
    )

    result = []
    for item in items:
        result.append({
            "id": item.id,
            "event_type": item.event_type,
            "telegram_id": item.telegram_id,
            "payload": item.payload,
            "created_at": item.created_at,
        })
        item.delivered = True
        db.add(item)
    db.commit()

    return {"events": result}


@router.get("/admin/stats", dependencies=[Depends(admin_auth)])
@limiter.limit("30/minute")
def admin_stats(db: Session = Depends(get_db)):
    total_users = db.query(User).count()
    active_subs = db.query(User).filter(User.subscription_status.in_([
        SubscriptionStatus.active,
        SubscriptionStatus.trial,
    ])).count()

    today = datetime.utcnow().date()
    tomorrow = today + timedelta(days=1)
    month_start = today.replace(day=1)

    new_users_day = db.query(User).filter(User.registered_at >= today, User.registered_at < tomorrow).count()
    payments_day = db.query(PaymentEvent).filter(PaymentEvent.created_at >= today, PaymentEvent.created_at < tomorrow).count()
    payments_month = db.query(PaymentEvent).filter(PaymentEvent.created_at >= month_start).count()

    revenue_month = 0
    for p in db.query(PaymentEvent).filter(PaymentEvent.created_at >= month_start).all():
        revenue_month += float(p.amount)

    soon = datetime.utcnow() + timedelta(days=3)
    expiring = db.query(User).filter(User.access_until != None, User.access_until <= soon).count()  # noqa: E711

    return {
        "total_users": total_users,
        "active_subscriptions": active_subs,
        "new_users_day": new_users_day,
        "payments_day": payments_day,
        "payments_month": payments_month,
        "revenue_month": revenue_month,
        "expiring_3_days": expiring,
    }
