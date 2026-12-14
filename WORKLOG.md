# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 13/12/2026 — E3: M3.5 — `consolidate` nos 3 bancos com recusa

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação da M3.5 e assinatura da DoD.

**Documentos abertos antes da tarefa:** entrada “M3.5 — entregue” deste WORKLOG; achado 24 e critérios da M3.5 do PRD da E3; `<rascunho>/e3/m3_5/saida/summary.json`.

O responsável: “sim, rode o consolidate nos 3 bancos”.

Custo real: até ≈ US$ 0,03 (a CLI não mostra *tokens*; teto de 2 chamadas por banco); total da E3 ≈ US$ 0,57 de US$ 1 (D-E3-1).

| Item | Registro |
|---|---|
| Conferência do orquestrador | 3 `head`s `pending` confirmados por consulta (`184da446` head 7, `71315a70` head 8, `89941a93` head 17); `summary.json` com os números do relatório do subagente |
| Execução | `LLM_MEMORY_HOME=<saida>/<pergunta> uv run llm-memory consolidate` nos 3: código 0; `new_root 1` em cada; `linked_by = periodic` em `decisions`; saída em `<rascunho>/e3/m3_5/consolidate_3.txt` |
| Resultado | `pending` 0 nos 20 bancos; `check` “no problems found” nos 3 (e nos outros 17, já conferidos); critério “nenhum `pending`” atendido (achado 25) |

---

## 13/12/2026 — E3: M3.5 (ensaio real e encerramento) — entregue

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** seção M3.5 e §8 do PRD da E3; achado 16 do PRD da E3 e achado 22 do PRD da E5a (resumos); saída da E5a (`summary.json` e `result.json`); `eval --help`.

**Custo real:** US$ 0,3153 nesta execução (teto `--max-cost-usd 0.60`; código 0); total da E3 US$ 0,5371 de US$ 1 (D-E3-1).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele. Nenhum código, teste ou configuração alterado.

| Submilestone | Entregue |
|---|---|
| M3.5.1 | `eval` nas 20 perguntas da E5a, 289 s; `outcomes` 10 `merge`, 20 `supersede`, 272 `new_root`, 3 recusas da regra 4; `succession` 17 `current`, 0 `obsolete`, 0 `wrong`, 1 `abstained`; `flat` 12, 1, 4, 1 |
| M3.5.2 | `decisoes.md` (fora do repositório): 30 decisões, 27 certas, 0 erradas, 3 discutíveis; 1 `supersede` certo da E5a virou `new_root` (`9ea5eabc`, Havaí → Paris) |
| M3.5.3 | `check` 0 nos 20; 896 aprovados em 3.13 (66 s) e 3.12 (100 s), cobertura 100%; credencial 0 |

### Evidências por critério

| Critério | Resultado |
|---|---|
| Gasto da E3 dentro de D-E3-1 | Atendido: US$ 0,5371 |
| Nenhum `pending`; `check` 0 | **Reprova:** `check` 0 nos 20, mas 3 `head`s com `consolidated = 0` (`184da446` 7, `71315a70` 8, `89941a93` 17), as 3 recusas da regra 4 |
| Taxa de erro e `current` | Atendido: 0 de 30 contra 1 de 28; `current` 17 contra 16 |
| Credencial | Atendido: 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `m3_5/` e `git log --all -p` |
| Checklist da §8 | Aguarda o responsável |

### Decisões e desvios
- Ensaio que reprova não foi corrigido, por ordem da tarefa. Correção possível: o `eval` chamar `consolidate_pending` de novo depois de cada `event`, ou rodar `llm-memory consolidate` nos 3 bancos (cerca de US$ 0,01).
- `031748ae` ficou `abstained` por erro do leitor (a `consolidation` ligou 4 → 5 certo), como na E5a.
- O `flat` mudou (11 → 12 `current`) sem mudança de código nessa condição: variação do modelo.
- Suíte em 3.12 com `UV_PROJECT_ENVIRONMENT` no rascunho; o `.venv` do projeto não foi trocado.

### Pendente
- Decidir o `pending` (3 `memory`), aprovação da M3.5, assinatura da DoD, merge e tag.

---

## 13/12/2026 — E3: M3.4 aprovada por critérios

**Branch:** `e3/consolidation`. Commits `feat(e3): M3.4` e `docs(e3)`; sem push (D23).

**Documentos abertos antes da tarefa:** relatórios do subagente (entrega e correção); `git diff` de `cli.py`; `<rascunho>/e3/mutacoes_m3_4.txt`.

**Implementação:** subagente Sonnet, esforço medium (CLI e integração, especificação fechada). Uma rodada de correção: credencial ausente saía com 6 no `consolidate`, contra o “1 (configuração ou credencial)” da §5.7; a proposta do subagente (conferir `ANTHROPIC_API_KEY` no ambiente) foi recusada pelo orquestrador porque recusaria o perfil do `ant auth login`; ficou a comparação exata do `llm_error` com `NO_CREDENTIALS`.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M3.4 é a penúltima |
| Tudo atendido | 3 submilestones e 4 critérios com teste nomeado; `grep -rn minimal_consolidation src tests` (`*.py`) sem resultado |
| Suíte limpa | `ruff check` e `ruff format --check` limpos; 887 aprovados, 9 `slow` fora, 44,4 s; cobertura 100% (`cli.py`, `evaluation/run.py`, `answer.py` 100%); mutações 40 de 40 mortas (relatado pelo subagente; tabela final de 21:50, depois de `cli.py` e dos testes) |
| Nada a decidir | Refinos `*M3.4:*`: `consolidate` cria o banco vazio como o `ingest`; singular e plural; mensagem do `serve` mantida; `result.json` antigo refeito; cada pergunta do `eval` passa de 6 para 7 chamadas |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M3.4` OK |

---

## 13/12/2026 — E3: M3.4 (`consolidate`, `ingest` e `eval` na CLI) — entregue

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** §5.7 e a seção M3.4 do PRD da E3 (e as decisões D-E3-6 a D-E3-9); `cli.py`; `consolidation/run.py` (`EventResult`, `PendingResult`, `Refusal`); `evaluation/run.py` e `answer.py`; `tests/test_cli_ingest.py`, `tests/evaluation/test_run.py`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M3.4.1 | `cli.py`: `run_consolidate` (`.env` e modelo da `consolidation`, `client_factory(modelo)`, `consolidate_pending(linked_by="periodic")`), `_report_consolidation` (`stdout` `consolidated N memories: …`; `stderr`: `memory <id>: <regra>`, `consolidation stopped at event <id>: <mensagem>`, `N memories left pending`), `_count_pending`, `EXIT_CONSOLIDATION_INCOMPLETE = 6`; ajuda sem “not implemented”; *docstring* do módulo só deixa `serve` como esqueleto |
| M3.4.2 | `run_ingest`: grava e imprime a linha do `event`; depois `consolidate_pending(linked_by="ingestion")` com um segundo cliente (`client_factory(config.consolidation_model)`, criado antes de abrir o `Store`); código 6 se sobrou `pending` (1 se a `consolidation` parou por `LLMError` igual a `llm.NO_CREDENTIALS`), com `event` e `head`s preservados; `ingestion.ingest()` não mudou |
| M3.4.3 | `evaluation/run.py` usa `consolidation.run.consolidate_event(…, linked_by="ingestion", model=<consolidation>)`; `llm_error` vira `LLMError` (→ `EvalError` com o `id` da pergunta); `result.json`: `decisions`, `outcomes`, `refusals` no lugar de `supersedes`/`ignored`; `flat` = `head`s + todas as `memories` extraídas; `summary.json` e tabela com `Outcomes: … (refusals: r)`; `answer.py` com `_block` próprio; `minimal_consolidation.py` e `test_minimal_consolidation.py` apagados |
| Testes | `tests/test_cli_consolidate.py` (novo, 18: 12 de `consolidate`, 6 de `ingest`); `test_cli_ingest.py` (`factory_of` com dois clientes; 20 eventos da M2.1 agora consolidados), `test_cli.py` (`serve` é o único esqueleto), `test_cli_eval.py`, `tests/evaluation/test_run.py` (7 chamadas por pergunta; +4 testes), `test_answer.py` (+1: `merged` e `isolated` no `flat`) |

### Evidências (critérios da M3.4)

| Critério | Teste e resultado |
|---|---|
| Três códigos do `consolidate` | 0: `test_consolidate_decides_the_pending_memories_and_exits_0`; 6: `…exits_6_on_a_refusal_…`, `…exits_6_on_an_llm_error_…`, `…stops_at_the_first_failing_event_…` (3 `pending`, 1 chamada); 1: `…unreadable_dotenv_…`, `…invalid_model_variable_…`, `…without_credentials_exits_1_…` (e `test_subcommand_with_missing_config_returns_1_…[consolidate]`) |
| `ingest` com `consolidation` que falha | `test_ingest_exits_6_keeping_the_event_and_heads_when_the_consolidation_is_refused` e `…_llm_fails` (código 6, `event` e `head`s gravados, 1 `pending`); `test_the_next_consolidate_decides_what_the_ingest_left_pending_as_periodic`; sem credencial: `test_ingest_without_credentials_in_the_consolidation_exits_1_keeping_the_event` |
| `linked_by` e modelo | `ingest`: `decisions` com `ingestion` e o modelo da `consolidation`; `consolidate`: `periodic`; 2.º cliente criado com o modelo da `consolidation` (`models == ["claude-haiku-5-5", "modelo-c"]`) |
| Saídas sem texto de `memory` | `assert_no_text` em todos os casos de recusa e de `LLMError` |
| `grep minimal_consolidation` | sem resultado em `src` e `tests` (inclusive `.pyc`) |
| `eval` | `result.json` com `decisions` (`[memory_id, outcome, target_id]`), `outcomes`, `refusals`; `flat` com `merged` (`test_flat_gets_every_extracted_memory_once_…`) e `isolated` (`test_flat_with_the_merged_and_isolated_memories_…`); `LLMError` da `consolidation` levantado (`test_an_llm_error_of_the_consolidation_is_an_eval_error_…`) |

- **Mutações:** 40 de 40 mortas (`<rascunho>/e3/mutar_m3_4.py`; saída em `mutacoes_m3_4.txt`): código 6 ausente ou sempre ligado (`ingest` e `consolidate`), mapeamento de `NO_CREDENTIALS` para 1 removido ou estendido a todo `LLMError`, contagem de `pending` por `event`, `linked_by` e modelo em cada comando, 2.º cliente com o modelo da extração ou o mesmo cliente, `.env` não lido, comando não despachado, linhas de `stderr`, `llm_error` do `eval` ignorado, `flat` sem ou só com as superadas, `outcomes`/`refusals`/`decisions` do `result.json` e do resumo, chamadas contadas, `answer.py`. Código restaurado (SHA-256 conferido, `.pyc` limpo a cada mutação).
- **Suíte:** lint e formatação limpos; 887 passaram, 9 desmarcados; cobertura total 100%.

### Decisões de implementação e desvios
- `N memories left pending` conta `memory`, não `event`; singular com uma só (`1 memory`; o mesmo em `consolidated 1 memory`). Refino na §5.7 (`*M3.4:*`).
- Credencial ausente só aparece na primeira chamada do LLM; se a `consolidation` para por um `LLMError` igual a `llm.NO_CREDENTIALS`, o código é 1 (§5.7), com as mesmas linhas de `stderr`; outro `LLMError` ou recusa: 6. `ANTHROPIC_API_KEY` não é conferida (a credencial pode vir de `ant auth login`).
- `consolidate` abre o `Store` como o `ingest`: pasta sem banco ganha um banco vazio e sai 0 (`test_subcommand_does_not_create_the_data_folder` deixou de valer para `consolidate`).
- A mensagem de `serve` continua `not implemented (E3–E4)` (não alterada; seria “E4” agora).
- Cada pergunta do `eval` agora faz 7 chamadas (a consolidação do 2.º `event` tem duas: relacionados e decisões); o 1.º `event` não tem candidato e não chama o LLM.
- `result.json` antigo (com `supersedes`/`ignored`) deixa de ser “completo” (`RESULT_KEYS`): a pergunta é refeita.
- `build_context(…, memory_ids)`: parâmetro renomeado e a mensagem de erro passou a “is not a memory outside the surface”.
- Não alterados: `pyproject.toml`, `uv.lock`, `.gitignore`, `storage/`, `consolidation/`, `ingestion/`, `llm.py`, PRD mãe. Apagados com `rm` (sem `git rm`).

### Pendente
- Aprovação da M3.4.

---

## 13/12/2026 — E3: M3.3 aprovada por critérios

**Branch:** `e3/consolidation`. Commits `feat(e3): M3.3` e `docs(e3)`; sem push (D23).

**Documentos abertos antes da tarefa:** relatório do subagente e da correção; entrada “M3.3 — entregue” deste WORKLOG (linha das mutações); `consolidation/decide.py`; `<rascunho>/e3/mutacoes_m3_3.txt`.

**Implementação:** subagente Sonnet, esforço high (retomada depois de queda no meio de um lote). Uma rodada de correção: a tabela de mutações salva era anterior ao último ajuste de teste (64/65); rodada final gravada às 21:20, 65/65.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M3.3 é intermediária |
| Tudo atendido | 3 submilestones e 6 critérios com teste nomeado (entrada de entrega) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos; 893 aprovados, 9 `slow` fora, 41,3 s; cobertura 100% (`candidates.py`, `context.py`, `decide.py`, `run.py` 100%); mutações 65 de 65 mortas (relatado pelo subagente; tabela final conferida em `<rascunho>/e3/mutacoes_m3_3.txt`) |
| Nada a decidir | Refinos `*M3.3:*` sem mudar regra: `LLMError` capturado em `consolidate_event` (o motivo e o `event` ficam no resultado); gravação do lote só depois das duas chamadas; `isolated`/`merged` da regra 2 recusados pelo armazenamento (regra 5). Prompt de sistema da chamada 2 igual ao da 3.ª rodada da M3.1 (lido em `decide.py`) |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M3.3` OK |
| Escopo | `consolidation/`, consultas em `storage/`, `tests/consolidation/`, `tests/storage/test_store.py`, PRD da E3 e WORKLOG; `cli.py`, `evaluation/`, `ingestion/`, `llm.py` intocados |

