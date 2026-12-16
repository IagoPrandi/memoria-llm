# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 15/12/2026 — fix(e9): custo por event no result.json — entregue

Branch `e9/escala`, sem commit. Subagente Sonnet.

**Problema.** A meta (a) de D-E9-7 (custo da `consolidation` por `event` nas 50 últimas vs. 50 primeiras sessões acima de 60 `head`s) e o custo por faixa de `head`s (M9.7.3) não podiam ser medidos: o `result.json` guardava só os totais por etapa e `_run_question` descartava o valor de cada `event`.

**Arquivos alterados.**
- `src/llm_memory/evaluation/run.py`: `per_event` no `result.json` (`event_id`, `heads_before`, `extraction` e `consolidation` com `calls`, `input_tokens`, `output_tokens`, `cost_usd`); `per_event` em `SCALE_KEYS` (formato antigo recusado, sem migração); resumo com `consolidation_cost_growth` (por pergunta: `events_above_threshold`, `first_mean`, `last_mean`, `ratio`, `within_limit`; `None` com menos de 100 `event`s acima de 60) e `cost_by_heads` (faixas 0-60, 61-300, 301-600, 601-900, 901+: `events`, `cost_per_event`, `input_tokens_per_event`); linhas novas em `format_summary`. `heads_before` é medido antes da ingestão do `event` (`len(store.heads_list())`), sem a `memory` que ele cria.
- `tests/evaluation/test_run.py`, `tests/evaluation/test_scale_rehearsal.py`; `README.md` (não versionado).
- Esquema SQLite, prompts, chamadas e `cli.py` intactos (a ajuda da CLI não descreve o resumo).

**Testes novos (7, mais `per_event` na parametrização do formato antigo).** Soma de `per_event` igual aos `stages`; razão da meta (a) com limiar exclusivo, janelas e `None`; custo zero nos primeiros; faixas com limites inclusivos; texto do resumo; `heads_before` 0..209 e razão 1,00 no ensaio sem custo.

**Suíte.** 1325 aprovados, 13 desmarcados (`slow`), 52 s, cobertura 100%. `ruff check` e `ruff format --check` limpos.

**Mutações.** 2/2 mortas (recusa sem `per_event`; soma de `per_event` da extração contra `stages`). Lista: `C:/Users/iagoo/AppData/Local/Temp/claude/s/264523812932/scratchpad/mutacoes_fix_m9_7.json`.

**Questões abertas.** (1) `heads_before` conta os `head`s antes de ingerir o `event`, o que equivale aos elegíveis da `consolidation`; contar depois da ingestão somaria 1. (2) Razão `None` também quando o custo médio dos 50 primeiros é zero. (3) A meta (a) conta os 50 últimos entre os `event`s acima de 60 `head`s, não os 50 últimos de toda a amostra (iguais com `head`s não decrescentes). (4) A meta é medida por pergunta; não há agregado entre perguntas.

---

## 15/12/2026 — E9: M9.7 (ensaio real, piloto) — entregue

Branch `e9/escala`, sem commit. Documentos abertos: PRD E9 (M9.7, D-E9-6, D-E9-7, §8), `eval --help`, `evaluation/run.py`. Implementação: subagente Sonnet, esforço medium. Nenhum código, teste, configuração ou dado alterado. Só a pergunta `1e043500` (piloto autorizado, teto US$ 6).

| Item | Resultado |
|---|---|
| Comando | `llm-memory eval <longmemeval_m> --out <rascunho>/ensaio_m9_7 --max-cost-usd 6 --question-id 1e043500 --full-sessions --sample-sessions 170 --conditions agent,agent_checked,flat_dated,compacted,raw_truncated`; saída 0 |
| Tempo | 1682 s (28 min) |
| Entrada | 170 sessões (170 `event`s), contexto bruto 1.784.711 caracteres, 594.904 *tokens* estimados; 904 `head`s; 4 resumos da compactação |
| Gasto (US$) | extração 0,2096; `consolidation` 1,6593; respostas 0,5068; juiz 0,0030; compactação 1,3974; **total 3,7762** |
| Chamadas | extração 275, `consolidation` 275 (1,6 por `event`: a busca entrou), respostas 7, juiz 1 |
| `agent` | correct, "Summer Vibes", 3475 *tokens* de entrada (parte da leitura, dentro do `agent_checked`) |
| `agent_checked` | correct, "Summer Vibes" (abriu a memória 146 e a conversa), 12.744 *tokens*, US$ 0,0279 |
| `flat_dated` | correct (rodou), 61.152 *tokens* estimados, 68.096 de entrada, US$ 0,1365 |
| `compacted` | correct, 18.631 estimados, 20.188 de entrada, 3 sessões após 4 resumos, US$ 0,0407 |
| `raw_truncated` | abstained ("I don't know"), 149.277 estimados, 42 sessões, 150.710 de entrada, US$ 0,3018 |
| Meta (b) | atendida: 12.744 <= 30.000 |
| Meta (c) | atendida: `agent_checked` 1 correct >= `compacted` 1, `flat_dated` 1, `raw_truncated` 0 |
| Meta (a) | **não medida**: `result.json` e `memory.db` só guardam totais por etapa, sem custo ou *tokens* por `event`; as primeiras e últimas 50 sessões não se separam |
| Custo por faixa de `head`s | **não medido** pelo mesmo motivo. Aproximação: `consolidation` média US$ 0,0098 por `event` com `head`s de 0 a 900 (E8: US$ 0,0401 só até 539); a busca entrou no `event` 13 (>60 `head`s); `head`s no `event` 50: 260, 100: 542, 170: 900 |
| Suíte inteira | 1330 aprovados em 90 s, cobertura 100% (só Windows local; sem `.github/workflows`, D23: sem CI remoto) |
| Segredos (valor real da chave) | 0 no repositório (117 arquivos), 0 na pasta de saída, 0 no log, 0 em `git log --all -p`; `.env` não rastreado |
| SHA-256 do conjunto | `9d79e552...eacee495f`, igual ao esperado |

Direção com 1 pergunta: a memória acertou com 12,7 mil *tokens* por resposta, 5 vezes menos que `flat_dated` e 12 vezes menos que `raw_truncated`; o custo de ingestão (US$ 1,87) supera o da compactação (US$ 1,40). Proposta, sem aplicar: gravar `input_tokens`, `output_tokens` e o número de `head`s por `event` no `result.json` para medir (a) e a faixa de `head`s numa próxima rodada.

### Pendente

- Aprovação da M9.7 e assinatura da DoD pelo responsável (desvio da meta (a) a aceitar ou a medir).
- M9.7.2: `4f54b7c9` e `gpt4_b5700ca9`, ***Pendente de nova autorização do responsável***.
- Push, CI, merge `--no-ff`, tag e PRD mãe: ***Pendente de autorização do responsável***.

