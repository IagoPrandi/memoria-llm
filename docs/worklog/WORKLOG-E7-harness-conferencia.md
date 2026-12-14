# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 14/12/2026 — E7: M7.5 (Ensaio real e encerramento) — entregue

**Branch:** `e7/harness-conferencia` (sem commit). **Documentos abertos:** `docs/PRDs/PRD-E7-harness-conferencia.md` (seção 2.4, achados 9 a 16; M7.5, §8 e D-E7-1 com notas e caixas desmarcadas), este `WORKLOG.md`. PRD mãe intocado.

**Custo real autorizado:** D-E7-1: US$ 1,00; `--max-cost-usd 0.95`; uma execução. O responsável: “sim, mantenha o juiz e rode o ensaio da M7.5”.

| Evidência | Resultado |
|---|---|
| `eval` (14 perguntas, 4 distratores) | Código 0, 578 s; 14 de 14 `result.json` |
| Custo | US$ 0,8104 (extração 0,0311; `consolidation` 0,3349; resposta 0,4035; juiz 0,0408); com o `ask` ≈ US$ 0,826 |
| Meta D-E7-6 | Atingida: (a) 0 regressões; (b) `agent_checked` 14 `correct` × `flat_dated` 14; `succession` 13; `agent` 14 |
| `agent` → `agent_checked` | 0 melhoraram, 0 pioraram, 14 iguais; limite 0 na leitura e 0 na conferência |
| Conferência à mão | Único não `correct`: `succession` em `69fee5aa` (37 em vez de 38), rótulo certo; 5 de outros tipos: 20 de 20 certos |
| O5 por resposta | US$ 0,0049 / 0,0099 / 0,0183 / 0,0057 (`succession` / `agent` / `agent_checked` / `flat_dated`); entrada 2297 / 4521 / 8115 / 2636 *tokens* |
| `ask` real | `c5e8278d`, `--date 2023-05-29`: código 0, 7001 + 115 *tokens*; `memory.db` com o mesmo hash |
| `llm-memory check` | Sem problemas nos 14 bancos |
| Suíte 3.12 / 3.13 | 1065 aprovados (105 s / 74 s), cobertura 100%; `ruff check` e `format --check` limpos |
| Credencial | 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saídas do ensaio (com `.db`) e `git log --all -p` |
| Escopo intocado | `git diff --stat feat/memoria-llm...HEAD` em ingestão, `consolidation`, armazenamento, leitura e MCP: vazio |

### Decisões de implementação e desvios

- Sem código, teste ou configuração alterados; só documentos.
- O `_s` baixado tem SHA-256 `d6f21ea9…c3a442`, igual ao registrado no WORKLOG da E6.
- Juiz mantido como está (decisão do responsável); nenhum rótulo das 5 de outros tipos precisou de correção.
- `ask` custou ≈ US$ 0,015 pela tabela de preço implícita do `eval` (não medido pela API).
- Ressalva: em `69fee5aa` a `agent_checked` hesita no total e ainda assim foi rotulada `correct`.

### Pendente

- Aprovação da M7.5 e assinatura da Definition of Done (§8) pelo responsável.
- Merge `--no-ff` e tag pelo responsável.
- PRD mãe: feito pelo orquestrador na revisão (v1.48: O3, RF-27, RF-29 novo, situação, resultado, lições e desvios da E7). Revisão do orquestrador: `summary.json` conferido (meta atingida); suíte inteira com os lentos 1065 passaram, 58 s, cobertura 100%; `ruff` limpo.

---


