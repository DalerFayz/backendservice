from pydantic import BaseModel


class WebhookPayload(BaseModel):
    provider: str
    event_id: str
    telegram_id: str
    amount: float
    currency: str