---

## 15/12/2026 — E9: M9.6 (integração e documentação operacional) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M9.6 é o penúltimo (intermediário) |
| Subagente | `effort` medium: integração e documentação, especificação fechada (D-E9-16, D-E9-17) |
| Tudo atendido | M9.6.1 a M9.6.4 e os 4 critérios com teste nomeado |
| Suíte limpa | Reexecutada pelo orquestrador: 1317 passaram, 13 desmarcados (`slow`), 68 s; cobertura 100%; mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Refinos `*M9.6:*`: `agent` e `agent_checked` obrigatórias em `--conditions` (saem da mesma chamada do *harness*; o ensaio de D-E9-6 usa as duas); `answer_session_ids` conferida em todo registro com `--full-sessions` (o `_m` a tem em todos) |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M9.6`: sem `FALHA` |
| Publicação | Commits de código e de documentação, sem push (não pedido); `README.md` atualizado, mas fora do git (não rastreado) |

Próximo: M9.7 (piloto pago, teto de US$ 6), só com autorização do responsável.

**Branch:** `e9/escala`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `README.md`, `docs/PRDs/PRD-E9-escala.md` (só o cabeçalho, §5.5 e a M9.6), `src/llm_memory/cli.py`, `evaluation/run.py`, `answer.py`, `dataset.py`, `harness.py`, `consolidation/candidates.py` e os testes de `eval`, de `run` e do conjunto em escala.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M9.6.1 | Ajuda da CLI (geral, `serve` e `eval`, com exemplo do `_m` e limiares) e README (seção Escala, opções do `eval`, custo ≈ US$ 4,2 por pergunta, teto do piloto US$ 6) |
| M9.6.2 | `tests/evaluation/test_scale_rehearsal.py`: `run_eval` com as 6 condições num histórico sintético de 210 `event`s (≈ 2 s, fora do `slow`) |
| M9.6.3 | `--conditions` e `run_eval(conditions=…)`; `scale_conditions` removido; resumo sem `agent_plain` traz `changes` e `objective` nulos |
| M9.6.4 | `answer_session_ids` obrigatória com `--full-sessions` (`dataset._question`) |

### Evidências (critérios da M9.6)

| Critério | Teste e resultado |
|---|---|
| `--help` e ferramentas MCP citam `search_heads` | `test_the_help_of_eval_and_of_the_cli_cite_conditions_search_heads_and_the_thresholds`; `test_a_client_receives_the_new_instructions_and_read_tool_descriptions` |
| Nenhuma mensagem do ensaio passa do teto | `test_no_message_sent_to_the_fake_client_is_above_its_ceiling`: 210 `head`s; maior mensagem em *tokens* estimados: extração 1.798, `consolidation` 1.956, leitura 4.071, resumo 149.682, resposta do histórico 149.668, juiz 552; `flat_dated` `not_run` |
| Sem `--conditions`, as 4 da E8, mesmas chamadas; desconhecida recusada | `test_a_question_with_two_sessions_makes_exactly_12_calls_to_the_llm`; `test_conditions_unknown_repeated_or_without_the_agent_return_1_without_calling_the_api` |
| `--full-sessions` sem `answer_session_ids` recusado; erros antigos mantidos | `test_full_sessions_without_answer_session_ids_is_refused_and_the_default_still_loads`; `test_full_sessions_without_answer_session_ids_returns_1_without_calling_the_api` |

**Mutações:** 4/4 mortas (obrigatoriedade de `answer_session_ids`, padrão das condições, recusa de retomar com outras condições, `agent` e `agent_checked` obrigatórias); lista em `scratchpad/mutacoes_m9_6.json`.
**Suíte:** lint e formatação limpos; 1317 passaram, 13 desmarcados (`slow`), 63 s; cobertura 100%.

### Decisões de implementação e desvios

- `--conditions` exige `agent` e `agent_checked` (saem da mesma chamada ao *harness*); `agent_plain` é opcional. Regra não prevista no PRD: a confirmar (registrada em §5.5).
- O ensaio chama `run_eval` direto, não a CLI: a CLI exigiria um arquivo de 21 registros de ~670 mil caracteres. Tetos do ensaio: 5 mil *tokens* (`consolidation`, extração, juiz), 15 mil (leitura), `COMPACT_AT + SUMMARY_MAX` (resumo e resposta).
- A obrigatoriedade vale para todo registro do arquivo com `--full-sessions` (todos são validados), não só para as perguntas guardadas.

### Pendente

- Nenhuma pendência da M9.6.

---

## 15/12/2026 — E9: M9.5 aprovada

**Branch:** `e9/escala`. Commits de código e de documentação, sem push (não pedido).

O responsável: “aprovo as propostas, prossiga”.

| Item | Registro |
|---|---|
| M9.5 | Aprovada: M9.5.1 a M9.5.3 e os 5 critérios marcados no PRD, com o teste de cada critério |
| Subagente | `effort` medium: especificação fechada no PRD (§5.6, D-E9-10, D-E9-11); 1 rodada de correção (D-E9-15) |
| D-E9-15 | `SYSTEM_HISTORY` literal, conferido por `test_compaction.py` |
| Verificação antes do commit | Lint e formatação limpos; 1302 passaram, 13 desmarcados (`slow`), 69 s; cobertura 100%; mutações 6/6 mortas (relatado pelo subagente) |

Próximo: M9.6 (integração, `--conditions`, `answer_session_ids` com `--full-sessions`).

---

## 15/12/2026 — E9: D-E9-15 a D-E9-17 decididas

**Branch:** `e9/escala`.

O responsável: “aprovo as propostas, prossiga”.

| Decisão | Registro |
|---|---|
| D-E9-15 | *Prompt* próprio da `compacted` e da `raw_truncated` (o da `flat_dated` com “histórico” no lugar de “memórias”); ajuste devolvido ao subagente da M9.5 |
| D-E9-16 | `--conditions` no `eval`; padrão as 4 da E8; M9.6.3 |
| D-E9-17 | `answer_session_ids` obrigatória com `--full-sessions`; M9.6.4 (proposta na conversa, depois da pergunta do responsável sobre o motivo) |

---

## 15/12/2026 — E9: M9.5 (compactação e contexto truncado) — entregue

**Branch:** `e9/escala`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `evaluation/answer.py` (inteiro), `run.py` (`run_eval`, `_read_complete`, `_run_question`, `_summarize`, `format_summary`), `judge.py`, `pricing.py`, `llm.py` (`complete_json`, `FakeClient`), `config.py` (modelo da `consolidation`); `tests/evaluation/` (`test_run.py`, `test_judge.py`, `conftest.py`) e `tests/test_llm.py`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M9.5.1 | `compaction.py` (novo): `COMPACT_AT`, `SUMMARY_MAX`, `SUMMARY_PROMPT`, `compact` (acúmulo por data, resumo antes de estourar, `max_tokens` = `SUMMARY_MAX`), `answer_from_history`; `llm.py`: `max_tokens` opcional em `complete_json`; `answer.py`: `SYSTEM_HISTORY` e as condições novas |
| M9.5.2 | `compaction.py`: `truncate` (mais recentes inteiras, sem lacunas, em ordem de data) |
| M9.5.3 | `run.py`: `scale_conditions`, `compact_at`, teto conferido antes de cada resumo, `compaction` no `result.json` e no resumo e na tabela; `judge.py` com até 6 respostas |
| Testes | `test_compaction.py` (14 novos), `test_run.py` (15 novos), `test_judge.py` (1), `test_llm.py` (1) |

### Evidências (critérios da M9.5)

| Critério | Teste e resultado |
|---|---|
| Mensagem até `COMPACT_AT` + `SUMMARY_MAX` | `test_no_message_of_the_compaction_or_the_answer_passes_the_window_plus_the_summary_size` (600 mil *tokens*, resumos de 10 mil) |
| Pergunta fora do resumo | `test_no_summary_call_receives_the_question_the_answer_or_the_evidence`; mutação 1 morta |
| Modelo da `consolidation` | `test_the_summary_is_costed_with_the_consolidation_model_and_apart_from_the_answers` (preço do Haiku, diferente do `answer`) |
| `raw_truncated` inteiras e recentes | `test_raw_truncated_keeps_the_most_recent_whole_sessions_in_date_order`, `..._stops_at_the_first_session_that_does_not_fit_without_gaps` |

- **Mutações** (`mutacoes_m9_5.json`, 6): mortas 6/6 (pergunta no resumo, `>=` na compactação, teto sem conferir, `raw_truncated` com as mais antigas, com lacuna e `>=` no limite).
- **Suíte:** lint e formatação limpos; 1302 passaram, 13 desmarcados (`slow`), 61 s; cobertura total 100%.

### Decisões de implementação e desvios

- **Sem seleção de condições:** o `eval` não escolhe condições; `compacted` e `raw_truncated` entram só com `scale_conditions` no `run_eval`, sem opção de linha de comando. A D-E9-6 (ensaio sem `agent_plain`) exige uma seleção: proposta `--conditions` (ou `--scale-conditions`) no `eval`, a decidir.
- **`SYSTEM` do histórico:** conforme D-E9-15 (decidida pelo responsável).
- **`max_tokens` e JSON:** o resumo sai em `{"summary": …}` e `complete_json` ganhou `max_tokens` opcional; resumo cortado pelo limite é `LLMError`.
- **Formato novo do `result.json`:** `compaction` obrigatório em `SCALE_KEYS`; retomar com outras condições de escala é `EvalError`.

### Pendente

- Aprovação da M9.5, que espera o responsável (revisão do orquestrador: suíte reexecutada, 1302 passaram, 13 desmarcados, 57 s, cobertura 100%; mutações 6/6 mortas, relatado pelo subagente). Sem aprovação por critérios: D-E9-15 (*prompt* de sistema da `compacted` e da `raw_truncated`) e D-E9-16 (`--conditions` no `eval`, na M9.6) propostas no PRD.

## 15/12/2026 — E9: M9.4 (avaliação em escala) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M9.4 é intermediário |
| Subagente | `effort` high: algoritmo sem modelo no PRD (decodificação incremental da lista JSON, achado 15) |
| Tudo atendido | M9.4.1 a M9.4.5 e os 6 critérios com teste nomeado; conferência com o *oracle* e o `_m` reais (SHA-256 iguais aos anteriores) |
| Suíte limpa | Reexecutada pelo orquestrador: 1268 passaram, 13 desmarcados (`slow`), 56 s; cobertura `dataset.py`, `run.py`, `judge.py`, `answer.py` e `cli.py` 100%; mutações 7/7 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E9 aberta. Refinos `*M9.4:*` sem mudar regra decidida: opções em `load_dataset` (os `event`s nascem na leitura), `--full-sessions` (mecanismo de D-E9-9, padrão desligado), `older` = primeira sessão de `answer_session_ids` (idêntico no *oracle*; sem a chave, a regra anterior), `MAX_RECORD` contra arquivo corrompido |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M9.4`: sem `FALHA` |
| Publicação | Commits de código e de documentação, sem push (não pedido) |