## 14/12/2026 — E7: M7.4 (Comando `ask` e documentação) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M7.4 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.3) |
| Tudo atendido | M7.4.1 a M7.4.3 e os 4 critérios com teste nomeado |
| Suíte limpa | Reexecutada: `ruff` limpo; 1065 passaram, 64 s; cobertura 100%; mutações 3/3 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E7 aberta. Data como `AAAA-MM-DDT00:00:00` e banco aberto com `Database.open(..., write=False)`: refinos `*M7.4:*` |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M7.4`: sem `FALHA` |
| Publicação | Commits `1a5c0b3` (código) e o de documentação desta aprovação |

**Branch:** `e7/harness-conferencia`. Sem push (não pedido).

**Documentos abertos antes da tarefa:** `CLAUDE.md`, PRD da E7 (§5.3, M7.4, D-E7-4/8/9), `cli.py`, `config.py`, `harness.py`, `storage/db.py`, testes de `serve`, `consolidate` e `config`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M7.4.1 | `ask QUESTION [--date]` em `cli.py`: `run_ask`, `EXIT_TURN_LIMIT = 7`, `today` injetável em `main` |
| M7.4.2 | `ANSWER_MODEL_VAR`, `DEFAULT_ANSWER_MODEL` e `load_answer_model` em `config.py`; o `eval` importa o padrão de lá |
| M7.4.3 | Ajuda de `ask` e `eval` (4 condições), epílogo com a variável nova, docstring do módulo |

### Evidências (critérios da M7.4)

| Critério | Teste e resultado |
|---|---|
| Só a resposta conferida em `stdout`; limite dá 7 com a fase | `test_ask_prints_only_the_checked_answer_and_a_usage_line`, `test_ask_at_the_turn_limit_exits_7_with_the_phase_and_no_answer`: passam |
| `--date` inválida é erro de uso; padrão é hoje | `test_ask_with_an_invalid_date_is_a_usage_error`, `test_ask_without_a_date_gives_the_harness_todays_local_date`: passam |
| Não grava no banco | `test_ask_does_not_change_the_database`: bytes e lista de arquivos iguais |
| Modelo de `LLM_MEMORY_ANSWER_MODEL` | `test_ask_uses_the_answer_model_variable_with_sonnet_as_default`: passa |

- **Mutações:** 3/3 mortas; lista `C:/Users/iagoo/AppData/Local/Temp/claude/s/935828897746/scratchpad/m7_4/mutacoes_m7_4.json`.
- **Suíte:** lint e formatação limpos; 1065 passaram, 71,8 s; cobertura total 100%.

### Decisões de implementação e desvios

- `Store` só leitura: `Database.open(..., write=False)` já existia; `storage/` intocado.
- `--date` vira `AAAA-MM-DDT00:00:00` (anotado em §5.3); `load_models` ficou como era (devolve dois modelos), com `load_answer_model` à parte.
- A ajuda do `serve` cita `LLM_MEMORY_ANSWER_MODEL` (pedido do orquestrador), embora o `serve` não a use.

### Pendente

- M7.5 (ensaio real e encerramento): aguarda o responsável (juiz nas perguntas de outros tipos).

---

## 14/12/2026 — E7: M7.3 (Avaliação com a resposta conferida) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 1 rodada de correção do subagente: `suppress` de `DatasetError` removido).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M7.3 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.4) |
| Tudo atendido | M7.3.1 a M7.3.4 e os 5 critérios com teste nomeado |
| Suíte limpa | Reexecutada: `ruff` limpo; 1043 passaram, 65 s; cobertura 100%; mutações 6/6 mortas (relatado pelo subagente); `load_dataset` no *oracle* real: 500 de 500 registros, as 5 de valor anterior presentes |
| Nada a decidir | Nenhuma D-E7 aberta. `agent` sem turnos e chamadas (ficam em `agent_checked`, por fase): refino `*M7.3:*`. Texto do juiz para outros tipos: levado ao responsável antes da M7.5 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M7.3`: sem `FALHA` |
| Publicação | Commits `e4dbee4` (código) e o de documentação desta aprovação |

**Branch:** `e7/harness-conferencia`. Sem push (não pedido).

