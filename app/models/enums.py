import enum


class SubscriptionStatus(str, enum.Enum):
    inactive = "inactive"
    trial = "trial"
    active = "active"
    expired = "expired"


class ServerStatus(str, enum.Enum):
    active = "active"
    disabled = "disabled"


class EventType(str, enum.Enum):
    payment_success = "payment_success"
    subscription_expired = "subscription_expired"
    config_issued = "config_issued"
    trial_issued = "trial_issued"
