# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 14/12/2026 — E5b: M5b.4 aprovada; Definition of Done assinada

**Branch:** `e5b/avaliacao`. Commit de aprovação a seguir; merge e tag autorizados.

**Documentos abertos antes da tarefa:** PRD da E5b (Status, M5b.4, §8, D-E5b-5 a D-E5b-7); PRD mãe (cabeçalho, §13.4, D17, D22, D25); WORKLOG (entrada da M5b.4); skill prd-etapas (§7, modelo do WORKLOG §5).

O responsável: “aprovado, assino a DoD da E5b, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M5b.4 | Aprovada com a meta (b) do O1 não atingida (`agent` 19 × `flat_dated` 22); desvio aceito (achados 20 e 21) |
| Definition of Done | Assinada; itens marcados com evidência (achados 18 a 25) |
| Decisões fechadas | D17 (D-E5b-6): sem filtro, limite ≈ 120 a 220 `event`s; D22 (D-E5b-5): resultado registrado; D25 (D-E5b-7): sem ferramenta |
| PRD mãe | v1.42: resultado, lições e desvios da E5b (§13.4); D17, D22 e D25 (§15) |
| Conferência final | Lint, formatação e suíte inteira com os `slow` (saída no commit de aprovação) |

---

## 14/12/2026 — E5b: M5b.4 (Ensaio real e encerramento) — entregue

**Branch:** `e5b/avaliacao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** PRD da E5b (M5b.4, §8, D-E5b-1 a D-E5b-7, achados 1 a 17); `cli.py` (`check`, `eval`); `config.py`; `evaluation/agent.py`; `read/reader.py`; `mcp_server.py` (`INSTRUCTIONS`).

**Custo real autorizado: D-E5b-1** (responsável, 14/12/2026): US$ 0,85 na etapa, ensaio com as 26 perguntas e `--max-cost-usd 0.70`; uma única execução, sem outra chamada à API.

| Item | Resultado |
|---|---|
| Ensaio (M5b.4.1) | Código 0, 433 s, 26 de 26 `result.json`; 1.ª tentativa falhou em 5 s por falta de `USERPROFILE` no *shell* (sem chamada, US$ 0) |
| Gasto e chamadas | Ensaio US$ 0,5576 e 229; com o piloto **US$ 0,7070 e 284** (teto US$ 0,85 e 300) |
| Juiz → conferido (nas 22 respondíveis) | `succession` 15 `correct`, `agent` 19, `flat_dated` 22; valor atual (12) 11 / 11 / 12; valor anterior (10) 4 / 8 / 10; abstenção (4) acertos do juiz 3 / 3 / 3, conferido 4 / 4 / 4 |
| Conferência à mão | 22 respostas não `correct` e 33 `correct` lidas: 0 divergências em `correct`; 5 nas demais (3 `abstained` em `2133c1b5_abs`, 2 limítrofes em `10e09553`) |
| Meta do O1 (D-E5b-5) | (a) **atingida**: `agent` com 1 `other_version` em 12 (limite 1); (b) **não atingida**: `agent` 19 contra `flat_dated` 22 |
| Causas dos 3 erros do `agent` | `10e09553` e `e66b632c`: leitura (não seguiu o `previous`, que estava certo); `e61a7584`: memória (`consolidation` não ligou "6 meses" a "9 meses") |
| O5 | `event` US$ 0,00044; `consolidation` 0,00464 por chamada; pergunta 0,02145; resposta `succession` 0,00269, `agent` 0,00534, `flat_dated` 0,00313; *tokens* de entrada 1.150 / 2.314 / 1.380 |
| D17 e D25 | D17: média 14,4 e máximo 26 `head`s por pergunta, 7,2 por `event`; limite ≈ 120 a 220 `event`s; proposta: não filtrar. D25: 0 `isolated`, 0 `ReadError`; proposta: fechar sem ferramenta |
| Suíte | 965 passaram, cobertura 100%: 3.13 em 59 s, 3.12 em 94 s; `ruff` limpo |
| `check` | 26 de 26 com código 0 |
| Credencial | 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `ensaio/` (com os `memory.db`), `m5b4/` e `git log --all -p` |

Documentos alterados: só o PRD da E5b (§2.4, achados 18 a 25, notas de evidência, status) e este WORKLOG. Nenhum código, teste ou configuração.

### Pendente

- Aprovação da M5b.4 pelo responsável (meta (b) do O1 não atingida: aceitar o desvio do achado 21).
- Assinatura da Definition of Done (§8).
- Merge `--no-ff` em `feat/memoria-llm` e tag `e5b-avaliacao`.
- PRD mãe: resultado e lições da E5b, desvios, D17, D22 e D25 (propostas nos achados 20 e 24).

---

## 14/12/2026 — E5b: M5b.3 (Conjunto reservado, `flat_dated`, juiz novo, relatório e CLI) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodadas de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M5b.3 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.2, §5.3, §5.6, §5.7) |
| Tudo atendido | M5b.3.1 a M5b.3.4 e os 6 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: lint e formatação limpos; 954 passaram, 11 desmarcados, 57 s; cobertura 100%; mutações 5/5 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E5b aberta; refinos `*M5b.3:*` em §5.3, §5.6 e §5.7 sem mudar regra |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M5b.3`: sem `FALHA` |
| Publicação | Commit `4942df4` (código) e o de documentação a seguir; sem remoto (D23) |

