# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 13/12/2026 — E5a: M5a.4 aprovada; Definition of Done assinada; seguir para a E3

**Branch:** `e5a/medicao-antecipada`. Commit `docs(e5a): M5a.4 aprovada; Definition of Done assinada`.

**Documentos abertos antes da tarefa:** relatório do subagente da M5a.4; `summary.json` e dois `result.json` do ensaio (`07741c44`, `031748ae`); `references/modelo-worklog.md` §5; §2.4, M5a.4 e §8 do PRD da E5a.

O responsável: “seguir para a E3, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| Decisão (D-E5a-7) | **Seguir para a E3** |
| M5a.4 | Aprovada pelo responsável. Execução delegada a um subagente Sonnet com `effort` `medium` (ensaio e análise, sem código) |
| Revisão do orquestrador | Suíte inteira com os `slow`: 712 aprovados, 58,0 s, cobertura 100%; `ruff` limpo; `summary.json` confere com o relatório (16 × 11 `current`; 28 `supersede`s; US$ 0,2117); `07741c44` e `031748ae` conferidos (perguntas sobre o valor anterior) |
| Correção | Achado 25: 20 chamadas de `consolidation`, não 40 (US$ 0,086 ÷ US$ 0,0043) |
| Definition of Done | Assinada; todos os itens marcados com evidência |
| Gasto da E5a | US$ 0,3559 de US$ 1,00 |

---

## 13/12/2026 — E5a: M5a.4 (Ensaio real e encerramento) — entregue

**Branch:** `e5a/medicao-antecipada`. Sem commit: aguarda aprovação e assinatura da DoD.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `.claude/skills` (só `readme`, não aplicável), `references/modelo-worklog.md` (linhas 28–96) da skill prd-etapas, `PRD-E5a-medicao-antecipada.md` (achados 13 a 18; §5.7 e §5.8; M5a.4; §8; D-E5a-7), `evaluation/run.py` e `evaluation/judge.py`, `evaluation/answer.py`, `storage/db.py` (esquema); no rascunho, `m5a4/` com `analisar.py`, `credencial.py`, `docs_m5a4.py` e `worklog_m5a4.py`.

Custo real: **US$ 0,2117** no ensaio (orçamento da execução US$ 0,80; D-E5a-1); gasto total da E5a US$ 0,1442 (piloto) + US$ 0,2117 = **US$ 0,3559** de US$ 1,00, saldo US$ 0,6441. Uma só execução de `llm-memory eval`, sem retomada; nenhuma outra chamada paga.

**Implementação:** subagente Sonnet, por delegação do orquestrador; aguarda a revisão dele. Nenhum código, teste, configuração, `pyproject.toml`, `uv.lock`, `.claude/` nem PRD mãe alterado.

| Submilestone | Entregue |
|---|---|
| M5a.4.1 | `llm-memory eval` nas 20 perguntas: código 0, 259 s, 20 de 20 `result.json`, 0 decisões ignoradas, 28 `supersede`s; `stdout` e `summary.json` no rascunho (`m5a4/saida/`, fora do repositório) |
| M5a.4.2 | Análise de `result.json` e `memory.db` (somente leitura): 18 sem abstenção, `succession` 16 `current`, 1 `obsolete`, 0 `wrong`, 1 `abstained`; `flat` 11 `current`, 0 `obsolete`, 7 `wrong`, 0 `abstained`; 2 de abstenção: `abstained` nas duas condições. Conferido à mão (achado 20): `succession` 17 `current`, 1 `wrong`; `flat` 13 a 15 `current`. 28 `supersede`s: 20 certos, 5 `merge`, 2 refinamentos, 1 errado (perde “em casa”). Custo por `event` US$ 0,00045 e por `consolidation` US$ 0,0043 |
| M5a.4.3 | Suíte inteira com os `slow`: 3.13, 712 passaram em 49,7 s; 3.12, 712 passaram em 88,5 s; cobertura 100%. `check`: 20 de 20 `memory.db` com código 0. Credencial: 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, pasta de saída (41 arquivos) e `git log --all -p` |
| M5a.4.4 | Lugar da decisão deixado no PRD (M5a.4.4 e §8) e abaixo; **não decidido** |
| Documentos | PRD da E5a: §2.4 (achados 19 a 27), notas de evidência com caixas desmarcadas, status; `WORKLOG.md` |

