# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 13/12/2026 — E4: M4.5 aprovada; Definition of Done assinada

**Branch:** `e4/leitura-mcp`. Commit `docs(e4)` de aprovação; merge e tag a seguir.

**Documentos abertos antes da tarefa:** entrada “M4.5 — entregue”; §2.4, M4.5 e §8 do PRD da E4.

O responsável: “aprovado, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M4.5 | Aprovada pelo responsável; revisão do orquestrador: suíte inteira com `slow` 927 aprovados em 60,3 s, cobertura 100%; `ruff` limpo |
| Correção do orquestrador | Achado 18: as 2 recusas eram da regra 4 da `consolidation`, não da trava do servidor (texto corrigido no PRD) |
| Definition of Done | Assinada; itens marcados com evidência, salvo “merge e tag”, marcado no encerramento |
| Custo da E4 | ≤ US$ 0,0103 (limite superior) de US$ 0,25 (D-E4-2) |

---

## 13/12/2026 — E4: M4.5 (ensaio real e encerramento) — entregue

**Branch:** `e4/leitura-mcp`. Sem commit: aguarda aprovação da M4.5 e assinatura da DoD.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, a seção M4.5 e a §8 do `docs/PRDs/PRD-E4-leitura-mcp.md`, `tests/test_cli_serve.py`, `mcp_server.py`, o `proto_cli.py` do rascunho.

**Custo real: ≤ US$ 0,0103 (limite superior) de US$ 0,25 (D-E4-2).** 2 extrações × US$ 0,00045 + 2 chamadas de `consolidation` × US$ 0,0047, contadas pelas 4 requisições HTTP e pela tabela `decisions`. O resultado do `ingest_event` não traz *tokens*; o painel de uso do responsável pode conferir o valor.

**Implementação:** subagente Sonnet (esforço medium). Nenhuma alteração em código, testes, configuração, `pyproject.toml` ou `uv.lock`.

| Submilestone | Entregue |
|---|---|
| M4.5.1 | `m4_5/ensaio.py`: `serve` por `stdio_client`, 2 `ingest_event`, `list_heads`, `open_memory` do `head` e da `previous`, `open_event` |
| M4.5.2 | Custo somado (≤ US$ 0,0103); `check` código 0, *no problems found*, na pasta `dados_1` |
| M4.5.3 | Suíte inteira em 3.13 e 3.12; busca da credencial; PRD da E4 atualizado (achados 16 a 20); PRD mãe pendente |

### Evidências (critérios da M4.5)

| Critério | Evidência |
|---|---|
| Histórico lido pelo cliente MCP | `open_memory` 3 tem `previous` 1; `open_memory` 1 é `depths` com *Marina lives in Curitiba.* (`saida_1_memory_head_3.json`, `saida_1_memory_previous.json`) |
| Gasto dentro de D-E4-2 | ≤ US$ 0,0103 de US$ 0,25; 1 rodada de 3 |
| Suíte verde em 3.13 e 3.12 | 927 aprovados nos dois; 55,4 s e 65,9 s; cobertura 100%; `ruff check` e `ruff format --check` limpos |
| Credencial | 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, rascunho do ensaio e `git log --all -p` (`credencial.py`) |
| Checklist da §8 | Notas de evidência escritas; assinatura pendente |

### Decisões de implementação e desvios

- Rodada 1: *handshake* 3,9 s; `ingest_event` 1,74 s (`new_root` 2) e 5,31 s (`supersede` 1, `merge` 1, `pending` 2, duas recusas da regra 4); leituras ≈ 0 s.
- Desvio do script: o 1.º script abriu o último `memory_id` do 2.º `event` (6, fundido na 2; `open_memory` recusou com o motivo). O histórico existia (`head` 3 com `previous` 1). O script passou a percorrer os `head`s, e a leitura foi refeita sobre a mesma pasta, sem nova chamada à API (modo `ler`). `memory_ids` não indica o `head` novo (achado 18).
- As 2 memórias `pending` do 2.º `event` ficaram para uma nova consolidação; `check` não as trata como problema.

### Pendente

- Aprovação da M4.5 e assinatura da DoD pelo responsável.
- Merge `--no-ff`, tag e PRD mãe (incluindo D17 com o limite medido) pelo orquestrador e pelo responsável.

## 13/12/2026 — E4: M4.4 (`serve` na CLI) — entregue e aprovada por critérios

