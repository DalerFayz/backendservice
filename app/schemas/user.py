from datetime import datetime
from pydantic import BaseModel


class UserCreate(BaseModel):
    telegram_id: str


class UserOut(BaseModel):
    telegram_id: str
    registered_at: datetime
    subscription_status: str
    access_until: datetime | None
    trial_used: bool
    server_id: int | None

    class Config:
        from_attributes = True
