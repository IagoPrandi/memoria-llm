"""Cliente de *embeddings* (PRD E11, M11.2.3): lotes, novas tentativas, validação de dimensão e de
quantidade, cache por hash. Servidor HTTP local falso: sem rede real e sem chave real."""

import hashlib
import importlib
import json
import socket
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import numpy as np
import pytest

from llm_memory.evaluation import embeddings
from llm_memory.evaluation.embeddings import DIM, FULL_DIM, Embedder, EmbeddingError

KEY = "sk-or-test-SECRET-key-1234"
REAL_CONNECT = socket.socket.connect  # antes de qualquer fixture bloquear a rede
REAL_CREATE_CONNECTION = socket.create_connection


@pytest.fixture(autouse=True)
def _loopback_only(monkeypatch, _network_blocked):
    """Reabre só o *loopback* (o servidor falso); qualquer outro destino continua bloqueado."""

    def check(address):
        if address[0] != "127.0.0.1":
            raise RuntimeError(f"network access is blocked in tests: {address[0]}")

    def connect(self, address):
        check(address)
        return REAL_CONNECT(self, address)

    def create_connection(address, *args, **kwargs):
        check(address)
        return REAL_CREATE_CONNECTION(address, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket, "create_connection", create_connection)


def fake_vector(text, size=FULL_DIM):
    seed = int.from_bytes(hashlib.sha256(text.encode()).digest()[:8], "big")
    return np.random.default_rng(seed).normal(size=size).astype(np.float32)


def expected(text):
    cut = fake_vector(text)[:DIM]
    return cut / np.linalg.norm(cut)


def ok_body(texts, *, size=FULL_DIM, tokens=None, cost=0.0001):
    usage = {"prompt_tokens": len(texts) * 10 if tokens is None else tokens, "total_tokens": 1}
    if cost is not None:
        usage["cost"] = cost
    data = [{"index": i, "embedding": fake_vector(t, size).tolist()} for i, t in enumerate(texts)]
    return {"object": "list", "model": "m", "data": data, "usage": usage}


class FakeApi:
    """Servidor local: cada pedido consome um passo do roteiro, ou, com o roteiro vazio, recebe
    a resposta correta. Passo: `int` = erro HTTP com esse código; `bytes` ou `dict` = 200 com esse
    corpo; `None` = fecha a conexão sem responder."""

    def __init__(self):
        self.script = deque()
        self.requests = []
        self.delay = 0.0  # segundos que cada pedido demora, para os pedidos se sobreporem
        self.active = self.peak = 0  # pedidos em andamento agora e o máximo visto
        self._lock = threading.Lock()
        handler = self._handler()
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}/api/v1/embeddings"
        self._thread = threading.Thread(
            target=self._server.serve_forever, kwargs={"poll_interval": 0.01}, daemon=True
        )

    def _handler(self):
        api = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_POST(self):
                length = int(self.headers["Content-Length"])
                body = json.loads(self.rfile.read(length))
                api.requests.append({"headers": dict(self.headers), "body": body})
                with api._lock:
                    api.active += 1
                    api.peak = max(api.peak, api.active)
                time.sleep(api.delay)
                with api._lock:
                    api.active -= 1
                step = api.script.popleft() if api.script else ok_body(body["input"])
                if step is None:
                    self.connection.close()
                    return
                if isinstance(step, int):
                    self.send_response(step)
                    self.send_header("Content-Length", "0")
                    self.end_headers()
                    return
                payload = step if isinstance(step, bytes) else json.dumps(step).encode()
                self.send_response(200)
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

        return Handler

    def __enter__(self):
        self._thread.start()
        return self

    def __exit__(self, *exc):
        self._server.shutdown()
        self._server.server_close()
        self._thread.join()


@pytest.fixture
def api():
    with FakeApi() as server:
        yield server


@pytest.fixture
def sleeps():
    return []


@pytest.fixture
def embedder(api, tmp_path, sleeps):
    return Embedder(KEY, tmp_path / "rag_cache", url=api.url, sleep=sleeps.append)