**Branch:** `e4/leitura-mcp`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `docs/PRDs/PRD-E4-leitura-mcp.md` (§5.2, §5.6 e a M4.4), `cli.py` (docstring, `COMMANDS`, `build_parser`, `main`, `run_ingest`, `run_consolidate`), `mcp_server.py`, `tests/test_cli.py`, `tests/test_cli_consolidate.py`, `tests/test_cli_ingest.py`, `tests/test_mcp_server.py`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M4.4.1 | `run_serve` em `cli.py`: configuração (inválida → 1 em `stderr`), `.env` (ilegível → 1), sem credencial inicia, `build_server(...).run("stdio")`, código 0; `COMMANDS["serve"]` e ajuda com o registro no Claude Code (`epilog`); docstring do módulo atualizada |
| M4.4.2 | `tests/serve_with_fakes.py` (processo do teste: `cli.main(["serve"], client_factory=..., repo_root=...)` com `FakeClient` roteirizados) e o teste `slow` em `tests/test_cli_serve.py` |
| Testes | `tests/test_cli_serve.py` (5 rápidos + 1 `slow`); `tests/test_cli.py` e `tests/test_cli_eval.py`: removidos os testes do esqueleto “not implemented” (de `serve`) e os que só existiam por ele |

### Evidências (critérios da M4.4)

| Critério | Teste e resultado |
|---|---|
| Configuração inválida → 1 em `stderr`, sem iniciar | `test_serve_with_an_invalid_config_exits_1_on_stderr_without_starting`, `test_serve_with_an_unreadable_dotenv_exits_1_without_its_content`: passam |
| Sem credencial inicia; `ingest_event` devolve o erro de credencial | `test_serve_without_a_credential_starts_and_ingest_event_returns_the_credential_error`: passa (`AnthropicClient` real, sem chave, rede bloqueada) |
| `slow` passa; nada além do protocolo em `stdout` | `test_serve_over_real_stdio_records_an_event_and_reads_the_history`: passa; o `stdio_client` registra “Failed to parse JSONRPC message” se uma linha de `stdout` não for JSON-RPC, e o teste exige zero registros de erro (`caplog`) e `stderr` do processo vazio |
| `ruff` limpos; suíte rápida; cobertura ≥ 90% | ver Suíte |

- **Suíte:** lint e formatação limpos; 916 passaram, 11 desmarcados, 47 s; cobertura total 100%; `cli.py` 100%; `slow` de `tests/test_cli_serve.py`: 1 passou, 4,9 s.

### Decisões de implementação e desvios

- `EXIT_NOT_IMPLEMENTED` virou `EXIT_NO_COMMAND` (2): só o caminho sem subcomando o usa; a mensagem “not implemented (E3–E4)” foi removida.
- Sem gancho de produção para o `FakeClient`: o subprocesso do `slow` é um script de teste que chama `cli.main` com a fábrica e a raiz que ele já aceita; `serve` real só roda nesse teste.
- Os testes rápidos trocam `MCPServer.run` por `monkeypatch` para não abrir o stdio; o servidor capturado é testado em memória com `Client(server)`.
- `test_cli.py`: o teste de `sys.argv` passou a usar `check`; `serve` foi excluído de `test_subcommand_does_not_create_the_data_folder` (abriria o stdio).
- A fixture `_loopback_allowed` foi copiada para `test_cli_serve.py` (sem alterar `conftest.py`).

### Conferência do orquestrador (aprovação por critérios)

| Condição | Conferido |
|---|---|
| Elegível | M4.4 é intermediária |
| Escopo | `cli.py`, `tests/test_cli.py`, `tests/test_cli_eval.py` (só testes do esqueleto “not implemented” removidos; `python -m` e UTF-8 seguem testados com `check`), `tests/test_cli_serve.py`, `tests/serve_with_fakes.py`, PRD e WORKLOG; `mcp_server.py`, dependências e esquema intocados |
| Suíte | `ruff check` e `ruff format --check` limpos; 916 aprovados, 11 desmarcados, 47,5 s; cobertura 100%; `slow` de `tests/test_cli_serve.py`: 1 aprovado em 9,6 s |
| Mutações | Não exigidas (CLI, ajuda e integração; nenhuma regra nova de integridade) |
| Integração | Diff de `cli.py` lido contra a §5.6: `.env` ilegível → 1; sem credencial inicia; `run("stdio")` sem consolidar (D-E4-5); nada em `stdout`; `EXIT_NOT_IMPLEMENTED` virou `EXIT_NO_COMMAND` (2, só sem subcomando) |
| Nada a decidir | Nenhum desvio; nenhum custo real |
| Documentos | `verificar_prd.py` sem FALHA; `verificar_portao.py --milestone M4.4`: OK |