### Evidências (critérios da M5a.4)

| Critério | Medição |
|---|---|
| 20 de 20 `result.json` completos | 20 de 20; `summary.json` gravado; saída 0 |
| Gasto total da E5a dentro do orçamento | US$ 0,3559 de US$ 1,00 |
| Credencial: 0 ocorrências | 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, pasta de saída e `git log --all -p` (valor lido do `.env` dentro do script; só contagens impressas) |
| Checklist da §8 completo e assinado | ***Pendente do responsável*** |

### Resultados e o que o guia de D-E5a-7 indica (sem decidir)

- **Respostas:** a `succession` tem mais `current` que a `flat` (16 × 11 pelo juiz; 17 × 13 a 15 conferido à mão). `obsolete`: 1 × 0 pelo juiz, mas o caso (`07741c44`, pergunta “inicialmente”) é erro do juiz; 0 × 0 à mão.
- **Causas:** o `abstained` da `succession` (`031748ae`) vem de uma consolidação correta numa pergunta que pede também o valor inicial (o desenho descarta o histórico); os 7 `wrong` da `flat` são do leitor diante de dois valores sem data. Nenhum erro da `succession` por valor antigo na `surface` ou por valor novo não extraído.
- **Juiz:** 36 das 40 respostas conferidas concordam (4 divergências, 2 limítrofes); as 2 perguntas de abstenção chegaram com evidência vazia ao juiz, sem erro.
- **`surface`:** o diagnóstico do juiz marcou valor antigo em 12 de 20; conferido, 4 (3 nas 18 respondíveis), sem efeito na resposta.
- **Guia:** pelas respostas (mais `current`), **seguir**; pelo diagnóstico (`surface_has_obsolete` em mais de 2 perguntas), **ajustar**; **parar** não se aplica.

### Decisões de implementação e desvios

- **Pytest e `uv --python 3.12` em série com o ensaio:** a suíte em 3.12 recria o `.venv`; foi rodada só depois do ensaio, para não mexer no ambiente da execução em curso.
- **Não feito (fora da M5a.4 ou aguardando):** decisão do responsável, atualização do PRD mãe, merge e tag (orquestrador).

### Pendente

- Aprovação da M5a.4 (orquestrador).
- **Decisão do responsável (D-E5a-7): seguir para a E3, ajustar ou parar.** Citação literal: ***Pendente do responsável***.
- Assinatura da Definition of Done da E5a (§8), PRD mãe, merge `--no-ff` e tag `e5a-medicao-antecipada`: ***Pendente do orquestrador***.

---

## 13/12/2026 — E5a: M5a.3 (Leitor, juiz, relatório e `eval` na CLI) — aprovada por critérios

**Branch:** `e5a/medicao-antecipada`. Commits `feat(e5a): M5a.3 — …` e `docs(e5a): M5a.3 aprovada por critérios`; sem remoto (D23).

**Documentos abertos antes da tarefa:** relatório do subagente; `git diff` de `src/llm_memory/cli.py` e `config.py`.

Nenhum custo real.