Próximo: M5b.4 (ensaio real nas 26 perguntas, teto US$ 0,70), delegada a subagente novo.

**Branch:** `e5b/avaliacao`. Commits de código e de documentação, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** PRD da E5b (§5.2, §5.3, §5.6, §5.7, M5b.3, D-E5b-3, D-E5b-5); `evaluation/run.py`, `answer.py`, `judge.py`, `dataset.py`, `agent.py`; `cli.py` (`eval`); protótipo `piloto.py` (rascunho, só os *prompts*).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M5b.3.1 | `load_knowledge_update` devolve todas as *knowledge update*; `Dataset.default_ids` guarda a seleção da D-E5a-3; `_select` usa o padrão sem `--question-id` e qualquer pergunta com ele |
| M5b.3.2 | `flat_dated` (`[id] (AAAA-MM-DD) title`, ordem de data e `id`, data do `event` criador) no lugar da `flat`; `SYSTEM_FLAT_DATED`; `answer_question` recebe o `system` |
| M5b.3.3 | Juiz com `A`/`B`/`C` sorteados por `question_id`, rótulos `correct`/`other_version`/`wrong`/`abstained`, `asks_for`, sem diagnóstico e com a frase do achado 17 |
| M5b.3.4 | `run.py`: `succession`, `agent`, `flat_dated`, juiz; `result.json` e `summary.json` novos (grupos `current`/`previous`/`abstention`, `turn_limit`, *tokens*, chamadas, custos do O5, `objective`); tabela; ajuda do `eval` |
| Testes | `test_dataset.py` (38), `test_answer.py` (13), `test_judge.py` (12), `test_run.py` (54), `test_cli_eval.py` (29) |

### Evidências (critérios da M5b.3)

| Critério | Teste e resultado |
|---|---|
| `--question-id` fora da seleção; sem ele, seleção antiga | `test_question_id_reaches_a_question_outside_the_default_selection`, `test_without_question_ids_the_default_selection_runs_and_with_them_any_question_does` (passam) |
| `flat_dated`: uma vez, com data, em ordem | `test_flat_dated_has_the_date_of_each_event_in_date_then_id_order`, `test_flat_dated_with_the_merged_and_isolated_memories_has_every_memory_once` (passam) |
| Ordem do juiz só do `question_id`; rótulo volta | `test_the_draw_depends_only_on_the_question_id_and_uses_every_order`, `test_each_label_goes_back_to_the_condition_that_was_drawn_for_it` (6 ordens) |
| Resumo separa grupos e avalia a meta | `test_the_summary_separates_current_previous_and_abstention_by_the_judge`, três testes `test_the_objective_is_...` (`met` e `not met`) |
| Retomada, teto e `result.json` antigo | `test_a_result_json_of_the_old_format_is_redone`, `test_the_ceiling_is_checked_before_each_question_and_keeps_the_finished_ones`, `test_only_the_missing_questions_are_run_when_resuming` |
| Lint, formatação e suíte | ver abaixo |

- **Mutações:** 5/5 mortas (`RESULT_KEYS` sem `asks_for`; teto só na primeira pergunta; resposta esperada na mensagem do leitor; sorteio sem semente; rótulo `C` trocado); lista em `C:/Users/iagoo/AppData/Local/Temp/claude/s/240782960694/scratchpad/e5b/mutacoes_m5b_3.out`.
- **Suíte:** lint e formatação limpos; testes: 954 passaram, 11 desmarcados, 53 s; cobertura total 100%; módulos de `evaluation/` 100%.

### Decisões de implementação e desvios
- `default_ids` lista as respondíveis e depois as `_abs` (a ordem da E5a); com `--question-id` a ordem é a do arquivo.
- `build_context(..., AGENT)` é `ValueError` (o agente não tem contexto de texto); o `run` chama `answer_with_agent` com o cliente `answer`.
- Meta (a) e (b) do O1 contam só as respondíveis; `other_version` em valor anterior não pesa em (a).

