# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 14/12/2026 — E8: M8.11 (Teste amplo) — entregue

**Branch:** `e8/sintese-list-heads` (HEAD `d786bda`, sem commit). Custo autorizado: US$ 2,80 (D-E8-17), `--max-cost-usd 2.50`, uma execução.

| Item | Registro |
|---|---|
| `eval` | 15 perguntas, 10 distratores, código 0, 1.600 s, 15 de 15 `result.json`; 64,1 `head`s por pergunta |
| Custo | US$ 2,5018: extração 0,1329; consolidação 1,0107; resposta 1,3090; juiz 0,0491. Por pergunta 0,1668 (0,113 a 0,287) |
| `correct` total | `agent_plain` 14, `agent` 14, `agent_checked` 15, `flat_dated` 14 |
| Por tipo | `multi-session` 6/6/6/6; `temporal-reasoning` 6/6/6/6; `single-session-user` 2/2/3/2 (ordem: plain, agent, checked, flat) |
| Meta D-E8-17 | atingida: 15 ≥ 14 e 0 pioras de `agent_plain` para `agent_checked` |
| (a) e (b) | (a) 14 ≥ 14; (b) 0 pioras; objetivo O1 “met” no resumo |
| Mudanças | `agent_plain`→`agent`: 0; `agent`→`agent_checked`: 1 melhora (`ec81a493`), 0 pioras |
| Conferência à mão | 15 rótulos contra o gabarito e as respostas. Único erro, `ec81a493` (gabarito 500): o usuário diz que o pôster é “edição limitada de 500 cópias” e o pôster veio com o álbum; 3 condições respondem 500 do pôster, `flat_dated` (conversa inteira) também; `memory` 60 abriu e tem o dado; erro de raciocínio sobre frase ambígua, gabarito discutível; a conferência corrigiu |
| Limite de turnos | 0 em 15 (leitura e conferência) |
| Paráfrases | 15 marcados em 9 bancos; 1 `memory` descartada (`gpt4_e414231e`). Amostra de 6: 3 de fato (“Debussy”, “splurge”, “loved last trip”); 3 falsos positivos (“rewrite”/“re-write”, “booking”/“book”, “3 mar” de data do e-mail fora do trecho) |
| O5 | Entrada média: `agent_plain` 14.951, `agent` 12.754, `agent_checked` 20.411, `flat_dated` 4.998 tokens. Custo por resposta: 0,0327; 0,0274; 0,0439; 0,0107 |
| `check` | 15 de 15 “no problems found” (`LLM_MEMORY_HOME` em cada pasta) |
| Suíte | `pytest -q -m ""`: 1131 passed em 3.12 (101 s) e em 3.13 (67 s), cobertura 100%; `ruff check` e `format --check` limpos; `.venv` em 3.13 |
| Credencial | 0 em `src`, `tests`, `docs`, `WORKLOG.md`, saída do `eval` (com os `.db`) e `git log --all -p` |
| Escopo | `git diff --stat feat/memoria-llm...HEAD -- src/llm_memory/consolidation` vazio; nenhum código, teste ou configuração alterado |

**Desvios:** o gasto passou de 2,50 por 0,0018 (o `eval` só para antes de uma pergunta); dentro dos US$ 2,80. **Pendências:** aprovação do responsável (checklist da §8); M8.11.5 (PRD mãe e Definition of Done) é do orquestrador e do responsável.

---

## 14/12/2026 — E8: D-E8-17 decidida; M8.11 autorizada

**Branch:** `e8/sintese-list-heads`. Commit `docs(e8): D-E8-17 decidida; ensaio da M8.11 autorizado`.

O responsável: “aprovado, rode o teste com 15 perguntas”.

| Item | Registro |
|---|---|
| D-E8-17 | 15 perguntas inéditas (tabela da M8.11); meta na resposta entregue; US$ 2,80, `--max-cost-usd 2.50`, uma execução |
| Delegação | Subagente Sonnet, esforço médio: ensaio sem código novo, especificação fechada |

---

## 14/12/2026 — E8: M8.10 aprovada; M8.11 (teste amplo) proposta

**Branch:** `e8/sintese-list-heads`. Commit `docs(e8): M8.10 aprovada; desvio aceito; M8.11 proposta`.

**Documentos abertos antes da tarefa:** PRD da E8 (M8.10, §8, decisões), PRD mãe (Situação das etapas), dados do LongMemEval oracle.

O responsável: “aceito o desvio, aprovo a M8.10. faça um teste mais amplo com novas perguntas”.

| Item | Registro |
|---|---|
| M8.10 | Aprovada; M8.10.5 e checklist da §8 transferidos para a M8.11; merge e tag esperam a M8.11 |
| Desvio aceito | Meta (a) e (b) de D-E8-8 não atingidas na `6d550036` (achado 26); a resposta entregue não piorou |
| Perguntas da M8.11 | 15 inéditas (92 ids citados em PRDs e WORKLOG excluídos), `random.Random(811)`: 6 `multi-session`, 6 `temporal-reasoning`, 3 `single-session-user`; `knowledge-update` esgotado |
| D-E8-17 | Aberta: 15 perguntas, US$ 2,80, `--max-cost-usd 2.50`; alternativa 10 perguntas, US$ 1,90 |

---

## 14/12/2026 — E8: correção do falso positivo de data (pedido do responsável)

**Branch:** `e8/sintese-list-heads`. Commit `fix(e8): número com sufixo ordinal do trecho conta na conferência da description`.

**Documentos abertos antes da tarefa:** PRD da E8 (linhas 92–93, 137), WORKLOG (topo), `summary.json` e `result.json` da M8.10.

**Pedido do responsável:** O responsável: “sim, corrija o falso positivo da data”.

| Item | Registro |
|---|---|
| Causa | `[^\W_]+` deixa `15th` como uma palavra; a `description` “15 feb” traz `15`, que não estava no trecho. Dois casos nos 9 marcados: `b5ef892d` (“15 feb”) e `gpt4_d84a3211` (“20 April”) (achado 30) |
| Correção | [verify.py](src/llm_memory/ingestion/verify.py): `_ORDINAL` e uma linha em `_check_description` que acrescenta o número sem sufixo às palavras conhecidas |
| Teste | `test_a_number_passes_only_when_the_excerpt_has_it_with_an_english_ordinal_suffix` (3 casos: `15th`; `1st`, `2nd`, `3rd`; `16` ausente continua marcado) |
| Mutação | 1/1 morta, relatada pelo subagente (Sonnet, esforço médio: regra fechada e pequena); lista em `scratchpad/m810fix/mutacoes.json` |
| Suíte (orquestrador) | ruff e formatação limpos; 1.120 aprovados, 11 desmarcados (lentos), 52 s, cobertura 100% |
| Custo real | nenhum; o ensaio da M8.10 não foi refeito (a correção só tira a marca de dois `trigger`s, não muda a leitura) |
| `0a995998` | Limite do gabarito: 3 conta “devolver” e “buscar” as botas já trocadas; as 4 condições, inclusive `flat_dated`, respondem 2 (achado 30) |

