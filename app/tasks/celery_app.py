from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "backend",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend,
    include=["app.tasks.jobs"],
)

celery_app.conf.beat_schedule = {
    "check-expired": {
        "task": "app.tasks.jobs.check_expired_subscriptions",
        "schedule": 300.0,
    },
    "check-servers": {
        "task": "app.tasks.jobs.check_servers",
        "schedule": 600.0,
    },
}
