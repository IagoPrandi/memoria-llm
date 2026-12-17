"""Fixture compartilhada: a rede bloqueada (PRD E2, §5.10, RNF-02)."""

import socket

import pytest


class NetworkBlockedError(RuntimeError):
    """Um teste tentou abrir uma conexão de rede."""


@pytest.fixture
def block_network(monkeypatch):
    def refuse(*args, **kwargs):
        raise NetworkBlockedError("network access is blocked in tests")

    monkeypatch.setattr(socket.socket, "connect", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)


@pytest.fixture
def fake_embedder():
    """Classe do cliente de *embeddings* falso da `rag` (PRD E11, M11.3): vetores determinísticos
    pelo hash do texto, sem rede. Uma lista por medida, uma posição por chamada a `embed`."""
    import hashlib

    import numpy as np

    from llm_memory.evaluation.embeddings import Embeddings

    class FakeEmbedder:
        model = "qwen/qwen3-embedding-8b"

        def __init__(
            self,
            *,
            prompt_tokens=(100_000,),
            api_seconds=(0.4,),
            cached=(0,),
            api_cost=None,
            concurrency=2,
            error=None,
            on_embed=lambda: None,
        ):
            self.prompt_tokens, self.api_seconds, self.cached = prompt_tokens, api_seconds, cached
            self.api_cost, self.concurrency, self.error = api_cost, concurrency, error
            self.on_embed = on_embed
            self.calls: list[list[str]] = []

        def embed(self, texts):
            self.calls.append(list(texts))
            if self.error is not None:
                raise self.error
            self.on_embed()
            at = len(self.calls) - 1
            vectors = []
            for text in texts:
                seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")
                vector = np.random.default_rng(seed).normal(size=16).astype(np.float32)
                vectors.append(vector / np.linalg.norm(vector))
            distinct = len(set(texts))
            cached = min(self.cached[min(at, len(self.cached) - 1)], distinct)
            return Embeddings(
                vectors=np.stack(vectors),
                cached_vectors=cached,
                api_vectors=distinct - cached,
                api_requests=1 if distinct > cached else 0,
                api_seconds=self.api_seconds[min(at, len(self.api_seconds) - 1)],
                prompt_tokens=self.prompt_tokens[min(at, len(self.prompt_tokens) - 1)],
                cost_usd=self.api_cost,
            )

    return FakeEmbedder
