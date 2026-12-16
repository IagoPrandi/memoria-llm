import json

import pytest

from llm_memory.claude_code.transcript import Chunk, TranscriptError, Turn, chunks, read_turns
from llm_memory.evaluation.dataset import full_session_text

# Os 27 tipos de linha medidos na M10.1 (achado 4); só `user` e `assistant` carregam fala.
METADATA_TYPES = [
    "session-owner", "api-request-route", "queue-operation", "attachment", "file-history-snapshot",
    "atis-latch", "api-request-shape", "api-request-blob", "api-request", "last-prompt", "ai-title",
    "tools-used", "cost-state", "mode", "system", "derived-from", "data-flow-records",
    "custom-title", "agent-name", "bridge-session", "file-history-delta", "relocated",
    "data-flow-incomplete", "history-suppression", "pr-link",
]  # fmt: skip

TS = "2026-12-11T15:54:13.212Z"


def row(kind, content, **extra):
    return {
        "type": kind,
        "timestamp": TS,
        "isSidechain": False,
        "message": {"role": kind, "content": content},
        **extra,
    }


def write(tmp_path, rows):
    path = tmp_path / "sessao.jsonl"
    path.write_text(
        "\n".join(r if isinstance(r, str) else json.dumps(r, ensure_ascii=False) for r in rows)
        + "\n",
        encoding="utf-8",
    )
    return path


def texts(path):
    return [(t.line, t.role, t.text) for t in read_turns(path)]


def test_ignora_os_tipos_de_linha_de_metadados(tmp_path):
    rows = [{"type": kind, "timestamp": TS, "content": "ruído"} for kind in METADATA_TYPES]
    rows.insert(5, row("user", "olá"))
    assert texts(write(tmp_path, rows)) == [(6, "user", "olá")]


def test_retira_saida_de_ferramenta_e_raciocinio(tmp_path):
    rows = [
        row(
            "user",
            [
                {"type": "text", "text": "pergunta"},
                {"type": "image", "source": {}},
                {"type": "document"},
            ],
        ),
        row(
            "assistant",
            [
                {"type": "thinking", "thinking": "segredo"},
                {"type": "redacted_thinking", "data": "x"},
                {"type": "text", "text": "resposta"},
                {"type": "tool_use", "id": "1", "name": "Bash", "input": {}},
                {"type": "server_tool_use", "id": "2"},
                {"type": "web_search_tool_result", "content": []},
            ],
        ),  # fmt: skip
        row("user", [{"type": "tool_result", "tool_use_id": "1", "content": "saída"}]),
    ]
    assert texts(write(tmp_path, rows)) == [(1, "user", "pergunta"), (2, "assistant", "resposta")]


def test_ignora_meta_e_subagente(tmp_path):
    rows = [
        row("user", "meta", isMeta=True),
        row("assistant", [{"type": "text", "text": "do subagente"}], isSidechain=True),
        row("user", "fala"),
    ]
    assert texts(write(tmp_path, rows)) == [(3, "user", "fala")]


@pytest.mark.parametrize(
    "tag",
    [
        "system-reminder", "task-notification", "ide_opened_file", "ide_selection",
        "scheduled-task",
        "command-name", "command-message", "command-args", "local-command-stdout",
        "local-command-stderr", "local-command-caveat",
    ],
)  # fmt: skip
def test_retira_marca_injetada_com_o_conteudo(tmp_path, tag):
    rows = [row("user", f"antes <{tag} attr='1'>conteúdo\ninjetado</{tag}> depois")]
    assert texts(write(tmp_path, rows)) == [(1, "user", "antes  depois")]


def test_pasted_content_perde_a_marca_e_mantem_o_texto(tmp_path):
    rows = [row("user", "veja <pasted_content>texto colado</pasted_content>")]
    assert texts(write(tmp_path, rows)) == [(1, "user", "veja texto colado")]


def test_chunk_e_create_pr_command_ficam(tmp_path):
    rows = [row("user", "<chunk>a</chunk> <create-pr-command>b</create-pr-command>")]
    assert texts(write(tmp_path, rows)) == [
        (1, "user", "<chunk>a</chunk> <create-pr-command>b</create-pr-command>")
    ]