Implementação delegada a um subagente Sonnet com `effort` `high` (retomada depois de falha e teto de custo).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Elegível | M5a.3 não é a M5a.1 nem o último milestone |
| Tudo atendido | 3 submilestones e 8 critérios com teste nomeado (notas no PRD) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos; 703 aprovados, 9 `slow` fora, 33,4 s; cobertura 100% (meta 90%); mutações 35 de 35 mortas (relatado pelo subagente, `<rascunho>/e5a/m5a3/mutar_m5a_3.py`) |
| Nada a decidir | 8 questões do subagente classificadas como refinos `*M5a.3:*` ou como aplicação da regra já escrita: `eval` despachado antes do `config.load` (não exige `LLM_MEMORY_HOME`, §5.2; `check` e `ingest` iguais); “não sei” é `abstained` (§5.6), acerto nas perguntas de abstenção; teto com `>` e conferido antes de cada pergunta (§5.7); `memory_ids` por `event`; erros viram `EvalError` sem conteúdo; `question_id` fora de `[A-Za-z0-9][A-Za-z0-9._-]*` recusado; progresso em `stderr`; evidência vazia não é erro. A conferir no ensaio: rótulo do juiz e evidência nas 2 perguntas de abstenção |
| Documentos | `verificar_prd.py` sem `FALHA`; `verificar_portao.py --milestone M5a.3`: OK |
| Escopo | `answer.py`, `judge.py`, `pricing.py`, `run.py`, `cli.py`, `config.py`, testes, PRD da E5a e WORKLOG; `storage/`, `ingestion/`, `llm.py`, `pyproject.toml` e `uv.lock` intocados |

---

## 13/12/2026 — E5a: M5a.3 (Leitor, juiz, relatório e eval na CLI) — entregue

**Branch:** `e5a/medicao-antecipada`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `references/modelo-worklog.md` (linhas 28–96) da skill prd-etapas, `PRD-E5a-medicao-antecipada.md` (achados 13 a 18; §5.5 a §5.10; M5a.3; D-E5a-5, 7 e 9; notas *M5a.2*), `evaluation/dataset.py`, `evaluation/minimal_consolidation.py`, `cli.py`, `config.py`, `ingestion/ingest.py` (linhas 60–100), `storage/store.py` (linhas 40–100), `llm.py`, `tests/test_cli_ingest.py`, `tests/evaluation/conftest.py` e `tests/evaluation/data/longmemeval_small.json`; no rascunho, `scripts/piloto.py` e `m5a2/mutar_m5a_2.py`.

Nenhum custo real: só `FakeClient`, rede bloqueada; nenhum dado do LongMemEval e nenhum `.env` real nos testes.

**Implementação:** subagente Sonnet, por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M5a.3.1 | `evaluation/answer.py`: `build_context` (`succession` só com `head`s; `flat` com `head`s e as `memories` superadas, `id` crescente, `title` e `excerpts`, sem datas; formato de `_block`) e `answer_question` (mesmo *prompt* do piloto, “Today is …”, `{"answer": string}`). `evaluation/judge.py`: `judge_question` (1 chamada; `A`/`B` sorteados com `random.Random(question_id)`; rótulos de volta às condições; `surface_has_*` como `bool`) com a regra refinada de `abstained` |
| M5a.3.2 | `evaluation/pricing.py` (tabela do achado 9, data de referência, modelo desconhecido é `PricingError`). `evaluation/run.py`: `run_eval` (por pergunta `memory.db` e `result.json`; `ingest` + `consolidate_event` por `event`; duas respostas; juiz; retomada; teto antes de cada pergunta; `summary.json`) e `format_summary` (tabela) |
| M5a.3.3 | `cli.py`: `llm-memory eval DATASET --out DIR --max-cost-usd X [--limit N] [--question-id ID ...] [--answer-model M] [--judge-model M]`; códigos 0, 1 e 5 (`EXIT_COST_CEILING`); `--out` dentro do repositório recusado. `config.py`: `load_models` e `within_repository` |
| Testes | `tests/evaluation/test_answer.py` (10), `test_judge.py` (11), `test_pricing.py` (5), `test_run.py` (45); `tests/test_cli_eval.py` (29); 10 novos em `tests/test_config.py` |

### Evidências (critérios da M5a.3)

