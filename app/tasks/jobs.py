from datetime import datetime

import httpx

from app.db.session import SessionLocal
from app.models import User, NetworkServer
from app.models.enums import SubscriptionStatus, ServerStatus
from app.services.subscription import expire_subscription
from app.services.provisioning import revoke_user
from app.tasks.celery_app import celery_app


@celery_app.task(name="app.tasks.jobs.check_expired_subscriptions")
def check_expired_subscriptions():
    db = SessionLocal()
    try:
        now = datetime.utcnow()
        users = (
            db.query(User)
            .filter(
                User.access_until != None,  # noqa: E711
                User.access_until < now,
                User.subscription_status.in_([
                    SubscriptionStatus.active,
                    SubscriptionStatus.trial,
                ]),
            )
            .all()
        )

        for user in users:
            expire_subscription(db, user)
            revoke_user(db, user)
    finally:
        db.close()


@celery_app.task(name="app.tasks.jobs.check_servers")
def check_servers():
    db = SessionLocal()
    try:
        servers = db.query(NetworkServer).all()
        for server in servers:
            if server.status == ServerStatus.disabled:
                continue
            base = f"http://{server.address}:{server.api_port}"
            ok = True
            try:
                with httpx.Client(timeout=5) as client:
                    client.get(base)
            except Exception:
                ok = False

            server.last_checked_at = datetime.utcnow()
            server.last_check_ok = ok
            db.add(server)
        db.commit()
    finally:
        db.close()
