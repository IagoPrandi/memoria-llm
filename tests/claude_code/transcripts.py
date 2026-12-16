"""Construtores de transcrições sintéticas do Claude Code, compartilhados pelos testes."""

import json
from pathlib import Path

TS = "2026-12-11T15:54:13.212Z"


def row(kind, content, **extra):
    return {
        "type": kind,
        "timestamp": TS,
        "isSidechain": False,
        "message": {"role": kind, "content": content},
        **extra,
    }


def write_rows(path: Path, rows) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False) for r in rows)
        + "\n",
        encoding="utf-8",
    )
    return path


# Fala-marcador: o teste confere que ela nunca chega ao registro da integração.
PHRASE = "Ana decidiu se mudar para Santos"
REPLY = {
    "memories": [
        {
            "title": "Ana moved to Santos.",
            "description": "Ana moved to Santos.",
            "excerpts": [PHRASE],
        }
    ]
}


def conversation(path: Path, texts) -> Path:
    """Usuário e assistente se alternam; um minuto separa as falas."""
    rows = [
        row("user" if i % 2 == 0 else "assistant", text, timestamp=f"2026-12-11T10:{i:02d}:00.000Z")
        for i, text in enumerate(texts)
    ]
    return write_rows(path, rows)