| Critério | Teste e resultado |
|---|---|
| Mesmas `memory` nas duas condições; só a `succession` omite as superadas | `test_both_conditions_get_the_same_memories_and_only_succession_omits_the_superseded`: `succession` = [2, 3, 4], `flat` = [1, 2, 3, 4] |
| Leitor sem evidência nem resposta esperada; juiz sem a condição | `test_the_reader_never_receives_the_evidence_or_the_expected_answer`, `test_the_judge_never_receives_the_name_of_the_condition`: marcadores ausentes no leitor, presentes no juiz |
| 6 chamadas por pergunta com duas sessões | `test_a_question_with_two_sessions_makes_exactly_6_calls_to_the_llm`: 2 + 1 + 2 + 1 |
| Retomada | `test_a_complete_question_is_skipped_without_calling_the_llm` (0 chamadas); `test_an_incomplete_question_is_redone_from_scratch` (6 chamadas, pasta refeita, `check` limpo) |
| Teto, código 5 antes de qualquer chamada | `test_the_ceiling_stops_with_the_accumulated_cost_before_any_call`, `test_the_ceiling_returns_5_with_the_spent_value_before_any_call`: 0 chamadas |
| `--out` dentro do repositório | `test_eval_refuses_an_out_folder_inside_the_repository` (3 casos): código 1, nada criado |
| Sem a chave em mensagem ou arquivo | `test_no_message_and_no_output_file_contains_the_value_of_the_key`: `stdout`, `stderr`, `memory.db`, `result.json`, `summary.json` |
| Lint, formatação, suíte, cobertura | ver abaixo |

- **Mutações:** 35 de 35 mortas (retomada 5, teto 7, contextos 6, juiz 5, custo e preços 3, contagens 2, CLI 5, chave 2); `<rascunho>/e5a/m5a3/mutar_m5a_3.py`; código restaurado, SHA-256 conferido a cada uma.
- **Suíte:** lint e formatação limpos; 703 passaram, 9 `slow` fora, 31,6 s; cobertura total 100%; `answer.py`, `judge.py`, `pricing.py`, `run.py`, `cli.py` e `config.py` 100%.

### Decisões de implementação e desvios

- **`config.py`:** `config.load` exige `LLM_MEMORY_HOME`, e o `eval` não a usa (§5.2). Em vez de tornar a variável opcional, `main` despacha o `eval` antes de `load()`, e dois acréscimos pequenos saem do `load`: `load_models` (os dois modelos) e `within_repository` (regra de “dentro do repositório” do `--out`, que o `load` também usa). `check` e `ingest` não mudam. Registrado no PRD (§5.8, nota *M5a.3*).
- **Juiz e abstenção:** o PRD (§5.6) diz que, nas perguntas de abstenção, `abstained` é o acerto; o *prompt* do piloto dizia `current`. Segui o PRD. Registrado na §5.6. Pendente: o piloto nunca exercitou esse caso; a M5a.4 mostra se o juiz o aplica.
- **Teto:** “acima” é `>`; o custo de uma pergunta interrompida por erro não entra no acumulado; ao parar no teto não há `summary.json`. Registrado na §5.7.
- **`memory_ids`:** lista por `event`, alinhada a `event_ids` (a §5.7 não diz o formato). Registrado na §5.7.
- **Nada alterado fora do previsto:** `storage/`, `ingestion/`, `consolidation/`, `llm.py`, `dataset.py`, `minimal_consolidation.py`, `pyproject.toml`, `uv.lock` e `.claude/` intocados; `answer.py` importa `_block` de `minimal_consolidation.py`.
- **Não feito (fora da M5a.3):** nenhuma chamada real; o ensaio das 20 perguntas é a M5a.4.

### Pendente

- Aprovação da M5a.3.
- Conferir no ensaio (M5a.4) o rótulo do juiz nas 2 perguntas de abstenção.

---

## 13/12/2026 — E5a: M5a.2 (Conjunto, `effort` e consolidação mínima) — aprovada por critérios

**Branch:** `e5a/medicao-antecipada`. Commits `feat(e5a): M5a.2 — …` e `docs(e5a): M5a.2 aprovada por critérios`; sem remoto (D23).

