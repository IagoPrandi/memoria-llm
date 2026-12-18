# WORKLOG da E11 — Comparação com o RAG híbrido

Entradas da E11, da mais recente para a mais antiga.

---

## 18/12/2026 — E11: M11.6 aprovada; Definition of Done assinada

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): M11.6 aprovada; Definition of Done assinada`.

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§7 M11.6, §8), `result.json` das 7 perguntas em que a memória não acertou.

O responsável: “na sua avaliação, se fosse utilizado o sonnet no lugar, a memoria teria tido um desempenho melhor? justifique”; “prossiga”; “sim” (assina a Definition of Done).

| Item | Registro |
|---|---|
| Avaliação Haiku × Sonnet | Dos 4 erros reais da memória nas 43 inéditas: 2 com a informação na memória (o `flat_dated` acertou: falha de busca e leitura), 1 resposta certa trocada pela conferência (`71017277`), 1 difícil para todas (`37f165cf`); ganho esperado do Sonnet na `consolidation`: 0 a 1 pergunta, sem medida direta |
| Defeito achado | Abstenção correta contava como erro no resumo pareado; corrigido (`fix(e11)` `49894ed`), números de §2.4 refeitos |
| M11.6 | Aprovada com a M11.6.1 e a M11.6.2 não feitas (rodada em Sonnet não autorizada) |
| Definition of Done | Assinada; itens marcados com evidência |

Pendente da E11 (para depois): achados 23 e 24; busca do agente (`gpt4_8279ba03`) e regra da conferência (`71017277`).

---

## 18/12/2026 — E11: correção da contagem de abstenção (fix) — entregue

**Branch:** `e11/rag-comparacao`, sem commit (o orquestrador faz o `fix(e11)`).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§2.4), `comparison.py`, `judge.py`, `test_comparison.py`.

**Implementação:** subagente Sonnet, esforço medium.

**Defeito:** o `comparison.py` contava acerto só com `label == "correct"`. Nas perguntas de abstenção (`_abs`) a resposta certa é abster-se (o juiz rotula "abstained"); as 3 das 43 inéditas (`0862e8bf_abs`, `bc8a6e93_abs`, `19b5f2b3_abs`) tiveram "abstained" nas quatro condições e contaram como erro em todas.

**Regra:** acerto = `correct`, ou pergunta de abstenção com `abstained`; função única `_is_correct(result, condition)`, usada nos acertos, Wilson, acertos por tipo, pares/McNemar, custo por acerto e estrato visto. Resumo legado do `run.py` e juiz não mudaram.

| Item | Registro |
|---|---|
| Testes | Novo `test_an_abstention_question_answered_with_abstained_counts_as_correct` (acertos, Wilson, por tipo, pares e custo por acerto; "abstained" em respondível e "wrong" em `_abs` não contam); `make_result` ganhou `is_abstention` |
| Mutação | 1: regra antiga (só "correct"): morta; restaurado |
| Suíte | `ruff` limpo; 1.520 passaram, 14 lentos fora, cobertura 99,62% |
| Resumo regerado | `llm-memory eval` nas 49 sobre `rodada1_haiku`: as 49 "already complete, skipped", nenhuma chamada paga |

**Números novos (43 inéditas):** `agent` 40, `agent_checked` 39, `flat_dated` 32, `rag` 33 (antes 37, 36, 29, 30). `rag` × `agent_checked`: ambos 33, só `rag` 0, só `agent_checked` 6, nenhum 4, p = 0,031. `rag` × `flat_dated`: ambos 27, 6 e 5, nenhum 5, p = 1,0. Nas 17 inéditas da rodada 1: `rag` 12, `agent` 15, `agent_checked` 15, `flat_dated` 12; pares 0×3 (p = 0,25) e 2×2 (p = 1,0). Pares discordantes e p inalterados; só "ambos" e "nenhum" mudaram.

---

## 18/12/2026 — E11: M11.6 (encerramento) — entregue, aguarda a Definition of Done

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): M11.6 entregue; DoD aguarda assinatura`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§7 M11.6, §8), `modelo-worklog.md` (§5).

| Item | Registro |
|---|---|
| Suíte completa | `uv run pytest -q` com os lentos: 1.533 passaram, 87 s, cobertura 99,62%; `ruff check` e `ruff format --check` limpos |
| Credenciais | Busca literal das duas chaves (73 e 106 caracteres, sem exibir): `git log --all -p` 0 ocorrências; arquivos do repositório fora do `.env` 0; `.env` ignorado pelo git |
| M11.6.1 e M11.6.2 | Não feitas: rodada em Sonnet não autorizada (D-E11-12); no lugar, ampliação a 50 em Haiku (M11.7) |
| CI | Não há (D23) |

Pendente: assinatura da Definition of Done pelo responsável; depois, merge `--no-ff` em `feat/memoria-llm` e tag `e11-rag-comparacao`.

---

