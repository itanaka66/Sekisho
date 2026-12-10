"""Application settings loaded from environment variables."""

from pydantic import Field
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Required: set HONMARU_DATABASE_URL (e.g. in .env or the environment).
    database_url: str = Field(...)
    debug: bool = False

    # Qdrant
    qdrant_url: str = "http://localhost:6333"

    # Embedding provider: "openai" or "ollama"
    embedding_provider: str = "ollama"

    # OpenAI (used when embedding_provider="openai")
    openai_api_key: str = ""
    openai_embedding_model: str = "text-embedding-3-small"

    # Ollama (used when embedding_provider="ollama")
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "nomic-embed-text"

    # Vector dimensions must match the chosen model.
    # nomic-embed-text (ollama default): 768  |  text-embedding-3-small: 1536
    embedding_dimensions: int = 768

    model_config = {"env_prefix": "HONMARU_", "env_file": ".env", "extra": "ignore"}


settings = Settings()