**Documentos abertos antes da tarefa:** relatório do subagente; `git diff` de `src/llm_memory/llm.py` e `config.py`; `src/llm_memory/evaluation/minimal_consolidation.py` linhas 36–88; notas `*M5a.2:*` do PRD (§5.3, §5.4).

Nenhum custo real.

Implementação delegada a um subagente Sonnet com `effort` `high` (regras de integridade sobre dados gravados: `supersede` por `exit_surface`, `siblings`, um `supersede` por `memory`).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Elegível | M5a.2 não é a M5a.1 nem o último milestone |
| Tudo atendido | 3 submilestones e 6 critérios com teste nomeado (notas no PRD) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos; 593 aprovados, 9 `slow` fora, 32,4 s; cobertura 100% (meta 90%); mutações 28 de 28 mortas (relatado pelo subagente, `<rascunho>/e5a/m5a2/mutar_m5a_2.py`) |
| Nada a decidir | 6 questões do subagente classificadas como refinos `*M5a.2:*` (texto do *prompt* medido no piloto, `""` = `new root`, `new_roots` = novas sem `supersede`, erro com menos de 18 + 2 perguntas, `ValueError` em `event` sem `head`, tuplas); nenhuma muda regra decidida |
| Documentos | `verificar_prd.py` sem `FALHA`; `verificar_portao.py --milestone M5a.2`: OK |
| Escopo | Só `llm.py`, `config.py`, `evaluation/`, testes, PRD da E5a e WORKLOG; `storage/`, `ingestion/`, `cli.py`, `pyproject.toml` e `uv.lock` intocados |

---

## 13/12/2026 — E5a: M5a.2 (Conjunto, effort e consolidação mínima) — entregue

**Branch:** `e5a/medicao-antecipada`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, `references/modelo-worklog.md` (linhas 28–96) da skill prd-etapas, `PRD-E5a-medicao-antecipada.md` (achados 7, 8, 11, 12, 14; §5.1 a §5.4; M5a.2; D-E5a-2, 3, 4 e 8), `llm.py`, `storage/store.py` e `storage/surface.py` (pré-condições de `exit_surface`), `ingestion/ingest.py`, `config.py`, `tests/conftest.py`, `tests/ingestion/conftest.py`, `tests/test_llm.py`, `tests/test_config.py` e o `piloto.py` da M5a.1 (`CONS_SYS`, montagem do `enum`, aplicação das decisões).

Nenhum custo real: `FakeClient` e transporte simulado; nenhum dado do LongMemEval no repositório.

**Implementação:** subagente Sonnet, por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M5a.2.1 | `llm.py`: `AnthropicClient(model, *, effort="low", client=None)`, o `effort` vai em `output_config`; `_matches` confere `enum` (valor fora dele: `LLMError` “does not match the requested schema”). `config.py`: `LLM_MEMORY_CONSOLIDATION_MODEL` (padrão `claude-sonnet-5-5`, mesma validação), campo `Config.consolidation_model` |
| M5a.2.2 | `evaluation/dataset.py`: `load_knowledge_update` (SHA-256, 18 + 2 perguntas, `event`s só com as falas do usuário na ordem das datas, `source`, `occurred_at` ISO 8601, evidência `older`/`newer`), `DatasetError(ValueError)` sem conteúdo do arquivo |
| M5a.2.3 | `evaluation/minimal_consolidation.py` (descartável, D-E5a-2): `consolidate_event` e `ConsolidationResult`; uma chamada com `enum` por chamada, regras conferidas pelo código, `exit_surface(kind="superseded", linked_by="ingestion")` por decisão válida |
| Testes | `tests/evaluation/test_dataset.py` (38) com `data/longmemeval_small.json` escrito à mão, `tests/evaluation/test_minimal_consolidation.py` (24), `conftest.py` com `block_network`; 9 novos em `tests/test_llm.py` e 8 em `tests/test_config.py` (79 no total) |

### Evidências (critérios da M5a.2)