## 18/12/2026 — E11: M11.5 e M11.7 aprovadas

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): M11.5 e M11.7 aprovadas`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `summary.json` (50 perguntas), `m11_5_tempos.txt` e `m11_7_tempos.txt`, `ingestion/extract.py`, `ingestion/errors.py`, `603deb26/memory.db`.

O responsável: “faça uma estimativa do gasto real, o console da api não fornece quanto foi gasto por horas, apenas por dia”; “e por que foi 49 ao invés de 50 perguntas respondidas?”; “o quão distante ficou a transcrição do real nessa pergunta que falhou?”; “sim” (aceita o excesso estimado e aprova as duas).

| Item | Registro |
|---|---|
| Gasto perdido | `estima_perdas.py` (rascunho): tempo da pergunta ativa em cada tentativa interrompida × ritmo das 39 concluídas (25,1 min, US$ 0,548); rodada 1 ≈ US$ 2,81 (19 tentativas), ampliação ≈ US$ 2,64 (29); ±30% |
| Totais | Rodada 1 ≈ US$ 14,2 (gravado 11,09 + perdido 2,81 + piloto ≤ 0,3) contra 13,50: **risco aceito**; ampliação ≈ US$ 18,6 contra 20 |
| `603deb26` | Reproduzida (< US$ 0,001): sessão 72 sem fato do usuário, Haiku devolve lista vazia, a regra da E2 a trata como erro (achado 23); não é trecho não literal (correção da explicação anterior) |
| Achados | 23 (sessão sem fato derruba a pergunta) e 24 (`eval` não espera o `retry-after`): pendências para depois da E11 |
| Aprovação | M11.5 e M11.7 aprovadas pelo responsável |

Próximo: M11.6 (encerramento: suíte completa, Definition of Done, merge e tag), sem a rodada em Sonnet (D-E11-12 não autorizada).

---

## 18/12/2026 — E11: M11.7 (ampliação a 50 perguntas, Haiku) — entregue

**Branch:** `e11/rag-comparacao`, sem commit (não pedido).

**Documentos abertos:** `docs/PRDs/PRD-E11-rag-comparacao.md` (M11.7, §2.3, §2.4, D-E11-11, D-E11-18); `summary.json` da rodada 1.

**Implementação:** subagente Sonnet, esforço medium. Código, testes e configuração intactos.

| Fase | Registro |
|---|---|
| 1, *embeddings* | 17/12 21:22:58 a 21:41:26 (18 min), 1ª tentativa; 30 perguntas, 2 em paralelo; 43.331 vetores da API, 0 do cache, 690 pedidos, 13,2 milhões de *tokens*, US$ 0,132; latência (API + local) mediana 69,5 s, p90 89,3 s (cálculo local 0,2 s) |
| 2, partidas | 8 grupos, 7 min entre as partidas (21:43:33 a 22:32:33); fim da última 18/12 01:37:36 (≈ 3 h 54 min) |
| 2, quedas | 18 saídas 1 por *rate limit* (mesmo com 7 min de espaço, as retomadas simultâneas se somaram à rampa) e 5 por extração em `603deb26`; J1 3 tentativas, J2 2, J6 3, J5 6, J3 4, J4 4, J7 4, J8 4 (contagem de J3, J4, J7 e J8 reiniciada em 4 depois de 3 tentativas extras abortadas, ver abaixo) |
| Extensão além de 3 tentativas | J3, J4, J7 e J8 esgotaram 3 tentativas por *rate limit* (não por defeito da pergunta); lancei tentativas extras escalonadas em 7 min. As 3 primeiras extras falharam em 1 min com “Could not determine home directory” (processo lançado sem `HOME`; nenhuma chamada, sem custo) e foram refeitas com `HOME` definido. Em 17/12 22:50 as retomadas de J8, J5, J1 e J4 foram também reescalonadas à mão (7 min) |
| Retomada de J5 | 18/12 00:44, por orientação do coordenador (3 tentativas novas): só `603deb26` pendente; falhou de novo, ao todo 5 vezes em “no valid memory was extracted; nothing was saved” (6 tentativas do grupo; as demais passaram) |
| Falta | `603deb26` (*knowledge-update*): extração sem memória válida em 5 tentativas; não repetida (a regra manda relançar o grupo sem ela) |
| 3, resumo | 18/12 01:39:10 a 01:39:57, saída 0, 49 de 49 “already complete, skipped”, `--max-cost-usd 35` |

**Gasto:** fase 1 US$ 0,132; fase 2 gravada (29 `result.json`) US$ 15,78; resumo US$ 0. Tentativas interrompidas não gravam custo; estimativa US$ 1,5 a 3,5 (27 quedas, a maioria na construção, que é retomável); total estimado US$ 17,5 a 19,5 contra o teto de US$ 20; conferir no painel da Anthropic.

**Evidências:** 49 perguntas, “Not run: none”; nas 43 inéditas `agent_checked` 36, `agent` 37, `rag` 30, `flat_dated` 29; `rag` × `agent_checked` só `agent_checked` 6, p = 0,031; `rag` × `flat_dated` 6 e 5, p = 1,0; 6 *knowledge-update* 5 de 6 em todas. Tabela completa em §2.4 do PRD.

**Busca de chaves:** valores lidos do `.env` (2, tamanho > 20) buscados em 72.428 arquivos (pasta da rodada e `m11_7_*`): 0 com chave.

**Pendências:** aprovação do responsável da M11.7; `603deb26` sem resultado (aceitar a falta ou investigar a extração); gasto a fechar no painel da Anthropic.

---

## 17/12/2026 — E11: D-E11-11 decidida (ampliação a 50); M11.7 incluída

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): M11.5 entregue; D-E11-11 decidida e M11.7 incluída`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `summary.json` da rodada 1 (`comparison`).

O responsável: “o que é p=.25?”; “amplie para 50”.

| Item | Registro |
|---|---|
| Leitura da rodada 1 | `rag` × `agent_checked`: 3 pares discordantes, todos a favor da memória, p = 0,25; com 3 pares o menor p possível é 0,25 (achado 9) |
| D-E11-11 | Ampliar as 30 perguntas restantes em Haiku, na mesma pasta; ≈ US$ 18, teto de US$ 20 |
| D-E11-12 | Rodada 2 em Sonnet não autorizada (recalculada em ≈ US$ 49 a 54) |
| M11.7 | Milestone novo da ampliação, antes do encerramento (M11.6) |
| M11.5 | Continua aguardando aprovação: gasto total a fechar pelo painel da Anthropic |

---

## 17/12/2026 — E11: M11.5 (rodada 1, 20 perguntas, Haiku na consolidação) — entregue

**Branch:** `e11/rag-comparacao`, sem commit (não pedido).

**Documentos abertos:** `docs/PRDs/PRD-E11-rag-comparacao.md` (M11.5, §5.5, D-E11-8, D-E11-16, D-E11-18); `src/llm_memory/evaluation/run.py` (`_answer_rag`), `embeddings.py`, `comparison.py`.

**Implementação:** subagente Sonnet, esforço medium. Código, testes e configuração intactos.

| Fase | Registro |
|---|---|
| 1, *embeddings* (1ª execução, sem falha) | 17 perguntas, 2 em paralelo; 24.594 vetores da API, 0 do cache, 392 pedidos, 7,49 milhões de *tokens*, US$ 0,0749 (API informou 0,0826). Latência do `rag` (API + local): mediana 71,6 s, p90 85,9 s (cálculo local até 0,22 s) |
| 2, 1ª (interrompida) | 7 grupos de 90 s (18:28:53 a 18:37:54); a partir de 18:58 *rate limit* (rampa) em todos; 10 saídas 1, retomadas sem pausa; 3 concluídas; parada às 19:04:25 |
| 2, relançamento | 7 grupos com 7 min entre as partidas (19:24:02 a 20:06:03), pausa de 5 min nas retomadas; fim 20:58:51, todas as saídas 0 |
| Repetições do relançamento | H3: 3 tentativas (extração falhou em `1b9b7252`, depois *rate limit* em `gpt4_4cd9eba1`); H6: 2 (*rate limit* em `gpt4_7bc6cf22`); H1, H2, H4, H5, H7a, H7b: 1 |
| Falhas de extração | `gpt4_8279ba03` e `0862e8bf_abs` falharam na 1ª fase 2 e passaram no relançamento (1 tentativa cada); `1b9b7252` falhou 1 vez (10 descartadas, trechos não literais) e passou |
| 3, resumo das 20 | 20:59:14 a 20:59:52, saída 0, 20 de 20 “already complete, skipped”, `--max-cost-usd 13.5` |