Próximo: M9.5 (compactação e contexto truncado), delegada a subagente novo na mesma tarefa.

**Branch:** `e9/escala`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `evaluation/dataset.py` (inteiro), `run.py` (`run_eval`, `_select`, `_read_complete`, `_run_question`, `_summarize`, `format_summary`), `judge.py`, `answer.py`; `cli.py` (argumentos e `run_eval_command` do `eval`); `tests/evaluation/` (`test_dataset.py`, `test_run.py`, `test_judge.py`, `conftest.py`) e `tests/test_cli_eval.py`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M9.4.1 | `dataset.py`: `load_dataset` lê por blocos (`_records`, `raw_decode` + decodificador UTF-8 incremental), SHA-256 no mesmo passo, guarda só as pedidas (`question_ids`) e as de `default_ids`, valida todas; `MAX_RECORD` |
| M9.4.2 | `dataset.py`: `full_session_text` (`User:`/`Assistant:`), parâmetro `full_sessions`; `cli.py`: `--full-sessions` |
| M9.4.3 | `answer.py`: `FLAT_LIMIT`, `estimate_tokens`, `build_message`; `run.py`: `not_run`, `flat_limit`, resumo e tabela; `judge.py`: `assignment(…, conditions)`, `system_for`, `schema_for` |
| M9.4.4 | `run.py`: `raw_context`, `session_ids`, `full_sessions`, `sample_sessions`, `status` por condição; `SCALE_KEYS` recusa o formato anterior |
| M9.4.5 | `dataset.py`: `_sample`, `sample_rng`; `cli.py`: `--sample-sessions` |
| Testes | `test_dataset_scale.py` (71, 1 `slow`), `test_dataset.py` (2 ajustados), `test_run.py` (12 novos), `test_judge.py` (4 novos), `test_cli_eval.py` (5 novos) |

### Evidências (critérios da M9.4)