| Critério | Teste e resultado |
|---|---|
| Seleção das 20 | `test_the_default_selection_is_the_first_18_without_abstention_and_the_first_2_abstentions`: 30 registros, saem 18 + 2 na ordem do arquivo |
| `event`s só com falas do usuário, ordem, `source`, `occurred_at` | `test_events_hold_only_the_user_turns_in_date_order_with_source_and_occurred_at`: sessão nova antes da antiga no arquivo, saem em ordem de data |
| `sibling` nunca candidata nem superada | `test_siblings_are_never_candidates`, `test_a_sibling_chosen_by_the_llm_is_ignored_and_never_superseded`: 2 decisões ignoradas, tabelas idênticas |
| `head` superado no máximo uma vez; `memory` nova supera no máximo um | `test_a_head_is_superseded_at_most_once_and_the_first_decision_wins`, `test_a_new_memory_supersedes_at_most_one_head`: 1 `supersede`, 1 ignorada |
| `id` desconhecido ou repetido ignorado e contado | `test_an_unknown_id_is_ignored_and_counted_without_writing_anything` (6 casos): `ignored == 1`, tabelas idênticas |
| Primeiro `event` não chama o LLM | `test_the_first_event_does_not_call_the_llm_and_every_memory_is_a_new_root`: 0 chamadas |
| `effort` em `output_config`, padrão `low` | `test_the_effort_goes_to_output_config_and_the_default_stays_low`: `["high", "low"]` |
| `_matches` recusa valor fora do `enum` | `test_a_value_outside_the_enum_is_an_llm_error` (4 casos) |

- **Mutações:** 28 de 28 mortas (`<rascunho>/e5a/m5a2/mutar_m5a_2.py`): sem a exclusão das `siblings`, com a aplicação aceitando qualquer `head` atual, sem a conferência de `head` repetido, de `memory` repetida, de `id` novo e de `id` antigo, sem a contagem das ignoradas, sem o `enum` em `_matches`, com `effort` fixo, entre outras; código restaurado (SHA-256 conferido).
- **Suíte:** lint e formatação limpos; 593 passaram, 9 `slow` fora (`-m "not slow"`), 33 s; cobertura total 100% (`dataset.py`, `minimal_consolidation.py`, `llm.py`, `config.py` 100%).

### Decisões de implementação e desvios

- **Prompt:** o código usa o texto medido no piloto (“the id of that existing memory, or an empty string”), não o “null” da §5.4; anotado na §5.4 (*M5a.2*).
- **“Repetida”:** `memory` nova repetida é a que já superou um `head`; decisão `""` não conta como repetição (como no piloto). Anotado na §5.4.
- **`new_roots`:** toda `memory` nova que não superou nada, inclusive sem decisão ou com decisão ignorada. Anotado na §5.4.
- **Arquivo curto:** menos perguntas que o pedido é `DatasetError` com contagens (o PRD não dizia); parâmetros `answerable` e `abstention` só para os testes. Anotado na §5.3.
- **`EFFORT`:** a constante virou `DEFAULT_EFFORT` (nenhum outro módulo a usava).
- **Não feito (fora da M5a.2):** CLI `eval`, leitor, juiz, preços e relatório (M5a.3).

### Pendente

- Aprovação da M5a.2.
- Revisar as duas anotações *M5a.2* do PRD (§5.3 e §5.4), que não mudam a regra.
- Próximo: M5a.3 (leitor, juiz, preços, relatório e comando `eval`).

---

## 13/12/2026 — E5a: PRD v1.0 e M5a.1 aprovados

**Branch:** `e5a/medicao-antecipada`. Commit `docs(e5a): PRD da medição antecipada e M5a.1 (reconhecimento) aprovada`; sem remoto (D23).

**Documentos abertos antes da tarefa:** `verificar_portao.py` da skill prd-etapas (linhas 40–130).

O responsável: “aprovado, pode corrigir o verificar_portao e seguir”.

