from __future__ import annotations
import hashlib
import math
from openai import OpenAI
from typing import Protocol

from .config import Settings

class Embedder(Protocol):
    dim: int

    def embed_batch(self, texts: list[str]) -> list[list[float]]: ...

class FakeEmbedder:

    def __init__(self, dim: int = 64):
        self.dim = dim

    def _one(self, text: str) -> list[float]:
        digest = hashlib.sha256(text.encode("utf-8")).digest()
        raw = [digest[i % len(digest)] / 127.5 - 1.0 for i in range(self.dim)]
        norm = math.sqrt(sum(value * value for value in raw)) or 1.0
        return [value / norm for value in raw]

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self._one(text) for text in texts]

class OpenAIEmbedder:
    def __init__(self, settings: Settings, client = None) -> None:
        self.dim = settings.embed_dim
        self.model = settings.embed_model
        self._client = client or OpenAI(
            api_key = settings.api_key,
            base_url = settings.base_url
        )

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        response = self._client.embeddings.create(model = self.model, input = texts, dimensions=self.dim)
        vectors = [item.embedding for item in response.data]
        for vector in vectors:
            if len(vector) != self.dim:
                raise ValueError(
                    f"embedding dimension mismatch: got {len(vector)}, expected {self.dim}. "
                    "改 RAG_EMBED_DIM 后必须重建表并重灌数据。"
                )
        return vectors