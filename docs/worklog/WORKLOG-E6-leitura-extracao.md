# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 14/12/2026 — E6: M6.5 aprovada; Definition of Done assinada

**Branch:** `e6/leitura-extracao`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; Status, §2.4, M6.5, §8 e D-E6-1 do PRD da E6; cabeçalho, §2 (O3), §7.4, §11, §13.4 e D6 do PRD mãe.

O responsável: “aprovado, assino a DoD da E6, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M6.5 | Aprovada pelo responsável com a parte (b) da meta de D-E6-9 não atingida (`agent` 9 × `flat_dated` 10); desvio aceito |
| Pedido do responsável | “teste indagar o agente se todas a resposta responde a exatamente o que lhe foi pedido, sem inferir nada”: turno de conferência em 20 respostas já gravadas, `<rascunho>/an/verificacao.py`; `0ddfec37` consertada, 0 regressões, custo por resposta × 1,9–2,2; US$ 0,4755 sem orçamento prévio (achado 22 do PRD da E6) |
| Diretriz do responsável | “considere que o sistema de memória seria integrado ao harness do agente, possibilitando que o laço do agente não pertença ao cliente. portanto, antes de retornar a resposta o agente precisa verificar novamente se a resposta dele está correta”: vai para o PRD da próxima etapa |
| Jev como validador | Analisado a pedido do responsável, sem teste (sem chave `TYPESAFE_API_KEY`): como porteiro antes da leitura esbarra em datas e indireção (limites documentados); como conferência barata da resposta contra os trechos abertos, candidato a reduzir o custo do turno de conferência, depois de calibrado |
| PRDs | PRD da E6: M6.5, critérios e §8 marcados, achado 22, gasto em D-E6-1; PRD mãe v1.44: O3, D6, RF-22 a RF-24, §11, situação, lições e desvios da E6 |

---

## 14/12/2026 — E6: M6.5 (Ensaio real e encerramento) — entregue

**Branch:** `e6/leitura-extracao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E6-leitura-extracao.md` (§2.3, M6.5 e §8); `src/llm_memory/evaluation/run.py` (inteiro); `evaluation/agent.py` (inteiro); `evaluation/judge.py` (linhas 1–50); `src/llm_memory/read/reader.py` (trechos de `previous_title` e do corte de `event`); `longmemeval_oracle.json` (pergunta, resposta esperada e turnos de evidência das 10 perguntas).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele. Nenhum código, teste ou configuração alterado.

**Custo real autorizado:** D-E6-1 (responsável, 14/12/2026): US$ 0,90; `--max-cost-usd 0.85`; uma execução. O responsável: “sim, pode rodar o ensaio da M6.5”.

| Item | Resultado |
|---|---|
| Ensaio | `llm-memory eval` com `--distractors 4` nas 10 perguntas de D-E6-8; código 0; 410 s; 10 de 10 `result.json`; saídas em `<rascunho>/an/ensaio_e6/` |
| Gasto e chamadas | US$ 0,5657 (teto 0,85); 172 chamadas: extração 60, `consolidation` 62, resposta 40, juiz 10 |
| Juiz → conferido | Nenhum rótulo alterado. `succession` 5 de 6 atuais e 0 de 4 anteriores; `agent` 6 de 6 e 3 de 4 (1 `other_version`); `flat_dated` 6 de 6 e 4 de 4 |
| Meta de D-E6-9 | **Não atingida**: (a) 1 de no máximo 1, atendida; (b) `agent` 9 contra `flat_dated` 10, não atendida; (c) 3 de mínimo 3, atendida |
| Causas | `agent` em `0ddfec37`: leitura (abriu só a 19, não ligou o `previous_title` ao “primeiros três meses”), com `title` da 2 sem o prazo; `succession`: por construção, e memória em `affe2881` (`title` sem “local park”) e `5831f84d` (versão sem ligação) |
| O5 | Por `event` US$ 0,00041; por `consolidation` 0,0044; por pergunta 0,0566; por resposta `succession` 0,0058, `agent` 0,0122, `flat_dated` 0,0065; *tokens* de entrada 2.674, 5.612 e 3.091 |
| `head`s | 38,5 por pergunta (24 a 54; E5b 14,4); `agent` em 2 turnos, 13 `open_memory`, 0 `open_event`; 0 `event`s cortados (maior 7.783 caracteres) |
| Suíte 3.12 e 3.13 | `pytest -q -m "slow or not slow"`: 1.018 passaram em cada (59,6 s e 56,1 s); cobertura 100%; `ruff check` e `ruff format --check` limpos |
| `check` | 10 bancos do ensaio: código 0, “no problems found” |
| Credencial | 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `pyproject.toml`, `uv.lock`, `ensaio_e6/` (com os `memory.db`), rascunho e `git log --all -p` |
| `consolidation` e armazenamento | `git diff feat/memoria-llm --stat`: só `db.py` (+9) e `store.py` (+4), o `heads_with_previous` da M6.3 |