def test_omite_turno_que_fica_vazio(tmp_path):
    rows = [
        row("user", "<system-reminder>só isso</system-reminder>"),
        row("assistant", [{"type": "tool_use", "id": "1", "name": "X", "input": {}}]),
        row("user", [{"type": "text", "text": "fica"}, {"type": "text", "text": "junto"}]),
    ]
    assert texts(write(tmp_path, rows)) == [(3, "user", "fica\njunto")]


@pytest.mark.parametrize("kind", ["user", "assistant"])
def test_bloco_desconhecido_e_erro_com_tipo_e_linha(tmp_path, kind):
    rows = [
        row("user", "ok"),
        row(kind, [{"type": "text", "text": "SEGREDO"}, {"type": "hologram"}]),
    ]
    with pytest.raises(TranscriptError, match=r"line 2.*'hologram'.*" + kind) as erro:
        read_turns(write(tmp_path, rows))
    assert "SEGREDO" not in str(erro.value)


def test_bloco_de_assistente_nao_vale_para_usuario(tmp_path):
    with pytest.raises(TranscriptError, match="'thinking'"):
        read_turns(write(tmp_path, [row("user", [{"type": "thinking", "thinking": "x"}])]))


def test_json_invalido_e_erro_com_a_linha(tmp_path):
    with pytest.raises(TranscriptError, match="line 2: invalid JSON") as erro:
        read_turns(write(tmp_path, [row("user", "ok"), "{conteúdo secreto"]))
    assert "secreto" not in str(erro.value)


@pytest.mark.parametrize(
    "bad",
    [
        '["lista"]',
        '{"type": "user", "message": "texto"}',
        '{"type": "user", "message": {"content": 3}}',
        '{"type": "user", "message": {"content": [{"type": "text"}]}}',
    ],
)
def test_linha_de_fala_malformada_e_erro(tmp_path, bad):
    with pytest.raises(TranscriptError, match="line 1"):
        read_turns(write(tmp_path, [bad]))


def test_trecho_a_partir_da_linha_devolve_so_turnos_novos(tmp_path):
    rows = [
        row("user", "um"),
        row("assistant", [{"type": "text", "text": "dois"}]),
        row("user", "três"),
    ]
    turns = read_turns(write(tmp_path, rows))
    [chunk] = chunks(turns, after_line=2)
    assert chunk == Chunk("User: três", last_line=3, occurred_at=TS)
    assert chunks(turns, after_line=3) == []


def test_formato_igual_ao_full_sessions(tmp_path):
    rows = [row("user", "pergunta"), row("assistant", [{"type": "text", "text": "resposta"}])]
    [chunk] = chunks(read_turns(write(tmp_path, rows)))
    expected = full_session_text(
        [{"role": "user", "content": "pergunta"}, {"role": "assistant", "content": "resposta"}]
    )
    assert chunk.text == expected


def test_occurred_at_e_o_timestamp_do_primeiro_turno_do_trecho():
    turns = [
        Turn(1, "user", "t1", "aaaa"),
        Turn(2, "assistant", "t2", "bbbb"),
        Turn(3, "user", "t3", "cccc"),
    ]
    assert [c.occurred_at for c in chunks(turns, after_line=1)] == ["t2"]


def test_corte_acima_do_limite_na_fronteira_de_turno():
    turns = [Turn(n, "user", f"t{n}", "x" * 20) for n in range(1, 6)]  # cada peça: 26 caracteres
    result = chunks(turns, max_chars=60)  # cabem 2 peças (54); a terceira passaria de 60
    assert [(c.last_line, c.occurred_at) for c in result] == [(2, "t1"), (4, "t3"), (5, "t5")]
    assert all(len(c.text) <= 60 for c in result)
    assert "\n\n".join(c.text for c in result).count("User: ") == 5


def test_turno_no_limite_exato_cabe():
    [chunk] = chunks([Turn(1, "user", "t", "x" * 54)], max_chars=60)
    assert len(chunk.text) == 60


def test_turno_unico_acima_do_limite_e_erro():
    with pytest.raises(TranscriptError, match="line 7: a single turn exceeds 10"):
        chunks([Turn(7, "user", "t", "x" * 20)], max_chars=10)


def test_linha_em_branco_nao_e_erro_e_conta_na_numeracao(tmp_path):
    assert texts(write(tmp_path, [row("user", "um"), "", row("user", "dois")])) == [
        (1, "user", "um"),
        (3, "user", "dois"),
    ]
