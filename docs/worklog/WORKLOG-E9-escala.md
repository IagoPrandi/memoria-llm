# WORKLOG da E9 — Escala

Entradas da E9, da mais recente para a mais antiga. Movidas do `WORKLOG.md` sem alteração (só o separador que faltava antes da M9.4).

---

## 15/12/2026 — M9.7.2 (2 perguntas no longmemeval_m) — entregue

Branch `e9/escala`, sem commit. Autorização do responsável: 2 perguntas, teto US$ 9. Rodou uma vez só; nada repetido.

| Comando | Saída | Tempo |
|---|---|---|
| `llm-memory eval <dataset> --out ensaio_m9_7_2 --max-cost-usd 9 --question-id 4f54b7c9 --question-id gpt4_b5700ca9 --full-sessions --sample-sessions 170 --conditions agent,agent_checked,flat_dated,compacted,raw_truncated` | 0 | 52 min (3.123 s) |

### Vereditos e *tokens* de entrada

| Pergunta | agent | agent_checked | flat_dated | compacted | raw_truncated |
|---|---|---|---|---|---|
| `1e043500` (piloto) | n/d | correct, 12.744 | correct | correct | abstained |
| `4f54b7c9` | correct, 9.103 | correct, 34.019 | correct, 69.166 | wrong, 13.474 | abstained, 151.671 |
| `gpt4_b5700ca9` | correct, 10.851 | correct, 18.115 | correct, 65.347 | correct, 104.970 | abstained, 148.210 |

Média das 2 perguntas (*tokens*): agent 9.977; agent_checked 26.067; flat_dated 67.257; compacted 59.222; raw_truncated 149.941. A resposta errada do `compacted` perdeu 2 dos 5 itens no resumo.

### Meta de D-E9-7

- **(a)** `consolidation` por `event`, últimos 50 sobre os 50 primeiros acima de 60 `head`s: `4f54b7c9` 1,27 (US$ 0,0085 para US$ 0,0108; 159 `event`s acima de 60); `gpt4_b5700ca9` 1,45 (US$ 0,0074 para US$ 0,0108). Ambas dentro de 1,5, a segunda com folga de 3%. O piloto não tem medida (anterior ao `per_event`).
- **(b)** média 26,1 mil, mas `4f54b7c9` entrou com 34,0 mil: acima de 30 mil numa de 3 respostas medidas (piloto 12,7 mil). Desvio a aceitar.
- **(c)** `agent_checked` 3 `correct` de 3; `compacted` 2; `flat_dated` 3; `raw_truncated` 0 (`abstained` nas 3). Atendida.

`cost_by_heads` (faixa: `event`s, US$ por `event`, *tokens* de entrada por `event`): 0–60: 24, 0,0044, 1.797; 61–300: 84, 0,0078, 3.310; 301–600: 120, 0,0100, 4.299; 601–900: 110, 0,0108, 4.638; 901+: 2, 0,0130, 5.486.

### Resultado das decisões

`merge` 8, `supersede` 19, `new_root` 1.790 de 1.817 decisões (98,5%; 98,6% e 98,4% por pergunta); piloto 904 de 913 (99,0%); nas 3 perguntas 2.694 de 2.730 (98,7%). `heads` finais 917 e 877. Recusas: 4 (`rule 3: supersede without a target` 1; `call 1 returned more than one entry for this memory` 3). 21 gatilhos de paráfrase; 7 memórias descartadas.

### Gasto (US$)

| Etapa | extração | consolidation | resposta | juiz | compactação | total |
|---|---|---|---|---|---|---|
| `4f54b7c9` | 0,222 | 1,671 | 0,545 | 0,004 | 1,385 | 3,827 |
| `gpt4_b5700ca9` | 0,197 | 1,506 | 0,677 | 0,003 | 0,998 | 3,382 |
| Soma | 0,420 | 3,177 | 1,222 | 0,007 | 2,383 | **7,209** |

Teto US$ 9 (80%); com o piloto (US$ 3,776), US$ 10,985. 1.080 chamadas. Custo por resposta: agent 0,022; agent_checked 0,057; flat_dated 0,135; compacted 0,119; raw_truncated 0,300. O1 não medido (`agent_plain` não rodou, D-E9-6).

### Verificações

Chave da API: 0 ocorrências na saída do ensaio (logs, JSON, bancos), no log do comando e em `git log --all -p`. SHA-256 do dataset antes e depois: `9d79e552…ee495f`, igual ao esperado.

### Questões abertas

- (b) estourou em 1 resposta de 3 (34,0 mil): aceitar o desvio (média e piloto dentro) ou limitar a leitura do `agent_checked`? Proposta: aceitar e registrar no PRD.
- (a) 1,45 está perto do limite de 1,5 e só tem 2 medidas; o custo cresce com os `head`s (0,0044 a 0,0108). Proposta: aceitar com a nota; a busca limita a entrada em ≈ 5 mil *tokens* por `event`.
- `new_root` em 98,5%: a memória quase não funde nem substitui neste dataset (poucos `event`s relacionados); sem ação na E9.
- Amostra de 3 perguntas: sem significância estatística; `raw_truncated` abstém-se sempre porque a evidência fica fora das 150 mil últimas.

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

---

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