Para depois (sem decisão agora): a chamada 1 leva todos os `head`s consolidados, e os `excerpts` de um nó crescem com os `merge`s — tamanho do contexto, D17 (E4) e R3.

---

## 13/12/2026 — E3: M3.3 (Passos 1–3, regras e `consolidate_pending`) — entregue

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** §5.4 a §5.6 e a seção M3.3 do PRD da E3; `storage/outcomes.py`, `store.py`, `db.py`; `llm.py`; `<rascunho>/e3/piloto_m3_1_r3.py`; `tests/storage/test_outcomes.py` (montagem de estados).

**Implementação:** subagente Sonnet, por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M3.3.1 | `consolidation/candidates.py`: lote (`head`s `pending` do `event`), candidatos C (`head`s consolidados sem `trigger` de nenhum `event` do lote), mensagem, *schema* (`enum` de Nᵢ e de C) e *prompt* da chamada 1, marca `(same title)`, as quatro conferências (sem entrada, entrada repetida, `id` repetido, mais de `MAX_CANDIDATES = 5`; nada é truncado). Consultas novas em `storage/db.py` e na fachada `Store`: `pending_events`, `pending_heads_of`, `consolidated_heads(without_events=…)`, `get_event` |
| M3.3.2 | `consolidation/context.py` (`Tree`, caminhos de `path_to_root` com `title` e `excerpts`, `CURRENT`/`OLDER`) e `decide.py` (*schema* e *prompt* da chamada 2, regras 1 a 3 na conferência, regras 1 (ainda `head`), 4 e 5 na aplicação, uma transação `record_*` por `memory`, na ordem dos `id`s) |
| M3.3.3 | `consolidation/run.py`: `consolidate_event` → `EventResult` (contagens por `outcome`, recusas `(memory_id, regra)`, `llm_error`, chamadas, *tokens*) e `consolidate_pending` → `PendingResult` (acumulado, `stopped_event`); `now` padrão é `received_at_now` |
| Testes | `tests/consolidation/` (75 testes: `test_candidates`, `test_context`, `test_decide`, `test_consolidate_run`, `conftest.py` com rede bloqueada e o estado `world`, `support.py`); `tests/storage/test_store.py` (+4); só `FakeClient` |

### Evidências (critérios da M3.3)

| Critério | Teste e resultado |
|---|---|
| Um teste por resultado | `test_merge_is_recorded`, `…supersede…`, `…branch…`, `…late_event…`, `…new_root_chosen_in_call_2…`, `test_all_five_outcomes_in_one_batch`: `decisions` (`outcome`, `target_id`, `linked_by`, `model`, `decided_at`) e efeito certos |
| Regras e conferências com recusa sem texto | `test_decide.py` (regras 1 a 5, decisão ausente ou repetida) e `test_each_call_1_check_refuses_only_that_memory` (4): `assert_stays_pending` confere `pending`, sem `decision`, `id` e regra na recusa, e que nenhum `title`, `excerpt` ou texto de `event` aparece |
| `siblings` fora de C | `test_a_sibling_already_consolidated_is_not_a_candidate`, `test_a_head_that_received_a_merge_of_the_batch_stops_being_a_candidate`, `test_resume_after_a_merge_no_longer_offers_the_merged_head` |
| Retomada | `test_resume_after_a_crash_applies_only_what_is_missing`: a 2.ª `record_new_root` levanta; a nova `consolidate_pending` decide só a restante (1 chamada, 2 linhas em `decisions`) |
| Chamadas evitadas | C vazio: 0 chamadas e todas `new_root`; nenhuma Nᵢ relacionada: 1 chamada |
| *Schemas* e *prompts* | `enum` conferido no registro do `FakeClient` (`test_call_1_schema_…`, `test_call_2_schema_…`); *prompts* iguais aos da §5.5 (`test_the_system_prompt_of_call_*`) |
| Ordem e parada | `test_pending_goes_through_the_events_in_ascending_order`, `…stops_at_the_first_event_with_a_refusal`, `…stops_at_the_first_llm_error…` (2), `…does_not_catch_other_exceptions` |

- **Mutações:** 65 de 65 mortas (`<rascunho>/e3/mutar_m3_3.py`; saída em `mutacoes_m3_3.txt`): cada conferência da chamada 1, as regras 1 a 5, a exclusão das `siblings`, a ordem dos `event`s, a parada na recusa e no `LLMError`, a regra 4 (incluindo “marcar H antes de aplicar”), contagens e *tokens*. Uma mutação ficou viva na primeira rodada (alvo `OLDER` aceito como `head` na regra 1 gerava a mesma regra pela via “já não é `head`”); o teste passou a exigir a mensagem “is not a head shown to this memory”. Um mutante equivalente descartado (`events` só do primeiro nó do lote: todas as Nᵢ têm o mesmo `event`). Código restaurado (SHA-256 conferido, `.pyc` limpo a cada mutação).
- **Suíte:** lint e formatação limpos; 893 passaram, 9 desmarcados; cobertura total 100% (`consolidation/*`, `storage/db.py`, `storage/store.py` 100%).

### Decisões de implementação e desvios
- `consolidate_event` captura o `LLMError` (e não `consolidate_pending`), para não perder as chamadas e os *tokens* já gastos; o resultado traz `llm_error`. Refino anotado na §5.6 (`*M3.3:*`).
- As duas chamadas vêm antes de qualquer aplicação; depois, tudo é aplicado na ordem dos `id`s. Se a chamada 2 dá `LLMError`, nem as `new_root` sem relacionados são gravadas (a retomada refaz a chamada 1). Refino na §5.5.
- `isolated`/`merged` da regra 2 não são conferidos no código: as `depths` de um caminho nunca os têm; se tivessem, o armazenamento recusaria (regra 5).
- Regra 1 “ainda é `head`” e regra 4 conferidas na aplicação, com o estado já alterado pelas anteriores do lote; H marcado só depois de aplicar com sucesso.
- `calls` conta só as chamadas concluídas (a que dá `LLMError` não tem *tokens*).
- `event` inexistente é `StorageError`; `event` sem `head` `pending` devolve resultado vazio.
- Os testes do pacote ficaram em `test_consolidate_run.py` (e não `test_run.py`) por causa do nome já usado em `tests/evaluation`.
- Não alterados: `pyproject.toml`, `uv.lock`, `.gitignore`, `cli.py`, `evaluation/`, `ingestion/`, `llm.py`, PRD mãe.

