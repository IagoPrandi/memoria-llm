# PRD E6 — Leitura por seleção e extração com valores

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 14/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E6** (§13.1), objetivos O1, O3 e O5 (§2), RF-02, RF-22 a RF-25 (§7.1, §7.4), RNF-02, RNF-03, riscos R1 e R3, decisões D6, D10, D19, D22 |
| Pré-requisitos | E0 a E5b concluídas (tags `e0-fundacao` … `e5b-avaliacao`; merge da E5b `6725eae`) |
| Branch | `e6/leitura-extracao`, criada a partir de `feat/memoria-llm` em 14/12/2026, depois do merge da E5b (tag `e6-leitura-extracao` no commit de merge) |
| Status | **E6 concluída** (14/12/2026): M6.5 aprovada pelo responsável com a parte (b) da meta de D-E6-9 não atingida (`agent` 9 × `flat_dated` 10; desvio aceito); Definition of Done assinada; merge em `feat/memoria-llm` e tag `e6-leitura-extracao`. Antes: **M6.5 entregue** (14/12/2026), ensaio com US$ 0,5657. |

---

## 1. Objetivo

Responder à pergunta da E6: **“Com a leitura no modelo de *skill* e `title`s que carregam o valor, o agente responde com o estado vigente pelo menos tão bem quanto a memória plana com datas, também numa base com distratores?”**

A E5b mediu a memória contra a memória plana com datas: `agent` 19 `correct`, `flat_dated` 22, nas 22
respondíveis (PRD da E5b, n.º 20); dois dos três erros do `agent` foram de leitura e um de memória
(PRD da E5b, n.º 21). A M6.1 (§2.3) refez a leitura e a extração em scripts descartáveis e mediu: com as
duas mudanças, `agent` 11 de 11 e `flat_dated` 11 de 11 (achado 10). O responsável fixou a direção da
leitura: *o `title` serve para escolher a `memory`; escolhida, a `memory` e os seus `event`s entram no
contexto, como o corpo de uma skill* (D-E6-2). Ao fim deste PRD:

```
llm-memory eval longmemeval_oracle.json --haystack longmemeval_s_cleaned.json --distractors 4 \
  --out <pasta fora do repositório> --question-id … (as 10 de D-E6-8) --max-cost-usd 0.85
# 10 questions (6 current, 4 previous): agent 10 correct / 0 other_version; flat_dated 9 / 1 (números ilustrativos)
```

1. **extrai** `title`s que dizem o valor de cada `excerpt` e a ocorrência a que ele se refere (D-E6-6);
2. **lê** no modelo de *skill*: `list_heads` com `id`, `title` e a marca `previous`; `open_memory`
   entrega a `memory`, o `title` da `previous` e o texto e a data de cada `event` (D-E6-2 a D-E6-5);
3. **instrui** o agente a abrir antes de responder e a seguir `previous` nas perguntas sobre o valor
   anterior (`INSTRUCTIONS`, §5.4);
4. **julga** com o Sonnet 5.5 e a regra nova de abstenção (D-E6-7);
5. **mede** numa base com 4 sessões distratoras por pergunta, contra a meta do O1 fixada antes do
   ensaio (D-E6-8, D-E6-9 (D22)).

A E6 **não** muda a `consolidation` nem o armazenamento: só a extração (o *prompt*), a leitura, o
servidor MCP e a avaliação.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 14/12/2026 | Consequência para este PRD |
|---|---|---|
| Extração | `SYSTEM_PROMPT` da E2 em [extract.py](../../src/llm_memory/ingestion/extract.py): “no dates unless they are the fact itself” | Texto do `title` muda (D-E6-6); verificação literal e novas tentativas (D20) sem mudança |
| Leitura | [reader.py](../../src/llm_memory/read/reader.py): `list_heads` só `id`/`title`; `open_memory` com `previous` como número e `trigger`s sem data; `open_event` à parte | Muda o que cada ferramenta entrega (§5.3); D6 e O3 alterados (D-E6-2) |
| Servidor MCP | `INSTRUCTIONS` e `READ_TOOL_DESCRIPTIONS` em [mcp_server.py](../../src/llm_memory/mcp_server.py); sem estado entre chamadas | Texto novo (§5.4); continua sem estado (D-E6-4) |
| Avaliação | `eval` da E5b: *oracle*, três condições, juiz Haiku 5.5 (D-E5b-4), sem distratores (D-E5b-8) | Juiz Sonnet 5.5 (D-E6-7); sessões distratoras do `_s` (D-E6-8) |
| E5b | Concluída em 14/12/2026 (merge `6725eae`, tag `e5b-avaliacao`); meta (b) do O1 não atingida, desvio aceito | Base da E6 |
| Testes | 965 com os `slow`, cobertura 100% (PRD da E5b, n.º 25) | Testes afetados: achado 7 |

### 2.2 Medições sem custo (14/12/2026)

