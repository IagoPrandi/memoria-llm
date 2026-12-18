"""Preços por milhão de *tokens* (PRD E5a, §5.7, D-E5a-9; achado 9).

O custo vem dos *tokens* que a API devolve em cada resposta. Modelo fora da tabela é erro: nenhum
preço é inventado.
"""

# US$ por milhão de *tokens* (entrada, saída); preços de 13/12/2026 (achado 9 do PRD da E5a).
PRICES_PER_MILLION: dict[str, tuple[float, float]] = {
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-haiku-5-5": (0.10, 0.50),
    # *Embeddings* da condição `rag` (PRD E11, achado 16): só há preço de entrada.
    "qwen/qwen3-embedding-8b": (0.0100, 0.0),
}


class PricingError(ValueError):
    """Modelo sem preço na tabela."""


def cost_usd(model: str, input_tokens: int, output_tokens: int) -> float:
    """Custo em US$ dos *tokens* no `model`; `PricingError` se ele não está na tabela."""
    if model not in PRICES_PER_MILLION:
        known = ", ".join(sorted(PRICES_PER_MILLION))
        raise PricingError(f"no price for model {model!r}; known models: {known}")
    input_price, output_price = PRICES_PER_MILLION[model]
    return (input_tokens * input_price + output_tokens * output_price) / 1_000_000
