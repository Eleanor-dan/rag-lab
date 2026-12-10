from __future__ import annotations

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file = ".env",
        env_file_encoding = "utf-8",
        env_prefix = "RAG_",
        extra = "ignore",
    )

    database_url: str = Field(default="postgresql://rag:rag@localhost:5433/rag")

    api_key: str = Field(default="")
    base_url: str = Field(default="https://api.openai.com/v1")
    embed_model: str = Field(default="text-embedding-3-small")
    embed_dim: int = Field(default=1024, ge=8, le=8192)
    embed_batch: int = Field(default=32, ge=1, le=256)

    chunk_size: int = Field(default=400, ge=50, le=4000)
    chunk_overlap: int = Field(default=60, ge=0)
    parent_size: int = Field(default=1200, ge=100)