Leitura dos 26 `memory.db` e `result.json` do ensaio da E5b e do *oracle* (*cleaned*), em
`<rascunho>`; script descartável `medir_e6.py`; nenhuma chamada à API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **O agente não vê o histórico** | Em `10e09553` e `e66b632c` o `head` aberto tinha `previous` (M1 e M10, certos), o agente parou no `head`; em `e66b632c` calculou o recorde antigo pelo atual (“26:30 + 1,5 min ≈ 28:00”; certo: 27:45). `list_heads` não marca quem tem histórico e `open_memory` dá `previous` só como número | `list_heads` com `previous`; `open_memory` com o `title` da `previous`; `INSTRUCTIONS` que mandam seguir a cadeia e proíbem calcular o valor antigo (D-E6-2, §5.4) |
| 2 | **O agente responde pelo `title`** | 11 de 26 respostas sem nenhuma ferramenta (PRD da E5b, n.º 23); em `e61a7584` respondeu pelo `title` “6 meses” sem abrir | `INSTRUCTIONS`: abrir toda `memory` relacionada antes de responder (§5.4) |
| 3 | **`title` sem o valor do `excerpt`** | `e61a7584`: o `excerpt` “I've had my cat, Luna, for about 9 months now” sob o `title` “The user has a cat named Luna.”; a `consolidation` fez `merge` na M1 e o `head` “6 months” ficou vigente. `10e09553`: os `title`s perderam “7/10” e “7/22” (viagens distintas) e a `consolidation` ligou uma à outra por `supersede` | Extração v2: o `title` diz todo valor dos seus `excerpts` e a ocorrência; um fato por `memory` (D-E6-6) |
| 4 | **O agente não vê datas** | A `flat_dated` recebe a data de cada `memory`; o `agent` só a teria por `open_event` (0 chamadas na E5b) | Data do `event` em `open_memory` (D-E6-5); D10 continua valendo para a `consolidation` |
| 5 | **Tamanho do `event`** | *Oracle*, 156 sessões *knowledge update*: só falas do usuário (como o `eval` ingere, D-E5a-4) mediana 1.365 caracteres, p90 1.834, máx. 3.514; sessão completa mediana 13.710, p90 17.468, máx. 23.055; `_s`, 3.706 sessões completas: mediana 10.474, p90 16.986, máx. 78.117. O `ingest` aceita até 200.000 (D-E2-9) | Entregar o `event` inteiro sem limite estoura o contexto numa conversa real; limite em D-E6-3. A M6.1 só mediu `event`s curtos (risco no §10) |
| 6 | **Erros do juiz na E5b** | `2133c1b5_abs`: as três respostas rejeitam “Shinjuku” e citam o Harajuku, o juiz deu `wrong` (certo: `abstained`, PRD da E5b, n.º 22) | Regra de abstenção reescrita e juiz testado na M6.1 (achado 14) |
| 7 | **Testes que cobrem o que muda** | Referências a `list_heads`, `open_event`, `INSTRUCTIONS`, `READ_TOOL_DESCRIPTIONS` ou `SYSTEM_PROMPT`: `tests/test_mcp_server.py` 14, `tests/read/test_reader.py` 11, `tests/evaluation/test_agent.py` 10, `tests/ingestion/test_extract.py` 5, `tests/test_cli_serve.py` 2 | Escopo de testes das M6.2 a M6.4 |

### 2.3 Medições da M6.1 (14/12/2026)

Pedido do responsável: “olhe para os resultados obtidos na sessão "item 5b do prd memoria-llm" […]
proponha melhorias […] teste as melhorias”. Scripts descartáveis em `<rascunho>/an/` (`variante.py`
com as leituras v2 e v3, `extracao_v2.py`, `fase1.py`, `fase2.py`, `juiz_v2.py`), aplicando as
variantes em tempo de execução sobre o código da E5b, sem tocar no repositório; credencial lida do
`.env` pelo código do projeto. **Gasto: US$ 0,7603 e 305 chamadas** (D-E6-1). Respostas não
`correct`, e todas as da fase 2, conferidas à mão.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 8 | **Leitura v2 nos 26 bancos da E5b** | Só o `agent`, mesmas `memory`: `list_heads` com `previous`, `open_memory` com `previous_title` e a data de cada `trigger`, `INSTRUCTIONS` v2. **21 de 22** conferido (juiz 20: em `e493bb7c` deu `wrong` a “acima da cama”, a mesma resposta que deu `correct` na E5b); corrigiu `10e09553` e `e66b632c`; `e61a7584` continua errada (achado 3). *Tokens* de entrada 3.145 por resposta (E5b 2.314), 2,04 turnos; US$ 0,1926 | Os dois erros de leitura da E5b eram de leitura de fato; o de memória pede a extração |
| 9 | **Extração v2 em 2 perguntas** | `title`s novos: “The user has had Luna for about 6 months.” e “… for about 9 months.”; “… on 7/10” e “… on 7/22”; US$ 0,0014 | A causa do achado 3 some no `title` |
| 10 | **Pipeline com extração v2 e leitura v2** | `run_eval` do projeto, `consolidation` sem mudança, em 11 perguntas: as 3 dos erros e 8 **nunca usadas** (`1cea1afa`, `ed4ddc30`, `8fb83627`, `b01defab`, `22d2cb42`, `0e4e4c46`, `4b24c848`, `7e974930`). **`agent` 11, `flat_dated` 11, `succession` 10**; 0 `other_version`; juiz 33 de 33 conferido. `e61a7584`: `supersede` 6 → 9 meses; `10e09553`: sem ligação entre as viagens. 101 chamadas, US$ 0,2625; US$ 0,0239 por pergunta; resposta do `agent` US$ 0,0069 (E5b 0,0053) | Meta da E5b atendida neste conjunto; amostra pequena e sem pergunta inédita de valor anterior (as 12 já foram usadas) |
| 11 | **Custo da extração v2** | Memórias por `event`: 7,9 (26 perguntas, v1) → 8,4 (11, v2); US$ 0,0049 por chamada de `consolidation` (E5b 0,0046) | Aumento pequeno; medir de novo no ensaio (O5) |
| 12 | **Leitura v3 (modelo de *skill*)** | `open_memory` com a `memory`, `previous` com `title` e o texto e a data de cada `event`; sem `open_event`; `event` já entregue não se repete. 26 bancos da E5b: **21 de 22** conferido, mais `e61a7584` com o valor certo por conta (6 meses + o tempo decorrido; não contado); `0ddfec37_abs` rotulada `wrong` pelo juiz, conferida como abstenção certa. 11 bancos do achado 10: **11 de 11**. *Tokens* por resposta 3.401 (+8% sobre a v2) e 3.383 (+11%); US$ 0,0078 por resposta; US$ 0,2887 | Mesma acurácia da v2, com o contexto inteiro à mão; custo só um pouco maior **com `event`s curtos** (achado 5) |
| 13 | **Repetição de `event` na v3** | 57.393 caracteres de `event` entregues; 0 repetidos | Sem deduplicação: o servidor continua sem estado (D-E6-4) |
| 14 | **Juiz com a regra nova de abstenção** | 6 julgamentos das 4 `_abs` (respostas da E5b e da v3): Haiku 5.5 acerta 4 de 6 (corrige 1 dos 3 erros); **Sonnet 5.5 acerta 6 de 6**; US$ 0,0024 por julgamento (Haiku 0,00013); US$ 0,0151 | Juiz Sonnet 5.5 com o texto novo (D-E6-7) |

### 2.4 Medições da M6.5 (14/12/2026)

