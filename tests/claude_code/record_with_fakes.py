"""Processo auxiliar do teste `slow` da trava (PRD E10, M10.3): `llm-memory claude-code record`
real, com `FakeClient` no lugar da API e uma extração lenta, para que dois processos se
sobreponham dentro da trava. Não é um teste (o `pytest` só coleta `test_*.py`).

Uso: `python record_with_fakes.py <pasta sem .env> <transcrição>`; `LLM_MEMORY_HOME` vem do
ambiente. Cada processo tem o roteiro de uma extração; a 2.ª gravação, se a trava falhar, grava
um `event` duplicado.
"""

import sys
import time
from pathlib import Path

from transcripts import REPLY

from llm_memory import cli
from llm_memory.llm import FakeClient

DELAY_SECONDS = 3


class SlowClient:
    def __init__(self, inner):
        self.inner = inner

    def complete_json(self, **kwargs):
        time.sleep(DELAY_SECONDS)
        return self.inner.complete_json(**kwargs)


if __name__ == "__main__":
    clients = iter([SlowClient(FakeClient([REPLY])), FakeClient([])])
    sys.exit(
        cli.main(
            ["claude-code", "record", sys.argv[2], "--event", "session-end"],
            client_factory=lambda model: next(clients),
            repo_root=Path(sys.argv[1]),
        )
    )