| Item | Registro |
|---|---|
| M5a.1 | Aprovada pelo responsável; PRD da E5a v1.0; PRD mãe v1.18 |
| Portão | `verificar_portao.py` da skill corrigido (pedido do responsável): títulos e linha de aprovação comparados sem distinguir maiúsculas, para aceitar `M5a.x`; antes, `--etapa E5a` procurava `M5A.1` e falhava |
| Fora do commit | `.claude/skills/readme/SKILL.md`, não rastreado, criado fora desta etapa |

Próximo: M5a.2 delegada a um subagente.

---

## 13/12/2026 — E5a: PRD v0.2 aprovado; M5a.1 (Reconhecimento) — entregue

**Branch:** `e5a/medicao-antecipada`. Sem commit: aguarda a aprovação da M5a.1.

**Documentos abertos antes da tarefa:** PRD da E5a v0.2 (já no contexto); `src/llm_memory/ingestion/ingest.py` (`ingest`), `storage/layout.py`, `config.py` (`load_api_key_from_dotenv`), `llm.py` (`_matches`).

Custo real autorizado: orçamento da E5a US$ 1 (D-E5a-1), teto do piloto US$ 0,20.

O responsável: “aprovado, pode rodar o piloto”.

| Item | Registro |
|---|---|
| Decisões | D-E5a-1 a D-E5a-9 decididas (propostas da v0.2); D19 decidida para a E5a: US$ 1 |
| Piloto | `<rascunho>/e5a/scripts/piloto.py` nas 5 primeiras perguntas do subconjunto (`6a1eabeb`, `6aeb4375`, `830ce83f`, `852ce960`, `945e3d21`): 6 chamadas por pergunta; `event` só com as falas do usuário; `claude-haiku-5-5` na extração e no juiz, `claude-sonnet-5-5` na `consolidation` e nas respostas, `effort` `low` |
| Gasto | US$ 0,0097 (validação, 1 pergunta) + US$ 0,0575 (1.ª rodada) + US$ 0,0255 (depuração) + US$ 0,0515 (rodada final) = US$ 0,1442 de US$ 0,20; saldo da E5a US$ 0,856 |
| Achado 14 | 1.ª rodada sem nenhum `supersede`: o Sonnet pôs o `title` ou `"[17]"` no campo `memory`; com `enum` dos `id`s no *schema*, 0 decisões ignoradas |
| Resultado (rodada final) | `succession`: 5 `current`; `flat`: 3 `current`, 1 `obsolete`, 1 `wrong` |
| `supersede`s | 9: 6 certos, 2 que seriam `merge`/refinamento, 1 errado (hospedagem em Chicago × Fort Myers) |
| Juiz | 9 de 10 conferidos pelo orquestrador; regra de `abstained` refinada (§5.6) |
| Diagnóstico | 4 de 5; 1 falso “obsoleto na `surface`” conferido no `memory.db` |
| PRD | E5a v0.3: Status, §2.3 (achados 13–18), §5.4 e §5.6 (*M5a.1:*), notas da M5a.1, M5a.2.1, D-E5a-1 a D-E5a-9 decididas; PRD mãe v1.17 |

Pendente: aprovação da M5a.1 (= PRD v1.0); depois, M5a.2 delegada a um subagente.

---

## 13/12/2026 — E5a: PRD v0.2 (teste reduzido, rascunho)

**Branch:** `e5a/medicao-antecipada`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** PRD da E5a v0.1 (já no contexto); nenhum outro.

Nenhum custo real: medição local do conjunto.

O responsável: “porque um orçamento tão alto?” e “reduza quantidade de teste, quantidade de perguntas e chamadas. 78 chamadas e 156 sessões é excessivo”.