Fonte: ensaio real da M6.5 (`llm-memory eval`, uma execução, comando de M6.5.1) e conferências sem custo; scripts descartáveis em `<rascunho>/an/m6_5/` (`resumo.py`, `numeros.py`, `credencial.py`), saídas em `<rascunho>/an/ensaio_e6/` (um `memory.db` e um `result.json` por pergunta, mais `summary.json`). Rótulos não `correct` e uma amostra de 5 `correct` do `agent` conferidos à mão.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 15 | **Ensaio e gasto** | `eval` com `--distractors 4` nas 10 perguntas de D-E6-8 (6 de valor atual, 4 de valor anterior): código 0, 410 s (6 min 50 s), **10 de 10 `result.json` completos**, 60 `event`s (6 por pergunta: 2 do *oracle* e 4 distratores). **172 chamadas** (extração 60, `consolidation` 62, resposta 40, juiz 10) e **US$ 0,5657** (extração 0,0245; `consolidation` 0,2702; resposta 0,2448; juiz 0,0262); US$ 0,0566 por pergunta | Dentro de D-E6-1 (US$ 0,90; teto 0,85; previsão ≈ 230 chamadas e US$ 0,082 por pergunta); nenhuma outra chamada paga |
| 16 | **Rótulos, juiz → conferido** | Nenhum rótulo mudou. `succession`: 5 `correct` e 1 `abstained` nas 6 atuais; 0 `correct`, 1 `other_version`, 1 `wrong`, 2 `abstained` nas 4 anteriores. `agent`: 6 de 6 atuais; 3 `correct` e 1 `other_version` nas anteriores. `flat_dated`: 6 de 6 e 4 de 4. Os 6 rótulos não `correct` e 5 `correct` do `agent` (`603deb26`, `59524333`, `5831f84d`, `eace081b`, `50635ada`) conferem com a resposta esperada e a evidência. Duas fronteiras, ambas conforme a regra do juiz: `succession` em `5831f84d` apontou o conflito 10 contra 15 e concluiu 15 (`correct`); em `affe2881` não concluiu valor (`abstained`) | Juiz Sonnet sem erro no ensaio; o `agent` falhou em 1 de 10 |
| 17 | **Meta de D-E6-9** | **Não atingida.** (a) `agent` com 1 `other_version`, limite 1: atendida; (b) `agent` 9 `correct` contra 10 da `flat_dated`: **não atendida**; (c) `agent` 3 `correct` nas 4 anteriores, mínimo 3: atendida. Conferência à mão não muda nada | O1 falha por uma resposta em 10 (`0ddfec37`); sem repetir o ensaio (D-E6-1) |
| 18 | **Causa dos erros** | `agent`, `0ddfec37` (`other_version`, respondeu 20 em vez de 15): **leitura**. O `title` da `memory` 19 diz “20 autographed baseballs … in the past few months” e liga à 2 (15), `supersede` certo; o agente abriu só a 19, viu o `previous_title` (“15 autographed baseballs in their collection”) e não o ligou a “primeiros três meses”; não abriu a 2 nem o `event`. Contribui a **memória**: o `title` da 2 perdeu “desde que comecei, há três meses”. Juiz correto. `succession`: as 3 abstenções e o `wrong` de valor anterior são por construção (só `head`s, sem `previous`); `affe2881`, **memória** (`title` “total bird species count is 32”, sem “local park”); `5831f84d`, **memória** (`head` 1, 10 vídeos, ficou sem ligação à cadeia 8 → 22; o `agent` abriu a 1 e a 22 e acertou) | Erro único do `agent` é de leitura, com a nuance do `title`; nenhum erro de juiz |
| 19 | **O5: custo e *tokens*** | Por `event` (extração): US$ 0,00041. Por chamada de `consolidation`: US$ 0,0044 (E5b 0,0046; M6.1 0,0049), 48% do gasto. Por resposta: `succession` 0,0058 (E5b 0,0027), `agent` 0,0122 (0,0053; reconhecimento sem distratores 0,0077), `flat_dated` 0,0065 (0,0031). *Tokens* de entrada por resposta: 2.674, 5.612 e 3.091 (E5b 1.150, 2.314 e 1.380; reconhecimento do `agent` 3.383). Juiz Sonnet: US$ 0,0026 por pergunta | Cerca de 2,1 a 2,3 vezes o da E5b por resposta; o `agent` custa 1,9 vez a `flat_dated` (E5b 1,7) e acertou uma a menos |
| 20 | **`head`s e leitura do `agent`** | 38,5 `head`s por pergunta (24 a 54; E5b 14,4): 385 `head`s, 15 `memory` fora da *surface*; 400 decisões: 385 `new_root`, 11 `supersede`, 4 `merge`, 0 `branch`, 0 `late_event`, 0 recusas. `agent`: 2 turnos em todas as perguntas (limite 6 nunca atingido), 13 `open_memory`, 0 `open_event`; as 3 respostas certas de valor anterior vieram do `previous_title` (em `f685340e` também abriu a `previous`). Maior `event` 7.783 caracteres; 0 com mais de 20.000, logo nenhum cortado (`truncated`) | O modelo de *skill* funcionou sem `open_event` nesta amostra; `list_heads` cresce 2,7 vezes com 4 distratores |
| 21 | **Suíte, `check` e credencial** | Suíte inteira com os `slow`: 3.13 e 3.12, **1.018 passaram** (56,1 s e 59,6 s), cobertura 100%; `ruff check` e `ruff format --check` limpos (90 arquivos). `llm-memory check` nos 10 bancos: código 0, “no problems found”. Credencial: 0 ocorrências em `src/`, `tests/`, `docs/`, `.claude/`, `WORKLOG.md`, `pyproject.toml`, `uv.lock`, `ensaio_e6/` (21 arquivos, com os `memory.db`), rascunho e `git log --all -p` (3,8 MB); `.env` não rastreado. `git diff feat/memoria-llm --stat` em `consolidation` e `storage`: só `db.py` (+9) e `store.py` (+4), o `heads_with_previous` da M6.3; `consolidation` intocado | Critérios de `check`, credencial e “sem mudança de comportamento” atendidos |
| 22 | **Conferência antes de responder (teste depois do ensaio)** | A pedido do responsável (“teste indagar o agente se todas a resposta responde a exatamente o que lhe foi pedido, sem inferir nada”), script descartável `<rascunho>/an/verificacao.py` sobre os bancos já gravados: o `agent` responde e recebe um turno de conferência (cada parte responde exatamente ao pedido, conforme as `memory` e os `event`s abertos, sem inferir; período, data, lugar, pessoa e ocorrência citados têm de estar escritos), com até 4 turnos a mais. 20 de 21 respostas (9 do ensaio, `f685340e` ficou de fora pelo teto; 11 da M6.1): `0ddfec37` `other_version` → `correct` (abriu a `previous` e citou “since I started collecting three months ago”, 15); 19 `correct` → `correct`; ferramentas usadas de novo em 5; respostas mais longas e com ressalvas. Custo por resposta 0,0229 × 0,0119 (com distratores, 1,9 vez) e 0,0149 × 0,0069 (sem, 2,2 vezes); gasto US$ 0,4755 | Conserta o único erro do ensaio sem regressão, numa amostra pequena que inclui o caso que motivou o teste. Como servidor MCP o turno não pode ser imposto; o responsável decidiu (14/12/2026) integrar a memória ao *harness* do agente, com conferência obrigatória antes de responder: próxima etapa |