**Gasto.** Gravado no `summary.json`: US$ 11,0867 (piloto 1,6224 + 17 inéditas 9,4643; os *embeddings* da fase 1 já entram aí, por *tokens*). Perdido, estimado: piloto interrompido até 0,3; 1ª fase 2 de 0,5 a 2 (pedido do orquestrador); 3 tentativas do relançamento caídas no meio (0,3 a 0,8). Total estimado US$ 12,2 a 14,2 contra o teto de 13,50: o limite superior estoura, só o painel da Anthropic fecha o número.

**Resultado (§2.4).** 17 inéditas: `rag` 11, `agent_checked` 14, `flat_dated` 11, `agent` 14; `rag` × `agent_checked` 0 a 3 (p = 0,25), `rag` × `flat_dated` 2 a 2 (p = 1,0). *Knowledge-update*: 3 de 3 em todas. Mediana de custo por resposta: `rag` 0,042, `agent_checked` 0,068, `flat_dated` 0,137. Recuperação do `rag` nas 20: mediana 71,6 s, p90 85,0 s (2 pedidos simultâneos).

**Anomalias.** 9 das 20 perguntas com razão de crescimento da consolidação acima de 1,5 (de 1,51 a 1,72; maior: `gpt4_7bc6cf22`). Nenhuma pergunta sem resposta; limite do *harness* 0 de 20.

**Evidências.** M11.5.1 e M11.5.2: `summary.json` e §2.4; custo: `summary.json` (estimativa total aberta); latência: `fase1_latencia.json`; chaves: busca literal dos dois valores em 105.675 arquivos (rodada e rascunho), 0 com chave.

**Pendências.** Aprovação da M11.5; confirmar o gasto no painel da Anthropic (janela 18:28 a 21:00); M11.5.3 (proposta para a M11.6) é do orquestrador.

---

## 17/12/2026 — E11: M11.5 interrompida por limite de rampa; orçamento da rodada 1 ampliado

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-8 alterada (rodada 1 até US$ 13,50)`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `m11_5_tempos.txt` e saídas dos grupos (rascunho); documentação de limites da Anthropic.

O responsável: “se o motivo foi o aumento abrupto, basta iniciar os processos de forma escalonada ao invés de todos ao mesmo tempo”; “autorizo”.

| Item | Registro |
|---|---|
| Fase 1 | *Embeddings* das 17: 0 do cache, 392 pedidos, 7,49 milhões de *tokens*, US$ 0,0749; latência do `rag` mediana 71,6 s, p90 85,9 s (D-E11-18) |
| Fase 2 (1ª) | 7 processos com 90 s entre as partidas (18:28–18:37); desde 18:58 todos caíram com “Anthropic API rate limit reached”; limites por minuto da conta cheios na consulta (5 milhões de ITPM restantes): limite de rampa. Parada às 19:04 |
| Concluídas | 3 das 17 (`a06e4cfe`, `91b15a6e`, `5809eb10`, US$ 1,6249) + 3 do piloto |
| Falhas de extração | `gpt4_8279ba03` e `0862e8bf_abs`: “no valid memory was extracted” (*excerpts not literal*), não é limite de taxa |
| Gasto perdido | Tentativas interrompidas fora dos `result.json`: estimativa de US$ 0,5 a 2 (só o painel da Anthropic dá o número) |
| D-E11-8 | Rodada 1 até US$ 13,50 |
| Relançamento | 14 perguntas em 7 grupos, 7 min entre as partidas, 5 min de espera antes de cada retomada; as duas com falha de extração num grupo próprio, uma por vez |

---

## 17/12/2026 — E11: D-E11-18 decidida (rodada 1 em três fases)

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-18 decidida`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `evaluation/run.py` (`run_eval`, `_run_question`, ordem das condições), `llm.py` (erros de limite de taxa); documentação de limites da Anthropic e do OpenRouter.

O responsável: “há como reduzir esse tempo de teste? com paralelismo talvez?”; “verifique na internet os limites de requisição”; “não daria para primeiro resolver o embedding trabalhando com 4 processos em paralelo, e com o restante aumentar o paralelismo para 6 ou 7?”; “aprovo, limite já aumentado”.

| Item | Registro |
|---|---|
| Limites da Anthropic | Cabeçalhos da conta (chamada de 1 *token* ao Haiku, < US$ 0,00001): 10.000 RPM, 5 milhões de ITPM, 1 milhão de OTPM; limite de rampa na documentação |
| OpenRouter | Limite da chave estava em US$ 1,50 com US$ 0,0076 restantes; o responsável o aumentou |
| Achado de código | O `rag` é a última condição da pergunta: falha nos *embeddings* perderia a pergunta inteira (≈ US$ 0,54) |
| D-E11-18 | *Embeddings* antes (fase 1), `eval` em 7 processos (fase 2), resumo sem custo (fase 3); latência do `rag` medida na fase 1 |

---

