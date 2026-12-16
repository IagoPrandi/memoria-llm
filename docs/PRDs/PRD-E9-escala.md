# PRD E9 — Escala: memória contra compactação num histórico acima da janela

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 15/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E9** (§13.1, nova), objetivos O1, O3 e O5, requisitos RF-22, RF-25 e RF-29 (§7.4), RNF-01 e RNF-05 (§8), §10.1 passo 1, decisões D18, D19 e D22 |
| Pré-requisitos | E0 a E8 concluídas e aprovadas (última: [PRD-E8-sintese-list-heads.md](PRD-E8-sintese-list-heads.md)) |
| Branch | `e9/escala`, criada a partir de `feat/memoria-llm` (tag `e9-escala` no commit de merge) |
| Status | **M9.7 entregue (piloto e M9.7.2), aguardando aprovação e assinatura da DoD** (15/12/2026): nas 3 perguntas `agent_checked` acertou todas, contra 2 de `compacted` e 0 de `raw_truncated`; a meta (a) ficou em 1,27 e 1,45, a (b) estourou em uma resposta (34,0 mil *tokens*) e o gasto foi de US$ 10,99. Antes: **M9.6 concluída e aprovada por critérios** (15/12/2026): `--conditions` no `eval` (no lugar de `scale_conditions`), `answer_session_ids` obrigatória com `--full-sessions`, ajuda da CLI e README com `search_heads` e os limiares, e o ensaio sem custo num histórico sintético de 210 `event`s acima de todos os limiares. Antes: **M9.5 concluída e aprovada** (15/12/2026), com D-E9-15 a D-E9-17 decididas: `compacted` (resumo antes de estourar `COMPACT_AT`, pelo modelo da `consolidation`) e `raw_truncated` (sessões mais recentes inteiras), com o custo dos resumos no teto do `eval` e à parte no `result.json`. Antes: **M9.4 concluída e aprovada por critérios** (15/12/2026): leitura do conjunto por partes, sessões inteiras, `flat_dated` `not_run` acima de `FLAT_LIMIT`, juiz com as condições que rodaram, `result.json` em formato novo e `--sample-sessions`. Antes: **M9.3 concluída e aprovada por critérios** (15/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E9: **“Num histórico muito acima da janela de contexto, a memória responde melhor que um LLM que compacta o próprio contexto, com custo por `event` e por resposta que não cresce com o histórico?”**

A memória serve quando o contexto é grande demais para o modelo; com contexto pequeno, o LLM responde bem sem ela (responsável, 15/12/2026). Da E5a à E8, cada pergunta teve um banco de 2 a 13 sessões, e a alternativa simples sempre coube no *prompt*. Num histórico acima da janela, a alternativa realista de um agente sem memória de longo prazo é a **compactação**: quando o contexto enche, o modelo resume o que veio antes e segue com o resumo e as conversas novas (responsável, 15/12/2026: “precisaria entrar a compactação para ver a alternativa simples em funcionamento”).

Antes de comparar, a memória precisa escalar. O teste descartável com o MemoryAgentBench (achados 1–4) mostrou que hoje ela bate na mesma parede que a alternativa: a chamada 1 da `consolidation` e o `list_heads` mandam **todos** os `head`s. Projetado para as ≈ 500 sessões do `longmemeval_m`, o `list_heads` passaria de 120 mil *tokens* por turno e a ingestão custaria ≈ US$ 50 por pergunta (achado 9). Ao fim deste PRD:

```
llm-memory eval --dataset <longmemeval_m_cleaned.json> --question-ids … --max-cost-usd …
# condições: agent, agent_checked (memória), compacted, raw_truncated, flat_dated
```

1. **Limitar** a chamada 1 da `consolidation` aos `head`s achados por busca textual (FTS5 do SQLite, em memória);
2. **Buscar** na leitura: `search_heads(query)` no *harness* e no MCP; a lista inteira só até um limite de `head`s;
3. **Comparar** com a compactação (`compacted`) e com o contexto truncado (`raw_truncated`), com a mesma entrada da memória;
4. **Medir** O1 e O5 numa amostra do `longmemeval_m`: 170 sessões por pergunta, com todas as de evidência (≈ 600 mil *tokens*, ≈ 3 vezes o orçamento de contexto de 200 mil; D-E9-12, D-E9-13).

A E9 **não** faz *prompt caching*, busca por *embeddings* nem melhora a decisão da `consolidation` (D-E9-8).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 15/12/2026 | Consequência para este PRD |
|---|---|---|
| E8 | Concluída: `list_heads` com síntese, `agent_checked` 15 de 15 em perguntas inéditas, US$ 0,17 por pergunta com 10 distratores | Base de comparação do custo por resposta |
| Avaliações E5a–E8 | Um banco por pergunta, 2 a 13 sessões, ≤ ≈ 70 `head`s; só as falas do usuário | Nunca mediram o caso para o qual a memória existe |
| Teste descartável MemoryAgentBench | Fases 1 e 2 no WORKLOG (15/12/2026); US$ 5,74 | Achados 1–4, 10 e 11 |
| RNF-01 | Só Python e SQLite da biblioteca padrão | Busca por FTS5, sem dependência nova (achado 7) |
| RNF-05 | `list_heads()` em até 1 s com 5.000 `head`s | Vale também para `search_heads` |
| Esquema | v4, sem migração (D-E8-2) | Índice em memória não muda o esquema (D-E9-1) |

### 2.2 Medições sem custo e do teste descartável (15/12/2026)

Fonte: teste descartável no MemoryAgentBench, contexto `longmemeval_s*` (linha 17 do `Accurate_Retrieval`), 100 de 111 sessões num banco só, 10 perguntas inéditas (WORKLOG, entradas “Teste descartável: MemoryAgentBench”); depois, só leitura do banco e do arquivo, scripts no rascunho (`mab/measure.py`, `mab/measure_search.py`), sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Empate com ≈ 100 sessões** | `agent` 9/10, `agent_checked` 9/10, `flat_dated` 9/10, rótulos idênticos; limite do *harness* nunca atingido | Com ≈ 100 sessões a `flat_dated` ainda cabe (achado 4): o teste não separa as condições |
| 2 | **`consolidation` cresce com os `head`s** | Custo por `event`: US$ 0,0086 (até 62 `head`s), 0,0149 (até 221), 0,0279 (até 432), 0,0401 (até 539); entrada da chamada 1 de 3,4 mil para 18,9 mil *tokens*; 97% dos US$ 2,53 da ingestão. Causa: `find_candidates` devolve todos os `head`s consolidados ([candidates.py:84](../../src/llm_memory/consolidation/candidates.py#L84)) | §5.2; D-E9-2 |
| 3 | **Leitura carrega a lista inteira a cada turno** | `list_heads` com 539 `head`s: 88 mil caracteres (≈ 25 mil *tokens*, ≈ 47 por `head`); `agent_checked` 115 mil *tokens* de entrada e US$ 0,233 por resposta (E8, 64 `head`s: 20 mil e US$ 0,044) | §5.3; D-E9-3 |
| 4 | **Tamanho da `flat_dated`** | 597 `memory`s, ≈ 6 por sessão; contexto de 112 mil caracteres (≈ 42 mil *tokens*, ≈ 70 por `memory`); US$ 0,085 por resposta | No `_m`, ≈ 210 mil *tokens* só das falas do usuário: no limite da janela (D-E9-5) |
| 5 | **Busca acha os alvos da `consolidation`** | FTS5 (bm25), consulta com `title` e `excerpts` da `memory` nova, entre as criadas antes dela: alvo de 58 decisões (31 `merge`, 25 `supersede`, 2 `late_event`) no 5º lugar ou antes em 56, no 20º ou antes em 57, no 30º ou antes em 58 | Candidatos por busca (D-E9-2) |
| 6 | **Busca única pela pergunta não basta** | Consulta com o texto da pergunta entre 539 `head`s: os `head`s que o agente abriu ficam até o 27º lugar em 8 de 10 perguntas; em `eeda8a6d` (“quantos peixes nos dois aquários”) 3 de 4 ficam fora (nenhuma palavra em comum com as espécies), em `2ce6a0f2` 1 de 4 | A busca é uma ferramenta do agente, com várias consultas (§5.3; D-E9-4) |
| 7 | **FTS5 em memória é barato** | SQLite 3.53.1 com FTS5; índice de 5.000 documentos montado em 0,12 s, consulta em 0,2 ms; 25.000 documentos: 0,73 s e 0,6 ms | Índice montado a cada operação (D-E9-1); cumpre o RNF-05 |
| 8 | **`longmemeval_m` não cabe na memória do processo** | `longmemeval_m_cleaned.json` com 2,7 GB (Hugging Face, `xiaowu0162/longmemeval-cleaned`); a máquina tem 15,5 GB de RAM; `load_dataset` faz `json.loads` do arquivo inteiro | Leitura por partes (§5.5) |
| 9 | **Sem a E9, a memória não roda no `_m`** | Projeção dos achados 2 e 3 para ≈ 500 sessões (≈ 2.700 `head`s): `list_heads` ≈ 127 mil *tokens* por turno; chamada 1 da `consolidation` ≈ 95 mil *tokens* por `event` no fim; ingestão ≈ US$ 50 por pergunta | Busca antes do ensaio (M9.2, M9.3) |
| 10 | **Erro de decisão, não de escala** | `7527f7e2`: `supersede` de uma bolsa de US$ 800 por outra, da Gucci, de US$ 1.200 (compras diferentes); as três condições erram | Fora do escopo (D-E9-8) |
| 11 | **O usuário fala 10% do histórico** | Nas 111 sessões: falas do usuário 160.634 caracteres, do assistente 1.372.562 (89,5%); ≈ 13.800 caracteres por sessão | Só com as falas do usuário, o `_m` tem ≈ 200 mil *tokens*, perto da janela; com as sessões inteiras, ≈ 1,5 milhão. A entrada das condições é decisão (D-E9-9) |
| 12 | **Custo previsto por pergunta na amostra** (estimativa, a confirmar na M9.1) | 170 sessões inteiras: extração ≈ US$ 0,06 (Haiku); `consolidation` com candidatos limitados ≈ US$ 1,5 a 3,4 (US$ 0,009 a 0,02 por `event`, conforme as `memory`s que o texto do assistente gerar); compactação ≈ US$ 1,70 (≈ 4 resumos de ≈ 160 mil *tokens*, Sonnet); respostas e juiz ≈ US$ 1. No `_m` inteiro (≈ 500 sessões): ≈ US$ 11 a 20 | **≈ US$ 4 a 6 por pergunta**; piloto com teto previsto de ≈ US$ 7, fixado na aprovação da M9.1 (D-E9-6) |
| 13 | **Tamanho da amostra** (estimativa) | Sessão inteira ≈ 13.800 caracteres, ≈ 3.500 *tokens* (achado 11). Com `COMPACT_AT` de 150 mil: 115 sessões ≈ 400 mil *tokens* (2 vezes o orçamento, ≈ 2 compactações); 170 ≈ 600 mil (3 vezes, 3 a 4); 500 ≈ 1,5 milhão (7 vezes, ≈ 10) | D-E9-13: 170 sessões; menos compactações que o `_m` inteiro, diferença esperada menor (§10) |

### 2.3 Medições da M9.1 (15/12/2026)

Fonte: `longmemeval_m_cleaned.json` (SHA-256 `9d79e552…ee495f`, 2.737.100.077 bytes) lido por partes num script descartável (`recon_m91/recon.py`); API de modelos; extração paga de 10 sessões (`recon_m91/extract_test.py`, US$ 0,0229 de US$ 0,20).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 14 | **Janela de 1 milhão nos dois modelos** | API de modelos: `claude-sonnet-5-5` e `claude-haiku-5-5` com `max_input_tokens` 1.000.000 e `max_tokens` 128.000 | Orçamento de 200 mil (D-E9-12) como parâmetro do teste; `COMPACT_AT` de 150 mil coincide com o gatilho padrão da compactação do servidor da API |
| 15 | **Leitura por partes cabe na memória** | 500 perguntas lidas com pico de 85,2 MB (`tracemalloc`), decodificação incremental da lista JSON | §5.5 viável só com a biblioteca padrão |
| 16 | **Tamanho do `_m`** | 460 a 490 sessões por pergunta (mediana 476); mediana de 602 mil caracteres do usuário e 4,23 milhões do assistente (usuário 12,5%); ≈ 1,6 milhão de *tokens* por pergunta (caracteres ÷ 3) | Confirma os achados 9 e 11 |
| 17 | **Amostra de 170 sessões** | Mediana de 586 mil *tokens* e 4 compactações por pergunta (simulação de §5.6) | Confirma o achado 13 |
| 18 | **Nenhum *knowledge-update* inédito** | Os 72 *knowledge-update* respondíveis aparecem nos documentos da E5a à E8; inéditas com a última evidência antes de 2 ou mais compactações: 46 *multi-session*, 34 *temporal-reasoning*, 40 *single-session-user* | O ensaio mede a retenção de detalhes, não a troca de valor (O1 no sentido estrito fica para depois, D-E9-14) |
| 19 | **O texto do assistente não multiplica as `memory`s** | 10 primeiras sessões da amostra de `1e043500`: inteiras 59 `memory`s, 102 mil caracteres, US$ 0,0152; só usuário 62, 12 mil, US$ 0,0077; nenhuma descartada | Piloto ≈ US$ 4,2: extração ≈ 0,26 (US$ 0,0015 por sessão); `consolidation` ≈ 1,5 a 2,0 (≈ 1.000 `memory`s, candidatos limitados); compactação ≈ 1,60; respostas ≈ 0,83 (`flat_dated` ≈ 71 mil *tokens*, cabe no orçamento) |

## 3. Escopo

**Dentro**
- Busca textual em memória sobre os `head`s, com bm25 (§5.1).
- Chamada 1 da `consolidation` só com os `head`s achados pela busca, mais os de `title` igual; com poucos `head`s, todos, como na E8 (§5.2).
- `search_heads(query, limit)` no *harness* e no MCP; lista inteira só até o limite de D-E9-3 (§5.3, §5.4).
- `eval` no `_m`: leitura por partes, entrada das sessões conforme D-E9-9, `flat_dated` `not_run` acima do limite, juiz com o número de condições que rodaram (§5.5).
- Condições `compacted` e `raw_truncated` (§5.6).
- Amostra de sessões por pergunta do `_m` (§5.5, D-E9-13) e ensaio nela (M9.7).

**Fora**
- *Prompt caching*, busca por *embeddings* e melhora da decisão da `consolidation` (achado 10; D-E9-8).
- Trocar o modelo da `consolidation` (D18) ou compactar com outro modelo que não o dela (D-E9-10).
- Executar o contexto bruto inteiro: não cabe; só o tamanho é registrado.
- Mudar o esquema (v4 continua; D-E9-1).

## 4. Princípios

1. **Nenhuma chamada recebe uma lista que cresce com o histórico.** A entrada da chamada 1 da `consolidation` e a de cada turno de leitura têm teto fixo, independente do número de `head`s.
2. **Banco pequeno se comporta como na E8.** Abaixo dos limiares, as mensagens são idênticas às de hoje; os resultados da E5a à E8 continuam valendo sem novo ensaio pago.
3. **O conteúdo do *dataset* não muda.** Sessões e gabarito como o arquivo traz; a amostra só escolhe quais perguntas rodam e quais sessões entram, sempre com todas as de evidência (D-E9-13).
4. **A alternativa é a realista e tem as mesmas condições.** Todas as condições recebem a mesma entrada (D-E9-9) e o mesmo orçamento de contexto (D-E9-12); a compactação não conhece a pergunta, como a ingestão da memória, e usa o mesmo modelo da `consolidation`.
5. **O índice é derivado.** Montado dos dados do SQLite a cada operação; nunca é gravado, então não entra na `recovery` nem no `check`.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── search.py                     índice FTS5 em memória e consulta bm25 (novo)
├── consolidation/candidates.py   find_candidates com busca (§5.2)
├── read/reader.py                search_heads (§5.3)
├── harness.py                    ferramenta search_heads, limiar da lista inicial, instruções
├── mcp_server.py                 ferramenta search_heads (§5.4)
└── evaluation/
    ├── dataset.py, run.py, judge.py  leitura por partes, entrada das sessões, not_run, juiz com N condições (§5.5)
    └── compaction.py              condições compacted e raw_truncated (§5.6, novo)
```

Nomes indicativos; cada responsabilidade com testes próprios.

### 5.2 Candidatos da `consolidation` (`consolidation/candidates.py`) — §10.1 passo 1

- Conjunto elegível: os `head`s consolidados sem `trigger` de nenhum `event` do lote (regra atual, `consolidated_heads`, RF-15).
- Até `K_PER_NODE × 3` elegíveis (D-E9-2), todos, como na E8.
- Acima disso: para cada `memory` nova do lote, consulta com as palavras do `title` e dos `excerpts` (minúsculas, alfanuméricas, 3 ou mais letras, sem palavras vazias; termos entre aspas, unidos por `OR`), os `K_PER_NODE` primeiros por bm25; união dessas listas mais os elegíveis de `title` igual ao de alguma `memory` nova (*collision* primeiro, §10.1); ordem por `id`, como hoje.
- Sem nenhum resultado: lista vazia, e a `memory` vira `new_root` (comportamento atual quando nada se relaciona).
- Documento indexado de cada `head`: `title`, `description`s e `excerpts` dos seus `trigger`s.
- *M9.2:* palavras vazias = lista curta de inglês, constante `STOPWORDS` em `search.py` (artigos, preposições, pronomes e auxiliares de 3 ou mais letras); termos sem repetição; consulta sem termo válido levanta `EmptyQueryError` (a `find_candidates` a trata como nenhum resultado da busca; a M9.3 a tornará erro de ferramenta); empate de bm25 desempata pelo menor `id`. Os documentos vêm de uma só consulta (`Store.head_triggers`), pois um `triggers_of` por `head` levava 1,5 s com 5.000.

### 5.3 Leitura no *harness* (`harness.py`, `read/reader.py`) — RF-22, RF-29

- Até `LIST_LIMIT` `head`s (D-E9-3), a primeira mensagem traz o `list_heads` inteiro, como na E8.
- Acima: a primeira mensagem diz quantos `head`s há e não traz a lista; o agente usa `search_heads`.
- `search_heads(query, limit)`: `limit` padrão 20, máximo 50 (D-E9-4); devolve, em ordem de bm25, as mesmas entradas do `list_heads` (`id`, `title`, `previous`, `description`s com a marca `[paraphrase]`); consulta sem termo válido devolve erro de ferramenta.
- Instruções: buscar várias vezes, com palavras da pergunta e com nomes concretos que a resposta pode usar (itens, lugares, pessoas), antes de concluir que não há registro (achado 6). Texto exato fixado na M9.3.
- *M9.3:* a requisição inteira do *harness* fica idêntica à da E8 até `LIST_LIMIT` `head`s (`SYSTEM`, `TOOLS` com só `open_memory` e `open_event`, primeira mensagem). Acima dele, a primeira mensagem é «Today is <data>.», linha em branco, «The memory has <n> heads.», linha em branco, «Question: <pergunta>» (nenhuma entrada), `TOOLS` ganha `search_heads` (`query` string, `limit` inteiro opcional) e o `SYSTEM` ganha, depois de `READER_SYSTEM` e `INSTRUCTIONS` (que não mudam), o texto de `SEARCH_INSTRUCTIONS` (`harness.py`), fixado assim: «This memory has too many heads to list: the first message gives only their number, not the heads. Find the heads with search_heads(query, limit): it returns the heads whose title or triggers best match the words of the query, best first, in the format list_heads would use (id, title, triggers, previous); limit is 20 by default and 50 at most. The search matches words, not meaning, and a head that shares no word with the query is not returned. So search several times before you conclude that nothing is recorded: with words of the question, and with the concrete names the answer may use (items, places, people, brands, species, titles). For counts, totals or lists, search for each name that could count and ask for 50 results. Then open the candidates with open_memory, as above.» `search_heads` indexa todos os `head`s (`pending` incluídos), com o mesmo documento da `consolidation` (`head_documents`, em `search.py`); `limit` não inteiro ou fora de 1 a 50 também é `ReadError`.

### 5.4 MCP (`mcp_server.py`) — RF-25

`search_heads` exposta com os mesmos argumentos e retorno; `list_heads` continua (RF-25), com a descrição indicando `search_heads` para memórias grandes.

### 5.5 Avaliação em escala (`evaluation/dataset.py`, `run.py`, `judge.py`) — O1, O5

- `load_dataset` lê os registros um a um (decodificação incremental da lista JSON, biblioteca padrão), calcula o SHA-256 no mesmo passo e só guarda as perguntas pedidas e as da seleção padrão; erros continuam sem conteúdo.
- Amostra (D-E9-13): com `--sample-sessions N`, por pergunta, todas as sessões de `answer_session_ids` mais as demais sorteadas com semente fixa pelo `question_id` até N, em ordem de data; os `id`s das sessões que entraram vão para o `result.json`. Sem a opção, todas as sessões.
- Texto do `event`: conforme D-E9-9. Com as sessões inteiras, cada turno vira `User: …` ou `Assistant: …`, na ordem; o `longmemeval_oracle.json` das etapas anteriores continua com as falas do usuário (resultados comparáveis).
- `flat_dated`: estimativa de *tokens* da mensagem (caracteres ÷ 3, conservadora); acima de `FLAT_LIMIT` (D-E9-5), `not_run`, sem chamada.
- Juiz: recebe só as respostas das condições que rodaram (rótulos `A`, `B`, … em ordem sorteada pelo `question_id`); `not_run` não vai ao juiz. Texto do juiz igual ao da E8, exceto o número de respostas.
- `result.json` registra, por pergunta, o tamanho do contexto bruto (caracteres e *tokens* estimados), o número de `head`s e, por condição, o custo; formato novo, o anterior não se mistura nem se migra (como D-E8-15).

- *M9.4:* a escolha entre falas do usuário e sessões inteiras é a opção `--full-sessions` do `eval` (padrão desligado: o *oracle* fica idêntico); `--sample-sessions N` é o da D-E9-13. Os `event`s são montados na leitura, então as duas opções são parâmetros do `load_dataset` (`full_sessions`, `sample_sessions`, guardados no `Dataset`); `run_eval` as lê do `Dataset`, grava no `result.json` e recusa retomar uma pasta com outra opção. Não se combinam com `--distractors` (as distratoras do `_s` são só falas do usuário).
- *M9.4:* `load_dataset(question_ids=…)` guarda as pedidas e as de `default_ids`, mas valida todos os registros (mesmos erros e posições). Registro acima de `MAX_RECORD` (2²⁸ caracteres) é recusado como arquivo fora do formato, em vez de encher a memória.
- *M9.4:* amostra: `N` inteiro positivo; recusa, com erro e sem descartar evidência, se `answer_session_ids` falta, cita sessão fora do `haystack` ou há mais sessões de evidência que `N`; `N` maior que o `haystack` mantém todas. Semente: `random.Random(f"{question_id}:sample")` (SHA-512 do texto, estável entre processos e plataformas). `older` da evidência é a primeira sessão de `answer_session_ids` em ordem de data (na *oracle* é a primeira sessão, como antes; no `_m` a primeira do arquivo raramente é de evidência).
- *M9.4:* `FLAT_LIMIT = 200_000` *tokens*, estimados como ⌈caracteres ÷ 3⌉ da mensagem inteira do leitor; `not_run` só com a estimativa acima do limite. Condição `not_run` no `result.json`: `status`, `answer` e `label` nulos, `calls`, *tokens* e custo zero, `estimated_tokens`; no resumo, `not_run` por condição e as médias de *tokens* e de custo por resposta só das que rodaram. Juiz: `assignment(question_id, conditions)` sorteia só entre as que rodaram (com as quatro é o sorteio da E8); `system_for(n)` e `schema_for(n)` mudam só o número de respostas.
- *M9.4:* `result.json` ganha `full_sessions`, `sample_sessions`, `session_ids` (as sessões que entraram, em ordem de data) e `raw_context` (`chars`, `tokens`); `heads` e o custo por condição (`conditions.<c>.cost_usd`) já existiam, e cada condição ganha `status` (`answered` ou `not_run`). A ausência de qualquer uma das quatro chaves novas é o formato anterior: erro, sem migração.

- *M9.6:* `--conditions` (D-E9-16) é uma lista separada por vírgulas; o padrão é `CONDITIONS` (as 4 da E8). `run_eval(conditions=…)` substitui `scale_conditions`: nomes distintos e entre `ALL_CONDITIONS`, e sempre com `agent` e `agent_checked`, que saem da mesma chamada ao *harness* (proposta do implementador, a confirmar). Sem `agent_plain`, o resumo traz `changes.agent_plain_to_agent` e `objective` nulos e a tabela diz `Objective O1: not measured`. Retomar uma saída com outras condições é erro (`other conditions`). `--full-sessions` exige `answer_session_ids` em todo registro do arquivo (D-E9-17), com a mensagem `record N lacks the keys: answer_session_ids`.

### 5.6 Compactação e contexto truncado (`evaluation/compaction.py`) — alternativa simples

**`compacted`** (D-E9-10):
- As sessões entram em ordem de data, com a mesma entrada da memória (D-E9-9), cada uma precedida de `Session date: <data>`.
- O contexto acumulado é `[resumo anterior] + sessões desde o resumo`. Antes de acrescentar uma sessão que faria o contexto passar de `COMPACT_AT` *tokens* (estimados), uma chamada ao modelo da `consolidation` gera o resumo novo a partir do contexto acumulado, com no máximo `SUMMARY_MAX` *tokens* de saída; o resumo substitui tudo e a sessão entra depois dele.
- *Prompt* do resumo (fixo, em inglês, RNF-07), proposto: *“You are compacting a long conversation history between a user and an assistant so that it can be continued later. You do not know what will be asked. Write a summary that keeps every fact the user shared about themselves and their life: names, places, dates, amounts, quantities, durations, purchases, events, preferences, and every change to a fact (old value, new value, and when). Keep facts from the earlier summary unless the newer sessions change them. Be dense and factual; no commentary.”*
- A compactação roda uma vez por pergunta, antes de qualquer resposta, e não conhece a pergunta; na resposta, o modelo recebe o último resumo, as sessões depois dele, a data da pergunta e a pergunta, com o `SYSTEM` da `flat_dated` sem a frase das memórias.
- Custo registrado à parte (compactação e resposta).
- *M9.5:* `compact` não recebe a pergunta; o resumo sai em JSON (`{"summary": …}`), pois o cliente só tem `complete_json`, e `complete_json` ganhou `max_tokens` opcional (o resumo usa `SUMMARY_MAX`; padrão `MAX_TOKENS`). Resumo cortado pelo limite é `LLMError` (a pergunta é refeita), nunca texto cortado. Sessão que sozinha passa de `COMPACT_AT` é `CompactionError`, vira `EvalError` com o `id` da pergunta. Resumo só se há sessões pendentes; o limite vale para o contexto inteiro (resumo mais sessões), no mesmo `÷ 3`. SYSTEM próprio do histórico (D-E9-15), no lugar do da `flat_dated` sem a 1.ª frase; o rótulo da mensagem é `Conversation history:`. `compacted` e `raw_truncated` só rodam com `scale_conditions` no `run_eval` (sem opção de linha de comando ainda). O `result.json` ganha `compaction` (chave obrigatória em `SCALE_KEYS`: formato anterior é recusado), e `cost_usd` da pergunta inclui os resumos.

**`raw_truncated`** (D-E9-11): as sessões mais recentes que cabem em `COMPACT_AT` *tokens*, em ordem de data, sem resumo; mesma mensagem de resposta da `compacted`.

### 5.7 Segurança e robustez

- A consulta FTS5 recebe só termos alfanuméricos entre aspas: nenhum operador vindo da consulta chega ao `MATCH`.
- O índice existe só durante a operação; nenhuma escrita nova no banco.
- Teto de custo do `eval` conferido também antes de cada resumo da compactação.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| §10.1 passo 1 (comparar com os `head`s): só os achados pela busca | §5.2 | M9.2 |
| RF-22 `list_heads` / O3 leitura por seleção: `search_heads` | §5.3 | M9.3 |
| RF-25 servidor MCP | §5.4 | M9.3 |
| RF-29 *harness* com conferência | §5.3 | M9.3 |
| RNF-01 biblioteca padrão; RNF-05 até 1 s com 5.000 `head`s | §5.1, achado 7 | M9.2, M9.3 |
| O1 (D22) contra a compactação; O5 em histórico grande | §5.5, §5.6, D-E9-7 | M9.4, M9.5, M9.7 |
| D19 orçamento | D-E9-6 | M9.1, M9.7 |
| Critério de saída E9: custo da memória limitado; `agent_checked` ≥ `compacted` no `_m` | §4, D-E9-7 | M9.7 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone intermediário (nem a M9.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta, é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no WORKLOG/commit.

### M9.1 — Reconhecimento (`longmemeval_m`, posição da evidência, entrada das sessões)

Objetivo: fechar com o arquivo real o que a §2.2 estima (achados 8, 11 e 12). Nenhum código de produção; scripts descartáveis no rascunho. Único custo: a medição da M9.1.4, dentro do orçamento de D-E9-6. A aprovação da M9.1 é a aprovação deste PRD: o código de produção da etapa começa depois dela.

- [x] **M9.1 aprovado** (15/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.1.1** — `longmemeval_m_cleaned.json` baixado fora do repositório, lido por partes (pico de memória registrado); SHA-256; por pergunta: sessões, caracteres do usuário e do assistente — *achados 15 e 16; `recon_m91/recon.json`*
- [x] **M9.1.2** — Por pergunta inédita: amostra de 170 sessões sorteada como em §5.5, posição das sessões de evidência nela e quantas compactações ficariam entre elas e a pergunta, com `COMPACT_AT` de D-E9-10 — *achados 17 e 18; proposta na D-E9-6*
- [x] **M9.1.3** — Janela de entrada do modelo de resposta conferida na documentação (pelo menos o orçamento de D-E9-12) — *achado 14*
- [x] **M9.1.4** — Extração (Haiku) de 10 sessões do `_m` inteiras e só com as falas do usuário: `memory`s por sessão e custo, para fechar o achado 12 (teto de D-E9-6) — *achado 19; US$ 0,0229*
- [x] **M9.1.5** — Proposta das 3 perguntas do ensaio (1 piloto), com custo recalculado; ajustes registrados neste PRD — *D-E9-6 (perguntas e teto do piloto) e D-E9-14*

**Critérios de aprovação**

- [x] Custo do piloto recalculado com as sessões reais e a medição da M9.1.4. — *achado 19: ≈ US$ 4,2*
- [x] Pelo menos 1 das perguntas propostas com evidência antes de pelo menos 2 compactações. — *as 3 com 4 compactações depois da última evidência*
- [x] Nenhum dado do `_m` nem segredo dentro do repositório. — *arquivo e bancos só no rascunho; `git status` sem arquivo novo*

### M9.2 — Busca em memória e candidatos da `consolidation`

- [x] **M9.2 aprovado** (15/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.2.1** — `search.py`: índice FTS5 em memória dos `head`s, termos da consulta (§5.2) e ordem por bm25 — *test_search_orders_by_bm25_breaks_ties_by_id_and_respects_the_limit*
- [x] **M9.2.2** — `find_candidates` com busca acima do limiar de D-E9-2 e `title` igual sempre incluído — *test_above_the_threshold_each_new_memory_gets_at_most_k_per_node_by_bm25*

**Critérios de aprovação**

- [x] Com até o limiar, a mensagem da chamada 1 é idêntica à da E8. — *test_up_to_the_threshold_every_eligible_head_is_a_candidate_even_if_unrelated*
- [x] Acima dele, a chamada 1 recebe no máximo `K_PER_NODE` por `memory` nova, mais os de `title` igual. — *test_above_the_threshold_each_new_memory_gets_at_most_k_per_node_by_bm25*
- [x] `head` de `title` igual entra mesmo sem aparecer na busca (mutação). — *test_a_head_with_the_same_title_enters_even_if_the_search_does_not_return_it*
- [x] Irmãs do lote continuam fora dos candidatos (RF-15; mutação). — *test_above_the_threshold_the_siblings_of_the_batch_stay_out*
- [x] Busca com 5.000 `head`s em até 1 s (RNF-05), em teste marcado como lento. — *test_the_search_over_5000_heads_takes_at_most_one_second*
- [x] Lint, formatação e suíte rápida verdes; cobertura ≥ 90%. — *`ruff check`, `ruff format --check`, `pytest -m "not slow"`*

### M9.3 — `search_heads` no *harness* e no MCP

- [x] **M9.3 aprovado** (15/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.3.1** — `search_heads` no `reader`, com as entradas do `list_heads` e os limites de D-E9-4 — *`test_search_heads_returns_the_list_heads_entries_in_bm25_order`, `test_search_heads_limit_defaults_to_20_and_the_cap_is_50`, `test_search_heads_refuses_a_limit_outside_1_to_50`*
- [x] **M9.3.2** — *Harness*: ferramenta, limiar `LIST_LIMIT` da lista inicial e instruções novas (texto fixado aqui) — *`test_above_the_list_limit_the_first_message_has_only_the_count_and_search_is_offered`, `test_search_heads_in_the_harness_returns_the_entries_of_the_list_in_both_phases`*
- [x] **M9.3.3** — MCP: `search_heads` exposta; descrição de `list_heads` atualizada — *`test_search_heads_returns_the_list_heads_entries_best_first_and_honours_the_limit`, `test_a_client_receives_the_new_instructions_and_read_tool_descriptions`*

**Critérios de aprovação**

- [x] Com até `LIST_LIMIT` `head`s, a primeira mensagem do *harness* é idêntica à da E8. — *`test_up_to_the_list_limit_the_request_is_the_one_of_e8` (150 `head`s)*
- [x] Acima dele, a primeira mensagem não traz nenhuma entrada de `head`. — *`test_above_the_list_limit_the_first_message_has_only_the_count_and_search_is_offered` (151 `head`s)*
- [x] Consulta sem termo válido devolve erro de ferramenta. — *`test_a_query_without_a_valid_term_is_a_read_error`, `test_a_wrong_search_is_an_error_result_and_the_loop_continues`, `test_each_expected_error_reaches_the_client_as_a_tool_error_with_its_message[search]`*
- [x] Nenhum operador do FTS5 vindo da consulta chega ao `MATCH` (mutação). — *`test_no_fts5_operator_of_the_query_reaches_the_match`; mutação: `mutacoes_m9_3.json`, regra 1 morta*
- [x] Lint, formatação e suíte rápida verdes; cobertura ≥ 90%. — *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M9.4 — Avaliação em escala

- [x] **M9.4 aprovado** (15/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.4.1** — `load_dataset` por partes, com o mesmo SHA-256 e os mesmos erros de formato — *`test_reading_in_small_blocks_gives_the_same_dataset_and_sha256`, `test_a_file_that_is_not_valid_json_is_refused_in_any_block_size`, `test_a_file_far_larger_than_the_peak_memory_is_read_one_record_at_a_time` (`slow`)*
- [x] **M9.4.2** — Texto do `event` conforme D-E9-9 (`User:`/`Assistant:` com as sessões inteiras) — *`test_full_sessions_make_the_event_text_the_whole_session_and_the_default_stays_user_only`, `test_full_sessions_ingest_the_whole_session_and_the_result_records_the_option`*
- [x] **M9.4.3** — `flat_dated` `not_run` acima de `FLAT_LIMIT`; juiz com as condições que rodaram — *`test_flat_dated_above_the_limit_is_not_run_and_makes_no_call`, `test_the_judge_gets_only_the_conditions_that_ran_under_labels_a_to_c`, `test_the_summary_counts_not_run_apart_and_averages_only_what_ran`*
- [x] **M9.4.4** — Tamanho do contexto bruto, número de `head`s e custo por condição no `result.json` — *`test_result_json_records_the_raw_context_the_sessions_the_heads_and_the_cost_by_condition`, `test_the_summary_averages_sessions_and_raw_context_and_shows_the_session_option`*
- [x] **M9.4.5** — Amostra de sessões (`--sample-sessions`, D-E9-13), com as de evidência sempre incluídas — *`test_every_evidence_session_enters_the_sample_in_date_order`, `test_the_same_question_always_gets_the_same_sample_wherever_it_is_in_the_file`, `test_sample_sessions_keeps_the_evidence_and_the_result_records_the_ids_and_the_size`*

**Critérios de aprovação**

- [x] O `longmemeval_oracle.json` carrega com o mesmo SHA-256, as mesmas perguntas e o mesmo texto de `event` de antes. — *`test_reading_in_small_blocks_gives_the_same_dataset_and_sha256`, `test_events_hold_only_the_user_turns_in_date_order_with_source_and_occurred_at`, `test_the_evidence_marks_follow_the_evidence_sessions_not_the_first_session`; conferência com o arquivo real: `conferir_m9_4.py oracle`*
- [x] Acima de `FLAT_LIMIT` não há chamada (cliente falso sem resposta para ela). — *`test_flat_dated_above_the_limit_is_not_run_and_makes_no_call`, `test_flat_dated_runs_at_the_limit_and_is_not_run_one_token_above_it`*
- [x] O juiz nunca recebe a resposta de uma condição `not_run`. — *`test_the_judge_gets_only_the_conditions_that_ran_under_labels_a_to_c`, `test_with_three_answers_the_judge_labels_a_to_c_in_the_drawn_order_and_maps_them_back`*
- [x] Toda sessão de evidência entra na amostra (mutação); a mesma pergunta dá sempre a mesma amostra. — *`test_every_evidence_session_enters_the_sample_in_date_order`, `test_the_same_question_always_gets_the_same_sample_wherever_it_is_in_the_file`, `test_another_question_id_draws_another_sample_from_the_same_sessions`*
- [x] `result.json` do formato anterior é recusado. — *`test_a_result_json_of_the_format_before_the_scale_is_an_error_and_is_not_migrated`*
- [x] Lint, formatação e suíte rápida verdes; cobertura ≥ 90%. — *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M9.5 — Compactação e contexto truncado

- [x] **M9.5 aprovado** (15/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.5.1** — `compacted`: acúmulo, resumo em `COMPACT_AT`, saída até `SUMMARY_MAX`, *prompt* de §5.6 — *`test_the_summary_comes_before_the_session_that_would_pass_the_window_and_replaces_everything`, `test_a_context_exactly_at_the_window_is_not_summarized_and_one_token_above_is`, `test_compacted_answers_with_the_last_summary_and_the_sessions_after_it`*
- [x] **M9.5.2** — `raw_truncated`: sessões mais recentes que cabem em `COMPACT_AT` — *`test_raw_truncated_keeps_the_most_recent_whole_sessions_in_date_order`, `test_raw_truncated_gets_only_the_most_recent_whole_sessions_in_date_order`*
- [x] **M9.5.3** — Custo da compactação no teto do `eval` e no `result.json` — *`test_the_ceiling_is_checked_before_each_summary_and_the_question_is_left_to_be_redone`, `test_the_summary_is_costed_with_the_consolidation_model_and_apart_from_the_answers`*

**Critérios de aprovação**

- [x] Nenhuma mensagem da compactação nem da resposta passa de `COMPACT_AT` mais `SUMMARY_MAX` *tokens* estimados. — *`test_no_message_of_the_compaction_or_the_answer_passes_the_window_plus_the_summary_size`*
- [x] A pergunta nunca aparece numa chamada de resumo (mutação). — *`test_no_summary_call_receives_the_question_the_answer_or_the_evidence`*
- [x] O resumo usa o modelo da `consolidation`. — *`test_the_summary_is_costed_with_the_consolidation_model_and_apart_from_the_answers`, `test_the_scale_conditions_run_after_the_four_and_the_summary_goes_to_the_consolidation`*
- [x] `raw_truncated` contém só sessões inteiras, as mais recentes, em ordem de data. — *`test_raw_truncated_keeps_the_most_recent_whole_sessions_in_date_order`, `test_raw_truncated_stops_at_the_first_session_that_does_not_fit_without_gaps`*
- [x] Lint, formatação e suíte rápida verdes; cobertura ≥ 90%. — *suíte rápida: 1302 passaram; cobertura 100%*

### M9.6 — Integração e documentação operacional

- [x] **M9.6 aprovado** (15/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M9.6.1** — Ajuda da CLI e documentação operacional com `search_heads`, os limiares, as condições novas e o `eval` no `_m` — *test_the_help_of_eval_and_of_the_cli_cite_conditions_search_heads_and_the_thresholds; README.md*
- [x] **M9.6.2** — Ensaio sem custo: `eval` com o cliente falso num histórico sintético acima de todos os limiares — *tests/evaluation/test_scale_rehearsal.py*
- [x] **M9.6.3** — `--conditions` no `eval` (D-E9-16), no lugar do parâmetro provisório `scale_conditions` da M9.5 — *test_conditions_unknown_repeated_or_without_the_agent_return_1_without_calling_the_api; test_without_agent_plain_the_condition_does_not_run_and_the_summary_has_no_o1*
- [x] **M9.6.4** — `answer_session_ids` obrigatória com `--full-sessions` (D-E9-17) — *test_full_sessions_without_answer_session_ids_is_refused_and_the_default_still_loads*

**Critérios de aprovação**

- [x] `llm-memory --help` e a descrição das ferramentas MCP citam `search_heads`. — *test_the_help_of_eval_and_of_the_cli_cite_conditions_search_heads_and_the_thresholds; test_a_client_receives_the_new_instructions_and_read_tool_descriptions*
- [x] No histórico sintético, nenhuma mensagem enviada ao cliente falso passa do teto de *tokens* estimado (§4, princípio 1). — *test_no_message_sent_to_the_fake_client_is_above_its_ceiling*
- [x] Sem `--conditions`, o `eval` roda as 4 condições da E8 e faz as mesmas chamadas de antes; condição desconhecida é recusada. — *test_a_question_with_two_sessions_makes_exactly_12_calls_to_the_llm; test_conditions_unknown_repeated_or_without_the_agent_return_1_without_calling_the_api*
- [x] Com `--full-sessions`, registro sem `answer_session_ids` é recusado; sem as opções, os erros de formato são os de antes. — *test_full_sessions_without_answer_session_ids_is_refused_and_the_default_still_loads; test_full_sessions_without_answer_session_ids_returns_1_without_calling_the_api*

### M9.7 — Ensaio real e encerramento

- [ ] **M9.7 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M9.7.1** — Piloto: 1 pergunta, amostra de 170 sessões, dentro do teto de D-E9-6 — `1e043500`, `llm-memory eval ... --question-id 1e043500`, saída 0, US$ 3,78 (WORKLOG)
- [ ] **M9.7.2** — Com nova autorização do responsável: as outras 2 perguntas — `4f54b7c9` e `gpt4_b5700ca9`, `llm-memory eval ... --question-id 4f54b7c9 --question-id gpt4_b5700ca9 --full-sessions --sample-sessions 170 --conditions agent,agent_checked,flat_dated,compacted,raw_truncated --max-cost-usd 9`, saída 0, 52 min, US$ 7,21 de US$ 9 (WORKLOG)
- [ ] **M9.7.3** — O1 e O5 contra a meta de D-E9-7; custo por `event` por faixa de `head`s (como o achado 2) — (a) atendida: razão 1,27 e 1,45 (limite 1,5; piloto sem medida); custo por `event` de US$ 0,0044 (até 60 `head`s) a US$ 0,0108 (601–900); (b) e (c) atendidas, com ressalva em (b) (WORKLOG) *fix(e9): custo por event gravado em per_event; razão da meta (a) e faixas no resumo (`test_per_event_records_the_usage_and_cost_of_each_event_and_adds_up_to_the_stages`, `test_the_growth_ratio_is_the_last_window_over_the_first_one_above_the_search_threshold`, `test_the_threshold_is_exclusive_and_below_100_events_above_it_the_ratio_is_not_measured`, `test_a_zero_cost_in_the_first_events_leaves_the_ratio_not_measured`, `test_the_cost_by_heads_has_five_bands_with_inclusive_limits`, `test_the_table_says_the_growth_was_not_measured_below_100_events_above_the_threshold`, `test_per_event_has_the_heads_before_each_event_and_the_summary_the_growth_and_the_bands`)*
- [ ] **M9.7.4** — Suíte inteira, PRD mãe, merge e tag — suíte inteira: 1330 aprovados, cobertura 100%; PRD mãe, merge e tag: ***Pendente de autorização do responsável***

**Critérios de aprovação**

- [ ] Meta de D-E9-7 atingida ou desvio explicado. 3 perguntas: (a) atingida nas 2 medidas (1,27 e 1,45; o piloto não tem a medida); (b) média de 26,1 mil *tokens* nas 2 perguntas, mas `4f54b7c9` entrou com 34,0 mil (acima de 30 mil): desvio a aceitar; (c) atingida: `agent_checked` 3 `correct` de 3, `compacted` 2, `flat_dated` 3, `raw_truncated` 0 (WORKLOG)
- [ ] Gasto dentro do teto decidido. Piloto US$ 3,78 de US$ 6; M9.7.2 US$ 7,21 de US$ 9 (total US$ 10,99)
- [ ] Nenhuma credencial em log, relatório, banco ou histórico git. Busca literal: 0 ocorrências
- [ ] Checklist da §8 completo e assinado pelo responsável. ***Pendente de autorização do responsável***

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M9.1 Reconhecimento | E8; download do `_m`; D-E9-6 | 0,5 d |
| M9.2 Busca e candidatos | M9.1; D-E9-1, D-E9-2 | 0,5 d |
| M9.3 `search_heads` | M9.2; D-E9-3, D-E9-4 | 0,5 d |
| M9.4 Avaliação em escala | M9.1; D-E9-5, D-E9-9 | 0,5 d |
| M9.5 Compactação e truncado | M9.4; D-E9-10, D-E9-11 | 0,5 d |
| M9.6 Integração e documentação | M9.3, M9.5 | 0,25 d |
| M9.7 Ensaio e encerramento | M9.6; D-E9-6, D-E9-7 | 0,5 d |
| **Total** | | **≈ 3,25 dias úteis** (etapa nova, fora do plano original) |

## 8. Definition of Done da E9

- [ ] Todos os critérios de M9.1–M9.7 marcados, com evidência. M9.7 aguarda aprovação
- [ ] Nenhuma chamada da `consolidation` nem turno de leitura recebe lista proporcional ao número de `head`s acima dos limiares. `test_no_message_sent_to_the_fake_client_is_above_its_ceiling`; o ensaio não gravou o tamanho das chamadas
- [ ] Com bancos pequenos, mensagens idênticas às da E8. `test_up_to_the_threshold_every_eligible_head_is_a_candidate_even_if_unrelated`, `test_up_to_the_list_limit_the_request_is_the_one_of_e8`
- [ ] Memória comparada com a compactação e o contexto truncado numa amostra do `longmemeval_m` (170 sessões por pergunta), com a mesma entrada e o mesmo orçamento; meta de D-E9-7 atingida ou desvio aceito. 3 perguntas: (a) 1,27 e 1,45 (limite 1,5); (b) média de 26,1 mil *tokens* nas 2 perguntas novas, 34,0 mil numa delas (piloto 12,7 mil); (c) `agent_checked` 3 de 3, `compacted` 2, `flat_dated` 3, `raw_truncated` 0; desvio de (b) a aceitar pelo responsável
- [ ] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. Busca literal: 0 ocorrências
- [ ] Documentação suficiente para iniciar a etapa seguinte sem contexto adicional.
- [ ] Merge e tag realizados; PRD mãe atualizado. ***Pendente de autorização do responsável***

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E9-1 | Índice da busca persistente (tabela FTS5 no esquema) ou montado a cada operação? | M9.2 | **Proposta**: **em memória, a cada operação**. 0,12 s com 5.000 `head`s e 0,73 s com 25.000 (achado 7); sem migração (D-E8-2), sem regra nova de integridade nem de `recovery`. Rever acima de 25.000 `head`s **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-2 | Quantos candidatos por `memory` nova na chamada 1, e a partir de quantos `head`s a busca entra? | M9.2 | **Proposta**: **`K_PER_NODE` = 20**, união por lote, mais os de `title` igual; busca só com mais de **60** elegíveis (abaixo, todos, como na E8). 20 cobre 57 dos 58 alvos medidos, 30 cobre os 58 (achado 5); o alvo perdido vira `new_root`, o mesmo efeito de hoje quando a chamada 1 não o escolhe **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-3 | Até quantos `head`s a leitura começa com a lista inteira? | M9.3 | **Proposta**: **`LIST_LIMIT` = 150** (≈ 7 mil *tokens*, achado 3). Cobre todos os bancos da E5a à E8 (≤ ≈ 70 `head`s), que ficam idênticos (§4) **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-4 | Quantos resultados `search_heads` devolve? | M9.3 | **Proposta**: **20 por padrão, no máximo 50**. Os `head`s abertos ficaram até o 27º lugar com uma busca só (achado 6); 20 por consulta mantém cada turno em ≈ 1 mil *tokens* **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-5 | Quando a `flat_dated` não roda? | M9.1 | **Proposta**: acima do **orçamento de contexto de D-E9-12** (200 mil *tokens*), estimado em caracteres ÷ 3, sem chamada (`not_run`) **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-6 | Orçamento | M9.1 | **Proposta**: **M9.1.4 com teto de US$ 0,20** (extração de 10 sessões, duas vezes). Ensaio: 3 perguntas inéditas do `_m` (propostas na M9.1), na amostra de D-E9-13, condições `agent`, `agent_checked`, `compacted`, `raw_truncated` e `flat_dated` (`agent_plain` fora); **piloto de 1 pergunta com teto fixado ao aprovar a M9.1**, com o custo recalculado (≈ US$ 4 a 6, teto previsto de ≈ US$ 7; achado 12); as outras 2 só com nova autorização. `consolidation` no Sonnet (D18) **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) *M9.1:* perguntas propostas, inéditas e com a última evidência antes de 4 compactações: **piloto `1e043500`** (*single-session-user*, “Summer Vibes”, evidência na posição 29 de 170), `4f54b7c9` (*multi-session*, 5; posições 20 e 36) e `gpt4_b5700ca9` (*temporal-reasoning*, 4 dias; posição 30); **teto do piloto proposto: US$ 6** (estimativa ≈ US$ 4,2, achado 19) **Decidido em 15/12/2026** (responsável: “aprovo a M9.1, não siga para o próximo”) |
| D-E9-7 | Meta da E9 (O1, D22; O5) | M9.7 | **Proposta**: (a) custo da `consolidation` por `event` nas últimas 50 sessões da amostra até 1,5 vez o das 50 primeiras depois que a busca entra (acima de 60 `head`s, D-E9-2); (b) entrada do `agent_checked` até 30 mil *tokens* por resposta; (c) `agent_checked` com pelo menos tantos `correct` quanto `compacted`, `raw_truncated` e `flat_dated` (ou `not_run`). Com 1 a 3 perguntas, o resultado é direção, não número fino **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-8 | O que fica para depois? | — | **Proposta**: *prompt caching*, *embeddings* (fora do RNF-01) e a qualidade da decisão da `consolidation` (achado 10): cada um, etapa própria se o ensaio indicar **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-9 | Qual entrada as condições recebem? | M9.1 | **Proposta**: **as sessões inteiras** (`User:` e `Assistant:`), para todas as condições, memória inclusive. É o *dataset* como vem (§4, princípio 3) e o histórico real de um agente; com a amostra, ≈ 600 mil *tokens* por pergunta, ≈ 3 vezes o orçamento (achados 11 e 13). Custo: a memória ingere ≈ 10 vezes mais texto (extração barata, `consolidation` a medir na M9.1.4). Alternativa: só as falas do usuário, como da E5a à E8: ≈ 60 mil *tokens* na amostra, abaixo do orçamento, sem compactação: o teste perde o sentido **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-10 | Parâmetros da compactação | M9.5 | **Proposta**: **`COMPACT_AT` = 150 mil *tokens*** (75% do orçamento de D-E9-12); **`SUMMARY_MAX` = 10 mil *tokens***; modelo da `consolidation` (Sonnet, D18), para não dar à memória um modelo mais forte; *prompt* de §5.6 **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-11 | Incluir o contexto truncado? | M9.5 | **Proposta**: **sim**. Uma chamada por pergunta (≈ US$ 0,30); mostra o piso e separa o que a compactação recupera do que só o recente já responde **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-12 | Orçamento de contexto das alternativas | M9.1 | **Proposta**: **200 mil *tokens*** para `compacted`, `raw_truncated` e `flat_dated`, mesmo que a janela do modelo seja maior (conferida na M9.1.3): é o tamanho em que agentes costumam trabalhar e compactar; com 1 milhão, o teste exigiria vários milhões de *tokens* de histórico. A memória fica abaixo dele por construção (D-E9-7, b) **Decidido em 15/12/2026** (responsável aprovou o PRD v0.3: “aprovo”) |
| D-E9-13 | Tamanho da amostra | M9.1 | **Decidido em 15/12/2026** (responsável: “sim, revise o PRD com a amostra de 170 sessões”): **170 sessões por pergunta**, todas as de evidência mais sorteio com semente fixa pelo `question_id`, em ordem de data; ≈ 600 mil *tokens*, ≈ 3 vezes o orçamento, 3 a 4 compactações (achado 13). Ampliar depois do piloto se a diferença não aparecer |
| D-E9-14 | Sem *knowledge-update* inédito, o que o ensaio mede? | M9.1 | **Proposta**: **retenção de detalhes** (*single-session-user*, *multi-session*, *temporal-reasoning*), sem reusar *knowledge-update* já vistos (achado 18): as instruções e a extração foram ajustadas sobre eles, o que favoreceria a memória. A troca de valor num histórico longo fica para uma etapa com perguntas novas **Decidido em 15/12/2026** (responsável: “aprovo a M9.1, não siga para o próximo”) |
| D-E9-15 | Qual *prompt* de sistema a `compacted` e a `raw_truncated` recebem? | M9.5 | **Proposta**: texto próprio, igual ao da `flat_dated` com “histórico” no lugar de “memórias”: *“Answer the user's question using only the conversation history below: a summary of the earlier sessions, if there is one, followed by the most recent sessions. Be brief: one short sentence with the answer. If the history does not contain the answer, say you don't know. When the history contradicts itself, the more recent information prevails.”* A leitura literal de §5.6 (o `SYSTEM` da `flat_dated` sem a 1.ª frase, como entregue na M9.5) deixa o modelo sem saber o que é o contexto e fala de “memories” que ele não recebeu, o que prejudicaria as alternativas (§4, princípio 4) **Decidido em 15/12/2026** (responsável: “aprovo as propostas, prossiga”); implementado na M9.5 |
| D-E9-16 | Como o `eval` escolhe as condições do ensaio (D-E9-6: sem `agent_plain`, com `compacted` e `raw_truncated`)? | M9.6 | **Proposta**: opção `--conditions` no `eval` (lista separada por vírgulas, validada); padrão as 4 condições da E8, para que o *oracle* rode como antes; no ensaio da M9.7, `agent,agent_checked,flat_dated,compacted,raw_truncated`. Implementada na M9.6, no lugar do parâmetro provisório `scale_conditions` da M9.5 (hoje a CLI não roda as condições novas) **Decidido em 15/12/2026** (responsável: “aprovo as propostas, prossiga”); implementado na M9.6 (M9.6.3) |
| D-E9-17 | `answer_session_ids` obrigatória? | M9.6 | **Proposta**: obrigatória com `--full-sessions` (como já é com `--sample-sessions`): sem ela, o rótulo `older` cairia na 1.ª sessão do arquivo, que no `_m` quase nunca é de evidência, sem aviso. Sem as opções, o *oracle* mantém os erros de formato de antes (critério da M9.4) **Decidido em 15/12/2026** (responsável: “aprovo as propostas, prossiga”); implementado na M9.6 (M9.6.4) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Busca lexical não acha o que não tem palavra em comum (achado 6) | Várias buscas pelo agente, instruções com nomes concretos; *embeddings* como etapa seguinte (D-E9-8) |
| Candidato perdido vira `new_root` e quebra a sucessão | `K_PER_NODE` = 20 com 57 de 58 alvos medidos (achado 5); desfechos e custo por faixa registrados no ensaio |
| Texto do assistente multiplica as `memory`s e o custo | Medido na M9.1.4 antes de fixar o teto; D-E9-9 pode voltar às falas do usuário com os números |
| Compactação mal configurada favorece a memória | *Prompt* genérico e fixo antes do ensaio, mesmo modelo da `consolidation`, parâmetros na D-E9-10 |
| Ensaio caro e com poucas perguntas | Piloto de 1 pergunta, teto por pergunta e perguntas com evidência antiga (M9.1.2); resultado como direção |
| Com 3 a 4 compactações, a amostra subestima a perda da compactação | Perguntas com evidência antes de pelo menos 2 compactações (M9.1.2); ampliar a amostra depois do piloto (D-E9-13) |
| Arquivo de 2,7 GB estoura a memória | Leitura por partes (§5.5), provada na M9.1.1 |
| Mudança de comportamento em bancos pequenos | Testes de mensagem idêntica à da E8 abaixo dos limiares (M9.2, M9.3) |
| Juiz com número variável de respostas muda o julgamento | Texto do juiz igual ao da E8, exceto a contagem; ordem sorteada pelo `question_id` |
