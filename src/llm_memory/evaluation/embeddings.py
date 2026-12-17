"""Cliente de *embeddings* da condição `rag` (PRD E11, §5.2 passo 4, §5.6; D-E11-7).

Fala com a API compatível com a da OpenAI do OpenRouter só com a biblioteca padrão. Os vetores de
4.096 dimensões do `qwen3-embedding-8b` são cortados nas 2.000 primeiras e renormalizados
(Matryoshka, `cut` do notebook), e guardados em disco, um arquivo por hash do modelo e do texto.

Sem *fallback*: falha da API depois das novas tentativas, resposta fora do formato, quantidade ou
dimensão errada e cache corrompido interrompem com `EmbeddingError`. A chave só vai no cabeçalho
`Authorization`: não aparece em mensagem, `repr` nem cache. Mensagens citam só posições, chaves e
contagens, nunca o texto embutido.
"""

import hashlib
import http.client
import json
import math
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable, Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

try:
    import numpy as np
except ImportError as exc:
    raise ImportError(
        "the 'rag' condition needs the optional extra: install it with `uv sync --extra rag` "
        f"(or `pip install 'llm-memory[rag]'`); missing module: {exc.name}"
    ) from exc

MODEL = "qwen/qwen3-embedding-8b"
URL = "https://openrouter.ai/api/v1/embeddings"
BATCH_SIZE = 64  # textos por pedido (achado 16)
FULL_DIM = 4096  # o que o modelo devolve
DIM = 2000  # primeiras dimensões que ficam (Matryoshka)
CONCURRENCY = 2  # pedidos simultâneos (achado 21: com 5 a API devolveu 429; com 2 completou)
MAX_ATTEMPTS = 5  # pedidos por lote, contando o primeiro
MAX_WAIT_SECONDS = 60
TIMEOUT_SECONDS = 300
RETRY_STATUS = frozenset({429, 500, 502, 503, 504})


class EmbeddingError(RuntimeError):
    """Falha de *embeddings*: API, resposta fora do formato, dimensão ou cache; sem o texto nem a
    chave na mensagem."""


@dataclass(frozen=True)
class Embeddings:
    """Vetores (um por texto, na ordem) e as medições da chamada (PRD E11, §5.5).

    `cached_vectors` e `api_vectors` contam textos distintos: o que veio do cache e o que veio da
    API. `api_seconds` é só o tempo de parede dos pedidos à API (com pedidos simultâneos, do
    primeiro envio ao último retorno), para o cache não contaminar a latência; `cost_usd` é `None`
    quando a API não informa o custo."""

    vectors: np.ndarray
    cached_vectors: int
    api_vectors: int
    api_requests: int
    api_seconds: float
    prompt_tokens: int
    cost_usd: float | None