PRD da E6: §2.4 (achados 15 a 21), notas de evidência na M6.5 e na §8 (caixas desmarcadas) e Status.

### Pendente

- Aprovação da M6.5 pelo responsável (meta de O1 não atingida na parte (b); desvio explicado no achado 18) e assinatura da Definition of Done.
- PRD mãe: O3, D6 e RF-22 a RF-24 reescritos (D-E6-2), resultado e lições da E6.
- Commit, merge `--no-ff` em `feat/memoria-llm` e tag `e6-leitura-extracao`.

---

## 14/12/2026 — E6: M6.4 (Juiz e distratores na avaliação) — entregue e aprovada por critérios

**Branch:** `e6/leitura-extracao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `src/llm_memory/evaluation/dataset.py` (inteiro); `evaluation/run.py` (inteiro); `evaluation/judge.py` (linhas 1–60); `src/llm_memory/cli.py` (`_add_eval_arguments` e `run_eval_command`); `tests/evaluation/test_run.py`, `test_dataset.py`, `test_judge.py` e `tests/test_cli_eval.py` (cabeçalhos, auxiliares e testes da meta).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M6.4.1 | Frase de abstenção nova em `judge.SYSTEM`; `DEFAULT_JUDGE_MODEL = "claude-sonnet-5-5"` (D-E6-7) |
| M6.4.2 | `load_distractors` e `distractor_rng` em `dataset.py`; `--haystack` e `--distractors` na CLI e em `run_eval`; ingestão em ordem de data; erros do refino 3 antes da API |
| M6.4.3 | `heads` em `result.json`; `distractors`, `haystack_sha256` e `heads_per_question` em `summary.json` e na `stdout`; meta de D-E6-9 (a, b, c) no lugar da da E5b |

### Evidências (critérios da M6.4)

| Critério | Teste e resultado |
|---|---|
| Mesmo sorteio; evidência nunca distratora | `test_the_same_question_and_the_same_n_draw_the_same_sessions`; `test_no_evidence_session_and_no_session_without_user_turn_is_ever_a_distractor`: passam |
| `--distractors` sem `--haystack`: erro sem API | `test_a_bad_combination_of_haystack_and_distractors_is_refused_before_any_call`; `test_distractors_without_haystack_or_negative_returns_1_without_calling_the_api`: passam |
| `N = 0` igual à E5b | `test_n_zero_ingests_exactly_the_oracle_events_in_their_order`; testes antigos de `event`s e ordem inalterados: passam |
| Lint, formatação, suíte, cobertura | ver abaixo |

- **Conferência sem custo com o `_s` real** (SHA-256 `d6f21ea9d60a0d56f34a05b609c79c88a451d2ae03597821ea3d5a9678c3a442`; `N = 4`, sem chamar a API): `603deb26` (48 sessões; evidência `answer_8afdebac_1`, `answer_8afdebac_2`) sorteou `58e5adf2` (2023-08-12T03:22), `ultrachat_201507` (2023-09-08T23:53), `sharegpt_QDfpZQ4_0` (2023-10-31T04:52), `7b0dea50_1` (2023-11-29T21:01); `0ddfec37` (50 sessões; evidência `answer_a22b654d_1`, `answer_a22b654d_2`) sorteou `e4881cbd_1` (2023-11-28T09:15), `8fa624b2_9` (2023-12-30T17:17), `4374f9a6_4` (2024-01-03T10:08), `sharegpt_h0fDljQ_12` (2024-01-06T23:40). Nenhuma é de evidência; datas em ordem crescente.
- **Mutações:** 5/5 mortas (evidência fora das candidatas; `--distractors` sem `--haystack`; menos candidatas que `N`; parte (c) da meta; conferência do `N` na retomada, `mutacao_retomada_saida.txt`); lista e saída em `C:/Users/iagoo/AppData/Local/Temp/claude/s/504437840491/scratchpad/an/m6_4/` (`mutacoes_m6_4.json`, `mutacoes_saida.txt`).
- **Suíte:** lint e formatação limpos; testes: 1007 passaram, 11 desmarcados (`slow`), 46,1 s (após a correção); cobertura total 100%; módulos alterados `dataset.py`, `run.py`, `judge.py` e `cli.py` 100%.

### Decisões de implementação e desvios

- Os erros de `load_distractors` (pergunta ausente, candidatas insuficientes, registro malformado) são `DatasetError`; os de combinação de opções são `EvalError`; a CLI devolve 1 nos dois.
- As distratoras sorteadas voltam à ordem do arquivo antes da ordenação por data, para o empate entre elas ser determinístico.
- A parte (c) usa `max(perguntas de valor anterior − 1, 0)`: sem pergunta desse grupo a parte passa.
- `summary.json`: `objective` ganhou `agent_other_version`, `max_other_version`, `agent_previous_correct`, `min_previous_correct` e `parts`; saíram `agent_other_version_current` e `max_other_version_current`.
- Rodada de correção: o `result.json` registra `distractors`; retomar com outro `N` é `EvalError` com o `question_id` e os dois valores, antes da API e sem apagar a pasta (substitui o ponto acima sobre o `N` não registrado); `result.json` sem a chave é refeito.
- Os testes de execução com distratores ficaram em `test_run.py` e os do carregamento em `test_distractors.py` (a pasta de testes não é pacote, então não há importação entre eles).

**Aprovação por critérios** (orquestrador; 1 rodada de correção do subagente: a retomada com outro N reaproveitava resultados em silêncio, agora é `EvalError`).

| Conferência do orquestrador | Resultado |
|---|---|
| Escopo | `git diff --stat`: avaliação (`judge.py`, `dataset.py`, `run.py`), `cli.py`, testes, PRD da E6 e WORKLOG; extração, leitura, servidor MCP e armazenamento intocados |
| Diff | Erros de N e `--haystack` antes de qualquer chamada; ordem por data estável; meta (a)/(b)/(c) de D-E6-9; conferência de N na retomada |
| Suíte rápida | `ruff check` e `ruff format --check` limpos; 1007 passaram, 11 desmarcados, 49 s; cobertura 100% |
| Mutações | 5 de 5 mortas (relatado pelo subagente; `<rascunho>/an/m6_4/`) |
| Documentos | `verificar_prd.py` sem `FALHA`; `verificar_portao.py --etapa E6 --milestone M6.4`: OK |

---

## 14/12/2026 — E6: M6.3 (Leitura no modelo de *skill* e servidor MCP) — entregue e aprovada por critérios

**Branch:** `e6/leitura-extracao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `src/llm_memory/read/reader.py` e `read/__init__.py` (inteiros); `src/llm_memory/mcp_server.py` (linhas 1–150); `src/llm_memory/evaluation/agent.py` (inteiro); `src/llm_memory/storage/store.py` e `db.py` (`get_head`, `get_memory`, `get_event`, `triggers_of`, `heads_list`); `tests/read/test_reader.py` (inteiro), `tests/test_mcp_server.py`, `tests/evaluation/test_agent.py` (linhas 1–260) e `tests/test_cli_serve.py` (linhas 1–215).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M6.3.1 | `list_heads` com `previous` (chave ausente quando não há); consulta única `Store.heads_with_previous` (`db.py`, `store.py`) |
| M6.3.2 | `open_memory` com `previous_title` e `events` (`id`, `date`, `text`, `truncated`); `EVENT_FULL_LIMIT = 20000`, `EVENT_WINDOW = 1000`; corte por janelas unidas, marcadores `[…]` |
| M6.3.3 | `INSTRUCTIONS` e `READ_TOOL_DESCRIPTIONS` literais; `agent.py` sem mudança (já importa as constantes) |
| Testes | `test_reader.py`, `test_mcp_server.py`, `test_cli_serve.py` (`slow`), `test_agent.py`, `test_db.py` atualizados e ampliados |

