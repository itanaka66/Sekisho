"""Application settings loaded from environment variables."""

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = (
        "postgresql+asyncpg://honmaru:honmaru@localhost:5432/honmaru"
    )
    debug: bool = False

    model_config = {"env_prefix": "HONMARU_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