Esforço do subagente: medium (especificação fechada na §5.6).

---

## 13/12/2026 — E4: M4.3 (Servidor MCP) — entregue e aprovada por critérios

**Branch:** `e4/leitura-mcp`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `docs/PRDs/PRD-E4-leitura-mcp.md` (§5.2, §5.5, §5.7 a §5.9 e a M4.3), `read/reader.py`, `cli.py` (`run_ingest`, `run_consolidate`), `consolidation/run.py`, `ingestion/ingest.py`, `storage/db.py`, `storage/store.py`, `llm.py`, `config.py`, testes de partida da CLI.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M4.3.1 | `mcp>=2.3,<3` em `pyproject.toml`; `uv.lock` atualizado (mcp 2.3.0) |
| M4.3.2 | `mcp_server.py`: `build_server(config, client_factory)`; `list_heads`, `open_memory` e `open_event` com resultados tipados (`TypedDict` de `read/reader.py`), `Store` em `mode=ro` aberto e fechado por chamada; banco ausente: `ToolError` que manda registrar um `event` primeiro |
| M4.3.3 | `ingest_event`: `prepare_event` → `ingest` → `consolidate_pending(linked_by="ingestion")` sob `threading.Lock`; resultado `IngestView` tipado; erros esperados viram `ToolError` com a mensagem original |
| Testes | `tests/test_mcp_server.py` (19 testes) |

### Evidências (critérios da M4.3)

| Critério | Teste e resultado |
|---|---|
| Quatro ferramentas, erros e recusa como resultado | `test_the_server_lists_the_four_tools_*`, `test_the_three_read_tools_*`, `test_ingest_event_*`, `test_each_expected_error_*` (6 casos), `test_a_storage_error_*`, `test_a_consolidation_refusal_*`, `test_a_consolidation_llm_error_*`: passam |
| Concorrência e leitura sem escrita | `test_two_simultaneous_ingest_events_never_duplicate_a_decision_nor_fail` (cerca de 0,7 s; sem a trava falha), `test_reading_never_changes_the_database_file`: passam |
| Mutações | 7/7 mortas |
| Qualidade | lint e formatação limpos; 917 passaram, 10 desmarcados, 46 s; cobertura 100% |

- **Mutações:** 7/7 mortas (`<rascunho>/e4/mutacoes_m4_3.json`, saída em `<rascunho>/e4/mutacoes_m4_3.txt`): trava, `mode=ro`, erro esperado como exceção comum, erro sem a mensagem original, recusa da `consolidation` como erro, leitura criando o banco ausente, `pending`.
- **Suíte:** lint e formatação limpos; 917 passaram, 10 desmarcados, 46 s; cobertura total 100%; `mcp_server.py` 100%.

### Decisões de implementação e desvios

- A fábrica de clientes roda a cada `ingest_event`, dentro da trava, na ordem extração e `consolidation`; o `_count_pending` da CLI foi repetido em `mcp_server.py` (uma linha) para não importar a CLI e não mexer nela.
- `tests/conftest.py` não mudou: no Windows o laço do `asyncio` liga dois `socket`s em `127.0.0.1`, e a fixture `block_network` recusa até isso. `test_mcp_server.py` tem uma fixture local que libera só o *loopback*; a rede de fora segue bloqueada e `test_the_network_is_blocked` continua valendo.
- `ConfigError` está no mapeamento (§5.5), mas nada no caminho do servidor o levanta hoje: o teste o provoca com uma fábrica que o lança.

### Conferência do orquestrador (aprovação por critérios)

| Condição | Conferido |
|---|---|
| Elegível | M4.3 é intermediária |
| Escopo | `git diff --stat`: `pyproject.toml` (só `mcp>=2.3,<3`, D-E4-1), `uv.lock`, `mcp_server.py`, `tests/test_mcp_server.py`, PRD e WORKLOG; `tests/conftest.py` difere só no fim de linha (CRLF no disco) e fica fora do commit |
| Suíte | `ruff check` e `ruff format --check` limpos; 917 aprovados, 10 desmarcados, 46,4 s; cobertura 100% |
| Mutações | 7/7 mortas, relatado pelo subagente (`<rascunho>/e4/mutacoes_m4_3.txt`) |
| Integração | Diff de `mcp_server.py` lido contra a §5.5: conexão por chamada, `mode=ro` sem criar banco, trava no `ingest_event`, erros esperados como `ToolError`, recusa da `consolidation` como resultado, nada em `stdout` |
| Nada a decidir | Refinos sem mudar regra: fixture local que libera só o *loopback* nos testes do servidor (o laço do `asyncio` no Windows precisa dele); `ConfigError` mantido no mapeamento da §5.5; nenhum custo real |
| Documentos | `verificar_prd.py` sem FALHA; `verificar_portao.py --milestone M4.3`: OK |