### Evidências (critérios da M6.3)

| Critério | Teste e resultado |
|---|---|
| `previous` só quando existe | `test_list_heads_leaves_out_the_previous_key_of_a_head_without_previous`; passou |
| `event` no limite inteiro; um a mais cortado; `open_event` inteiro | `test_an_event_with_exactly_the_full_limit_comes_whole`; `test_an_event_one_character_over_the_limit_is_cut_around_the_excerpt`; passaram |
| `isolated`/`merged` recusadas; banco não muda | testes de recusa do `test_reader.py`; `test_open_memory_leaves_the_database_file_unchanged`; `test_reading_never_changes_the_database_file`; passaram |
| Cliente MCP recebe o texto novo | `test_a_client_receives_the_new_instructions_and_read_tool_descriptions`; passou |
| Mutação do corte falha o teste | mutações 1 e 2 mortas |
| Lint, formatação, suíte, cobertura | limpos; ver abaixo |

- **Mutações:** 5/5 mortas (corte removido; `<=` para `<`; `ReadError` do `excerpt` ausente; janelas que se tocam; `previous` sempre presente); lista e saída em `C:/Users/iagoo/AppData/Local/Temp/claude/s/504437840491/scratchpad/an/m6_3/mutacoes_saida.txt`. A recusa de `merged`/`isolated` não foi alterada, então não foi mutada.
- **Suíte:** lint e formatação limpos; testes: 969 passaram, 11 desmarcados (`slow`), 43,8 s; cobertura total 100%; `read/reader.py` 100%. `tests/test_cli_serve.py` e o teste de 5.000 `head`s (`slow`) passaram à parte.

