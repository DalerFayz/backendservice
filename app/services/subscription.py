from __future__ import annotations

from datetime import datetime, timedelta

from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import User, EventOutbox
from app.models.enums import SubscriptionStatus, EventType
import json

from app.services.provisioning import provision_user


def _now() -> datetime:
    return datetime.utcnow()


def grant_trial(db: Session, user: User) -> None:
    if user.trial_used:
        raise ValueError("Trial already used")

    user.trial_used = True
    user.subscription_status = SubscriptionStatus.trial
    user.access_until = _now() + timedelta(days=settings.trial_days)
    db.add(user)
    db.commit()
    db.refresh(user)

    provision_user(db, user)

    _add_event(db, user.telegram_id, EventType.config_issued, {})
    _add_event(db, user.telegram_id, EventType.trial_issued, {"access_until": user.access_until.isoformat()})


def extend_subscription(db: Session, user: User) -> None:
    base = user.access_until if user.access_until and user.access_until > _now() else _now()
    user.access_until = base + timedelta(days=settings.subscription_days)
    user.subscription_status = SubscriptionStatus.active
    db.add(user)
    db.commit()
    db.refresh(user)

    provision_user(db, user)

    _add_event(db, user.telegram_id, EventType.config_issued, {})
    _add_event(db, user.telegram_id, EventType.payment_success, {"access_until": user.access_until.isoformat()})


def expire_subscription(db: Session, user: User) -> None:
    user.subscription_status = SubscriptionStatus.expired
    user.access_until = None
    db.add(user)
    db.commit()
    db.refresh(user)

    _add_event(db, user.telegram_id, EventType.subscription_expired, {})


def _add_event(db: Session, telegram_id: str, event_type: EventType, payload: dict) -> None:
    outbox = EventOutbox(
        event_type=event_type,
        telegram_id=telegram_id,
        payload=json.dumps(payload, ensure_ascii=False),
    )
    db.add(outbox)
    db.commit()