### Pendente
- Aprovação da M3.3.

---

## 13/12/2026 — E3: M3.2 aprovada por critérios

**Branch:** `e3/consolidation`. Commits `feat(e3): M3.2` e `docs(e3)`; sem push (D23).

**Documentos abertos antes da tarefa:** relatório do subagente; entrada “M3.2 — entregue” deste WORKLOG; `git diff` de `storage/surface.py`; `storage/outcomes.py`; `<rascunho>/e3/mutacoes.txt`.

**Implementação:** subagente Sonnet, esforço high (integridade de dados persistidos: esquema, transações, gatilhos).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M3.2 é intermediária |
| Tudo atendido | 3 submilestones e 6 critérios com teste nomeado (entrada de entrega) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos; 814 aprovados, 9 `slow` fora, 40,7 s; cobertura 100% (`outcomes.py`, `db.py`, `surface.py`, `store.py` 100%); mutações 45 de 45 mortas (relatado pelo subagente, `<rascunho>/e3/mutar_m3_2.py`) |
| Nada a decidir | Refinos anotados como `*M3.2:*`: nomes `record_*` (no lugar de `branch_from`/`mark_new_root`); alvo de `merge`/`supersede` tem de ser `head` consolidado (candidatos da §5.4); alvo de `branch`/`late_event` nas `depths`, nem `isolated` nem `merged` (regra 2 da §5.5); `path_to_root` recusa laço. Nenhuma regra decidida muda |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M3.2` OK |
| Escopo | Só `storage/`, `tests/storage/`, PRD da E3 e WORKLOG; `evaluation/` e `ingestion/` intocados |

---

## 13/12/2026 — E3: M3.2 (Esquema v2 e primitivos de aplicação) — entregue

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** M3.2 e §5.3 do PRD da E3; `storage/db.py`, `surface.py`, `store.py` e `check.py`; `test_surface.py` e `test_ensaio_falha.py`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M3.2.1 | `storage/db.py`: `SCHEMA_VERSION = 2`; tabela `decisions` (`UNIQUE` em `memory_id`, `CHECK` de `outcome`, de `linked_by` e de `new_root` ⇔ `target_id` nulo) e gatilhos `decisions_no_update`/`decisions_no_delete`; banco de versão ≠ 2 recusado com `StorageError` que diz a versão encontrada, a suportada e que o banco deve ser recriado (sem migração, D-E3-3); `Decision` e `get_decision`. `check.py` só passou a esperar a versão 2 (nenhum `code` novo) |
| M3.2.2 | `storage/outcomes.py`: `record_merge`, `record_supersede`, `record_branch`, `record_late_event`, `record_new_root`, cada uma numa transação com as pré-condições, o efeito, a linha de `decisions` e `hook("before_commit")`; `storage/surface.py`: o corpo de `exit_surface` virou `apply_exit` (roda numa transação aberta; `exit_surface` público inalterado para `evaluation/`); `store.py`: fachada das cinco operações e de `get_decision` |
| M3.2.3 | `storage/db.py`: `path_to_root(memory_id)` (de `head` ou de `memory`, começando pela própria; `id` desconhecido, laço e `previous` fora de `memories` são `StorageError`); fachada em `Store` |
| Testes | `tests/storage/test_outcomes.py` (107 testes, sem rede nem LLM); `test_db.py` e `test_check.py` atualizados para a v2 e com o caso do banco v1 recusado |

### Evidências (critérios da M3.2)

| Critério | Teste e resultado |
|---|---|
| Um teste por resultado: efeito e `decisions` juntos | `test_merge_exits_…`, `test_supersede_exits_…`, `test_branch_gives_…`, `test_late_event_exits_…`, `test_new_root_consolidates_…`: efeito em `heads`/`memories`/`triggers` e linha com `outcome`, `target_id`, `linked_by`, `model`, `decided_at` certos |
| Falha em `before_commit` nos cinco | `test_failure_at_before_commit_leaves_every_table_as_before` (5): seis tabelas e `sqlite_sequence` iguais; a mesma operação sem falha funciona. `test_hook_runs_inside_the_transaction_after_effect_and_decision` (5): o `hook` roda dentro, com efeito e `decisions` já gravados |
| Recusas de `previous` e de N | `test_branch_and_late_event_refuse_a_target_outside_the_open_depths` (10: `head` `pending`, `head` consolidado, `isolated`, `merged`, inexistente); `test_merge_and_supersede_refuse_a_target_that_is_not_a_consolidated_head` (8); `test_a_consolidated_new_is_refused`, `test_a_new_that_is_not_a_head_is_refused`, `test_a_new_that_already_has_a_previous_is_refused`, `test_a_new_that_already_has_a_decision_is_refused` (5 cada); `linked_by`, `model` e `decided_at` inválidos; mensagens sem `title` nem texto |
| `UPDATE` e `DELETE` em `decisions` | `test_update_and_delete_on_decisions_are_refused_by_the_database`: o banco recusa (“decisions is immutable”), tabelas iguais; mais os testes dos `CHECK`, do `UNIQUE` e das chaves estrangeiras |
| `path_to_root` | `test_path_to_root_of_a_head_with_a_two_level_chain`, `…_of_a_memory_of_the_depths`, `…_of_a_root_is_only_itself`, `…_follows_a_branch`, `…_of_an_unknown_id_is_an_error_not_an_empty_list`, laço e `previous` ausente |
| Banco v1 e `check` | `test_a_v1_database_is_refused_with_a_message_that_says_to_recreate_it` (escrita e leitura; arquivo intacto); `test_check_is_clean_on_a_v2_database_with_the_five_outcomes_applied`: lista vazia |

- **Mutações:** 45 de 45 mortas (`<rascunho>/e3/mutar_m3_2.py`; uma é o laço sem guarda, morta por tempo esgotado); código restaurado (SHA-256 conferido, `.pyc` limpo a cada mutação).
- **Suíte:** lint e formatação limpos; 814 passaram, 9 desmarcados, 44 s; cobertura total 100%; `storage/outcomes.py` 100%.

### Decisões de implementação e desvios
- Nomes: `record_*` em vez de `branch_from` e `mark_new_root`; as cinco operações compartilham uma função interna `_record`. Refino anotado na §5.3 (`*M3.2:*`).
- `merge` e `supersede` exigem que H seja `head` já consolidado; `branch` e `late_event`, que o alvo seja `memory` das `depths` sem `isolated` nem `merged`; `model` e `decided_at` não vazios; `decided_at` vem do chamador (o `storage` não lê relógio).
- `path_to_root` recusa laço e `previous` fora de `memories` (o esquema não os impede): `StorageError`, nunca repetição sem fim.
- O mutante “`.pyc` velho”: mutação e restauração na mesma hora e com o mesmo tamanho enganam o cache de bytecode; o script apaga os `.pyc` a cada mutação.

### Pendente
- Aprovação da M3.2.

---

## 13/12/2026 — E3: M3.1 aprovada; portão do código aberto

**Branch:** `e3/consolidation`. Commit `docs(e3)` da M3.1; sem push (D23).

**Documentos abertos antes da tarefa:** entradas anteriores da M3.1 neste WORKLOG; M3.1 do PRD da E3.

O responsável: “aprovado, pode seguir para a M3.2”.

| Item | Registro |
|---|---|
| M3.1 | Aprovada pelo responsável, com o *prompt* da 3.ª rodada (D-E3-5 mantida, D-E3-10 retirada) |
| Pendente | Critério “nenhum `supersede` certo vira outro resultado”: 2 viraram `new_root`; pendente até a M3.5 (medição nas 20 perguntas), por decisão do responsável |
| Gasto | US$ 0,2218 de US$ 1 (D-E3-1) |
| Próximo | M3.2 delegada a subagente Sonnet, `effort` `high` (integridade de dados persistidos: esquema v2, transações, gatilhos de imutabilidade) |

---

## 13/12/2026 — E3: M3.1, 3.ª rodada (só a correção do *prompt*); D-E3-10 retirada

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação da M3.1.

**Documentos abertos antes da tarefa:** entrada anterior deste WORKLOG; §5.5 e D-E3-10 do PRD da E3; `<rascunho>/e3/piloto_m3_1.py`.

Custo real desta rodada: US$ 0,0753; total da E3 US$ 0,2218 de US$ 1 (D-E3-1). Credencial: 0 ocorrências nas saídas e nos documentos.

O responsável: “o moti para o de3-10 foi erro no prompt?” e, depois, “sim, rode a terceira rodada só com a correção”.

| Item | Registro |
|---|---|
| Causa | O *prompt* da 1.ª rodada omitia a metade de D-E3-5 que manda o detalhe de um `head` verdadeiro para `new_root`; a 2.ª rodada mudou essa omissão e a regra ao mesmo tempo |
| 3.ª rodada | `<rascunho>/e3/piloto_m3_1_r3.py` (`supersede` da 1.ª rodada + a cláusula): 7 `supersede`, 0 de detalhe; sintéticos 6 de 6; 5 de 5 `merge`s da E5a; 2 `supersede`s certos da E5a viraram `new_root` (1 na 2.ª rodada) |
| Decisão | D-E3-10 retirada; D-E3-5 mantida; *prompt* da 3.ª rodada na §5.5 (achado 16) |
| Critério ainda não atendido | “Nenhum `supersede` certo vira outro resultado”: 2 viraram `new_root`; a M3.5 mede nas 20 perguntas |

---

## 13/12/2026 — E3: M3.1 (reconhecimento pago) — entregue

**Branch:** `e3/consolidation`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** §5.4, §5.5 e M3.1 do PRD da E3; achados 22 e 25 do PRD da E5a; `evaluation/pricing.py`, `config.load_api_key_from_dotenv`; bancos da M5a.4 (`830ce83f`, `71315a70`, `07741c44`, `031748ae`, `6aeb4375_abs`) em `mode=ro`.

Custo real: US$ 0,1465 de US$ 1 (D-E3-1); credencial lida do `.env` pelo script, nunca impressa.

| Item | Registro |
|---|---|
| M3.1.1 | `<rascunho>/e3/piloto_m3_1.py`, 2 rodadas nas 5 perguntas da E5a (45 `memory` novas): 5 de 5 `merge`s de mesmo `title` |
| M3.1.2 | 6 cenários sintéticos: 6 de 6 na 1.ª rodada; 5 de 6 na 2.ª (refinamento “página 220” virou `new_root`) |
| M3.1.3 | Candidatos: média 1,8, máximo 5; US$ 0,0100 por `event` (2 chamadas, ≈ 1.770 *tokens* de entrada cada); 0 recusas das regras 1 a 3; 1 da regra 4 |
| M3.1.4 | PRD da E3: §2.3 (achados 10 a 15), §5.2, §5.5 (definição restrita de `supersede` e textos dos *prompts*), D-E3-10 proposta |
| 1.ª rodada (*prompt* da proposta) | 19 `supersede`s, 9 deles de detalhe (o `head` continuava verdadeiro); 3 `branch`s apontando para `head` (recusados) |
| 2.ª rodada (definição restrita) | 9 `merge`, 7 `supersede` (0 de detalhe), 2 `branch`, 1 `late_event`, 26 `new_root`; 1 `supersede` certo da E5a perdido (`031748ae`) |
| Critérios | Gasto dentro de D-E3-1: sim. 5 casos da E5a como `merge`: sim. Nenhum `supersede` certo vira outro resultado: **não** (1, explicado e levado a D-E3-10). Cinco resultados nos sintéticos: sim. Nenhum dado nem credencial no repositório: sim |

### Pendências
- Aprovação da M3.1 (abre o portão do código) e D-E3-10 (altera D-E3-5).

---

## 13/12/2026 — E3: PRD v0.2 aprovado; D-E3-1 a D-E3-9 decididas

**Branch:** `e3/consolidation`. Commit `docs(e3)` do PRD e das decisões; sem push (D23).

**Documentos abertos antes da tarefa:** entrada anterior deste WORKLOG; §9 do PRD da E3; cabeçalho, §13.4 e §15 do PRD mãe.

O responsável: “aprovado, concordo com as propostas, não tenho memória real”.

| Item | Registro |
|---|---|
| PRD da E3 | v0.2 aprovado (só Status e decisões mudaram em relação à v0.1) |
| Decisões | D-E3-1 a D-E3-9 decididas como propostas; D-E3-1 (D19): US$ 1 para a E3; D-E3-3: esquema v2 sem migração (o responsável não tem memória real); D-E3-6 (D9, RF-07): `ingest` consolida sempre; D-E3-7 (D21): comando `consolidate` |
| PRD mãe | v1.23: cabeçalho, histórico, situação das etapas, D19 e D21 |
| Próximo | M3.1 (reconhecimento pago, orquestrador); a aprovação da M3.1 abre o portão do código |

---

## 13/12/2026 — E3: PRD Consolidation (rascunho)

**Branch:** `e3/consolidation` criada a partir de `feat/memoria-llm` (`0c24629`). Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `.claude/skills` (só `readme`, não aplicável), skill prd-etapas (`SKILL.md`, `modelo-prd-etapa.md`, `modelo-worklog.md` §1 e §6), `WORKLOG.md` (entradas de encerramento da E5a e da E2), PRD mãe (§7, §9.3, §10, §12, §13.1, §13.4, §15), PRD da E5a (achados 13–27), PRD da E2 (M2.1, §8 a §10, como modelo), `storage/db.py` (esquema, gravações, consultas), `storage/surface.py`, `storage/store.py`, `storage/check.py` (linhas 100–188), `llm.py`, `ingestion/ingest.py`, `evaluation/minimal_consolidation.py`, `cli.py` (códigos e despacho).

Nenhum custo real: só leitura do código e dos bancos do ensaio da E5a.

O responsável: “implemente e3”.

### Entregue
- `docs/PRDs/PRD-E3-consolidation.md` v0.1: objetivo, 9 achados sem custo, escopo, princípios, especificação (§5.1 a §5.9: esquema v2 com `decisions`, `mark_new_root`, `branch_from`, `path_to_root`, passos 1–3 em até 2 chamadas por `event`, regras conferidas pelo código, `consolidate` e `ingest` na CLI, código 6, `eval` sem a consolidação mínima), 5 milestones (M3.1 a M3.5, ≈ 3,25 d), Definition of Done, decisões D-E3-1 a D-E3-9 propostas, riscos.
- PRD mãe v1.22: cabeçalho, histórico, situação das etapas (“PRD em rascunho”); D19 assumida como D-E3-1, D21 como D-E3-7, RF-07 (D9) como D-E3-6.

### Medições que sustentam o PRD (`<rascunho>/e3/medir_e5a.py`, bancos da M5a.4 em `mode=ro`)
- 40 `event`s, 306 `memory`: 7,65 por `event` (máximo 15) → chamadas por `event`, não por `memory` (achado 4).
- 250 de 278 `head`s seguem `pending` (a consolidação mínima não grava `new_root`, achado 5).
- `title` médio 64 caracteres; `excerpts` por `trigger` 75 → passo 1 só com `title`s (achado 6).
- Profundidade dos `head`s: 250 em 0, 28 em 1; nenhum `branch` nem `late_event` possível → casos sintéticos (achado 7).
- Estado final não distingue `supersede` de `branch` nem registra `new_root` e `late_event` (achado 2) → tabela `decisions`, esquema v2; `_ensure_schema` não migra (achado 3).
- Linha de base: 703 aprovados, 9 `slow` fora, 35,0 s, cobertura 100%.

### Pendências e observações
- Aprovação do PRD; decisões D-E3-1 a D-E3-9 (D-E3-1 e D-E3-5 necessárias na M3.1; D-E3-3 depende de haver memória real num `LLM_MEMORY_HOME`).
- Nenhum código da E3 antes da aprovação. `verificar_portao.py`: aponta `.claude/skills/readme/SKILL.md`, que não é desta etapa (fora do controle de versão desde a E5a).
- Inconsistência antiga, não corrigida: a linha da E5a na §13.4 do PRD mãe ainda diz “PRD v1.0 e M5a.1 aprovados … próximo: M5a.4”, embora o cabeçalho e o histórico registrem a E5a concluída.

---

## 13/12/2026 — E5a concluída: M5a.4 aprovada, merge e tag `e5a-medicao-antecipada`

**Branch:** `e5a/medicao-antecipada` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M5a.4, §2.4 e §8 do PRD da E5a; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “seguir para a E3, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M5a.4 | Aprovada pelo responsável |
| Decisão (D-E5a-7) | Seguir para a E3 |
| Definition of Done | Assinada; todos os itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p`; nenhum dado do LongMemEval no repositório |
| PRDs | Status do PRD da E5a (“E5a concluída”); PRD mãe v1.21: cabeçalho, histórico, situação das etapas, lições e desvios da E5a (§13.4), D19 |
| Merge e tag | Aprovação `a398ae7`; merge `--no-ff` `6f83bc5` em `feat/memoria-llm`; tag anotada `e5a-medicao-antecipada` no merge; `e5a/medicao-antecipada` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `llm-memory eval`: sucessão 16 × 11 `current` (0 × 7 `wrong`) em 18 perguntas *knowledge update*; 28 `supersede`s, 1 errado; US$ 0,00045 por `event` e US$ 0,0043 por `consolidation`; gasto da E5a US$ 0,3559 de US$ 1; 712 testes, cobertura 100% |

