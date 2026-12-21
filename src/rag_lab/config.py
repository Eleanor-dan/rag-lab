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

    ask_model: str = Field(default="glm-5.3")
    ask_temperature: float = Field(default=0.0, ge=0, le=2)
    max_tokens: int = Field(default=1024, ge=64)
    max_context_chars: int = Field(default=6000, ge=500)
    per_chunk_chars: int = Field(default=800, ge=200)
    corpus_root: str = Field(default="docs/corpus")
    top_k: int = Field(default=5, ge=1, le=50)
    min_score: float = Field(default=0.30, ge=0.0, le=1.0)

    rerank_provider: str = Field(default="heuristic")   # heuristic | http
    rerank_url: str = Field(default="")
    rerank_api_key: str = Field(default="")
    rerank_model: str = Field(default="")
    rerank_timeout: float = Field(default=3.0, ge=0.5, le=30)
    min_rerank_score: float = Field(default=0.0)

    rewrite_enabled: bool = Field(default=False)