## 17/12/2026 — E11: M11.4 (piloto, 3 perguntas, Haiku na consolidation) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; sem rodada de correção).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M11.4 é intermediário |
| Subagente | `effort` medium: ensaio real com comando, orçamento e teto definidos |
| Tudo atendido | M11.4.1 e os 3 critérios; custo total conferido no `summary.json` (US$ 1,6223) |
| Suíte limpa | Sem código novo; suíte da M11.3 vale |
| Nada a decidir | Gasto da tentativa interrompida fora do `summary.json` (≤ US$ 0,3, estimado) entra na conta do teto da M11.5; razão de crescimento 1,52 em `b01defab` (limite 1,5, D-E9-7) só registrada, como na E9 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M11.4`: sem `FALHA` |
| Publicação | Commit `docs(e11): M11.4 aprovada por critérios`, sem push (não pedido) |

**Tempo:** ≈ 45 a 55 min por pergunta (o PRD previa ≈ 20 min para a rodada inteira): as 17 restantes levam ≈ 14 h; M11.5 só com a confirmação do responsável.

O responsável: “prossiga com o piloto da m11.4”. Teto de US$ 2,50 (D-E11-8).

**Branch:** `e11/rag-comparacao` (sem commit).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (M11.4), `cli.py`, `config.py` e `evaluation/run.py` (opções, modelos padrão, leitura do `.env`).

**Implementação:** subagente Sonnet (esforço medium), só execução e registro; nenhum código alterado.

**Comando:** `LLM_MEMORY_CONSOLIDATION_MODEL=claude-haiku-5-5 llm-memory eval longmemeval_m_cleaned.json --out ../resultados_e11/rodada1_haiku --full-sessions --sample-sessions 170 --question-id gpt4_2ba83207 --question-id b01defab --question-id 618f13b2 --conditions rag,agent,agent_checked,flat_dated --max-cost-usd 2.5`. Modelos: extração e consolidação `claude-haiku-5-5`; leitor e juiz `claude-sonnet-5-5`. A 1ª execução (16:17) concluiu `618f13b2` e falhou em `b01defab` com “could not reach the Anthropic API (connection error)” (saída 1, transitório). Repetida **uma** vez, mesmo comando: retomou, pulou `618f13b2` e concluiu as outras duas; **saída 0**. Duração: cerca de 45 min + 55 min (1h40 no total).

**Custo (US$; `summary.json` e `result.json`)**

| Pergunta | Extração | Consolidação | Respostas (4 condições) | Juiz | Embeddings | Total |
|---|---|---|---|---|---|---|
| `gpt4_2ba83207` | 0,2069 | 0,0932 | 0,2616 | 0,0039 | 0,0044 | 0,5701 |
| `b01defab` | 0,2109 | 0,0963 | 0,2119 | 0,0031 | 0,0048 | 0,5270 |
| `618f13b2` | 0,2075 | 0,0973 | 0,2131 | 0,0030 | 0,0043 | 0,5253 |
| **Total** | 0,6253 | 0,2869 | 0,6866 | 0,0101 | 0,0135 | **1,6223** |

Média 0,5408 por pergunta (faixa aceita 0,32 a 0,66; projeção 0,40 a 0,55). Construção (extração e consolidação) 0,30 por pergunta, 1.659 chamadas no total. Por resposta: `agent` 0,0263, `agent_checked` 0,0499 (inclui a leitura do `agent`), `flat_dated` 0,1357, `rag` 0,0432. **Não contabilizado no resumo:** o gasto da tentativa interrompida de `b01defab` na 1ª execução (a memória parcial foi refeita; ordem de grandeza de uma construção, até cerca de US$ 0,3). O gasto real fica então abaixo de US$ 2,0, dentro do teto.

**Acertos** (todas as respostas julgadas pelo Sonnet)

| Condição | Principal (`gpt4_2ba83207`) | *knowledge-update* (`b01defab`, `618f13b2`, estrato visto) | Total |
|---|---|---|---|
| `agent` | 1/1 | 2/2 | 3/3 |
| `agent_checked` | 1/1 | 2/2 | 3/3 |
| `flat_dated` | 0/1 | 2/2 | 2/3 |
| `rag` | 0/1 | 2/2 | 2/3 |

Pares discordantes `rag` x `agent_checked` no estrato principal: só `agent_checked` acertou (1 par; McNemar exato p = 1,0). Contagem sem poder estatístico (n = 3).

**`rag`:** contexto de 19.668, 19.714 e 19.911 *tokens* estimados (máximo 19.911 de 20.000); 40, 44 e 43 *chunks* no contexto, de 1.416, 1.542 e 1.412 no total; *tokens* de entrada do leitor 21.730, 20.267 e 22.055. Latência de recuperação 66,2, 71,6 e 83,6 s (mediana 71,6 s), quase toda a espera dos embeddings do corpus (1.417, 1.543 e 1.413 vetores, 23 a 25 pedidos, `qwen/qwen3-embedding-8b`, **concorrência 2**; `rag_cache` com 4.373 arquivos). Leitor 1,3 a 2,4 s.

**Outros números:** média de 899 *heads* por pergunta; consolidação: merge 24, supersede 41, branch 2, new_root 2.538, 158 recusas, 42 gatilhos de paráfrase, 2 memórias descartadas. Crescimento do custo da consolidação (D-E9-7): razão 1,50 (`618f13b2`), 1,52 (`b01defab`, acima do limite 1,5) e 1,35. Limites do harness: 0 de 3. Avisos no *stderr*: nenhum além das linhas de progresso. Sem custo de compactação.

**Evidências por critério** (caixas desmarcadas; aguarda aprovação)
- M11.4.1: `summary.json` da `rodada1_haiku` (3 perguntas, modelos conforme acima, custo 1,6223 abaixo do teto).
- Saída 0, custo por etapa e por pergunta: saída 0 na repetição; custo por pergunta 0,5408 (dentro de 0,32 a 0,66).
- Contexto do `rag` até 20 mil *tokens*: `estimated_tokens` de `conditions.rag` em cada `result.json` (máx. 19.911).
- Chaves: busca literal (`grep -rlF`) do valor de `ANTHROPIC_API_KEY` (106 caracteres) e de `OPENROUTER_API_KEY` (73) nos 4.380 arquivos da pasta de resultados e nos 4 arquivos de saída do rascunho: **0 arquivos**.

**Pendências:** aprovação do responsável; decidir se o gasto não contabilizado da tentativa interrompida importa para o teto da M11.5; o `rag` demora cerca de 70 s por pergunta só para embeddar o corpus (relevante para o tempo da rodada de 20; vale reavaliar a concorrência 2).

---

## 17/12/2026 — E11: M11.3 (condição `rag` no `eval`) — entregue e aprovada por critérios

O responsável: “aprovo d16 e d17”.

**Aprovação por critérios** (orquestrador; 1 rodada de ajuste do subagente, para D-E11-17).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M11.3 é intermediário |
| Subagente | `effort` high: teto de custo, retomada de resultados gravados e pedidos simultâneos |
| Tudo atendido | M11.3.1 a M11.3.3 e os 5 critérios com teste nomeado |
| Suíte limpa | Reexecutada: 1.519 passaram, 14 desmarcados, 59 s; cobertura 99%; mutações 8/8 mortas (relatado pelo subagente) |
| Nada a decidir | D-E11-16 e D-E11-17 decididas pelo responsável; o restante são refinos `*M11.3:*`. Limitação registrada: o juiz julga todas as respostas da pergunta numa chamada, e o `rag` acrescenta uma |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M11.3`: sem `FALHA` |
| Publicação | Commits `d4aae7b` (código) e `docs(e11): M11.3 aprovada por critérios`, sem push (não pedido) |