Entradas da E5a: [docs/worklog/WORKLOG-E5a-medicao-antecipada.md](docs/worklog/WORKLOG-E5a-medicao-antecipada.md).

Próximo: PRD da E3 (Consolidation), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E5a: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E2 concluída: M2.5 aprovada, merge e tag `e2-ingestion`

**Branch:** `e2/ingestion` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M2.5 e §8 do PRD da E2; cabeçalho e situação das etapas do PRD mãe.

O responsável: “eu removi readme.md. remova do planejamento, não é para implementar readme. restante está aprovado”.

| Item | Registro |
|---|---|
| M2.5 | Aprovada pelo responsável |
| Definition of Done | Assinada; item do README removido pelo responsável; credencial: 0 ocorrências em código, documentos, bancos e `git log --all -p`; `.env` ignorado e fora do histórico |
| PRDs | Status do PRD da E2 (“E2 concluída”); PRD mãe v1.14: cabeçalho, histórico, situação das etapas e desvios da E2 |
| Merge e tag | Remoção do README `c5c2fcf`; aprovação `d7de70b`; merge `--no-ff` `de27679` em `feat/memoria-llm`; tag anotada `e2-ingestion` no merge; `e2/ingestion` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `llm-memory ingest` real: Haiku 5.5 com `effort` `low`, `excerpts` literais conferidos, até 2 novas tentativas, `event` e `head`s numa transação; 523 testes, cobertura 100%; custo real ≈ US$ 0,00017 por `event`; gasto da E2 ≈ US$ 0,014 de US$ 2 |

Entradas da E2: [docs/worklog/WORKLOG-E2-ingestion.md](docs/worklog/WORKLOG-E2-ingestion.md).

Próximo: PRD da E5a (Medição antecipada), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E2: nenhum.

---

## 13/12/2026 — E1 concluída: M1.8 aprovada, merge e tag `e1-armazenamento`

**Branch:** `e1/armazenamento` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do
encerramento); Status, M1.8 e §8 do PRD da E1; lista de entradas do WORKLOG.

O responsável: “aprovado, pode fazer o merge e a tag”.