### Pendente
- Nenhuma da M5b.3.

---

## 14/12/2026 — E5b: M5b.2 (Chamada com ferramentas e agente) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodadas de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M5b.2 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.4, §5.5) |
| Tudo atendido | M5b.2.1 a M5b.2.3 e os 7 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: lint e formatação limpos; 944 passaram, 11 desmarcados, 42,5 s; cobertura 100%; mutações 5/5 mortas (relatado pelo subagente). `model_dump(exclude_none=True)` dos blocos `text`, `tool_use` e `thinking` do SDK conferido: só campos aceitos pela API |
| Nada a decidir | Nenhuma D-E5b aberta; refino `*M5b.2:*` no §5.4 sem mudar regra |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M5b.2`: sem `FALHA` |
| Publicação | Commit `649b22a` (código); `9d36b5a` saiu por engano só com os documentos da entrega (lote de aprovação recusado por codificação); as marcações da aprovação vão no commit seguinte; sem remoto (D23) |

Próximo: M5b.3, delegada a subagente novo na mesma tarefa.

**Branch:** `e5b/avaliacao`. Commits de código e de documentação, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** PRD da E5b (§5.4, §5.5, M5b.2); `llm.py`, `mcp_server.py`, `read/reader.py`, `evaluation/answer.py`; `tests/test_llm.py`; protótipo `piloto.py` (rascunho).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M5b.2.1 | `llm.py`: `ToolCall`, `ToolTurn`, protocolo `ToolLLMClient`, `AnthropicClient.complete_with_tools` (auxiliar `_create` com a tradução de erros, comum a `complete_json`), `scripted_turn` e `FakeClient` com `ToolTurn` na fila |
| M5b.2.2 | `mcp_server.py`: `READ_TOOL_DESCRIPTIONS` usado em `description=` das três ferramentas de leitura (texto idêntico ao das docstrings) |
| M5b.2.3 | `evaluation/agent.py`: `MAX_TURNS = 6`, `SYSTEM`, `TOOLS`, `answer_with_agent` e `AgentAnswer` (texto, turnos, ferramentas `(nome, id)`, `turn_limit`, tokens) |
| Testes | `tests/test_llm.py` (+8 funções), `tests/evaluation/test_agent.py` (10 funções, novo), `tests/test_mcp_server.py` (+1) |

### Evidências (critérios da M5b.2)

| Critério | Teste e resultado |
|---|---|
| `stop_reason` inválido e erros da API | `test_with_tools_a_stop_reason_other_than_end_turn_or_tool_use_is_an_llm_error` (refusal, max_tokens, pause_turn), `test_with_tools_sdk_errors_are_translated_like_complete_json`: `LLMError` |
| Agente sem ferramenta, com uma e com dois saltos | `test_an_answer_without_tools_...`, `test_one_tool_call_...`, `test_the_agent_follows_previous_in_two_hops`: passam |
| `ReadError` como `is_error` | `test_a_read_error_goes_back_as_an_error_result_and_the_loop_continues` (inexistente, `merged`, `isolated`): laço segue |
| 7.º turno | `test_the_seventh_turn_never_happens` (`FakeClient` com 6 itens): resposta vazia, `turn_limit` |
| `memory.db` inalterado | `test_the_database_does_not_change_while_the_agent_answers`: dump idêntico |
| Servidor com as mesmas descrições | `test_the_read_tool_descriptions_are_the_exported_ones_and_the_same_as_before`; testes da E4 sem mudança |

- **Mutações:** sem a regra do `stop_reason`, sem a checagem de `tool_use` sem pedido, com teto 7, sem o tratamento de `ReadError` e sem a recusa de ferramenta desconhecida (`ingest_event`), os testes de `test_llm.py` e `test_agent.py` falham; código restaurado. (5/5 mortas; lista em `scratchpad/e5b/mutacoes_m5b_2.json`, saída em `mutacoes_m5b_2.out`). A 5.ª nasceu viva e o teste foi reforçado (a entrada de `ingest_event` passou a trazer `id`).
- **Suíte:** lint e formatação limpos; testes: 944 passaram, 11 desmarcados, 44 s; cobertura total 100%; `llm.py` 100%, `evaluation/agent.py` 100%.

### Decisões de implementação e desvios
- `ToolTurn.content` vem de `block.model_dump(exclude_none=True)`: preserva `thinking` com assinatura; não foi conferido contra a API real (sem chamada paga).
- Ferramenta desconhecida e `id` não inteiro (inclusive `bool`) viram `is_error`, e o `id` registrado em `tool_calls` é `None`.
- Sem desvio da especificação; `run.py` e CLI não foram tocados (M5b.3).

### Pendente
- Nenhuma da M5b.2.

## 14/12/2026 — E5b: PRD avaliacao v1.0 e M5b.1 aprovados

**Branch:** `e5b/avaliacao`. Commit `docs(e5b): PRD da avaliacao e M5b.1 (reconhecimento) aprovada`, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** PRD da E5b (M5b.1, D-E5b-1, D-E5b-9); PRD mãe (cabeçalho, §13.4, D19).

O responsável: “aprovado, aumentos de orçamaneto para ensaio com 26 perguntas, pode seguir”.

| Item | Registro |
|---|---|
| M5b.1 | Aprovada pelo responsável; o critério de 50 chamadas no piloto (55 feitas) aceito na aprovação |
| D-E5b-9 | Proposta (24 perguntas) recusada; vale a alternativa: 26 perguntas |
| D-E5b-1 | Alterada: US$ 0,85 no total; ensaio com `--max-cost-usd 0.70`; gasto até aqui US$ 0,1494 |
| PRD | v1.0; portão aberto para a M5b.2 |
| PRD mãe | v1.39: D19, histórico e situação das etapas |

---

## 14/12/2026 — E5b: M5b.1 (Reconhecimento, piloto pago em 5 perguntas) — entregue

**Branch:** `e5b/avaliacao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** PRD da E5b v0.2 (§5.5, §5.6, M5b.1, D-E5b-2); `read/reader.py` (`open_memory`, `open_event`), `mcp_server.py` (descrições das ferramentas), `evaluation/dataset.py` (`load_knowledge_update`), `consolidation/run.py` (`consolidate_event`), `storage/db.py` (linhas).