---

## 14/12/2026 — E8: M8.10 (Ensaio real e encerramento) — entregue

**Branch:** `e8/sintese-list-heads`. Sem commit; só PRD da E8 e WORKLOG alterados. Dados em `scratchpad/m810/`.

**Custo real autorizado:** D-E8-16: US$ 1,40; `--max-cost-usd 1.20`; uma execução.

| Item | Registro |
|---|---|
| `eval` | Código 0, 841 s, 8 de 8 perguntas, uma execução; hashes dos dados conferem |
| Custo | US$ 1,3479: extração 0,0744; consolidação 0,5689; resposta 0,6769; juiz 0,0277 (US$ 0,1685 por pergunta) |
| `correct` (de 8) | `agent_plain` 7; `agent` 6; `agent_checked` 7; `flat_dated` 7 |
| Meta (a), (b), (c) | (a) não (6 < 7); (b) não (1 piora: `6d550036`); (c) sim (0 pioras, 1 melhora) |
| Mudanças | `agent_plain`→`agent`: 1 piora (`6d550036`); `agent`→`agent_checked`: 1 melhora (a mesma) |
| Conferência à mão | Rótulos corretos. `6d550036`: `agent` diz 1 projeto (“solo”), mesmo erro da M8.6 e M8.7.3; abriu as mesmas `memory`s que `agent_plain`; `previous` não foi necessário. `0a995998` `wrong` nas 4 (2 × 3), já era |
| Limite de turnos | 0 de 8 (leitura e conferência) |
| Paráfrases e descartes | 9 `trigger`s marcados, 0 `memory`s descartadas; 3 lidos: 1 paráfrase leve (“unknown”), 1 paráfrase de fato, 1 falso positivo (“15 feb”) |
| O5 | Entrada por resposta: 14.558 / 12.298 / 19.710 / 4.854 tokens; custo US$ 0,0319 / 0,0266 / 0,0424 / 0,0103 (`agent_plain` / `agent` / `agent_checked` / `flat_dated`) |
| `ask` real | `gpt4_d84a3211`, `--date 2023-05-05`: US$ 185 (correto), 21.335 tokens de entrada, ≈ US$ 0,05; `memory.db` com o mesmo hash antes e depois |
| `check` | “no problems found” nos 8 bancos; hashes dos 8 `memory.db` iguais |
| Suíte | 1.128 passam em 3.12 (130 s) e 3.13 (80 s), cobertura 100%; `ruff` e formatação limpos; `.venv` em 3.13 |
| Credencial | 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `m810/` (com `.db`) e `git log --all -p` |
| Escopo | `git diff --stat feat/memoria-llm...HEAD -- src/llm_memory/consolidation` vazio |

### Decisões de implementação e desvios

- Desvio da meta: (a) e (b) falham só por `6d550036` no `agent` (leitura sem conferência), erro estável em 3 ensaios; a conferência o corrige (achados 25 e 26). Decisão sobre a meta é do responsável.
- Falso positivo na conferência de palavras: data abreviada (“February 15th” → “15 feb”) é marcada como paráfrase (achado 28).
- O `result.json` guarda as chamadas de ferramenta do `agent` dentro de `agent_checked.read`; o `agent` não repete o campo.
- Nenhum código, teste ou configuração alterado.

### Pendente

- Aprovação da M8.10 e Definition of Done da E8 pelo responsável.
- Merge e tag.
- PRD mãe pelo orquestrador.

---

## 14/12/2026 — E8: D-E8-16 decidida; M8.10 autorizada

**Branch:** `e8/sintese-list-heads`.

O responsável: “aprovado, rode o ensaio da M8.10”.

| Item | Registro |
|---|---|
| **Custo real autorizado** | D-E8-16: US$ 1,40; `--max-cost-usd 1.20`; uma execução, mais um `ask` real |
| M8.10 | Delegada a subagente até a entrega |

---

## 14/12/2026 — E8: M8.9 (Paráfrase marcada no trigger) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; sem correção). Commits `ede46ab` (código) e `docs(e8): M8.9 aprovada por critérios`, sem push. Conferência: M8.9 intermediário; `effort` high (esquema e dados persistidos); M8.9.1–M8.9.4 e 4 critérios com teste; suíte inteira reexecutada: 1.128 passaram, 79,7 s, cobertura 100%; mutações 5/5 (relatado pelo subagente); nada a decidir (refinos: API `(title, description, excerpts, paraphrase)`; contagem no `eval` só das `memory`s recém-gravadas); verificadores sem `FALHA`.

**Branch:** `e8/sintese-list-heads`. Sem commit. Nenhuma chamada à API real. Mutações no rascunho (`scratchpad/m89/`).

**Documentos abertos antes da tarefa:** M8.9 e D-E8-15 do PRD da E8; `db.py`, `surface.py`, `check.py`, `store.py`, `verify.py`, `extract.py`, `ingest.py`, `reader.py`, `mcp_server.py` e `evaluation/run.py`.

Implementação por subagente Sonnet, esforço high (esquema e integridade de dados persistidos).

| Submilestone | Entrega |
|---|---|
| M8.9.1 | `triggers.paraphrase` (INTEGER NOT NULL, CHECK 0/1), `SCHEMA_VERSION = 4`, `Trigger.paraphrase`, `merged` copia, `broken_merge` compara; imutabilidade já cobria a tabela inteira (teste novo do `UPDATE`) |
| M8.9.2 | `verify_memories` aceita a `memory` com palavra fora marcada e lista a posição em `paraphrased`; `extract` pede nova tentativa por recusa ou paráfrase; depois de 2, grava marcada; `description` vazia segue recusada e o motivo `invalid description` vale só para ela |
| M8.9.3 | `list_heads` com o prefixo `[paraphrase] `; `open_memory` com `paraphrase` booleano; frase nas `INSTRUCTIONS` e campo na descrição de `open_memory` |
| M8.9.4 | `result.json` com `paraphrase_triggers` e `discarded_memories`; totais no `summary.json` e uma linha em `format_summary` |

| Critério | Evidência |
|---|---|
| Paráfrase persistente grava marcada | `test_a_persistent_foreign_word_in_the_description_saves_the_memory_marked_as_paraphrase`; mutação 4 morta |
| Banco recusa valor fora de 0 e 1 e ausente; v3 recusado | `test_triggers_refuses_a_paraphrase_that_is_not_zero_or_one`, `..._an_absent_or_null_paraphrase`, banco v1 a v3; mutações 1 e 2 mortas |
| `merged` leva a marca | `test_merged_points_leaving_..._with_the_paraphrase_mark`; mutações 3 e 5 mortas |
| Suíte | `ruff` e formatação limpos; 1.128 passam em 68 s; cobertura 100% |