| Item | Registro |
|---|---|
| M1.8 | Aprovada pelo responsável; M1.7 substituída pela M1.8 (não aprovada, registro em `1035e5c`) |
| Definition of Done | Assinada; itens marcados com evidência (segredos: 0 `*.db`, 0 `heads/`, 0 chave com valor no histórico; `pyproject.toml`, `uv.lock` e `.gitignore` intocados) |
| PRDs | Status do PRD da E1 (“E1 concluída”); PRD mãe v1.11: cabeçalho, histórico e situação das etapas |
| Merge e tag | Aprovação `2936b08`; merge `--no-ff` `0fd42a0` em `feat/memoria-llm`; tag anotada `e1-armazenamento` no merge; `e1/armazenamento` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `storage/` com 449 instruções e 320 testes (eram ≈ 2.100 linhas e 1.067 testes); `head`s no SQLite, uma transação por gravação, `check` com 8 `code`s |

Entradas da E1: [docs/worklog/WORKLOG-E1-armazenamento.md](docs/worklog/WORKLOG-E1-armazenamento.md).

Próximo: PRD da E2 (Ingestion), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E1: nenhum. Observação: as entradas da E0 continuam neste arquivo (o encerramento da
E0 não as arquivou); arquivá-las fica a critério do responsável.

---

## 12/12/2026 — E0 concluída: M0.4 aprovada, merge e tag `e0-fundacao`

**Branch:** `e0/fundacao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (M0.4, §8), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §13.4), skill `prd-etapas` (`references/modelo-worklog.md` §5).

O responsável: “tudo aprovado. pode fechar e0”.

| Item | Registro |
|---|---|
| M0.4 | Aprovada (12/12/2026): ensaio do zero em clone novo, suíte em 3.13 e 3.12, busca de segredos e de dados |
| Definition of Done | Assinada; 7 itens marcados com evidência. Conferências finais: `git log --all -p` com 0 ocorrência do nome de usuário do Windows e 0 chave; 0 `*.db`; `<legado>`: não existe |
| PRDs | PRD E0 v1.4 ("E0 concluída"); PRD mãe v1.6: situação das etapas, desvios e histórico |
| Merge e tag | Aprovação `9cf21b0`; merge `--no-ff` `24d03c4` em `feat/memoria-llm`; tag anotada `e0-fundacao` no merge; `e0/fundacao` avançada até `feat/memoria-llm` |
| CI | Não há (D23: testes locais, sem remoto); sem push |

Próximo: PRD da E1 (Armazenamento), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E0: nome do responsável para os cabeçalhos dos PRDs; `CLAUDE.md` ainda sem versionar.

---

## 12/12/2026 — E0: M0.4 aprovada; Definition of Done assinada

**Branch:** `e0/fundacao`. Commit: `docs(e0): M0.4 aprovada; Definition of Done assinada`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (M0.4, §8, §2.4), `docs/PRDs/PRD_memoria-llm.md`.

O responsável: “tudo aprovado. pode fechar e0”.

| Item | Registro |
|---|---|
| Revisão do orquestrador | Suíte, lint, formatação e `verificar_prd.py` reexecutados; mutações reexecutadas: 19/19 (M0.2) e 62/62 (M0.3) mortas; ensaio do zero repetido em clone novo de `bcf5e82` (5 comandos com código 0; 74 passaram em 3.13 e 3.12; cobertura 100%; `uv sync --locked` sem mudança) |
| M0.4 | Aprovada: M0.4.1 a M0.4.3 e os 4 critérios marcados; M0.4.4 fecha no commit de encerramento |
| Definition of Done | Assinada; 6 de 7 itens marcados com evidência; o sétimo (merge, tag, PRD mãe) fecha no encerramento |

Próximo: merge `--no-ff` em `feat/memoria-llm` e tag `e0-fundacao`.

---

## 12/12/2026 — E0: achados 19 e 20 decididos e resolvidos

**Branch:** `e0/fundacao`. Commit de código `fix(e0): sentinelas de teste sem prefixo de chave de API`; a documentação entra junto da entrega da M0.4.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.4), `docs/PRDs/PRD-E0-fundacao.md` (§2.4, M0.4, §8).

O responsável (achado 19): “Trocar em HEAD e reescrever o histórico”. (achado 20): “Trocar por texto sem prefixo sk-”.

| Item | Registro |
|---|---|
| Achado 19 | Antes: backup da branch e do `WORKLOG.md`/PRD no rascunho. `git filter-branch` em `da2078c..e0/fundacao`, trocando o caminho do rascunho por `<rascunho>` no `WORKLOG.md`; árvores idênticas às antigas, exceto 2 linhas; hashes novos `0127f46`, `406f58a`, `a682927`, `dc2432a`; backup, `refs/original`, *reflog* e objetos antigos apagados (`gc --prune=now`); `git log --all -p`: 0 ocorrências do nome. Sem remoto: nada a reescrever fora do repositório local |
| Achado 20 | Subagente Sonnet trocou as 2 cadeias em `tests/test_config.py`; lint e formatação limpos, 74 passaram, cobertura 100%; mutações da M0.3 62/62 mortas; `git grep` por `sk-` em `src`, `tests`, `README.md`, `pyproject.toml`: 0 |

---

## 12/12/2026 — E0: M0.4 (Ensaio do zero e encerramento) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação e assinatura da Definition of Done.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (as quatro entradas mais recentes: "M0.3 … aprovada por critérios", "D-E0-7 decidida", "M0.3 — revisão do orquestrador; D-E0-7 aberta" e "M0.3 … — entregue"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, M0.4, §8, D-E0-1, D-E0-7), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho e §13.4, só leitura), `README.md`, `tests/test_config.py` (linhas 296 a 325).

Nenhum custo real: sem API, sem chave lida; rede só o cache do `uv` (nenhum download de Python: 3.13.18 e 3.12.16 já instalados). `<rascunho>` = `…/scratchpad` do `claude/s/832426880366` no diretório temporário do sistema.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele. Nenhum arquivo de código, teste, configuração, README, `pyproject.toml`, `uv.lock` ou dado foi alterado: só o PRD e este WORKLOG.

### M0.4.1 — Clone novo, só os comandos da §1

`git clone --branch e0/fundacao <repositório> <rascunho>/clone_m0_4` (apagado antes; 0,2 s, código 0). HEAD do clone: `4793ba4` (igual ao do repositório). Nenhuma variável de ambiente (`UV_*`, `VIRTUAL_ENV`, `PYTHON*`, `LLM_MEMORY_*`, `ANTHROPIC_*`: nenhuma definida) e nenhum `pip`. Dentro do clone:

| Comando | Código | Tempo | Resultado |
|---|---|---|---|
| `uv sync` | 0 | 0,96 s | CPython 3.13.18; `.venv` criada; 10 pacotes resolvidos e instalados (`llm-memory==0.1.0` construído do clone; `ruff==0.17.7`, `pytest==9.2.0`, `pytest-cov==7.1.0`, `coverage==7.18.0`, `pluggy==1.7.0`) |
| `uv run ruff check .` | 0 | 0,47 s | "All checks passed!" |
| `uv run ruff format --check .` | 0 | 0,15 s | "15 files already formatted" (o repositório real diz 16: o `ruff` 0.17 também confere `.md` e o `CLAUDE.md` sem versionar entra na conta) |
| `uv run pytest` | 0 | 2,71 s (0,81 s de teste) | 74 passaram, 0 pulados, 0 falharam; cobertura total 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); "Required test coverage of 90% reached" |
| `uv run llm-memory --help` | 0 | 0,21 s | `usage: llm-memory [-h] [--version] COMMAND ...`; lista `ingest`, `consolidate`, `check` e `serve`, cada um "(not implemented)" |
| `uv sync --locked` | 0 | 0,06 s | "Checked 10 packages"; `git diff --exit-code uv.lock`: código 0 |

- **`git status` do clone:** vazio; só `.venv`, `.coverage`, `.pytest_cache`, `.ruff_cache` e `__pycache__` aparecem em `git status --ignored`.
- **`git ls-files --eol` do clone:** 16 arquivos `i/lf w/lf` e 4 `__init__.py` vazios `i/none w/none` (esperado); script em Python: 0 bytes `\r` nos 20 arquivos versionados.

### M0.4.2 — Python 3.12

| Comando | Código | Tempo | Resultado |
|---|---|---|---|
| `uv run --python 3.12 python --version` | 0 | 0,77 s | `Python 3.12.16`; "Removed virtual environment … Creating virtual environment", 10 pacotes em 206 ms |
| `uv run --python 3.12 pytest` | 0 | 4,65 s (0,92 s de teste) | `platform win32 -- Python 3.12.16`; 74 passaram, 0 pulados; cobertura total 100%, meta 90% |
| `uv run --python 3.12 ruff check .` | 0 | 0,14 s | "All checks passed!" |
| `uv run python --version` (de volta ao `.python-version`) | 0 | 0,46 s | `Python 3.13.18`; a `.venv` é recriada sozinha |
| `uv run pytest` (3.13) | 0 | 2,03 s (0,77 s de teste) | 74 passaram, 0 pulados; cobertura total 100% |
| `uv sync --locked`; `uv run ruff check .`; `uv run ruff format --check .`; `uv run llm-memory --help` | 0; 0; 0; 0 | 0,06 s; 0,15 s; 0,10 s; 0,22 s | Limpos; `git status` do clone vazio e HEAD `4793ba4` |

Nenhum teste falhou em 3.12.

### M0.4.3 — Busca de segredos e de dados

Script descartável `<rascunho>/busca_m0_4.py` (só leitura: `git log`, `git grep`, leitura do `uv.lock`; o e-mail e o nome de usuário vêm de `git config user.email` e do ambiente só para a busca e não são impressos). Conjuntos: `git log --all -p` (2 branches, 6 commits, 2.803 linhas), `git log --all --name-only --pretty=format:` (20 caminhos distintos), `git grep` em `HEAD` e `uv.lock`; repositório real e clone dão contagens idênticas. Medido em `4793ba4`, antes das edições desta entrega.

| Padrão | `log -p` (linhas) | `HEAD` (linhas) | `uv.lock` | Classificação |
|---|---|---|---|---|
| `sk-ant` | 2 (`tests/test_config.py`) | 2 (mesmo arquivo) | 0 | Valores **falsos** de teste (`test_load_reads_only_the_home_variable`, `test_load_errors_never_expose_other_variables`); não são chave |
| `sk-` | 2 (`tests/test_config.py`, as mesmas) | 2 | 0 | Idem |
| `ANTHROPIC_API_KEY=` | 0 | 0 | 0 | — |
| `ANTHROPIC_API_KEY` e `api_key` (sem caixa) | 14 em 5 arquivos (`README.md` 1, `WORKLOG.md` 2, PRD E0 4, `config.py` 1, `tests/test_config.py` 6) | 12 em 5 arquivos (PRD E0: 2) | 0 | **Nome, sem valor**; nenhum valor aparece (README e `config.py`: "reservada, não lida"; testes: sentinelas falsas) |
| `Bearer ` | 0 | 0 | 0 | — |
| `password` | 0 | 0 | 0 | — |
| `*.db`, `*.sqlite*`, `heads/`, `memory.db` (nomes) | 0 em 20 caminhos | 0 em `git ls-files` | — | — |
| E-mail pessoal do git | 0 | 0 | 0 | — |
| Nome (`user.name`) do git | 0 | 0 | 0 | — |
| **Nome de usuário do Windows** | **2** (`WORKLOG.md`) | **2** (`WORKLOG.md`, linhas 87 e 154) | 0 | **Achado 19**: caminho do script de mutação no rascunho, nos commits `6e0c87d` e `6338dea` |

Metadados de commit (autor, data) ficam fora de `log -p`; não são achado. Nenhum valor de e-mail ou de usuário foi escrito em arquivo nem neste registro.

### Evidências (critérios da M0.4)

| Critério | Evidência |
|---|---|
| No clone novo: `uv sync`, lint, formatação, `pytest`, `llm-memory --help` sem passo manual | M0.4.1: cinco comandos com código 0; 74 passaram, cobertura 100%; `uv sync --locked` sem mudar o lock; clone limpo |
| Suíte verde em Python 3.13 e 3.12 | M0.4.2: 74 passaram em 3.13.18 e em 3.12.16, cobertura 100% nas duas |
| `git log --all -p` sem chave de API, `*.db` ou pasta de dados | M0.4.3: 0 chave (2 sentinelas falsas e o nome `ANTHROPIC_API_KEY` sem valor), 0 `*.db`/`*.sqlite*`/`heads/`/`memory.db`. Ressalva: achado 19 (usuário do Windows em 2 linhas do `WORKLOG.md`) |
| Checklist da §8 completo e assinado | Evidências escritas ao lado de cada item da §8; merge, tag, PRD mãe e assinatura **pendentes do orquestrador e do responsável** |

### Decisões de implementação e desvios

- **Nenhum desvio da especificação.** Falha ou reprovação: nenhuma; nada foi corrigido.
- **Achado 19:** o nome de usuário do Windows estava em 2 linhas do `WORKLOG.md` (caminho do rascunho). Resolvido por decisão do responsável: trecho trocado por `<rascunho>` e histórico reescrito (ver entrada "achados 19 e 20 decididos").
- **Achado 20:** as duas cadeias de teste com prefixo de chave de API eram sentinelas falsas; o responsável decidiu trocá-las por texto sem o prefixo (commit `2d54216`, mutações 62/62).
- **Achado 21:** `uv run --python 3.12` recria a `.venv` e o `uv run` seguinte volta ao 3.13 sozinho (sem passo manual).
- **Não feito (fica com o orquestrador, M0.4.4):** PRD mãe (§13.4, cabeçalho, histórico), Definition of Done assinada, merge `--no-ff` em `feat/memoria-llm`, tag `e0-fundacao`.

### Pendente

- Revisão do orquestrador (reexecutar os scripts de mutação `mutar_m0_2.py` e `mutar_m0_3.py`, suíte inteira) e aprovação da M0.4.
- Decisão sobre os achados 19 e 20.
- M0.4.4: PRD mãe, DoD assinada pelo responsável, merge e tag.

---

## 12/12/2026 — E0: M0.3 (Configuração e CLI esqueleto) — aprovada por critérios

**Branch:** `e0/fundacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entradas da M0.3 e de D-E0-7), `docs/PRDs/PRD-E0-fundacao.md` (M0.3, §5.3, §5.4, §9), `docs/PRDs/PRD_memoria-llm.md` (situação das etapas).