@dataclass
class Embedder:
    """Cliente com lotes, novas tentativas e cache em disco. `url` e `sleep` são injetáveis.
    `concurrency` é o máximo de pedidos simultâneos (padrão 2, achado 21)."""

    api_key: str = field(repr=False)
    cache_dir: Path
    model: str = MODEL
    url: str = URL
    batch_size: int = BATCH_SIZE
    max_attempts: int = MAX_ATTEMPTS
    concurrency: int = CONCURRENCY
    sleep: Callable[[float], None] = time.sleep

    def __post_init__(self) -> None:
        if not self.api_key:
            raise EmbeddingError("OPENROUTER_API_KEY is empty")
        if self.max_attempts < 1 or self.batch_size < 1 or self.concurrency < 1:
            raise EmbeddingError("max_attempts, batch_size and concurrency must be at least 1")
        self.cache_dir = Path(self.cache_dir)

    def embed(self, texts: Sequence[str]) -> Embeddings:
        """Vetores de `texts` (n × 2.000, float32, unitários), do cache ou da API."""
        keys = [self._key(text) for text in texts]
        found: dict[str, np.ndarray] = {}
        missing: dict[str, str] = {}  # chave -> texto, sem repetição
        for key, text in zip(keys, texts, strict=True):
            if key in found or key in missing:
                continue
            cached = self._read_cache(key)
            if cached is None:
                missing[key] = text
            else:
                found[key] = cached
        cached_vectors = len(found)
        pending = list(missing.items())
        batches = [
            (start, pending[start : start + self.batch_size])
            for start in range(0, len(pending), self.batch_size)
        ]
        api_seconds = 0.0
        prompt_tokens = 0
        cost: float | None = None
        if batches:
            began = time.monotonic()
            # Cada lote grava o próprio cache ao terminar: se um falha, os outros não se perdem.
            with ThreadPoolExecutor(max_workers=self.concurrency) as pool:
                futures = [pool.submit(self._embed_batch, start, batch) for start, batch in batches]
                try:
                    done = [future.result() for future in futures]
                except BaseException:
                    for future in futures:
                        future.cancel()
                    raise
            api_seconds = time.monotonic() - began
            for (_, batch), (vectors, tokens, batch_cost) in zip(batches, done, strict=True):
                prompt_tokens += tokens
                if batch_cost is not None:
                    cost = (cost or 0.0) + batch_cost
                for (key, _), vector in zip(batch, vectors, strict=True):
                    found[key] = vector
        matrix = np.stack([found[key] for key in keys]) if keys else np.empty((0, DIM), np.float32)
        return Embeddings(
            vectors=matrix,
            cached_vectors=cached_vectors,
            api_vectors=len(missing),
            api_requests=len(batches),
            api_seconds=api_seconds,
            prompt_tokens=prompt_tokens,
            cost_usd=cost,
        )

    def _embed_batch(
        self, offset: int, batch: list[tuple[str, str]]
    ) -> tuple[list[np.ndarray], int, float | None]:
        vectors, tokens, cost = self._request([text for _, text in batch], offset)
        for (key, _), vector in zip(batch, vectors, strict=True):
            self._write_cache(key, vector)
        return vectors, tokens, cost

    def _key(self, text: str) -> str:
        return hashlib.sha256(f"{self.model}\0{text}".encode()).hexdigest()

    def _path(self, key: str) -> Path:
        return self.cache_dir / f"{key}.npy"

    def _read_cache(self, key: str) -> np.ndarray | None:
        path = self._path(key)
        if not path.exists():
            return None
        try:
            vector = np.load(path, allow_pickle=False)
        except (OSError, ValueError, EOFError) as exc:
            raise EmbeddingError(
                f"cache entry {key} is unreadable: delete it to recompute"
            ) from exc
        if vector.shape != (DIM,) or vector.dtype != np.float32 or not np.isfinite(vector).all():
            raise EmbeddingError(
                f"cache entry {key} is not a finite float32 vector of {DIM} dimensions: "
                "delete it to recompute"
            )
        return vector

    def _write_cache(self, key: str, vector: np.ndarray) -> None:
        """Grava num temporário e renomeia: uma queda no meio não deixa arquivo corrompido."""
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        path = self._path(key)
        temporary = path.with_name(path.name + ".tmp")
        with temporary.open("wb") as handle:
            np.save(handle, vector, allow_pickle=False)
        os.replace(temporary, path)

    def _request(self, texts: list[str], offset: int) -> tuple[list[np.ndarray], int, float | None]:
        """Um lote: com novas tentativas para erro transitório (429, 5xx, falha de conexão)."""
        body = json.dumps(
            {"model": self.model, "input": texts, "encoding_format": "float"}
        ).encode()
        request = urllib.request.Request(
            self.url,
            data=body,
            method="POST",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
        )
        for attempt in range(1, self.max_attempts + 1):
            try:
                with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:
                    payload = response.read()
            except urllib.error.HTTPError as exc:
                exc.close()
                if exc.code not in RETRY_STATUS:
                    raise EmbeddingError(
                        f"embeddings request for texts {offset}.. failed: HTTP {exc.code}"
                    ) from exc
                reason = f"HTTP {exc.code}"
            except (OSError, http.client.HTTPException) as exc:
                reason = type(exc).__name__
            else:
                return self._parse(payload, len(texts), offset)
            if attempt == self.max_attempts:
                raise EmbeddingError(
                    f"embeddings request for texts {offset}.. failed after {attempt} attempts "
                    f"(last: {reason})"
                )
            self.sleep(min(MAX_WAIT_SECONDS, 2**attempt))
        raise AssertionError("unreachable")  # pragma: no cover

    def _parse(
        self, payload: bytes, count: int, offset: int
    ) -> tuple[list[np.ndarray], int, float | None]:
        where = f"embeddings response for texts {offset}.."
        try:
            document = json.loads(payload)
            items = document["data"]
            usage = document["usage"]
            prompt_tokens = usage["prompt_tokens"]
            cost = usage.get("cost")
            order = [item["index"] for item in items]
            raw = {item["index"]: item["embedding"] for item in items}
        except (ValueError, KeyError, TypeError, AttributeError) as exc:
            raise EmbeddingError(f"{where} is outside the expected format") from exc
        if len(items) != count:
            raise EmbeddingError(f"{where} has {len(items)} vectors for {count} texts")
        if sorted(order) != list(range(count)):
            raise EmbeddingError(f"{where} has indexes that are not 0..{count - 1}")
        if not isinstance(prompt_tokens, int) or isinstance(prompt_tokens, bool):
            raise EmbeddingError(f"{where} has no integer prompt_tokens")
        if cost is not None and (not isinstance(cost, int | float) or isinstance(cost, bool)):
            raise EmbeddingError(f"{where} has a cost that is not a number")
        vectors = []
        for index in range(count):
            vectors.append(self._cut(raw[index], where, index))
        return vectors, prompt_tokens, None if cost is None else float(cost)

    @staticmethod
    def _cut(values: object, where: str, index: int) -> np.ndarray:
        """Valida os 4.096 valores, corta nas 2.000 primeiras e renormaliza (Matryoshka)."""
        if not isinstance(values, list) or len(values) != FULL_DIM:
            size = len(values) if isinstance(values, list) else type(values).__name__
            raise EmbeddingError(f"{where}: vector {index} has {size} dimensions, not {FULL_DIM}")
        try:
            vector = np.asarray(values, dtype=np.float32)
        except (ValueError, TypeError) as exc:
            raise EmbeddingError(f"{where}: vector {index} has a non-numeric value") from exc
        cut = vector[:DIM]
        norm = float(np.linalg.norm(cut))
        if not math.isfinite(norm) or norm == 0.0:
            raise EmbeddingError(f"{where}: vector {index} cannot be normalized")
        return (cut / norm).astype(np.float32)
