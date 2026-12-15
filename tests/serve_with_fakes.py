"""Processo do teste `slow` do `serve` (PRD E4, M4.4.2): `llm-memory serve` real, em stdio, com
`FakeClient` no lugar da API. Não é um teste (o `pytest` só coleta `test_*.py`) nem gancho de
produção: chama `llm_memory.cli.main` com a fábrica e a raiz que o próprio `main` já aceita.

Uso: `python serve_with_fakes.py <pasta sem .env>`. Os roteiros são os de `ingest_event` do 1.º
`event` (Rio) e do 2.º (Santos, que supera o `head` do 1.º), na ordem em que o servidor cria os
clientes: extração e `consolidation` de cada chamada.
"""

import sys
from pathlib import Path

from llm_memory import cli
from llm_memory.llm import FakeClient


def extraction(title: str, excerpt: str) -> FakeClient:
    return FakeClient(
        [{"memories": [{"title": title, "description": title, "excerpts": [excerpt]}]}]
    )


SCRIPTED = iter(
    [
        extraction("Ana lives in Rio.", "Ana mora no Rio"),
        FakeClient([]),  # o 1.º `event` não tem com o que se ligar: nasce raiz sem chamar o LLM
        extraction("Ana lives in Santos.", "Ana mora em Santos"),
        FakeClient(
            [
                {"links": [{"memory": "2", "related": ["1"]}]},
                {"decisions": [{"memory": "2", "outcome": "supersede", "target": "1"}]},
            ]
        ),
    ]
)

if __name__ == "__main__":
    sys.exit(
        cli.main(
            ["serve"], client_factory=lambda model: next(SCRIPTED), repo_root=Path(sys.argv[1])
        )
    )
