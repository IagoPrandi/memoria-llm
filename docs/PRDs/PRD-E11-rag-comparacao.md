# PRD E11 — RAG híbrido como condição de comparação (20 perguntas, conjunto pronto para 50)

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 17/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E11** (nova), objetivos O1 e O5 |
| Pré-requisitos | E0 a E9 concluídas e aprovadas (última: [PRD-E9-escala.md](PRD-E9-escala.md)); E10 em uso real (M10.6), sem relação de código com esta etapa |
| Branch | `e11/rag-comparacao`, criada a partir de `feat/memoria-llm` (tag `e11-rag-comparacao` no commit de merge) |
| Status | **E11 concluída** (18/12/2026): nas 43 perguntas inéditas do `longmemeval_m` (170 sessões, `consolidation` em Haiku), memória (`agent_checked`) 39 × `rag` 33 (6 pares discordantes, todos a favor da memória, p = 0,031) e `flat_dated` 32; Definition of Done assinada; rodada em Sonnet não feita. Antes: **M11.6 entregue** (18/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E11: **“Num histórico acima da janela de contexto, a memória responde melhor que uma recuperação híbrida clássica (BM25 + *embeddings* + fusão RRF), com custo por resposta comparável?”**

Até a E9, a memória foi comparada só com alternativas feitas no próprio projeto (`flat_dated`, `compacted`, `raw_truncated`), em amostras pequenas: 40 perguntas no máximo nas etapas curtas e 3 em escala. Falta a alternativa que o mercado usa primeiro, a recuperação de trechos. O responsável já mediu uma, a do notebook `ia-lab/rag/rag_organizado.ipynb` (seção 12.3), e pediu a comparação com ela, sem o *rerank*, em 20 perguntas, com o conjunto já preparado para ampliar a 50 ao final. Ao fim deste PRD:

```
llm-memory eval <longmemeval_m_cleaned.json> --full-sessions --sample-sessions 170 \
    --question-id … --conditions rag,agent_checked,flat_dated --max-cost-usd …
# nova condição: rag (BM25 + qwen3-embedding-8b + RRF 2:1, busca exata, leitor e juiz iguais aos das outras)
```

1. **Portar** o primeiro estágio do notebook (BM25, *embeddings* densos, RRF 2:1) para um módulo do projeto, sem o Postgres e sem o *rerank*;
2. **Ligar** a recuperação ao mesmo leitor e ao mesmo juiz das outras condições, com custo e *tokens* medidos;
3. **Medir** 20 perguntas do `longmemeval_m` (170 sessões, como na E9), com a comparação pareada entre `rag`, `agent_checked` e `flat_dated`, saindo de uma lista fixa de 50 em que as 20 primeiras já são estratificadas (D-E11-2); a ampliação para 50 é decisão ao final (D-E11-11).

A E11 **não** melhora a memória, **não** reproduz o *rerank* do notebook (Haiku e regressões logísticas) e **não** altera as condições existentes (D-E11-1, D-E11-3).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 17/12/2026 | Consequência para este PRD |
|---|---|---|
| Condições do `eval` | `agent_plain`, `agent`, `agent_checked`, `flat_dated`, `compacted`, `raw_truncated` ([answer.py](../../src/llm_memory/evaluation/answer.py)) | `rag` entra como mais uma, com o mesmo leitor (`answer_question`) e o mesmo juiz |
| Evidência em escala | 3 perguntas do `longmemeval_m` com 170 sessões: `agent_checked` 3, `flat_dated` 3, `compacted` 2, `raw_truncated` 0 (E9) | Direção, não número fino; a E11 amplia a amostra |
| Dependências | Só `anthropic` e `mcp` ([pyproject.toml](../../pyproject.toml)) | *Embeddings* e BM25 pedem bibliotecas novas (D-E11-7) |
| Busca por *embeddings* | Declarada fora da E9 (D-E9-8) | A E11 a usa só na condição de comparação, não na memória |
| E10 | Uso real de 3 dias úteis a partir de 17/12/2026 | Sem conflito: a E11 mexe só em `evaluation/` |

### 2.2 Medições sem custo (17/12/2026)

Fonte: leitura do notebook `ia-lab/rag/rag_organizado.ipynb` (seções 3, 6, 7, 9, 11, 12.3 e 13; células de código e texto) e do código de `evaluation/`. Nenhuma chamada paga; os arquivos do LongMemEval não foram achados no disco nesta sessão (achado 10).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **A arquitetura da 12.3 tem 5 estágios** | BM25 (k1 = 1,5, b = 0,75; 300 chunks) e densa `qwen3-embedding-8b` (2.000 dims, HNSW); fusão RRF 2:1 (BM25 : densa); 1ª regressão logística nos 300 primeiros documentos; Haiku 5.5 dá nota 0–10 aos 50 primeiros (4 chamadas); 2ª regressão logística com a nota como atributo | “Sem *rerank*” precisa de definição (D-E11-1) |
| 2 | **O 1º estágio isolado existe no notebook** | Ranking nomeado `BM25 + densa (RRF 2:1)`, 300 chunks por sinal, RRF no nível de chunk com constante 60, depois chunks → documentos pelo maior | É o que se porta; já medido pelo responsável em recuperação |
| 3 | **O notebook ordena documentos, não responde** | Métricas Recall@10, R-precision e MRR; nenhum leitor, nenhum juiz | O leitor e o juiz vêm do `eval` do projeto (D-E11-5) |
| 4 | **O corpus do notebook é outro** | EnterpriseRAG-Bench (Slack, e-mail, tíquetes, *wikis*); *chunking* estrutural por seções, cabeçalhos de e-mail, 1.200 caracteres | O LongMemEval são conversas: o *chunking* muda para turnos (D-E11-4) |
| 5 | **As regressões precisam de gabarito de treino** | Treinadas com metade das 424 perguntas (212 cada), cada modelo avaliando a outra metade | Com 20 perguntas seriam 10 de treino (25 com 50): fora (D-E11-1) |
| 6 | **HNSW em Postgres foi para 512 mil documentos** | ~2,9 milhões de chunks, ~25 GB, horas de construção | Por pergunta são ≈ 600 mil *tokens*: busca exata em memória, sem Postgres (D-E11-6) |
| 7 | **Custo de *embeddings* medido** | ≈ US$ 6 por ≈ 570 milhões de *tokens* (≈ US$ 0,0105 por milhão); ≈ 3 h | 170 sessões ≈ 600 mil *tokens* ≈ US$ 0,006 por pergunta; 20 perguntas ≈ US$ 0,13; 50 ≈ US$ 0,3 |
| 8 | **O custo da memória domina** | ≈ US$ 3,7 por pergunta com 5 condições (E9); construir a memória de 170 sessões ≈ US$ 1,8; resposta `agent_checked` ≈ 0,057, `flat_dated` ≈ 0,135, `compacted` ≈ 0,119, `raw_truncated` ≈ 0,300 | `rag`, `agent_checked` e `flat_dated` ≈ US$ 2,1 por pergunta ⇒ ≈ US$ 105 em 50 (D-E11-8) |
| 9 | **20 perguntas só enxergam diferenças grandes; 50 detectam ≈ 15 pontos** | Teste pareado (McNemar), 95% de confiança e 80% de poder: 15 pontos ≈ 50 perguntas; 10 pontos ≈ 100; 5 pontos ≥ 400 (estimativa). Com 20, o McNemar exato só dá p < 0,05 se ≥ 6 pares discordantes forem todos para o mesmo lado (≈ 30 pontos) | A rodada de 20 é exploratória: indício direcional, não conclusão; a ampliação a 50 melhora o poder (D-E11-9, D-E11-11) |
| 10 | **Dados do LongMemEval fora do alcance desta sessão** | Busca em `C:\Users\iagoo` (6 níveis) sem `longmemeval*.json`; o README os coloca fora do repositório | O responsável informa o caminho; a M11.1 mede o tamanho real |
| 11 | **O Sonnet está em 3 dos 4 papéis; o Haiku nunca foi medido neles** | Extração Haiku; `consolidation`, leitor e juiz Sonnet (D18, `config.py`, D-E6-7). Preços por milhão de *tokens*: Sonnet US$ 2,00 / 10,00, Haiku 0,10 / 0,50 (20 vezes menos). Único dado Haiku × Sonnet: juiz, 4 de 6 contra 6 de 6 na abstenção (PRD da E6, §2.2). Construir a memória de 170 sessões ≈ US$ 1,8, quase todo na `consolidation` (extração ≈ 0,26) | Com a `consolidation` em Haiku a construção cairia para ≈ US$ 0,1 a 0,3 (mesmos *tokens*), sem medida de acertos: por isso a rodada em Haiku vem primeiro, barata, e a em Sonnet depois (D-E11-12); o `eval` já lê o modelo pela variável `LLM_MEMORY_CONSOLIDATION_MODEL`, sem código novo |

### 2.3 Medições da M11.1 (17/12/2026)

Fonte: `longmemeval_m_cleaned.json` baixado em `gestao-projetos/dados_longmemeval/` (fora do repositório; o responsável não tinha o caminho); scripts descartáveis fora do repositório, só leitura (`recon_m111.py`, `emb_smoke.py`). Único gasto: o ensaio de *embeddings*, ≈ US$ 0,0002.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 12 | **Conjunto lido e conferido** | 2.737.100.077 bytes; SHA-256 `9d79e5524794a2e6900a3aa9cb7d9152c5a3e8319c9a87c25494ba1eacee495f`; 500 perguntas; 460 a 490 sessões por pergunta (mediana 476); leitura por partes sem estourar a memória | O arquivo serve ao `eval` com `--full-sessions` e `--sample-sessions 170` (D-E9-13) |
| 13 | **Não há *knowledge-update* inédito** | Dos 72 respondíveis, 72 aparecem nos documentos das etapas anteriores (confere com o PRD da E9, §2.2). Candidatas inéditas por estrato (total no arquivo): abstenção 19 (30), *multi-session* 102 (121), *single-session-assistant* 56 (56), *single-session-preference* 30 (30), *single-session-user* 53 (64), *temporal-reasoning* 115 (127). Em abstenção, a pergunta-base e a variante `_abs` contam como vistas: a base de `eeda8a6d_abs` foi usada no teste do MemoryAgentBench | A regra “sem repetir” de D-E11-2 não se cumpre para *knowledge-update*; o responsável o incluiu mesmo assim, como estrato visto e à parte (D-E11-13) |
| 14 | **Lista das 50 fixada** | Semente 11, sorteio por estrato; os 6 tipos e a abstenção, com o *knowledge-update* sorteado entre os 72 já vistos (D-E11-13) e os demais sem as já vistas. Alocação nas 50: *temporal-reasoning* 13, *multi-session* 12, *knowledge-update* 7, *single-session-assistant* 6, *single-session-user* 6, abstenção 3, *single-session-preference* 3. Nas 20 primeiras: 5, 5, 3, 2, 3, 1, 1 | Lista abaixo; as 20 primeiras já são estratificadas e cabem nas 50; os 7 *knowledge-update* (3 nas 20) vêm marcados KU e são reportados à parte |
| 15 | **Tamanho da amostra de 170 sessões** | Todas as 50 com 170 sessões; ≈ 582 mil *tokens* por pergunta (539 mil a 626 mil, estimativa de 3 caracteres por *token*); 1.848 chunks de 1.200 caracteres (máximo 1.988) na lista final | ≈ 1.850 chunks por pergunta: busca exata em memória (D-E11-6); ≈ 29 lotes de 64 por pergunta |
| 16 | **Ensaio real do `qwen3-embedding-8b`** | Vetores de 4.096 dims (cortam-se para 2.000); 313 *tokens* para 1.200 caracteres (3,8 caracteres por *token*, ≈ 77% da estimativa de 3); preço devolvido pela API US$ 0,0100 por milhão de *tokens* (US$ 0,00020086 por 20.086); lote de 64 chunks em 4,4 s, primeiro pedido 14,1 s; gasto do ensaio ≈ US$ 0,0002 (texto sintético de 1 modelo: conferir no piloto) | *Embeddings* ≈ US$ 0,0045 por pergunta: ≈ US$ 0,09 nas 20 e ≈ US$ 0,22 nas 50; custo desprezível diante da memória (achado 8); estimativa de 3 caracteres por *token* continua para o limite de contexto do leitor |

### Medições da reabertura de D-E11-4 (17/12/2026)

Fonte: as 20 primeiras da lista, 170 sessões, só BM25 (sem custo), com as funções da M11.2; script descartável `chunk_cmp.py` fora do repositório. Evidência = turno `has_answer` achado no chunk (5 trechos de 60 caracteres); contexto = topo do BM25 até 20 mil *tokens*. Estratégias: **atual** (turnos empacotados até 1.200), **turno** (um turno por chunk), **rodada** (turno do usuário + resposta, até 1.200 ou 2.400; parte de rodada longa repete o início do turno do usuário) e **sessão** inteira.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 17 | **O score 0 no BM25 não vem do *chunking*** | Chunks com algum termo da pergunta (mediana; mínimo): atual 183 de 1.980 (0); turno 193 de 2.658 (0); rodada 1.200: 240 de 2.199 (0); rodada 2.400: 165 de 1.197 (0). Perguntas com menos de 300 chunks com termo: 13, 13, 11 e 14 de 20. Em `0862e8bf_abs` nenhum chunk tem termo da pergunta em nenhuma estratégia | O vazio é da pergunta: o BM25 é lexical e, sem *stop words*, uma pergunta curta casa com ≈ 10% dos trechos de 170 sessões. Nenhum tamanho ou unidade de chunk resolve; só a sessão inteira esconde o caso, por ter só 170 itens. A regra do BM25 precisa ser decidida à parte (D-E11-15) |
| 18 | **Com o BM25 sozinho, a unidade do chunk quase não muda a evidência no contexto** | Turnos de evidência dentro do contexto de 20 mil *tokens*: atual 28 de 31, turno 28, rodada 1.200: 28, rodada 2.400: 27, sessão 29 (com só 4 sessões no contexto). Posição mediana do melhor chunk de evidência: 3, 4, 3, 3 e 2. Duas perguntas com a evidência muito abaixo em todas (posição 1.932 e 1.209 no atual): falta de termo em comum, caso da densa | A escolha da unidade não se decide pelo BM25; o que falta medir é a densa, onde o tamanho e a coerência do trecho pesam mais (D-E11-4 reaberta) |
| 19 | **A unidade natural da conversa é a rodada** | O notebook corta por seções e cabeçalhos porque seus documentos têm essa estrutura (achado 4); numa conversa, a estrutura é a pergunta do usuário e a resposta. O empacotamento atual junta rodadas vizinhas sem relação e pode separar a pergunta da resposta; a rodada mantém as duas juntas e deu o maior número de chunks com termo da pergunta (240 contra 183) | Proposta de D-E11-4 revista: chunk = rodada (achado 18 não a desfavorece); a confirmação pela densa custa ≈ US$ 0,2 |
| 20 | **A rodada tem tamanho natural; estruturado e recursivo empatam no BM25** | 17.607 rodadas nas 20 perguntas: mediana 1.956 caracteres, p90 3.169, p99 4.097, máximo 18.064; 1,2% passam de 4.000 e 48,6% de 2.000. Evidência no contexto (BM25 só): rodada inteira 27 de 31 (883 chunks, 28 no contexto); rodada com recursivo acima de 4.000: 27 (896); acima de 2.000: 28 (1.454); recursivo sobre a sessão (turno, parágrafo, linha, frase) com alvo de 1.200: 28 (1.998) e de 2.000: 29 (1.266); atual 28 (1.980) | Nenhuma estratégia se destaca no BM25; a rodada inteira é a única sem tamanho escolhido, e a guarda recursiva acima de 4.000 muda 1,2% dos chunks. A densa decide (D-E11-4) |
| 21 | **Com a densa, a rodada põe 2 evidências a menos no contexto** | 20 perguntas, BM25 + `qwen3-embedding-8b` + RRF 2:1, pergunta com o prefixo de D-E11-14; turnos de evidência no contexto de 20 mil *tokens* (de 31): atual 30 com D-E11-15 (29 com o preenchimento do notebook, 31 só com a densa); rodada 28 com D-E11-15 (28; 29). A diferença está em 2 perguntas *multi-session* (`gpt4_2ba83207` 3 de 4, `77eafa52` 1 de 2): com chunks de ≈ 2 mil caracteres cabem 28 no contexto, contra 68 do atual. D-E11-15 recupera `75499fd8` no atual. Custo ≈ US$ 0,19 (≈ 19 milhões de *tokens*; a 1ª execução caiu por HTTP 429 com 5 perguntas em paralelo, e a 2ª, com 2, reaproveitou o cache e custou US$ 0,0038) | Pela regra fixada antes da medição, o atual vence por 2 de 31, em 2 perguntas: diferença dentro do ruído, mas no sentido contrário à rodada. O limite de taxa pede paralelismo baixo na M11.3 |
| 23 | **Sessão sem fato do usuário derruba a pergunta no `eval`** | `603deb26` (*knowledge-update*), sessão 72 de 170 (2.226 caracteres; peça “no estilo de Mozart para o Purim” e letra genérica): o Haiku devolve lista vazia (10 *tokens* de saída, reproduzido em 18/12/2026 por < US$ 0,001); a regra da E2 trata “nenhuma memória” como erro (“no valid memory was extracted; nothing was saved”), e o `eval` abandona a pergunta; 5 falhas iguais | A falta é do método de avaliação, não da extração; mudar a regra altera a arquitetura testada: pendência para depois da E11. *Corrigido em 18/12/2026, fora de etapa (`fix(eval)`):* a regra da E2 não muda; o `eval` faz como o hook da E10 (D-E10-14): conta o uso da extração, registra a sessão em `no_memory_events` e segue, sem consolidar (`test_a_session_with_no_memory_does_not_drop_the_question`) |
| 24 | **O `eval` não espera o `retry-after` no limite de taxa** | Rodada 1 e ampliação: 18 + 10 quedas por “Anthropic API rate limit reached” com os limites por minuto da conta cheios (limite de rampa); o cliente desiste da pergunta e a retomada a recomeça do zero; perdido estimado pelo tempo das tentativas: ≈ US$ 2,8 na rodada 1 e ≈ 2,6 na ampliação (`estima_perdas.py`) | Total estimado: rodada 1 ≈ US$ 14,2 (teto 13,50, excesso aceito pelo responsável) e ampliação ≈ US$ 18,6 (teto 20); correção do cliente fica como pendência. *Corrigido em 18/12/2026, fora de etapa (`fix(eval)`):* o 429 traz o `retry-after` (`LLMRateLimitError`); só o `eval` espera e repete a chamada, até 5 esperas de no máximo 300 s, senão o erro sobe (`test_the_eval_waits_for_the_retry_after_and_repeats_the_call`) |
| 22 | **Rodada com recursivo acima de 2.000: 29 de 31** | Mesma medição do achado 21: 1.454 chunks por pergunta (mediana); evidência no contexto 29 de 31 com D-E11-15 (29 com o preenchimento; 29 só com a densa), contra 30 do atual e 28 da rodada acima de 4.000; recupera `77eafa52` e mantém 3 de 4 em `gpt4_2ba83207`; falta `gpt4_8279ba03` (o atual a acha só pela densa). Custo US$ 0,0662 (6,3 milhões de *tokens* novos); total dos *embeddings* de D-E11-4 ≈ US$ 0,26 | Confirma que o tamanho do chunk pesa nas perguntas *multi-session*; a rodada até 2.000 fica a 1 evidência do atual, dentro do ruído (D-E11-4) |

**Lista das 50 perguntas** (tipo entre parênteses: TR *temporal-reasoning*, MS *multi-session*, KU *knowledge-update* já visto, SSU, SSA e SSP *single-session* de usuário, assistente e preferência, ABS abstenção). As 20 primeiras, na ordem de execução: gpt4_2ba83207 (MS), b01defab (KU), 618f13b2 (KU), 37f165cf (MS), b0479f84 (SSP), a06e4cfe (SSU), 2133c1b5 (KU), 91b15a6e (MS), cc6d1ec1 (TR), gpt4_8279ba03 (TR), gpt4_4cd9eba1 (TR), 5809eb10 (SSA), 1b9b7252 (SSA), 75499fd8 (SSU), 5e1b23de (TR), 77eafa52 (MS), 0862e8bf_abs (ABS), a3332713 (MS), e01b8e2f (SSU), gpt4_7bc6cf22 (TR). As 30 seguintes (D-E11-11): gpt4_2f584639 (TR), 67e0d0f2 (MS), dc439ea3 (SSA), 993da5e2 (TR), 71017277 (TR), 18bc8abd (KU), gpt4_8c8961ae (TR), 58470ed2 (SSA), 2318644b (MS), 51b23612 (SSA), cf22b7bf (KU), c8090214 (TR), 0100672e (MS), dcfa8644 (TR), a08a253f (MS), faba32e5 (SSU), b86304ba (SSU), 603deb26 (KU), bc8a6e93_abs (ABS), d3ab962e (MS), e3038f8c (MS), 19b5f2b3_abs (ABS), 9ea5eabc (KU), b46e15ee (TR), a89d7624 (SSP), 8a137a7f (SSU), 0e5e2d1a (SSA), 06878be2 (SSP), gpt4_b5700ca0 (TR), gpt4_372c3eed (MS).

### 2.4 Resultado da rodada 1 (consolidation em Haiku, 17/12/2026)

Rodada 1 com `consolidation` e extração em Haiku, leitor e juiz em Sonnet, 20 perguntas, todas respondidas e julgadas nas quatro condições. Descritivo (D-E11-9). As 17 inéditas incluem `gpt4_2ba83207` e excluem as 3 *knowledge-update* já vistas (D-E11-13).

*fix(e11), 18/12/2026:* abstenção correta ("abstained" em pergunta `_abs`) passou a contar como acerto; antes as 3 contavam como erro em todas as condições; pares discordantes inalterados. Vale para os dois blocos desta seção.

| Condição (17 inéditas) | Acertos | Wilson 95% | Custo por resposta | Custo por acerto | Total sem / com construção (US$) | Latência da resposta: mediana / p90 (s) |
|---|---|---|---|---|---|---|
| `rag` | 12 | 46,9 a 86,7% | 0,042 | 0,060 | 0,72 / 0,72 | recuperação 68,4 / 85,9; leitor 1,35 / 2,09 |
| `agent_checked` | 15 | 65,7 a 96,7% | 0,068 | 0,077 (com construção 0,427) | 1,15 / 6,41 | leitor 6,04 / 14,97 |
| `flat_dated` | 12 | 46,9 a 86,7% | 0,137 | 0,194 (com construção 0,632) | 2,32 / 7,59 | leitor 1,76 / 3,43 |
| `agent` (fora da comparação, D-E11-16) | 15 | 65,7 a 96,7% | 0,035 | 0,040 (com construção 0,390) | 0,59 / 5,85 | dentro do `agent_checked` |

Pares discordantes (exato de McNemar): `rag` × `agent_checked`: ambos 12, só `rag` 0, só `agent_checked` 3, nenhum 2, p = 0,25. `rag` × `flat_dated`: ambos 10, só `rag` 2, só `flat_dated` 2, nenhum 3, p = 1,0. *Knowledge-update* (3, vistas): 3 de 3 nas quatro condições. A recuperação do `rag` é a da fase 1 (16 inéditas) e do piloto (`gpt4_2ba83207`), D-E11-18; nas 20, mediana 71,6 s e p90 85,0 s, com 2 pedidos simultâneos. Leitura permitida por 20 perguntas (achado 9): só diferenças de cerca de 30 pontos são detectáveis; aqui a de 3 acertos entre `agent_checked` e `rag` (p = 0,25) não se distingue de acaso. *`summary.json` da rodada1_haiku, seção `comparison`; `fase1_latencia.json`*

**Resultado das 50 (17/12/2026)** (execução de 17 a 18/12/2026; 49 de 50 respondidas e julgadas: falta `603deb26`, *knowledge-update*, extração falhou 5 vezes com “no valid memory was extracted”). As 43 inéditas são as 17 da rodada 1 e 26 novas; *knowledge-update* à parte (6 de 7).

| Condição (43 inéditas) | Acertos | Wilson 95% | Custo por resposta | Custo por acerto | Total sem / com construção (US$) | Latência: mediana / p90 (s) |
|---|---|---|---|---|---|---|
| `rag` | 33 | 62,3 a 86,8% | 0,042 | 0,055 | 1,81 / 1,81 | recuperação 68,4 / 85,9; leitor 1,35 / 2,09 |
| `agent_checked` | 39 | 78,4 a 96,3% | 0,059 | 0,066 (com construção 0,404) | 2,55 / 15,76 | leitor 6,03 / 10,19 |
| `flat_dated` | 32 | 59,8 a 85,1% | 0,137 | 0,185 (com construção 0,597) | 5,90 / 19,11 | leitor 1,66 / 3,27 |
| `agent` (fora da comparação, D-E11-16) | 40 | 81,4 a 97,6% | 0,029 | 0,031 (com construção 0,362) | 1,26 / 14,47 | dentro do `agent_checked` |

Pares discordantes (exato de McNemar): `rag` × `agent_checked`: ambos 33, só `rag` 0, só `agent_checked` 6, nenhum 4, p = 0,031. `rag` × `flat_dated`: ambos 27, só `rag` 6, só `flat_dated` 5, nenhum 5, p = 1,0. *Knowledge-update* (6 de 7, vistas): 5 de 6 nas quatro condições. Latência do `rag` (recuperação = fase 1 + cálculo local, 2 perguntas em paralelo): fase 1 da rodada 2 (30 perguntas, 18 min, 43.331 vetores da API, 0 do cache, 690 pedidos, 13,2 milhões de *tokens*, US$ 0,132) mediana 69,5 s e p90 89,3 s; nas 43 inéditas (fase 1 das duas rodadas e piloto) mediana 68,4 s e p90 85,9 s. Leitura permitida por 50 perguntas (achado 9): detectam-se diferenças de cerca de 15 pontos; a de 6 acertos entre `agent_checked` e `rag` (14 pontos, p = 0,031, sem correção para comparações múltiplas) fica na borda do detectável, e o resultado continua descritivo (D-E11-9). *`summary.json` da rodada1_haiku, seção `comparison`; `fase1_latencia.json` e `m11_7_fase1_latencia.json` do rascunho*

## 3. Escopo

**Dentro**
- Módulo de recuperação híbrida em `evaluation/` (*chunking* de sessões, BM25, cliente de *embeddings*, RRF, montagem do contexto), com testes sem rede.
- Condição `rag` no `eval`: CLI, custo, *tokens*, resumo e comparação pareada.
- Ensaio em 3 perguntas (piloto) e em 20 perguntas do `longmemeval_m`, dentro do orçamento decidido.
- Lista fixa de 50 perguntas, com as 20 primeiras estratificadas, e execução retomável, para ampliar a 50 sem refazer as 20 (D-E11-11).

**Fora**
- *Rerank* do notebook: Haiku, 1ª e 2ª regressões logísticas (D-E11-1).
- HNSW, Postgres, HyDE, *Contextual Retrieval*, combinação convexa e outros adicionais da seção 14 do notebook.
- Usar a recuperação dentro da memória (`search_heads` continua em FTS5, E9).
- Trocar o leitor ou o juiz por Haiku: ficam em Sonnet em todas as rodadas (D-E11-12); `compacted` e `raw_truncated` nesta rodada (D-E11-3); a execução das 30 perguntas que completam as 50, que só ocorre com decisão e orçamento próprios ao final (D-E11-11); mais de 50 perguntas.
- Alterar o comportamento de qualquer condição existente.

## 4. Princípios

1. **Fidelidade ao notebook.** Os parâmetros medidos (k1, b, 300 chunks por sinal, RRF 2:1, constante 60, 2.000 dims, 1.200 caracteres) não mudam; toda diferença vira decisão registrada.
2. **Mesma entrada, mesmo leitor, mesmo juiz.** O `rag` recebe as mesmas sessões que a memória e é julgado como as outras condições; só muda o contexto entregue ao leitor.
3. **Sem fallback que esconda erro.** Falha de *embeddings*, resposta fora do formato ou dimensão errada interrompem a pergunta com erro explícito; nunca se troca por BM25 puro em silêncio.
4. **Custo medido e com teto.** Todo gasto real passa pelo teto `--max-cost-usd` e entra no resumo.
5. **Segredos fora de tudo.** `OPENROUTER_API_KEY` só no ambiente ou no `.env` ignorado pelo git; nunca em log, relatório ou cache.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/evaluation/
├── rag.py          chunking de sessões, BM25, RRF, montagem do contexto
├── embeddings.py   cliente de embeddings (lotes, novas tentativas, cache em disco por hash)
├── answer.py       + condição RAG
└── run.py          + etapa de recuperação e resumo pareado
```

Nomes indicativos; cada responsabilidade tem módulo e testes próprios.

### 5.2 Recuperação (`rag.py`) — proposta, sujeita às decisões

1. **Entrada:** os `event`s da pergunta (sessões inteiras, `--full-sessions`, D-E9-9), cada um com data (`occurred_at`).
2. ***Chunking* (D-E11-4):** cada sessão vira chunks de até 1.200 caracteres, empacotando turnos inteiros na ordem; turno maior que o limite quebra por linha, depois por frase (mesma lógica de `_split_long` e `_pack` do notebook). Cada chunk leva o prefixo `[data da sessão]` e o papel (`User:` ou `Assistant:`) de cada turno. *M11.2:* o prefixo `[data]` não conta nos 1.200 caracteres (o notebook também não desconta o prefixo `[seção]`); um turno quebrado repete o papel em cada parte (o rótulo conta nos 1.200); um bloco sem rótulo depois de linha em branco continua o turno anterior, e texto de sessão que não começa em turno é erro. **Alterado pelo responsável em 17/12/2026 (D-E11-4 revista):** chunk = **rodada** (turno do usuário e a resposta do assistente) inteira, até 2.000 caracteres, com o prefixo de data; rodada maior passa pelo divisor recursivo (parágrafo, linha, frase, palavra), e cada parte repete o turno do usuário (até 400 caracteres); o teto de 1.200 e o empacotamento de turnos saem (achados 17 a 22).
3. **BM25:** `CountVectorizer(lowercase, token_pattern=\b\w+\b, stop_words="english")`, k1 = 1,5, b = 0,75, índice só dos chunks da pergunta; 300 melhores chunks. *M11.2:* como no notebook, chunk sem nenhum termo da pergunta (score 0) também entra nos 300 quando faltam chunks com termo; empate fica na ordem dos chunks (D-E11-15, proposta). **D-E11-15 decidida em 17/12/2026:** a lista BM25 fica só com os chunks de score > 0 (até 300); sem nenhum, o sinal BM25 fica vazio e o RRF usa só a densa.
4. **Densa:** `qwen3-embedding-8b` pela API compatível com a da OpenAI do OpenRouter, vetores de 4.096 dims cortados nas 2.000 primeiras e renormalizados (Matryoshka, como `cut` do notebook); cosseno exato; 300 melhores chunks. *M11.2:* o cliente embute o texto como o recebe (o prefixo de instrução da pergunta, se houver, é de quem chama; D-E11-14, proposta); o custo da resposta fica `None` quando a API não o informa.
5. **Fusão:** RRF no nível de chunk, `score = Σ peso / (60 + posição)`, pesos 2 (BM25) e 1 (densa).
6. **Contexto do leitor (D-E11-5):** do topo da fusão, chunks até 20 mil *tokens* (estimativa de `tokens_for_chars`, 3 caracteres por *token*), reordenados por data da sessão e depois pela posição na sessão, cada um com o prefixo de data. *M11.2:* o limite conta o contexto final, com os separadores `\n\n`; o primeiro chunk que não cabe encerra a montagem.

### 5.3 Configuração

- `OPENROUTER_API_KEY`: obrigatória só para a condição `rag`; ausente, a condição é recusada na partida, sem mexer nas demais.
- Opções de `eval`: `rag` entra em `--conditions`; sem mudança nos padrões existentes. *M11.3:* a chave também vem do `.env` na raiz do repositório (como a da Anthropic; o ambiente vence); `agent` segue obrigatório com `agent_checked` (a mesma chamada ao *harness*), então a rodada se passa `rag,agent,agent_checked,flat_dated` (D-E11-3 lista três; ver o WORKLOG).

### 5.4 Dependências (D-E11-7)

Grupo opcional `rag` no `pyproject.toml` (`numpy`, `scikit-learn`), fora das dependências do plugin; o cliente HTTP usa a biblioteca padrão. Importar o módulo sem o grupo instalado dá erro claro.

### 5.5 Medição e resumo

- Por pergunta e condição: `correct`/`incorrect`, *tokens* lidos, custo por etapa (*embeddings*, leitor, juiz) e **latência** em segundos por etapa (recuperação, leitor, juiz).
- Resumo: acertos por condição e por tipo de pergunta; **pares discordantes** `rag` × `agent_checked` e `rag` × `flat_dated`; intervalo de Wilson de 95%; teste exato de McNemar; custo por resposta e total.
- **Comparação de custo** (D-E11-10): por condição, custo por resposta (média e mediana) e *tokens* lidos; custo de construção da memória por pergunta, mostrado **à parte**, e dois totais por condição, com e sem a construção (só a memória a tem); custo por acerto (total ÷ respostas corretas).
- **Comparação de latência** (D-E11-10): por condição, mediana e p90 da latência por resposta, separada por etapa; a construção da memória fica fora, como no custo. Para o `rag`, medida **sem acerto de cache** de *embeddings* (cache só vale para repetir o ensaio, não para o número reportado) e com a concorrência declarada; chamadas com novas tentativas contam o tempo total.
- **Estrato visto (D-E11-13):** acertos, custo e latência dos *knowledge-update* aparecem numa tabela própria, marcada como “perguntas vistas nas etapas anteriores”; o total geral e os pares discordantes principais usam só as inéditas (13 das 20 e 43 das 50).
- Sem meta de acertos, de custo nem de latência: o resultado é descritivo (D-E11-9).
- *M11.3:* o resumo pareado (`comparison` em `summary.json`, `evaluation/comparison.py`) só existe quando `rag` roda. O juiz é uma chamada por pergunta para todas as condições: seu custo e sua latência ficam à parte, fora dos totais por condição. A construção (extração e `consolidation`) conta para `agent_plain`, `agent`, `agent_checked` e `flat_dated`, só nas perguntas em que a condição respondeu; `compacted` tem a dos resumos; `rag` e `raw_truncated`, nenhuma. O leitor das condições de memória é a chamada inteira ao *harness* (a busca na memória está dentro dele; não há etapa de recuperação separada). O p90 é o posto mais próximo (`ceil(0,9 n)`-ésimo menor); Wilson com z = 1,96; os pares só contam as perguntas em que as duas condições responderam; o custo dos *embeddings* sai da tabela de preços e o informado pela API fica ao lado (`api_cost_usd`).

### 5.6 Segurança e robustez

- Cache de vetores em `<pasta --out>/rag_cache/`, chaveado por hash do texto e do modelo; nenhum segredo nele.
- Erros sem conteúdo do arquivo de dados: só posições, chaves e contagens (regra de `dataset.py`).
- Respostas da API validadas (quantidade e dimensão); divergência interrompe a pergunta.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 — a memória responde melhor que a alternativa | §1, §5.5 | M11.4, M11.5, M11.6 |
| O5 — custo por resposta | §5.5, achados 7, 8 e 11 | M11.3, M11.5, M11.6 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone intermediário (nem a M11.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta, é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill `prd-etapas`, §3).

### M11.1 — Reconhecimento (dados reais, lista de 50 perguntas, custo)

Objetivo: fechar com dados reais o que a §2.2 não mede. Nenhum código de produção; scripts descartáveis fora do repositório, resultados no WORKLOG. A aprovação da M11.1 é a aprovação deste PRD: o código de produção da etapa começa depois dela.

- [x] **M11.1 aprovado** (17/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.1.1** — `longmemeval_m_cleaned.json` localizado (ou baixado) fora do repositório; SHA-256; por pergunta: sessões, caracteres e chunks de 1.200 caracteres na amostra de 170 sessões *achados 12 e 15; `recon_m111.py`*
- [x] **M11.1.2** — Lista das 50 perguntas (D-E11-2): semente fixa, estratos por tipo, sem as já usadas nas E5a–E9; as 20 primeiras já estratificadas e as 30 seguintes completando os estratos das 50; `question_id` registrados na ordem *achados 13 e 14; D-E11-13*
- [x] **M11.1.3** — Ensaio de custo mínimo (≤ US$ 0,05): *embeddings* de poucos chunks pelo `qwen3-embedding-8b`, dimensão e preço por *token* conferidos *achado 16; `emb_smoke.py`, ≈ US$ 0,0002*
- [x] **M11.1.4** — Custo recalculado para a seleção real; ajustes registrados neste PRD (§5, decisões) *achados 15 e 16; D-E11-13*

**Critérios de aprovação**

- [x] Número de chunks e de *tokens* por pergunta medido nas 50 da lista, com o custo projetado para 20 e para 50. *achados 15 e 16*
- [x] Dimensão do vetor e preço do `qwen3-embedding-8b` confirmados pela resposta real da API. *achado 16*
- [x] Lista das 50 perguntas fixada, por tipo, com a semente; as 20 primeiras cobrem os mesmos estratos. *achado 14*
- [x] Todas as decisões D-E11-1 a D-E11-13 decididas pelo responsável. *D-E11-13 decidida em 17/12/2026*
- [x] Nenhuma alteração em `src/` e `tests/`; nenhum dado real nem segredo no repositório. *`git status`: só documentos em `docs/`*

### M11.2 — Módulo de recuperação (`rag.py`, `embeddings.py`)

- [x] **M11.2 aprovado** (17/12/2026, por critérios; de novo em 17/12/2026, por critérios, depois da reabertura) **Reaberto pelo responsável em 17/12/2026:** D-E11-4 revista (rodada com recursivo acima de 2.000) e D-E11-15 decidida mudam o *chunking* e o BM25; correção em `fix(e11)` — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.2.1** — *Chunking* de sessões (§5.2, passo 2), com testes *`test_a_round_up_to_2000_characters_is_one_whole_chunk_with_user_and_assistant`, `test_a_round_over_2000_characters_splits_and_every_part_starts_with_the_user_turn`, `test_a_user_turn_over_400_characters_is_shortened_in_the_header_and_whole_in_the_body`, `test_assistant_turns_before_the_first_user_turn_form_a_round_of_their_own`, `test_the_recursive_split_goes_down_a_level_only_for_the_piece_over_the_limit`*
- [x] **M11.2.2** — BM25 e RRF com os parâmetros do notebook; teste de equivalência contra o cálculo de referência do `scikit-learn` *`test_bm25_scores_equal_the_reference_calculation`, `test_rrf_scores_are_the_hand_calculated_sums_of_weight_over_60_plus_position`, `test_the_bm25_list_keeps_only_chunks_with_a_positive_score_in_score_order`, `test_a_question_with_no_term_in_any_chunk_ranks_by_the_dense_signal_alone`*
- [x] **M11.2.3** — Cliente de *embeddings* com lotes, novas tentativas, validação de dimensão e cache por hash, testado com servidor local falso *`test_texts_go_in_batches_of_64_and_tokens_and_costs_add_up`, `test_transient_failures_are_retried_with_a_growing_wait`, `test_the_second_call_reads_the_cache_and_repeated_texts_are_requested_once`*
- [x] **M11.2.4** — Montagem do contexto (§5.2, passo 6) *`test_the_context_stops_before_the_20000_token_limit`, `test_the_context_is_reordered_by_session_date_then_position_with_the_date_prefix`*

**Critérios de aprovação**

- [x] Testes sem rede e sem chave; mutação para cada regra de integridade (dimensão, ordem do RRF, limite de *tokens*). *`test_a_vector_that_does_not_have_4096_dimensions_is_an_error_and_is_not_cached`, `test_the_bm25_signal_weighs_twice_the_dense_one_in_the_fusion`, `test_the_context_stops_before_the_20000_token_limit`; `mutar.py` com `mutacoes_m11_2.json`: 10 de 10 mortas*
- [x] Cobertura do módulo na meta do `pyproject.toml`; `ruff check` e `ruff format --check` limpos. *`uv run pytest -q -m "not slow"` (total 99,59%; `rag.py` 100%, `embeddings.py` 100%), `ruff check`, `ruff format --check`*
- [x] Importar o módulo sem o grupo `rag` dá erro claro. *`test_importing_rag_without_the_extra_group_says_to_install_it`, `test_importing_embeddings_without_numpy_says_to_install_the_rag_extra`*

### M11.3 — Condição `rag` no `eval` e documentação

- [x] **M11.3 aprovado** (17/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.3.1** — `rag` em `--conditions`, com a etapa de recuperação, custo e *tokens* por etapa, e teto de custo *`test_rag_gets_the_retrieved_context_the_same_reader_and_the_same_judge`, `test_the_embeddings_cost_is_in_the_question_cost_and_in_the_ceiling`, `test_latency_is_recorded_per_stage_in_the_three_conditions`, `test_no_more_than_two_requests_are_in_flight_by_default_and_the_order_is_kept`*
- [x] **M11.3.2** — Resumo pareado (§5.5): pares discordantes, Wilson, McNemar *`test_wilson_of_15_out_of_20_is_the_hand_calculated_interval`, `test_mcnemar_exact_is_the_two_sided_binomial_over_the_discordant_pairs`, `test_the_discordant_pairs_and_mcnemar_use_only_the_main_stratum`*
- [x] **M11.3.3** — README (em inglês e em português) e `--help` atualizados *`test_the_help_of_eval_documents_the_rag_condition_its_key_cache_and_the_round_command`; `README.md` e `README.pt-BR.md`*

**Critérios de aprovação**

- [x] Condições existentes com resultados idênticos aos de antes (teste de regressão). *`test_conditions_without_rag_have_the_same_results_with_or_without_it_beside_them`; `tests/evaluation/test_run.py` sem expectativa alterada*
- [x] `rag` sem `OPENROUTER_API_KEY` é recusada na partida, sem chamada paga. *`test_rag_without_the_openrouter_key_is_refused_at_the_start_without_any_call`*
- [x] Resumo reproduz, a partir de resultados de exemplo, os números do cálculo manual. *`test_correct_answers_by_condition_and_type_with_the_wilson_interval`, `test_the_discordant_pairs_and_mcnemar_use_only_the_main_stratum`, `test_the_knowledge_update_questions_are_a_stratum_of_their_own`*
- [x] Latência por etapa registrada para as 3 condições, com teste de que o tempo da recuperação do `rag` não inclui leitura de cache. *`test_latency_is_recorded_per_stage_in_the_three_conditions`, `test_retrieval_latency_leaves_the_cache_read_out_and_is_null_with_a_cached_vector`*
- [x] Resumo traz custo por resposta, custo por acerto e os dois totais (com e sem construção), conferidos contra o cálculo manual. *`test_cost_per_answer_per_correct_answer_and_the_totals_with_and_without_the_build`, `test_the_summary_separates_the_seen_stratum_and_costs_the_embeddings_in_the_total`*

### M11.4 — Piloto (3 perguntas, `consolidation` em Haiku)

- [x] **M11.4 aprovado** (17/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.4.1** — `eval` real em 3 das 20 primeiras perguntas, com `LLM_MEMORY_CONSOLIDATION_MODEL=claude-haiku-5-5` e leitor e juiz em Sonnet, dentro do teto de D-E11-8. *`summary.json` da rodada1_haiku*

**Critérios de aprovação**

- [x] Saída 0, custo por etapa registrado, custo por pergunta dentro de 20% da projeção da M11.1 para a rodada em Haiku. *`summary.json` da rodada1_haiku: saída 0; US$ 0,5408 por pergunta*
- [x] Contexto do `rag` com no máximo 20 mil *tokens* em todas as respostas. *`estimated_tokens` do `rag` nos `result.json` (máx. 19.911)*
- [x] Nenhuma chave em log, relatório ou cache (busca literal sem exibir o valor). *`grep -rlF` dos dois valores na pasta `rodada1_haiku` e nas saídas: 0 arquivos*

### M11.5 — Rodada 1: 20 perguntas com a `consolidation` em Haiku

- [x] **M11.5 aprovado** (18/12/2026; gasto estimado ≈ US$ 14,2 contra o teto de US$ 13,50: **risco aceito pelo responsável**, achado 24) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.5.1** — `eval` real nas 17 perguntas restantes das 20, retomável, mesma configuração da M11.4, com o teto de D-E11-8 *`summary.json` da rodada1_haiku (20 `result.json`); saídas `m11_5_*` do rascunho*
- [x] **M11.5.2** — Resultado da rodada em §2.4: acertos, pares discordantes, custo e latência por condição (§5.5), com a leitura permitida por 20 perguntas (achado 9) *§2.4 deste PRD*
- [x] **M11.5.3** — Proposta ao responsável para a M11.6: rodar a rodada em Sonnet (custo recalculado pela rodada 1) ou encerrar só com a rodada 1 (D-E11-12), e a ampliação a 50 (D-E11-11)

**Critérios de aprovação**

- [x] 20 perguntas com as 3 condições respondidas e julgadas, ou o motivo de cada falta registrado. *`summary.json`: 20 perguntas, "Not run: none"*
- [x] Gasto da rodada 1, piloto incluído, dentro do teto de D-E11-8. *`summary.json` (US$ 11,0867 gravado, embeddings incluídos); estimativa total no WORKLOG da E11*
- [x] Tabela de custo e de latência por condição preenchida nas 20 perguntas, com a mediana e o p90. *§2.4; `summary.json`; `fase1_latencia.json`*
- [x] Nenhuma chave em log, relatório ou cache. *busca literal dos dois valores na pasta da rodada e nas saídas: 105.675 arquivos, 0 com chave*

### M11.7 — Ampliação a 50 perguntas (Haiku)

Incluída em 17/12/2026 a pedido do responsável (D-E11-11): as 30 perguntas seguintes da lista (§2.3), com a configuração da rodada 1 e em vez da rodada 2 em Sonnet (D-E11-12, não autorizada). Execução como D-E11-18: *embeddings* antes, `eval` em processos escalonados (7 min entre as partidas, 5 min antes de cada retomada), resumo das 50 sem custo.

- [x] **M11.7 aprovado** (18/12/2026; 49 de 50, falta `603deb26` com o motivo, achado 23) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M11.7.1** — `eval` real nas 30 perguntas, na pasta da rodada 1, com o teto de D-E11-11 *29 `result.json` novos na pasta da rodada1_haiku; `603deb26` sem resultado; WORKLOG da E11, entrada M11.7*
- [x] **M11.7.2** — Resultado das 50 em §2.4 (43 inéditas e 7 *knowledge-update* à parte): acertos, pares discordantes, custo e latência por condição *§2.4, bloco “Resultado das 50”; `summary.json`*

**Critérios de aprovação**

- [x] 50 perguntas com as condições respondidas e julgadas, ou o motivo de cada falta registrado. *`summary.json` (49 perguntas, “Not run: none”); falta `603deb26` (extração falhou 5 vezes), motivo no WORKLOG da E11*
- [x] Gasto da ampliação dentro do teto de D-E11-11. *`result.json` das 29 novas: US$ 15,78 gravado; estimativa com as tentativas interrompidas US$ 17,5 a 19,5 (WORKLOG da E11); conferir no painel da Anthropic*
- [x] Nenhuma chave em log, relatório ou cache. *busca literal dos dois valores na pasta da rodada e nas saídas `m11_7_*`: 72.428 arquivos, 0 com chave*

### M11.6 — Rodada 2: Sonnet e encerramento

Só com autorização do responsável depois da M11.5 (D-E11-12). Sem ela, a M11.6 se reduz ao encerramento com os resultados da rodada 1.

- [x] **M11.6 aprovado** (18/12/2026, com a M11.6.1 e a M11.6.2 não feitas: rodada em Sonnet não autorizada) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M11.6.1** — `eval` real nas mesmas 20 perguntas com a `consolidation` em Sonnet (`agent_checked` e `flat_dated`; o `rag` não depende da `consolidation` e reaproveita a rodada 1), em pasta própria, com o teto de D-E11-8 ***Pendente, sem autorização** (responsável, 17/12/2026): rodada em Sonnet não autorizada; no lugar dela, a ampliação a 50 em Haiku (M11.7, D-E11-11); a E11 encerra com a memória medida só com Haiku na `consolidation` (D-E11-12)*
- [ ] **M11.6.2** — Comparação Haiku × Sonnet na memória (pares discordantes, custo, latência) e do `rag` com ambas, em §2.4 ***Pendente, sem autorização** (responsável, 17/12/2026): sem a rodada em Sonnet (M11.6.1)*
- [x] **M11.6.3** — Encerramento: Definition of Done, PRD mãe, merge `--no-ff` e tag

**Critérios de aprovação**

- [ ] 20 perguntas com `agent_checked` e `flat_dated` em Sonnet respondidas e julgadas, ou o motivo de cada falta registrado. ***Pendente, sem autorização** (responsável, 17/12/2026): rodada em Sonnet não autorizada; no lugar dela, a ampliação a 50 em Haiku (M11.7, D-E11-11); a E11 encerra com a memória medida só com Haiku na `consolidation` (D-E11-12)*
- [x] Gasto total das duas rodadas dentro do teto de D-E11-8. *rodada 1 ≈ US$ 14,2 contra 13,50, risco aceito pelo responsável (18/12/2026, achado 24); ampliação ≈ US$ 18,6 contra 20 (D-E11-11)*
- [x] Suíte completa verde no Windows; CI verde. *`uv run pytest -q` (com os lentos), `ruff check`, `ruff format --check`; sem CI no projeto (D23)*
- [x] Definition of Done (§8) assinada pelo responsável. *18/12/2026: “sim”*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M11.1 Reconhecimento | D-E11-1 a D-E11-13 | 0,5 d |
| M11.2 Módulo de recuperação | M11.1 | 1 d |
| M11.3 Condição `rag` no `eval` | M11.2 | 1 d |
| M11.4 Piloto (Haiku) | M11.3 | 0,25 d |
| M11.5 Rodada 1 (Haiku) | M11.4 | 0,25 d (≈ 20 min de execução) |
| M11.7 Ampliação a 50 (Haiku) | M11.5; D-E11-11 | 0,25 d (≈ 2,5 h de execução) |
| M11.6 Rodada 2 (Sonnet) e encerramento | M11.7; autorização (D-E11-12) | 0,5 d (≈ 30 min de execução) |
| **Total** | | **≈ 3,5 dias úteis** |

## 8. Definition of Done da E11

- [x] Todos os critérios de M11.1–M11.6 marcados, com evidência (a M11.6.1 e a M11.6.2 só se a rodada em Sonnet for autorizada). *M11.1 a M11.5 e M11.7 aprovadas; M11.6.1 e M11.6.2 não feitas (rodada em Sonnet não autorizada)*
- [x] A condição `rag` usa só o 1º estágio do notebook, com os parâmetros medidos; nenhum *rerank*. *`test_the_notebook_parameters_do_not_change`; *chunking* por rodada (D-E11-4 revista) e BM25 só com score > 0 (D-E11-15) são as diferenças decididas*
- [x] As condições existentes do `eval` dão os mesmos resultados de antes. *`test_conditions_without_rag_have_the_same_results_with_or_without_it_beside_them`*
- [x] Resultado de 20 perguntas registrado com pares discordantes, intervalos, custo e latência por condição, e a limitação do tamanho da amostra dita junto; lista de 50 e comando da ampliação documentados. *§2.4 (20 e 50 perguntas), §2.3 (lista), README (comando)*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, cache ou histórico git. *busca literal das duas chaves: `git log --all -p` 0, arquivos do repositório fora do `.env` (ignorado) 0, pastas da rodada 0*
- [x] Documentação suficiente para repetir o ensaio sem contexto adicional. *README (condição `rag`, extra, chave, comando); o paralelismo em processos e os *embeddings* antes (D-E11-18) estão descritos no PRD e no WORKLOG, com scripts descartáveis fora do repositório*
- [x] Merge e tag realizados; PRD mãe atualizado.

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E11-1 | O que significa “sem *rerank*”? (achados 1, 2 e 5) | M11.1 | **Proposta**: parar no RRF 2:1 do 1º estágio. Ficam fora o Haiku, a 1ª e a 2ª regressão logística: as regressões pedem treino com gabarito e, com 50 perguntas, restariam 25 por metade. Alternativa: manter só a 1ª regressão, treinada nas sessões de evidência do próprio LongMemEval **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-2 | Quais perguntas, com o conjunto pronto para 50? (achado 9) | M11.1 | **Proposta**: lista de 50 em `longmemeval_m`, 170 sessões com todas as de evidência (D-E9-13), semente fixa, estratificadas pelos 6 tipos mais abstenção, **sem repetir** as usadas nas E5a–E9 (as instruções da memória foram ajustadas sobre elas; ver o PRD da E9, §2.2). Roda-se as 20 primeiras, já estratificadas; as 30 seguintes completam os estratos das 50. Lista fixada antes de rodar **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”)*M11.1:* o *knowledge-update* não tem inéditas; entra como estrato visto (D-E11-13) |
| D-E11-3 | Quais condições entram? (achado 8) | M11.1 | **Proposta**: `rag`, `agent_checked` e `flat_dated`. Fora `compacted` (compactação ≈ US$ 1,6 por pergunta no piloto da E9) e `raw_truncated` (0 de 3 e piso conhecido); `agent_plain` e `agent` não acrescentam nada à pergunta da etapa **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-4 | Como dividir as sessões em chunks? (achado 4) | M11.2 | **Proposta**: 1.200 caracteres (o do notebook), turnos inteiros empacotados, prefixo de data da sessão e papel no turno; sem a heurística de seções e cabeçalhos de e-mail, que não se aplica a conversas **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”). **Reaberta pelo responsável em 17/12/2026** (“o notebook aplica estrutura para a estrutura do documento que o notebook trabalha, veja qual estratégia de chuncking é mais adequada”). Proposta revista (achados 17 a 19), com teto de 1.200 caracteres, **recusada pelo responsável em 17/12/2026** (“não quero chuncking de tamanho fixo. deve ser estrturado ou recursivo, o que se adequar melhor”). **Proposta** (achado 20): *chunking* **estruturado**: chunk = **rodada inteira** (turno do usuário e a resposta do assistente), sem tamanho fixo, com o prefixo de data; só a rodada acima de 4.000 caracteres (1,2% das rodadas) passa pelo divisor **recursivo** (parágrafo, linha, frase), e cada parte repete o turno do usuário (até 400 caracteres). O teto de 4.000 é uma guarda para os poucos casos extremos (máximo 18.064), não um tamanho de corte: a mediana da rodada é 1.956. Alternativa: rodada inteira sem guarda nenhuma (cabe no `qwen3-embedding-8b`, mas a rodada máxima ocuparia ≈ 6 mil dos 20 mil *tokens* do contexto). Confirmar pela busca completa (BM25 + densa + RRF) contra o corte atual nas 20 perguntas: ≈ US$ 0,2, fora do orçamento de D-E11-8; vence a que põe mais turnos de evidência no contexto. Implementação na M11.2 reaberta. **Aprovada pelo responsável em 17/12/2026** (“aprovo rodada inteira com recursivo acima de 4000, d15 e o gasto”), com a medição autorizada; a medição (achado 21) deu 2 evidências de 31 a favor do corte atual: **aguarda a confirmação do responsável** antes da implementação. **Alterado pelo responsável em 17/12/2026:** rodada inteira até 2.000 caracteres, recursivo acima disso (“aprovo rodada com recursivo acima de 2000 e o gasto”); medido: 29 de 31 (achado 22); implementação na M11.2 reaberta |
| D-E11-5 | O que o leitor recebe? (achado 3) | M11.2 | **Proposta**: chunks do topo da fusão até 20 mil *tokens* (faixa de 13 a 34 mil que o `agent_checked` leu na E9), em ordem cronológica e com a data de cada um. A ordem cronológica é a única mudança em relação ao notebook, que só ordena; ajuda perguntas temporais. Alternativa: ordem do *ranking*, sem reordenar **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-6 | Qual índice denso? (achado 6) | M11.2 | **Proposta**: cosseno exato em memória, sem Postgres nem HNSW; o HNSW do notebook foi uma resposta ao tamanho do corpus inteiro (≈ 2,9 milhões de chunks), que aqui não existe **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-7 | Como entram as dependências e o *embedding*? | M11.2 | **Proposta**: grupo opcional `rag` (`numpy`, `scikit-learn`) para o plugin não carregar bibliotecas pesadas; *embeddings* por OpenRouter, como no notebook, com `OPENROUTER_API_KEY` nova no ambiente. Alternativas: BM25 e cosseno só com a biblioteca padrão (mais código, risco de divergir do `CountVectorizer`) **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-8 | Qual o orçamento? (achados 8 e 11) | M11.1 | **Proposta**: rodada 1 (Haiku), piloto incluído, ≤ US$ 12 (≈ US$ 0,4 a 0,55 por pergunta: construção 0,1 a 0,3 + respostas 0,25 + *embeddings* 0,006); rodada 2 (Sonnet) ≤ US$ 42 (≈ US$ 1,9 por pergunta, sem refazer o `rag`), só com autorização depois da M11.5; ampliação às 30 restantes com orçamento próprio em D-E11-11. **A rodada 1 já cabe perto do limite de ≈ US$ 1 por pergunta dos ensaios anteriores, mas o total passa muito dele**; precisa de decisão expressa. Alternativa: parar na rodada 1 **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”); a rodada 2 continua exigindo autorização própria (D-E11-12). **Alterado pelo responsável em 17/12/2026:** rodada 1 até US$ 13,50 (“autorizo”), depois de tentativas perdidas por limite de rampa da Anthropic (D-E11-18) |
| D-E11-9 | Que conclusão 20 perguntas permitem? (achado 9) | M11.1 | **Proposta**: resultado descritivo, sem meta de acertos: tabela pareada, pares discordantes, Wilson de 95% e McNemar exato, dito junto que 20 perguntas só enxergam diferenças de ≈ 30 pontos e 50, de ≈ 15. Qualquer “a memória vence” fica como indício **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-12 | Em que ordem entram a `consolidation` em Haiku e em Sonnet? (achado 11) | M11.5 | **Decidido em 17/12/2026** (responsável: “primeiro vem o teste com haiku”): a rodada com a `consolidation` em Haiku vem **primeiro** (M11.4 e M11.5), por custar ≈ 20 vezes menos. **Proposta** para a rodada seguinte: em Sonnet (M11.6), a configuração medida em todas as etapas anteriores, **só com autorização** do responsável depois de ver a rodada 1, com custo recalculado; sem ela, a E11 encerra com a rodada 1 e dito que a memória foi medida só com Haiku na `consolidation`. Leitor e juiz ficam em Sonnet nas duas rodadas (o juiz já foi medido pior em Haiku, achado 11); resultados em pastas separadas, sem misturar. Compara-se Haiku × Sonnet por pares discordantes, custo e latência (§5.5) |
| D-E11-13 | Como tratar o *knowledge-update*, que não tem pergunta inédita? (achado 13) | M11.1 | **Proposta**: **fora** da lista, como na D-E9-14: nenhuma pergunta desse tipo é inédita, e as instruções e a extração da memória foram ajustadas sobre elas, o que favoreceria a memória. Alternativa: incluir os já vistos num estrato à parte, reportado separado e marcado como visto **Decidido em 17/12/2026 com a alternativa** (responsável: “inclua também o 72 knowledge-update”): entram 3 *knowledge-update* nas 20 e 7 nas 50, sorteados entre os 72 vistos, marcados KU. Como são vistos, o resultado deles **não entra** no total geral nem na comparação principal: é reportado à parte, lido como favorável à memória (§5.5) |
| D-E11-11 | Ampliar de 20 para 50 ao final? (achados 8 e 9) | M11.5 | **Proposta**: não rodar agora; deixar pronto. Fixam-se a lista das 50 e a execução retomável (resultados por pergunta já gravados, sem refazer as 20), e a M11.5 propõe a ampliação com o custo recalculado (≈ US$ 63 pelas 30, medido nas 20) e a leitura do poder (≈ 15 pontos). Rodar exige nova autorização do orçamento, como mudança de escopo **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”). **Ampliação decidida em 17/12/2026** (“amplie para 50”), depois da rodada 1, em Haiku, no lugar da rodada 2 em Sonnet: custo medido ≈ US$ 0,59 por pergunta ⇒ ≈ US$ 18 nas 30, teto de US$ 20 com as tentativas perdidas; milestone M11.7 |
| D-E11-10 | Como comparar custo e latência? (achados 7 e 8) | M11.3 | **Proposta**: custo por resposta, custo por acerto e dois totais (com e sem a construção da memória, que o `rag` não tem); latência por resposta em mediana e p90, por etapa, sem a construção e sem acerto de cache; resultado descritivo, sem meta. Latência depende de rede, limite de taxa e hora do dia: lida como ordem de grandeza **Decidido em 17/12/2026** (responsável aprovou o PRD v1.0: “aprovado”) |
| D-E11-14 | Qual texto se embute para a pergunta? (questão da M11.2) | M11.3 | **Proposta**: manter o formato de instrução do notebook (o `qwen3-embedding-8b` é treinado com `Instruct: <tarefa>\nQuery: <pergunta>` na consulta e os trechos sem prefixo), trocando só a descrição da tarefa, que no notebook fala de documentos internos de empresa, por uma de conversas: `Instruct: Given a question about a user's past conversations with an assistant, retrieve the conversation passages that answer it\nQuery: <pergunta>`. Chunks continuam sem prefixo. Alternativa: o texto do notebook literal (fiel, mas descreve outro corpus) **Decidido em 17/12/2026** (responsável confirmou a proposta: “aprovo d14”) |
| D-E11-15 | Chunks sem nenhum termo da pergunta (score 0 no BM25) entram nos 300? (questão da M11.2) | M11.3 | **Proposta**: **não**: a lista BM25 fica só com score > 0. No notebook o caso não ocorria (o *pool* tinha sempre mais de 300 chunks com termo); aqui, com ≈ 1.850 chunks por pergunta (achado 15) e perguntas curtas sem *stop words*, os chunks de score 0 completariam os 300 na ordem do arquivo (sessões mais antigas primeiro) e votariam no RRF com peso 2, um viés sem relação com a pergunta. A M11.2 seguiu o notebook literal; se aceita, a mudança entra na M11.3 com teste e mutação. Alternativa: manter como no notebook. Proposta **recusada pelo responsável em 17/12/2026** (“paleativa e fraca, o problema é a regra de chuncking”). **Nova proposta** (achado 17): a medição mostrou que o score 0 não vem do *chunking*: com qualquer unidade, 11 a 14 das 20 perguntas têm menos de 300 chunks com termo, e uma não tem nenhum. A regra proposta é a de todo motor lexical: o BM25 devolve só os chunks que casam com algum termo da pergunta (até 300); com nenhum, o sinal BM25 fica vazio e o RRF usa só a densa. Preencher a lista com chunks de score 0 é um artefato do `argsort` do notebook, que lá nunca aparecia. Alternativas: manter o preenchimento do notebook; ou expandir a pergunta (sinônimos, *stop words* mantidas), o que muda o BM25 medido no notebook. **Decidido em 17/12/2026** (responsável confirmou a nova proposta: “aprovo rodada inteira com recursivo acima de 4000, d15 e o gasto”); na medição, recupera 1 evidência no corte atual (achado 21); implementação na M11.2 reaberta |
| D-E11-16 | `agent_checked` pode rodar sem `agent`? (questão da M11.3) | M11.4 | **Proposta**: não mudar: o `eval` exige `agent` junto de `agent_checked` desde a E7, porque as duas saem da mesma chamada ao *harness* (`agent` é a resposta antes da conferência); o comando da rodada fica `--conditions rag,agent,agent_checked,flat_dated`, sem chamada a mais ao leitor; o juiz recebe 4 respostas em vez de 3, e `agent` fica fora da comparação principal (só `rag` × `agent_checked` e `rag` × `flat_dated`). Alternativa: aceitar `agent_checked` sem `agent` (muda a validação e o bloco do *harness*, código da E7) **Decidido em 17/12/2026** (responsável confirmou a proposta: “aprovo d16 e d17”); implementado na M11.3 (`test_rag_without_the_openrouter_key_is_refused_at_the_start_without_any_call` usa o comando da rodada) |
| D-E11-17 | Que instrução o leitor do `rag` recebe? (questão da M11.3) | M11.4 | **Proposta**: uma instrução própria, como a D-E9-15 fez para `compacted` e `raw_truncated`: o `SYSTEM` padrão fala em *memories* e o cabeçalho é `Memories:`, mas o contexto do `rag` são trechos de conversa. Texto: “Answer the user's question using only the conversation excerpts below, retrieved from the user's past sessions and shown in date order. Be brief: one short sentence with the answer. If the excerpts do not contain the answer, say you don't know. When the excerpts contradict each other, the more recent information prevails.”, cabeçalho `Conversation excerpts:`; a regra do mais recente é a mesma de `flat_dated` e `SYSTEM_HISTORY`. Alternativas: o `SYSTEM_HISTORY` como está (fala em “summary of the earlier sessions”, que o `rag` não tem); ou o `SYSTEM` padrão (entregue pelo subagente) **Decidido em 17/12/2026** (responsável confirmou a proposta: “aprovo d16 e d17”); implementado na M11.3 (`test_the_rag_reader_gets_its_own_instruction_and_the_conversation_excerpts_header`) |
| D-E11-18 | Como rodar a rodada 1 em menos de ≈ 14 h? (piloto: 45 a 55 min por pergunta) | M11.5 | **Decidido em 17/12/2026** (responsável aprovou a proposta: “aprovo, limite já aumentado”): três fases. (1) *Embeddings* das 17 perguntas gerados antes, no cache da pasta da rodada, por script descartável com as mesmas funções do `eval` (`chunk_events`, `QUERY_INSTRUCTION`, `Embedder`), 4 pedidos simultâneos; (2) `eval` em 7 processos paralelos, grupos disjuntos na mesma pasta, tetos de US$ 1,75 (3 perguntas) e 1,20 (2), soma 10,05, partidas espaçadas (limite de rampa da Anthropic), sem chamada ao OpenRouter; (3) execução final com as 20, sem custo, para o resumo. A latência do `rag` das 17 é a medida na fase 1 (chamadas de *embeddings* + cálculo local, sem cache, concorrência declarada) e fica em §2.4 e no WORKLOG; no `summary.json` ela sai como `null` (cache). Limites conferidos: Anthropic 10.000 RPM e 5 milhões de ITPM (Haiku 5.5, cabeçalhos da conta), cada processo usa ≈ 60 mil ITPM; OpenRouter sem limite publicado para *embeddings* (achado 21: 5 pedidos contínuos deram HTTP 429) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| O notebook mediu recuperação de documentos empresariais; o desempenho em conversas pode diferir | Mudanças de *chunking* e de contexto registradas como decisões; resultado lido como o dessa configuração, não da arquitetura em geral |
| Gasto acima do previsto (memória de 170 sessões ≈ US$ 1,8 por pergunta) | Teto `--max-cost-usd`, piloto antes, execução retomável (cache por pergunta) |
| Tamanho da amostra não resolve diferenças pequenas | D-E11-9: resultado dito como direcional; a rodada de 20 é exploratória; ampliar para 50 (D-E11-11) ou 100 fica com orçamento próprio |
| Latência variar com rede e limite de taxa do provedor | D-E11-10: mediana e p90, concorrência declarada, leitura como ordem de grandeza |
| Preço ou dimensão do `qwen3-embedding-8b` divergirem do notebook | M11.1.3 confere na resposta real antes de qualquer milestone de código |
| `consolidation` em Haiku piorar a memória, e a E11 encerrar sem a rodada em Sonnet | D-E11-12: a conclusão fica dita como “memória com Haiku na `consolidation`”; a rodada em Sonnet é proposta ao responsável com o custo recalculado; pastas separadas por rodada |
| Perguntas de ajuste (E5a–E9) favorecerem a memória | D-E11-2: perguntas inéditas no total geral; os *knowledge-update*, vistos, ficam à parte (D-E11-13) |
| Chave nova (`OPENROUTER_API_KEY`) vazar em log ou cache | Busca literal em todas as saídas (M11.4, M11.5); cache só com texto e vetores |