| Critério | Teste e resultado |
|---|---|
| *Oracle* igual | `test_reading_in_small_blocks_gives_the_same_dataset_and_sha256`; no arquivo real, 500 perguntas, `event`s, evidência, `default_ids` e SHA-256 `821a2034…620c` idênticos ao carregador anterior |
| Sem chamada acima do limite | `test_flat_dated_above_the_limit_is_not_run_and_makes_no_call` (cliente sem resposta); limite exato roda, +1 não |
| Juiz sem `not_run` | `test_the_judge_gets_only_the_conditions_that_ran_under_labels_a_to_c`: 3 respostas, `Answer D` ausente |
| Evidência na amostra; amostra estável | `test_every_evidence_session_enters_the_sample_in_date_order` (4 valores de N, 5 perguntas); `test_the_same_question_always_gets_the_same_sample_wherever_it_is_in_the_file` |
| Formato anterior recusado | `test_a_result_json_of_the_format_before_the_scale_is_an_error_and_is_not_migrated` (cada uma das 4 chaves) |

- **`_m` real** (`conferir_m9_4.py m`, `--full-sessions --sample-sessions 170`): 90 s, pico de 193 MB (`tracemalloc`, com as 20 perguntas guardadas), SHA-256 `9d79e552…e95f`; 170 sessões e 2 de evidência na 1.ª pergunta.
- **Mutações** (`mutacoes_m9_4.json`, 7): mortas 7/7. Sem as de evidência (1), sem o `question_id` na semente (2), sem o limite (3a), `>=` (3b), `not_run` ao juiz (4), sem recusa do formato anterior (5) e SHA-256 pela metade (6), os testes citados falham; código restaurado.
- **Suíte:** lint e formatação limpos; 1268 passaram, 13 desmarcados (`slow`), 58 s; cobertura total 100%; `dataset.py` 100%, `run.py` 100%, `judge.py` 100%.

### Decisões de implementação e desvios

- **Opções no `load_dataset`, não no `run_eval`:** os `event`s nascem na leitura; `Dataset` guarda `full_sessions` e `sample_sessions`, e o `run_eval` só as registra, confere ao retomar e recusa com `--distractors`.
- **`older`/`newer` da evidência:** a regra antiga (primeira sessão) erraria no `_m`; vale a primeira sessão de `answer_session_ids` por data, idêntica na *oracle* (conferida nas 500).
- **`MAX_RECORD`:** registro acima de 2²⁸ caracteres é recusado em vez de encher a memória num arquivo corrompido.
- **Código morto removido:** a leitura final do arquivo já ocorre ao pular espaços depois da lista.

### Pendente

- Nenhuma pendência da M9.4.

---

## 15/12/2026 — E9: M9.3 (`search_heads` no *harness* e no MCP) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M9.3 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.3, §5.4, D-E9-3, D-E9-4) |
| Tudo atendido | M9.3.1 a M9.3.3 e os 5 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1170 passaram, 12 desmarcados (`slow`), 65 s; cobertura `reader.py`, `harness.py`, `mcp_server.py` e `search.py` 100%; mutações 4/5 mortas (relatado pelo subagente). A viva (termos sem aspas no `MATCH`) é equivalente: depois da tokenização `[^\W_]+` e da minúscula só sobram palavras alfanuméricas, e `and`/`or`/`not`/`near` minúsculos não são operadores do FTS5; a regra do critério (tokenização) morreu |
| Nada a decidir | Nenhuma D-E9 aberta. Requisição idêntica à E8 até o limiar e texto de `SEARCH_INSTRUCTIONS`: refino `*M9.3:*` previsto na §5.3 ("texto exato fixado na M9.3") e no princípio 2 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M9.3`: sem `FALHA` |
| Publicação | Commits de código e de documentação, sem push (não pedido) |

Próximo: M9.4 (avaliação em escala), delegada a subagente novo na mesma tarefa.

**Branch:** `e9/escala`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `search.py`; `consolidation/candidates.py` (l. 90-130); `read/reader.py` e `read/__init__.py`; `harness.py`; `mcp_server.py`; `tests/read/test_reader.py`, `tests/test_harness.py`, `tests/test_mcp_server.py` (trechos).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M9.3.1 | `read/reader.py`: `search_heads(store, query, limit=20, *, with_triggers=True)` (índice montado a cada chamada; mesmas entradas do `list_heads` via `_head_item`; `limit` não inteiro ou fora de 1..50 e consulta sem termo viram `ReadError`); `search.py`: `head_documents` (movida de `candidates._documents`, sem duplicar) |
| M9.3.2 | `harness.py`: `LIST_LIMIT = 150`, `SEARCH_TOOL`, `SEARCH_INSTRUCTIONS`; acima do limiar, primeira mensagem só com a contagem, `TOOLS` com `search_heads` e instruções no `SYSTEM`; erro da busca volta como `is_error` |
| M9.3.3 | `mcp_server.py`: ferramenta `search_heads(query, limit=20)`; descrição de `list_heads` indica `search_heads`; `SearchError` (sem FTS5) vira `ToolError` |
| Testes | `tests/read/test_reader.py` (8 funções novas), `tests/test_harness.py` (4), `tests/test_mcp_server.py` (1 nova, catálogo e erros ajustados) |

### Evidências (critérios da M9.3)

| Critério | Teste e resultado |
|---|---|
| Até `LIST_LIMIT`, primeira mensagem idêntica à da E8 | `test_up_to_the_list_limit_the_request_is_the_one_of_e8` (150 `head`s): `system`, `tools` e mensagem iguais aos da E8 |
| Acima, nenhuma entrada de `head` | `test_above_the_list_limit_the_first_message_has_only_the_count_and_search_is_offered` (151): só a contagem |
| Sem termo válido, erro de ferramenta | `test_a_query_without_a_valid_term_is_a_read_error`, `test_a_wrong_search_is_an_error_result_and_the_loop_continues`, `..._tool_error_with_its_message[search]`: `ReadError`, `is_error` no *harness*, `ToolError` no MCP |
| Nenhum operador do FTS5 chega ao `MATCH` | `test_no_fts5_operator_of_the_query_reaches_the_match` (11 consultas, entre elas `title:`, `foo*`, `-x`, `NEAR(..)`, aspas e parênteses soltos): sem erro do SQLite, semântica de OR de palavras |

- **Mutações** (`mutacoes_m9_3.json`, 5 regras): mortas 4/5. Sem o filtro de palavras (`\S+`), `test_no_fts5_operator_of_the_query_reaches_the_match` falha; com `<` no lugar de `<=`, `test_up_to_the_list_limit_...` falha; com a lista na mensagem acima do limiar, `test_above_the_list_limit_...` falha; com teto 500, `test_search_heads_refuses_a_limit_outside_1_to_50[51]` falha. Viva: termos sem aspas no `MATCH` (equivalente: a tokenização só deixa letras e dígitos, e `AND`, `OR`, `NOT` caem como palavras vazias ou curtas; `near` sem parênteses é palavra comum no FTS5, conferido); as aspas ficam como defesa em profundidade. Código restaurado.
- **Suíte:** lint e formatação limpos; 1170 passaram, 12 desmarcados (`slow`), 55,5 s; cobertura total 100%; `reader.py` 100%, `harness.py` 100%, `mcp_server.py` 100%.

### Decisões de implementação e desvios

- **Requisição idêntica à da E8 até 150:** `INSTRUCTIONS` e `READER_SYSTEM` não mudam; o texto de busca é a constante nova `SEARCH_INSTRUCTIONS`, acrescentada ao `SYSTEM` só acima do limiar (refino `*M9.3:*` na §5.3 do PRD, com o texto exato).
- **Contagem:** `heads_with_previous()` conta todos os `head`s (`pending` incluídos), os mesmos do `list_heads`; a busca indexa todos eles.
- **`SearchError`** entra em `_tool_errors` do MCP (ambiente sem FTS5 é erro esperado, com mensagem); no *harness* sobe ao chamador, sem *fallback*.
- **`with_triggers`:** `search_heads` no *harness* devolve as entradas no formato do `list_heads` da condição (`agent_plain` sem `triggers`).

### Pendente

- Nenhuma pendência da M9.3.

---

## 15/12/2026 — E9: M9.2 (busca em memória e candidatos da `consolidation`) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M9.2 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.2, D-E9-1, D-E9-2) |
| Tudo atendido | M9.2.1, M9.2.2 e os 6 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1130 passaram, 12 desmarcados (`slow`), 59 s; cobertura `search.py` e `candidates.py` 100%; mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E9 aberta. `Store.head_triggers` (leitura em uma consulta, sem mudar o esquema) e `STOPWORDS`: refinos `*M9.2:*` que não mudam regra decidida |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M9.2`: sem `FALHA` |
| Publicação | Commits `d739a4f` (código), `f13212a` (documentos da entrega, por engano antes das marcações) e o das marcações; sem push (não pedido) |

