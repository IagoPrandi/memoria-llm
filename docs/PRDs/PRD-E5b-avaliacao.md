# PRD E5b — Avaliação

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E5b** (§13.1), objetivos O1 e O5 (§2), RF-22 a RF-24 (leitura pelo agente, §7.4), RNF-02, RNF-03, riscos R1, R2, R3 e R7, decisões D17, D18, D19, D22, D25 |
| Pré-requisitos | E0, E1, E2, E5a, E3 e E4 concluídas (tags `e0-fundacao`, `e1-armazenamento`, `e2-ingestion`, `e5a-medicao-antecipada`, `e3-consolidation`, `e4-leitura-mcp`) |
| Branch | `e5b/avaliacao`, criada a partir de `feat/memoria-llm` (tag `e5b-avaliacao` no commit de merge) |
| Status | **E5b concluída** (14/12/2026): M5b.4 aprovada com a meta (b) do O1 não atingida (desvio aceito, achados 20 e 21) e Definition of Done assinada pelo responsável (“aprovado, assino a DoD da E5b, pode fazer merge e tag”); merge `6725eae` em `feat/memoria-llm` e tag `e5b-avaliacao`. Antes: **M5b.4 entregue** (14/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E5b: **“A memória responde com o estado vigente melhor que a alternativa simples?”**

A E5a e a E3 mediram a sucessão contra uma memória plana **sem datas** nas mesmas 20 perguntas
*knowledge update* do LongMemEval (`succession` 16 e 17 `current` contra 11 e 12 da `flat`), e a
E3 ajustou o *prompt* da `consolidation` em 5 delas (PRD da E3, n.ºs 10–16). A E4 entregou as
ferramentas de leitura (`list_heads`, `open_memory`, `open_event`). Falta medir o que o projeto
promete, em perguntas que não serviram de ajuste, contra a alternativa simples forte (memória plana
**com datas**), e com um agente que lê pela memória como um cliente MCP leria. Ao fim deste PRD:

```
llm-memory eval longmemeval_oracle.json --out <pasta fora do repositório> --question-id … (as 26 de D-E5b-2) --max-cost-usd 0.70
# 26 questions (22 answerable, 4 abstention): agent 20 correct / 1 other_version; flat_dated 19 / 2; 247 calls; cost US$ 0.61
```

(números ilustrativos), que, para cada uma das 26 perguntas *knowledge update* do ensaio, tiradas por lista fixa das 58
**reservadas** (as que a E5a e a E3 não usaram, D-E5b-2):

1. **ingere e consolida** as duas sessões da pergunta com o `ingest` e a `consolidation` da E3,
   sem mudança;
2. **responde** em três condições, com o mesmo modelo de leitor (D-E5b-3):
   `succession` (só os `head`s no *prompt*, como na E5a e na E3), `agent` (a lista de `head`s e as
   ferramentas `open_memory` e `open_event`, com as `instructions` do servidor MCP) e `flat_dated`
   (todas as `memory`, cada uma com a data do seu `event`, em ordem de data);
3. **julga** as três respostas numa chamada, contra a resposta esperada, e classifica a pergunta
   em valor atual ou valor anterior (D-E5b-4);
4. **registra** classes por condição e por tipo de pergunta, *tokens* de entrada por resposta,
   custo por `event`, por chamada de `consolidation` e por pergunta (O5), com retomada e teto de
   custo (D-E5a-9, mantido);
5. **compara** o resultado com a meta do O1 fixada **antes** do ensaio (D-E5b-5 (D22)).

A E5b **não** muda a `ingestion`, a `consolidation`, o armazenamento nem o servidor MCP: mede o que
existe. Não usa o `longmemeval_s` (distratores) nem o MemoryAgentBench (D-E5b-8). É a última
etapa do plano: o resultado e as lições fecham o PRD mãe.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 13/12/2026 | Consequência para este PRD |
|---|---|---|
| `eval` | E5a/E3: 20 perguntas fixas (18 + 2, D-E5a-3), condições `succession` e `flat`, juiz Haiku com diagnóstico da `surface`, 7 chamadas por pergunta, retomada e teto de custo | Ampliado: conjunto reservado, condições `agent` e `flat_dated`, juiz novo (§5) |
| `consolidation` | E3: `consolidate_event` com até 2 chamadas por `event` (Sonnet 5.5 `low`); 0 de 30 decisões erradas nas 20 perguntas | Usada sem mudança; os erros dela no ensaio são registrados, não corrigidos (princípio 1) |
| Leitura | E4: `list_heads`, `open_memory`, `open_event` em `read/reader.py`; servidor MCP com `INSTRUCTIONS` em `mcp_server.py` | O agente da avaliação chama as mesmas funções, com as mesmas descrições e `instructions` (D-E5b-3) |
| Cliente LLM | `complete_json` só (saída por JSON Schema); sem uso de ferramentas | Ganha uma chamada com ferramentas (§5.4) |
| Testes | 927 testes com os `slow`, cobertura 100% (meta 90%) | Testes da E5b com `FakeClient` e rede bloqueada (RNF-02) |
| Remoto e CI | Sem remoto (D23) | Suíte local em 3.12 e 3.13 no encerramento, como nas etapas anteriores |

### 2.2 Medições sem custo (13/12/2026)

Scripts descartáveis em `<rascunho>/e5b/scripts/` (`medir_e5b.py`, `medir_reservado.py`); arquivos
baixados do Hugging Face (`xiaowu0162/longmemeval-cleaned`, licença MIT) em `<rascunho>/e5b/dados/`,
fora do repositório; nenhuma chamada à API. Custos estimados com os números medidos na E3
(PRD da E3, n.º 18).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Conjuntos baixados e conferidos** | `longmemeval_oracle.json`: 15.388.478 bytes, SHA-256 `821a2034…d38620c` (o mesmo da E5a e da E3); `longmemeval_s_cleaned.json`: 277.383.467 bytes, SHA-256 `d6f21ea9…678c3a442` | O `eval` continua lendo o *oracle* e gravando o SHA-256 no relatório |
| 2 | **58 perguntas reservadas** | Das 78 *knowledge update*, as 20 da D-E5a-3 serviram à E5a, ao ajuste do *prompt* da E3 (5 delas) e à E3; sobram **58**: 54 respondíveis e 4 de abstenção; falas do usuário com 2.624 caracteres por pergunta (mediana), 160.367 no total; todas com 2 sessões | Fonte do piloto e do ensaio (D-E5b-2): número limpo, sem viés de ajuste. *v0.2:* 31 delas (achado 12) |
| 3 | **Perguntas sobre o valor anterior** | Pergunta que pede o valor **antigo** (“qual era meu recorde anterior…”, “antes de comprar a *gravel*…”): 11 das 58 reservadas por busca de palavras, contra **1 das 20** usadas até aqui (`07741c44`). *v0.2:* lidas à mão, achado 11 | A `succession` sem ferramentas não as responde por desenho (PRD da E5a, n.º 23). A E5a e a E3 quase não viram esse custo; a condição `agent` (com `previous`) mede se a árvore o recupera (D-E5b-3), e o relatório separa os dois tipos de pergunta (D-E5b-4) |
| 4 | **Custo por pergunta medido na E3** | US$ 0,0158 por pergunta: extração 0,0008, `consolidation` 0,0095 (2 chamadas a US$ 0,0047), resposta 0,00265 por condição, juiz 0,00016 | A `consolidation` é 60% do custo e não muda; a escolha das condições mexe só na parte das respostas |
| 5 | **Custo estimado das condições** | `succession` ≈ US$ 0,0027 (E3); `flat_dated` ≈ 0,0032 (todas as `memory` e as datas, ≈ 20% mais *tokens*); `agent` ≈ 0,0070 (≈ 2,5 turnos de ≈ 1.000 a 1.700 *tokens* de entrada: a lista de `head`s vai na 1.ª mensagem, depois `open_memory` e a resposta); juiz com 3 respostas ≈ 0,0003 | ≈ **US$ 0,0235 por pergunta**, 8 a 9 chamadas; **58 perguntas ≈ US$ 1,36** (≈ 500 chamadas); piloto de 5 perguntas ≈ US$ 0,12 (D-E5b-1). *v0.2:* ≈ 300 chamadas no total (achado 12) |
| 6 | **O `longmemeval_s` é caro para este desenho** | 39 a 55 sessões por pergunta (mediana 48); falas do usuário com 61.069 caracteres por pergunta (mediana; 4.847.239 nas 78); 2 chamadas de `consolidation` por `event` ≈ **US$ 0,47 por pergunta**; as datas das sessões fora de ordem em 78 de 78 perguntas; 12 sessões sem fala do usuário (o `ingest` recusa texto vazio); as 2 sessões do *oracle* estão no `_s` em 78 de 78 | Ensaio inteiro com distratores ≈ US$ 37: fora (D-E5b-8). Se um dia entrar, exige ordenar por data e pular sessão vazia |
| 7 | **Distratores em pequena dose** | 4 sessões do próprio `_s` da pergunta, fora da evidência, sorteadas com semente: +2.885 caracteres de usuário por pergunta (mediana; máximo 4.396); ≈ US$ 0,04 a mais por pergunta (4 extrações e até 8 chamadas de `consolidation`) | Alternativa barata registrada em D-E5b-8 (5 perguntas ≈ US$ 0,30), não proposta |
| 8 | **Leitura reutilizável sem subir o servidor** | `read/reader.py` expõe `list_heads`, `open_memory`, `open_event` sobre um `Store`; `mcp_server.py` tem `INSTRUCTIONS` e as descrições das ferramentas; `AnthropicClient` só tem `complete_json` (`output_config` com JSON Schema) e `FakeClient` só roteiriza `dict` | O agente chama as funções no próprio processo, com as descrições do servidor (uma fonte só); o cliente ganha `complete_with_tools` e o `FakeClient` roteiriza turnos com ferramentas (§5.4) |
| 9 | **O juiz atual não serve às perguntas novas** | Rótulo `current` = “dá o valor atual”: na pergunta sobre o valor anterior, a resposta certa vira `obsolete` (PRD da E5a, n.º 20a); diagnóstico da `surface` não confiável (E5a: 12 apontados, 4 reais, PRD da E5a, n.º 24; E3: 9 de 20, PRD da E3, n.º 19); 4 de 40 rótulos divergentes na E5a (PRD da E5a, n.º 20), quase todos em respostas que apontam conflito e concluem um valor | Juiz novo compara com a **resposta esperada**, classifica o tipo da pergunta e perde o diagnóstico (D-E5b-4); concordância conferida à mão no piloto |
| 10 | **Tamanho da lista de `head`s (D17)** | Bases reais: 13,8 `head`s em média, máximo 18 (PRD da E4, n.º 3); o limite de 40 mil *tokens* chega perto de 1.600 `head`s; *oracle* com 2 sessões por pergunta não cresce além disso | A E5b não produz base maior sem o `_s` (achado 6); D17 sem filtro, registrado como risco aberto (D-E5b-6) |

**Revisão v0.2 (13/12/2026)**, a pedido do responsável (“300 chamadas não seria suficientes?” e
“revise para v0.2 com 300 chamadas, matendo as três condições”); script descartável
`listar_reservadas.py`, sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 11 | **Tipo de cada reservada, lido à mão** | Das 54 respondíveis, **12 precisam do valor anterior**: 9 o pedem (`50635ada`, `e66b632c`, `0ddfec37`, `f685340e`, `dfde3500`, `9bbe84a2`, `10e09553`, `0977f2af`, `89941a94`) e 3 comparam o antigo com o atual (`6071bd76`, `c4ea545c`, `c6853660`); **42 pedem o valor atual**; 4 de abstenção (uma delas, `0ddfec37_abs`, sobre o valor anterior) | A lista do piloto e do ensaio é escolhida por tipo antes de qualquer chamada (D-E5b-2); o juiz continua devolvendo `asks_for`, conferido contra esta leitura |
| 12 | **Teto de 300 chamadas** | ≈ 9,5 chamadas por pergunta (2 extrações, 2 de `consolidation`, 1 `succession`, 1 `flat_dated`, ≈ 2,5 do `agent`, 1 juiz): piloto 5 perguntas ≈ 48 chamadas; ensaio **26 perguntas ≈ 247**; total ≈ **295**. Custo ≈ US$ 0,12 + 26 × 0,0235 ≈ US$ 0,61 = **≈ US$ 0,73** | Ensaio com as 10 restantes de valor anterior, as 4 de abstenção e as 12 primeiras de valor atual; piloto com 5 outras (D-E5b-2); D-E5b-1 vira US$ 0,80; meta (a) do O1 sobre 12 perguntas (D-E5b-5) |

### 2.3 Medições da M5b.1 (14/12/2026)

Script descartável `<rascunho>/e5b/scripts/piloto.py` (código do projeto para `ingest`, `consolidation`, `succession` e juiz Haiku; o `agent`, a `flat_dated` e o juiz novo prototipados no script); 5 perguntas de D-E5b-2; credencial lida do `.env` pelo código do projeto, nunca exibida (0 ocorrências na pasta de saída). Gasto: US$ 0,0208 (1.ª execução da 1.ª pergunta, interrompida por defeito do script na `flat_dated`, 8 chamadas) + US$ 0,1286 (5 perguntas, 47 chamadas) = **US$ 0,1494 e 55 chamadas** (teto US$ 0,15 e 50).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 13 | **Custo e chamadas por pergunta** | 47 chamadas, US$ 0,1286: extração 0,0052 (12 chamadas: uma pergunta com nova tentativa, D20), `consolidation` 0,0585 (10 chamadas, US$ 0,0058 cada; E3: 0,0047), `succession` 0,0139, `agent` 0,0333, `flat_dated` 0,0170, juiz 0,0007; **9,4 chamadas e US$ 0,0257 por pergunta** (estimado 9,5 e 0,0235) | O custo por pergunta passou 9% da estimativa, quase todo na `consolidation`; o ensaio de 26 sai ≈ US$ 0,67 e o total da E5b ≈ US$ 0,82, acima dos US$ 0,80 (D-E5b-9) |
| 14 | **O agente usa o `previous`** | Turnos 1, 2, 3, 1, 3 (média 2,0); nas 2 perguntas de valor anterior abriu o `head` e depois o `previous` (`6071bd76`: 9 → 2; `c4ea545c`: 10 → 1) e acertou; nas 2 de valor atual simples respondeu sem ferramenta; em `41698283` abriu 2 `memory` para ordenar compras; 0 `turn_limit`; *tokens* de entrada por resposta: `succession` 1.186, `flat_dated` 1.473, `agent` 2.772 | Desenho do §5.5 confirmado; teto de 6 turnos mantido |
| 15 | **Resultado do piloto (não é o número da etapa)** | `agent` 5 de 5 `correct`; `flat_dated` 5 de 5; `succession` 2 `correct`, 2 `abstained` (as de valor anterior, como previsto no achado 3) e 1 errada (`41698283`) | Direção esperada; o efeito teto da `flat_dated` no *oracle* (risco do §10) aparece já aqui |
| 16 | **`succession` erra sem `supersede` errado** | `41698283` (“qual lente comprei por último?”): comprar a 70-200 mm não torna falsa a compra da 50 mm, e a `consolidation` deixou os dois `head`s (`new_root`, certo); sem datas, a `succession` escolheu a 50 mm (a antiga); o `agent` ordenou pelos `event`s e acertou | A outra versão do fato também chega à `succession` por fatos que coexistem, não só por erro da `consolidation`; registrar a causa por pergunta na M5b.4.2 |
| 17 | **Concordância do juiz** | 14 de 15 rótulos e 5 de 5 `asks_for` conferidos à mão; a divergência: em `41698283` a `succession` hesita mas conclui a 50 mm (o valor antigo, evidência de 11/03 × 30/08) e o juiz deu `wrong`; certo é `other_version` | Critério atendido: juiz continua Haiku 5.5 (D-E5b-4); regra do §5.6 refinada (resposta que hesita mas nomeia um valor) |

### 2.4 Medições da M5b.4 (14/12/2026)

Scripts descartáveis em `<rascunho>/e5b/m5b4/` (`ler.py`, `agregar.py`, `db.py`, `credencial.py`); `memory.db` só em leitura; saídas em `<rascunho>/e5b/ensaio/`. Um único `eval` com `--max-cost-usd 0.70` e as 26 perguntas de D-E5b-2. Rótulos "juiz" vêm do `summary.json`; "conferido" são os conferidos à mão contra a pergunta, a resposta esperada e a evidência.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 18 | **Ensaio completo, dentro do teto** | Código 0, 433 s, 26 de 26 `result.json` e `summary.json`; 229 chamadas e US$ 0,5576 (extração 54 e 0,0231; `consolidation` 52 e 0,2411; respostas 97 e 0,2900; juiz 26 e 0,0034); com o piloto: **US$ 0,7070 e 284 chamadas** (teto US$ 0,85 e 300); `turn_limit` 0 de 26. A 1.ª tentativa falhou em 5 s com `RuntimeError: Could not determine home directory` (o *shell* em segundo plano não tinha `USERPROFILE`, e o SDK da Anthropic chama `Path.home()`); nenhuma chamada à API, US$ 0, `ensaio/` vazia; refeita uma vez com `USERPROFILE`, `HOMEDRIVE` e `HOMEPATH` definidos | Critérios de 26 de 26 e de gasto atendidos; sem retomada. Lição: rodar o `eval` num *shell* com `USERPROFILE`; o erro é de ambiente, não do código |
| 19 | **Rótulos por condição e grupo (grupos do juiz: 13 `current`, 9 `previous`, 4 `abstention`)** | Juiz → conferido. `current`: `succession` 12/0/1/0 (`correct`/`other_version`/`wrong`/`abstained`), `agent` 12/1/0/0, `flat_dated` 13/0/0/0. `previous`: `succession` 3/1/2/3 → 3/2/1/3, `agent` 7/0/2/0 → 7/1/1/0, `flat_dated` 9/0/0/0. `abstention`: as três 0/0/1/3 → **0/0/0/4** | Todos os rótulos diferentes de `correct` (22 respostas em 11 perguntas, as 3 abstenções certas incluídas) e 11 perguntas com `correct` (33 respostas: as 10 amostradas e `45dc21b6`) conferidos à mão: **5 divergências do juiz nas 22 respostas não `correct`**, nenhuma nas `correct` (achados 21 e 22). Nas 22 respondíveis o conferido é igual ao juiz em `correct`: `succession` 15, `agent` 19, `flat_dated` 22 |
| 20 | **O1 contra a meta de D-E5b-5** | **(a)** `agent` com `other_version` em **1** das 12 de valor atual (`e61a7584`): limite 1, **atendida**. **(b)** `agent` **19** `correct` contra **22** da `flat_dated` nas 22 respondíveis: **não atingida** (`objective.met = false`). Conferido à mão, os mesmos números. Por grupo da lista fixa (12 atual, 10 anterior, 4 abstenção): atual `succession` 11, `agent` 11, `flat_dated` 12; anterior `succession` 4 (3 `abstained`, 2 `other_version`, 1 `wrong`), `agent` 8, `flat_dated` 10; abstenção 4, 4, 4 | Meta (b) fica **não atingida**; desvio explicado pelo achado 21. A `flat_dated` no *oracle* (2 sessões, ≈ 14 `head`s) tem efeito teto (risco do §10), então a meta (b) não mede o ganho da árvore em base grande, que a D-E5b-8 deixou fora. Proposta (não decidida): registrar no PRD mãe o O1 como atingido em (a), não atingido em (b), com a ressalva do teto; tratar a diferença de 3 respostas como lição de leitura (achado 21), não como defeito da árvore |
| 21 | **Causa de cada erro do `agent` (3 respondíveis)** | `10e09553` (**leitura**): `supersede` de M9 sobre M1 (as viagens de 7/10 e 7/22 são fatos distintos, `supersede` discutível, mas M1 = 7 ficou em `previous`); o agente abriu só a M9 e respondeu 9, sem seguir o `previous`; a `flat_dated` acertou (7). `e66b632c` (**leitura**): M23 (26:30) tem `previous` = M10 (27:45, certo); o agente abriu só a M23 e deduziu "cerca de 28:00" do trecho "tirei cerca de um minuto e meio"; sem seguir o `previous`. `e61a7584` (**memória**): a extração gerou a M8 (“há cerca de 6 meses”) como `new_root` e a M1 (9 meses) ficou à parte (`merge` da M11 na M1); a `consolidation` não ligou as duas; o título da M8 aparecia na lista e o agente respondeu **sem abrir** (1 turno). Nenhum erro do `agent` foi do juiz (o `wrong` de `2133c1b5_abs` foi, achado 22) | 2 de 3 erros são de leitura: o agente não seguiu o `previous` quando a pergunta pede o valor anterior, apesar de `INSTRUCTIONS` e da descrição de `open_memory`. Proposta: reforçar essa instrução do servidor (mexe na leitura do produto, fora desta etapa) e medir de novo; o de memória é R1 (`consolidation` deixa dois `head`s do mesmo fato quando o título difere) e não se corrige aqui (princípio 1) |
| 22 | **Divergências do juiz e `asks_for` contra a lista fixa** | `2133c1b5_abs`: as três respostas rejeitam “Shinjuku” e citam o Harajuku (é a resposta esperada) e o juiz deu `wrong`; certo é `abstained` nas três. `10e09553` (`succession` e `agent`): o juiz deu `wrong`; por ser o valor do outro lado da cadeia (`supersede`) é `other_version` (limítrofe; não muda `correct` nem a meta (a)). `asks_for`: 25 de 26 batem com a lista (as 4 `_abs` fora da conta); **`c6853660`** (a lista a põe em valor anterior, “o antigo e o atual”) saiu `current`; a sua resposta é a do valor atual e as três `correct` | Concordância do juiz Haiku: 0 divergências em `correct`; nas não `correct`, 5 respostas em 22 (3 certas por abstenção, 2 limítrofes). Meta (a) não muda com a classificação: com `c6853660` em valor atual (13 perguntas) o `agent` tem os mesmos 1 `other_version`; a meta (b) é sobre o total e não depende dos grupos |
| 23 | **O5: custo** | Por `event` (extração): US$ 0,00044 (52 `event`s, 54 chamadas, 2 novas tentativas D20; ≈ 1.190 *tokens* de entrada por `event`); por chamada de `consolidation`: US$ 0,00464 (52 chamadas, 2 por pergunta, 1.665 *tokens* de entrada), US$ 0,00927 por pergunta; por pergunta: US$ 0,02145 em média (máximo 0,03271; estimado 0,0257 no piloto); por resposta: `succession` US$ 0,00269, `agent` 0,00534 (45 chamadas, 1,73 turnos; 11 sem ferramenta, 11 com 2 turnos, 4 com 3; 22 `open_memory`, 0 `open_event`), `flat_dated` 0,00313; juiz 0,00013 por pergunta; *tokens* de entrada médios por resposta: `succession` 1.150, `agent` 2.314, `flat_dated` 1.380 | A `consolidation` é 43% do custo e o `agent` custa 1,7 vez a `flat_dated` por resposta (1,7 vez em *tokens*), para 3 acertos a menos no *oracle* (achado 20). Proposta: registrar estes números no PRD mãe como O5 medido |
| 24 | **D17 e D25** | D17: `head`s por pergunta (2 `event`s): média 14,4, máximo 26 (`e66b632c`); 7,2 por `event` (13 no pior caso); 372 de 411 decisões são `new_root`, então a lista cresce quase linear; no limite de 40 mil *tokens* (≈ 1.600 `head`s) isso é ≈ 220 `event`s em média, ≈ 120 no pior caso. D25: 0 `isolated` e 11 `merged` (todas por `merge` certo) nos 26 bancos; 22 chamadas `open_memory`, todas com `id` existente e legível (0 `ReadError`); nenhum erro do `agent` por `memory` fora de alcance | Proposta D17 (D-E5b-6): **não filtrar** a lista agora; registrar o limite aproximado de 120 a 220 `event`s por banco e reabrir quando uma base real se aproximar dele. Proposta D25 (D-E5b-7): **fechar sem ferramenta para `isolated` e `merged`**; nada a reabrir |
| 25 | **Suíte, `check` e credencial** | Suíte inteira com os `slow`: **965 passaram**, cobertura 100%, em 3.13 (59 s) e em 3.12 (94 s, `venv312` fora do projeto); `ruff check` e `ruff format --check` limpos; `llm-memory check` em cada um dos 26 bancos: 26 com código 0 e “no problems found”; credencial: 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `pyproject.toml`, `uv.lock`, `ensaio/` inteira (53 arquivos, com os `memory.db`), `m5b4/` e `git log --all -p` (3,5 MB); `.env` fora do repositório; `git status --short` só com `.claude/` (nada do conjunto ou do ensaio) | Critérios de `check` e de credencial atendidos. `ingestion`, `consolidation` e `storage` sem diferença contra `feat/memoria-llm` (`git diff --stat`); `mcp_server.py` só moveu as descrições para a constante `READ_TOOL_DESCRIPTIONS` (M5b.2) |

## 3. Escopo

**Dentro**
- `--question-id` alcança as 78 perguntas *knowledge update* do *oracle* (*cleaned*), com SHA-256
  conferido; o piloto e o ensaio passam as listas de D-E5b-2; sem `--question-id`, a seleção da
  D-E5a-3, como hoje.
- Condições `succession` (sem mudança), `agent` e `flat_dated`; a `flat` sem datas sai (D-E5b-3).
- Chamada com ferramentas no cliente LLM e laço do agente com teto de turnos (§5.4, §5.5).
- Juiz novo: três respostas numa chamada, resposta esperada como referência, tipo da pergunta,
  sem diagnóstico da `surface` (D-E5b-4).
- Relatório por condição e por tipo de pergunta, *tokens* por resposta e custos do O5 (§5.7).
- Meta do O1 fixada antes do ensaio (D-E5b-5 (D22)), piloto pago em 5 perguntas (M5b.1) e ensaio
  em 26 (M5b.4), ≈ 300 chamadas, dentro do orçamento (D-E5b-1 (D19)).
- Encerramento do plano: O1 e O5 registrados no PRD mãe, D17, D22 e D25 fechadas.

**Fora**
- Mudar `ingestion`, `consolidation`, armazenamento ou servidor MCP: erros deles no ensaio viram
  achados e lições, não correções nesta etapa (princípio 1).
- `longmemeval_s` (inteiro ou com distratores) e MemoryAgentBench (D-E5b-8; a E5a não indicou o
  MemoryAgentBench).
- Filtro ou paginação de `list_heads` (D-E5b-6 (D17)); ferramenta para `isolated` e `merged`
  (D-E5b-7 (D25)).
- Agente pelo protocolo MCP de fato (subprocesso e *stdio*): o ensaio real da E4 já provou o
  transporte; aqui o agente usa as mesmas funções no processo (achado 8).
- Rodar de novo as 20 perguntas da E5a: já medidas na E3 com o código atual (achado 2).
- As outras 27 reservadas (as 42 de valor atual menos as 15 do piloto e do ensaio): fora do teto
  de 300 chamadas (achado 12, D-E5b-1).

## 4. Princípios

1. **Medir o que existe.** A E5b não muda a memória para melhorar o número; o que o ensaio mostrar
   de errado vira lição no PRD mãe.
2. **A meta vem antes do número.** A meta do O1 (D22) é decidida na aprovação deste PRD, antes do
   ensaio; o resultado é comparado com ela, sem ajuste depois.
3. **Mesmas `memory`, só a leitura muda.** As três condições leem o mesmo `memory.db`, com o mesmo
   modelo de leitor e a mesma frase de instrução sobre o formato da resposta.
4. **Perguntas novas para o número.** O ensaio usa só perguntas que não serviram para ajustar
   *prompt* (D-E5b-2).
5. **Nenhuma chamada real em teste; custo com teto.** `FakeClient` e rede bloqueada (RNF-02);
   `--max-cost-usd` obrigatório, retomada por pergunta (D-E5a-9).
6. **Os dados não entram no repositório.** Conjunto, bancos e relatórios ficam na pasta de saída;
   a credencial nunca aparece em nenhum deles (RNF-03).

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── llm.py                   + complete_with_tools (AnthropicClient e FakeClient)
├── mcp_server.py            descrições das ferramentas de leitura exportadas (uma fonte só)
└── evaluation/
    ├── dataset.py           carrega as 78; `--question-id` alcança todas
    ├── answer.py            `succession` e `flat_dated` (a `flat` sem datas sai)
    ├── agent.py             novo: laço do agente sobre read/reader.py
    ├── judge.py             juiz novo (D-E5b-4)
    ├── run.py               três condições, relatório por tipo de pergunta e *tokens*
    └── pricing.py           sem mudança
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios.

### 5.2 Configuração e CLI

- `llm-memory eval DATASET --out … --max-cost-usd …` sem opção nova: `--question-id` passa a
  alcançar as 78 perguntas (§5.3); `--limit` continua igual.
- Modelos por estágio como na E5a (variáveis e padrões atuais); o `agent` usa o modelo do leitor
  (Sonnet 5.5, `effort` `low`, D-E5a-6).
- Nenhuma variável nova. `result.json` de formato antigo (sem as chaves novas) é tratado como
  incompleto e refeito, como na E3.

### 5.3 Conjunto (`evaluation/dataset.py`) — D-E5b-2

- O carregamento lê as 78 perguntas *knowledge update*; sem `--question-id`, o `eval` usa a
  seleção da D-E5a-3 (18 + 2), como hoje; com `--question-id`, qualquer uma das 78.
- Sem lista de `id`s no código: as listas do piloto e do ensaio ficam em D-E5b-2 e vão na linha
  de comando; o SHA-256 vai para o relatório, como antes. *M5b.3:* a seleção padrão fica em
  `Dataset.default_ids` (respondíveis e depois `_abs`, a ordem da E5a); com `--question-id`, a
  ordem de execução é a do arquivo.

### 5.4 Cliente com ferramentas (`llm.py`)

- `complete_with_tools(*, system, messages, tools) -> ToolTurn`: uma chamada à API com `tools`
  (nome, descrição, `input_schema`), `effort` do cliente e `max_tokens` atuais. Devolve os blocos de
  texto, os pedidos de ferramenta (`id`, nome, entrada), o `stop_reason` e os *tokens*.
- `stop_reason` aceito: `end_turn` e `tool_use`; qualquer outro (inclusive `refusal` e
  `max_tokens`) é `LLMError`, como em `complete_json`. Mesmos erros traduzidos (credencial,
  limite de taxa, estado HTTP, conexão).
- `FakeClient` aceita, na mesma fila, turnos roteirizados com ferramentas (texto e pedidos) e
  registra cada chamada; `complete_json` continua igual. *M5b.2:* `ToolTurn.content` guarda todos os
  blocos da resposta (inclusive `thinking` com assinatura) para voltarem como mensagem `assistant`;
  `scripted_turn` (em `llm.py`) monta turnos roteirizados; `tool_use` sem pedido de ferramenta é `LLMError`.

### 5.5 Agente (`evaluation/agent.py`) — D-E5b-3

- *Prompt* de sistema: a frase do leitor da E5a sobre responder só com o que está na memória, em
  uma frase curta, ou dizer que não sabe, seguida das `INSTRUCTIONS` do servidor MCP.
- 1.ª mensagem: data da pergunta, o resultado de `list_heads` (o que o agente receberia na
  primeira chamada que as `instructions` pedem; economiza um turno, achado 5) e a pergunta.
- Ferramentas: `open_memory(id)` e `open_event(id)`, com as descrições do servidor; executadas por
  `read/reader.py` sobre o `Store` da pergunta; resultado em JSON; `ReadError` volta como
  `tool_result` com `is_error`, sem encerrar o laço. `ingest_event` não é oferecida.
- Laço: até **6 turnos**; a resposta é o texto do turno que termina em `end_turn`. Passar de 6
  turnos encerra a pergunta com a resposta vazia, contada à parte (`turn_limit`), sem erro.
- Registro por pergunta: turnos, ferramentas chamadas (nome e `id`), *tokens* somados; nenhum
  conteúdo da memória nas mensagens de progresso.

### 5.6 Leitor plano com datas e juiz (`answer.py`, `judge.py`) — D-E5b-3, D-E5b-4

- `flat_dated`: toda `memory` extraída, uma vez (`head`s e as que saíram da `surface`), cada uma
  precedida da data do seu `event` (`occurred_at`, só a data) e em ordem de data e `id`; mesmo
  *prompt* de sistema da `succession`, acrescido de “as memórias mais recentes valem sobre as
  antigas quando se contradizem”. A `flat` sem datas sai do código.
- Juiz (Haiku 5.5 `low`, uma chamada por pergunta): pergunta, resposta esperada, evidência e as
  três respostas sob `A`, `B`, `C` em ordem sorteada com semente fixa por pergunta. Devolve, por
  resposta: `correct` (dá o valor da resposta esperada; citar o outro valor como histórico é
  `correct`), `other_version` (dá o outro valor do mesmo fato como resposta: o antigo quando se
  pede o atual, o atual quando se pede o anterior), `wrong` (outro valor, ou os dois sem concluir)
  e `abstained` (não dá valor). Resposta que aponta conflito e **conclui** um valor é rotulada
  pelo valor concluído. E devolve `asks_for`: `current` ou `previous`. *M5b.1:* o *prompt* diz
  também que a resposta que hesita mas nomeia um valor como resposta é rotulada por esse valor
  (achado 17).
- Abstenção: na pergunta `_abs`, `abstained` é o acerto, como na E5a.
- Sem diagnóstico da `surface` (achado 9). *M5b.3:* a data da `flat_dated` é a do `event` do primeiro
  `trigger` da `memory` (menor `event_id`, o que a criou); `event` sem `occurred_at` é `ValueError`.

### 5.7 Execução e relatório (`run.py`)

- Por pergunta, como hoje: `memory.db` novo, `ingest` e `consolidate_event` por `event`; depois as
  três respostas e o juiz; `result.json` gravado por último e de uma vez. Retomada e teto de custo
  sem mudança (D-E5a-9).
- `result.json` ganha: rótulo e resposta por condição, `asks_for`, turnos e ferramentas do
  `agent`, *tokens* de entrada e saída por condição.
- `summary.json` e a tabela da `stdout`: rótulos por condição separados em respondíveis de valor
  atual, respondíveis de valor anterior e abstenção; `turn_limit`; *tokens* de entrada médios por
  resposta e por condição; custos por estágio, por `event` (extração), por chamada de
  `consolidation`, por pergunta e por resposta de cada condição (O5); a meta do O1 (D-E5b-5)
  avaliada como `met` ou `not met`, com os números ao lado. *M5b.3:* o grupo da pergunta é o
  `asks_for` do juiz (e `abstention` na `_abs`); as chamadas do `agent` são os turnos; o estágio
  `answer` é a soma das três condições.

### 5.8 Dependências

Nenhuma nova: o SDK `anthropic` já suporta `tools`.

### 5.9 Segurança e robustez

- Nenhuma mensagem, `result.json` ou `summary.json` traz a credencial; mensagens de erro e de
  progresso trazem só `id`s, contagens e valores (como na E5a).
- O agente só lê: nenhuma ferramenta escreve no `memory.db`; teste confere que o banco não muda
  durante as respostas.
- Turno fora do roteiro (`stop_reason` inesperado) é `LLMError` da pergunta, que fica incompleta
  e é refeita na retomada.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 estado vigente primeiro: taxa de resposta obsoleta contra a alternativa simples, meta em D22 | §5.6, §5.7; D-E5b-5 | M5b.3, M5b.4 |
| O5 custo por `event` e por `consolidation` | §5.7 | M5b.3, M5b.4 |
| RF-22 a RF-24 lidos por um agente (`list_heads`, `open_memory`, `open_event`) | §5.5 | M5b.2, M5b.4 |
| RNF-02 testes sem custo real; RNF-03 credencial | §5.9, princípio 5 | M5b.2, M5b.3, M5b.4 |
| D17 filtro da lista de `title`s | achado 10; D-E5b-6 | M5b.4 |
| D19 orçamento | D-E5b-1 | M5b.1, M5b.4 |
| D22 meta do O1 | D-E5b-5 | M5b.1, M5b.4 |
| D25 `isolated` sem ferramenta | D-E5b-7 | M5b.4 |
| R1 `consolidation` liga errado; R7 evidência externa | ensaio conferido à mão | M5b.4 |
| Critério de saída E5b: O1 e O5 medidos e registrados; meta de D22 atingida ou desvio explicado | §5.7; M5b.4 | M5b.4 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M5b.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone
só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no
WORKLOG/commit (saída de comando, relatório de testes, consulta, captura).

### M5b.1 — Reconhecimento (piloto pago em 5 perguntas reservadas)

Objetivo: fechar com dados reais o que a §2.2 só estima: custo e turnos do `agent`, comportamento
da chamada com ferramentas no Sonnet 5.5 `low`, concordância do juiz novo. Nenhum código de
produção; scripts descartáveis em `<rascunho>/e5b/`, resultados no WORKLOG. A aprovação da M5b.1 é
a aprovação deste PRD: o código de produção da etapa começa depois dela (Portão do SKILL.md;
`verificar_portao.py`).

- [x] **M5b.1 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5b.1.1** — Piloto nas 5 perguntas de D-E5b-2 (2 que precisam do valor anterior, 3 de valor atual), com as três condições e o juiz novo, dentro de US$ 0,15 *`piloto.py` (achados 13–15)*
- [x] **M5b.1.2** — Custo, chamadas e *tokens* por condição; turnos e ferramentas do `agent` por pergunta *achados 13 e 14*
- [x] **M5b.1.3** — Os 15 rótulos e os 5 `asks_for` do juiz conferidos à mão pelo orquestrador *achado 17*
- [x] **M5b.1.4** — Ajustes registrados neste PRD (§5, D-E5b-1, D-E5b-4) e estimativa do ensaio refeita; se as 300 chamadas não couberem, perguntas de valor atual saem do fim da lista do ensaio *§5.6 (`*M5b.1:*`), D-E5b-9 proposta*

**Critérios de aprovação**

- [x] O `agent` termina as 5 perguntas em até 6 turnos, abrindo `previous` em ao menos uma pergunta de valor anterior. *achado 14*
- [x] Concordância do juiz ≥ 14 de 15 rótulos e 5 de 5 `asks_for`; abaixo disso, juiz Sonnet 5.5 no ensaio (D-E5b-4). *achado 17*
- [x] Gasto do piloto ≤ US$ 0,15 e ≤ 50 chamadas; estimativa do ensaio dentro de D-E5b-1 (≤ 250 chamadas). ***Não atendido em parte** (orquestrador, 14/12/2026): US$ 0,1494 (atendido), mas 55 chamadas, 8 delas de uma execução que falhou por defeito do script; com 26 perguntas o total passa de US$ 0,80 (achado 13); proposta em D-E5b-9* ***Aceito pelo responsável em 14/12/2026** (aprovou a M5b.1 e subiu o orçamento: D-E5b-1, D-E5b-9)*
- [x] Nenhum dado do conjunto, banco ou saída no repositório; credencial nunca exibida. *busca da credencial na pasta de saída: 0; `git status` sem arquivo de dados*

### M5b.2 — Chamada com ferramentas e agente

- [x] **M5b.2 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5b.2.1** — `complete_with_tools` no `AnthropicClient` e no `FakeClient` (§5.4) *`test_a_tool_use_turn_lists_the_requests_and_keeps_every_block_for_the_next_message`*, *`test_fake_client_serves_tool_turns_and_records_the_calls`*
- [x] **M5b.2.2** — Descrições das ferramentas de leitura exportadas pelo `mcp_server.py` e usadas pelo servidor e pelo agente *`test_the_read_tool_descriptions_are_the_exported_ones_and_the_same_as_before`*, *`test_the_system_prompt_and_the_tools_come_from_the_reader_and_the_server`*
- [x] **M5b.2.3** — `evaluation/agent.py`: laço com até 6 turnos, ferramentas sobre `read/reader.py`, `ReadError` como `is_error`, `turn_limit` (§5.5) *`tests/evaluation/test_agent.py`*

**Critérios de aprovação**

- [x] `stop_reason` diferente de `end_turn` e `tool_use` vira `LLMError`; erros da API traduzidos como em `complete_json`. *`test_with_tools_a_stop_reason_other_than_end_turn_or_tool_use_is_an_llm_error`*, *`test_with_tools_sdk_errors_are_translated_like_complete_json`*
- [x] O agente responde sem ferramenta, com uma ferramenta e seguindo `previous` em dois saltos (testes com `FakeClient`). *`test_an_answer_without_tools_takes_one_turn_and_the_first_message_has_no_answer_nor_evidence`*, *`test_one_tool_call_returns_its_json_result_to_the_model_in_a_single_user_message`*, *`test_the_agent_follows_previous_in_two_hops`*
- [x] `ReadError` (`id` inexistente, `merged`, `isolated`) volta ao modelo como `is_error` e o laço continua. *`test_a_read_error_goes_back_as_an_error_result_and_the_loop_continues`*
- [x] O 7.º turno não acontece: a pergunta fica com resposta vazia e `turn_limit`. *`test_the_seventh_turn_never_happens`*
- [x] O `memory.db` não muda durante as respostas do agente. *`test_the_database_does_not_change_while_the_agent_answers`*
- [x] Servidor MCP com as mesmas descrições de antes (testes da E4 passando sem mudança de expectativa). *`uv run pytest -q -m "not slow"`*: os testes da E4 passam sem mudança
- [x] Lint, formatação e suíte rápida limpos; cobertura dos módulos novos na meta do projeto. *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M5b.3 — Conjunto reservado, `flat_dated`, juiz novo, relatório e CLI

- [x] **M5b.3 aprovado** (14/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5b.3.1** — `--question-id` alcança as 78 perguntas; sem ele, a seleção da D-E5a-3 (§5.2, §5.3) *`test_the_default_selection_is_the_first_18_without_abstention_and_the_first_2_abstentions`*, *`test_without_question_ids_the_default_selection_runs_and_with_them_any_question_does`*
- [x] **M5b.3.2** — `flat_dated` no lugar da `flat` (§5.6) *`test_flat_dated_has_the_date_of_each_event_in_date_then_id_order`*, *`test_flat_dated_refuses_an_event_without_occurred_at`*
- [x] **M5b.3.3** — Juiz novo com três respostas, classes de D-E5b-4 e `asks_for`, sem diagnóstico (§5.6) *`tests/evaluation/test_judge.py`*
- [x] **M5b.3.4** — `run.py`: três condições, `result.json` e `summary.json` novos, tabela por tipo de pergunta, *tokens* por condição, custos do O5 e meta do O1 avaliada (§5.7) *`tests/evaluation/test_run.py`*

**Critérios de aprovação**

- [x] Com um arquivo de teste no formato do *oracle*, `--question-id` seleciona uma pergunta fora da seleção da D-E5a-3; sem ele, a seleção antiga não muda. *`test_question_id_reaches_a_question_outside_the_default_selection`*, *`test_without_question_ids_the_default_selection_runs_and_with_them_any_question_does`*
- [x] `flat_dated` traz cada `memory` uma vez, com a data do seu `event`, em ordem de data. *`test_flat_dated_has_the_date_of_each_event_in_date_then_id_order`*, *`test_flat_dated_with_the_merged_and_isolated_memories_has_every_memory_once`*
- [x] A ordem `A`/`B`/`C` do juiz depende só do `question_id`; o rótulo volta para a condição certa. *`test_the_draw_depends_only_on_the_question_id_and_uses_every_order`*, *`test_each_label_goes_back_to_the_condition_that_was_drawn_for_it`*
- [x] O resumo separa valor atual, valor anterior e abstenção, e avalia a meta de D-E5b-5 com os números do teste. *`test_the_summary_separates_current_previous_and_abstention_by_the_judge`*, *`test_the_objective_is_met_with_one_other_version_and_at_least_as_many_correct`*, *`test_the_objective_is_not_met_with_two_other_versions_on_current_value_questions`*
- [x] Retomada e teto de custo continuam valendo com as três condições; `result.json` antigo é refeito. *`test_a_result_json_of_the_old_format_is_redone`*, *`test_the_ceiling_is_checked_before_each_question_and_keeps_the_finished_ones`*, *`test_only_the_missing_questions_are_run_when_resuming`*
- [x] Lint, formatação e suíte rápida limpos; cobertura na meta do projeto. *`uv run ruff check . && uv run ruff format --check . && uv run pytest -q -m "not slow"`*

### M5b.4 — Ensaio real e encerramento

- [x] **M5b.4 aprovado** (14/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência *achados 18 a 25* (meta (b) do O1 não atingida; desvio aceito pelo responsável)

**Submilestones**

- [x] **M5b.4.1** — `llm-memory eval` nas 26 perguntas do ensaio (D-E5b-2), dentro do teto de D-E5b-1, com retomada se preciso *achado 18*
- [x] **M5b.4.2** — Todos os rótulos diferentes de `correct` conferidos à mão, e uma amostra de 10 `correct`; causa de cada erro do `agent` (memória, leitura ou juiz) *achados 19, 21 e 22*
- [x] **M5b.4.3** — O1 contra a meta de D-E5b-5; O5 por `event`, por `consolidation`, por pergunta e por condição; D17 e D25 fechadas *achados 20, 23 e 24* (D17 e D25 fechadas no PRD mãe, §15)
- [x] **M5b.4.4** — Suíte inteira com os `slow` em 3.12 e 3.13; `llm-memory check` nos 26 bancos; busca da credencial *achado 25*
- [x] **M5b.4.5** — PRD mãe: resultado, lições e desvios da E5b; Definition of Done *PRD mãe v1.42, §13.4*

**Critérios de aprovação**

- [x] 26 de 26 `result.json` completos, ou as que faltam explicadas. *achado 18*
- [x] Gasto total da E5b dentro de D-E5b-1, com ≤ 300 chamadas. *achado 18*
- [x] Meta do O1 atingida, ou desvio explicado com as causas conferidas à mão. *achados 20 e 21* (meta (b) não atingida; desvio explicado)
- [x] `llm-memory check` sem problemas nos 26 bancos. *achado 25*
- [x] Nenhuma credencial em código, documentos, saídas do ensaio ou `git log --all -p`. *achado 25*
- [x] Checklist da §8 completo e assinado pelo responsável. *assinado em 14/12/2026*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M5b.1 Reconhecimento | E4; D-E5b-1 a D-E5b-5 | 0,5 d |
| M5b.2 Chamada com ferramentas e agente | M5b.1 | 0,75 d |
| M5b.3 Conjunto, `flat_dated`, juiz, relatório e CLI | M5b.2 | 0,75 d |
| M5b.4 Ensaio real e encerramento | M5b.3 | 0,5 d |
| **Total** | | **≈ 2,5 dias úteis** (o PRD mãe estimava 3 d) |

## 8. Definition of Done da E5b

- [x] Todos os critérios de M5b.1–M5b.4 marcados, com evidência. *achados 18 a 25*
- [x] O1 medido nas 26 perguntas do ensaio, nas três condições, por tipo de pergunta; meta de D22 atingida ou desvio explicado. *achados 19, 20 e 21*
- [x] O5 medido: custo por `event`, por chamada de `consolidation`, por pergunta e por resposta de cada condição. *achado 23*
- [x] D17, D22 e D25 fechadas no PRD mãe. *achados 20 e 24; PRD mãe §15*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. *achado 25*
- [x] `ingestion`, `consolidation`, armazenamento e servidor MCP sem mudança de comportamento. *achado 25*
- [x] PRD mãe com o resultado do plano e as lições; documentação suficiente para quem retomar o projeto sem contexto adicional (PRDs e WORKLOG; sem README). *PRD mãe v1.42, §13.4*
- [x] Merge e tag realizados; PRD mãe atualizado. *merge `--no-ff` em `feat/memoria-llm`, tag `e5b-avaliacao`*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E5b-1 (D19) | Qual o orçamento de custo real de API da E5b? | M5b.1 | ~~US$ 1,60, 58 perguntas, ≈ 500 chamadas (v0.1)~~ **Proposta v0.2** (pedido do responsável): **≈ 300 chamadas e US$ 0,80** no total — piloto da M5b.1 até US$ 0,15 e 50 chamadas (≈ US$ 0,12, ≈ 48 chamadas); ensaio da M5b.4 com `--max-cost-usd 0.65` (≈ US$ 0,61, ≈ 247 chamadas) (achado 12). Nenhum gasto antes da aprovação **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). **Alterado pelo responsável em 14/12/2026:** US$ 0,85 no total, ensaio com as 26 perguntas e `--max-cost-usd 0.70` (≈ 244 chamadas; ≈ 299 com o piloto) (D-E5b-9, achado 13) |
| D-E5b-2 | Em que perguntas medir? | M5b.1 | ~~as 58 reservadas (v0.1)~~ **Proposta v0.2**: listas fixas tiradas das 58 reservadas (achados 2 e 11), nenhuma usada para ajustar *prompt*. **Piloto (5):** `6071bd76` e `c4ea545c` (precisam do valor anterior), `41698283`, `2698e78f` e `b6019101` (valor atual). **Ensaio (26), sem repetir as do piloto:** as 10 restantes que precisam do valor anterior (`50635ada`, `e66b632c`, `0ddfec37`, `f685340e`, `dfde3500`, `9bbe84a2`, `10e09553`, `c6853660`, `0977f2af`, `89941a94`), as 4 de abstenção (`2698e78f_abs`, `2133c1b5_abs`, `0ddfec37_abs`, `f685340e_abs`) e as 12 primeiras de valor atual na ordem do arquivo (`45dc21b6`, `5a4f22c0`, `e493bb7c`, `618f13b2`, `72e3ee87`, `01493427`, `6a27ffc2`, `2133c1b5`, `18bc8abd`, `db467c8c`, `7a87bd0c`, `e61a7584`). Passadas por `--question-id` **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5b-3 | Contra o que a memória é comparada, e como o agente lê? | M5b.1 | **Proposta**: três condições com o mesmo modelo de leitor (Sonnet 5.5 `low`): `succession` (como na E5a e na E3, para continuidade), **`agent`** (lista de `head`s na 1.ª mensagem, `open_memory` e `open_event` com as descrições e `instructions` do servidor, até 6 turnos; mede a árvore como o produto a entrega, inclusive o valor anterior, achado 3) e **`flat_dated`** (a alternativa simples forte, M3 do PRD mãe). A `flat` sem datas sai: medida duas vezes (11 e 12 `current` contra 16 e 17) **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5b-4 | Como julgar? | M5b.1 | **Proposta**: uma chamada Haiku 5.5 `low` por pergunta, três respostas em ordem sorteada; classes `correct`, `other_version`, `wrong`, `abstained` contra a **resposta esperada**; resposta que aponta conflito e conclui é rotulada pelo valor concluído; `asks_for` (`current`/`previous`); sem diagnóstico da `surface` (achado 9). Juiz Sonnet 5.5 no ensaio se a concordância do piloto ficar abaixo de 14 de 15 (+≈ US$ 0,10 nas 26; ainda dentro de D-E5b-1) **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5b-5 (D22) | Qual a meta numérica do O1? | M5b.1 | **Proposta**, fixada antes do ensaio (princípio 2), nas 22 respondíveis do ensaio: **(a)** `agent` com `other_version` em **no máximo 1** das 12 perguntas de valor atual (*v0.2*; era 2); **(b)** `agent` com **pelo menos tantos `correct`** quanto `flat_dated` no total das respondíveis. Informativo, sem meta: `succession` × `agent` nas perguntas de valor anterior e *tokens* de entrada por resposta (`agent` × `flat_dated`) **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). **Resultado (14/12/2026):** (a) atingida (1 `other_version` em 12); (b) não atingida (`agent` 19 × `flat_dated` 22); desvio aceito pelo responsável na aprovação da M5b.4 (achados 20 e 21). |
| D-E5b-6 (D17) | Filtrar a lista de `title`s? | M5b.4 | **Proposta**: **não**. O *oracle* não passa de ≈ 20 `head`s por pergunta e o limite medido é ≈ 1.600 (achado 10); sem o `_s` (D-E5b-8) não há base maior a medir. Fica como risco aberto no PRD mãe (R3), com o número de `head`s por `event` do ensaio para extrapolar **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). **Fechada em 14/12/2026** (aprovação da M5b.4): sem filtro; limite aproximado de 120 a 220 `event`s por banco (achado 24); reabrir quando uma base real se aproximar dele. |
| D-E5b-7 (D25) | As `isolated` (e as `merged`) precisam de ferramenta? | M5b.4 | **Proposta**: **não**, mantido (D-E4-4); nos dados do LongMemEval, `branch` e `late_event` quase não aparecem (PRD da E3, n.ºs 7 e 17: 0 nas 20 perguntas). Reabrir só se o ensaio mostrar resposta errada por `memory` fora de alcance **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). **Fechada em 14/12/2026** (aprovação da M5b.4): sem ferramenta para `isolated` e `merged` (0 `isolated`, 0 `ReadError`, achado 24). |
| D-E5b-8 | Medir com distratores (`longmemeval_s`) ou MemoryAgentBench? | M5b.1 | **Proposta**: **não**. O `_s` inteiro custa ≈ US$ 0,47 por pergunta (achado 6); o MemoryAgentBench não foi indicado pela E5a. Risco de efeito teto aceito e registrado. Alternativa: 5 reservadas com 4 sessões distratoras do `_s` (achado 7), condições `agent` e `flat_dated`, ≈ US$ 0,30 a mais no orçamento **Decidido em 14/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5b-9 | Como caber em US$ 0,80 e 300 chamadas depois do piloto (achado 13)? | M5b.1 | **Proposta**: tirar do ensaio as 2 últimas perguntas de valor atual da lista (`7a87bd0c`, `e61a7584`), pela regra da M5b.1.4: **24 perguntas** (10 de valor atual, 10 de valor anterior, 4 de abstenção), ≈ 226 chamadas e ≈ US$ 0,62, `--max-cost-usd 0.63`; total da E5b ≈ 281 chamadas e ≈ US$ 0,77. Meta (a) de D-E5b-5 passa a “no máximo 1 das **10** de valor atual”. Alternativa: manter as 26 e subir o orçamento para US$ 0,85 (≈ 299 chamadas). Proposta **recusada pelo responsável em 14/12/2026**: vale a alternativa — 26 perguntas, US$ 0,85; meta (a) de D-E5b-5 continua “no máximo 1 das 12” |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Efeito teto: sem distratores, `flat_dated` acerta quase tudo e a meta (b) vira empate (achado 6, D-E5b-8) | A meta (b) é “pelo menos tantos”; o relatório traz *tokens* por resposta, a outra vantagem do desenho (O3); a alternativa com distratores fica registrada |
| O agente usa as ferramentas mal (não abre `previous`, gira em círculos) | Piloto mede turnos e ferramentas (M5b.1); teto de 6 turnos com `turn_limit` contado à parte; causa de cada erro conferida à mão (M5b.4.2) |
| O juiz novo erra a classe ou o tipo da pergunta | Concordância conferida no piloto; troca para o Sonnet 5.5 abaixo de 14 de 15 (D-E5b-4); todos os não `correct` conferidos à mão no ensaio |
| Custo acima do estimado (R2) | Piloto pago antes do ensaio; teto por comando e retomada (D-E5a-9) |
| A `consolidation` erra nas perguntas novas (R1) | Erros registrados com a causa (M5b.4.2); a E5b não corrige a memória (princípio 1) |
| Amostra pequena (22 respondíveis: 12 de valor atual, 10 de valor anterior; *v0.2*) | Números absolutos ao lado das taxas; metas em contagem; o resultado responde à direção do efeito e ao valor anterior, não a uma taxa fina |