**Implementação:** subagente Sonnet (esforço high), 1 rodada de correção (aplicar D-E0-7, decidida pelo responsável); conferência dos critérios, leitura dos pontos de integração e commits pelo orquestrador. Submilestones e evidências: entrada "M0.3 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M0.3 é intermediário (nem a M0.1 nem o último) |
| Tudo atendido | M0.3.1 a M0.3.4 e os 4 critérios com teste nomeado (entrada abaixo) |
| Suíte limpa | `uv sync --locked`, lint e formatação limpos; 74 passaram, 0 pulados, 0,77 s; cobertura 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); mutações 62/62 mortas (relatado pelo subagente; reexecutadas só no último milestone); 0 bytes `\r`; `git ls-files --eol` sem arquivo fora de `i/lf` |
| Nada a decidir | D-E0-7 decidida pelo responsável e implementada. Refinos `*M0.3:*` sem mudar regra decidida: raiz do repositório = primeiro ancestral com `pyproject.toml` (sem achar: erro, sem fallback); prefixo `\\?\` removido antes de comparar; valor da variável não é aparado; `--version` imprime só a versão; sem subcomando: ajuda em `stderr`, código 2 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M0.3`: sem `FALHA` |
| Publicação | Commits `6338dea` (código) e o de documentação desta aprovação |

Pendente: oferta ao responsável de reabrir os refinos acima, se discordar. Próximo: M0.4 (Ensaio do zero e encerramento), delegada a subagente novo na mesma tarefa.

---

## 12/12/2026 — E0: D-E0-7 decidida (CLI toda em inglês)

**Branch:** `e0/fundacao`. Sem commit: a M0.3 volta ao subagente para a correção.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (§5.4, §9).

O responsável: “manter textos internos e cli em inglês”. Perguntado se isso valia para toda a CLI ou só para o `argparse`, escolheu “Tudo em inglês”.

| Item | Registro |
|---|---|
| D-E0-7 | Decidida com variante: ajuda, descrições, “not implemented (E1–E4)” e erros de configuração em inglês; README e documentos em português |
| PRD E0 | §9 (decisão), §5.4 (anotação `*D-E0-7:*`), Status |

Próximo: o subagente da M0.3 traduz as mensagens, a ajuda e os testes; depois, nova revisão.

---

## 12/12/2026 — E0: M0.3 — revisão do orquestrador; D-E0-7 aberta

**Branch:** `e0/fundacao`. Sem commit: a M0.3 espera a decisão D-E0-7.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.3), `docs/PRDs/PRD-E0-fundacao.md` (M0.3, §5.3, §5.4, §9).

| Item | Registro |
|---|---|
| Conferência | Diff restrito ao escopo (`config.py`, `cli.py`, `__main__.py`, testes, README, `pyproject.toml`; `uv.lock` intacto); `uv sync --locked`, lint e formatação limpos; 74 passaram, cobertura 100%; `llm-memory --help` sai com 0 e `check` sem configuração com 1; `verificar_prd.py` e `verificar_portao.py` sem `FALHA`; mutações 62/62 mortas (relatado pelo subagente) |
| Por que não é aprovada por critérios | O subagente levantou que os textos internos do `argparse` (`usage:`, `options:`, mensagens de erro) ficam em inglês, contra a regra de idioma e ortografia do `CLAUDE.md`. É mudança de UI: vira **D-E0-7** (proposta: traduzir), que cabe ao responsável (SKILL.md §3, condição 4) |

Pendente: decisão do responsável sobre D-E0-7; depois, aprovação da M0.3.

---

## 12/12/2026 — E0: M0.3 (Configuração e CLI esqueleto) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação. Entrada ajustada depois da D-E0-7 (toda a saída da CLI em inglês): os números, os testes e as mutações abaixo são os da versão final.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 12/12/2026 "M0.2 aprovada por critérios", "M0.2 entregue" e "PRD E0 v1.0 e M0.1 aprovados"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, §3, §4, §5.1 a §5.5, M0.3, D-E0-3, D-E0-4, riscos da §10, anotações `*M0.2:*`, achados 14 e 17), `docs/PRDs/PRD_memoria-llm.md` (RF-27), `pyproject.toml`, `tests/test_package.py`, `src/llm_memory/__init__.py`, `mutar_m0_2.py` (rascunho, script-modelo).

Nenhum custo real: sem API, sem rede, nenhum segredo lido.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M0.3.1 | `src/llm_memory/config.py`: `ConfigError` (mensagens em inglês, D-E0-7), `Config` (`frozen`, `home: Path`), `find_repo_root`, `load(environ=None, repo_root=None)` |
| M0.3.2 | `src/llm_memory/cli.py` (`main`, `argparse`, quatro subcomandos; ajuda, descrições e mensagens em inglês, D-E0-7), `src/llm_memory/__main__.py`, `[project.scripts] llm-memory = "llm_memory.cli:main"` no `pyproject.toml`; `uv sync` reinstalou o pacote |
| M0.3.3 | `README.md` em português (cita a mensagem "not implemented (E1–E4)" e a saída da CLI em inglês); `readme = "README.md"` no `pyproject.toml` |
| M0.3.4 | Mutação das regras das §5.3 e §5.4: 62/62 mortas |
| Testes | `tests/test_config.py` (37 testes), `tests/test_cli.py` (35 testes) |

### Evidências (critérios da M0.3)

| Critério | Teste e resultado |
|---|---|
| Config: ausente, vazia, relativa, raiz, dentro (inclusive com caixa diferente), válida | `test_load_rejects_missing_variable`, `test_load_rejects_empty_or_blank_variable`, `test_load_rejects_relative_home`, `test_load_rejects_home_equal_to_repo_root`, `test_load_rejects_home_inside_repo`, `test_load_rejects_home_inside_repo_case_insensitive`, `test_load_accepts_valid_home_outside_repo`: todos verdes; a mensagem de cada recusa nomeia `LLM_MEMORY_HOME` (`test_load_error_messages_name_the_variable`) |
| CLI: `--version`, `--help`, subcomandos com config válida (2) e inválida (1), sem subcomando | `test_main_version_prints_package_version_and_exits_zero`, `test_main_help_lists_the_four_subcommands_and_exits_zero`, `test_subcommand_with_valid_config_returns_2_and_reports_not_implemented[ingest\|consolidate\|check\|serve]`, `test_subcommand_with_missing_config_returns_1_and_reports_the_variable[...]`, `test_main_without_subcommand_prints_help_and_returns_2` |
| Cobertura ≥ 90%; lint e formatação limpos | 74 passaram, 0 pulados, 0,8 s; cobertura total 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); `ruff check` limpo; `ruff format --check`: 16 arquivos já formatados |
| Todas as mutações mortas | 62/62 mortas |