Esforço do subagente: high (concorrência: trava e conexão por *thread*).

---

## 13/12/2026 — E4: M4.2 (Leitura e siblings) — entregue e aprovada por critérios

**Branch:** `e4/leitura-mcp`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `docs/PRDs/PRD-E4-leitura-mcp.md` (§5.1, §5.3, §5.4, §5.7 e a M4.2), `storage/db.py`, `storage/store.py`, testes de partida da `consolidation`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M4.2.1 | `Database.readable_siblings` e `Store.readable_siblings`: `heads` e `memories` com `isolated = 0` e `merged_into` nulo que têm `trigger` do `event`, por `id` (`UNION`, sem duplicata) |
| M4.2.2 | `read/reader.py`: `ReadError`, `list_heads`, `open_memory`, `open_event` (retornos tipados com `TypedDict`); reexportados em `read/__init__.py` |
| Testes | `tests/read/test_reader.py` (12 testes, 1 `slow`) |

### Evidências (critérios da M4.2)

| Critério | Teste e resultado |
|---|---|
| Regras da §5.3 | `test_open_memory_*` (`head`, `depths`, `pending`, `merged`, `isolated`, inexistente), `test_open_event_lists_readable_siblings_without_duplicates_after_a_merge`, `test_open_event_does_not_expose_received_at`: passam |
| `list_heads` 5.000 `head`s | `test_list_heads_with_5000_heads_takes_under_one_second` (`slow`): passa, < 1 s |
| Mutação | 6/6 mortas |
| Qualidade | lint, formatação e suíte rápida limpos |

- **Mutações:** 6/6 mortas (`<rascunho>/e4/mutacoes_m4_2.json`, saída em `<rascunho>/e4/mutacoes_m4_2.txt`): `isolated` e `merged` na `open_memory`, `isolated` e `merged` nas `siblings`, `consolidated` do `head` e das `depths`. Mutação do "sem sucessor" omitida: o retorno só tem campos fixos, sem ponto de mutação significativo.
- **Suíte:** lint e formatação limpos; 898 passaram, 10 desmarcados, 44 s; cobertura total 100%; `read/reader.py` 100%.

### Decisões de implementação e desvios

- `ReadError` fica em `read/reader.py` (não em `storage/errors.py`); mensagens em inglês, como no PRD.
- `open_memory` consulta primeiro `heads` e depois `memories`; `consolidated` do `head` vem do banco e das `depths` é sempre `true`.
- Sem desvio da especificação.

### Conferência do orquestrador (aprovação por critérios)

| Condição | Conferido |
|---|---|
| Elegível | M4.2 é intermediária |
| Escopo | `git diff --stat`: só `storage/db.py`, `storage/store.py`, `read/`, `tests/read/`, PRD e WORKLOG; `pyproject.toml`, `uv.lock` e esquema intocados |
| Suíte | `ruff check` e `ruff format --check` limpos; 898 aprovados, 10 desmarcados, 43,4 s; cobertura 100%; `slow` de `tests/read`: 1 aprovado em 0,55 s |
| Mutações | 6/6 mortas, relatado pelo subagente (`<rascunho>/e4/mutacoes_m4_2.txt`); a regra “sem sucessor” não tem ponto de mutação (campos fixos), coberta por teste |
| Nada a decidir | Nenhum desvio; nenhuma decisão aberta; nenhum custo real |
| Documentos | `verificar_prd.py` sem FALHA (o AVISO de 83 linhas é de uma entrada antiga da E0); `verificar_portao.py --milestone M4.2`: OK |

Esforço do subagente: medium (especificação fechada na §5.3 e §5.4).

---

## 13/12/2026 — E4: PRD v1.0 e M4.1 (reconhecimento) aprovados

**Branch:** `e4/leitura-mcp`. Commit `docs(e4)` do PRD e da M4.1, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** os da entrada “PRD Leitura e MCP (rascunho)”; nada novo além dos protótipos do rascunho.

