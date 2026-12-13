"""Erro da `ingestion` (PRD E2, §4 princípio 5)."""


class IngestionError(ValueError):
    """Entrada recusada antes de qualquer chamada ao LLM ou gravação.

    A mensagem traz só regras, contagens e posições; nunca o texto do `event`, de um `title` ou
    de um `excerpt`.
    """