## 3. Escopo

**Dentro**
- *Prompt* de extração v2 (D-E6-6), com a verificação literal e as novas tentativas sem mudança.
- Leitura no modelo de *skill* (D-E6-2 a D-E6-5): `list_heads`, `open_memory`, `open_event` e o
  servidor MCP (`INSTRUCTIONS` e descrições), uma fonte só para o servidor e o agente da avaliação.
- Avaliação: juiz Sonnet 5.5 e regra de abstenção (D-E6-7); sessões distratoras do `_s` no `eval`
  (`--haystack`, `--distractors`, D-E6-8); relatório como na E5b.
- Ensaio real com a meta do O1 fixada antes (D-E6-9), dentro do orçamento (D-E6-1).

**Fora**
- `consolidation` e armazenamento (sem mudança; o achado 10 mostra `supersede` certo com os
  `title`s novos).
- Filtro de `list_heads` (D17, D-E5b-6): a marca `previous` acrescenta poucos *tokens* por `head`.
- Ingerir as falas do assistente no `eval` (D-E5a-4 continua); o custo de `event`s longos fica
  como risco medido sem custo (achado 5, §10).
- Rodar de novo as 26 perguntas da E5b com o código final (≈ US$ 0,21): o achado 12 já mediu a
  leitura nelas; fica para uma etapa futura, se o ensaio pedir.
- `longmemeval_s` inteiro (≈ US$ 0,47 por pergunta, PRD da E5b, n.º 6) e MemoryAgentBench.

## 4. Princípios

1. **O `title` escolhe; a `memory` informa.** O `title` só precisa bastar para a escolha; o que
   responde vem da `memory` aberta e dos seus `event`s (D-E6-2).
2. **A escolha depende do `title` certo.** Por isso a extração muda junto: valor e ocorrência no
   `title` (achados 3 e 12).
3. **Servidor sem estado.** Cada chamada entrega o mesmo resultado para o mesmo `id` (D-E6-4).
4. **A meta vem antes do número.** A meta do O1 desta etapa é decidida na aprovação deste PRD
   (D-E6-9) e o resultado é comparado com ela, sem ajuste depois.
5. **Nenhuma chamada real em teste; custo com teto.** `FakeClient` e rede bloqueada (RNF-02);
   `--max-cost-usd` no ensaio (D-E6-1).
6. **Os dados não entram no repositório.** Conjuntos, bancos e relatórios fora dele; a credencial
   nunca aparece (RNF-03).

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── ingestion/extract.py     SYSTEM_PROMPT v2 (D-E6-6)
├── read/reader.py           list_heads com `previous`; open_memory com `previous_title` e `events`
├── mcp_server.py            INSTRUCTIONS v3 e descrições (uma fonte só)
└── evaluation/
    ├── agent.py             ferramentas e texto do servidor (sem mudança de laço)
    ├── judge.py             regra de abstenção; modelo padrão Sonnet 5.5 (D-E6-7)
    ├── dataset.py           sessões distratoras do `_s` (D-E6-8)
    └── run.py, cli.py       `--haystack` e `--distractors`; relatório com o número de distratores
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios.

### 5.2 Extração (`ingestion/extract.py`) — RF-02, D-E6-6

No item `"title"` do *prompt*, o trecho “no dates unless they are the fact itself. Example: …” vira
(texto medido nos achados 9 e 10):

> The title must state every value its excerpts give (number, amount, duration, time, frequency,
> price, name, place) and, when the text tells occurrences apart, which one it is (for example the
> date or name of a trip); no other dates. One fact per memory: an excerpt whose value is not in the
> title belongs to another memory. Examples: "Ana lives in Santos.", "The user has had the cat Luna
> for about 9 months."

O JSON Schema, a verificação literal e as novas tentativas (D20) não mudam.

### 5.3 Leitura (`read/reader.py`) — RF-22, RF-23, RF-24, D-E6-2 a D-E6-5

- `list_heads()`: `{"heads": [{"id", "title"}, …]}`; o item ganha `"previous": <id>` quando o
  `head` tem `previous` (sem a chave quando não tem).
- `open_memory(id)`: os campos atuais (`id`, `title`, `state`, `consolidated`, `previous`,
  `triggers` com `event_id` e `excerpts`) e:
  - `previous_title`: o `title` da `previous` (ausente quando `previous` é `null`);
  - `events`: um item por `event` dos `trigger`s, em ordem de `id`:
    `{"id", "date", "text", "truncated"}`; `date` é `occurred_at[:10]` (ou `null`); `text` é o
    `event` inteiro quando tem até `EVENT_FULL_LIMIT` caracteres (D-E6-3); acima disso, os trechos
    do `event` que contêm cada `excerpt` com até `EVENT_WINDOW` caracteres de cada lado, em ordem,
    unidos por `\n[…]\n`, e `truncated: true`.
  - *M6.3:* corte: os `excerpts` do `trigger` daquele `event` são achados no texto por `str.find`
    (primeira ocorrência; são literais, conferidos na ingestão); cada janela é
    `[início − EVENT_WINDOW, fim + EVENT_WINDOW]`, limitada ao texto; janelas que se sobrepõem ou
    se tocam viram uma só; os pedaços vão em ordem de posição, unidos por `\n[…]\n`; se o
    primeiro não começa no 0, o texto começa com `[…]\n`; se o último não termina no fim, termina
    com `\n[…]`. `excerpt` que não está no texto é inconsistência do banco: `ReadError` com os
    `id`s da `memory` e do `event` (sem *fallback*). Um `event` não tem dois `trigger`s da mesma
    `memory` (um por par `event`/`memory`).
  - *M6.3:* a chave opcional (`previous` em `list_heads`, `previous_title` em `open_memory`) é
    `NotRequired` em `TypedDict`; o SDK `mcp` gerou o esquema de saída sem problema, então não
    houve troca por `null`. `previous_title` e o `event` de um `trigger` que não existe (o banco
    garante por chave estrangeira) viram `ReadError` em vez de valor vazio.
  - *M6.3:* `list_heads` lê `id`, `title` e `previous` numa consulta só (`Store.heads_with_previous`),
    sem uma consulta por `head`.