**Documentos abertos antes da tarefa:** `CLAUDE.md`, seção M7.3 e §5.4 do PRD da E7 (coladas pelo orquestrador), `evaluation/run.py`, `answer.py`, `judge.py`, `dataset.py`, `harness.py` (`Phase`, `HarnessAnswer`) e os testes de `eval`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M7.3.1 | `AGENT_CHECKED` e `CONDITIONS` na ordem de §5.4; uma chamada ao *harness* dá `agent` (`initial`, uso da leitura) e `agent_checked` (`final`, `limit`, `read`/`check` com turnos e `tool_calls`, uso e custo das duas fases); só `agent_checked` entra em `stages["answer"]`, no custo da pergunta e no teto; `result.json` sem `agent_checked` é `EvalError` |
| M7.3.2 | `label_d` no esquema do juiz, quatro respostas A a D, mapeamento por `CONDITIONS` |
| M7.3.3 | `load_knowledge_update` virou `load_dataset`: guarda perguntas de qualquer tipo; `default_ids` só *knowledge update*; `--question-id` procura em todas |
| M7.3.4 | `objective` (a: nenhuma `correct` do `agent` deixa de ser; b: `agent_checked` com ao menos tantos `correct` quanto a `flat_dated`), `changes` (improved, worsened, same, other), `limit` e custo por resposta; objetivo D-E6-9 removido |
| Testes | `test_run`, `test_judge`, `test_dataset`, `test_answer`, `test_cli_eval` atualizados; casos novos de limite em `read` e `check`, meta e retomada |

### Evidências (critérios da M7.3)

| Critério | Teste e resultado |
|---|---|
| Uma chamada ao *harness*; custo uma vez | `test_a_question_with_two_sessions_makes_exactly_10_calls_to_the_llm` e `test_result_json_has_the_fields_of_the_prd_and_the_cost_of_each_stage`: passam |
| Retomada com formato antigo é `EvalError` | `test_a_result_json_without_agent_checked_is_an_error_and_is_not_migrated`: passa; mutação morta |
| Meta nos casos limite | `test_one_regression_from_correct_fails_part_a_even_with_more_correct_than_flat_dated`, `test_one_correct_fewer_than_the_flat_dated_fails_part_b` e `test_the_objective_is_met_with_no_regression_and_as_many_correct_as_the_flat_dated` (empate passa): passam |
| Outro tipo por `id`; padrão só *knowledge update* | `test_question_id_loads_a_question_of_another_type_and_the_default_selection_does_not`: passa |
| `ruff`, formatação e suíte | limpos |

- **Mutações:** 6/6 mortas; lista `C:/Users/iagoo/AppData/Local/Temp/claude/s/935828897746/scratchpad/m7_3/mutacoes_m7_3.json`.
- **Suíte:** lint e formatação limpos; 1043 passaram, 64 s; cobertura total 100%.

### Decisões de implementação e desvios

- Custo por resposta do `agent`: uso da fase de leitura, só informativo; `agent_checked` traz a chamada inteira. A tabela avisa para não somar.
- "Melhorou" = deixou de ser e passou a ser `correct`; "piorou" = era `correct` e deixou de ser; "outra" = mudou entre dois rótulos não `correct`. Contam sobre todas as perguntas.
- `turn_limit` e `turns`/`tool_calls` saíram de `agent`: ficam em `agent_checked` (`limit`, `read`, `check`); o resumo traz `limit` com `read` e `check`.
- Registro fora do formato, de qualquer tipo, é `DatasetError` (correção da revisão: o `suppress` escondia erro; os 500 registros do *oracle* passam).
- Prompt do juiz mantido (fala de fato que mudou); pode precisar de ajuste para perguntas de outros tipos.

### Pendente

- M7.4 (comando `ask` e documentação), delegada a subagente novo.
---