### Decisões de implementação e desvios

- O corte está na §5.3 do PRD (`*M6.3:*`): `str.find`, janelas que se tocam viram uma, `[…]` no começo e no fim; `excerpt` ausente é `ReadError` com os `id`s da `memory` e do `event`.
- `NotRequired` em `TypedDict` gerou esquema de saída válido no SDK `mcp`: sem troca por `null`.
- Dois `ReadError` a mais, sem *fallback*, para o que a chave estrangeira já impede (`event` ou `previous` inexistente); testados por `monkeypatch`.
- Acréscimo ao `Store`: `heads_with_previous` (uma consulta; `heads_list` segue para a avaliação).
- O teste de `open_memory` da `depths` deixou de conferir que o `id` do sucessor não aparece em `repr` (a data `2020` colidia com o `id`); passou a conferir que o texto do sucessor não aparece.

**Aprovação por critérios** (orquestrador; 0 rodadas de correção do subagente; esforço high: algoritmo de corte sem modelo no PRD).

| Conferência do orquestrador | Resultado |
|---|---|
| Escopo | `git diff --stat`: leitura, `db.py`/`store.py` (só `heads_with_previous`, leitura), servidor MCP, testes, PRD da E6 e WORKLOG; extração, `consolidation` e avaliação intocadas |
| Diff de `reader.py` | Corte conforme o refino `*M6.3:*` (janelas, junção, `[…]`, `ReadError` sem *fallback*); `previous_title` de `get_memory` (a `previous` está sempre nas `depths`, D5) |
| Teste alterado | `str(world.home) not in repr` → `"Lisbon" not in repr` em `open_memory` das `depths`: a igualdade completa do dicionário, logo acima, já impede expor o sucessor |
| Suíte rápida | `ruff check` e `ruff format --check` limpos; 969 passaram, 11 desmarcados, 43 s; cobertura 100% |
| Mutações | 5 de 5 mortas (relatado pelo subagente; lista e saída em `<rascunho>/an/m6_3/`) |
| Documentos | `verificar_prd.py` sem `FALHA`; `verificar_portao.py --etapa E6 --milestone M6.3`: OK |