def test_importing_embeddings_without_numpy_says_to_install_the_rag_extra(monkeypatch):
    monkeypatch.delitem(sys.modules, "llm_memory.evaluation.embeddings")
    monkeypatch.setitem(sys.modules, "numpy", None)
    with pytest.raises(ImportError, match=r"optional extra.*llm-memory\[rag\]") as info:
        importlib.import_module("llm_memory.evaluation.embeddings")
    assert isinstance(info.value.__cause__, ImportError)


def test_vectors_are_cut_to_2000_dimensions_renormalized_and_measured(api, embedder):
    result = embedder.embed(["first text", "second text"])
    assert result.vectors.shape == (2, DIM) and result.vectors.dtype == np.float32
    assert np.allclose(np.linalg.norm(result.vectors, axis=1), 1.0, atol=1e-6)
    assert np.allclose(result.vectors[0], expected("first text"), atol=1e-6)
    assert np.allclose(result.vectors[1], expected("second text"), atol=1e-6)
    assert (result.api_vectors, result.cached_vectors, result.api_requests) == (2, 0, 1)
    assert result.prompt_tokens == 20 and result.cost_usd == pytest.approx(0.0001)
    assert result.api_seconds > 0
    request = api.requests[0]
    assert request["body"] == {
        "model": "qwen/qwen3-embedding-8b",
        "input": ["first text", "second text"],
        "encoding_format": "float",
    }
    assert request["headers"]["Authorization"] == f"Bearer {KEY}"


def test_texts_go_in_batches_of_64_and_tokens_and_costs_add_up(api, embedder):
    texts = [f"text {n}" for n in range(130)]
    result = embedder.embed(texts)
    assert [len(r["body"]["input"]) for r in api.requests] == [64, 64, 2]
    assert result.api_requests == 3 and result.prompt_tokens == 1300
    assert result.cost_usd == pytest.approx(0.0003)
    assert np.allclose(result.vectors[129], expected("text 129"), atol=1e-6)


def test_a_cost_the_api_does_not_report_stays_unknown(api, embedder):
    api.script.append(ok_body(["a"], cost=None))
    assert embedder.embed(["a"]).cost_usd is None


def test_the_second_call_reads_the_cache_and_repeated_texts_are_requested_once(api, embedder):
    first = embedder.embed(["a", "b", "a"])
    assert (first.api_vectors, first.vectors.shape) == (2, (3, DIM))
    assert api.requests[0]["body"]["input"] == ["a", "b"]
    second = embedder.embed(["b", "a", "c"])
    assert (second.cached_vectors, second.api_vectors) == (2, 1)
    assert api.requests[1]["body"]["input"] == ["c"]
    third = embedder.embed(["a", "b", "c"])
    assert (third.cached_vectors, third.api_vectors, third.api_requests) == (3, 0, 0)
    assert third.api_seconds == 0 and third.prompt_tokens == 0 and len(api.requests) == 2
    assert np.array_equal(third.vectors[0], first.vectors[0])


def test_embedding_nothing_makes_no_request(api, embedder):
    result = embedder.embed([])
    assert result.vectors.shape == (0, DIM) and not api.requests


def test_the_cache_key_includes_the_model(api, embedder, tmp_path):
    embedder.embed(["same text"])
    other = Embedder(KEY, tmp_path / "rag_cache", model="other/model", url=api.url)
    result = other.embed(["same text"])
    assert (result.cached_vectors, result.api_vectors) == (0, 1)
    assert api.requests[1]["body"]["model"] == "other/model"
    assert len(list((tmp_path / "rag_cache").glob("*.npy"))) == 2


def test_a_corrupted_cache_entry_is_an_error_and_is_not_recomputed(api, embedder, tmp_path):
    embedder.embed(["a"])
    (entry,) = (tmp_path / "rag_cache").glob("*.npy")
    entry.write_bytes(b"not a numpy file")
    with pytest.raises(EmbeddingError, match=f"cache entry {entry.stem} is unreadable"):
        embedder.embed(["a"])
    assert len(api.requests) == 1  # nada recomputado em silêncio


