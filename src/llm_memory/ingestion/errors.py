"""Erro da `ingestion` (PRD E2, §4 princípio 5)."""


class IngestionError(ValueError):
    """Entrada recusada antes de qualquer chamada ao LLM ou gravação.

    A mensagem traz só regras, contagens e posições; nunca o texto do `event`, de um `title` ou
    de um `excerpt`.
    """


class NoValidMemoryError(IngestionError):
    """O LLM terminou, mas nenhuma `memory` passou na conferência: nada foi gravado (D-E2-1).

    A CLI mapeia este erro no código de saída 4 (PRD E2, §5.5). Traz só contagens; `calls` é o
    número de chamadas ao LLM da extração, para quem precisa contar o uso mesmo sem gravação.
    """

    def __init__(
        self,
        discarded: int,
        reasons: tuple[str, ...],
        calls: int,
        input_tokens: int,
        output_tokens: int,
    ):
        detail = f"; {discarded} discarded: {', '.join(reasons)}" if discarded else ""
        super().__init__(f"no valid memory was extracted; nothing was saved{detail}")
        self.discarded = discarded
        self.reasons = reasons
        self.calls = calls
        self.input_tokens = input_tokens
        self.output_tokens = output_tokens