Próximo: M9.3 (`search_heads` no *harness* e no MCP), delegada a subagente novo na mesma tarefa.

**Branch:** `e9/escala`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `src/llm_memory/consolidation/candidates.py`, trecho de `consolidation/run.py` (chamada de `find_candidates`), `storage/db.py` (`consolidated_heads`, `head_descriptions`, `triggers_of`), `storage/store.py`, `tests/consolidation/test_candidates.py`, `tests/consolidation/conftest.py` e `support.py`, `tests/conftest.py`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M9.2.1 | `src/llm_memory/search.py` (novo): `query_terms`, `match_expression` (termos entre aspas unidos por `OR`), `SearchIndex` (SQLite `:memory:` com FTS5; `search(texto, limit)` por bm25, empate pelo menor `id`), `SearchError` sem FTS5 e `EmptyQueryError` sem termo válido. |
| M9.2.2 | `consolidation/candidates.py`: `K_PER_NODE = 20`, `SEARCH_THRESHOLD = 60`; `find_candidates` devolve todos até o limiar e, acima, a união dos `K_PER_NODE` primeiros por `memory` nova mais os de `title` igual, por `id`. `Store.head_triggers` / `Db.head_triggers`: os `trigger`s de todos os `head`s numa consulta. |
| Testes | `tests/test_search.py` (5 testes), `tests/consolidation/test_candidates.py` (+6 testes, 1 deles `slow`). |

### Evidências (critérios da M9.2)

| Critério | Teste e resultado |
|---|---|
| Até o limiar, chamada 1 idêntica à da E8 | `test_up_to_the_threshold_every_eligible_head_is_a_candidate_even_if_unrelated` (60 elegíveis, nenhum relacionado): todos os 60 candidatos, como na E8; `call_1_message` não mudou. |
| Acima, no máximo `K_PER_NODE` por `memory` nova | `test_above_the_threshold_each_new_memory_gets_at_most_k_per_node_by_bm25` (30 Toyota para a 1.ª, 3 Zebra para a 2.ª, 60 de enchimento): 20 + 3 candidatos. |
| `title` igual entra sem aparecer na busca | `test_a_head_with_the_same_title_enters_even_if_the_search_does_not_return_it` (25 concorrentes mais curtos): 21 candidatos, o de `title` igual entre eles. |
| Irmãs do lote fora (RF-15) | `test_above_the_threshold_the_siblings_of_the_batch_stay_out`: a irmã consolidada, de texto muito próximo, não entra. |
| 5.000 `head`s em até 1 s | `test_the_search_over_5000_heads_takes_at_most_one_second` (`slow`): `find_candidates` completo (documentos, índice, consulta) em ~0,27 s. |
| Sem resultado: lista vazia | `test_above_the_threshold_without_any_result_the_candidates_are_empty` (inclui consulta sem termo válido). |

- **Mutações:** 4 de 4 mortas (lista em `scratchpad/mutacoes_m9_2.json`, fora do repositório). Sem a inclusão do `title` igual, falha `test_a_head_with_the_same_title_enters_even_if_the_search_does_not_return_it`; sem excluir os `event`s do lote, falham os testes de irmãs; com `<` no limiar, falha o teste do limiar (60 exatos); com `K_PER_NODE * 2`, falha o teste do limite por `memory` nova. Código restaurado.
- **Suíte:** lint e formatação limpos; 1130 passaram, 12 desmarcados (`slow`), 61 s; cobertura total 100%; `search.py` 100%, `candidates.py` 100%.

### Decisões de implementação e desvios

- **Palavras vazias:** lista curta de inglês em `STOPWORDS`; anotada como refino `*M9.2:*` na §5.2 do PRD.
- **Documentos em uma consulta:** `triggers_of` por `head` levava 1,5 s com 5.000 `head`s (estourava o RNF-05); `head_triggers` leva o conjunto todo em uma consulta. Sem mudança de esquema.
- **Sem fallback:** FTS5 ausente levanta `SearchError`; consulta sem termo levanta `EmptyQueryError`, tratada só em `find_candidates` (nenhum resultado da busca).
- `run.py` não mudou.

### Pendente

- Nenhuma pendência da M9.2.

---

## 15/12/2026 — E9: M9.1 aprovada

**Branch:** `e9/escala`.

O responsável: “aprovo a M9.1, não siga para o próximo”.

| Item | Registro |
|---|---|
| Marcações | M9.1.1 a M9.1.5 e os 3 critérios com evidência (achados 14–19) |
| Decisões | D-E9-6: piloto `1e043500`, teto de US$ 6; perguntas 2 e 3 (`4f54b7c9`, `gpt4_b5700ca9`) só com nova autorização. D-E9-14: retenção de detalhes, sem reusar *knowledge-update* |
| Portão | Aberto para a M9.2; não iniciada, por ordem do responsável |

---

## 15/12/2026 — E9: M9.1 (reconhecimento) — entregue