- **Mutações (62/62 mortas, refeitas após a D-E0-7):** script `<rascunho>/mutar_m0_3.py`, saída completa em `mutar_m0_3.saida.txt` (mesma pasta); a versão anterior à D-E0-7 está em `mutar_m0_3_v1.py` e `mutar_m0_3_v1.saida.txt` (62/62 também). Cada mutação roda só os testes do módulo afetado (`tests/test_config.py` ou `tests/test_cli.py`), com `uv run --no-sync` e sem `.pyc`; restauração byte a byte e suíte verde depois. `config.py` (27): ausente, vazia, só espaços, relativa, igual à raiz, dentro, sem `normcase`, sem `resolve()` (home e raiz), prefixos `\\?\` e `\\?\UNC\`, irmão com mesmo prefixo, as 6 mensagens sem o nome da variável, criação de pasta, leitura de `ANTHROPIC_API_KEY`, exposição de outra variável, `os.environ` ignorado, `Config` mutável, descoberta da raiz, marcador, ancestral mais distante, raiz não encontrada sem erro. `cli.py`/`__main__.py` (31): `--version` (valor e remoção), `--help` (remoção no programa e nos subcomandos, e cada um dos quatro subcomandos ausente na lista), código 0 para cada subcomando com config válida, código de "não implementado", mensagem em `stdout`, sem nome do comando, sem "(E1–E4)", sem `load()`, código de config inválida (geral e por subcomando), mensagem do `ConfigError` em `stdout` ou ausente, sem subcomando (código 0, sem ajuda, ajuda em `stdout`, config avaliada antes), `argv` ignorado, UTF-8 de `stderr`, `__main__` sem `SystemExit`. `pyproject.toml`/README (4): `[project.scripts]` removido ou apontando para outro destino, `readme` removido, `README.md` ausente.
- **Suíte:** lint e formatação limpos; 74 passaram, 0 pulados, 0,8 s; cobertura total 100%. `uv sync --locked` e `uv lock --check` ok: `uv.lock` inalterado (o script e o `readme` não entram no lock). `uv run llm-memory --help` e `uv run python -m llm_memory --help`: código 0; `llm-memory check` sem `LLM_MEMORY_HOME`: código 1; com ela válida: código 2.

### Decisões de implementação e desvios

Todos são refinos `*M0.3:*` nas §5.1, §5.2, §5.3 e §5.4 do PRD, sem mudar regra decidida:

- **Raiz do repositório (§5.3):** primeiro ancestral de `config.py` com `pyproject.toml`; ausente = `ConfigError`. `repo_root` e `environ` injetáveis em `load()`. Numa instalação fora do clone, a raiz não é achada e a CLI sai com código 1 (erro explícito, sem fallback).
- **Prefixo `\\?\` (§5.3, risco da §10):** o `resolve()` do Windows o mantém (medido: `\\?\C:\...\dados` continua com o prefixo), o que deixaria passar uma pasta dentro do repositório; é removido antes de comparar. A comparação usa texto com `normcase`, porque a comparação de `Path` no Windows já ignora a caixa e esconderia a mutação da regra.
- **Valor da variável não é aparado:** só a checagem de vazio ignora espaços.
- **`--version` imprime só a versão; sem subcomando a ajuda vai para `stderr` (§5.4):** o PRD não diz o fluxo de saída da ajuda; código 2 indica erro de uso.
- **UTF-8 forçado em `stderr` (§5.4):** sem isso, com a saída redirecionada, o Python do Windows usa a página de código ANSI (medido: acentos saíam como bytes cp1252); regra do `CLAUDE.md`. Depois da D-E0-7, `stdout` só leva texto em inglês e deixou de ser reconfigurado; `stderr` continua porque leva o travessão de "E1–E4" e o caminho do usuário (pode ter acento). Coberto por `test_output_is_utf8_when_redirected` e `test_error_message_with_non_ascii_path_is_utf8_when_redirected`.
- **D-E0-7 (toda a saída da CLI em inglês):** ajuda padrão do `argparse` com descrições em inglês, `commands`/`COMMAND`, "`<command>`: not implemented (E1–E4)" e as seis mensagens do `ConfigError` em inglês, todas com `LLM_MEMORY_HOME`; os textos do `argparse` não foram traduzidos. README, PRDs e WORKLOG seguem em português. Anotado como `*M0.3 (D-E0-7):*` nas §5.3 e §5.4 do PRD.
- **Não feito (fora da M0.3):** `llm.py`, `mcp_server.py`, criação da pasta de dados (E1), leitura de `ANTHROPIC_API_KEY` (E2).

### Pendente

- Aprovação da M0.3.
- Próximo: M0.4 (Ensaio do zero e encerramento).

---

## 12/12/2026 — E0: M0.2 (Projeto e ferramentas) — aprovada por critérios

**Branch:** `e0/fundacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.2), `docs/PRDs/PRD-E0-fundacao.md` (Status, M0.2, D-E0-1, D-E0-2, D-E0-5, D-E0-6), `docs/PRDs/PRD_memoria-llm.md` (situação das etapas).