Mutações: 5 de 5 mortas (CHECK; NOT NULL; `merged` sem copiar; paráfrase descartada; `broken_merge` sem a marca).

**Decisões e desvios:** `add_event_with_heads` recebe tuplas de 4 (`title`, `description`, `excerpts`, `paraphrase`), sem valor padrão; `head_descriptions()` devolve `(description, paraphrase)`; no `eval`, os `trigger`s marcados são contados logo depois de cada ingestão (sem duplicar as cópias do `merged`); `result.json` sem as contagens novas é `EvalError` (“use another --out”). Sem desvio da especificação.

Pendente: aprovação da M8.9 e orçamento da M8.10.

---

## 14/12/2026 — E8: D-E8-15 decidida; M8.9 e M8.10 incluídas

**Branch:** `e8/sintese-list-heads`. Sem commit.

O responsável: “ao invés de bloquear, marque que o trigger com um tag que indique se houve parafrase ou não”.

| Item | Registro |
|---|---|
| D-E8-15 | Paráfrase persistente grava a `memory` com `paraphrase = 1` no `trigger`; a nova tentativa continua; `description` vazia continua recusada |
| D-E8-14 | Substituída por D-E8-15 (sem diagnóstico pago) |
| M8.9 | Esquema v4, extração, leitura e `eval` com a marca; delegada a subagente (`effort` high: esquema e integridade de dados persistidos) |
| M8.10 | Novo ensaio; orçamento a decidir pelo responsável |

---

## 14/12/2026 — E8: M8.8 interrompida no ensaio

**Branch:** `e8/sintese-list-heads`. Sem commit. **Custo real autorizado:** D-E8-13: US$ 1,40; `--max-cost-usd 1.20`; uma execução.

| Item | Registro |
|---|---|
| Hashes | oracle `821a2034…38620c` e `_s` `d6f21ea9…c3a442`, iguais |
| `eval` | Código 1, 216 s; saída em `m88/` no rascunho; sem `summary.json` |
| Completas | `0a995998` (US$ 0,1352; 4 condições `wrong`, como na M8.6) e `6d550036` (US$ 0,1633; `agent_plain`, `agent` e `agent_checked` `correct`) |
| Interrupção | `gpt4_59c863d7`: “no valid memory was extracted; nothing was saved; 2 discarded: invalid description” |
| Gasto | ≈ US$ 0,31 (0,2985 nas completas + extração parcial) |
| Não feito | Conferência, `ask`, `check`, suíte 3.12/3.13, credencial: ensaio não chegou ao fim; nada reexecutado |

Pendente: D-E8-14 (diagnóstico, correção e novo ensaio, ≈ US$ 1,45).

---

## 14/12/2026 — E8: M8.7 aprovada por critérios