**Branch:** `e9/escala`. Executada pelo orquestrador (MN.1); scripts e dados no rascunho (`recon_m91/`, `lme_m/`); nenhum código de produção.

| Item | Registro |
|---|---|
| `_m` | SHA-256 `9d79e5524794a2e6900a3aa9cb7d9152c5a3e8319c9a87c25494ba1eacee495f`; 500 perguntas; leitura por partes com pico de 85,2 MB; 460–490 sessões por pergunta; usuário 12,5% do texto |
| Janela | API de modelos: Sonnet 5.5 e Haiku 5.5 com 1.000.000 de entrada e 128.000 de saída |
| Amostra | 170 sessões: mediana de 586 mil *tokens*, 4 compactações (simulação de §5.6) |
| Perguntas | 72 *knowledge-update* já usados; propostas `1e043500` (piloto), `4f54b7c9`, `gpt4_b5700ca9`, todas com 4 compactações depois da última evidência |
| Medição paga | Extração Haiku de 10 sessões de `1e043500`: inteiras 59 `memory`s e US$ 0,0152; só usuário 62 e US$ 0,0077; gasto US$ 0,0229 de US$ 0,20 |
| Custo do piloto | ≈ US$ 4,2; teto proposto US$ 6 (D-E9-6) |
| Decisão nova | D-E9-14 (retenção de detalhes, sem reusar *knowledge-update*) |

---

## 15/12/2026 — PRD E9 Escala aprovado (v1.0)

**Branch:** `e9/escala`.

O responsável: “aprovo. não inciei implementação”.

| Item | Registro |
|---|---|
| PRD | v0.3 aprovado como v1.0; D-E9-1 a D-E9-12 decididas como propostas (D-E9-13 já decidida) |
| Orçamento | M9.1.4: US$ 0,20 (D-E9-6); piloto: teto fixado na aprovação da M9.1 |
| Portão | M9.1 em execução (orquestrador, scripts no rascunho); código de produção só depois da aprovação da M9.1 |

---

## 15/12/2026 — PRD E9 Escala revisado (rascunho v0.3)

**Branch:** `e9/escala`. Sem commit: aguarda aprovação.

O responsável: “não pode fazer o teste com uma amostra do dataset?”; “sim, revise o PRD com a amostra de 170 sessões”.

### Entregue
- `PRD-E9-escala.md` v0.3: ensaio numa amostra de 170 sessões por pergunta do `_m` (todas as de evidência e sorteio com semente fixa); achados 12 (custo ≈ US$ 4 a 6 por pergunta) e 13 (tamanho da amostra); §5.5 com `--sample-sessions`; M9.4.5; D-E9-12 (orçamento de contexto de 200 mil *tokens*, proposta) e D-E9-13 (170 sessões, decidida); D-E9-5, D-E9-6, D-E9-7, D-E9-9 e D-E9-10 ajustadas; risco novo.
- PRD mãe: situação da E9 atualizada.

Nenhum custo real.

---

## 15/12/2026 — PRD E9 Escala revisado (rascunho v0.2)

**Branch:** `e9/escala`. Sem commit: aguarda aprovação.

O responsável: “me explique melhor, eu achei que você iria implementar o dataset simulando um cenário de um contexto longo, muito acima da janela de contexto, para conseguir ver o ganho que a memoria trás em relação a alternativa simples”; “precisaria entrar a compactação para ver a alternativa simples em funcionamento, não?”; “sim, revise o PRD com a compactação”.

### Entregue
- `PRD-E9-escala.md` v0.2: pergunta centrada no ganho sobre a compactação; achados 9 (projeção sem a E9), 11 e 12 novos; §5.6 (`compacted` e `raw_truncated`); M9.5 nova (compactação), M9.1 com posição da evidência e medição paga de US$ 0,20; D-E9-9 a D-E9-11 novas; ≈ 3,25 d.
- PRD mãe: linha da E9 no plano e na situação das etapas atualizada.

### Medição sem custo
- Nas 111 sessões do teste: falas do usuário 160.634 caracteres, do assistente 1.372.562 (89,5%).

---

## 15/12/2026 — PRD E9 Escala (rascunho)

**Branch:** `e9/escala` criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skill prd-etapas (`SKILL.md`, `modelo-prd-etapa.md`); PRD mãe (cabeçalho, O1–O5, §7.2–§7.4, §8, §10.1, §11, §13.1, §13.4, D19, D22); PRD E8 (achados 8, 16, 35); `consolidation/candidates.py`, `context.py`, `storage/db.py` (`consolidated_heads`, `SCHEMA_VERSION`), `harness.py`, `evaluation/run.py`, `answer.py`, `judge.py`, `dataset.py`, `pricing.py`.

O responsável: “sim, escreva o PRD da etapa de escala.”

### Entregue
- `docs/PRDs/PRD-E9-escala.md` v0.1: objetivo, 10 achados, escopo, especificação (§5.2 candidatos por busca, §5.3 `search_heads`, §5.5 `eval` no `_m`), M9.1 a M9.6, D-E9-1 a D-E9-8 com proposta.
- PRD mãe v1.58: E9 no plano (§13.1) e na situação das etapas (“PRD em rascunho”).

### Medições sem custo (banco da fase 1, scripts no rascunho `mab/measure_search.py`)
- FTS5 (bm25) com `title` e `excerpts` da `memory` nova: alvo das 58 decisões `merge`/`supersede`/`late_event` no 5º lugar ou antes em 56, no 20º em 57, no 30º em 58.
- FTS5 com o texto da pergunta entre 539 `head`s: os abertos pelo agente até o 27º lugar em 8 de 10; `eeda8a6d` perde 3 de 4 (sem palavra em comum).
- FTS5 em memória: 5.000 documentos em 0,12 s, consulta 0,2 ms; 25.000 em 0,73 s e 0,6 ms. `longmemeval_m_cleaned.json` 2,7 GB; RAM 15,5 GB.

Nenhum custo real.

---

## 15/12/2026 — Teste descartável: MemoryAgentBench, fase 2 (respostas)

**Branch:** `feat/memoria-llm`. Nenhum código no repositório; script e saídas no rascunho (`mab/answer_phase2.py`, `out_phase2/`); banco da fase 1 só lido. Registro refeito (ver a fase 1).

**Custo real autorizado:** “autorizo a fase 2 com 10 perguntas e teto de US$ 4,00”.

