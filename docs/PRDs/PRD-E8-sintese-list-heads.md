# PRD E8 — Síntese do `trigger` junto do nome da memória

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 14/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E8** (nova, depois da E7), objetivos O1, O3 e O5 (§2), RF-03 e RF-04 (`trigger` e conferência da extração), RF-22 a RF-25 (leitura), RF-29 (*harness*), RNF-02, RNF-03, decisões D6, D19, D22 |
| Pré-requisitos | E0 a E7 concluídas (tags `e0-fundacao` … `e7-harness-conferencia`; merge da E7 `0ff544c`) |
| Branch | `e8/sintese-list-heads`, criada a partir de `feat/memoria-llm` em 14/12/2026 (tag `e8-sintese-list-heads` no commit de merge) |
| Status | **M8.11 aprovada; Definition of Done assinada pelo responsável** (15/12/2026): 15 perguntas inéditas, `agent_checked` 15 × `agent_plain` 14, 0 pioras. Antes: M8.11 entregue (14/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E8: **“Uma síntese telegráfica de cada `trigger`, mostrada junto do nome da memória no `list_heads`, leva o agente a abrir as memórias certas e a acertar já na primeira resposta, como a conferência da E7 fazia?”**

A E7 pôs a conferência obrigatória no *harness* e atingiu a meta, mas a conferência não teve erro a consertar (achado 1). Dois testes descartáveis depois do encerramento (achados 2–4) mostraram que o erro que sobra nasce antes do `open_memory`: o agente escolhe pelo `title` no `list_heads`, e um `title` que perdeu o valor (“five trips”) esconde a memória certa. Com uma síntese dos `excerpts` ao lado do `title`, a resposta sem conferência acertou 7 de 7, contra 6 de 7 da resposta conferida sem síntese, a custo menor. O responsável pediu que a síntese seja objetiva e direta (“17 jan 2020;Ana se mudou rio de janeiro”), sem paráfrase, e que o `trigger` continue a indicar a posição do trecho no `event`. Ao fim deste PRD:

```
llm-memory ask "How many projects have I led or am currently leading?"
          # o agente vê cada head como {id, title, triggers: ["description", ...], previous}
```

1. **extrair**, para cada `memory`, uma `description` telegráfica só com palavras dos `excerpts` e do `title`, conferida por código como os `excerpts`, com nova tentativa;
2. **gravar** a `description` em cada `trigger` (esquema v3), ao lado dos `excerpts`, que continuam marcando a posição no `event`;
3. **mostrar** as `description`s de cada `head` no `list_heads` (servidor MCP e *harness*), com as instruções do agente atualizadas;
4. **medir**, no `eval`, a resposta com síntese antes e depois da conferência contra a resposta conferida sem síntese, em perguntas inéditas com 10 distratores.

A E8 **não** muda a `consolidation` (continua comparando `title`s e `excerpts`), não torna a conferência opcional (D-E8-6) e não migra bancos antigos (D-E8-2).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 14/12/2026 | Consequência para este PRD |
|---|---|---|
| Extração | `title` + `excerpts` literais por `memory`; conferência de literalidade e nova tentativa ([ingestion/extract.py](../../src/llm_memory/ingestion/extract.py), [verify.py](../../src/llm_memory/ingestion/verify.py)) | Campo `description` no esquema e no *prompt*; regra nova na conferência |
| Armazenamento | Esquema v2 (`SCHEMA_VERSION = 2`, sem migração); `triggers(event_id, memory_id, excerpts)`, imutável; `merged` copia os `trigger`s para o destino ([storage/surface.py](../../src/llm_memory/storage/surface.py)) | Esquema v3 com `description`; a cópia do `merged` leva a coluna |
| Leitura | `list_heads` devolve `{id, title, previous}`; `INSTRUCTIONS` dizem “heads by title” ([mcp_server.py](../../src/llm_memory/mcp_server.py)) | `triggers` no `list_heads`; instruções e descrição da ferramenta |
| *Harness* | Leitura + conferência obrigatória (RF-29, D-E7-3) | Sem mudança de código; recebe o `list_heads` novo |
| `eval` | Condições `succession`, `agent`, `agent_checked`, `flat_dated`; juiz de 4 rótulos; meta de D-E7-6 | Condição sem síntese para comparar (D-E8-7); meta nova (D-E8-8) |

### 2.2 Medições (14/12/2026)

Fonte: ensaio da M7.5 e dois testes descartáveis pagos depois dele, autorizados pelo responsável (WORKLOG, entradas “Teste descartável”; scripts e saídas no rascunho, `trigger_ab/`): 7 perguntas (`ba61f0b9`, `42ec0761`, `5c40ec5b`, `26bdc477`, `07741c45`, `0ddfec37`, `69fee5aa`) com 10 distratores; US$ 0,9153 e US$ 0,3684. Demais medições sem custo, no *oracle* e no código.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **A conferência da E7 não teve erro a consertar** | M7.5: 14 perguntas, `agent` 14 `correct`, `agent_checked` 14, 0 mudanças; custo por resposta 0,0099 → 0,0183 | A E8 mede onde o agente erra: mais distratores e perguntas de outro tipo (D-E8-9) |
| 2 | **Síntese só no `open_memory` não muda nada** | A (atual) 6/7, B (`trigger` com `description` no `open_memory`) 6/7, rótulos idênticos; o único erro (`26bdc477`) vem de a `memory` 58 nunca ser aberta: `title` sem “five trips”, `consolidation` `new_root` | A síntese vai para o `list_heads` (pedido do responsável) |
| 3 | **Síntese no `list_heads` substitui a conferência na amostra** | A inicial 5/7, A conferida 6/7, **C inicial 7/7**, C conferida 7/7; `26bdc477`: o agente viu “with the user on five trips” e abriu a 58; `69fee5aa`: C inicial abriu 3 `memory`s e respondeu 38 (A inicial se absteve). Custo por resposta: A conferida US$ 0,0297, C inicial 0,0270, C conferida 0,0464 | Hipótese plausível, não provada (7 perguntas, uma amostra); o ensaio da E8 mede em perguntas inéditas (D-E8-8) |
| 4 | **Regra contra paráfrase funciona; formato telegráfico não pega** | 464 `description`s; v1 (sem a regra) × v2 (“only words in the excerpts or title”): palavras fora 54% → 8%; sem `;` 19% → 25%; artigo ou verbo de ligação 20% → 19%; 74% não mais longas que o `title` | Conferência por código com nova tentativa (D-E8-3); `;` não é exigido (um fato só é legítimo) |
| 5 | **Custo da síntese** | Extração com `description`: US$ 0,00058 por `event` (E7: 0,00039; 5% do total); `list_heads` 1,7–1,9 vez maior (`26bdc477`: 12.206 × 6.521 caracteres) | O custo da leitura cresce com `head`s × `trigger`s; medir o máximo de `trigger`s por `head` na M8.1 (D-E8-4) |
| 6 | **Perguntas inéditas** | As 78 de *knowledge update* estão usadas (64 até a E6, 14 na E7) ou guiaram os testes (5 reservadas). Inéditas sem abstenção: 119 *multi-session* (2,6 sessões em média), 127 *temporal-reasoning*, 60 *single-session-user* | *Multi-session* (contar e somar entre sessões) depende de achar todas as memórias pelo `list_heads`: é onde a síntese deve pesar (D-E8-9) |
| 7 | **Código a tocar** | `SCHEMA_VERSION = 2` recusa banco de outra versão; `INSERT INTO triggers` em `db._insert_head` e na cópia do `merged` (`surface.py`); `list_heads` em `read/reader.py` (≈ 10 linhas); `INSTRUCTIONS` e `READ_TOOL_DESCRIPTIONS` em `mcp_server.py`, usados também pelo *harness* | Mudança localizada; o *harness* herda o `list_heads` sem código novo |
| 8 | **Custo previsto do ensaio** | Por pergunta com ≈ 13 `event`s: extração 0,008; `consolidation` 0,068 (US$ 0,0052 por `event`, achado 2); `agent` com síntese (inicial e conferida) 0,046; `agent_plain` 0,030; `flat_dated` 0,012; juiz 0,003. **≈ US$ 0,17 por pergunta**; 8 perguntas ≈ US$ 1,35 | D-E8-1 |

### 2.3 Medições da M8.1 (14/12/2026)

Sem custo; scripts no rascunho (`m81/m81.py`, `m81b.py`, `m81c.py`), sobre as 464 `description`s v2 e os 7 bancos do teste C.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 9 | **Regra de D-E8-3 falha em 30% das `description`s** | 140 de 464: 88 por artigo ou verbo de ligação (`the` 57, `a` 39, `is` 14, outros 15), 52 por palavra fora dos `excerpts` e do `title`. Só a regra de palavras: 58 (12,5%); com radical de 5 letras, 52 (11,2%). Por `event`: 32 de 84 (38%) com ao menos uma fora da regra de palavras | Acima dos 20% do critério da M8.1: D-E8-10 propõe ajuste antes do código |
| 10 | **Palavras fora são flexões e conectivos, não fatos inventados** | Mais frequentes: `will` 7, `17` 6, `likes` 4, `and` 4, `asked` 4, `gifts` 3, `uses` 2, `mentioned` 2; nenhum nome ou valor novo na lista | A regra de palavras pega o que a regra contra paráfrase quer pegar e tem custo baixo de nova tentativa (extração é 5% do custo, achado 5) |
| 11 | **`list_heads` com síntese: 1 `trigger` por `head`** | 453 `head`s nos 7 bancos: 450 com 1 `trigger`, 3 com 2; máximo 2. Tamanho com síntese 1,77–1,89 vez o atual (`26bdc477`: 6.521 → 12.206 caracteres) | D-E8-4 sem limite, como decidido; o custo da leitura cresce com o número de `head`s, não de `trigger`s |
| 12 | **Perguntas de D-E8-9** | 121 *multi-session* sem abstenção; `6456829e` e `61f8c8f8` usadas na E7; as 8 primeiras inéditas: as 6 do PRD, `gpt4_d84a3211` e `aae3761f`, com evidência nas falas do usuário em 2 a 5 sessões | D-E8-9 confirmada |

### 2.4 Medições da M8.6 (14/12/2026)

Fonte: um `llm-memory eval` real (8 perguntas de D-E8-9, 10 distratores, `--max-cost-usd 1.35`), 878 s, saída em `m86/out` no rascunho; rótulos conferidos à mão nos `result.json`.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 13 | **Meta de D-E8-8 não atingida (O1)** | `correct` em 8: `agent_plain` 5, **`agent` 6**, `agent_checked` 4, `flat_dated` 5. Parte (a) atendida (6 ≥ 5); parte (b) falha: 1 pergunta `correct` em `agent_plain` deixou de ser (`gpt4_d84a3211`), limite 0. `0a995998` errou em todas as condições (contou 2, esperado 3) | A síntese acrescenta 1 `correct` líquido sobre `agent_plain`, mas não sem regressão; amostra de 8, uma pergunta muda o resultado |
| 14 | **Mudanças entre condições** | `agent_plain` para `agent`: 2 melhoram (`6d550036`, `3a704032`), 1 piora (`gpt4_d84a3211`), 5 iguais. `agent` para `agent_checked`: 1 melhora (`gpt4_d84a3211`), 3 pioram (`6d550036`, `gpt4_59c863d7`, `3a704032`), 4 iguais | Regressão de `gpt4_d84a3211`: a `description` da memória 64 (“bought Bell Zephyr helmet”) não traz o preço ($120); o `agent` abriu 26 e 58, não 64 nem 33, e somou só $65; `agent_plain` abriu 64 e 26. As melhoras: `agent` contou 2 projetos e 3 plantas, `agent_plain` absteve-se do terceiro item |
| 15 | **Recusas de `description` não são medidas pelo `eval`** | `result.json`, `summary.json` e a saída não registram `memory`s descartadas (`refusals: 0` é da consolidação). Indício: 148 chamadas de extração para 106 `event`s (42 a mais, 40%), 562 `trigger`s; o motivo das chamadas extras (nova tentativa por `description` ou por literalidade) não é separável | Medir a taxa de descarte exigiria registrar `discarded` e `discard_reasons` por `event` em `evaluation/` (não feito: fora do escopo da M8.6); a meta de M8.1 (12,5% na 1.ª tentativa) fica sem confirmação |
| 16 | **O5: custo da leitura com a síntese** | Custo por resposta (US$): `agent_plain` 0,0344, `agent` 0,0163, `agent_checked` 0,0457, `flat_dated` 0,0104. *Tokens* de entrada por resposta: 15.030, 7.495, 20.665, 4.930. E7 (4 distratores): `agent` 0,0099, `agent_checked` 0,0183, `flat_dated` 0,0057. Por pergunta US$ 0,1755; `consolidation` 0,5804 (41%), respostas 0,7247 | A síntese deixou a leitura inicial mais barata que `agent_plain` (menos aberturas), mas 1,6 vez a da E7 com 10 distratores (64 `head`s por pergunta em média); `agent_plain` abre mais memórias porque lê sem os `trigger`s |
| 17 | **Proposta para a conferência (D-E8-6), sem decisão** | `agent` 6 `correct` contra `agent_checked` 4: 1 melhora e 3 pioram; custo por resposta 2,8 vez (0,0163 para 0,0457), *tokens* 2,8 vez. Nas 3 pioras a conferência abriu memórias e tornou a resposta cautelosa demais (dúvida sobre “last month”, “kit” ou “led”); na única melhora (`gpt4_d84a3211`) achou o preço que a síntese omitira | **Proposta:** tornar a conferência opcional (desligada por padrão) e reavaliar com mais perguntas; remover só depois de nova medição, pois a amostra é de 8 e a melhora cobre exatamente a falha da síntese. A decisão continua com o responsável |
| 18 | **Custo acima do teto** | `eval` US$ 1,4041 com `--max-cost-usd 1.35` (excesso de US$ 0,054; D-E8-1 = 1,40, excesso de 0,0041); a última pergunta custou 0,1586 e passou do teto, que é conferido entre perguntas; `ask` ≈ US$ 0,03 (estimado: 16.721 *tokens* de entrada, 199 de saída) | Desvio comunicado ao responsável; nenhuma nova chamada |
| 19 | **Teste `slow` desatualizado** | `tests/test_cli_serve.py::test_serve_over_real_stdio_records_an_event_and_reads_the_history` espera `list_heads` sem `triggers` (`{id, title, previous}`) e recebe também `triggers` (M8.4); falha igual em 3.12 e 3.13 (1.106 passam, 1 falha, cobertura 100%) | Teste a corrigir antes do merge (código e testes ficaram fora desta tarefa); o único `slow` que a M8.4 não atualizou |
| 20 | **A piora do `agent` vem de responder pelo `list_heads`, sem abrir** | `gpt4_d84a3211`: o preço (US$ 120) está só na versão anterior (`memory` 33, `description` “$120;Bell Zephyr helmet…”); o `head` 64 (“April 10th;user bought Bell Zephyr helmet…”) tem `previous: 33`. O `agent` não abriu nada e respondeu “the helmet's price isn't in my memories”: US$ 65. Em `6d550036` também respondeu “without opening further” (aí acertou). Sínteses sem algum número dos seus `excerpts`: 5 de 562 (0,9%) | A síntese é fiel; o erro é tratar `triggers` como a memória e não seguir `previous`. Ajuste nas instruções (D-E8-11) |
| 21 | **As 3 pioras da conferência são excesso de cautela** | `6d550036`: “Data Mining … solo work, nothing says you led it” (esperado 2); `gpt4_59c863d7`: tira o Tiger I por ser “diorama” (esperado 5); `3a704032`: “last month” vira “2 ou 3” (esperado 3). O texto `CHECK` pede “without inferring anything” e que a memória “state it, not just be compatible” | A conferência troca a leitura comum das palavras do usuário por dúvida. Ajuste no texto da conferência (D-E8-12) |
| 22 | **Com os textos novos, o `agent` não piora e abre a memória certa** | Teste descartável (M8.7.3), 8 bancos da M8.6, juiz único sobre as 4 respostas: `agent_plain` 5, `agent` 6, `agent_checked` 7, `flat_dated` 5 `correct`. `gpt4_d84a3211`: o `agent` abriu `memory` 26, 58 e 64 e a conferência seguiu `previous` até a 33 (US$ 120): respondeu US$ 185, `correct` (na M8.6 o `agent` errou). `6d550036`: o `agent` acertou na M8.6 e agora errou (1 projeto; esperado 2), a conferência corrigiu. Limite de turnos atingido: 0 de 8 | A regra de D-E8-11 corrige a piora do achado 20 sem custo de turnos; o rótulo do `agent` em `6d550036` varia entre execuções (uma amostra por condição) |
| 23 | **A conferência deixa de piorar e passa a corrigir** | `agent` → `agent_checked`: 0 pioras e 1 melhora (`6d550036`, de 1 para 2 projetos); as outras 7 mantêm o rótulo. `agent_checked` passa de 4 (M8.6) para 7 `correct`; só `0a995998` segue `wrong` nas 4 condições. Custo médio por resposta: leitura US$ 0,0251, com conferência US$ 0,0477 (M8.6: 0,0163 e 0,0457) | O `CHECK` novo (D-E8-12) elimina o excesso de cautela do achado 21 nesta amostra; 8 perguntas não excluem piora em outras (ressalva de D-E8-13) |
| 24 | **Ensaio da M8.8 interrompido por `description` recusada** | `eval` código 1, 216 s: `0a995998` (US$ 0,1352) e `6d550036` (0,1633) completas; em `gpt4_59c863d7`, um `event` teve as 2 `memory`s descartadas por `invalid description` depois das novas tentativas e a ingestão parou (“no valid memory was extracted; nothing was saved”). Extração com 16–17 chamadas para ≈ 13 `event`s por pergunta. Gasto ≈ US$ 0,31 | A regra de D-E8-3/D-E8-10 pode apagar um `event` inteiro; as palavras recusadas não são registradas (achado 15). Diagnóstico antes de rodar de novo (D-E8-14) |
| 25 | **Ensaio da M8.10 completo; meta (a) e (b) não atingidas** | `eval` código 0, 841 s, 8 de 8 `result.json`, US$ 1,3479 (extração 0,0744; consolidação 0,5689; resposta 0,6769; juiz 0,0277). `correct`: `agent_plain` 7, `agent` 6, `agent_checked` 7, `flat_dated` 7. (a) 6 < 7; (b) 1 piora (`6d550036`); (c) 0 pioras, 1 melhora. Limite de turnos 0 | O1 não atingido por 1 pergunta. A conferência recupera a perda (7 = `agent_plain`) |
| 26 | **A piora do `agent` é o excesso de cautela sem conferência, sem relação com `previous`** | `6d550036`: o `agent` respondeu 1 projeto (“Data Mining is solo, so it isn't a project you're leading”); `agent_plain` e `agent_checked` abriram as mesmas `memory`s (45, 26) e deram 2. Mesmo erro da M8.6 e da M8.7.3 (3 de 3 ensaios). `gpt4_d84a3211`: `agent` US$ 185, `correct` | A leitura sem conferência erra esta pergunta de forma estável; a regra de D-E8-11 não a toca |
| 27 | **`0a995998` segue `wrong` nas 4 condições** | Todas respondem 2 (blazer, botas); esperado 3. Abriram `memory` 25, 26, 6 (não a 15). 1 recusa de consolidação (`memory` 26: “rule 4: head 17 already received a merge or a supersede”) | Já `wrong` na M8.6 e na M8.7.3; não é regressão |
| 28 | **9 `trigger`s marcados como paráfrase, 0 `memory`s descartadas** | Em 6 de 8 bancos. Lidas 3: `0a995998` “…return date unknown” (“unknown” não está no *excerpt*: paráfrase leve); `6d550036` “user plans ask parents history…; research style design date” (paráfrase de fato, palavras inferidas); `b5ef892d` “15 feb;wore;…” de “February 15th” (data só abreviada: falso positivo) | A marca não apaga nada; a regra de palavras tem falso positivo em datas abreviadas |
| 29 | **O5 com a síntese** | Entrada média por resposta: `agent_plain` 14.558 tokens, `agent` 12.298, `agent_checked` 19.710, `flat_dated` 4.854. Custo: 0,0319; 0,0266; 0,0424; 0,0103. Por pergunta US$ 0,1685; `list_heads` médio 62,8 `head`s | A síntese reduz 16% da entrada do `agent` frente a `agent_plain`; a conferência custa +60% sobre o `agent` |
| 30 | **Causa do falso positivo de data (revisão da M8.10)** | Leitura dos 9 marcados: 2 falsos positivos, `b5ef892d` “15 feb” de “February 15th” e `gpt4_d84a3211` “20 April” de “April 20th”; o *token* do trecho é `15th`/`20th`, e o número sozinho não aparecia. `0a995998`: as 4 condições respondem 2 (blazer e botas novas), o gabarito diz 3 (conta “devolver” e “buscar” as botas já trocadas); `flat_dated`, com as conversas inteiras, também responde 2 | Corrigido sem custo de API (abaixo, *M8.10*); `0a995998` é limite do gabarito, não da memória nem da leitura |

### 2.5 Medições da M8.11 (14/12/2026)

Fonte: `eval` único nas 15 perguntas inéditas, 10 distratores (código com a correção `22209dd`); detalhes por pergunta no WORKLOG.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 31 | **Ensaio da M8.11 completo; meta de D-E8-17 atingida** | `eval` código 0, 1.600 s, 15 de 15 `result.json`, US$ 2,5018 (extração 0,1329; consolidação 1,0107; resposta 1,3090; juiz 0,0491). `correct`: `agent_plain` 14, `agent` 14, `agent_checked` 15, `flat_dated` 14. Limite de turnos 0 | `agent_checked` 15 ≥ `agent_plain` 14 e 0 pioras; (a) 14 ≥ 14 e (b) 0 pioras: O1 atendido |
| 32 | **Resultado por tipo** | `multi-session` 6 de 6 nas 4 condições; `temporal-reasoning` 6 de 6 nas 4; `single-session-user` (3): `agent_plain`, `agent` e `flat_dated` 2, `agent_checked` 3 | O único erro é `ec81a493`; os dois tipos novos para a E8 não erraram |
| 33 | **`ec81a493`: gabarito discutível, a conferência corrige** | Gabarito 500. O usuário disse “o pôster autografado, que veio com o álbum de estreia”, e depois “o pôster [...] é uma edição limitada de apenas 500 cópias”; a `memory` 60 (a única aberta) guarda o dado. `agent_plain`, `agent` e `flat_dated` (conversa inteira) dizem que 500 é do pôster; `agent_checked` responde 500 | Erro de raciocínio sobre frase ambígua, não de memória nem de leitura; única mudança: `agent` → `agent_checked`, 1 melhora, 0 pioras |
| 34 | **15 `trigger`s marcados como paráfrase, 1 `memory` descartada** | Em 9 de 15 bancos; 1 descarte em `gpt4_e414231e` sem efeito no rótulo. Amostra de 6: 3 paráfrases de fato (palavra inferida: “Debussy”, “splurge”, “loved last trip”), 3 falsos positivos (“rewrite” de “re-write”; “booking” de “book”; “3 mar” de uma data do e-mail fora do trecho) | Os falsos positivos são hifenização, flexão verbal e data fora do trecho; a marca não apaga nada |
| 35 | **O5 em 15 perguntas** | Entrada média por resposta: `agent_plain` 14.951 tokens, `agent` 12.754, `agent_checked` 20.411, `flat_dated` 4.998. Custo: 0,0327; 0,0274; 0,0439; 0,0107. Por pergunta US$ 0,1668; 64,1 `head`s em média; 0 recusas de consolidação | Igual à M8.10 (achado 29): a síntese reduz 15% da entrada do `agent` frente a `agent_plain`; a conferência custa +60% sobre o `agent` |

## 3. Escopo

**Dentro**
- Extração: `description` por `memory`, regra no *prompt* (sem paráfrase, telegráfica) e conferência por código com nova tentativa.
- Armazenamento: esquema v3, `triggers.description`; `merged` copia a `description`; `check` inalterado salvo a coluna nova.
- Leitura: `list_heads` com `triggers` (as `description`s do `head`); `open_memory` com a `description` em cada `trigger`; `INSTRUCTIONS` e descrições de ferramenta.
- `eval`: condição `agent_plain` (a resposta conferida sem síntese, como na E7) no lugar de `succession`; meta de D-E8-8.
- Ensaio real em 8 perguntas *multi-session* inéditas com 10 distratores.
- PRD mãe: E8 no plano; RF de extração e leitura atualizados no encerramento.

**Fora**
- Conferência opcional ou removida do *harness*: decidir depois do ensaio (D-E8-6).
- `consolidation` usando a `description`: a regra atual não muda nesta etapa.
- Migração de bancos v2 (D-E8-2).
- Síntese no `title` ou troca do `title` pela síntese.

## 4. Princípios

1. **A síntese não inventa.** Só palavras dos `excerpts` e do `title`; conferida por código, nunca confiada ao *prompt*.
2. **A posição continua nos `excerpts`.** A `description` é um campo a mais do `trigger`; os `excerpts` literais seguem marcando onde o trecho está no `event`.
3. **Sem *fallback*.** `description` fora da regra depois das novas tentativas é recusa registrada, como `excerpt` não literal.
4. **Medir antes de mudar o *harness*.** A conferência continua obrigatória até o ensaio dizer se a síntese a substitui.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── ingestion/extract.py   esquema e prompt com `description`
├── ingestion/verify.py    regra da `description` (só palavras dos `excerpts` e do `title`; D-E8-10)
├── storage/db.py          esquema v3; Trigger.description
├── storage/surface.py     `merged` copia a `description`
├── read/reader.py         `list_heads` e `open_memory` com a `description`
├── mcp_server.py          INSTRUCTIONS e READ_TOOL_DESCRIPTIONS
└── evaluation/            condição `agent_plain`, meta de D-E8-8
```

### 5.2 Extração (`ingestion/`) — RF-03, RF-04, D-E8-3

- Esquema: cada `memory` com `title`, `description`, `excerpts` (os três obrigatórios).
- *Prompt* (texto da v2 do achado 4): “`description`: a terse synthesis of the excerpts. Use only words that appear in the excerpts or in the title: no paraphrase, no synonyms, no labels (such as "location", "purpose", "interest"), and nothing taken from the rest of the event. Write only the needed facts as segments separated by ";", without articles (a, an, the) or linking verbs (is, are, was, were, be). Start with when it happened if the excerpts say it (for example "17 jan 2020"); then subject, verb and complement ("Ana moved Rio de Janeiro"); then values and qualifiers from the excerpts (amount, duration, period, occurrence, place). Example: "17 jan 2020;Ana moved Rio de Janeiro". More detail than the title comes from more segments, never from words not in the excerpts.”
- Conferência (D-E8-3, D-E8-10): `description` não vazia; toda palavra (sequência de letras ou dígitos, sem diferenciar maiúsculas) aparece no texto normalizado dos `excerpts` ou do `title`, com a exceção das abreviaturas de mês (`jan` … `dec`) quando o mês aparece por extenso. *M8.10 (responsável, 14/12/2026):* ordinal inglês do trecho (`15th`, `1st`) torna conhecido também o número sozinho (`15`); o inverso não vale (achado 30; `test_a_number_passes_only_when_the_excerpt_has_it_with_an_english_ordinal_suffix`). Falha entra no mesmo pedido de nova tentativa dos `excerpts` (D20: até 2), com o índice e a regra violada, sem repetir o texto.
- Recusa depois das novas tentativas: a `memory` não é gravada e a recusa sai no resultado da ingestão, como hoje.
- *M8.3:* a palavra é `[^\W_]+` após NFC e minúsculas (inclui letras acentuadas: `sao` não vale por `são`). `Refusal` ganhou `description_error` (`description is empty` ou `description has words that are not in the excerpts or the title`, sem o texto); o motivo de descarte novo é `invalid description`. A mensagem de nova tentativa passou a ser geral ("Some memories did not pass the checks") e lista, por `memory`, todas as regras violadas (título, `excerpts`, `description`), com o índice e sem texto; o pedido final manda copiar os `excerpts` e escrever a `description` só com palavras dos `excerpts` ou do `title`. A `description` aceita é gravada como veio (sem NFC).

### 5.3 Armazenamento (`storage/`) — D-E8-2

| Tabela | Chave | Colunas |
|---|---|---|
| `triggers` | `(event_id, memory_id)` | `excerpts` (JSON), **`description` TEXT NOT NULL CHECK (length(description) > 0)** |

- `SCHEMA_VERSION = 3`; banco v2 recusado com a mensagem atual (“never migrates: recreate the database”).
- `Trigger(event_id, excerpts, description)`; `merged` copia `description` junto com `excerpts`.
- *M8.2:* a coluna é NOT NULL, então a API de gravação recebe a `description`: `add_event_with_heads` recebe `memories` como `(title, description, excerpts)` e recusa `description` vazia antes da transação (mensagem com a posição, sem o texto). Para o fluxo continuar funcionando, o `Draft` da extração ganha `description` e o esquema JSON de saída da extração a exige (campo obrigatório, `string`, com a descrição "terse synthesis of the excerpts"). O texto do *prompt* sobre a `description` (D-E8-3) e a conferência contra paráfrase em `verify.py` ficam para a M8.3.

### 5.4 Leitura (`read/`, `mcp_server.py`) — RF-22, RF-23, RF-25, D-E8-4, D-E8-5

- `list_heads`: `{"id", "title", "triggers": [description, ...], "previous"?}`, as `description`s em ordem de `event_id` (D-E8-4).
- `open_memory`: cada `trigger` como `{"event_id", "description", "excerpts"}` (D-E8-5).
- `INSTRUCTIONS`: “list_heads gives the current memories (heads) by title and, for each, `triggers`: a terse synthesis of each passage the memory came from; titles and triggers help you choose, they are not the memory. Pick every memory whose title or triggers relate to the question …” (resto igual); descrição de `list_heads`: “{id, title, triggers}”.
- *M8.4:* `list_heads(store, *, with_triggers=True)` monta os `triggers` com uma consulta em lote nova, `head_descriptions()` (`storage/`: `Database` e `Store`; a consulta por `head` estourava 1 s com 5000 `head`s); `with_triggers=False` devolve o formato sem a chave, para a condição `agent_plain` da M8.5. `harness.answer` recebe `with_triggers=True` e repassa ao `list_heads`; o servidor MCP não expõe a opção. A chave `triggers` sai entre `title` e `previous`. A descrição de `open_memory` passou a citar “event id, description and excerpts”. O *harness* continua importando `INSTRUCTIONS` e `READ_TOOL_DESCRIPTIONS` do servidor.

### 5.5 Avaliação (`evaluation/`) — D-E8-7, D-E8-8

- `CONDITIONS = ("agent_plain", "agent", "agent_checked", "flat_dated")`: `agent_plain` é a resposta conferida do *harness* com o `list_heads` sem `triggers` (como na E7), no mesmo banco; `agent` e `agent_checked` são a resposta inicial e a conferida com síntese, da mesma chamada.
- `summary.json`: meta de D-E8-8, mudanças entre `agent_plain` e `agent` e entre `agent` e `agent_checked`, custo por resposta.
- *M8.5:* `agent_plain` é uma segunda chamada do *harness* (`with_triggers=False`) antes da de `agent`/`agent_checked`; só a resposta conferida vira condição, com a chamada inteira como uso (a inicial dela não é julgada). `summary.json`: `changes` = `{agent_plain_to_agent, agent_to_agent_checked}`; `objective` = `{worsened, agent_plain_correct, agent_correct, parts: {agent_at_least_plain, no_regression}, met}` (`flat_dated` sai da meta); o `limit` segue o de `agent_checked`. O custo de `agent_plain` entra uma vez em `stages["answer"]`; o de `agent` continua só informativo. Retomada com `result.json` sem `agent_plain` ou com `succession` é `EvalError`. Por pergunta de duas sessões: 12 chamadas (2 de extração, 2 de consolidação, 3 + 3 do *harness*, 1 de `flat_dated`, 1 de juiz).

### 5.6 Dependências

Nenhuma nova.

### 5.7 Segurança e robustez

- Nenhuma `description` sem conferência chega ao banco; recusa visível.
- Testes sem custo (`FakeClient`); credencial como hoje.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 estado vigente primeiro: meta em D22 | §5.5; D-E8-8 | M8.5, M8.6 |
| O3 leitura por seleção: síntese no `list_heads` | §5.4 | M8.4 |
| O5 custo por resposta com a síntese | §5.5 | M8.6 |
| RF-03 `trigger` com a `description`; RF-04 conferência da extração | §5.2, §5.3 | M8.2, M8.3 |
| RF-22 a RF-25 leitura e servidor MCP | §5.4 | M8.4 |
| RF-29 *harness* (sem mudança de código) | §5.4 | M8.4 |
| RNF-02 testes sem custo; RNF-03 credencial | §5.7 | M8.2 a M8.6 |
| D6 a memória aberta não mostra os outros sucessores | §5.4 | M8.4 |
| D19 orçamento | D-E8-1 | M8.6 |
| D22 meta do O1 | D-E8-8 | M8.6 |
| Critério de saída E8: meta de D-E8-8 atingida ou desvio explicado, em perguntas inéditas | §5.5; M8.6 | M8.6 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone intermediário (nem a M8.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta, é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no WORKLOG/commit.

### M8.1 — Reconhecimento (perguntas, regra da síntese e tamanho do `list_heads`, sem custo)

Objetivo: fixar as perguntas do ensaio e medir a regra de D-E8-3 e o tamanho do `list_heads` nos bancos do teste C. Nenhum código de produção; scripts descartáveis no rascunho, resultados no WORKLOG. A aprovação da M8.1 é a aprovação deste PRD.

- [x] **M8.1 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.1.1** — As 8 primeiras *multi-session* inéditas sem abstenção, na ordem do arquivo, conferidas à mão: evidência nas falas do usuário (D-E5a-4), resposta que depende de achar memórias em sessões diferentes *`m81.py`, achado 12*
- [x] **M8.1.2** — Regra de D-E8-3 aplicada por script às 464 `description`s v2: quantas falham e por qual regra (estimativa da taxa de nova tentativa e de recusa) *`m81.py`, `m81b.py`, `m81c.py`, achados 9 e 10*
- [x] **M8.1.3** — Nos 7 bancos do teste C: `trigger`s por `head` (média e máximo) e tamanho do `list_heads` com e sem síntese *`m81.py`, achado 11*
- [x] **M8.1.4** — Ajustes registrados neste PRD (§2.3, decisões) *achados 9–12; D-E8-10 proposta*

**Critérios de aprovação**

- [x] 8 perguntas confirmadas, com o trecho da evidência de cada uma no WORKLOG.
- [x] Taxa de falha da regra medida; se passar de 20% das `description`s, proposta de ajuste da regra antes do código.
- [x] Nenhum gasto de API; nenhum dado do LongMemEval dentro do repositório.

### M8.2 — Esquema v3 e `trigger` com `description`

- [x] **M8.2 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.2.1** — `triggers.description` (NOT NULL, não vazia); `SCHEMA_VERSION = 3`; `Trigger` com `description` *`test_new_database_has_user_version_3`, `test_triggers_refuses_an_absent_or_empty_description`, `test_add_event_with_heads_refuses_before_the_transaction_and_writes_nothing`, `test_a_literal_reply_saves_the_event_and_its_memories`, `test_the_output_schema_requires_a_string_description`; refino da API em §5.3 (`*M8.2:*`)*
- [x] **M8.2.2** — `merged` copia a `description`; `check` e imutabilidade cobrem a coluna *`test_merged_points_leaving_to_the_successor_and_copies_the_triggers`, `test_broken_merge_reports_a_trigger_with_a_different_description_at_the_destination`, `test_the_description_of_a_stored_trigger_cannot_be_changed`*
- [x] **M8.2.3** — Testes de armazenamento atualizados *`tests/storage/` e as fixtures de ingestão (`FakeClient` com `description`)*

**Critérios de aprovação**

- [x] `description` vazia ou ausente é recusada pelo banco (mutação). *`test_triggers_refuses_an_absent_or_empty_description`*
- [x] Banco v2 é recusado com a mensagem de recriar. *`test_an_older_database_is_refused_with_a_message_that_says_to_recreate_it[2]`*
- [x] `merged` leva a `description` ao destino (mutação). *`test_merged_points_leaving_to_the_successor_and_copies_the_triggers`*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. *suíte rápida: 1064 passaram; cobertura total 100%*

### M8.3 — Extração com `description` conferida

- [x] **M8.3 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.3.1** — Esquema e *prompt* da extração com `description` (§5.2) *`test_the_system_prompt_has_the_description_rule_of_m8_3`, `test_the_output_schema_requires_a_string_description`*
- [x] **M8.3.2** — Conferência da `description` em `verify.py`; falha entra na nova tentativa com índice e regra, sem o texto *`test_a_word_outside_the_excerpts_and_the_title_is_refused`, `test_an_empty_description_is_refused`, `test_a_foreign_word_in_the_description_is_fixed_by_the_retry_without_repeating_text`*
- [x] **M8.3.3** — Testes com `FakeClient` *`tests/ingestion/test_extract.py`, `test_ingest.py`, `test_verify.py`*

**Critérios de aprovação**

- [x] Palavra fora dos `excerpts` e do `title` reprova; artigo ou verbo de ligação presente nos `excerpts` passa (D-E8-10); abreviatura de mês com o mês por extenso passa. *`test_a_word_outside_the_excerpts_and_the_title_is_refused`, `test_an_article_and_a_linking_verb_present_in_the_excerpts_are_accepted`, `test_a_month_abbreviation_passes_when_the_month_is_written_in_full`, `test_a_month_abbreviation_is_refused_without_the_month_in_full`*
- [x] Nova tentativa corrige; falha persistente vira recusa, nunca gravação (mutação). *`test_a_foreign_word_in_the_description_is_fixed_by_the_retry_without_repeating_text`, `test_an_empty_description_is_retried_and_a_persistent_one_is_discarded_not_saved`, `test_a_persistent_foreign_word_in_the_description_discards_the_memory_and_saves_the_rest`, `test_an_empty_description_never_reaches_the_storage`*
- [x] Mensagens não repetem o texto do `event`, do `title` nem da `description`. *`test_the_description_is_refused_together_with_the_excerpts_and_does_not_repeat_text`, `test_a_foreign_word_in_the_description_is_fixed_by_the_retry_without_repeating_text`*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. *1088 passaram, cobertura total 100%*

### M8.4 — Síntese no `list_heads` e instruções

- [x] **M8.4 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.4.1** — `list_heads` com `triggers` e `open_memory` com a `description` em cada `trigger` (§5.4) *`test_list_heads_returns_every_head_by_id_pending_included`, `test_open_memory_of_a_consolidated_head`*
- [x] **M8.4.2** — `INSTRUCTIONS` e descrições de ferramenta atualizadas (servidor MCP e *harness*) *`test_a_client_receives_the_new_instructions_and_read_tool_descriptions`, `test_the_harness_reads_the_same_instructions_text_as_the_mcp_server`*
- [x] **M8.4.3** — Testes de leitura, servidor MCP e *harness* *`tests/read/test_reader.py`, `tests/test_mcp_server.py`, `tests/test_harness.py`*

**Critérios de aprovação**

- [x] `list_heads` traz as `description`s de cada `head` em ordem de `event_id`; `open_memory` continua sem os outros sucessores (D6). *`test_list_heads_gives_the_descriptions_of_a_merged_head_by_event_id`, `test_list_heads_without_triggers_has_the_format_without_the_key`, `test_open_memory_of_the_depths_is_consolidated_and_exposes_no_successor`*
- [x] O *harness* e o servidor MCP usam o mesmo texto de instruções.
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto.

### M8.5 — Avaliação com e sem síntese

- [x] **M8.5 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.5.1** — Condição `agent_plain` no lugar de `succession` (§5.5); juiz com a ordem nova *(`test_agent_plain_gets_list_heads_without_triggers_and_agent_with_them`, `test_each_label_goes_back_to_the_condition_that_was_drawn_for_it`)*
- [x] **M8.5.2** — `summary.json` com a meta de D-E8-8, mudanças e custo por resposta; ajuda do `eval` *(`test_the_summary_has_hash_models_date_calls_tokens_and_costs_and_is_written_to_disk`, `test_eval_help_names_the_four_conditions`)*

**Critérios de aprovação**

- [x] `agent_plain` usa o `list_heads` sem `triggers` no mesmo banco; `agent` e `agent_checked` saem de uma chamada; custo de cada chamada contado uma vez. *(`test_agent_plain_gets_list_heads_without_triggers_and_agent_with_them`, `test_a_question_with_two_sessions_makes_exactly_12_calls_to_the_llm`, `test_result_json_has_the_fields_of_the_prd_and_the_cost_of_each_stage`)*
- [x] Meta calculada certo nos casos limite (empate, uma regressão). *(`test_the_objective_is_met_in_a_tie_with_no_regression`, `test_one_regression_fails_part_b_even_with_more_correct_than_agent_plain`, `test_agent_below_agent_plain_fails_part_a`)*
- [x] Retomada com `result.json` no formato da E7 é `EvalError`. *(`test_a_result_json_in_the_e7_format_is_an_error_and_is_not_migrated`)*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. *(suíte rápida: 1096 passaram, cobertura 100%)*

### M8.6 — Ensaio real e encerramento

- [ ] **M8.6 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M8.6.1** — `llm-memory eval` nas 8 perguntas de D-E8-9, com 10 distratores, dentro de D-E8-1 — *`eval` saiu com 0 em 878 s; 8 `result.json` e `summary.json`; custo US$ 1,4041 (acima do teto, achado 18)*
- [ ] **M8.6.2** — Rótulos não `correct`, mudanças entre condições e recusas de `description` conferidos à mão — *`result.json` das 8 perguntas lidos: os 12 rótulos não `correct` e as 7 mudanças conferidos, nenhum rótulo errado; recusas de `description` não registradas pelo `eval` (achado 15)*
- [ ] **M8.6.3** — O1 contra a meta de D-E8-8; O5; proposta para a conferência (D-E8-6) — *`summary.json` (`objective`, `changes`, `input_tokens_per_answer`, `cost`); achados 13 a 17*
- [ ] **M8.6.4** — `llm-memory ask` real; suíte inteira com os `slow` em 3.12 e 3.13; `check` nos bancos; busca da credencial — *`ask` em `e831120c` (banco com o mesmo hash antes e depois); `check` 8 de 8 sem problemas; suíte 1.106 passam e 1 falha (teste `slow` desatualizado, achado 19) em 3.12 e em 3.13; busca da credencial com 0 ocorrências*
- [ ] **M8.6.5** — PRD mãe: E8 no plano, RF de extração e leitura, resultado e lições; Definition of Done

**Critérios de aprovação**

- [ ] 8 de 8 `result.json` completos, ou as que faltam explicadas. — *8 de 8, nenhuma pergunta interrompida (`out/*/result.json`)*
- [ ] Gasto dentro de D-E8-1. — *não atendido por US$ 0,0041: `eval` US$ 1,4041 contra 1,40; o `ask` custou ≈ US$ 0,03 (estimado) (achado 18)*
- [ ] Meta de D-E8-8 atingida, ou desvio explicado com as causas conferidas à mão. — *meta não atingida, desvio explicado nos achados 13 e 14 (`summary.json`, `objective.met = false`)*
- [ ] `llm-memory check` sem problemas em todos os bancos do ensaio. — *`llm-memory check` nos 8 `memory.db`: “no problems found”*
- [ ] Nenhuma credencial em código, documentos, saídas do ensaio ou `git log --all -p`. — *busca literal do valor: 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saída do ensaio (com os `.db`) e `git log --all -p`*
- [ ] Checklist da §8 completo e assinado pelo responsável.

### M8.7 — Ajuste da leitura e da conferência (proposta, pedido do responsável)

*Pedido do responsável (14/12/2026): “ajuste a implementação, pois não é para ter piora nos resultados”.* Objetivo: eliminar as pioras medidas na M8.6 (achados 20 e 21) sem perder as melhoras, sem custo no código e com validação paga só depois da aprovação de D-E8-13.

- [x] **M8.7 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.7.1** — `INSTRUCTIONS` (MCP e *harness*) com a regra de D-E8-11 — *`test_the_harness_reads_the_same_instructions_text_as_the_mcp_server` (o *harness* e o MCP usam o mesmo texto) e `test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones` (o sistema termina nas `INSTRUCTIONS`); `MAX_TURNS` 6 e `MAX_CHECK_TURNS` 4 mantidos*
- [x] **M8.7.2** — `CHECK` do *harness* com a regra de D-E8-12 — *`test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones` (compara `CHECK` com o texto de D-E8-12)*
- [x] **M8.7.3** — Teste descartável nos 8 bancos da M8.6 (só `agent` e `agent_checked` e juiz, sem nova ingestão), dentro de D-E8-13 — *executado em 14/12/2026, uma execução real: US$ 0,4094 de US$ 0,60 (resposta 0,3815, juiz 0,0280); 8 de 8 perguntas completas, limite de turnos 0 vezes; rótulos e custos nos achados 22 e 23 e no WORKLOG*

**Critérios de aprovação**

- [x] Nos 8 bancos da M8.6: nenhuma pergunta `correct` em `agent_plain` (da M8.6) deixa de ser `correct` em `agent`, e nenhuma `correct` em `agent` deixa de ser em `agent_checked`. — *medido na M8.7.3: `agent_plain` correto em 5 (`gpt4_59c863d7`, `b5ef892d`, `e831120c`, `gpt4_d84a3211`, `aae3761f`), todas corretas em `agent` (6) e em `agent_checked` (7); nenhuma piora*
- [x] `ruff`, formatação e suíte inteira limpos; cobertura na meta do projeto — *parcial (M8.7.1 e M8.7.2): `ruff` e formatação limpos; 1.107 passam em 110 s, cobertura 100%*

### M8.8 — Novo ensaio real e encerramento (proposta)

- [ ] **M8.8 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

Mesmo desenho da M8.6 (8 perguntas de D-E8-9, 10 distratores), com o código da M8.7, dentro de D-E8-13. Critérios e Definition of Done da M8.6 passam para cá; meta de D-E8-8 com a parte (b) estendida a `agent` → `agent_checked` (sem piora).

### M8.9 — Paráfrase marcada no `trigger` em vez de bloqueada (D-E8-15)

*Pedido do responsável (14/12/2026): “ao invés de bloquear, marque que o trigger com um tag que indique se houve parafrase ou não”.*

- [x] **M8.9 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M8.9.1** — `triggers.paraphrase` (INTEGER NOT NULL, 0 ou 1); `SCHEMA_VERSION = 4`; `Trigger` com `paraphrase`; `merged` copia; `check` e imutabilidade cobrem a coluna — *`test_triggers_refuses_a_paraphrase_that_is_not_zero_or_one`, `test_merged_points_leaving_to_the_successor_and_copies_the_triggers_with_the_paraphrase_mark`, `test_broken_merge_reports_a_trigger_with_a_different_paraphrase_mark_at_the_destination`, `test_the_paraphrase_mark_of_a_stored_trigger_cannot_be_changed`*
- [x] **M8.9.2** — Extração: paráfrase pede nova tentativa como hoje; persistente, grava com `paraphrase = 1`; `description` vazia continua recusada — *`test_a_persistent_foreign_word_in_the_description_is_saved_marked_as_paraphrase`, `test_a_persistent_foreign_word_in_the_description_saves_the_memory_marked_as_paraphrase`, `test_an_empty_description_is_retried_and_a_persistent_one_is_discarded_not_saved`*
- [x] **M8.9.3** — Leitura: `list_heads` com o prefixo `[paraphrase] ` nas `description`s marcadas; `open_memory` com `paraphrase`; frase nas `INSTRUCTIONS` — *`test_list_heads_prefixes_the_marked_descriptions_and_keeps_triggers_as_strings`, `test_open_memory_of_a_consolidated_head`, `test_the_instructions_explain_the_paraphrase_prefix_right_after_the_triggers_sentence`*
- [x] **M8.9.4** — `eval`: `trigger`s marcados e `memory`s descartadas por pergunta e no `summary.json` — *`test_marked_triggers_and_discarded_memories_are_counted_by_question_and_in_the_summary`, `test_a_result_json_without_the_paraphrase_counts_is_an_error_and_is_not_migrated`*

**Critérios de aprovação**

- [x] Paráfrase persistente grava a `memory` com `paraphrase = 1`, nunca a descarta (mutação). — *`test_a_persistent_foreign_word_in_the_description_saves_the_memory_marked_as_paraphrase`; mutação 4 morta*
- [x] O banco recusa `paraphrase` fora de 0 e 1 e ausente; banco v3 recusado com a mensagem de recriar (mutação). — *`test_triggers_refuses_a_paraphrase_that_is_not_zero_or_one`, `test_triggers_refuses_an_absent_or_null_paraphrase`, `test_an_older_database_is_refused_with_a_message_that_says_to_recreate_it` (versões 1 a 3); mutações 1 e 2 mortas*
- [x] `merged` leva `paraphrase` ao destino (mutação). — *`test_merged_points_leaving_to_the_successor_and_copies_the_triggers_with_the_paraphrase_mark`; mutações 3 e 5 (`broken_merge`) mortas*
- [x] `ruff`, formatação e suíte inteira limpos; cobertura na meta do projeto. — *1.128 passam em 68 s, cobertura 100%*

*M8.9:* `add_event_with_heads` recebe `(title, description, excerpts, paraphrase)`; a paráfrase só pede nova tentativa (`Verification.paraphrased`) e não vira recusa; `title`s iguais ficam com a marca da `description` da primeira. `result.json` sem as contagens novas é `EvalError` (“use another --out”). Mutações em `scratchpad/m89/`: 5 de 5 mortas.

### M8.10 — Ensaio real e encerramento (proposta)

- [x] **M8.10 aprovado** (14/12/2026) com a M8.10.5 e o checklist da §8 transferidos para a M8.11 — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

Mesmo desenho e critérios da M8.8 (8 perguntas de D-E8-9, 10 distratores, meta (a), (b) e (c)), com o código da M8.9; orçamento de D-E8-16 (US$ 1,40, `--max-cost-usd 1.20`). Definition of Done passa para cá.

**Submilestones**

- [x] **M8.10.1** — `eval` nas 8 perguntas dentro de D-E8-16 — *código 0, 841 s, 8 de 8, US$ 1,3479 (achado 25)*
- [x] **M8.10.2** — Rótulos, mudanças e paráfrases conferidos à mão — *rótulos certos; 1 `wrong` fixo (0a995998) e 1 piora (6d550036); 3 paráfrases lidas (achados 26 a 28)*
- [x] **M8.10.3** — O1 contra a meta (a, b, c) e O5 — *(a) e (b) não atingidas; (c) atingida; O5 no achado 29*
- [x] **M8.10.4** — `ask`, suíte 3.12/3.13, `check`, credencial — *`ask` gpt4_d84a3211 US$ 185 correto, `memory.db` com o mesmo hash; 1.128 passam em 3.12 (130 s) e 3.13 (80 s), cobertura 100%; `check` sem problemas nos 8 bancos; credencial 0*
- [ ] **M8.10.5** — PRD mãe e Definition of Done, sem nota — ***Transferido para a M8.11** na aprovação da M8.10 (responsável, 14/12/2026): o responsável pediu um teste mais amplo antes do encerramento*

**Critérios de aprovação**

- [x] 8 de 8 `result.json` ou faltas explicadas. — *8 de 8*
- [x] Gasto dentro de D-E8-16. — *US$ 1,3479 de 1,40 (teto 1,20 conferido entre perguntas); `ask` ≈ US$ 0,05*
- [x] Meta (a), (b) e (c) atingida ou desvio explicado. — *(a) 6 < 7 e (b) 1 piora: desvio no achado 26; (c) 0 pioras. **Desvio aceito pelo responsável em 14/12/2026***
- [x] `check` sem problemas. — *8 de 8 bancos*
- [x] Nenhuma credencial. — *busca literal: 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saída do ensaio (com `.db`) e `git log --all -p`*
- [ ] Checklist da §8 assinado pelo responsável. ***Transferido para a M8.11** (14/12/2026)*

### M8.11 — Teste amplo com perguntas inéditas e encerramento (proposta, pedido do responsável)

- [x] **M8.11 aprovado** (15/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

Pedido do responsável (14/12/2026): “faça um teste mais amplo com novas perguntas”. Sem código novo: o `eval` da M8.10 (código com a correção `22209dd`, achado 30) em 15 perguntas nunca usadas nos ensaios do projeto (nenhum id citado nos PRDs nem no WORKLOG), 10 distratores, tipos que a E8 ainda não mediu. Sorteio com `random.Random(811)` entre as não usadas, sem abstenção (todas as 78 de `knowledge-update` já foram usadas):

| Tipo | Perguntas |
|---|---|
| `multi-session` (6) | `1c549ce4`, `36b9f61e`, `a4996e51`, `a96c20ee`, `8cf4d046`, `09ba9854` |
| `temporal-reasoning` (6) | `gpt4_f420262c`, `bbf86515`, `gpt4_d6585ce8`, `gpt4_b4a80587`, `2a1811e2`, `gpt4_e414231e` |
| `single-session-user` (3) | `d52b4f67`, `ec81a493`, `1faac195` |

Meta (D-E8-17): na resposta entregue, `agent_checked` ≥ `agent_plain` e 0 pioras de `agent_plain` para `agent_checked`; (a) e (b) de D-E8-8 medidas e relatadas, sem bloquear. Definition of Done passa para cá.

**Submilestones**

- [x] **M8.11.1** — `eval` nas 15 perguntas dentro de D-E8-17 — *código 0, 1.600 s, 15 de 15, US$ 2,5018 (achado 31)*
- [x] **M8.11.2** — Rótulos, mudanças e paráfrases conferidos à mão, por tipo de pergunta — *15 rótulos conferidos contra o gabarito; 1 erro (`ec81a493`) e 1 mudança; 6 paráfrases lidas (achados 32 a 34)*
- [x] **M8.11.3** — Meta de D-E8-17, (a) e (b) de D-E8-8 e O5 — *meta atingida (15 ≥ 14, 0 pioras); (a) 14 ≥ 14; (b) 0; O5 no achado 35*
- [x] **M8.11.4** — `check`, credencial, suíte 3.12/3.13 com os lentos — *`check` sem problemas nos 15 bancos; 0 ocorrências de credencial; 1131 passed em 3.12 e em 3.13; `ruff` limpo*
- [x] **M8.11.5** — PRD mãe e Definition of Done, sem nota — *DoD assinada pelo responsável em 15/12/2026; PRD mãe v1.57*

**Critérios de aprovação**

- [x] 15 de 15 `result.json` ou faltas explicadas. — *15 de 15*
- [x] Gasto dentro de D-E8-17. — *US$ 2,5018 de US$ 2,80, uma execução*
- [x] Meta de D-E8-17 atingida ou desvio explicado com as causas conferidas à mão. — *atingida; o único erro, `ec81a493`, conferido à mão (achado 33)*
- [x] `check` sem problemas; nenhuma credencial. — *15 `check` sem problemas; 0 ocorrências em `src`, `tests`, `docs`, `WORKLOG.md`, saída do `eval` e `git log --all -p`*
- [x] Checklist da §8 assinado pelo responsável. — *15/12/2026: “aprovado, assino a DoD, faça o merge e a tag”*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M8.1 Reconhecimento | E7; D-E8-3, D-E8-9 | 0,25 d |
| M8.2 Esquema v3 | M8.1; D-E8-2 | 0,25 d |
| M8.3 Extração | M8.2; D-E8-3 | 0,5 d |
| M8.4 Leitura | M8.2; D-E8-4, D-E8-5 | 0,25 d |
| M8.5 Avaliação | M8.4; D-E8-7, D-E8-8 | 0,5 d |
| M8.6 Ensaio e encerramento | M8.3, M8.5; D-E8-1, D-E8-6, D-E8-8 | 0,5 d |
| M8.7 Ajuste (proposta) | M8.6; D-E8-11 a D-E8-13 | 0,25 d |
| M8.8 Novo ensaio (interrompido) | M8.7; D-E8-13 | 0,25 d |
| M8.9 Paráfrase marcada | M8.8; D-E8-15 | 0,5 d |
| M8.10 Ensaio | M8.9 | 0,25 d |
| M8.11 Teste amplo e encerramento (proposta) | M8.10; D-E8-17 | 0,25 d |
| **Total** | | **≈ 2,25 dias úteis** (macroetapa nova, sem estimativa no PRD mãe) |

## 8. Definition of Done da E8

- [x] Todos os critérios de M8.1–M8.6 marcados, com evidência. — *M8.1 a M8.11 aprovadas (M8.8 interrompida e substituída pela M8.10)*
- [x] Toda `description` gravada passou pela conferência; recusa sempre visível, sem *fallback*. — *testes da M8.3; no ensaio o `eval` não registra as descartadas (achado 15)*
- [x] `list_heads` com a síntese no servidor MCP e no *harness*. — *M8.4; no ensaio, `agent` com síntese e `agent_plain` sem*
- [x] O1 medido nas 8 perguntas com 10 distratores, com e sem síntese, antes e depois da conferência; meta de D-E8-8 atingida ou desvio explicado. — *medido na M8.10 (8 perguntas: (a) e (b) não atingidas, desvio aceito, achado 26) e na M8.11 (15 inéditas: meta de D-E8-17, (a) e (b) atingidas, achado 31)*
- [x] O5 medido com a síntese. — *achado 29 (M8.10: `summary.json`, `cost.per_answer`, `input_tokens_per_answer`)*
- [x] `consolidation` sem mudança de comportamento. — *`git diff --stat feat/memoria-llm...HEAD -- src/llm_memory/consolidation` vazio*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. — *busca literal: 0 ocorrências (ver critérios da M8.6)*
- [x] Documentação suficiente para quem retomar o projeto sem contexto adicional (PRDs e WORKLOG; sem README). — *PRD da E8, PRD mãe v1.57 e WORKLOG (arquivo da E8)*
- [x] Merge e tag realizados; PRD mãe atualizado. — *merge `--no-ff` em `feat/memoria-llm` e tag `e8-sintese-list-heads` (15/12/2026); PRD mãe v1.57*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E8-1 (D19) | Qual o orçamento de custo real da E8? | M8.6 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: **US$ 1,40**, todo no ensaio (a M8.1 não gasta); `--max-cost-usd 1.35`; 8 perguntas a ≈ US$ 0,17 (achado 8). Alternativa: 6 perguntas, US$ 1,10 e teto 1,05 |
| D-E8-2 | Como gravar a `description`? | M8.2 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: coluna `description` em `triggers` (uma por `memory` × `event`, ao lado dos `excerpts`), esquema v3 sem migração, como D-E3-3: banco v2 é recusado e recriado |
| D-E8-3 | Como garantir a síntese sem paráfrase? | M8.1, M8.3 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: regra no *prompt* (texto da v2, achado 4) e conferência por código: palavras só dos `excerpts` e do `title` (abreviatura de mês permitida), sem artigos nem verbos de ligação; falha na mesma nova tentativa dos `excerpts` (D20); persistente, recusa. `;` não é exigido |
| D-E8-4 | Como mostrar a síntese no `list_heads`? | M8.4 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: `triggers` como lista das `description`s do `head`, em ordem de `event_id`, sem limite; limite só se a M8.1 medir `head` com mais de 5 `trigger`s |
| D-E8-5 | O `open_memory` também mostra a `description`? | M8.4 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: sim, em cada `trigger` (`{event_id, description, excerpts}`): custo desprezível e o mesmo vocabulário nas duas ferramentas |
| D-E8-6 | A conferência continua obrigatória? | M8.6 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: sim durante a E8 (D-E7-3 vale); o `eval` mede a resposta antes e depois na mesma chamada, sem custo a mais; a M8.6 propõe manter, tornar opcional ou remover, com os números |
| D-E8-7 | Como comparar com e sem síntese no `eval`? | M8.5 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: condição `agent_plain` (resposta conferida sem `triggers` no `list_heads`, como na E7) no lugar de `succession`, que foi a pior em todas as etapas e não decide nada aqui; juiz continua com 4 rótulos |
| D-E8-8 (D22) | Qual a meta do O1 na E8? | M8.6 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**, fixada antes do ensaio: nas 8 perguntas, (a) `agent` (com síntese, sem conferência) com pelo menos tantos `correct` quanto `agent_plain` (sem síntese, com conferência); (b) nenhuma pergunta `correct` em `agent_plain` deixa de ser `correct` em `agent`. Custo por resposta registrado, sem meta |
| D-E8-9 | Quais perguntas? | M8.1, M8.6 | **Decidido em 14/12/2026** (responsável confirmou a proposta). **Proposta**: as 8 primeiras *multi-session* inéditas sem abstenção, na ordem do arquivo (`0a995998`, `6d550036`, `gpt4_59c863d7`, `b5ef892d`, `e831120c`, `3a704032` e as duas seguintes), confirmadas na M8.1; 10 distratores do `_s` por pergunta (achado 6) |
| D-E8-10 | A regra de D-E8-3 fica como está, com 30% de falha (achado 9)? | M8.3 | **Decidido em 14/12/2026 com a alternativa:** o *prompt* continua pedindo o formato telegráfico, sem artigos nem verbos de ligação, e a `description` fora desse formato é aceita por ora (nem removida nem recusada); a conferência contra paráfrase fica como em D-E8-3, com nova tentativa (D20) e recusa. **Proposta**: o código **remove** os *tokens* `a`, `an`, `the`, `is`, `are`, `was`, `were`, `be`, `been`, `being` da `description` em vez de recusá-la (o formato telegráfico pedido, sem custo e sem nova tentativa); a regra de palavras fica como em D-E8-3 (só palavras dos `excerpts` e do `title`, abreviatura de mês): 12,5% das `description`s e 38% dos `event`s na primeira tentativa (achados 9 e 10), nova tentativa pelo D20 (até 2), recusa medida no ensaio. Alternativa: retirar só a conferência de artigos e verbos e deixá-la no *prompt* (formato não garantido, achado 4) |
| D-E8-11 | Como evitar que o `agent` responda só pelos `triggers`? | M8.7 | **Decidido em 14/12/2026 com a variante do responsável:** ao não achar a informação na `memory` aberta, mesmo conferindo o `event`, retroagir pelo `previous` repetindo a busca até a semente ou até um nó que registre explicitamente que a informação não existe. Texto: “Triggers only point to a memory: never answer from them, or conclude that something is missing, without opening the memory. For counts, totals, amounts or lists, open every candidate memory. When an opened memory, including the full text of its events (open_event when an event comes back truncated), does not state the information asked, go back: open its `previous` and repeat the same search there (the memory, then its events), version after version, until you find the information, reach the first version (one without `previous`), or reach a memory or event that explicitly states that the information does not exist. Only then say you don't know.” **Proposta**: acrescentar às `INSTRUCTIONS`: “Triggers only point to a memory: never answer from them or conclude that something is missing without opening the memory. For counts, totals, amounts or lists, open every candidate memory, and when an opened memory does not state the detail asked (an amount, a date), follow `previous`: older versions may hold it.” (achado 20) |
| D-E8-12 | Como evitar que a conferência piore respostas? | M8.7 | **Decidido em 14/12/2026** (responsável confirmou a proposta; conferência mantida, D-E8-6 continua obrigatória); implementado em `4a25abb`. **Proposta**: trocar no `CHECK` “without inferring anything … must state it, not just be compatible with it” por: “Keep the ordinary meaning of the user's own words (a solo project is one the user leads; a kit used in a diorama is a kit; “last month” said recently is within the last month). Change the answer only if an opened memory or event contradicts it or the fact asked is not there at all; do not turn a definite count into a range or a doubt.” (achado 21) |
| D-E8-13 (D19) | Qual o orçamento do ajuste? | M8.7, M8.8 | **Decidido em 14/12/2026** (responsável confirmou a proposta): US$ 0,60 na M8.7.3 e US$ 1,40 na M8.8 (`--max-cost-usd 1.20`). **Proposta**: US$ 0,60 no teste descartável da M8.7 (8 perguntas × `agent`/`agent_checked` ≈ US$ 0,06 + juiz) e US$ 1,40 no novo ensaio com `--max-cost-usd 1.20` (o teto é conferido entre perguntas e uma pergunta custou até US$ 0,16, achado 18): **US$ 2,00** a mais. Ressalva: 8 perguntas não garantem ausência de piora em outras; o ajuste é medido nas mesmas perguntas que o motivaram |
| D-E8-14 | Como seguir depois da interrupção da M8.8 (achado 24)? | M8.8 | Proposta **substituída pelo responsável em 14/12/2026** por D-E8-15 (marcar em vez de bloquear). Proposta: (1) diagnóstico de até US$ 0,05: extrair de novo só as sessões de `gpt4_59c863d7` com o *prompt* atual, registrando as palavras recusadas, para ver se é paráfrase de fato ou artefato da regra (por exemplo `s` de “user's”, números escritos de outro jeito); (2) se for artefato, corrigir a regra num submilestone com teste, sem afrouxar o bloqueio de paráfrase; (3) novo ensaio completo das 8 perguntas, US$ 1,40 com `--max-cost-usd 1.20`. Total ≈ US$ 1,45 a mais (o saldo de D-E8-13, ≈ US$ 1,09, não cobre as 8) |
| D-E8-15 | Paráfrase bloqueia ou marca o `trigger`? | M8.9 | **Decidido pelo responsável em 14/12/2026:** marca. A conferência de palavras de D-E8-3 continua e continua pedindo nova tentativa (D20, até 2); se a paráfrase persiste, a `memory` é gravada e o `trigger` leva `paraphrase = 1` em vez de ser descartado. `description` vazia continua recusada. Altera D-E8-3 e D-E8-10. Implementação proposta pelo orquestrador: coluna `triggers.paraphrase` (0/1, NOT NULL), esquema v4 sem migração; `list_heads` mostra a `description` marcada com o prefixo `[paraphrase] `; `open_memory` leva `paraphrase` em cada `trigger`; uma frase nas `INSTRUCTIONS`; o `eval` conta `trigger`s marcados e `memory`s descartadas (achado 15) |
| D-E8-17 (D19) | Tamanho, meta e orçamento do teste amplo? | M8.11 | **Decidido em 14/12/2026** (responsável confirmou a proposta de 15 perguntas). **Proposta**: 15 perguntas inéditas (tabela da M8.11); meta na resposta entregue (`agent_checked` ≥ `agent_plain`, 0 pioras de `agent_plain` para `agent_checked`), (a) e (b) relatadas; orçamento US$ 2,80 com `--max-cost-usd 2.50`, uma execução (M8.10: US$ 0,17 por pergunta; duas perguntas têm 5 sessões e custam mais). Alternativa menor: 10 perguntas (4, 4 e 2), US$ 1,90 com `--max-cost-usd 1.60` |
| D-E8-16 (D19) | Orçamento da M8.10? | M8.10 | **Decidido em 14/12/2026** (responsável confirmou a proposta): US$ 1,40, `--max-cost-usd 1.20`, uma execução |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Ganho do teste C ser ruído (7 perguntas, uma amostra) | Perguntas inéditas de outro tipo e meta fixada antes (D-E8-8); desvio explicado à mão |
| Regra de D-E8-3 recusar memórias válidas | Taxa medida na M8.1 antes do código; ajuste proposto se passar de 20% |
| `list_heads` crescer demais em bases grandes | `trigger`s por `head` medidos na M8.1 (D-E8-4); custo por resposta no O5 |
| Bancos v2 deixarem de abrir | Esquema sem migração já é a regra do projeto (D-E3-3); bancos do `eval` são recriados a cada execução |