**Branch:** `e8/sintese-list-heads`. Commits `4a25abb` (código) e `docs(e8): M8.6 entregue, M8.7 aprovada por critérios`, sem push.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M8.7 é intermediário (a M8.8 é o último) |
| Subagente | `effort` medium: textos fixados em D-E8-11 e D-E8-12; teste descartável com teto |
| Tudo atendido | M8.7.1 a M8.7.3 e os 2 critérios; `summary.json` da M8.7.3 conferido pelo orquestrador: (a), (b) e (c) atendidos, limite 0 em 8 |
| Suíte limpa | Reexecutada: `ruff` limpo, 1.096 testes rápidos, cobertura 100% (suíte inteira 1.107, relatada pelo subagente); texto de *prompt* sem mutação |
| Nada a decidir | D-E8-11 a D-E8-13 decididas; gasto US$ 0,4094 de 0,60. Ressalva (achado 22): o `agent` variou em `6d550036` entre M8.6 e M8.7.3 (uma amostra por condição) |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M8.8`: sem `FALHA` |

Próximo: M8.8 (novo ensaio real, US$ 1,40, `--max-cost-usd 1.20`), delegada a subagente.

---

## 14/12/2026 — E8: M8.7.3 (teste descartável da leitura e da conferência) — entregue

**Branch:** `e8/sintese-list-heads`. Sem commit. Script e saídas no rascunho (`scratchpad/m873/`), nada no repositório.

**Custo real autorizado:** D-E8-13: US$ 0,60; uma execução.

| Item | Resultado |
|---|---|
| Gasto | US$ 0,4094 (resposta 0,3815; juiz 0,0280); 8 de 8 completas; teto não atingido |
| `correct` (de 8) | `agent_plain` 5 · `agent` 6 · `agent_checked` 7 · `flat_dated` 5 (juiz único sobre as 4 respostas) |
| (a) `agent` ≥ `agent_plain` | Atendido: 6 ≥ 5 |
| (b) `agent_plain` correta e `agent` não | Nenhuma |
| (c) `agent` correta e `agent_checked` não | Nenhuma |
| Mudanças contra a M8.6 | `agent`: `gpt4_d84a3211` errada → certa; `6d550036` certa → errada. `agent_checked`: `6d550036`, `gpt4_59c863d7`, `3a704032` erradas → certas. `agent_plain` e `flat_dated`: contagem igual, sem mudança de rótulo de conjunto |
| Limite de turnos | 0 de 8 (leitura e conferência) |
| `gpt4_d84a3211` | Abriu `memory` 26, 58, 64 e, na conferência, 33 (`previous` do 64): US$ 120 achado; resposta US$ 185, `correct` |
| Só `wrong` em todas | `0a995998` |
| Custo por resposta (média) | Leitura 0,0251 (M8.6 `agent` 0,0163); com conferência 0,0477 (M8.6 `agent_checked` 0,0457); *tokens* de entrada 22.065 por resposta completa |

- Pendente: aprovação da M8.7 e a M8.8 (novo ensaio com `--max-cost-usd 1.20`).

---

## 14/12/2026 — E8: D-E8-12 e D-E8-13 decididas; M8.7.3 autorizada

**Branch:** `e8/sintese-list-heads`. Código da M8.7.1 e M8.7.2 no commit `4a25abb` (revisão: `ruff` limpo, 1.096 testes rápidos, cobertura 100%).

O responsável: “aprovado, mantenha a conferência e rode o teste”.

| Item | Registro |
|---|---|
| D-E8-12 | Decidida: texto novo do `CHECK`; conferência mantida e obrigatória (D-E8-6 segue a regra da E7) |
| D-E8-13 | Decidida: US$ 0,60 na M8.7.3; US$ 1,40 na M8.8 com `--max-cost-usd 1.20` |
| **Custo real autorizado** | M8.7.3: até US$ 0,60, uma execução, nos 8 bancos da M8.6 |

---

## 14/12/2026 — E8: M8.7.1 e M8.7.2 (textos da leitura e da conferência) — entregues

**Branch:** `e8/sintese-list-heads`. Sem commit.

- `src/llm_memory/mcp_server.py`: `INSTRUCTIONS` com o texto de D-E8-11 (o *harness* importa o mesmo).
- `src/llm_memory/harness.py`: `CHECK` com o texto de D-E8-12. `MAX_TURNS` 6 e `MAX_CHECK_TURNS` 4 mantidos.
- `tests/test_harness.py`: `CHECK_TEXT` atualizado; `test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones` confere o `CHECK` novo; `test_the_harness_reads_the_same_instructions_text_as_the_mcp_server` segue valendo. Nenhum teste indicou que a busca retroativa não cabe nos turnos.
- Suíte inteira: `ruff` e formatação limpos; 1.107 passaram em 110 s; cobertura 100%. Nenhuma chamada à API real.
- Pendente: M8.7.3 (teste pago nos 8 bancos), aguarda D-E8-13.

---

## 14/12/2026 — E8: D-E8-11 decidida com a variante do responsável

**Branch:** `e8/sintese-list-heads`. Sem commit: vai com a M8.7.

O responsável: “mude a instrução para que caso ele não encontre a informação que procura na memroai acessada, mesmo verificando o evento (o que já é feito), que ele retroaja, repetindo o fluxo de busca até chegar na semente ou nem um nó onde esteja explicitamente registrado que a informação não existe”.

| Item | Registro |
|---|---|
| D-E8-11 | Decidida com a variante: busca retroativa pelo `previous` (`memory` e `event`) até a semente ou até um nó que registre a inexistência; texto em §9 |
| M8.7.1 e M8.7.2 | Delegadas a subagente (sem custo); D-E8-12 implementada pela ordem “não é para ter piora”, a confirmar pelo responsável |
| M8.7.3 e M8.8 | Aguardam D-E8-13 (orçamento) |

---

## 14/12/2026 — E8: pedido de ajuste depois da M8.6; M8.7 e M8.8 propostas

**Branch:** `e8/sintese-list-heads`. Correção do teste `slow` do `serve` (achado 19): commit `259cdbe`; suíte inteira 1.107 passaram, cobertura 100%. Sem commit dos documentos: aguardam a aprovação.

**Documentos abertos antes da tarefa:** Status, §2.4, M8.6, `Resumo e sequência` e §9 do PRD da E8; `harness.py` (`CHECK`) e `mcp_server.py` (`INSTRUCTIONS`); `summary.json` e `result.json` da M8.6.

O responsável: “ajuste a implementação, pois não é para ter piora nos resultados”.

| Item | Registro |
|---|---|
| Conferência própria | `summary.json` da M8.6 conferido: meta (a) sim, (b) não; custo US$ 1,4041 |
| Causa da piora do `agent` | Achado 20: respondeu pelos `triggers` sem abrir; o preço estava na versão anterior (`previous`) |
| Causa das pioras da conferência | Achado 21: excesso de cautela pelo texto `CHECK` |
| Sínteses sem número dos `excerpts` | 5 de 562 (0,9%), script `m86/numeros.py` no rascunho, sem custo |
| Proposta | M8.7 (ajuste das instruções e do `CHECK`, teste descartável nos 8 bancos) e M8.8 (novo ensaio); D-E8-11 a D-E8-13 (US$ 2,00 a mais) |

Pendente: aprovação de M8.7, M8.8 e D-E8-11 a D-E8-13; D-E8-6 continua aberta; aceite do gasto da M8.6 (US$ 0,0041 acima de D-E8-1).

---

## 14/12/2026 — E8: M8.6 (Ensaio real e encerramento) — entregue

Branch `e8/sintese-list-heads`; sem commit (a tarefa só altera documentos). **Documentos abertos:** PRD E8 (M8.6, §8, D-E8-1, D-E8-6, D-E8-8, D-E8-10), `result.json` e `summary.json` do ensaio, `config.py` e a ajuda de `ask`/`check`.

**Custo real autorizado:** D-E8-1: US$ 1,40; `--max-cost-usd 1.35`; uma execução.

| Evidência | Resultado |
|---|---|
| `eval` | Saída 0, 878 s, 8 de 8 `result.json`; hashes do *oracle* (`821a2034…38620c`) e do `_s` (`d6f21ea9…c3a442`) conferidos |
| Custo | **US$ 1,4041** (extração 0,0709, `consolidation` 0,5804, respostas 0,7247, juiz 0,0282): acima do teto 1,35 e de D-E8-1 (1,40) em 0,0041; `ask` ≈ 0,03 |
| Meta D-E8-8 | **Não atingida**: `correct` `agent_plain` 5, `agent` 6, `agent_checked` 4, `flat_dated` 5; (a) sim, (b) não (1 regressão: `gpt4_d84a3211`) |
| Mudanças | `agent_plain` para `agent`: +2 (`6d550036`, `3a704032`), −1; `agent` para `agent_checked`: +1, −3 (`6d550036`, `gpt4_59c863d7`, `3a704032`) |
| Conferência à mão | 12 rótulos não `correct` lidos contra o esperado: nenhum errado; causa da regressão: `description` da memória 64 sem o preço |
| Recusas de `description` | Não medidas: o `eval` não registra descartes; 148 chamadas de extração para 106 `event`s (indício) |
| O5 por resposta (US$; *tokens* de entrada) | `agent_plain` 0,0344; 15.030 · `agent` 0,0163; 7.495 · `agent_checked` 0,0457; 20.665 · `flat_dated` 0,0104; 4.930 |
| `ask` | `e831120c`, `--date 2023-05-30`: 3,5 semanas, correto; 16.721 *tokens* de entrada; `memory.db` com o mesmo hash antes e depois |
| `check` | 8 bancos: “no problems found” |
| Suíte 3.12 e 3.13 | Cada uma: 1.106 passam, **1 falha** (`test_serve_over_real_stdio_records_an_event_and_reads_the_history`, desatualizado desde a M8.4), cobertura 100%; `ruff` e formatação limpos; `.venv` no 3.13 |
| Credencial | 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saída do ensaio (com `.db`) e `git log --all -p` |
| Escopo | `git diff --stat feat/memoria-llm...HEAD -- src/llm_memory/consolidation` vazio |

Achados 13 a 19 no PRD E8, §2.4.

### Decisões de implementação e desvios

- Teto estourado: o `--max-cost-usd` é conferido entre perguntas; a última passou do teto (US$ 1,4041). Nada reexecutado.
- Proposta para D-E8-6 (não decide): conferência opcional e desligada por padrão; `agent_checked` 4 contra `agent` 6, custo 2,8 vez; reavaliar com mais perguntas.
- Teste `slow` de `serve` falha por `triggers` no `list_heads`; não corrigido (fora do escopo da tarefa).

### Pendente

- Aprovação da M8.6 e assinatura da Definition of Done (§8) pelo responsável; D-E8-6; aceite do desvio de custo.
- Corrigir o teste `slow` de `serve`; decidir se o `eval` passa a registrar descartes de `description`.
- Merge e tag; PRD mãe (M8.6.5) pelo orquestrador.

---

## 14/12/2026 — E8: M8.5 (Avaliação com e sem síntese) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção). Branch `e8/sintese-list-heads`; commits de código e de documentação, sem push (não pedido).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M8.5 é intermediário |
| Subagente | `effort` medium: especificação fechada (§5.5, D-E8-7, D-E8-8) |
| Tudo atendido | M8.5.1, M8.5.2 e os 4 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1.096 passaram, 11 desmarcados, 63,8 s; cobertura 100%; mutações 3/3 mortas (relatado pelo subagente); custo da `agent_plain` conferido no código: entra em `stages["answer"]` e no teto, só o `agent` fica de fora |
| Nada a decidir | Nenhuma D-E8 aberta. Refinos `*M8.5:*`: parte (a) só falha junto com a (b), registradas em separado como D-E8-8 pede; `limit` do resumo só da `agent_checked` |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M8.5`: sem `FALHA` |
| Publicação | Commits `1a585cf` (código) e `docs(e8): M8.5 aprovada por critérios` |