| Item | Registro |
|---|---|
| Perguntas | 10 inéditas, na ordem do arquivo: `eeda8a6d`, `2ce6a0f2` (*multi-session*); `gpt4_385a5000`, `gpt4_4edbafa2`, `8c18457d`, `gpt4_85da3956`, `gpt4_78cf46a3` (*temporal-reasoning*); `15745da0`, `7527f7e2`, `58bf7951` (*single-session-user*). Os 9 *knowledge-update* do contexto já tinham sido usados |
| Desenho | Um banco (100 sessões, 539 `head`s) para todas; `agent` e `agent_checked` (uma chamada ao *harness*), `flat_dated`; juiz da E8 com “I don't know.” na vaga da `agent_plain` (não roda; rótulo descartado, `abstained` nas 10) |
| Resultado | `agent` 9/10 `correct`, `agent_checked` 9/10, `flat_dated` 9/10; rótulos idênticos; limite do *harness* nunca atingido |
| Único erro | `7527f7e2` (gabarito US$ 800; as três dão US$ 1.200, `other_version`): `supersede` da bolsa de US$ 800 (sessão 82) pela da Gucci de US$ 1.200 (sessão 90), compras diferentes; fato anterior à data da pergunta |
| Gasto | US$ 3,2143 (fases 1 e 2: US$ 5,7415) |
| O5 | Por resposta: `agent` US$ 0,1414 (70 mil *tokens* de entrada), `agent_checked` 0,2332 (115 mil), `flat_dated` 0,0852 (42 mil); juiz 0,0030. E8 (64 `head`s): 0,0274, 0,0439, 0,0107 |

Conclusão: com ≈ 100 sessões, a memória empata com a `flat_dated` e custa mais. O responsável: “o modelo de memoria serve quando o contexto é grande demais. se o contexto for pequeno, claro que o LLM irá conseguir responder "bem"”.

---

## 15/12/2026 — Teste descartável: MemoryAgentBench, fase 1 (ingestão)

**Branch:** `feat/memoria-llm`. Nenhum código no repositório; scripts e saídas no rascunho (`mab/ingest_phase1.py`, `measure.py`, `out_phase1/`). Registro refeito: a primeira gravação se perdeu quando outra sessão descartou as alterações sem commit do WORKLOG.

Pedido do responsável: “teste no memoryagentbench”; o *dataset* fornece contexto e gabarito, sem ser alterado (“se o contexto do benchmark não é simplesmente um texto corrido, se possui uma cadeia de eventos, então pode ser utilizado”). **Custo real autorizado:** “autorizo a fase 1, só a ingestão com teto de US$ 2,50”.

| Item | Registro |
|---|---|
| Fonte | MemoryAgentBench (MIT), *split* `Accurate_Retrieval`, contexto `longmemeval_s*` da linha 17: 111 sessões com “Chat Time”, 60 perguntas que compartilham o histórico. *FactConsolidation* descartado: um texto só, fatos numerados, sem cadeia de eventos |
| Ingestão | Um banco para todas as perguntas; sessões na ordem do contexto (que é a de data), só falas do usuário, `consolidation` depois de cada `event` (como o `eval`) |
| Gasto | US$ 2,5272 (teto conferido antes de cada `event`): extração 0,0748; `consolidation` 2,4524 (97%) |
| Resultado | 100 de 111 sessões; parou no teto antes da sessão 100. 597 `memory`s, 0 descartadas, 2 recusas; 539 `head`s; `merge` 31, `supersede` 25, `late_event` 2, `new_root` 537; 15,6 min |
| Crescimento | `consolidation` por `event`: US$ 0,0086 (sessões 0–9, até 62 `head`s), 0,0149 (10–39), 0,0279 (40–79), 0,0401 (80–99, até 539 `head`s); entrada da chamada 1 de 3,4 mil para 18,9 mil *tokens* por `event`: ela lista todos os `head`s (`find_candidates`) |
| Leitura (sem custo) | `list_heads` com 539 `head`s: 88 mil caracteres (52 mil sem `trigger`s); contexto da `flat_dated`: 112 mil caracteres |

Conclusão: com ≈ 100 sessões, o custo da `consolidation` por `event` cresce linearmente com os `head`s (o total, com o quadrado), e a leitura carrega ≈ 25 mil *tokens* de `list_heads` por turno.

---

## 15/12/2026 — E8 concluída: M8.11 aprovada, merge e tag `e8-sintese-list-heads`

**Branch:** `e8/sintese-list-heads` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; M8.11 e §8 do PRD da E8; cabeçalho, RF-03/RF-22 e §13.4 do PRD mãe.

O responsável: “aprovado, assino a DoD, faça o merge e a tag”.

| Item | Registro |
|---|---|
| M8.11 | Aprovada: 15 perguntas inéditas com 10 distratores, `agent_checked` 15 × `agent_plain` 14, 0 pioras; US$ 2,5018 de US$ 2,80 |
| Definition of Done | Assinada; itens marcados com evidência; credencial 0 ocorrências; `consolidation` sem mudança |
| PRDs | Status do PRD E8 (“E8 concluída”); PRD mãe v1.57: situação das etapas, RF-03a e RF-22, resultado, lições e desvios da E8 |
| Merge e tag | Aprovação `01270f3`; merge `--no-ff` `d72a83b` em `feat/memoria-llm`; tag anotada `e8-sintese-list-heads` no merge; `e8/sintese-list-heads` avançada até `feat/memoria-llm`; sem push (não pedido; sem remoto, D23) |
| Gasto real da E8 | ≈ US$ 6,05 (D19), cada execução dentro do orçamento decidido |

Entradas da E8 (com os dois testes descartáveis do reconhecimento): [docs/worklog/WORKLOG-E8-sintese-list-heads.md](docs/worklog/WORKLOG-E8-sintese-list-heads.md).

Pendente: PRD da E8 com 62 KB (acima de 50 KB, como os da E1, E3 e E5a); falsos positivos de forma na marca de paráfrase (achado 34), sem efeito na resposta.

Próximo: a definir pelo responsável; uma nova etapa começa pelo PRD, aprovado antes de qualquer código.

---

## 14/12/2026 — E7 concluída: M7.5 aprovada, merge e tag `e7-harness-conferencia`

**Branch:** `e7/harness-conferencia` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; M7.5 e §8 do PRD da E7; cabeçalho e §13.4 do PRD mãe.

O responsável: “assino a DoD da E7, escreva o PRD da E8”.

| Item | Registro |
|---|---|
| M7.5 | Aprovada: ensaio em 14 perguntas inéditas com 4 distratores, meta de D-E7-6 atingida (`agent_checked` 14 × `flat_dated` 14, 0 regressões); US$ 0,83 de US$ 1,00 |
| Definition of Done | Assinada; itens marcados com evidência; credencial 0 ocorrências; extração, `consolidation`, armazenamento, leitura e MCP sem mudança |
| PRDs | Status do PRD E7 (“E7 concluída”); situação das etapas, cabeçalho e histórico v1.49 do PRD mãe |
| Merge e tag | Aprovação `7b45404`; merge `--no-ff` `0ff544c` em `feat/memoria-llm`; tag anotada `e7-harness-conferencia` no merge; `e7/harness-conferencia` avançada até `feat/memoria-llm`; sem push (não pedido; sem remoto, D23) |

