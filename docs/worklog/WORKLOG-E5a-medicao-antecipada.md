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