**Documentos abertos antes da tarefa:** PRD E8 (§5.5, M8.5, D-E8-7, D-E8-8), `answer.py`, `run.py`, `judge.py`, ajuda do `eval` na CLI e os testes de `evaluation/` e do `eval`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M8.5.1 | `CONDITIONS = (agent_plain, agent, agent_checked, flat_dated)`; `succession` e seu contexto saem de `answer.py`. `agent_plain` é uma chamada própria do *harness* com `with_triggers=False`, no mesmo banco; só a conferida é condição. O juiz sorteia sobre `CONDITIONS` |
| M8.5.2 | `summary.json`: `changes` (`agent_plain_to_agent`, `agent_to_agent_checked`), `objective` de D-E8-8 (partes a e b) e custo por resposta; `format_summary` e a ajuda do `eval` atualizados |

### Evidências (critérios da M8.5)

| Critério | Teste e resultado |
|---|---|
| `agent_plain` sem `triggers`, `agent` com; uma chamada para `agent`/`agent_checked`; custo uma vez | `test_agent_plain_gets_list_heads_without_triggers_and_agent_with_them`, `test_result_json_has_the_fields_of_the_prd_and_the_cost_of_each_stage`: passam |
| Meta nos casos limite | `test_the_objective_is_met_in_a_tie_with_no_regression`, `test_one_regression_fails_part_b_even_with_more_correct_than_agent_plain`, `test_agent_below_agent_plain_fails_part_a`: passam |
| Retomada no formato da E7 | `test_a_result_json_in_the_e7_format_is_an_error_and_is_not_migrated`: passa |
| `ruff`, formatação, suíte, cobertura | limpos; 1096 testes; cobertura 100% |

- **Mutações:** 3/3 mortas (`agent_plain` com `with_triggers=True`; parte b da meta desligada; recusa da retomada desligada), em `tests/evaluation/` e `tests/test_cli_eval.py`; lista em `C:/Users/iagoo/AppData/Local/Temp/claude/s/506430248215/scratchpad/m85/mutacoes_m8_5.json`.
- **Suíte:** lint e formatação limpos; testes: 1096 passaram, 11 desmarcados, 55 s; cobertura total 100%; `evaluation` 100%.

### Decisões de implementação e desvios

- A parte (a) da meta só falha junto com a (b): `agent` abaixo de `agent_plain` implica ao menos uma piora. As duas partes ficam registradas em separado, como pede D-E8-8.
- `flat_dated` saiu da meta (D-E8-8 substitui D-E7-6); o `limit` do resumo segue o de `agent_checked`.
- Por pergunta de duas sessões: 12 chamadas (era 10).

### Pendente


---

## 14/12/2026 — E8: M8.4 (Síntese no `list_heads` e instruções) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção). Branch `e8/sintese-list-heads`; commits de código e de documentação, sem push (não pedido).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M8.4 é intermediário |
| Subagente | `effort` medium: especificação fechada (§5.4, D-E8-4, D-E8-5) |
| Tudo atendido | M8.4.1 a M8.4.3 e os 3 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1.093 passaram, 11 desmarcados, 69,7 s; cobertura 100%. Sem regra nova de integridade; a mutação do `ORDER BY` de `head_descriptions` (ordem de saída, que a §7 dispensa) sobreviveu porque o SQLite já varre por `event_id`; o `ORDER BY` fica como garantia |
| Nada a decidir | Nenhuma D-E8 aberta. Refinos `*M8.4:*`: `head_descriptions()` em lote (o teste lento de 5.000 `head`s reprovava com uma consulta por `head`); `with_triggers=False` no `list_heads` e no `answer` para a M8.5 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M8.4`: sem `FALHA` |
| Publicação | Commits `34ddfc9` (código) e `docs(e8): M8.4 aprovada por critérios` |

**Documentos abertos antes da tarefa:** `read/reader.py`, `mcp_server.py`, `harness.py` e os testes de leitura, servidor MCP e *harness*; seção M8.4 e §5.4 do PRD-E8.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M8.4.1 | `list_heads(store, *, with_triggers=True)` com `triggers` (`description`s por `event_id`); `open_memory` com `description` em cada `trigger` |
| M8.4.2 | `INSTRUCTIONS` e descrições de `list_heads` e `open_memory` conforme a §5.4; `harness.answer(..., with_triggers=True)` |
| M8.4.3 | Testes de leitura, servidor MCP e *harness* ajustados e novos |

### Evidências (critérios da M8.4)

| Critério | Teste e resultado |
|---|---|
| `description`s em ordem de `event_id`; sem sucessores (D6) | `test_list_heads_gives_the_descriptions_of_a_merged_head_by_event_id` (`head` com 2 `trigger`s após `merged`), `test_open_memory_of_the_depths_is_consolidated_and_exposes_no_successor`: passam |
| Mesmo texto de instruções no *harness* e no MCP | `test_the_harness_reads_the_same_instructions_text_as_the_mcp_server`, `test_a_client_receives_the_new_instructions_and_read_tool_descriptions`: passam |
| Lint, formatação, suíte e cobertura | ver abaixo |

- **Suíte:** lint e formatação limpos; testes: 1093 passaram, 11 desmarcados, 64 s; cobertura total 100%; `read` 100%; teste lento de 5000 `head`s passa.

### Decisões de implementação e desvios

- Uma `triggers_of` por `head` levou 1,8 s com 5000 `head`s (o teste lento `test_list_heads_with_5000_heads_takes_under_one_second` pede menos de 1 s); criada a consulta em lote `head_descriptions` em `storage/` (`Database` e `Store`), com teste. Mutação: ordenar só por `memory_id` (sem `event_id`) sobrevive, pois o plano do SQLite varre `triggers` já por `event_id`; o `ORDER BY` fica como garantia explícita da ordem.
- `with_triggers=False` no `list_heads` e em `harness.answer` (trivial) para a `agent_plain` da M8.5; o servidor MCP não expõe a opção.
- Nenhum teste de `evaluation` quebrou.

### Pendente


---

## 14/12/2026 — E8: M8.3 (Extração com `description` conferida) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção do subagente). Branch `e8/sintese-list-heads`; commits de código e de documentação, sem push (não pedido).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M8.3 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (§5.2, D-E8-3, D-E8-10) |
| Tudo atendido | M8.3.1 a M8.3.3 e os 4 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1.088 passaram, 11 desmarcados, 55,8 s; cobertura 100%; mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E8 aberta. Refinos `*M8.3:*`: palavras por `[^\W_]+` após NFC; mensagem de nova tentativa lista todas as regras violadas por `memory`; `description` gravada como veio (só a comparação normaliza) |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M8.3`: sem `FALHA` |
| Publicação | Commits `19d6d5a` (código) e `docs(e8): M8.3 aprovada por critérios` |