Próximo: M11.4 (piloto, custo real), com confirmação do responsável antes de rodar.

**Branch:** `e11/rag-comparacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `run.py`, `answer.py`, `pricing.py`, `cli.py`, `config.py`, `embeddings.py`, `rag.py`, `judge.py`, `dataset.py`, `test_run.py`, `test_cli_eval.py`, `test_embeddings.py`, `README.md`, `README.pt-BR.md`, PRD da E11 (§5.2, §5.3, §5.5).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M11.3.1 | `rag` em `ALL_CONDITIONS` (fora das padrão); `_answer_rag`: chunks, *embeddings* de chunks e pergunta (instrução de D-E11-14) numa chamada, `rank_chunks`, `build_context`, `answer_question`; resultado com tokens do contexto, chunks, uso de *embeddings* e latência por etapa (também `agent_checked` e `flat_dated`); custo dos *embeddings* no da pergunta e no teto; `Embedder` com `concurrency` (padrão 2); chave da OpenRouter do ambiente ou do `.env`, recusa na partida |
| M11.3.2 | `evaluation/comparison.py`: `wilson`, `mcnemar_exact`, p90, custo (por resposta, por acerto, totais com e sem construção), latência, estrato visto (KU) à parte; `format_summary` com as duas tabelas |
| M11.3.3 | `--help` do `eval` e os dois README (condição, chave, extra `rag`, `rag_cache`, comando da rodada) |
| Testes | `test_comparison.py` (17), `test_run_rag.py` (12), novos em `test_cli_eval.py`, `test_embeddings.py`, `test_dataset.py`, `test_config.py`; `test_judge.py` e `conftest.py` ajustados |

### Evidências (critérios da M11.3)

| Critério | Teste e resultado |
|---|---|
| Condições existentes idênticas | `test_conditions_without_rag_have_the_same_results_with_or_without_it_beside_them`; `test_run.py` passa sem expectativa alterada |
| `rag` sem chave recusada | `test_rag_without_the_openrouter_key_is_refused_at_the_start_without_any_call`: saída 1, 0 chamadas |
| Resumo contra o cálculo manual | `test_comparison.py` (Wilson 15/20, McNemar 6-0 e 3-1, pares, KU à parte) |
| Latência por etapa, sem cache | `test_latency_is_recorded_per_stage_in_the_three_conditions`, `test_retrieval_latency_leaves_the_cache_read_out_and_is_null_with_a_cached_vector` |
| Custo por resposta, por acerto, totais | `test_cost_per_answer_per_correct_answer_and_the_totals_with_and_without_the_build` |

- **Mutações:** 8/8 mortas (lista em `<rascunho>/mutacoes_m11_3.json`).
- **Suíte:** lint e formatação limpos; 1.519 passaram, 14 desmarcados, 54 s; cobertura total 99,62%; `run.py` 100%, `comparison.py` 100%.

### Decisões de implementação e desvios

- `agent` é obrigatório com `agent_checked`: `rag,agent_checked,flat_dated` (D-E11-3) é recusado; a rodada usa `rag,agent,agent_checked,flat_dated` (sem chamada a mais, o juiz vê 4 respostas). **Proposta:** manter; ou aceitar `agent_checked` sem `agent`.
- Corrigido `_read_complete`: um `result.json` sem `agent_plain` era tratado como formato da E7 e a pergunta não se retomava; agora só `succession` marca a E7 (indispensável para retomar a rodada).
- **Prompt do leitor do `rag` (D-E11-17, decidida):** `SYSTEM_RAG` e cabeçalho `Conversation excerpts:`, `test_the_rag_reader_gets_its_own_instruction_and_the_conversation_excerpts_header`.
- O juiz passou a aceitar 7 respostas; sua latência e seu custo são por pergunta e ficam fora dos totais por condição.
- `result.json` sempre grava `question_type`, `judge_seconds` e `latency_seconds` (aditivo); sem `rag` o resumo é o de antes.
- Sem caminho para a chave entrar em resultado, cache ou log: nenhuma mutação sobre isso.

### Pendente

- M11.4 (piloto em 3 perguntas, `consolidation` em Haiku), com confirmação do responsável.

---

## 17/12/2026 — E11: M11.2 reaberta (chunking por rodada e D-E11-15) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M11.2 é intermediário; reaberto pelo responsável e corrigido conforme D-E11-4 revista e D-E11-15 |
| Subagente | `effort` medium: especificação fechada e lógica já medida no rascunho |
| Tudo atendido | M11.2.1 a M11.2.4 e os 3 critérios com teste nomeado; *chunking* idêntico ao medido nos dados reais (20 perguntas, 28.951 chunks, 0 divergências, `conf_real.py`) |
| Suíte limpa | Reexecutada: 1.476 passaram, 14 desmarcados, 60 s; `rag.py` 100%; mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E11 aberta; nenhuma questão do subagente |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M11.2`: sem `FALHA` |
| Publicação | Commits `ad8b242` (`fix(e11)`) e `docs(e11): M11.2 aprovada por critérios de novo`, sem push (não pedido) |

Próximo: M11.3 (condição `rag` no `eval`).