- `open_event(id)` não muda: serve ao `event` cortado (D-E6-10).
- `memory` `isolated` ou `merged` continuam fora de alcance (D-E4-4); nada grava.

### 5.4 Servidor MCP (`mcp_server.py`)

`INSTRUCTIONS` (texto da v3 medida no achado 12, sem a frase da deduplicação, D-E6-4, e com a do
`event` cortado, D-E6-10):

> Long-term memory about the user, kept as chains of versions. list_heads gives the current
> memories (heads) by title; titles only help you choose, they are not the memory. A head with
> `previous` has older versions of the same fact, which were replaced and are not in the list. To
> recall: pick every memory whose title relates to the question and open it with open_memory
> before answering; it loads the memory, its excerpts and the full text and date of every event
> (conversation) it came from. When the question is about an earlier, previous, original or former
> value, about what came before something, or about how something changed, follow `previous`
> (open_memory on that id) until you reach the version asked for, and answer with the value that
> memory states; never compute or guess an older value from the current one. When two memories
> disagree, the one from the more recent event prevails. When an event comes back truncated and
> the excerpts are not enough, call open_event with its id to read it whole. To remember a
> conversation, call ingest_event with its text.

Descrições: `list_heads` “… plus `previous` when the head has older versions”; `open_memory` “…
`previous` (id and title of the older version …), its excerpts, and the date and text of each event
it came from (cut around the excerpts when the event is long)”; `open_event` “Open one event whole:
… use it when open_memory returned it truncated”. O agente da avaliação usa as mesmas constantes e
oferece `open_memory` e `open_event`. *M6.3:* o texto de `INSTRUCTIONS` é o acima, literal, e as
descrições são as constantes `READ_TOOL_DESCRIPTIONS` do módulo (o teste do servidor as confere por
inteiro), que seguem a redação dada na especificação da milestone.

### 5.5 Avaliação (`evaluation/`) — D-E6-7, D-E6-8, D-E6-9

- **Juiz:** modelo padrão `claude-sonnet-5-5` (`--judge-model` continua); a regra de abstenção
  passa a ser o texto medido no achado 14: a resposta que diz não ter registro do que a pergunta
  pressupõe é `abstained` mesmo citando um fato vizinho que o usuário contou; a que dá valor para o
  que foi perguntado é `wrong`.
  - *M6.4:* o texto está literal em `SYSTEM` de `evaluation/judge.py`; `DEFAULT_JUDGE_MODEL` em `evaluation/run.py` é `claude-sonnet-5-5`.
- **Distratores:** `--haystack <longmemeval_s_cleaned.json>` e `--distractors N` (padrão 0, como
  hoje; sem `--haystack`, `N > 0` é erro). Para cada pergunta: das sessões do `_s` da mesma pergunta
  que não estão em `answer_session_ids` e têm fala do usuário, sorteia `N` com semente fixa pelo
  `question_id`; junta-as às sessões do *oracle* e ingere tudo **em ordem de data** (achado 6 da
  E5b: datas fora de ordem no `_s`); o SHA-256 do `_s` vai ao relatório.
  - *M6.4:* a semente é `random.Random(f"{question_id}:distractors")` (distinta da do juiz, que usa `random.Random(question_id)`); as candidatas ficam em ordem do arquivo antes do `sample`, e as sorteadas voltam à ordem do arquivo antes da ordenação por data (empate entre distratoras mantém a ordem do arquivo).
  - *M6.4:* o `_s` traz, por pergunta, `question_id`, `haystack_session_ids`, `haystack_sessions`, `haystack_dates` (mesmo formato do *oracle*) e `answer_session_ids`; a conversão de data e o texto da sessão (só falas do usuário, D-E5a-4) são os de `dataset.py`. Só as perguntas selecionadas são lidas e validadas.
  - *M6.4:* erros de configuração ou entrada, sempre antes de qualquer chamada à API e sem *fallback*: `--distractors` negativo; `--distractors > 0` sem `--haystack`; `--haystack` com `--distractors 0` (o arquivo não seria usado); pergunta selecionada ausente do `_s`; menos candidatas que `N` numa pergunta.
  - *M6.4:* a ordem de ingestão é por `occurred_at` (ISO), estável: em empate o *oracle* vem antes da distratora, e a ordem original se mantém; com `N = 0` é exatamente a de antes.
- **Relatório:** como na E5b, mais `distractors` e o número de `head`s por pergunta; meta do O1 de
  D-E6-9 avaliada como `met` ou `not met`.
  - *M6.4:* `heads` em `result.json` é o número de `head`s no momento das respostas (`result.json` sem a chave é refeito); o `summary.json` traz `heads_per_question` (média), `distractors` e `haystack_sha256` (`null` com `N = 0`); a `stdout` mostra a média e a linha `Distractors per question`.
  - *M6.4:* a meta de D-E6-9 em código, nas respondíveis (grupos `current` e `previous` do `asks_for` do juiz): (a) `agent` com no máximo 1 `other_version`; (b) `agent` com `correct` ≥ os da `flat_dated`; (c) `agent` com `correct` no grupo `previous` ≥ (perguntas desse grupo) − 1 (3 de 4). `objective.met` só se as três passam; `summary.json` e a linha `Objective O1` mostram cada parte com os números. A meta da E5b (`MAX_AGENT_OTHER_VERSION_CURRENT`) saiu.
  - *M6.4:* `result.json` ganha `distractors` (N), chave de `RESULT_KEYS`: um `result.json` sem ela é refeito. Ao retomar, um `result.json` completo com `distractors` diferente do pedido é `EvalError` (`question <id> in --out was run with <a> distractors, not <b>: use another --out`), antes de qualquer chamada à API e sem apagar nada; não é refeito nem pulado.

### 5.6 Dependências

Nenhuma nova.

### 5.7 Segurança e robustez

