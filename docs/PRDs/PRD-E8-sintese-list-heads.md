# PRD E8 — Síntese do `trigger` junto do nome da memória

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 14/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E8** (nova, depois da E7), objetivos O1, O3 e O5 (§2), RF-03 e RF-04 (`trigger` e conferência da extração), RF-22 a RF-25 (leitura), RF-29 (*harness*), RNF-02, RNF-03, decisões D6, D19, D22 |
| Pré-requisitos | E0 a E7 concluídas (tags `e0-fundacao` … `e7-harness-conferencia`; merge da E7 `0ff544c`) |
| Branch | `e8/sintese-list-heads`, criada a partir de `feat/memoria-llm` em 14/12/2026 (tag `e8-sintese-list-heads` no commit de merge) |
| Status | **M8.5 concluída e aprovada por critérios** (14/12/2026): `eval` com `agent_plain` e a meta de D-E8-8; M8.6 (ensaio real) a seguir. Antes: M8.4 aprovada por critérios (14/12/2026). |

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
- Conferência (D-E8-3, D-E8-10): `description` não vazia; toda palavra (sequência de letras ou dígitos, sem diferenciar maiúsculas) aparece no texto normalizado dos `excerpts` ou do `title`, com a exceção das abreviaturas de mês (`jan` … `dec`) quando o mês aparece por extenso. Falha entra no mesmo pedido de nova tentativa dos `excerpts` (D20: até 2), com o índice e a regra violada, sem repetir o texto.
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

- [ ] **M8.6.1** — `llm-memory eval` nas 8 perguntas de D-E8-9, com 10 distratores, dentro de D-E8-1
- [ ] **M8.6.2** — Rótulos não `correct`, mudanças entre condições e recusas de `description` conferidos à mão
- [ ] **M8.6.3** — O1 contra a meta de D-E8-8; O5; proposta para a conferência (D-E8-6)
- [ ] **M8.6.4** — `llm-memory ask` real; suíte inteira com os `slow` em 3.12 e 3.13; `check` nos bancos; busca da credencial
- [ ] **M8.6.5** — PRD mãe: E8 no plano, RF de extração e leitura, resultado e lições; Definition of Done

**Critérios de aprovação**

- [ ] 8 de 8 `result.json` completos, ou as que faltam explicadas.
- [ ] Gasto dentro de D-E8-1.
- [ ] Meta de D-E8-8 atingida, ou desvio explicado com as causas conferidas à mão.
- [ ] `llm-memory check` sem problemas em todos os bancos do ensaio.
- [ ] Nenhuma credencial em código, documentos, saídas do ensaio ou `git log --all -p`.
- [ ] Checklist da §8 completo e assinado pelo responsável.

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M8.1 Reconhecimento | E7; D-E8-3, D-E8-9 | 0,25 d |
| M8.2 Esquema v3 | M8.1; D-E8-2 | 0,25 d |
| M8.3 Extração | M8.2; D-E8-3 | 0,5 d |
| M8.4 Leitura | M8.2; D-E8-4, D-E8-5 | 0,25 d |
| M8.5 Avaliação | M8.4; D-E8-7, D-E8-8 | 0,5 d |
| M8.6 Ensaio e encerramento | M8.3, M8.5; D-E8-1, D-E8-6, D-E8-8 | 0,5 d |
| **Total** | | **≈ 2,25 dias úteis** (macroetapa nova, sem estimativa no PRD mãe) |

## 8. Definition of Done da E8

- [ ] Todos os critérios de M8.1–M8.6 marcados, com evidência.
- [ ] Toda `description` gravada passou pela conferência; recusa sempre visível, sem *fallback*.
- [ ] `list_heads` com a síntese no servidor MCP e no *harness*.
- [ ] O1 medido nas 8 perguntas com 10 distratores, com e sem síntese, antes e depois da conferência; meta de D-E8-8 atingida ou desvio explicado.
- [ ] O5 medido com a síntese.
- [ ] `consolidation` sem mudança de comportamento.
- [ ] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git.
- [ ] Documentação suficiente para quem retomar o projeto sem contexto adicional (PRDs e WORKLOG; sem README).
- [ ] Merge e tag realizados; PRD mãe atualizado.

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

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Ganho do teste C ser ruído (7 perguntas, uma amostra) | Perguntas inéditas de outro tipo e meta fixada antes (D-E8-8); desvio explicado à mão |
| Regra de D-E8-3 recusar memórias válidas | Taxa medida na M8.1 antes do código; ajuste proposto se passar de 20% |
| `list_heads` crescer demais em bases grandes | `trigger`s por `head` medidos na M8.1 (D-E8-4); custo por resposta no O5 |
| Bancos v2 deixarem de abrir | Esquema sem migração já é a regra do projeto (D-E3-3); bancos do `eval` são recriados a cada execução |