**Branch:** `e11/rag-comparacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `rag.py`, `tests/evaluation/test_rag.py`, PRD da E11 (D-E11-4, D-E11-15), scripts `chunk_cmp.py` e `chunk_cmp2.py` do rascunho.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Item | Entregue |
|---|---|
| D-E11-4 revista | `split_rounds` agrupa os turnos em rodadas (um `User: ` e os `Assistant: ` seguintes; turnos antes do primeiro `User: ` formam rodada própria); `split_recursive` divide por `\n\n`, `\n`, fim de frase e espaço (desce só para a peça acima do limite, junta vizinhas pequenas, corte duro por último); `chunk_session` põe a rodada até `ROUND_CHARS` = 2.000 num chunk e, acima disso, divide e repete o turno do usuário (`USER_HEADER_CHARS` = 400, com `…` e o turno inteiro no corpo se maior). Saem `_pack`, `_split_long`, `_fit_turn` e `CHUNK_CHARS` |
| D-E11-15 | `matching_indexes`: lista BM25 só com score > 0 (até 300, empate na ordem dos chunks); `rank_chunks` a usa, e sem termo nenhum o RRF fica só com a densa. `top_indexes` segue para a densa |
| Testes | `test_rag.py`: 34 testes. Novos: rodada com vários turnos de assistente, assistente antes do usuário, rodada acima de 2.000 com cabeçalho do usuário, divisor recursivo (só a peça grande desce; vizinhas juntadas; corte duro), usuário acima de 400, rodada longa sem usuário, `matching_indexes`, pergunta sem termo (ranking = densa). Reescritos: rodada até 2.000, `test_the_notebook_parameters_do_not_change`. Removidos: empacotamento, teto de 1.200, linha, frase e corte duro por turno |

- **Mutações:** 4/4 mortas (lista em `<rascunho>/mutacoes_m11_2_fix.json`; saída em `mutacoes_m11_2_fix_saida.txt`).
- **Suíte:** lint e formatação limpos; 1.476 passaram, 14 desmarcados, 61 s; cobertura total 99,59%; `rag.py` 100%.
- **Conferência com o rascunho:** a saída de `chunk_session` é idêntica à de `rodada_rec(q, 2000)` em 400 sessões sintéticas aleatórias (parágrafos, linhas, frases, usuários longos), script `conf.py` no rascunho; não rodada em dados reais.

### Pendente

- M11.3.

---

## 17/12/2026 — E11: D-E11-4 revista decidida; M11.2 reaberta

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-4 revista; M11.2 reaberta`, sem push (não pedido).

**Documentos abertos antes da tarefa:** nenhum além dos da entrada anterior.

O responsável: “aprovo rodada com recursivo acima de 2000 e o gasto”.

Custo real: US$ 0,0662 (autorizado: ≈ US$ 0,10); total dos *embeddings* de D-E11-4 ≈ US$ 0,26. Script descartável `dense_cmp2000.py` no rascunho, 2 perguntas em paralelo, sem HTTP 429.

| Item | Registro |
|---|---|
| Medição | Rodada com recursivo acima de 2.000: 29 de 31 evidências no contexto (atual 30; rodada acima de 4.000: 28), achado 22 |
| D-E11-4 | Alterada: rodada inteira até 2.000 caracteres, recursivo acima disso |
| M11.2 | Reaberta (M11.2.1 e M11.2.2); correção em `fix(e11)` por subagente novo |

### Pendente

- Entrega da correção da M11.2; depois, a M11.3.

---

## 17/12/2026 — E11: D-E11-15 decidida; medição da densa para D-E11-4

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-15 decidida; medição da densa (achado 21)`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `evaluation/embeddings.py` (classe `Embedder`).

O responsável: “aprovo rodada inteira com recursivo acima de 4000, d15 e o gasto”.

Custo real: ≈ US$ 0,19 de *embeddings* (autorizado: ≈ US$ 0,2). Script descartável `dense_cmp.py` no rascunho; cache de vetores no rascunho. Busca literal da chave (73 caracteres, sem exibir) no rascunho: 0 arquivos.

| Item | Registro |
|---|---|
| D-E11-15 | Decidida: BM25 só com os chunks que casam |
| D-E11-4 | Rodada inteira com recursivo acima de 4.000 aprovada; medição pedida antes de fixar |
| Resultado | Evidência no contexto (de 31): atual 30, rodada 28 (achado 21); diferença em 2 perguntas *multi-session* |
| Incidente | 1ª execução com 5 perguntas em paralelo caiu por HTTP 429 depois de 5 tentativas; a 2ª, com 2, completou com o cache |

### Pendente

- Confirmação de D-E11-4 pelo responsável diante do achado 21; depois, M11.2 reaberta (subagente novo).

---

## 17/12/2026 — E11: D-E11-4 — teto fixo recusado; *chunking* estruturado proposto

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-4 com chunking estruturado proposto`, sem push (não pedido).

**Documentos abertos antes da tarefa:** nenhum além dos da entrada anterior.

O responsável: “não quero chuncking de tamanho fixo. deve ser estrturado ou recursivo, o que se adequar melhor”.

Custo real: nenhum (só BM25). Script descartável `chunk_cmp2.py` no rascunho.

| Item | Registro |
|---|---|
| Medição | Tamanho das 17.607 rodadas e 6 estratégias (achado 20) |
| Resultado | Rodada mediana de 1.956 caracteres, 1,2% acima de 4.000; evidência no contexto de 27 a 29 de 31 em todas |
| D-E11-4 | Proposta com teto de 1.200 recusada; nova: rodada inteira, guarda recursiva só acima de 4.000 |

### Pendente

- D-E11-4, D-E11-15 e autorização de ≈ US$ 0,2 para a medição com a densa.

---