- Nenhuma mensagem de progresso ou erro traz texto de `event`, `title` ou resposta (como na E5b).
- A leitura só lê: teste confere que o `memory.db` não muda durante as respostas.
- `EVENT_FULL_LIMIT` protege o contexto do cliente MCP (achado 5); o corte é determinístico.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 estado vigente primeiro: meta em D22 | §5.5; D-E6-9 | M6.4, M6.5 |
| O3 leitura sob demanda (alterado por D-E6-2) | §5.3 | M6.3 |
| O5 custo por `event`, por `consolidation` e por resposta | §5.5 | M6.5 |
| RF-02 `title` que se sustenta sozinho | §5.2; D-E6-6 | M6.2 |
| RF-22 a RF-25 leitura e servidor MCP | §5.3, §5.4 | M6.3 |
| RNF-02 testes sem custo; RNF-03 credencial | §5.7, princípio 5 | M6.2 a M6.5 |
| D6 cada nó entrega só a si (alterado por D-E6-2) | §5.3 | M6.3 |
| D10 datas só como metadado | §5.3; D-E6-5 | M6.3 |
| D19 orçamento | D-E6-1 | M6.1, M6.5 |
| R1 `consolidation` liga errado; R3 contexto | achados 3, 5 e 10; §10 | M6.5 |
| Critério de saída E6: meta de D-E6-9 atingida ou desvio explicado, com distratores | §5.5; M6.5 | M6.5 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M6.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone
só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no
WORKLOG/commit (saída de comando, relatório de testes, consulta, captura).

### M6.1 — Reconhecimento (leitura e extração prototipadas, com custo real)

Objetivo: medir com dados reais as causas do resultado da E5b e as mudanças propostas, antes de
qualquer código. Nenhum código de produção; scripts descartáveis em `<rascunho>/an/`, resultados no
WORKLOG. A aprovação da M6.1 é a aprovação deste PRD: o código de produção da etapa começa depois
dela (Portão do SKILL.md; `verificar_portao.py`).

- [x] **M6.1 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M6.1.1** — Causa de cada erro da E5b conferida nos bancos *achados 1 a 4 e 6*
- [x] **M6.1.2** — Leitura v2 e v3 medidas nos 26 bancos da E5b *achados 8, 12 e 13*
- [x] **M6.1.3** — Extração v2 medida no pipeline completo, com 8 perguntas nunca usadas *achados 9 a 11*
- [x] **M6.1.4** — Juiz com a regra nova de abstenção medido no Haiku e no Sonnet *achado 14*
- [x] **M6.1.5** — Tamanho dos `event`s e testes afetados medidos sem custo *achados 5 e 7*

**Critérios de aprovação**

- [x] Toda resposta não `correct` das medições conferida à mão. *achados 8, 10, 12 e 14*
- [x] Gasto da M6.1 registrado e aceito pelo responsável (D-E6-1). *D-E6-1 decidida (14/12/2026)*
- [x] Nenhuma alteração em `src/`, `tests/` ou configuração; nenhum dado real nem credencial no repositório. *`git status --short`*

### M6.2 — Extração com valores no `title`

- [x] **M6.2 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M6.2.1** — `SYSTEM_PROMPT` com o texto da §5.2; o resto de `extract.py` sem mudança *`test_the_system_prompt_has_the_title_rule_of_m6_2`*
- [x] **M6.2.2** — Testes de `tests/ingestion/test_extract.py` atualizados *`tests/ingestion/test_extract.py`*

**Critérios de aprovação**

- [x] O *prompt* enviado contém o texto da §5.2 e não contém mais “no dates unless they are the fact itself”. *`test_the_system_prompt_has_the_title_rule_of_m6_2`*
- [x] Verificação literal e novas tentativas (D20) com os mesmos testes da E2 passando. *`tests/ingestion/test_extract.py`*
- [x] Lint, formatação e suíte rápida limpos; cobertura na meta do `pyproject.toml`. *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M6.3 — Leitura no modelo de *skill* e servidor MCP

- [x] **M6.3 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M6.3.1** — `list_heads` com `previous` (§5.3) *`test_list_heads_returns_every_head_by_id_pending_included`; `test_list_heads_leaves_out_the_previous_key_of_a_head_without_previous`; `test_heads_with_previous_returns_id_title_and_previous_by_id_in_one_query`*
- [x] **M6.3.2** — `open_memory` com `previous_title` e `events` (data, texto, corte por `EVENT_FULL_LIMIT` e `EVENT_WINDOW`) (§5.3, D-E6-3) *`test_open_memory_of_a_consolidated_head`; `test_open_memory_events_come_in_event_id_order_with_the_date_of_occurred_at`; `test_an_event_one_character_over_the_limit_is_cut_around_the_excerpt`; `test_distant_excerpts_become_separate_pieces_in_position_order_with_markers`; `test_overlapping_and_touching_windows_become_one_piece`*
- [x] **M6.3.3** — `INSTRUCTIONS` e descrições da §5.4; agente da avaliação com as mesmas constantes e as ferramentas `open_memory` e `open_event` *`test_a_client_receives_the_new_instructions_and_read_tool_descriptions`; `test_the_system_prompt_and_the_tools_come_from_the_reader_and_the_server`*
- [x] **M6.3.4** — Testes de leitura, servidor MCP, `serve` e agente atualizados (achado 7) *`tests/read/test_reader.py`; `tests/test_mcp_server.py`; `tests/test_cli_serve.py` (`slow`); `tests/evaluation/test_agent.py`; `tests/storage/test_db.py`*

**Critérios de aprovação**

- [x] `head` sem `previous` sai sem a chave; com `previous`, a chave traz o `id`. *`test_list_heads_leaves_out_the_previous_key_of_a_head_without_previous`; `test_the_read_tools_return_previous_previous_title_and_a_cut_long_event`*
- [x] `event` com `EVENT_FULL_LIMIT` caracteres sai inteiro; com um a mais, sai cortado em volta de cada `excerpt`, com `truncated: true`, e `open_event` o devolve inteiro. *`test_an_event_with_exactly_the_full_limit_comes_whole`; `test_an_event_one_character_over_the_limit_is_cut_around_the_excerpt`; `test_the_read_tools_return_previous_previous_title_and_a_cut_long_event`*
- [x] `memory` `isolated` e `merged` continuam recusadas; o `memory.db` não muda durante a leitura. *`test_open_memory_refuses_a_merged_memory_with_the_reason`; `test_open_memory_refuses_an_isolated_memory_with_the_reason`; `test_open_memory_leaves_the_database_file_unchanged`; `test_reading_never_changes_the_database_file`*
- [x] Um cliente MCP (teste do servidor) recebe o texto novo de `INSTRUCTIONS` e das descrições. *`test_a_client_receives_the_new_instructions_and_read_tool_descriptions`; `test_the_server_lists_the_four_tools_with_input_and_output_schemas`*
- [x] Mutação do corte (remover o limite) faz falhar o teste do `event` longo. *mutações 1 e 2 (5/5 mortas): `test_an_event_with_exactly_the_full_limit_comes_whole`, `test_an_event_one_character_over_the_limit_is_cut_around_the_excerpt`*
- [x] Lint, formatação e suíte rápida limpos; cobertura na meta. *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M6.4 — Juiz e distratores na avaliação

