"""Application settings loaded from environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Required: set HONMARU_DATABASE_URL (e.g. in .env or the environment).
    database_url: str = Field(...)
    debug: bool = False

    model_config = {"env_prefix": "HONMARU_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