**Documentos abertos antes da tarefa:** M8.3, §5.2, D-E8-3 e D-E8-10 do PRD da E8; `verify.py`, `extract.py`, `ingest.py` e testes de `tests/ingestion/`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M8.3.1 | Texto da `description` (§5.2) no `SYSTEM_PROMPT`; o esquema de saída já exigia o campo (M8.2), sem mudança |
| M8.3.2 | `_check_description` em `verify.py`: não vazia; palavras (`[^\W_]+`, NFC, minúsculas) nos `excerpts` ou no `title`; `jan`…`dec` valem se o mês está por extenso. `Refusal.description_error`; motivo de descarte `invalid description`; mensagem de nova tentativa geral, com índice e todas as regras violadas, sem texto |
| M8.3.3 | Testes de `verify`, `extract` (FakeClient) e `ingest`; fixtures do resto da suíte passaram a devolver `description` válida (o `title`) |

### Evidências (critérios da M8.3)

| Critério | Teste e resultado |
|---|---|
| Palavra fora reprova; artigo e verbo presentes passam; mês abreviado | `test_a_word_outside_the_excerpts_and_the_title_is_refused`, `test_an_article_and_a_linking_verb_present_in_the_excerpts_are_accepted`, `test_a_month_abbreviation_passes_when_the_month_is_written_in_full`, `test_a_month_abbreviation_is_refused_without_the_month_in_full`: passaram |
| Nova tentativa corrige; falha persistente é recusa | `test_a_foreign_word_in_the_description_is_fixed_by_the_retry_without_repeating_text`, `test_an_empty_description_is_retried_and_a_persistent_one_is_discarded_not_saved`, `test_a_persistent_foreign_word_in_the_description_discards_the_memory_and_saves_the_rest`: passaram; mutações 1 e 2 mortas |
| Mensagens sem texto | `test_the_description_is_refused_together_with_the_excerpts_and_does_not_repeat_text`: passou |

- **Mutações:** 4/4 mortas (teto 4), lista em `scratchpad/m83/mutacoes_m8_3.json`: conferência de palavras desligada, recusa da vazia desligada, abreviatura sem o mês por extenso, `title` ignorado. Falha persistente gravada: sem mutação própria, o mecanismo (`memory` recusada fora de `memories`) já existe e é coberto pelos testes de descarte.
- **Suíte:** lint e formatação limpos; testes: 1088 passaram, 11 desmarcados, 51,8 s; cobertura total 100%; `ingestion` 100%.

### Decisões de implementação e desvios

- A mensagem de nova tentativa mudou de texto (era só sobre `excerpts`); o teste exato foi atualizado. A linha de uma `memory` agora lista todas as regras violadas, não só a primeira.
- Em ~80 testes de CLI, MCP, avaliação e ingestão, a `description` de fixtures "d" foi trocada pelo `title`, que a conferência aceita.
- A `description` aceita não é normalizada em NFC ao gravar (só a comparação usa NFC); registrado no refino `*M8.3:*` da §5.2.

### Pendente


---

