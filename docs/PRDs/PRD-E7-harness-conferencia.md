# PRD E7 — *Harness* com conferência antes de responder

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 14/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E7** (§13.1), objetivos O1, O3 e O5 (§2), RF-22 a RF-25 (§7.4), RF-27 (§7.5), RNF-02, RNF-03, riscos R2 e R3, decisões D6, D19, D22 |
| Pré-requisitos | E0 a E6 concluídas (tags `e0-fundacao` … `e6-leitura-extracao`; merge da E6 `ff5c859`) |
| Branch | `e7/harness-conferencia`, criada a partir de `feat/memoria-llm` em 14/12/2026 (tag `e7-harness-conferencia` no commit de merge) |
| Status | **E7 concluída** (14/12/2026): M7.5 aprovada e Definition of Done assinada pelo responsável; merge em `feat/memoria-llm` e tag `e7-harness-conferencia`. Antes: M7.5 entregue com a meta de D-E7-6 atingida (14/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E7: **“Com o laço do agente dentro da memória e uma conferência obrigatória antes de responder, o agente deixa de inferir sem base, sem perder respostas certas, em perguntas que nunca guiaram o desenho?”**

A E6 deixou a leitura no modelo de *skill* e um único erro no ensaio (`0ddfec37`): o agente respondeu com um valor “dos últimos meses” a uma pergunta sobre “os três primeiros meses”, sem conferir que a `memory` falava daquele período. Um turno de conferência depois da resposta consertou esse erro sem regressão em 19 acertos (PRD da E6, n.º 22), mas como servidor MCP a memória não controla o laço do agente e não pode impor esse turno. O responsável decidiu integrar a memória ao *harness* do agente: o laço passa a ser do projeto, e a conferência vira um passo obrigatório. Ao fim deste PRD:

```
llm-memory ask "How many autographed baseballs did I have in my first three months?"
                                  # lê a memória, responde, confere a resposta e devolve só a conferida
```

1. **mover** o laço do agente de `evaluation/agent.py` para um módulo de produto (`harness.py`), usado pela CLI e pelo `eval`;
2. **impor** um turno de conferência depois de toda resposta, com o texto testado no PRD da E6 (n.º 22) e até 4 turnos de ferramentas a mais;
3. **expor** o *harness* na CLI (`llm-memory ask`), com modelo configurável e data da pergunta;
4. **medir**, no `eval`, a resposta antes e depois da conferência na mesma execução, julgadas lado a lado, em 14 perguntas inéditas com distratores.

A E7 **não** troca o servidor MCP (as ferramentas de leitura continuam para clientes externos, sem conferência), não usa o Jev nem outro verificador externo e não muda extração, `consolidation` nem armazenamento.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 14/12/2026 | Consequência para este PRD |
|---|---|---|
| Laço do agente | Só existe na avaliação ([evaluation/agent.py](../../src/llm_memory/evaluation/agent.py), 83 linhas): `answer_with_agent`, até 6 turnos, `open_memory` e `open_event`, resposta vazia com `turn_limit` | Vira módulo de produto; a avaliação passa a chamá-lo |
| Leitura | E6: `list_heads` com `previous`, `open_memory` com `previous_title` e `event`s, `INSTRUCTIONS` no modelo de *skill* | Sem mudança; o *harness* usa as mesmas descrições (`READ_TOOL_DESCRIPTIONS`) |
| CLI | `ingest`, `consolidate`, `check`, `eval`, `serve`; nenhum comando responde a uma pergunta | Comando novo `ask` (RF-27) |
| Modelos | `LLM_MEMORY_EXTRACTION_MODEL` e `LLM_MEMORY_CONSOLIDATION_MODEL` em `config.py`; o modelo de resposta é constante do `eval` (`DEFAULT_ANSWER_MODEL`, Sonnet 5.5) | Variável nova para o modelo do *harness* (D-E7-8) |
| Juiz | Sonnet 5.5, três rótulos (`label_a`, `label_b`, `label_c`) para `succession`, `agent`, `flat_dated` | Quarto rótulo para a resposta conferida |
| Perguntas | *Loader* aceita só *knowledge update* (`load_knowledge_update`) | Aceitar perguntas de outros tipos, por `id` (achado 2) |

### 2.2 Medições sem custo (14/12/2026)

Fonte: `longmemeval_oracle.json` (o mesmo da E5b e da E6), PRDs e WORKLOGs do projeto e o código em `feat/memoria-llm`; scripts descartáveis, nada gasto.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Perguntas inéditas de *knowledge update*** | 78 no *oracle*; 64 citadas em PRDs ou WORKLOGs; **14 inéditas**, todas de valor atual, 2 sessões cada: `d7c942c3`, `69fee5aa`, `7401057b`, `cf22b7bf`, `a2f3aa27`, `c7dc5443`, `06db6396`, `3ba21379`, `dad224aa`, `ba61f0b9`, `42ec0761`, `5c40ec5b`, `26bdc477`, `07741c45` | As 9 primeiras, na ordem do arquivo, entram no ensaio (D-E7-5); as outras 5 ficam reservadas |
| 2 | **Perguntas de valor anterior** | As 12 de *knowledge update* já foram usadas (PRD da E6, n.º 10). Busca por “previous/before/initially/first/used to” nos outros tipos: 53 em *temporal-reasoning* (quase todas de ordem entre dois fatos), 9 em *multi-session*, 6 em *single-session-user*. Candidatas que pedem um valor que mudou: `c5e8278d` (sobrenome antes da troca), `5d3d2817` (ocupação anterior), `dccbc061` (posição anterior sobre espiritualidade), `36580ce8` (o que achou que era só um resfriado), `6456829e` (quantos pés plantou *inicialmente*), `61f8c8f8` (tempo no 5K comparado ao do ano anterior); 1 ou 2 sessões, 12 a 24 turnos | Fonte nova de valor anterior; 5 confirmadas à mão na M7.1 (evidência nas falas do usuário, D-E5a-4) entram no ensaio. O *loader* passa a aceitar esses `id`s |
| 3 | **Laço e conferência** | `answer_with_agent` termina no primeiro `end_turn`; não há turno depois da resposta. No PRD da E6, n.º 22 (script descartável), o turno de conferência teve até 4 turnos a mais e usou ferramentas de novo em 5 de 20 respostas | O *harness* acrescenta a fase de conferência com o mesmo texto e o mesmo limite (D-E7-3) |
| 4 | **Efeito medido da conferência** | PRD da E6, n.º 22: 20 respostas, `0ddfec37` `other_version` → `correct`, 19 `correct` → `correct`; respostas mais longas e com ressalvas; custo por resposta 0,0229 × 0,0119 (com distratores) e 0,0149 × 0,0069 (sem) | O ensaio da E7 mede em perguntas que não guiaram o desenho; a regressão é a métrica principal (D-E7-6) |
| 5 | **Custo previsto por pergunta** | Pelos números da E6 (PRD da E6, n.º 15, 19 e 22): extração e `consolidation` de 6 `event`s ≈ US$ 0,0295; `succession` 0,0058; `agent` com conferência 0,0229 (a resposta antes da conferência sai da mesma execução, sem custo a mais); `flat_dated` 0,0065; juiz com 4 rótulos ≈ 0,0030. **≈ US$ 0,068 por pergunta**; 14 perguntas ≈ US$ 0,95 | Cabe em US$ 1,00 com teto `--max-cost-usd 0.95` (D-E7-1) |
| 6 | **Juiz** | O esquema tem `label_a`, `label_b`, `label_c` e `asks_for`; a ordem das condições vem de `CONDITIONS` | Quarto rótulo para `agent_checked`, mesmas regras de rótulo; respostas iguais antes e depois são julgadas igualmente (uma chamada por pergunta) |

### 2.3 Medições da M7.1 (14/12/2026)

Fonte: `longmemeval_oracle.json` baixado de novo no rascunho (SHA-256 igual ao da E5a); script descartável `m71.py`, nada gasto.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 7 | **Valor anterior confirmado em 5 das 6 candidatas** | Nas falas do usuário (D-E5a-4): `c5e8278d` Johnson → Winters; `5d3d2817` *marketing specialist* numa *startup* → *senior marketing analyst*; `dccbc061` ateu convicto → explorando o budismo; `36580ce8` achou que era resfriado → bronquite (a resposta esperada é o valor que substituiu a crença anterior); `61f8c8f8` 5K em 45 min no ano anterior → 35 min (resposta: a diferença, 10 min; as duas sessões são do mesmo dia) | As 5 entram no ensaio (D-E7-5) |
| 8 | **`6456829e` não é valor que mudou** | “5 tomato plants initially” e “3 plants” de pepino, em sessões diferentes; nenhum valor posterior substitui o inicial e a resposta (8) é uma soma | Fica de fora (D-E7-5) |

### 2.4 Medições da M7.5 (14/12/2026)

Fonte: `llm-memory eval` único (código 0, 578 s, 14 perguntas, 4 distratores, `--max-cost-usd 0.95`) e um `llm-memory ask` real; saídas no rascunho, fora do repositório.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 9 | **14 de 14 `result.json` completos; gasto dentro de D-E7-1** | Custo total US$ 0,8104: extração 0,0311, `consolidation` 0,3349, resposta 0,4035, juiz 0,0408; US$ 0,0579 por pergunta (previsto 0,068). 250 chamadas; 6 `merge`, 9 `supersede`, 448 `new_root`, 1 recusa | Sobra ≈ US$ 0,17 do teto de 0,95 |
| 10 | **Meta de D-E7-6 atingida** | Perguntas de valor atual (10): `succession` 9 `correct` e 1 `other_version`; `agent`, `agent_checked` e `flat_dated` 10 `correct`. Valor anterior (4): as 4 condições 4 `correct`. Mudanças `agent` → `agent_checked`: 0 melhoraram, 0 pioraram, 14 iguais. Limite do *harness*: 0 na leitura, 0 na conferência. (a) 0 regressões; (b) `agent_checked` 14 contra `flat_dated` 14 | O1 atendido; a `flat_dated` já não é superior (E6: `agent` 9 × `flat_dated` 10; o erro `0ddfec37` não estava neste conjunto) |
| 11 | **O5: custo e *tokens* por resposta** | Custo médio: `succession` US$ 0,0049; `agent` (leitura) 0,0099; `agent_checked` 0,0183 (inclui a leitura); `flat_dated` 0,0057. *Tokens* de entrada médios: 2297; 4521; 8115; 2636. Cerca de 2 vezes o custo da leitura sozinha e 3,2 vezes o da `flat_dated` | Conferência custa ≈ US$ 0,0084 a mais por resposta, sem meta (D-E7-6) |
| 12 | **Rótulo não `correct`: só `succession` em `69fee5aa`** | Esperado 38; a `succession` respondeu 37 (`other_version`: o 1915-S Barber quarter, adicionado depois, não entrou no valor vigente). Rótulo do juiz certo. Causa: `consolidation`/leitura da `succession` (sem relação com a conferência) | Sem ação |
| 13 | **Rótulos das 5 de outros tipos e mudanças `agent` → `agent_checked` conferidos à mão** | As 5 (`c5e8278d`, `5d3d2817`, `dccbc061`, `36580ce8`, `61f8c8f8`) × 4 condições: 20 de 20 rótulos `correct` certos (Johnson; *marketing specialist at a small startup*; *staunch atheist*; bronchitis; 10 minutos). Nenhuma pergunta mudou de rótulo. Ressalva: em `69fee5aa` a `agent_checked` rotulada `correct` hesita (“não posso dar um total definitivo… 38 seria minha inferência”); o `agent` afirmou 38 como inferência | O juiz aceita a resposta hedgeada; vale vigiar se a conferência torna respostas inferenciais mais fracas |
| 14 | **`ask` real** | `LLM_MEMORY_HOME` = pasta de `c5e8278d`; pergunta e `--date 2023-05-29`: código 0; saída “Your last name before the change was Johnson…”; `stderr`: `read 1 turns, check 2 turns, 1 tool calls, 7001 input tokens, 115 output tokens`; hash do `memory.db` igual antes e depois | `ask` somente leitura confirmado; ≈ US$ 0,015 |
| 15 | **Suíte e `check`** | 1065 aprovados em 3.12 (105 s) e em 3.13 (74 s), cobertura 100%; `ruff check` e `ruff format --check` limpos; `llm-memory check` sem problemas nos 14 bancos | Sem regressão |
| 16 | **Credencial e escopo** | Busca literal da chave em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saídas do ensaio (incluindo os `.db`) e `git log --all -p`: 0 ocorrências. `git diff --stat feat/memoria-llm...HEAD` em `ingestion`, `consolidation`, `storage`, `read` e `mcp_server.py`: vazio | RNF-03 atendido; sem mudança de comportamento |

## 3. Escopo

**Dentro**
- `src/llm_memory/harness.py`: laço de leitura, fase de conferência obrigatória, resultado com a resposta inicial e a conferida, *tokens* e chamadas de ferramenta.
- `evaluation/agent.py` substituído pelo *harness* (sem duas cópias do laço).
- `eval`: condição nova `agent_checked` (resposta conferida); `agent` passa a ser a resposta antes da conferência, da mesma execução; juiz com 4 rótulos; meta de D-E7-6 no `summary.json`; `--question-id` aceita perguntas de outros tipos.
- CLI `llm-memory ask`, variável `LLM_MEMORY_ANSWER_MODEL` (D-E7-8) e opção `--date` (D-E7-9).
- Ensaio real em 14 perguntas com 4 distratores (D-E7-1, D-E7-5).
- PRD mãe: E7 no plano; O3, RF-25 e RF-27 e um requisito novo do *harness* no encerramento.

**Fora**
- Ferramenta MCP `ask` (o *harness* exposto a clientes MCP): depois do ensaio, se a conferência se pagar (D-E7-2).
- Jev ou outro verificador barato que decide quando conferir: etapa posterior, com chave e fornecedor novos decididos no PRD mãe (D-E7-7).
- Pular a conferência quando a resposta é “não sei” (exige julgar a resposta; D-E7-3).
- Extração, `consolidation`, armazenamento e ferramentas de leitura: sem mudança de comportamento.

## 4. Princípios

1. **A conferência não é opcional.** Toda resposta do *harness* passa pelo turno de conferência; não há caminho que devolva a resposta sem ele.
2. **Sem *fallback*.** Se o laço ou a conferência passam do limite de turnos, o resultado não tem resposta e diz em que fase parou; a resposta inicial nunca é devolvida no lugar da conferida (D-E7-4).
3. **Um laço só.** O `eval` mede o mesmo código que a CLI usa; nada de cópia do laço na avaliação.
4. **Medição pareada.** A resposta antes e depois da conferência vem da mesma execução e é julgada na mesma chamada do juiz.
5. **Testes sem custo** (RNF-02): cliente falso (`FakeClient`, `scripted_turn`); custo real só no ensaio, dentro de D-E7-1.
6. **Credencial fora de tudo** (RNF-03): lida do ambiente ou do `.env` como hoje; nunca em log, relatório ou banco.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── harness.py            laço de leitura + conferência; HarnessAnswer
├── cli.py                comando `ask`
├── config.py             LLM_MEMORY_ANSWER_MODEL
└── evaluation/
    ├── agent.py          removido (o `eval` chama o harness)
    ├── answer.py         CONDITIONS com `agent_checked`
    ├── dataset.py        perguntas por `id`, de qualquer tipo
    ├── judge.py          4 rótulos
    └── run.py            condição `agent_checked`, meta de D-E7-6
```

### 5.2 *Harness* (`harness.py`) — O3, D-E7-2 a D-E7-4

- `answer(client, store, question, question_date) -> HarnessAnswer`.
- **Leitura:** igual ao `answer_with_agent` de hoje: primeira mensagem com a data, o resultado de `list_heads` e a pergunta; `SYSTEM` = leitor + `INSTRUCTIONS`; ferramentas `open_memory` e `open_event` com `READ_TOOL_DESCRIPTIONS`; até `MAX_TURNS = 6`; erro do modelo ou da leitura vira `is_error` no `tool_result`.
- **Conferência:** depois do primeiro `end_turn`, o *harness* acrescenta a resposta do assistente e uma mensagem do usuário com `CHECK` (texto de D-E7-3) e segue o laço por até `MAX_CHECK_TURNS = 4` turnos, com as mesmas ferramentas; o `end_turn` dessa fase é a resposta final.
- `HarnessAnswer`: `initial` (texto da primeira resposta), `final` (texto conferido; vazio quando o limite é atingido), `limit` (`None`, `"read"` ou `"check"`), `turns` de cada fase, `tool_calls` de cada fase (nome e `id`), `input_tokens`, `output_tokens`. *M7.2:* o *harness* guarda turnos, `tool_calls` e *tokens* por fase (`read` e `check`, cada uma um `Phase`); `input_tokens` e `output_tokens` são a soma. O `eval` precisa da leitura à parte (§5.4).
- Limite: na fase de leitura, `initial` e `final` vazios e `limit = "read"`; na conferência, `initial` preenchida, `final` vazio e `limit = "check"` (D-E7-4).
- `LLMError` sobe, como hoje. Nada grava no `Store`; `ingest_event` não é oferecida.

### 5.3 CLI (`cli.py`, `config.py`) — RF-27, D-E7-8, D-E7-9

- `llm-memory ask QUESTION [--date AAAA-MM-DD]`: abre o `Store` de `LLM_MEMORY_HOME` só para leitura, chama o *harness* com o modelo de `LLM_MEMORY_ANSWER_MODEL` (padrão `claude-sonnet-5-5`) e escreve a resposta conferida em `stdout`; em `stderr`, uma linha com turnos de cada fase, chamadas de ferramenta e *tokens*.
- `--date` padrão: a data local de hoje; valor fora do formato é erro de uso.
- Códigos: 0 com resposta; 7 (`EXIT_TURN_LIMIT`) quando o *harness* para no limite, com a fase em `stderr`; erro de credencial ou do modelo, como os outros comandos.
- Ajuda do comando em inglês (D-E0-7), dizendo que a resposta passa pela conferência.

*M7.4:* o banco abre com `Database.open(layout, write=False)` (`mode=ro`), sem alterar `storage/`; `--date` vira `AAAA-MM-DDT00:00:00` para o *harness* (o `eval` passa data e hora); só `AAAA-MM-DD` com 10 caracteres é aceito; banco ausente ou LLM com erro dão código 1, como os outros comandos; o `eval` não lê `LLM_MEMORY_ANSWER_MODEL`.

### 5.4 Avaliação (`evaluation/`) — D-E7-5, D-E7-6

- `CONDITIONS = ("succession", "agent", "agent_checked", "flat_dated")`; `agent` é `HarnessAnswer.initial` e `agent_checked` é `final`, da mesma chamada ao *harness*. Custo e *tokens* da chamada contam uma vez, em `agent_checked`; `agent` registra os *tokens* da fase de leitura.
- `result.json` guarda, para `agent_checked`, `limit`, turnos e chamadas de ferramenta das duas fases. Retomada com `result.json` sem `agent_checked` é `EvalError` (não mistura formatos).
- Juiz: `label_d`, com as mesmas regras; a ordem segue `CONDITIONS`.
- `--question-id` aceita `id`s de qualquer tipo do arquivo; sem `--question-id`, continua só *knowledge update*.
- `summary.json`: objetivo de D-E7-6 com as partes (a) e (b) e o número de rótulos que mudaram entre `agent` e `agent_checked` (melhorou, piorou, igual); custo por resposta de cada condição.
- *M7.3:* o custo por resposta do `agent` é o da fase de leitura, só informativo (já está dentro do de `agent_checked`: não somar); `stages["answer"]`, o custo da pergunta e o teto contam a chamada uma vez. `result.json` guarda em `agent_checked` `limit`, e `read` e `check` com `turns` e `tool_calls`; o resumo traz `limit` (quantas pararam em `read` e em `check`) e `changes`. Mudança entre dois rótulos que não são `correct` conta em `other` ("outra mudança"). Registro fora do formato, de qualquer tipo, é `DatasetError` ao carregar o conjunto.

### 5.5 Dependências

Nenhuma nova.

### 5.6 Segurança e robustez

- O *harness* só lê; testes provam que `ingest_event` não é oferecida e que o banco não muda.
- Limite de turnos sempre visível (`limit`, código 7); nenhuma resposta sem conferência sai do *harness*.
- Credencial: as mesmas regras do `eval` e do `ingest`.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 estado vigente primeiro: meta em D22 | §5.4; D-E7-6 | M7.3, M7.5 |
| O3 leitura por seleção, agora pelo *harness* | §5.2 | M7.2 |
| O5 custo por resposta com conferência | §5.4 | M7.5 |
| RF-22 a RF-25 leitura e servidor MCP sem mudança de comportamento | §3, §5.2 | M7.2 |
| RF-27 comandos da CLI (`ask`) | §5.3 | M7.4 |
| RNF-02 testes sem custo; RNF-03 credencial | §4, §5.6 | M7.2 a M7.5 |
| D19 orçamento | D-E7-1 | M7.5 |
| D22 meta do O1 | D-E7-6 | M7.5 |
| R2 custo; R3 contexto | achados 4 e 5; §10 | M7.5 |
| Critério de saída E7: meta de D-E7-6 atingida ou desvio explicado, em perguntas inéditas | §5.4; M7.5 | M7.5 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone intermediário (nem a M7.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta, é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no WORKLOG/commit.

### M7.1 — Reconhecimento (perguntas de valor anterior, sem custo)

Objetivo: confirmar à mão as perguntas de valor anterior do achado 2 e fixar a lista do ensaio. Nenhum código de produção; scripts descartáveis no rascunho, resultados no WORKLOG. A aprovação da M7.1 é a aprovação deste PRD.

- [x] **M7.1 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M7.1.1** — Para cada candidata do achado 2, a evidência do valor anterior e do atual está nas falas do usuário (D-E5a-4) e a resposta esperada é um valor que mudou *achados 7 e 8*
- [x] **M7.1.2** — Lista do ensaio fixada em D-E7-5 (9 de *knowledge update* e 5 de valor anterior) *D-E7-5*
- [x] **M7.1.3** — Ajustes registrados neste PRD (§2.3, decisões) *§2.3*

**Critérios de aprovação**

- [x] 5 perguntas de valor anterior confirmadas, com o trecho de cada evidência citado no WORKLOG. *`m71.py` no rascunho*
- [x] Nenhum gasto de API; nenhum dado do LongMemEval dentro do repositório. *`git status`*

### M7.2 — *Harness* com conferência

- [x] **M7.2 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M7.2.1** — `harness.py` com leitura e conferência (§5.2); `CHECK` igual ao de D-E7-3 — *`test_the_check_text_the_system_prompt_and_the_tools_are_the_specified_ones`*
- [x] **M7.2.2** — `evaluation/agent.py` removido; o `eval` usa o *harness* sem mudar os resultados das condições atuais — *`test_run.py` e `test_cli_eval.py` com as asserções de antes*
- [x] **M7.2.3** — Testes com `FakeClient` — *`tests/test_harness.py`*

**Critérios de aprovação**

- [x] Toda resposta passa pela conferência: o segundo pedido ao modelo traz a resposta e `CHECK`. — *`test_every_answer_is_checked_the_second_request_carries_the_answer_and_the_check`*
- [x] Ferramentas na conferência funcionam como na leitura. — *`test_tools_work_in_both_phases_and_each_phase_records_its_own_turns_and_calls`*
- [x] Limite na leitura e na conferência: `final` vazio e `limit` com a fase; nunca a resposta inicial como final (mutação). — *`test_the_read_limit_leaves_initial_and_final_empty_and_makes_no_seventh_call`, `test_the_check_limit_leaves_final_empty_never_the_initial_answer`*
- [x] Nada grava no `Store`; `ingest_event` não é oferecida. — *`test_the_database_does_not_change_and_ingest_event_is_never_offered`*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. — *1022 testes, cobertura 100%*

### M7.3 — Avaliação com a resposta conferida

- [x] **M7.3 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M7.3.1** — Condição `agent_checked`; `agent` = resposta inicial da mesma execução (§5.4) — *`test_result_json_has_the_fields_of_the_prd_and_the_cost_of_each_stage`*
- [x] **M7.3.2** — Juiz com 4 rótulos — *`test_each_label_goes_back_to_the_condition_that_was_drawn_for_it`*
- [x] **M7.3.3** — `--question-id` com perguntas de qualquer tipo — *`test_question_id_loads_a_question_of_another_type_and_the_default_selection_does_not`*
- [x] **M7.3.4** — `summary.json` com a meta de D-E7-6, rótulos que mudaram e custo por resposta — *`test_the_objective_is_met_with_no_regression_and_as_many_correct_as_the_flat_dated`*

**Critérios de aprovação**

- [x] Uma chamada ao *harness* por pergunta para `agent` e `agent_checked`; custo contado uma vez. — *`test_a_question_with_two_sessions_makes_exactly_10_calls_to_the_llm`*
- [x] Retomada com `result.json` no formato antigo é `EvalError` (mutação). — *`test_a_result_json_without_agent_checked_is_an_error_and_is_not_migrated`*
- [x] Meta calculada certo nos casos limite (regressão, empate com a `flat_dated`). — *`test_one_regression_from_correct_fails_part_a_even_with_more_correct_than_flat_dated`*
- [x] Pergunta de outro tipo carrega pelo `id`; sem `--question-id`, só *knowledge update*. — *`test_question_id_loads_a_question_of_another_type_and_the_default_selection_does_not`*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. — *`uv run pytest -q`*

### M7.4 — Comando `ask` e documentação

- [x] **M7.4 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M7.4.1** — `llm-memory ask` com `--date` e códigos de saída (§5.3) — *`test_ask_prints_only_the_checked_answer_and_a_usage_line`*
- [x] **M7.4.2** — `LLM_MEMORY_ANSWER_MODEL` em `config.py` — *`test_answer_model_defaults_to_sonnet_and_comes_from_its_variable`*
- [x] **M7.4.3** — Ajuda dos comandos `ask` e `eval` atualizada — *`test_ask_help_says_the_answer_is_checked`*, *`test_eval_help_names_the_four_conditions`*

**Critérios de aprovação**

- [x] `ask` escreve só a resposta conferida em `stdout`; limite dá código 7 com a fase em `stderr`. — *`test_ask_prints_only_the_checked_answer_and_a_usage_line`*, *`test_ask_at_the_turn_limit_exits_7_with_the_phase_and_no_answer`*
- [x] `--date` inválida é erro de uso; sem `--date`, a data local de hoje. — *`test_ask_with_an_invalid_date_is_a_usage_error`*, *`test_ask_without_a_date_gives_the_harness_todays_local_date`*
- [x] `ask` não grava no banco (teste com o arquivo antes e depois). — *`test_ask_does_not_change_the_database`*
- [x] `ruff`, formatação e suíte rápida limpos; cobertura na meta do projeto. — *suíte completa: 1065 passaram, cobertura 100%*

### M7.5 — Ensaio real e encerramento

- [x] **M7.5 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência — *aprovado pelo responsável em 14/12/2026*

**Submilestones**

- [x] **M7.5.1** — `llm-memory eval` nas 14 perguntas de D-E7-5, com 4 distratores, dentro de D-E7-1 — *`llm-memory eval --distractors 4 --max-cost-usd 0.95` (código 0; 14 `result.json`)*
- [x] **M7.5.2** — Rótulos não `correct` e todas as mudanças entre `agent` e `agent_checked` conferidos à mão — *conferência à mão (achados 12 e 13)*
- [x] **M7.5.3** — O1 contra a meta de D-E7-6; O5 (custo e *tokens* por resposta) — *`summary.json` do `eval` (achados 10 e 11)*
- [x] **M7.5.4** — `llm-memory ask` real numa pergunta do ensaio; suíte inteira com os `slow` em 3.12 e 3.13; `check` nos bancos; busca da credencial — *`llm-memory ask`; `pytest -m "slow or not slow"`; `llm-memory check`; busca literal da chave (achados 14 a 16)*
- [x] **M7.5.5** — PRD mãe: O3, RF-27 e requisito do *harness*; resultado e lições da E7; Definition of Done — *PRD mãe v1.48 (O3, RF-27, RF-29, resultado e lições em §13.4)*; DoD assinada pelo responsável (14/12/2026)

**Critérios de aprovação**

- [x] 14 de 14 `result.json` completos, ou as que faltam explicadas. — *`llm-memory eval` (14 pastas com `result.json`)*
- [x] Gasto dentro de D-E7-1. — *total do `eval` US$ 0,8104; com o `ask`, US$ 0,826*
- [x] Meta de D-E7-6 atingida, ou desvio explicado com as causas conferidas à mão. — *`Objective O1: met` no `eval`*
- [x] `llm-memory check` sem problemas em todos os bancos do ensaio. — *`llm-memory check` (14 bancos)*
- [x] Nenhuma credencial em código, documentos, saídas do ensaio ou `git log --all -p`. — *busca literal da chave: 0 ocorrências*
- [x] Checklist da §8 completo e assinado pelo responsável. — *assinado pelo responsável em 14/12/2026*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M7.1 Reconhecimento | E6; D-E7-5 | 0,25 d |
| M7.2 *Harness* | M7.1; D-E7-2 a D-E7-4 | 0,5 d |
| M7.3 Avaliação | M7.2; D-E7-5, D-E7-6 | 0,5 d |
| M7.4 `ask` e documentação | M7.2; D-E7-8, D-E7-9 | 0,25 d |
| M7.5 Ensaio e encerramento | M7.3, M7.4; D-E7-1, D-E7-6 | 0,5 d |
| **Total** | | **≈ 2 dias úteis** (macroetapa nova, sem estimativa no PRD mãe) |

## 8. Definition of Done da E7

- [x] Todos os critérios de M7.1–M7.5 marcados, com evidência. — *assinado pelo responsável em 14/12/2026*
- [x] Toda resposta do *harness* passa pela conferência; limite sempre visível, sem *fallback*. — *`test_every_answer_is_checked_the_second_request_carries_the_answer_and_the_check`; `test_ask_at_the_turn_limit_exits_7_with_the_phase_and_no_answer`*
- [x] O1 medido nas 14 perguntas com distratores, antes e depois da conferência; meta de D-E7-6 atingida ou desvio explicado. — *`llm-memory eval` (achado 10)*
- [x] O5 medido com a conferência. — *`llm-memory eval` (achado 11)*
- [x] Extração, `consolidation`, armazenamento e servidor MCP sem mudança de comportamento. — *`git diff --stat feat/memoria-llm...HEAD` nesses módulos: vazio*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. — *busca literal da chave (achado 16)*
- [x] Documentação suficiente para quem retomar o projeto sem contexto adicional (PRDs e WORKLOG; sem README). — *PRD da E7, PRD mãe v1.49 e `docs/worklog/WORKLOG-E7-harness-conferencia.md`*
- [x] Merge e tag realizados; PRD mãe atualizado. — *merge e tag de 14/12/2026; PRD mãe v1.49*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E7-1 (D19) | Qual o orçamento de custo real da E7? | M7.5 | **Proposta**: **US$ 1,00**, todo no ensaio (a M7.1 não gasta); `--max-cost-usd 0.95`; 14 perguntas a ≈ US$ 0,068 (achado 5). Alternativa: US$ 1,40 para as 14 de *knowledge update* inéditas e as 5 de valor anterior (19 perguntas) **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”). **Gasto real:** US$ 0,826 (`eval` 0,8104 + `ask` ≈ 0,015 pelos *tokens*) |
| D-E7-2 | Onde o *harness* fica e como é exposto? | M7.2 | **Proposta**: módulo de produto `harness.py`, usado pela CLI (`ask`) e pelo `eval`; o servidor MCP continua com as ferramentas de leitura, sem conferência; ferramenta MCP `ask` só depois do ensaio, se a conferência se pagar **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-3 | Qual a conferência? | M7.2 | **Proposta**: um turno sempre, com o texto do PRD da E6, n.º 22, sem mudança: “Before I accept it, check your answer against the question. Does every part of it answer exactly what was asked, as stated by the memories or events you opened, without inferring anything? Check in particular any period, date, place, person or occurrence the question names: the memories must state it, not just be compatible with it. If something is not stated, use the tools to look further (for example, follow `previous` or open an event), or say you don't know. Then give only your final answer.”; até 4 turnos a mais. Também para “não sei”: pular exigiria julgar a resposta **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-4 | O que acontece no limite de turnos? | M7.2 | **Proposta**: sem resposta, com a fase (`read` ou `check`); a CLI sai com código 7. Devolver a resposta inicial seria um *fallback* que esconde a falha da conferência **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-5 (D-E6-8) | Quais perguntas? | M7.1, M7.5 | **Proposta**: as 9 primeiras de *knowledge update* inéditas na ordem do arquivo (`d7c942c3`, `69fee5aa`, `7401057b`, `cf22b7bf`, `a2f3aa27`, `c7dc5443`, `06db6396`, `3ba21379`, `dad224aa`) e 5 de valor anterior confirmadas na M7.1 entre as 6 do achado 2; 4 distratores do `_s` por pergunta, como na E6 **Decidido em 14/12/2026** (lista fixada na M7.1: as 9 acima e `c5e8278d`, `5d3d2817`, `dccbc061`, `36580ce8`, `61f8c8f8`; `6456829e` fora, achado 8) (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-6 (D22) | Qual a meta do O1 na E7? | M7.5 | **Proposta**, fixada antes do ensaio: nas 14 perguntas, (a) nenhuma pergunta `correct` em `agent` deixa de ser `correct` em `agent_checked`; (b) `agent_checked` com pelo menos tantos `correct` quanto a `flat_dated`. Custo por resposta registrado, sem meta **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-7 | Usar o Jev para decidir quando conferir? | — | **Proposta**: fora da E7. Exige chave e fornecedor novos e calibração com dados rotulados; candidato a etapa posterior, se o custo da conferência pesar **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-8 | Qual modelo responde no *harness*? | M7.4 | **Proposta**: `LLM_MEMORY_ANSWER_MODEL`, padrão `claude-sonnet-5-5` (o mesmo do `eval`, D-E5a-6); `--answer-model` do `eval` continua **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |
| D-E7-9 | Qual a data da pergunta no `ask`? | M7.4 | **Proposta**: `--date AAAA-MM-DD`, padrão a data local de hoje **Decidido em 14/12/2026** (responsável confirmou a proposta: “aprovado, concordo com as propostas da E7. não implemente e7”) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| A conferência deixa respostas certas em dúvida (“as memórias não dizem…”) e o juiz as rotula `abstained` | Meta (a) mede exatamente isso; mudanças conferidas à mão (M7.5.2) |
| Custo por resposta dobra (achado 4) | Registrado no O5; verificador barato fica como etapa posterior (D-E7-7) |
| Amostra pequena (14) e só 5 de valor anterior | Perguntas inéditas; resultado tratado como indício, não como prova |
| Perguntas de valor anterior de uma sessão só não formam cadeia (`previous`) | Medem a conferência (inferência sem base), não a árvore; resultado separado por grupo no `summary.json` |
| Limite de 4 turnos na conferência cortar respostas | `limit = "check"` visível e contado; conferido no ensaio |
