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