Custo real autorizado: “aprovado, pode rodar o piloto” (D-E5b-1: piloto até US$ 0,15).

| Item | Registro |
|---|---|
| Script | `<rascunho>/e5b/scripts/piloto.py`; saídas em `<rascunho>/e5b/piloto/` (5 `memory.db` e `pilot.json`) |
| Perguntas | `6071bd76`, `c4ea545c` (valor anterior); `41698283`, `2698e78f`, `b6019101` (valor atual) |
| Gasto | US$ 0,0208 (execução interrompida: `get_memory` devolve `None` para `head`, defeito do script na `flat_dated`; 8 chamadas) + US$ 0,1286 (47 chamadas) = **US$ 0,1494, 55 chamadas** |
| Por estágio (US$) | extração 0,0052; `consolidation` 0,0585; `succession` 0,0139; `agent` 0,0333; `flat_dated` 0,0170; juiz 0,0007 |
| Resultado | `agent` 5/5 `correct`; `flat_dated` 5/5; `succession` 2 `correct`, 2 `abstained` (valor anterior), 1 errada (achados 15 e 16) |
| Agente | Turnos 1, 2, 3, 1, 3; `previous` seguido nas 2 de valor anterior; 0 `turn_limit` (achado 14) |
| Juiz | 14 de 15 rótulos e 5 de 5 `asks_for` conferidos à mão; Haiku mantido (achado 17) |
| Credencial | 0 ocorrências na pasta de saída; nada no repositório |
| Critério não atendido | 55 chamadas no piloto (teto 50); ensaio de 26 levaria o total a ≈ US$ 0,82 (achado 13) |

### Pendências
- Aprovação da M5b.1 (aprova o PRD; abre o portão) e D-E5b-9 (proposta: ensaio com 24 perguntas, ≈ US$ 0,77 e ≈ 281 chamadas no total).

---

## 14/12/2026 — E5b: PRD avaliacao v0.2 aprovado; piloto autorizado

**Branch:** `e5b/avaliacao`. Sem commit: o PRD vai para o git com a aprovação da M5b.1.

**Documentos abertos antes da tarefa:** PRD da E5b v0.2 (escrito nesta sessão); PRD mãe (cabeçalho, §13.4, D17, D19, D22, D25).

O responsável: “aprovado, pode rodar o piloto”.

| Item | Registro |
|---|---|
| PRD da E5b | v0.2 aprovado; D-E5b-1 a D-E5b-8 decididas como propostas |
| PRD mãe v1.37 | D19 (E5b: US$ 0,80), D22, D17 e D25 decididas; situação das etapas |
| Próximo | Piloto pago da M5b.1 nas 5 perguntas de D-E5b-2 (teto US$ 0,15 e 50 chamadas), scripts no rascunho |

---

## 13/12/2026 — E5b: PRD avaliacao v0.2 (rascunho reduzido)