def test_a_cache_entry_with_the_wrong_dimension_is_an_error(api, embedder, tmp_path):
    embedder.embed(["a"])
    (entry,) = (tmp_path / "rag_cache").glob("*.npy")
    with entry.open("wb") as handle:
        np.save(handle, np.ones(DIM + 1, np.float32))
    with pytest.raises(EmbeddingError, match="not a finite float32 vector of 2000 dimensions"):
        embedder.embed(["a"])
    assert len(api.requests) == 1


def test_a_crash_while_writing_the_cache_leaves_no_corrupted_entry(
    api, embedder, tmp_path, monkeypatch
):
    def crash(handle, *args, **kwargs):
        handle.write(b"half of the vect")
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(embeddings.np, "save", crash)
        with pytest.raises(OSError, match="disk full"):
            embedder.embed(["a"])
    assert not list((tmp_path / "rag_cache").glob("*.npy"))
    assert embedder.embed(["a"]).api_vectors == 1  # o resto do temporário é ignorado


def test_the_api_key_is_neither_in_the_repr_nor_in_the_cache(api, embedder, tmp_path):
    embedder.embed(["a", "b"])
    assert KEY not in repr(embedder)
    for entry in (tmp_path / "rag_cache").iterdir():
        assert KEY.encode() not in entry.read_bytes() and KEY not in entry.name


def test_an_empty_key_is_refused(tmp_path):
    with pytest.raises(EmbeddingError, match="OPENROUTER_API_KEY is empty"):
        Embedder("", tmp_path)


@pytest.mark.parametrize("options", [{"max_attempts": 0}, {"batch_size": 0}, {"concurrency": 0}])
def test_a_client_that_could_never_make_a_request_is_refused(tmp_path, options):
    with pytest.raises(EmbeddingError, match="must be at least 1"):
        Embedder(KEY, tmp_path, **options)


@pytest.mark.parametrize("failure", [503, 429, None])
def test_transient_failures_are_retried_with_a_growing_wait(api, embedder, sleeps, failure):
    api.script.extend([failure, 500])
    result = embedder.embed(["a"])
    assert len(api.requests) == 3 and result.api_requests == 1
    assert sleeps == [2, 4]
    assert np.allclose(result.vectors[0], expected("a"), atol=1e-6)


def test_the_retries_are_limited_and_the_failure_is_explicit_without_the_key(api, embedder, sleeps):
    api.script.extend([500] * 10)
    with pytest.raises(EmbeddingError, match=r"failed after 5 attempts \(last: HTTP 500\)") as info:
        embedder.embed(["a"])
    assert len(api.requests) == 5 and sleeps == [2, 4, 8, 16]
    assert KEY not in str(info.value) and "texts 0.." in str(info.value)


def test_an_error_that_is_not_transient_is_not_retried(api, embedder, sleeps):
    api.script.append(401)
    with pytest.raises(EmbeddingError, match="failed: HTTP 401") as info:
        embedder.embed(["secret passage"])
    assert len(api.requests) == 1 and not sleeps
    assert KEY not in str(info.value) and "secret passage" not in str(info.value)


def test_a_connection_that_keeps_failing_ends_in_an_explicit_error(api, tmp_path, sleeps):
    api.script.extend([None, None])
    flaky = Embedder(KEY, tmp_path, url=api.url, max_attempts=2, sleep=sleeps.append)
    with pytest.raises(EmbeddingError, match=r"after 2 attempts \(last: \w+\)") as info:
        flaky.embed(["a"])
    assert len(api.requests) == 2 and sleeps == [2] and KEY not in str(info.value)


def test_a_response_with_a_different_number_of_vectors_is_an_error(api, embedder):
    body = ok_body(["a", "b"])
    body["data"].pop()
    api.script.append(body)
    with pytest.raises(EmbeddingError, match="has 1 vectors for 2 texts"):
        embedder.embed(["a", "b"])
    assert len(api.requests) == 1