- [x] **M6.4 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M6.4.1** — Juiz: regra de abstenção da §5.5 e modelo padrão Sonnet 5.5 (D-E6-7) *`test_the_abstention_rule_asks_for_no_record_of_what_the_question_asks_about`; `test_the_default_judge_model_is_sonnet_5_5`*
- [x] **M6.4.2** — `--haystack` e `--distractors` no `eval`; sorteio com semente pelo `question_id`; ingestão em ordem de data; sessões sem fala do usuário fora (§5.5, D-E6-8) *`tests/evaluation/test_distractors.py`; `test_the_events_are_ingested_in_date_order_with_the_oracle_first_on_a_tie`; `test_distractors_are_ingested_and_the_summary_records_them`*
- [x] **M6.4.3** — Relatório com `distractors`, `head`s por pergunta e a meta de D-E6-9 *`test_heads_are_counted_when_the_answers_are_given_and_averaged_in_summary_and_table`; `test_the_summary_records_distractors_and_the_haystack_hash_and_the_table_shows_them`; `test_the_objective_is_met_when_the_three_parts_hold`; `test_part_a_counts_other_version_in_all_answerable_questions_not_only_current`; `test_part_b_fails_with_fewer_correct_than_flat_dated_in_both_groups`; `test_part_c_fails_with_fewer_than_three_correct_in_four_previous_value_questions`*

**Critérios de aprovação**

- [x] Mesma pergunta e mesmo `N` sorteiam as mesmas sessões; nenhuma sessão de evidência entra como distratora. *`test_the_same_question_and_the_same_n_draw_the_same_sessions`; `test_no_evidence_session_and_no_session_without_user_turn_is_ever_a_distractor`; conferência com o `_s` real no WORKLOG*
- [x] `--distractors` sem `--haystack` sai com erro de configuração, sem chamada à API. *`test_a_bad_combination_of_haystack_and_distractors_is_refused_before_any_call`; `test_distractors_without_haystack_or_negative_returns_1_without_calling_the_api`*
- [x] `--distractors 0` (padrão) reproduz o `eval` da E5b (mesmos `event`s, mesma ordem). *`test_n_zero_ingests_exactly_the_oracle_events_in_their_order`; `test_a_haystack_with_zero_distractors_returns_1_without_calling_the_api`*
- [x] Lint, formatação e suíte rápida limpos; cobertura na meta. *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M6.5 — Ensaio real e encerramento

- [x] **M6.5 aprovado** (14/12/2026, pelo responsável, com a parte (b) da meta de D-E6-9 não atingida; desvio aceito) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência *achados 15 a 22; meta de O1 não atingida (achado 17), desvio explicado (achado 18)*

**Submilestones**

- [x] **M6.5.1** — `llm-memory eval` nas 10 perguntas de D-E6-8, com 4 distratores, dentro de D-E6-1 *achado 15: código 0, 410 s, 172 chamadas, US$ 0,5657*
- [x] **M6.5.2** — Rótulos não `correct` conferidos à mão; causa de cada erro do `agent` (memória, leitura ou juiz) *achados 16 e 18: 0 rótulos alterados; erro do `agent` em `0ddfec37`, de leitura*
- [x] **M6.5.3** — O1 contra a meta de D-E6-9; O5 (por `event`, por `consolidation`, por resposta, *tokens*) *achados 17, 19 e 20; `summary.json` com `objective.met` falso*
- [x] **M6.5.4** — Suíte inteira com os `slow` em 3.12 e 3.13; `llm-memory check` nos bancos; busca da credencial *achado 21; `uv run pytest -q -m "slow or not slow"`: 1.018 passaram nas duas versões*
- [x] **M6.5.5** — PRD mãe: O3 e D6 reescritos, resultado e lições da E6; Definition of Done *PRD mãe v1.44: O3, D6, RF-22 a RF-24 e §11 reescritos; resultado, lições e desvios da E6 em §13.4; DoD assinada pelo responsável em 14/12/2026*

**Critérios de aprovação**

- [x] 10 de 10 `result.json` completos, ou as que faltam explicadas. *achado 15: 10 de 10*
- [x] Gasto do ensaio dentro de D-E6-1. *achado 15: US$ 0,5657 de US$ 0,90*
- [x] Meta do O1 de D-E6-9 atingida, ou desvio explicado com as causas conferidas à mão. *achados 17 e 18: parte (b) 9 contra 10; causa de leitura em `0ddfec37`*
- [x] `llm-memory check` sem problemas em todos os bancos do ensaio. *`LLM_MEMORY_HOME=<pasta> uv run llm-memory check`: 10 de 10 com código 0*
- [x] Nenhuma credencial em código, documentos, saídas do ensaio ou `git log --all -p`. *achado 21: 0 ocorrências*
- [x] Checklist da §8 completo e assinado pelo responsável. *“aprovado, assino a DoD da E6, pode fazer merge e tag” (14/12/2026)*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M6.1 Reconhecimento | E5b; D-E6-1 | feito (14/12/2026) |
| M6.2 Extração | M6.1; D-E6-6 | 0,25 d |
| M6.3 Leitura e MCP | M6.1; D-E6-2 a D-E6-5, D-E6-10 | 0,5 d |
| M6.4 Juiz e distratores | M6.3; D-E6-7, D-E6-8 | 0,5 d |
| M6.5 Ensaio e encerramento | M6.2 a M6.4; D-E6-1, D-E6-9 | 0,5 d |
| **Total** | | **≈ 1,75 dia útil** (macroetapa nova, sem estimativa no PRD mãe) |

## 8. Definition of Done da E6