Nenhum custo real.

O responsável: “aprovado, concordo com as propostas”.

| Item | Registro |
|---|---|
| PRD | v1.0; M4.1 aprovada junto (o portão abre) |
| Decisões | D-E4-1 (SDK `mcp>=2.3,<3`), D-E4-2 (D19, US$ 0,25), D-E4-3 (D17, sem filtro na E4; E5b), D-E4-4 (D25, `isolated` e `merged` fora de alcance), D-E4-5 (D21, `serve` não consolida ao iniciar) |
| M4.1.2 | Protótipo `<rascunho>/e4/proto_srv.py` + `proto_cli.py` nos 20 bancos da M3.5: 275 `head`s, 40 `event`s, 375 chamadas em 0,96 s (2,6 ms cada); maior resposta 4.849 caracteres; 0 `siblings` duplicadas; `id` inexistente vira erro com mensagem (achado 14) |
| Refino *M4.1* | `-> dict` não gera `structuredContent`: texto JSON indentado 19,5% maior (228.951 × 191.564 caracteres); resultados tipados na §5.5 (achado 15). Não muda regra decidida |
| PRD mãe | v1.32: cabeçalho, histórico, situação das etapas; D17, D19, D21 e D25 com a decisão da E4 |

Próximo: M4.2 (leitura), delegada a subagente.

---

## 13/12/2026 — E4: PRD Leitura e MCP (rascunho)

**Branch:** `e4/leitura-mcp` criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md`; `modelo-prd-etapa.md`; `modelo-worklog.md` §1 e §6), `WORKLOG.md` (entrada “E3 concluída”), PRD mãe (cabeçalho, §7, §8, §9, §10, §11, §13.4, §14, §15), PRD da E3 (§1–§4, M3.4, §7 resumo, §8–§10), `pyproject.toml`, `src/llm_memory/storage/db.py` (esquema e consultas), `storage/__init__.py`, `storage/outcomes.py` (`_check_new`), `cli.py` (`main`, `run_ingest`, `run_consolidate`, relatórios), `ingestion/ingest.py`, `consolidation/run.py` (resultados), `config.py` (início).

Nenhum custo real: sem API; rede só para instalar o SDK `mcp` num ambiente virtual do rascunho, fora do projeto.

### Entregue
- `docs/PRDs/PRD-E4-leitura-mcp.md` v0.1: §1–§10; 5 milestones (M4.1 reconhecimento, M4.2 leitura, M4.3 servidor MCP, M4.4 `serve`, M4.5 ensaio real); decisões D-E4-1 a D-E4-5 propostas.
- PRD mãe v1.31: cabeçalho, histórico e situação das etapas (“PRD em rascunho”); decisões do mãe assumidas: D17 → D-E4-3, D19 → D-E4-2, D21 → D-E4-5, D25 → D-E4-4.

### Medições que sustentam o PRD (`<rascunho>/e4/`: `medir.py`, `srv.py`, `cli.py`, `thr.py`, `venv_mcp`)
- 20 bancos da M3.5 em `mode=ro`: 13,8 `head`s por banco (máx. 18); 90 caracteres por `head` na lista JSON; `open_memory` 228 caracteres em média (máx. 463); `event` 1.534 caracteres (máx. 3.524), 7,9 `trigger`s por `event`; 10 `merged`, 0 `isolated` (achados 3–7).
- Banco sintético de 5.000 `head`s: abrir + `heads_list` + JSON em 7,6 a 16 ms (RNF-05); ≈ 120 mil *tokens*; 40 mil *tokens* ≈ 1.600 `head`s (achados 2 e 3, D17).
- SDK `mcp` 2.3.0: `MCPServer` (o `FastMCP` da 1.x foi renomeado); 17 pacotes novos; stdio no Windows com *handshake* de 0,9 s e chamada de 0,07 s; ferramentas síncronas em *thread* de trabalho; só `ToolError` leva a mensagem ao cliente (achados 8–11).
- Suíte de base: 887 aprovados, 9 `slow` fora, 44 s, cobertura 100%.

### Pendências e observações
- Aprovação do PRD e decisões D-E4-1 a D-E4-5 (necessárias na M4.1, salvo D-E4-4 na M4.2 e D-E4-5 na M4.4).
- Nenhum código da E4 antes da aprovação (`verificar_portao.py`: FALHA “PRD da E4 não aprovado”, esperado). Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---