## 17/12/2026 — E11: D-E11-14 decidida; D-E11-4 reaberta; D-E11-15 recusada e reproposta

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): D-E11-14 decidida; D-E11-4 reaberta`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§9), `evaluation/rag.py` (*chunking* e BM25), `evaluation/dataset.py` (`load_dataset`, `EvidenceTurn`).

O responsável: “aprovo d14, a solução proposta para d15 é paleativa e fraca, o problema é a regra de chuncking. o notebook aplica estrutura para a estrutura do documento que o notebook trabalha, veja qual estratégia de chuncking é mais adequada e ou regra”.

Custo real: nenhum (só BM25). Script descartável `chunk_cmp.py` no rascunho, fora do repositório.

| Item | Registro |
|---|---|
| D-E11-14 | Decidida como proposta: pergunta com `Instruct: …\nQuery: …` e tarefa descrita para conversas |
| Medição | 20 perguntas, 170 sessões, 5 estratégias (atual, turno, rodada 1.200 e 2.400, sessão); achados 17 a 19 |
| Achado principal | O score 0 não vem do *chunking*: 11 a 14 das 20 perguntas têm menos de 300 chunks com termo em qualquer unidade; uma (`0862e8bf_abs`) não tem nenhum |
| Evidência no contexto (BM25 só) | 28, 28, 28, 27 e 29 de 31: a unidade quase não muda o BM25 |
| D-E11-4 | Reaberta; proposta revista: chunk = rodada, confirmada pela densa (≈ US$ 0,2, a autorizar) |
| D-E11-15 | Proposta original recusada; nova proposta: BM25 só com os chunks que casam (regra de motor lexical), com o motivo medido |
| M11.2 | Continua aprovada; se D-E11-4 mudar, volta com `**Reaberto pelo responsável**` e a correção entra em `fix(e11)` |

### Pendente

- D-E11-4 (rodada) e autorização de ≈ US$ 0,2 para a medição com a densa; D-E11-15 (nova proposta).

---

## 17/12/2026 — E11: M11.2 (módulo de recuperação) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; nenhuma rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M11.2 é intermediário |
| Subagente | `effort` high: cache em disco (dados persistidos) e novas tentativas (recuperação após falha); o responsável perguntou por que não *medium* (resposta: escolha de julgamento, o resto do milestone caberia em *medium*) |
| Tudo atendido | M11.2.1 a M11.2.4 e os 3 critérios com teste nomeado (evidências abaixo); RRF conferido contra `rrf_chunks` do notebook (posição contada de 1) |
| Suíte limpa | Reexecutada pelo orquestrador: 1.470 passaram, 14 desmarcados, 52 s; cobertura total 99%; mutações 10/10 mortas (relatado pelo subagente). `uv run --no-sync`: o `uv sync` falha com o plugin da E10 em execução (arquivo em uso); dependências instaladas com `uv pip install` e `uv.lock` atualizado |
| Nada a decidir | Nenhuma D-E11 aberta da qual a M11.2 dependa. Questões do subagente: score 0 no BM25 (segue o notebook; vira D-E11-15 para a M11.3); prefixo de instrução da pergunta (o cliente embute o texto como recebe; D-E11-14 para a M11.3); custo `None` sem `usage.cost` e lotes em sequência: refinos para a M11.3, sem mudar regra |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M11.2`: sem `FALHA` |
| Publicação | Commits `2be67ef` (código) e `docs(e11): M11.2 aprovada por critérios` (documentação), sem push (não pedido) |

Próximo: M11.3 (condição `rag` no `eval`), depois de D-E11-14 e D-E11-15 decididas pelo responsável.

**Branch:** `e11/rag-comparacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§4, §5.1 a §5.6, §7 M11.2), notebook `rag_organizado.ipynb` (`_pack`, `_split_long`, `cut`, `or_embed`, BM25, `rrf_chunks`), `evaluation/dataset.py` (`SessionEvent`, `full_session_text`), `evaluation/answer.py` (`tokens_for_chars`), `tests/conftest.py` e `tests/evaluation/conftest.py` (rede bloqueada).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M11.2.1 | `rag.py`: `split_turns`, `chunk_session`, `chunk_events` (turnos inteiros em até 1.200 caracteres, quebra por linha, frase, palavra; prefixo `[data]`) |
| M11.2.2 | `rag.py`: `Bm25Index` (k1 1,5, b 0,75), `top_indexes`, `dense_scores`, `rrf_scores`, `rrf` (2:1, constante 60), `rank_chunks` |
| M11.2.3 | `embeddings.py`: `Embedder` (lotes de 64, 5 tentativas com espera, validação de quantidade e dimensão, corte e renormalização, cache `.npy` por hash do modelo e do texto, gravação por temporário e renomeação) |
| M11.2.4 | `rag.py`: `build_context` (até 20 mil *tokens*, reordenado por data e posição) |
| Testes | `tests/evaluation/test_rag.py` (28 testes) e `tests/evaluation/test_embeddings.py` (34 testes, servidor HTTP local falso) |
| Dependências | `pyproject.toml`: extra `rag` (`numpy`, `scikit-learn`); `dev` inclui `llm-memory[rag]`; `uv.lock` atualizado |

### Evidências (critérios da M11.2)

| Critério | Teste e resultado |
|---|---|
| Sem rede e sem chave | Rede de `tests/evaluation` bloqueada; `test_embeddings.py` reabre só `127.0.0.1`; chave de mentira: passam |
| Dimensão do vetor | `test_a_vector_that_does_not_have_4096_dimensions_is_an_error_and_is_not_cached` (3 tamanhos): passa |
| Quantidade de vetores | `test_a_response_with_a_different_number_of_vectors_is_an_error`: passa |
| Ordem e pesos do RRF | `test_the_bm25_signal_weighs_twice_the_dense_one_in_the_fusion`, `test_rrf_scores_are_the_hand_calculated_sums_of_weight_over_60_plus_position`: passam |
| Limite de *tokens* | `test_the_context_stops_before_the_20000_token_limit` (59 de 70 chunks de 1.000 caracteres), `test_the_context_fits_exactly_up_to_the_limit_…`: passam |
| BM25 = referência | `test_bm25_scores_equal_the_reference_calculation` (6 consultas, `rel` 1e-9): passa |
| Cache | `test_the_cache_key_includes_the_model`, `test_a_corrupted_cache_entry_is_an_error_and_is_not_recomputed`: passam |
| Chave fora de `repr`, erro e cache | `test_the_api_key_is_neither_in_the_repr_nor_in_the_cache` e as mensagens dos testes de falha: passam |
| Importar sem o grupo `rag` | `test_importing_rag_without_the_extra_group_says_to_install_it` (numpy, sklearn), `test_importing_embeddings_without_numpy_…`: passam |

- **Mutações:** 10/10 mortas (lista em `mutacoes_m11_2.json`, saída em `mutacoes_m11_2_saida.txt`, ambos no rascunho). A 3b (posição do RRF contada de 1) sobreviveu ao 1º teste, pois com constante 60 a ordem não muda; passou a morrer depois de testar os scores (`rrf_scores`).
- **Suíte:** lint e formatação limpos; testes: 1.470 passaram, 14 desmarcados, 57 s; cobertura total 99,59%; `rag.py` 100%, `embeddings.py` 100%.

### Decisões de implementação e desvios

- O prefixo `[data]` não conta nos 1.200 caracteres e o turno quebrado repete o papel em cada parte: anotados como *M11.2:* na §5.2.
- Chunk sem termo da pergunta (score 0) entra nos 300 do BM25, como no notebook; proposta de mudança no relatório do subagente, não decidida.
- O custo vem de `usage.cost` quando a API informa; senão fica `None` (a M11.3 calcula pelo preço do achado 16). Os lotes vão em sequência (o notebook usava 8 em paralelo).
- `uv sync` não terminou: dois `llm-memory.exe` em execução (plugin) travam a reinstalação do projeto. `uv.lock` foi atualizado e `numpy` e `scikit-learn` instalados com `uv pip install`; testes rodados com `uv run --no-sync`.

### Pendente

- D-E11-14 (texto embutido para a pergunta) e D-E11-15 (score 0 no BM25), antes da M11.3.
- `uv sync` com o plugin fechado, para conferir o ambiente.

---

## 17/12/2026 — E11: M11.1 — reconhecimento (entregue e aprovada)

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): M11.1 aprovada; D-E11-13 decidida`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§2.2, §7 M11.1, §9), `evaluation/dataset.py` (`load_dataset`, `_records`), `PRD-E9-escala.md` (achado 18, D-E9-14), PRDs e WORKLOGs das E3 a E9 (só os ids de pergunta citados).