@pytest.mark.parametrize("size", [DIM, FULL_DIM - 1, FULL_DIM + 1])
def test_a_vector_that_does_not_have_4096_dimensions_is_an_error_and_is_not_cached(
    api, embedder, tmp_path, size
):
    api.script.append(ok_body(["a"], size=size))
    with pytest.raises(EmbeddingError, match=f"vector 0 has {size} dimensions, not 4096"):
        embedder.embed(["a"])
    assert not (tmp_path / "rag_cache").exists()


def test_the_vectors_come_back_in_the_order_of_their_index_even_if_the_api_shuffles_them(
    api, embedder
):
    body = ok_body(["a", "b"])
    body["data"].reverse()
    api.script.append(body)
    result = embedder.embed(["a", "b"])
    assert np.allclose(result.vectors[0], expected("a"), atol=1e-6)
    assert np.allclose(result.vectors[1], expected("b"), atol=1e-6)


def _bad_indexes():
    body = ok_body(["a", "b"])
    body["data"][1]["index"] = 5
    return body


def _bad_tokens():
    body = ok_body(["a"])
    body["usage"]["prompt_tokens"] = "ten"
    return body


def _bad_cost():
    body = ok_body(["a"])
    body["usage"]["cost"] = "free"
    return body


def _zero_vector():
    body = ok_body(["a"])
    body["data"][0]["embedding"] = [0.0] * FULL_DIM
    return body


def _text_value():
    body = ok_body(["a"])
    body["data"][0]["embedding"][3] = "x"
    return body


def _not_a_list():
    body = ok_body(["a"])
    body["data"][0]["embedding"] = "abc"
    return body


@pytest.mark.parametrize(
    ("step", "texts", "message"),
    [
        (b"<html>not json</html>", ["a"], "outside the expected format"),
        ({"data": []}, ["a"], "outside the expected format"),
        ({"data": [{"index": 0}], "usage": {"prompt_tokens": 1}}, ["a"], "expected format"),
        (_bad_indexes(), ["a", "b"], r"indexes that are not 0\.\.1"),
        (_bad_tokens(), ["a"], "no integer prompt_tokens"),
        (_bad_cost(), ["a"], "cost that is not a number"),
        (_zero_vector(), ["a"], "cannot be normalized"),
        (_text_value(), ["a"], "non-numeric value"),
        (_not_a_list(), ["a"], "vector 0 has str dimensions"),
    ],
)
def test_a_response_outside_the_format_is_an_error(api, embedder, step, texts, message):
    api.script.append(step)
    with pytest.raises(EmbeddingError, match=message) as info:
        embedder.embed(texts)
    assert len(api.requests) == 1 and KEY not in str(info.value)


def test_no_more_than_two_requests_are_in_flight_by_default_and_the_order_is_kept(
    api, tmp_path, sleeps
):
    api.delay = 0.15
    texts = [f"text {n}" for n in range(12)]
    embedder = Embedder(KEY, tmp_path / "rag_cache", url=api.url, batch_size=2, sleep=sleeps.append)

    result = embedder.embed(texts)

    assert embedder.concurrency == 2  # padrão (achado 21: com 5 a API devolveu 429)
    assert result.api_requests == 6 and len(api.requests) == 6
    assert api.peak == 2  # sobrepõe, mas nunca passa de 2
    assert result.api_seconds < 6 * api.delay  # tempo de parede: os pedidos correram em paralelo
    for text, vector in zip(texts, result.vectors, strict=True):
        assert np.allclose(vector, expected(text), atol=1e-6)
    assert len(list((tmp_path / "rag_cache").iterdir())) == 12  # todo lote gravou o cache


def test_the_concurrency_is_a_parameter_and_one_means_one_request_at_a_time(api, tmp_path):
    api.delay = 0.05
    embedder = Embedder(KEY, tmp_path / "rag_cache", url=api.url, batch_size=1, concurrency=1)

    embedder.embed(["a", "b", "c"])

    assert api.peak == 1 and len(api.requests) == 3