**Branch:** `e5b/avaliacao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** PRD da E5b v0.1 (inteiro, escrito nesta sessão); conjunto *oracle* (as 58 perguntas reservadas, lidas à mão).

Nenhum custo real.

O responsável: “300 chamadas não seria suficientes?” e “revise para v0.2 com 300 chamadas, matendo as três condições”.

| Item | Registro |
|---|---|
| PRD da E5b v0.2 | Achados 11 (tipo de cada reservada, lido à mão: 12 respondíveis precisam do valor anterior, 42 do atual, 4 de abstenção) e 12 (≈ 9,5 chamadas por pergunta; piloto 5 ≈ 48, ensaio 26 ≈ 247, total ≈ 295, ≈ US$ 0,73); D-E5b-1 (US$ 0,80), D-E5b-2 (listas fixas do piloto e do ensaio), D-E5b-5 (meta (a): no máximo 1 de 12) revistas; `--subset` trocado por `--question-id` sobre as 78; M5b.1, M5b.3 e M5b.4 ajustadas |
| PRD mãe v1.36 | Cabeçalho, histórico e situação das etapas |
| Script | `listar_reservadas.py` no rascunho |
| Pendências | Aprovação do PRD v0.2 e das decisões D-E5b-1 a D-E5b-8 |

---

## 13/12/2026 — E5b: PRD avaliacao (rascunho)

**Branch:** `e5b/avaliacao` criada a partir de `feat/memoria-llm`. Sem commit: o PRD vai para o git com a aprovação da M5b.1.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skill `prd-etapas` (SKILL.md, modelos do PRD de etapa e do WORKLOG §1 e §6); `WORKLOG.md` (entrada do encerramento da E4); PRD mãe (cabeçalho, §2, §13.1 a §13.4, D17, D19, D22, D25); PRD da E5a (§1 a §4, §9, §10); PRD da E3 (achados 10–25); PRD da E4 (achado 3, D-E4-3, D-E4-4); `evaluation/run.py`, `answer.py`, `judge.py`, `pricing.py`, `dataset.py` (início), `llm.py` (cliente), `mcp_server.py` (`INSTRUCTIONS`), `read/reader.py` (assinaturas).

Nenhum custo real: só leitura e medições locais.

O responsável: “implemente 5b”.

### Entregue
- `docs/PRDs/PRD-E5b-avaliacao.md` v0.1: objetivo, 10 achados, escopo, princípios, especificação (§5.1 a §5.9), rastreabilidade, 4 milestones (M5b.1 piloto pago em 5 perguntas; M5b.2 chamada com ferramentas e agente; M5b.3 conjunto reservado, `flat_dated`, juiz novo, relatório e CLI; M5b.4 ensaio nas 58 e encerramento), Definition of Done, 8 decisões propostas (D-E5b-1 a D-E5b-8), riscos.
- PRD mãe v1.34: cabeçalho, histórico e situação das etapas (“PRD em rascunho”); assume D19 (D-E5b-1), D22 (D-E5b-5), D17 (D-E5b-6) e D25 (D-E5b-7).

### Medições que sustentam o PRD (scripts descartáveis `medir_e5b.py` e `medir_reservado.py` no rascunho; conjunto baixado do Hugging Face fora do repositório)
- *Oracle* com o SHA-256 de sempre (`821a2034…`); `_s` com 277 MB (achado 1).
- 58 perguntas reservadas (54 respondíveis, 4 de abstenção); 11 delas pedem o valor **anterior**, contra 1 das 20 usadas até aqui (achados 2 e 3).
- Custo estimado ≈ US$ 0,0235 por pergunta com três condições; 58 perguntas ≈ US$ 1,36, piloto ≈ US$ 0,12 (achados 4 e 5).
- `_s` ≈ US$ 0,47 por pergunta (48 sessões), datas fora de ordem em 78 de 78, 12 sessões sem fala do usuário (achado 6); distratores em pequena dose ≈ US$ 0,04 a mais por pergunta (achado 7).

### Pendências e observações
- Aprovação do PRD; decisões D-E5b-1 a D-E5b-8 (necessárias na M5b.1, exceto D-E5b-6 e D-E5b-7, na M5b.4).
- Nenhum código da E5b antes da aprovação (`verificar_portao.py --etapa E5b`: FALHA esperada, PRD não aprovado; aponta também `.claude/skills/readme/SKILL.md`, fora do controle de versão e alheio à etapa).
- Inconsistência antiga, não corrigida: a linha da E5a em “Situação das etapas” do PRD mãe ainda diz “próximo: M5a.4”, embora a E5a esteja concluída (cabeçalho e §13.3 dizem concluída).

---