O responsável: “inclua também o 72 knowledge-update. aprovo e não prossiga para o próximo”.

Custo real: ≈ US$ 0,0002 (ensaio de *embeddings*, 2 chamadas). Chave lida do `.env` sem exibir o valor; busca literal do valor em saída e arquivos do rascunho: não feita (nada foi gravado com a chave).

| Item | Registro |
|---|---|
| Conjunto | `gestao-projetos/dados_longmemeval/longmemeval_m_cleaned.json`, SHA-256 `9d79e552…495f`, 500 perguntas (achado 12) |
| Scripts | `recon_m111.py` (catálogo, lista, chunks) e `emb_smoke.py`, no rascunho (fora do repositório) |
| Lista das 50 | Semente 11, 5 tipos e abstenção, sem as vistas; em §2.3 (achados 13 e 14) |
| Desvio | O estrato *knowledge-update* não tem pergunta inédita (72 de 72 vistas): a lista saiu sem ele e a decisão virou D-E11-13 |
| Ajuste | A 1ª versão da lista incluía `eeda8a6d_abs`, cuja pergunta-base foi usada no teste do MemoryAgentBench; regra ampliada (base e variante `_abs` contam como vistas) e lista refeita, ainda sem uso |
| *Embeddings* | 4.096 dims, US$ 0,0100 por milhão de *tokens*, 313 *tokens* por chunk de 1.200 caracteres, 4,4 s por lote de 64 (achado 16) |
| Custo | *Embeddings* ≈ US$ 0,09 nas 20 e ≈ US$ 0,22 nas 50; o resto da projeção não muda |
| D-E11-13 | Decidida com a alternativa: *knowledge-update* vistos entram (3 nas 20, 7 nas 50), à parte; lista refeita com semente 11 (achados 13 e 14) |
| Aprovação | M11.1 aprovada pelo responsável; M11.2 **não iniciada**, por pedido dele (“não prossiga para o próximo”) |

---

---

## 17/12/2026 — E11: PRD v1.0 aprovado (M11.1 em andamento)

**Branch:** `e11/rag-comparacao`. Commit `docs(e11): PRD da rag-comparacao aprovado`, sem push (não pedido).

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (inteiro, escrito nesta sessão), `.env` (só a presença das chaves, sem ler valores), `git check-ignore` do `.env`.

Custo real: nenhum até aqui; o download do conjunto é gratuito.

O responsável: “aprovado, não tenho o caminho do datase e a api já está no .env”.

| Item | Registro |
|---|---|
| Aprovação | PRD v1.0 aprovado; D-E11-1 a D-E11-11 decididas com as propostas; D-E11-12 já decidida (“primeiro vem o teste com haiku”) |
| Desvio do roteiro | A skill aprova o PRD junto da M11.1; aqui a M11.1 pede medições com dados que ainda não existiam, então fica `[ ]` até serem feitas e só ela abre o código de produção (M11.2) |
| Orçamento | D-E11-8 aceita com a aprovação (rodada 1 ≤ US$ 12); a rodada 2 exige autorização própria. Aprovação lida como cobrindo o orçamento: confirmar se não for essa a intenção |
| Chave | `OPENROUTER_API_KEY` presente no `.env`, ignorado pelo git; valor não lido |
| Conjunto | Sem caminho informado: `longmemeval_m_cleaned.json` (2,74 GB, Hugging Face) baixado em `gestao-projetos/dados_longmemeval/`, fora do repositório |
| Próximo passo | M11.1: SHA-256, chunks e *tokens* por pergunta, lista das 50, ensaio de *embeddings* (≤ US$ 0,05) |

---

## 17/12/2026 — E11: PRD da comparação com o RAG híbrido (rascunho)

**Branch:** `e11/rag-comparacao`, criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md`, `references/modelo-prd-etapa.md`, `references/modelo-worklog.md` §1 e §6), `PRD-E9-escala.md` (cabeçalho e §1), `PRD_memoria-llm.md` (cabeçalho, §13.4), `WORKLOG.md` (entradas mais recentes), `evaluation/answer.py`, `evaluation/dataset.py`, `evaluation/run.py` (nomes), `cli.py` (opções do `eval`), `ia-lab/rag/rag_organizado.ipynb` (seções 3, 6, 7, 9, 11, 12.3, 13).

Nenhum custo real: só leitura de documentos e do notebook.

O responsável: “quero implementar outro teste adicionando o rag ao benchmark e usando 50 perguntas. dúvidas da arquitetura, veja o referido notebook”.

| Item | Registro |
|---|---|
| Entregue | `docs/PRDs/PRD-E11-rag-comparacao.md` v0.1: objetivo, 10 achados sem custo, especificação, milestones M11.1 a M11.5, D-E11-1 a D-E11-9 com proposta |
| Notebook | A 12.3 tem BM25 + densa + RRF 2:1 + 1ª regressão + Haiku top-50 + 2ª regressão; “sem *rerank*” ficou como D-E11-1 (proposta: parar no RRF) |
| Pendências | Aprovação do PRD; caminho do `longmemeval_m_cleaned.json` (não achado no disco); orçamento (D-E11-8, ≈ US$ 105 a 120, acima do limite de ≈ US$ 1 de antes); `OPENROUTER_API_KEY` |
| Próximo passo | Depois da aprovação: M11.1 (reconhecimento) |

---