Entradas da E7: [docs/worklog/WORKLOG-E7-harness-conferencia.md](docs/worklog/WORKLOG-E7-harness-conferencia.md). Os dois testes descartáveis da `description`, reconhecimento da E8, foram para o arquivo da E8.

Próximo: PRD da E8 (síntese no `list_heads`), a aprovar antes de qualquer código.

---

## 14/12/2026 — E6 concluída: M6.5 aprovada, merge e tag `e6-leitura-extracao`

**Branch:** `e6/leitura-extracao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, §2.4, M6.5, §8 e D-E6-1 do PRD da E6; cabeçalho, O3, §7.4, §11, §13.4 e D6 do PRD mãe.

O responsável: “aprovado, assino a DoD da E6, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M6.5 | Aprovada pelo responsável com a parte (b) da meta de D-E6-9 não atingida (`agent` 9 × `flat_dated` 10); desvio aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências (achado 21 do PRD da E6) |
| PRDs | PRD da E6 (“E6 concluída”, achado 22); PRD mãe v1.44: cabeçalho, histórico, O3, D6, RF-22 a RF-24, §11, situação, lições e desvios (§13.4) |
| Merge e tag | Aprovação `5afa1b4`; merge `--no-ff` `ff5c859` em `feat/memoria-llm`; tag anotada `e6-leitura-extracao` no merge; `e6/leitura-extracao` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Leitura no modelo de *skill*, extração com valores no `title`, juiz Sonnet e distratores; ensaio US$ 0,5657, etapa US$ 1,8015 (com o reconhecimento e o teste da conferência); 1.018 testes com `slow`, cobertura 100% |

Entradas da E6: [docs/worklog/WORKLOG-E6-leitura-extracao.md](docs/worklog/WORKLOG-E6-leitura-extracao.md).

Próximo: PRD da E7 (memória integrada ao *harness* do agente, com conferência obrigatória antes de responder), a aprovar antes de qualquer código.
Pendente da E6: nenhum. Fora do controle de versão: `.claude/skills/` (não é desta etapa).

---

## 14/12/2026 — E5b concluída: M5b.4 aprovada, merge e tag `e5b-avaliacao`

**Branch:** `e5b/avaliacao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M5b.4, §8 e D-E5b-5 a D-E5b-7 do PRD da E5b; cabeçalho, situação das etapas, §13.4 e decisões do PRD mãe.

O responsável: “aprovado, assino a DoD da E5b, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M5b.4 | Aprovada pelo responsável com a meta (b) do O1 não atingida (`agent` 19 × `flat_dated` 22); desvio aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências (achado 25 do PRD da E5b) |
| PRDs | PRD da E5b (“E5b concluída”); PRD mãe v1.42: cabeçalho, histórico, situação das etapas, lições e desvios (§13.4), D17, D22 e D25 fechadas |
| Merge e tag | Aprovação `0f7ac8a`; merge `--no-ff` `6725eae` em `feat/memoria-llm`; tag anotada `e5b-avaliacao` no merge; `e5b/avaliacao` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Avaliação com `agent`, `flat_dated` e juiz novo; ensaio em 26 perguntas, US$ 0,5576 (etapa US$ 0,7070); 965 testes com `slow`, cobertura 100% |

Entradas da E5b: [docs/worklog/WORKLOG-E5b-avaliacao.md](docs/worklog/WORKLOG-E5b-avaliacao.md).

Próximo: E6 (leitura por seleção e extração com valores): PRD v1.0 e M6.1 já aprovados pelo responsável; branch `e6/leitura-extracao` a criar de `feat/memoria-llm`.
Pendente da E5b: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E4 concluída: M4.5 aprovada, merge e tag `e4-leitura-mcp`

**Branch:** `e4/leitura-mcp` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M4.5 e §8 do PRD da E4; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “aprovado, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M4.5 | Aprovada pelo responsável |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p` |
| PRDs | PRD da E4 v1.1 (“E4 concluída”); PRD mãe v1.33: cabeçalho, histórico, situação das etapas, lições e desvios da E4 (§13.4) |
| Merge e tag | Aprovação `34fd055`; merge `--no-ff` `c777cdc` em `feat/memoria-llm`; tag anotada `e4-leitura-mcp` no merge; `e4/leitura-mcp` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Servidor MCP `llm-memory serve` com quatro ferramentas; ensaio real com histórico lido por `previous`; 927 testes com `slow`, cobertura 100%; gasto ≤ US$ 0,0103 de US$ 0,25 |
| Observação | A diferença só de fim de linha em `tests/conftest.py` (deixada pela M4.3) foi guardada em `git stash` (`stash@{0}`) para o merge; não tem mudança de conteúdo |

Entradas da E4: [docs/worklog/WORKLOG-E4-leitura-mcp.md](docs/worklog/WORKLOG-E4-leitura-mcp.md).

Próximo: PRD da E5b (Avaliação), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E4: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E3 concluída: M3.5 aprovada, merge e tag `e3-consolidation`

**Branch:** `e3/consolidation` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); M3.5 e §8 do PRD da E3; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “aprovado, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M3.5 | Aprovada pelo responsável; critério pendente da M3.1 medido na M3.5 e aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p`; nenhum dado do LongMemEval no repositório |
| PRDs | PRD da E3 v1.0 (“E3 concluída”); PRD mãe v1.30: cabeçalho, histórico, situação das etapas, lições e desvios da E3 (§13.4), D21 |
| Merge e tag | Aprovação `0d3e87c`; merge `--no-ff` `e503c4f` em `feat/memoria-llm`; tag anotada `e3-consolidation` no merge; `e3/consolidation` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Desvio de ordem | O script que marcava as caixas da M3.5 e da DoD falhou (contagem esperada errada) e o commit de aprovação `0d3e87c` entrou sem as marcas; o merge e a tag seguiram. As marcas entraram no commit de encerramento, depois do merge; o conteúdo dos documentos e do código no merge é o aprovado |
| Resultado | `consolidation` com os cinco resultados, cada um numa transação com linha em `decisions`; `ingest` e `consolidate` na CLI; ensaio real: 0 de 30 decisões erradas, `succession` 17 `current`; 887 testes rápidos e 896 com `slow`, cobertura 100%; gasto ≈ US$ 0,57 de US$ 1 |

Entradas da E3: [docs/worklog/WORKLOG-E3-consolidation.md](docs/worklog/WORKLOG-E3-consolidation.md).

Próximo: PRD da E4 (Leitura e MCP), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E3: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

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