## 14/12/2026 — E7: M7.2 (*Harness* com conferência) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M7.2 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.2) |
| Tudo atendido | M7.2.1 a M7.2.3 e os 5 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: `ruff` limpo; 1022 passaram, 60 s; cobertura 100%; mutações 6/6 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E7 aberta. Uso por fase: refino `*M7.2:*` exigido pela §5.4. Conferência ainda fora do custo do `eval`: estado intermediário que a M7.3 fecha com `agent_checked` (§5.4), sem ensaio pago antes |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M7.2`: sem `FALHA` |
| Publicação | Commits `84dd43f` (código) e o de documentação desta aprovação |

**Branch:** `e7/harness-conferencia`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** seção M7.2, §5.2, §5.4, §5.6 e D-E7-2 a D-E7-4 do PRD da E7; `evaluation/agent.py`, `evaluation/run.py` (trechos), `tests/evaluation/test_agent.py` e `test_run.py` (trechos).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M7.2.1 | `src/llm_memory/harness.py`: `answer(client, store, question, question_date)`, `HarnessAnswer` (`initial`, `final`, `limit`, `read` e `check` como `Phase` com turnos, `tool_calls` e *tokens*), `MAX_TURNS = 6`, `MAX_CHECK_TURNS = 4`, `CHECK` (texto de D-E7-3), `SYSTEM`, `TOOLS` |
| M7.2.2 | `evaluation/agent.py` e `tests/evaluation/test_agent.py` apagados; `run.py` chama o *harness* e grava a condição `agent` com as mesmas chaves (`answer` = `initial`; `turns`, `tool_calls`, *tokens* e custo da leitura; `turn_limit` = `limit == "read"`) |
| Testes | `tests/test_harness.py` (19 testes, `FakeClient`); roteiros de `tests/evaluation/test_run.py` e `tests/test_cli_eval.py` com um turno de conferência por pergunta |

### Evidências (critérios da M7.2)

| Critério | Teste e resultado |
|---|---|
| Toda resposta passa pela conferência | `test_every_answer_is_checked_the_second_request_carries_the_answer_and_the_check`, `test_an_idk_answer_is_checked_too` (passam) |
| Ferramentas na conferência | `test_tools_work_in_both_phases_and_each_phase_records_its_own_turns_and_calls`, `test_a_read_error_goes_back_as_an_error_result_and_the_loop_continues` (leitura e conferência) |
| Limite com a fase, nunca a inicial como final | `test_the_read_limit_leaves_initial_and_final_empty_and_makes_no_seventh_call`, `test_the_check_limit_leaves_final_empty_never_the_initial_answer` |
| Nada grava; `ingest_event` não é oferecida | `test_the_database_does_not_change_and_ingest_event_is_never_offered`, `test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones` |
| Lint, formatação, suíte, cobertura | ver abaixo |

- **Mutações:** 6/6 mortas; lista `C:/Users/iagoo/AppData/Local/Temp/claude/s/935828897746/scratchpad/m7_2/mutacoes_m7_2.json`.
- **Suíte:** lint e formatação limpos; testes: 1022 passaram, 0 desmarcados, 59 s; cobertura total 100%; `harness.py` 100%.

### Decisões de implementação e desvios

- `HarnessAnswer` guarda turnos, `tool_calls` e *tokens* por fase (`read`, `check`), anotado como refinamento em §5.2: a M7.3 registra `agent` com os *tokens* da leitura e `agent_checked` com o total.
- Até a M7.3, as chamadas da conferência acontecem no `eval` mas não entram em `calls`, `stages` nem no custo do `summary.json`; o teto de custo do `eval` não as vê. A M7.3 as registra em `agent_checked`.
- `tests/test_cli_eval.py` ganhou um turno de conferência no roteiro (18 chamadas para 2 perguntas, antes 16); em `test_run.py` o índice da `flat_dated` nas chamadas de resposta passou de 3 para 4.

### Pendente

- M7.3 (avaliação com a resposta conferida), delegada a subagente novo na mesma tarefa.

---

## 14/12/2026 — E7: M7.1 (reconhecimento) entregue e aprovada; implementação retomada

**Branch:** `e7/harness-conferencia`. Commit `docs(e7): PRD da harness-conferencia e M7.1 (reconhecimento) aprovada`, sem push (não pedido).

**Documentos abertos antes da tarefa:** Status, §1, §2, §3, §5 a §9 do PRD da E7; cabeçalho e situação das etapas do PRD mãe; topo do WORKLOG.

O responsável: “implemente e7” e “e7 foi aprovado”.

| Item | Registro |
|---|---|
| Dados | `longmemeval_oracle.json` baixado de novo no rascunho (o anterior foi apagado): 15.388.478 bytes, SHA-256 `821a2034…38620c`, igual ao da E5a |
| M7.1.1 | 5 confirmadas, trechos abaixo; `6456829e` fora (contagem inicial sem valor que a substitua; resposta é soma) |
| M7.1.2 | D-E7-5: 9 de *knowledge update* (posições 5, 54–60 e 63 entre as 78, na ordem do arquivo) e as 5 abaixo |
| Custo | Nenhum; nenhum dado do LongMemEval no repositório |

Evidências (falas do usuário):
- `c5e8278d` (esperado: Johnson): “my old name was Johnson, but now it's Winters”.
- `5d3d2817` (esperado: *marketing specialist at a small startup*): “my previous role as a marketing specialist at a small startup” e “my new role as a senior marketing analyst”.
- `dccbc061` (esperado: *a staunch atheist*): “my previous stance on spirituality - I used to be a staunch atheist”.
- `36580ce8` (esperado: *bronchitis*): “a bad case of bronchitis that I initially thought was just a cold”.
- `61f8c8f8` (esperado: 10 minutos): “I've done a 5K run last year, but it took me 45 minutes” e “recently finished a 5K in 35 minutes”.

Próximo: M7.2 (*harness* com conferência), delegada a subagente.

---

## 14/12/2026 — E7: PRD v1.0 aprovado; implementação suspensa

**Branch:** `e7/harness-conferencia`.

**Documentos abertos antes da tarefa:** Status e §9 do PRD da E7; cabeçalho e §13.4 do PRD mãe.

O responsável: “aprovado, concordo com as propostas da E7. não implemente e7”.

| Item | Registro |
|---|---|
| PRD | v1.0 aprovado; D-E7-1 a D-E7-9 decididas como propostas |
| Implementação | Suspensa por ordem do responsável: M7.1 não iniciada, `[ ]` mantido; portão fechado até nova ordem |
| PRD mãe | v1.46: cabeçalho, histórico e situação da E7 |

Próximo: retomar a E7 pela M7.1 só quando o responsável pedir.

---

## 14/12/2026 — E7: PRD harness-conferencia (rascunho)

**Branch:** `e7/harness-conferencia` criada a partir de `feat/memoria-llm`. Sem commit: o PRD vai para o git com a aprovação da M7.1.

**Documentos abertos antes da tarefa:** `references/modelo-prd-etapa.md` e `modelo-worklog.md` §6; `src/llm_memory/evaluation/agent.py` (inteiro), trechos de `cli.py`, `config.py`, `evaluation/run.py`, `judge.py` e `dataset.py`; cabeçalho, §2, §13 e §15 do PRD mãe.

O responsável: “sim, escreva o PRD da E7”.

### Entregue
- `docs/PRDs/PRD-E7-harness-conferencia.md` v0.1: objetivo, achados 1–6, escopo, especificação (`harness.py`, `ask`, `eval` com `agent_checked`), 5 milestones, D-E7-1 a D-E7-9 propostas, riscos.
- PRD mãe v1.45: E7 no plano e no fluxograma, situação “PRD em rascunho”; D19 → D-E7-1, D22 → D-E7-6, D-E6-8 → D-E7-5.

### Medições que sustentam o PRD (sem custo; scripts descartáveis no rascunho)
- 14 perguntas inéditas de *knowledge update*, todas de valor atual; as 12 de valor anterior já usadas; 6 candidatas de valor anterior em *single-session-user* e *multi-session*.
- Custo previsto ≈ US$ 0,068 por pergunta (14 ≈ US$ 0,95), pelos números da E6.

### Pendências e observações
- Aprovação do PRD; decisões D-E7-1 a D-E7-9 (as da M7.1: D-E7-5).
- Nenhum código da E7 antes da aprovação.