| Item | Registro |
|---|---|
| Achado 11 | Os 144 turnos `has_answer` das 78 perguntas são falas do usuário: o `event` leva só elas (D-E5a-4), texto ≈ 90% menor |
| Achado 12 | Subconjunto de 20 perguntas (18 sem abstenção + 2 de abstenção, ordem do arquivo): 40 sessões, ≈ 15 mil *tokens* de falas do usuário |
| Chamadas | 6 por pergunta (2 extrações, 1 `consolidation`, 2 respostas, 1 juiz com diagnóstico): 30 no piloto (5 perguntas), 120 no ensaio (20); a v0.1 previa ≈ 156 + 78 + 234 + 312 = 780 |
| Condições | 2 (`succession`, `flat`); `flat_dated` vai para a E5b (D-E5a-5) |
| Custo estimado | Piloto ≈ US$ 0,11 (teto US$ 0,20); ensaio ≈ US$ 0,42; D-E5a-1 proposta US$ 1 (v0.1: US$ 5) |
| PRD | E5a v0.2: Status, §1, §2.2 (achados 11 e 12), §3, §4, §5.1, §5.3, §5.5 a §5.7, M5a.1, M5a.2, M5a.3, M5a.4, §8, D-E5a-1, -3, -4, -5, -6, -7, riscos; PRD mãe v1.16 |

Pendente: aprovação do PRD v0.2 e das decisões D-E5a-1 a D-E5a-9.

---

## 13/12/2026 — E5a: PRD Medição antecipada (rascunho)

**Branch:** `e5a/medicao-antecipada` criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skill prd-etapas (`SKILL.md`, `references/modelo-prd-etapa.md`, `references/modelo-worklog.md` §1 e §6) e skill claude-api (preços e `effort` do Sonnet 5.5 e do Haiku 5.5); `WORKLOG.md` (entrada de encerramento da E2); PRD mãe (inteiro); PRD da E2 (§1 a §6); `src/llm_memory/storage/store.py` e `surface.py` (`exit_surface`), `llm.py` (`AnthropicClient`).

Nenhum custo real: conjunto baixado e medido localmente, sem chamada à API.

O responsável: “implemente e5a”.

`verificar_portao.py --etapa E5a`: `FALHA sem PRD da E5A` antes da tarefa; nenhum código escrito.

### Entregue
- `docs/PRDs/PRD-E5a-medicao-antecipada.md` v0.1: objetivo, achados 1–10, escopo, princípios, especificação (§5.1 a §5.10), rastreabilidade, 4 milestones (M5a.1 piloto pago em 10 perguntas; M5a.2 conjunto, `effort` e consolidação mínima; M5a.3 leitor, juiz, relatório e `eval`; M5a.4 ensaio real nas 78 perguntas e encerramento), Definition of Done, D-E5a-1 a D-E5a-9 propostas, riscos.
- PRD mãe v1.15: cabeçalho, histórico, situação das etapas (“PRD em rascunho”); D19 assumida como D-E5a-1.

### Medições que sustentam o PRD (scripts descartáveis em `<rascunho>/e5a/scripts/`)
- LongMemEval *cleaned* (MIT): `longmemeval_oracle.json` 15.388.478 bytes, SHA-256 `821a2034d219ab45846873dd14c14f12cfe7776e73527a483f9dac095d38620c`; 500 perguntas, 78 *knowledge update* (6 de abstenção).
- Cada pergunta *knowledge update* tem 2 sessões (antiga e nova), em ordem de data; sessão de 5.407 a 23.055 caracteres (mediana 13.710), só usuário 804 a 3.514; total ≈ 540 mil *tokens*.
- `exit_surface(kind="superseded")` basta para o `supersede`, mas não confere `siblings` (RF-15); `AnthropicClient` tem `effort` fixo em `low`.
- Custo estimado do ensaio completo ≈ US$ 3,00 (Sonnet 5.5 a US$ 2/10, Haiku 5.5 a US$ 0,10/0,50 por milhão de *tokens*).

### Pendências e observações
- Aprovação do PRD; decisões D-E5a-1 (orçamento, proposta US$ 5), D-E5a-3, D-E5a-4, D-E5a-6 e D-E5a-7 necessárias na M5a.1; D-E5a-2, D-E5a-5, D-E5a-8 e D-E5a-9 nas seguintes.
- A M5a.1 gasta até US$ 0,60 só depois da decisão do orçamento.
- Nenhum código da E5a antes da aprovação.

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
