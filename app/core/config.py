from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    app_name: str = "network-backend"
    api_v1_prefix: str = ""
    admin_token: str = "change-me"

    database_url: str = "postgresql+psycopg2://postgres:postgres@db:5432/app"
    redis_url: str = "redis://redis:6379/0"

    trial_days: int = 3
    subscription_days: int = 30

    webhook_secret: str = "change-me"

    rate_limit_per_minute: int = 120

    celery_broker_url: str = "redis://redis:6379/1"
    celery_result_backend: str = "redis://redis:6379/2"

    network_provision_retries: int = 3
    network_mock: bool = True


settings = Settings()