## 14/12/2026 — E8: M8.2 (Esquema v3 e `trigger` com `description`) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção do subagente). Branch `e8/sintese-list-heads`; commits de código e de documentação, sem push (não pedido).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M8.2 é intermediário |
| Subagente | `effort` high: integridade de dados persistidos (esquema, `merged`, `check`) |
| Tudo atendido | M8.2.1 a M8.2.3 e os 4 critérios com teste nomeado (evidências abaixo) |
| Suíte limpa | Reexecutada pelo orquestrador: 1.064 passaram, 11 desmarcados, 76,7 s; cobertura 100%; mutações 5/5 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E8 aberta. Refinos: API e esquema de saída da extração com `description` (ordem com a M8.3, `*M8.2:*`); `title`s iguais no mesmo `event` ficam com a `description` da primeira; `description` vazia do LLM sobe `StorageError` até a M8.3 incluí-la na recusa com nova tentativa (vai no *briefing* da M8.3) |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M8.2`: sem `FALHA` |
| Publicação | Commits `988e6d9` (código) e o de documentação `docs(e8): M8.2 aprovada por critérios` |


**Documentos abertos antes da tarefa:** M8.2, §5.3 e D-E8-2 do PRD da E8; `db.py`, `surface.py`, `check.py`, `extract.py`, `verify.py` e `ingest.py`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M8.2.1 | `triggers.description TEXT NOT NULL CHECK (length(description) > 0)`; `SCHEMA_VERSION = 3`; `Trigger(event_id, excerpts, description)`; `_insert_head` grava e `triggers_of` lê; `add_event_with_heads` recebe `(title, description, excerpts)` e recusa `description` vazia antes da transação; `Draft`/`Memory` da extração com `description`; esquema de saída da extração exige o campo (`string`) |
| M8.2.2 | `merged` copia `description` com `excerpts`; `check` (`broken_merge`) compara a `description` no destino; a imutabilidade já é por tabela (gatilhos SQL), cobre a coluna sem mudar o DDL |
| M8.2.3 | `tests/storage/` atualizados (52 `Trigger(`, `INSERT` diretos, versões 2 e 4); fixtures de ingestão, consolidação, leitura, avaliação, CLI e MCP devolvem `description` |

### Evidências (critérios da M8.2)

| Critério | Teste e resultado |
|---|---|
| `description` vazia ou ausente recusada | `test_triggers_refuses_an_absent_or_empty_description` (ausente: `NOT NULL`; vazia: `CHECK`): passou; mutações 1 e 2 mortas |
| Banco v2 recusado | `test_an_older_database_is_refused_with_a_message_that_says_to_recreate_it[2]` (leitura e escrita; "supports only version 3", "recreate the database"): passou |
| `merged` leva a `description` | `test_merged_points_leaving_to_the_successor_and_copies_the_triggers` (descrições distintas por `trigger`): passou; mutação 3 morta |
| Recusa antes da transação | `test_add_event_with_heads_refuses_before_the_transaction_and_writes_nothing` (caso de `description` vazia): passou; mutação 4 morta |
| `check` e imutabilidade | `test_broken_merge_reports_a_trigger_with_a_different_description_at_the_destination`, `test_the_description_of_a_stored_trigger_cannot_be_changed`: passaram; mutação 5 morta |

- **Mutações:** 5/5 mortas (teto 6), lista em `scratchpad/m82/mutacoes_m8_2.json`: CHECK de vazia, NOT NULL, cópia do `merged`, recusa antes da transação, comparação no `check`. Sem mutação da imutabilidade (já existia, por tabela).
- **Suíte:** lint e formatação limpos; testes: 1064 passaram, 11 desmarcados, 52,8 s; cobertura total 100%; `storage` 100%.

### Decisões de implementação e desvios

- `Draft` e `Memory` passam a `(title, description, excerpts)`; `verify_memories` só leva a `description` adiante (a conferência é da M8.3). Em `title`s iguais unidos, fica a `description` da primeira.
- `description` vazia vinda do LLM não é recusada em `verify.py` (M8.3): hoje chega a `add_event_with_heads` e sobe `StorageError`, não `IngestionError`. A M8.3 deve recusá-la na conferência, para entrar na nova tentativa.
- `tests/ingestion/data/events_m21.json` (versionado, respostas da M2.1) não foi alterado: `test_cli_ingest.py` acrescenta `description` às respostas ao montá-las.
- `read/` não expõe a `description` (fora do escopo da M8.2); o refino `*M8.2:*` está na §5.3 do PRD.

### Pendente


---

## 14/12/2026 — E8: M8.1 aprovada; D-E8-10 decidida

**Branch:** `e8/sintese-list-heads`. Commit `docs(e8): PRD da sintese-list-heads e M8.1 (reconhecimento) aprovada`, sem push (não pedido).

**Documentos abertos antes da tarefa:** §5.2, M8.3 e §9 do PRD da E8.

O responsável: “deixa a obrigatoriedade de ser obedecido o trigger sem verbo, aceito nesse momento aceitar o que não entrar nesse formato. o bloqueio de paráfrase deve ser mantido, devendo ser repetido.” (e, antes, “implemente e8”).

| Item | Registro |
|---|---|
| D-E8-10 | Decidida com a alternativa: o *prompt* mantém o formato telegráfico (sem artigos nem verbos de ligação), mas a `description` fora dele é aceita por ora; a conferência contra paráfrase fica como em D-E8-3, com nova tentativa (D20) e recusa |
| Propagação | §5.1 (`verify.py`), §5.2 (conferência) e critério da M8.3 |
| M8.1 | Aprovada: o critério de 20% (30,2% medidos) foi respondido com o ajuste da regra; com o ajuste, 12,5% das `description`s falham na primeira tentativa |
| PRD mãe | v1.52 |

Próximo: M8.2 (esquema v3), delegada a subagente.

---

## 14/12/2026 — E8: M8.1 (reconhecimento) — entregue

**Branch:** `e8/sintese-list-heads`. Sem commit (M8.1 aguarda o responsável).

**Documentos abertos antes da tarefa:** M8.1, §2.2, §5.2 e §9 do PRD da E8; `run_c.py` do teste C (rascunho).

| Item | Registro |
|---|---|
| Scripts | Rascunho da sessão: `m81/m81.py` (regra, `list_heads`, perguntas), `m81b.py` (variantes da regra, perguntas já usadas), `m81c.py` (falha por `event`, palavras fora); pacote importado do `.venv`, nada no repositório |
| Regra de D-E8-3 | 140 de 464 falham (30,2%): 88 artigo ou verbo, 52 palavra fora; só palavras: 58 (12,5%), 32 de 84 `event`s (38%) — achados 9 e 10 |
| `list_heads` | 453 `head`s, 1,01 `trigger` por `head`, máximo 2; 1,77–1,89 vez maior com síntese — achado 11 |
| Perguntas | 121 *multi-session* sem abstenção; `6456829e` e `61f8c8f8` usadas na E7; as 8 primeiras inéditas confirmadas (abaixo) |
| Custo | Nenhum; nenhum dado do LongMemEval no repositório |

Evidências (falas do usuário):
- `0a995998` (3): *dry cleaning* do *blazer*; botas da Zara trocadas, a buscar (duas sessões).
- `6d550036` (2): “I led the data analysis team” (Marketing Research); “a solo project for my Data Mining class”.
- `gpt4_59c863d7` (5): Revell F-15, Tamiya Spitfire 1/48, Tiger I 1/16 (diorama), B-29 1/72, Camaro 1/24.
- `b5ef892d` (8 dias): “3-day solo camping trip to Big Sur”; “5-day camping trip to Y[ellowstone]”.
- `e831120c` (3,5 semanas): “22 Marvel … movies in two weeks”; “Star Wars … in a week and a half”.
- `3a704032` (3): “peace lily and a succulent plant two weeks ago”; “snake plant … from my sister last month”.
- `gpt4_d84a3211` (US$ 185): luzes US$ 40; capacete US$ 120; corrente US$ 25 (20/04).
- `aae3761f` (15 h): Outer Banks “four hours”; Washington D.C. “six hours”; Tennessee “five hours”.

Pendente: aprovação da M8.1 e D-E8-10 (critério de 20% não atendido: 30,2%).

---

## 14/12/2026 — E8: PRD v1.0 aprovado

**Branch:** `e8/sintese-list-heads`. Sem commit: o PRD vai para o git com a aprovação da M8.1.

**Documentos abertos antes da tarefa:** cabeçalho, M8.1 e §9 do PRD da E8; diferença do PRD mãe; topo do WORKLOG; M7.1 no arquivo do WORKLOG da E7 (precedente).

O responsável: “aprovado, concordo com as propostas da E8” e “implemente e8”.

| Item | Registro |
|---|---|
| PRD | v1.0 aprovado; D-E8-1 a D-E8-9 decididas como propostas (D-E8-1: US$ 1,40, teto `--max-cost-usd 1.35`, só no ensaio da M8.6) |
| PRD mãe | v1.51: cabeçalho, histórico e situação da E8 |

Próximo: M8.1 (reconhecimento, sem custo), com o orquestrador.

---

## 14/12/2026 — E8: PRD sintese-list-heads (rascunho)

**Branch:** `e8/sintese-list-heads` criada a partir de `feat/memoria-llm`. Sem commit: o PRD vai para o git com a aprovação da M8.1.

**Documentos abertos antes da tarefa:** `references/modelo-prd-etapa.md` e `modelo-worklog.md` §6; `read/reader.py` (`list_heads`), `mcp_server.py` (`INSTRUCTIONS`, descrições), trechos de `storage/db.py` e `surface.py`; RF-03 a RF-07 e §13 do PRD mãe.

O responsável: “assino a DoD da E7, escreva o PRD da E8”.

### Entregue
- `docs/PRDs/PRD-E8-sintese-list-heads.md` v0.1: objetivo, achados 1–8, escopo, especificação (`description` na extração conferida por código, esquema v3, `triggers` no `list_heads`, condição `agent_plain`), 6 milestones, D-E8-1 a D-E8-9 propostas, riscos.
- PRD mãe v1.50: E8 no plano e no fluxograma, situação “PRD em rascunho”; D19 → D-E8-1, D22 → D-E8-8.

### Medições que sustentam o PRD
- Os dois testes descartáveis registrados abaixo (síntese no `open_memory`: sem efeito; no `list_heads`: C inicial 7/7 × A conferida 6/7) e a conformidade v1 × v2 da `description`.
- Sem custo: *knowledge update* esgotadas; 119 *multi-session* inéditas; custo previsto ≈ US$ 0,17 por pergunta com 10 distratores.

### Pendências e observações
- Aprovação do PRD; decisões D-E8-1 a D-E8-9.
- Nenhum código da E8 antes da aprovação.

---

## 14/12/2026 — Teste descartável: `description` no `list_heads` (condição C)

**Branch:** `e7/harness-conferencia`. Nenhum código no repositório; scripts e saídas no rascunho (`trigger_ab/run_c.py`, `out/<id>/result_c.json`, `out/summary_c.json`).

O responsável esclareceu que a síntese vem junto com o nome da `memory` (no `list_heads`, não no `open_memory`) e espera dela o efeito da conferência; pediu regra explícita contra paráfrase. **Custo real autorizado:** teto US$ 0,40, uma execução. O responsável: “prossiga e deixe explicito também que não é para ter paráfrase”.

| Item | Registro |
|---|---|
| Desenho | Mesmos 7 bancos do teste anterior; `description` v2 regenerada (Haiku, por `event`) só com palavras dos `excerpts` e do `title`; `list_heads` com `{id, title, triggers: [description], previous}`; `open_memory` e instruções como hoje; juiz único com A inicial, A conferida, C inicial, C conferida |
| Gasto | US$ 0,3684: regeneração 0,0217; respostas C 0,3249; juiz 0,0217 |
| `correct` | A inicial 5/7; A conferida 6/7; **C inicial 7/7**; C conferida 7/7; A conferida rejulgada sem mudança |
| C inicial × A conferida | Melhorou 1 (`26bdc477`: o agente viu “five trips” na v2 da `memory` 58 e a abriu), piorou 0, igual 6 |
| `69fee5aa` | C inicial responde 38 sem ressalva (abriu 3 `memory`s; A inicial abriu 1 e se absteve); a conferência em C volta a hesitar, ainda `correct` |
| Custo por resposta | A conferida US$ 0,0297 (13.248 *tokens*); C inicial 0,0270 (12.806); C conferida 0,0464 (21.504); `list_heads` 1,7–1,9 vez maior |
| v2 × v1 | Palavras fora dos `excerpts`+`title` 8% (v1 54%); sem `;` 25% (19%); artigo ou verbo de ligação 19% (20%); 74% não mais longas que o `title` |

Conclusão (indicativa: 7 perguntas, uma amostra): a síntese no `list_heads` sem conferência acertou tanto quanto ou mais que a conferência sem síntese, a custo menor; somar as duas não ganhou nada aqui e custa 56% mais. O formato telegráfico ainda não pega.

---

## 14/12/2026 — Teste descartável: `description` no `trigger` (A/B, antes de uma etapa)

**Branch:** `e7/harness-conferencia` (E7 aguarda a assinatura da DoD). Nenhum código no repositório; scripts e saídas no rascunho (`trigger_ab/run_ab.py`, `analyze.py`, `out/`).

Pedido do responsável: síntese telegráfica dos `excerpts` no `trigger`, só no `open_memory`, testada antes de virar etapa (“17 jan 2020;Ana se mudou rio de janeiro”). **Custo real autorizado:** US$ 1,20, teto 1,15, uma execução. O responsável: “rode com as 7 perguntas”.

| Item | Registro |
|---|---|
| Desenho | Extração com campo `description` (Haiku); ingestão uma vez; A = `open_memory` atual, B = `trigger` como `{event_id, description, excerpts}`; mesma resposta conferida do *harness*; juiz único |
| Perguntas | `ba61f0b9`, `42ec0761`, `5c40ec5b`, `26bdc477`, `07741c45`, `0ddfec37`, `69fee5aa`; 10 distratores (12 sessões) |
| Gasto | US$ 0,9153: extração 0,0486; `consolidation` 0,4386; A 0,2080; B 0,1991; juiz 0,0210 |
| Resultado | A 6/7 `correct`, B 6/7; rótulos idênticos nas 7; limite nunca atingido; `check` sem problemas nos 7 bancos |
| Único erro | `26bdc477` (A e B `other_version`): `title` da `memory` nova perdeu “five trips” (a `description` guardou), `consolidation` deu `new_root` sem ligar à antiga e o agente nunca a abriu: causa antes do `open_memory` |
| `description` | 464 em 84 `event`s, nenhuma vazia; 19% sem `;`, 20% com artigo ou verbo de ligação; 72% não mais longas que o `title`; 54% com palavras fora dos `excerpts` (rótulos, paráfrases e extrapolações do resto do `event`; nenhum número ou nome inventado na amostra) |
| Custo da mudança | Extração US$ 0,00058 por `event` (E7: 0,00039, +48%; 5% do total); leitura B ≈ A |

Conclusão: com a síntese só no `open_memory`, nenhuma diferença em 7 perguntas; o erro medido nasce no `title` e na `consolidation`, que a síntese não alcança nesse ponto.

---