**Implementação:** subagente Sonnet (esforço high), nenhuma rodada de correção; conferência dos critérios e commits pelo orquestrador. Submilestones e evidências: entrada "M0.2 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M0.2 é intermediário (nem a M0.1 nem o último) |
| Tudo atendido | M0.2.1 a M0.2.3 e os 3 critérios com evidência (entrada abaixo) |
| Suíte limpa | `uv sync --locked`, `ruff check` e `ruff format --check` limpos; 2 passaram, 0 pulados, 0,10 s; cobertura 100% (meta 90%); mutações 19/19 mortas (relatado pelo subagente; reexecutadas só no último milestone). `git ls-files --eol`: 14 arquivos, todos `i/lf`, exceto os 4 `__init__.py` vazios (`i/none`, sem texto e sem `\r`) |
| Nada a decidir | Nenhuma D-E0 aberta. Refinos `*M0.2:*` sem mudar regra decidida: `__main__.py` e `[project.scripts]` ficam para a M0.3.2 (dependem do `cli`); `readme` só na M0.3.3 (`uv_build` recusa arquivo ausente). A `description` do `pyproject.toml` é texto livre do subagente, sem especificação no PRD |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M0.2`: sem `FALHA` |
| Publicação | Commits `6e0c87d` (código) e o de documentação desta aprovação |

Próximo: M0.3 (Configuração e CLI esqueleto), delegada a subagente novo na mesma tarefa.

---

## 12/12/2026 — E0: M0.2 (Projeto e ferramentas) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 12/12/2026 e 11/12/2026 "M0.1"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, §3, §4, §5.1, §5.2, M0.2, D-E0-1, D-E0-2, D-E0-5, D-E0-6, achados 9 a 18), `pyproject.toml` e `.gitignore` do projeto descartável da M0.1 (rascunho).

Nenhum custo real: sem API; rede só para o `uv sync` (pacotes de desenvolvimento).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M0.2.1 | `pyproject.toml` (`llm-memory` 0.1.0, `requires-python >=3.12`, `dependencies = []`, `uv_build`, grupo `dev`, ruff, pytest com cobertura ≥ 90%), `.python-version` (`3.13`), `uv.lock` (10 pacotes), `.gitignore`, `.gitattributes` |
| M0.2.2 | `src/llm_memory/__init__.py` (`__version__ = "0.1.0"`) e `storage`, `ingestion`, `consolidation`, `read` (só `__init__.py`) |
| M0.2.3 | `tests/test_package.py` (2 testes): `test_package_imports_all_subpackages` e `test_version_matches_pyproject` |

### Evidências (critérios da M0.2)

| Critério | Teste e resultado |
|---|---|
| `uv sync` do lock, lint e formatação limpos | `.venv` apagada e `uv sync --locked`: 10 pacotes, sem erro; `uv lock --check` ok; `ruff check`: "All checks passed!"; `ruff format --check`: "10 files already formatted" |
| `uv run pytest` verde; `i/lf` | 2 passaram, 0 pulados, 0,14 s; cobertura 100%. Arquivos novos (11): 0 bytes `\r`; `git check-attr text eol`: `auto` e `lf`; `git ls-files --eol` (3 arquivos versionados): `i/lf`. O `i/lf` dos novos fica para o orquestrador após o commit |
| Nenhuma dependência de produção | `dependencies = []`; `anthropic` e `mcp` ausentes do `pyproject.toml` e do `uv.lock` (0 ocorrências) |

- **Mutações (19/19 mortas):** script `<rascunho>/mutar_m0_2.py`, saída completa em `mutar_m0_2.saida.txt` (mesma pasta). Sem cada subpacote (pasta removida, 4) ou sem o `__init__.py` dele (4), `test_package_imports_all_subpackages` falha; com `__version__` = `9.9.9`, `test_version_matches_pyproject` falha; com um módulo não coberto, `--cov-fail-under=90` reprova (e sem a opção o mesmo cenário passa: controle); sem o marcador `slow` registrado, `--strict-markers` reprova (e com ele passa: controle); 6 regras do ruff (E501 com `line-length = 100`, I, UP, B, SIM, F) reprovam código de prova. Código restaurado; suíte verde depois. Incluem-se 2 controles, que provam a regra como causa. Na primeira rodada o script deixou `.pyc` velho depois de restaurar a versão (mesmo tamanho, mesmo segundo): corrigido com `PYTHONDONTWRITEBYTECODE` e limpeza de `__pycache__`; a saída guardada é da rodada corrigida.
- **Suíte:** lint e formatação limpos; 2 passaram, 0 pulados, 0,14 s; cobertura total 100%; `llm_memory` 100%.

### Decisões de implementação e desvios

- **`[project.scripts]` e `__main__.py` ficam para a M0.3.2:** dependem do módulo `cli`. Anotado como `*M0.2:*` nas §5.1, §5.2 e §5.4 do PRD, sem apagar o texto original. A "Árvore" da §5.1 e o item "script `llm-memory`" ficam completos na M0.3.2.
- **Sem `readme` no `pyproject.toml`:** o README é da M0.3.3; testado no rascunho que `uv build` falha com `readme = "README.md"` sem o arquivo. Entra na M0.3.3 (`*M0.2:*` na §5.2).
- **Sem `authors`** (achado 13); `description` em português, escrita pelo subagente, é texto livre e pode ser trocada.
- **Teste de importação exige `__file__`:** sem isso, uma pasta sem `__init__.py` seria pacote de espaço de nomes e passaria.
- **Não feito (fora da M0.2):** `config.py`, `cli.py`, `__main__.py`, `README.md`, `[project.scripts]` (M0.3).

### Pendente

- Aprovação da M0.2 (verificar `i/lf` com `git ls-files --eol` depois do commit).
- Próximo: M0.3 (Configuração e CLI esqueleto).

---

## 12/12/2026 — PRD E0 v1.0 e M0.1 aprovados

**Branch:** `e0/fundacao`. Commit: `docs(e0): PRD da fundação e M0.1 (reconhecimento) aprovada`.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `docs/PRDs/PRD_memoria-llm.md`, `WORKLOG.md`.

O responsável: “aprovado”.

| Item | Registro |
|---|---|
| PRD E0 | v1.0; `[x]` na M0.1 (submilestones, critérios e linha de aprovação); Status |
| PRD mãe | v1.3: cabeçalho, Histórico e "Situação das etapas" |
| Portão | Aberto: M0.2 a M0.4 podem ser implementadas |

Pendente: nome do responsável para os cabeçalhos. Próximo: M0.2 (Projeto e ferramentas).

---

## 11/12/2026 — PRD E0: M0.1 (reconhecimento) — entregue

**Branch:** `e0/fundacao`. Sem commit: o PRD entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `WORKLOG.md`, skill `prd-etapas`.

Pedido do responsável: ao ouvir "Implemente a E0" com o portão fechado, escolheu "Rodar a M0.1 agora" (revoga o "não rode m0.1" de antes).

| Item | Registro |
|---|---|
| Python | `uv python install 3.13 3.12` em 6 s: 3.13.18 e 3.12.16; `sqlite3` 3.53.1 nas duas |
| `uv init --package --build-backend uv` | Gera só `.gitignore`, `.python-version`, `README.md`, `pyproject.toml`, `src/<nome>/__init__.py`; `requires-python >=3.13`; **copia nome e e-mail do git para `authors`** (a M0.2 omite) |
| Versões | `ruff 0.17.7`, `pytest 9.2.0`, `pytest-cov 7.1.0`; só registro: `anthropic 2.20.0`, `mcp 2.3.0` |
| Repositório | Intocado (`git status`); projeto descartável no rascunho da sessão |
| PRD E0 | v0.3: §2.3 (achados 9 a 18), evidências nos submilestones, §5.2 |

Pendente: aprovação do PRD e da M0.1 pelo responsável; nome do responsável para os cabeçalhos.

---

## 11/12/2026 — PRD E0: D-E0-1 a D-E0-6 decididas (v0.2)

**Branch:** `e0/fundacao`. Sem commit: o PRD entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `WORKLOG.md`.

O responsável: “aprovo, não rode m0.1”.

| Item | Registro |
|---|---|
| D-E0-1 a D-E0-6 | Decididas como propostas (Python do `uv` 3.13 + suíte em 3.12; `.gitattributes` LF; `argparse`; `LLM_MEMORY_HOME` sem padrão; `anthropic` e `mcp` só na E2/E4; sem *hook* de pré-commit) |
| M0.1 | **Não executada** por ordem do responsável; portão da E0 segue fechado (M0.1 não aprovada) |
| PRD E0 | v0.2: Status e coluna "Proposta padrão" das seis decisões |

Pendente: execução e aprovação da M0.1 (ou dispensa explícita do responsável); nome do
responsável para os cabeçalhos.

---

## 11/12/2026 — PRD E0 Fundação (rascunho)

**Branch:** `e0/fundacao` (criada a partir de `feat/memoria-llm`, `f4272ca`). Sem commit: o PRD
entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD_memoria-llm.md` (inteiro), `WORKLOG.md`,
skill `prd-etapas` (`references/modelo-prd-etapa.md`).

Medições sem custo e sem rede: `uv --version`, `uv python list --only-installed`,
`git config core.autocrlf`, `sqlite3.sqlite_version`, `reg query … LongPathsEnabled`.

| Achado | Medição |
|---|---|
| 1 `uv` | 0.13.7 |
| 2–3 Python | Só CPython 3.13.14 da Microsoft Store; nenhum 3.12 |
| 4 Ferramentas | `ruff` e `pytest` ausentes |
| 5 Fim de linha | `core.autocrlf=true` |
| 6 Caminhos longos | `LongPathsEnabled = 0`; raiz do repositório com 59 caracteres |
| 7 SQLite | 3.50.4 |

### Entregue

- `docs/PRDs/PRD-E0-fundacao.md` v0.1: objetivo, achados 1–8, escopo, especificação (ferramentas,
  configuração, CLI esqueleto), milestones M0.1–M0.4, DoD, decisões D-E0-1 a D-E0-6 com proposta.
- PRD mãe v1.1: §13.4 com a E0 em rascunho.

### Pendências e observações

- Aprovação do PRD da E0 (= aprovação da M0.1 depois de executada); decisões D-E0-1 a D-E0-6.
- Nome do responsável para os cabeçalhos.

---

## 11/12/2026 — PRD mãe aprovado (v1.0)

**Branch:** `feat/memoria-llm`. Commit: `docs: PRD mãe do memoria-llm aprovado (v1.0)`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD_memoria-llm.md` (inteiros).

O responsável, sobre o PRD mãe v0.3: “Aprovo”.

| Item | Registro |
|---|---|
| PRD mãe | v1.0: Versão, Status, Histórico e §13.4 ("Aprovado") |
| Git | Primeiro commit do repositório (PRD mãe e WORKLOG) |

Pendente: nome do responsável para o cabeçalho. Próximo: PRD da E0 (Fundação).

---

## 11/12/2026 — PRD mãe: D23 e D24 decididas (v0.3)

**Branch:** `feat/memoria-llm`. Sem commit: o PRD mãe segue aguardando aprovação.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entradas de 11/12/2026),
`docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §13.4, §15).

O responsável, sobre a proposta da D23: “teste rodando local”; sobre a da D24: “sim”.

| Item | Registro |
|---|---|
| D23 | Decidida como proposta: sem remoto e sem CI por ora; suíte local no Windows |
| D24 | Decidida como proposta: `uv`, `ruff`, `pytest`, Python 3.12 ou superior |
| PRD mãe | v0.3: cabeçalho, histórico, §13.4 e §15 (D23 e D24 movidas para "Tomadas") |

Pendente: aprovação do PRD mãe; nome do responsável para o cabeçalho.

---

## 11/12/2026 — PRD mãe: D18 decidida (v0.2)

**Branch:** `feat/memoria-llm`. Sem commit: o PRD mãe segue aguardando aprovação.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada "PRD mãe (rascunho)"),
`docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §6, §13.4, §15).

O responsável: “haiku como padrão para extrair gatilhos e intitular memoria, sonnet para consolidar”.

| Item | Registro |
|---|---|
| D18 | Decidida com a variante do responsável: Haiku 5.5 (`claude-haiku-5-5`) na extração de `trigger`s e `title`s; Sonnet 5.5 (`claude-sonnet-5-5`) na `consolidation`; ambos configuráveis. Proposta original: Sonnet 5.5 nas duas |
| PRD mãe | v0.2: cabeçalho, histórico, §6, §13.4 e §15 (D18 movida para "Tomadas") |

Pendente: aprovação do PRD mãe; nome do responsável para o cabeçalho.

---

## 11/12/2026 — PRD mãe (rascunho)

**Branch:** `feat/memoria-llm` (repositório criado nesta tarefa, sem commits). Sem commit: aguarda
aprovação.

**Documentos abertos antes da tarefa:** skill `prd-etapas` (`SKILL.md`,
`references/modelo-prd-mae.md`, `references/modelo-worklog.md`, `scripts/verificar_prd.py`);
`../metodologia_memoria_projetos/00_README.md` (inteiro) e os títulos de seção de
`01_PRINCIPIOS_E_ARQUITETURA.md`, `04_METODO_DE_TRABALHO_RESUMIVEL.md` e
`05_GOVERNANCA_CONTINUA.md`; a sessão de desenho da arquitetura de 09 a 11/12/2026.

Nenhum custo real: só leitura e escrita de documentos.

O responsável: “crie o prd”.

Parâmetros respondidos pelo responsável antes da escrita: pasta nova irmã (`memoria-llm`), Python,
servidor MCP + API da Anthropic, projeto independente da metodologia.

### Entregue

- `docs/PRDs/PRD_memoria-llm.md` v0.1: problema e objetivos (O1–O5), diagnóstico com evidências
  (M1–M6), requisitos RF-01 a RF-28 e RNF-01 a RNF-08, arquitetura (fluxo, pastas, modelo de
  dados), `consolidation`, leitura, integridade e `recovery`, plano E0–E5, riscos R1–R7, decisões
  tomadas D1–D16 e em aberto D17–D25.
- Repositório `git` em `gestao-projetos/memoria-llm`, branch `feat/memoria-llm`.

### Pendências e observações

- Aprovação do PRD mãe.
- Nome do responsável para o cabeçalho do PRD.
- Decisões em aberto: D23 e D24 são necessárias na E0; D18–D20 na E2.
- Próximo passo depois da aprovação: PRD da E0 (Fundação), a aprovar antes de qualquer código
  (Portão da skill).

---
