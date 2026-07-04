from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    database_url: str = "postgresql+asyncpg://clikroute:clikroute_dev_password@localhost:5437/clikroute"
    alembic_database_url: str = "postgresql+psycopg2://clikroute:clikroute_dev_password@localhost:5437/clikroute"
    redis_url: str = "redis://localhost:6380/0"

    jwt_secret: str = "change-me-to-a-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 480

    webhook_default_secret: str = "change-me-webhook-secret"

    billing_increment_default: str = "60/6"
    grace_seconds_default: int = 0

    admin_email: str = "admin@clikroute.dev"
    admin_password: str = "change-me-admin-password"


settings = Settings()