- [x] Todos os critérios de M6.1–M6.5 marcados, com evidência. *M6.1 a M6.4 aprovadas por critérios; M6.5 aprovada pelo responsável (§2.4)*
- [x] O1 medido com distratores nas 10 perguntas, nas três condições; meta de D-E6-9 atingida ou desvio explicado. *achados 15 a 18: medido; meta não atingida em (b), desvio explicado*
- [x] O5 medido de novo com a extração v2 e a leitura nova. *achado 19*
- [x] O3, D6 e RF-22 a RF-24 reescritos no PRD mãe conforme D-E6-2. *PRD mãe v1.44 (§2, §7.4, §11, §15)*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. *achado 21: 0 ocorrências, incluindo os `memory.db` do ensaio*
- [x] `consolidation` e armazenamento sem mudança de comportamento. *`git diff feat/memoria-llm --stat -- src/llm_memory/consolidation src/llm_memory/storage`: só `heads_with_previous` (M6.3)*
- [x] Documentação suficiente para quem retomar o projeto sem contexto adicional (PRDs e WORKLOG; sem README). *§2.4 e entrada da M6.5 no WORKLOG*
- [x] Merge e tag realizados; PRD mãe atualizado. *merge `--no-ff` em `feat/memoria-llm`, tag `e6-leitura-extracao` (WORKLOG, encerramento da E6)*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E6-1 (D19) | Qual o orçamento de custo real da E6? | M6.1, M6.5 | M6.1 gastou **US$ 0,7603 e 305 chamadas** a pedido do responsável (“teste as melhorias”), sem orçamento formal (achados 8 a 14). **Proposta**: aceitar esse gasto e **US$ 0,90 para o ensaio** (≈ 10 × US$ 0,082: 6 `event`s por pergunta a ≈ US$ 0,0103 cada (extração e 2 chamadas de `consolidation`), três respostas com mais `head`s ≈ US$ 0,018, juiz Sonnet 0,0024), `--max-cost-usd 0.85`, ≈ 230 chamadas; E6 ≈ US$ 1,66 no total. Alternativa menor: 6 perguntas (4 + 2), ≈ US$ 0,50 **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”). **Gasto:** ensaio US$ 0,5657; teste da conferência depois do ensaio (achado 22) US$ 0,4755, pedido pelo responsável e sem orçamento prévio (desvio); E6 US$ 1,8015 no total |
| D-E6-2 (D6, O3) | O que a leitura entrega? | M6.3 | **Direção dada pelo responsável em 14/12/2026:** “os titulos servem para o agente saber qual memoria usar, a partir do momento que seleciona a memoria, o evento da memora a as informações da memoria devem entrar no contexto, assim como ocorre com skill.” **Proposta** de detalhe (§5.3): `list_heads` com `previous`; `open_memory` com `previous_title` e os `event`s (achado 12). Altera D6 (o nó entrega também o `title` da `previous` e o texto dos `event`s) e O3 (`list_heads` entrega também `previous`) **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-3 | Até que tamanho o `event` entra inteiro? | M6.3 | **Proposta**: `EVENT_FULL_LIMIT` = 20.000 caracteres (≈ 5 mil *tokens*; cobre o p90 das sessões completas do *oracle*, 17.468, e do `_s`, 16.986, achado 5); acima, `EVENT_WINDOW` = 1.000 caracteres de cada lado de cada `excerpt` e `truncated: true` **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-4 | O servidor lembra quais `event`s já entregou? | M6.3 | **Proposta**: não. A deduplicação da v3 economizou 0 de 57.393 caracteres (achado 13), e o estado no servidor erraria depois de uma compactação do contexto do cliente **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-5 (D10) | Datas entram na leitura? | M6.3 | **Proposta**: sim, a data do `event` em `open_memory` (achados 4 e 12); D10 continua valendo para a `consolidation`, que não vê datas **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-6 | Texto novo do `title` na extração | M6.2 | **Proposta**: o texto da §5.2, medido nos achados 9 e 10 **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-7 (D-E5b-4) | Qual o juiz? | M6.4 | **Proposta**: Sonnet 5.5 com a regra de abstenção da §5.5 (6 de 6 contra 4 de 6 do Haiku, achado 14); ≈ US$ 0,024 a mais no ensaio **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-8 (D-E5b-8) | Qual a base maior e quais perguntas? | M6.4, M6.5 | **Proposta**: 4 sessões distratoras do `_s` por pergunta (alternativa registrada na D-E5b-8). Perguntas: 6 de valor atual **nunca usadas**, as primeiras na ordem do arquivo depois das do achado 10 (`603deb26`, `59524333`, `5831f84d`, `eace081b`, `affe2881`, `cc5ded98`), e 4 de valor anterior do ensaio da E5b que não guiaram o desenho (`0ddfec37`, `50635ada`, `9bbe84a2`, `f685340e`; não há inédita desse tipo, achado 10) **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-9 (D22) | Qual a meta do O1 na E6? | M6.5 | **Proposta**, fixada antes do ensaio: nas 10 perguntas, (a) `agent` com no máximo 1 `other_version`; (b) `agent` com pelo menos tantos `correct` quanto a `flat_dated`; (c) `agent` com pelo menos 3 `correct` nas 4 de valor anterior **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |
| D-E6-10 (RF-24) | `open_event` continua? | M6.3 | **Proposta**: sim, para o `event` cortado (D-E6-3) e para as `siblings`; as `INSTRUCTIONS` só o citam nesse caso. Não exercitado na M6.1 (todo `event` cabia) **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E6”) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| `event`s reais são ≈ 10 vezes maiores que os medidos (achado 5): cada `open_memory` pode custar ≈ 3 a 5 mil *tokens* | Limite de D-E6-3; *tokens* por resposta medidos no ensaio; reabrir o limite se a média passar de 8 mil por resposta |
| Perguntas de valor anterior já usadas no ajuste (D-E6-8) | Separadas no relatório; as 6 de valor atual são inéditas |
| A `flat_dated` continua no teto com 4 distratores (≈ 30 `head`s) | O ensaio mede também *tokens* por condição: a `flat_dated` cresce com toda `memory`, o `agent` só com os `title`s |
| Extração v2 cria mais `memory` (7,9 → 8,4 por `event`, achado 11) e mais chamadas de `consolidation` | O5 medido de novo no ensaio |
| `title` mais longo cresce a lista (D17, R3) | Medir caracteres por `head` no ensaio; D17 continua sem filtro |