---

## 14/12/2026 — E6: M6.2 (Extração com valores no `title`) — entregue e aprovada por critérios

**Branch:** `e6/leitura-extracao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `src/llm_memory/ingestion/extract.py` (linhas 1–30: docstring e `SYSTEM_PROMPT`) e `tests/ingestion/test_extract.py` (linhas 1–60).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M6.2.1 | Linha do `title` do `SYSTEM_PROMPT` trocada pelo texto da §5.2 (D-E6-6); comentário do módulo diz que o *prompt* é o da M2.1 com o `title` da M6.2. Resto de `extract.py` intacto |
| Testes | `test_the_system_prompt_is_the_final_text_from_m2_1` renomeado para `test_the_system_prompt_has_the_title_rule_of_m6_2`: confere a frase nova, “One fact per memory”, o segundo exemplo e a ausência de “no dates unless they are the fact itself” |

### Evidências (critérios da M6.2)

| Critério | Teste e resultado |
|---|---|
| *Prompt* com o texto da §5.2 e sem a frase antiga | `test_the_system_prompt_has_the_title_rule_of_m6_2`: passou |
| Verificação literal e novas tentativas (D20) | demais testes de `tests/ingestion/test_extract.py`, inalterados: passaram |
| Lint, formatação, suíte e cobertura | ver Suíte abaixo |

- **Mutações:** nenhuma (texto de *prompt*, SKILL.md §7).
- **Suíte:** lint e formatação limpos; testes: 954 passaram, 11 desmarcados, 43,42 s; cobertura total 100%; `ingestion/extract.py` 100%.

### Decisões de implementação e desvios

- Nenhuma chamada à API; testes só com o `FakeClient`.
- O teste também confere o segundo exemplo da §5.2 (`The user has had the cat Luna for about 9 months.`).

**Aprovação por critérios** (orquestrador; 0 rodadas de correção do subagente).

| Conferência do orquestrador | Resultado |
|---|---|
| Escopo | `git diff --stat`: só `extract.py`, `test_extract.py`, PRD da E6 e WORKLOG |
| Texto da §5.2 | Diff de `extract.py` conferido: linha do `title` igual ao texto decidido (D-E6-6); resto do *prompt* intacto |
| Suíte rápida | `ruff check` e `ruff format --check` limpos; 954 passaram, 11 desmarcados, 51 s; cobertura 100% |
| Documentos | `verificar_prd.py` sem `FALHA`; `verificar_portao.py --etapa E6 --milestone M6.2`: OK |
| Mutações | Nenhuma: texto de *prompt*, sem regra de integridade (SKILL.md §7) |

---

## 14/12/2026 — E6: PRD v1.0 e M6.1 aprovados

**Branch:** `e6/leitura-extracao` ainda não criada (a E5b não teve merge). Sem commit: o PRD da E6 entra no git junto da branch, depois da E5b.

**Documentos abertos antes da tarefa:** PRD da E6 (inteiro, escrito nesta sessão); PRD mãe (cabeçalho, §13.1, §13.4, D19, D22); WORKLOG (entrada do PRD da E6 em rascunho).

O responsável: “aprovado, concordo com as propostas da E6”.

| Item | Registro |
|---|---|
| PRD da E6 | v1.0; M6.1 aprovada (5 submilestones e 3 critérios com evidência: achados 1 a 14) |
| Decisões | D-E6-1 a D-E6-10 decididas como propostas; D-E6-1 (D19): M6.1 US$ 0,7603 aceito e US$ 0,90 no ensaio (`--max-cost-usd 0.85`); D-E6-2 altera D6 e O3; D-E6-9 (D22): meta do O1 fixada antes do ensaio |
| PRD mãe | v1.43: situação das etapas, histórico, D19 e D22 |
| Portão | Aberto pela aprovação; a M6.2 só começa na branch `e6/leitura-extracao`, criada de `feat/memoria-llm` depois do merge e da tag da E5b |

### Pendente
- Aprovação da M5b.4, assinatura da DoD, merge e tag da E5b (pré-requisito da E6).
- Depois: criar `e6/leitura-extracao`, commitar o PRD da E6 (`docs(e6): PRD da leitura-extracao e M6.1 (reconhecimento) aprovada`) e delegar a M6.2.

---

## 14/12/2026 — E6: PRD leitura-extracao (rascunho)

**Branch:** `e6/leitura-extracao` **não criada**: a E5b (M5b.4 entregue, sem commit) ainda não teve merge em `feat/memoria-llm`; o PRD foi escrito na árvore de `e5b/avaliacao` e a branch nasce depois do merge da E5b. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skill prd-etapas (SKILL.md, modelos do PRD de etapa e do WORKLOG §1 e §6, `aplicar_lote.py`); PRD mãe (inteiro); PRD da E5b (§1–§7, achados 1–25); WORKLOG (entrada da M5b.4); `mcp_server.py`, `read/reader.py`, `evaluation/agent.py`, `answer.py`, `judge.py`, `run.py` (parte), `ingestion/extract.py`, `consolidation/decide.py`, `context.py`, `candidates.py` (parte), `cli.py` (`eval`), `llm.py` (`AnthropicClient`); saídas do ensaio da E5b (26 `result.json` e `memory.db`, só leitura).

O responsável: “olhe para os resultados obtidos na sessão "item 5b do prd memoria-llm". análise para determinar quais foram os motivos do desempenho insastifatório da memoria. proponha melhorias para que a memoria tenha um desempenho satisfatório. […] teste as melhorias.”; depois: “os titulos servem para o agente saber qual memoria usar, a partir do momento que seleciona a memoria, o evento da memora a as informações da memoria devem entrar no contexto, assim como ocorre com skill.”; e: “sim, escreva o PRD da E6”.

**Custo real (M6.1):** US$ 0,7603 e 305 chamadas, a pedido do responsável (“teste as melhorias”), sem orçamento formal; aceitação proposta em D-E6-1.

### Entregue
- `docs/PRDs/PRD-E6-leitura-extracao.md` v0.1: 14 achados (7 sem custo, 7 da M6.1), 5 milestones (M6.1 entregue), 10 decisões propostas (D-E6-1 a D-E6-10), DoD e riscos.
- PRD mãe v1.42: E6 no plano (§13.1), na situação das etapas e no histórico; D19 → D-E6-1, D22 → D-E6-9; alteração de D6 e O3 proposta (D-E6-2).

### Medições que sustentam o PRD (scripts descartáveis em `<rascunho>/an/`; variantes aplicadas em tempo de execução, sem tocar no repositório)

| Medição | Resultado | Custo |
|---|---|---|
| Leitura v2 nos 26 bancos da E5b | `agent` 21 de 22 conferido (E5b 19); 3.145 *tokens* por resposta | US$ 0,1926 |
| Extração v2 (2 perguntas) | `title`s com “6/9 months” e “7/10”/“7/22” | US$ 0,0014 |
| Pipeline com extração v2 e leitura v2 (11 perguntas, 8 nunca usadas) | `agent` 11, `flat_dated` 11, `succession` 10; juiz 33 de 33 conferido | US$ 0,2625 |
| Leitura v3 (modelo de *skill*) nos 26 e nos 11 bancos | 21 de 22 e 11 de 11 conferidos; +8% e +11% de *tokens*; 0 `event` repetido | US$ 0,2887 |
| Juiz com regra nova de abstenção (6 julgamentos) | Haiku 4 de 6, Sonnet 6 de 6 | US$ 0,0151 |
| Tamanho dos `event`s (sem custo) | só usuário mediana 1.365 caracteres; sessão completa 13.710 (máx. 23.055); `_s` até 78.117 | — |

### Pendências e observações
- Aprovação do PRD (= aprovação da M6.1) e das decisões D-E6-1 a D-E6-10, em especial D-E6-1 (gasto da M6.1 e US$ 0,90 para o ensaio), D-E6-2 (altera D6 e O3) e D-E6-9 (meta do O1).
- Antes da E6: aprovação da M5b.4, DoD, merge e tag da E5b; depois, criar `e6/leitura-extracao` a partir de `feat/memoria-llm` e commitar este PRD com a M6.1 aprovada.
- Nenhum código da E6 escrito; `src/` e `tests/` sem mudança.
