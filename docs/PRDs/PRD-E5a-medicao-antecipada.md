# PRD E5a — Medição antecipada

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E5a** (§13.1), objetivos O1 e O5 (§2, medição inicial), RF-11 (só `supersede` e `new root`), RF-15, RNF-02, RNF-03, riscos R1, R2 e R7, decisões D5, D10, D18, D19, D22 |
| Pré-requisitos | E0 ([PRD-E0-fundacao.md](PRD-E0-fundacao.md)), E1 ([PRD-E1-armazenamento.md](PRD-E1-armazenamento.md)) e E2 ([PRD-E2-ingestion.md](PRD-E2-ingestion.md)) concluídas (tags `e0-fundacao`, `e1-armazenamento`, `e2-ingestion`) |
| Branch | `e5a/medicao-antecipada`, criada a partir de `feat/memoria-llm` (tag `e5a-medicao-antecipada` no commit de merge) |
| Status | **E5a concluída** (13/12/2026): M5a.4 aprovada e Definition of Done assinada pelo responsável (“seguir para a E3, DoD assinada, pode fazer merge e tag”); merge `6f83bc5` em `feat/memoria-llm` e tag `e5a-medicao-antecipada`. Antes: M5a.4 aprovada e Definition of Done assinada (13/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E5a: **“A sucessão bate a memória plana num teste pequeno?”**

A E2 deixou o `ingest`: um `event` vira `head`s `pending` com `excerpts` literais. Antes de
construir a `consolidation` completa (E3), esta etapa testa a hipótese central do projeto (O1):
entregar ao leitor só a `memory` vigente reduz as respostas obsoletas em relação a uma memória
plana, que guarda tudo e não liga nada. Ao fim deste PRD:

```
llm-memory eval longmemeval_oracle.json --out <pasta fora do repositório> --max-cost-usd 0.8
# 20 questions: succession 15 current / 1 obsolete; flat 12 / 4; cost US$ 0.41
```

(números ilustrativos), que, para cada uma das 20 perguntas *knowledge update* do LongMemEval
escolhidas em D-E5a-3, com 6 chamadas ao LLM por pergunta:

1. **ingere** as duas sessões da pergunta, em ordem de data, com o `ingest` da E2 (cada sessão é
   um `event` só com as falas do usuário, D-E5a-4), num `memory.db` próprio da pergunta
   (2 chamadas, Haiku);
2. **consolida** de forma mínima e descartável: depois do 2.º `event`, um único *prompt* decide,
   para cada `memory` nova, se ela torna obsoleto um `head` do 1.º `event` (`supersede`) ou não
   (`new root`) (D-E5a-8) (1 chamada, Sonnet);
3. **responde** à pergunta em duas condições com o mesmo leitor: sucessão (só os `head`s) e plana
   (todas as `memory`) (D-E5a-5) (2 chamadas, Sonnet);
4. **julga** as duas respostas e a `surface` numa única chamada: cada resposta como `current`,
   `obsolete`, `wrong` ou `abstained` (D-E5a-7) (1 chamada, Haiku);
5. **registra** por pergunta e no total: classes, `supersede`s feitos, *tokens* e custo (O5,
   medição inicial), com retomada e teto de custo (D-E5a-9).

A E5a **não** implementa `merge`, `branch`, `late event`, a consolidação periódica nem a
consolidação na `ingestion` (RF-07): isso é E3. Não usa as outras 58 perguntas *knowledge
update*, o LongMemEval com distratores (`longmemeval_s`), a memória plana com datas nem o
MemoryAgentBench, e não fixa a meta do O1 (D22): isso é E5b.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 13/12/2026 | Consequência para este PRD |
|---|---|---|
| `ingestion` | E2 concluída: `ingest(store, client, text, …)` com Haiku 5.5, `effort` `low`, ≈ US$ 0,00017 por `event` de teste | Reutilizada sem mudança para gravar cada sessão como `event` |
| Armazenamento | `exit_surface(leaving, kind="superseded", successor=…, linked_by=…)` numa transação; `heads_list`, `triggers_of`, `get_memory` | Basta para `supersede`; nenhuma mudança de esquema (achado 7) |
| `consolidation/` | Pacote vazio, reservado à E3 | A consolidação mínima **não** entra nele (D-E5a-2) |
| Cliente LLM | `AnthropicClient(model)` com `effort` `low` fixo e saída só por JSON Schema | Ganha `effort` configurável, padrão `low` (achado 8, D-E5a-6) |
| CLI | `check` e `ingest` reais; `consolidate` e `serve` esqueletos | Entra o comando `eval` (D-E5a-2) |
| Testes | 523 testes, cobertura 100% (meta 90%); marcador `slow` | Testes da E5a com `FakeClient` e rede bloqueada (RNF-02) |
| Credencial | `.env` na raiz, lido pelo `ingest` (D-E2-3, variante) | O `eval` usa o mesmo caminho; nunca a imprime nem a grava (RNF-03) |

### 2.2 Medições sem custo (13/12/2026)

Scripts descartáveis em `<rascunho>/e5a/scripts/` (`medir_lme.py`); arquivo baixado em
`<rascunho>/e5a/dados/`, fora do repositório; nenhuma chamada à API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Conjunto disponível e livre** | `xiaowu0162/longmemeval-cleaned` no Hugging Face, licença MIT, sem cadastro; o `xiaowu0162/longmemeval` original está marcado como obsoleto (sessões ruidosas removidas na versão *cleaned*). `longmemeval_oracle.json`: 15.388.478 bytes, SHA-256 `821a2034…38620c`; `longmemeval_s_cleaned.json`: 277.383.467 bytes | Usar a versão *cleaned*; o arquivo fica fora do repositório e o SHA-256 é conferido e gravado no relatório (D-E5a-3) |
| 2 | **78 perguntas *knowledge update*** | 500 perguntas no total: `temporal-reasoning` 133, `multi-session` 133, `knowledge-update` 78, `single-session-user` 70, `single-session-assistant` 56, `single-session-preference` 30; das 78, 6 são de abstenção (`question_id` terminado em `_abs`) | O conjunto da E5a são as 78, com as 6 de abstenção relatadas à parte (D-E5a-3). *v0.2:* 20 delas (achado 12) |
| 3 | **Cada pergunta tem duas sessões** | No *oracle*, toda pergunta *knowledge update* tem exatamente 2 sessões (a do valor antigo e a do novo), datas já em ordem (0 fora de ordem), 20 a 24 turnos por pergunta; 156 sessões, 144 turnos marcados `has_answer`; 14 sessões sem turno `has_answer` (as das abstenções) | A consolidação mínima roda de fato só no 2.º `event` de cada pergunta: ≈ 78 chamadas de `consolidation` no total (*v0.2:* 20, achado 12) |
| 4 | **Tamanho cabe no `ingest`** | Sessão inteira: 5.407 a 23.055 caracteres (mediana 13.710); só os turnos do usuário: 804 a 3.514 (mediana 1.365); total 2.157.456 caracteres (≈ 540 mil *tokens*) | Abaixo do limite de 200.000 caracteres por `event` (D-E2-9); os turnos do assistente são ≈ 90% do texto, por isso D-E5a-4 é medida na M5a.1 |
| 5 | **Padrão da pergunta** | Ex.: “What was my personal best time in the charity 5K run?”; 1.ª sessão: “personal best … 27:12”; 2.ª: “beat my personal best time of 25:50”; resposta esperada: 25:50 | O juiz precisa distinguir o valor vigente do obsoleto: recebe os turnos `has_answer` das duas sessões (D-E5a-7) |
| 6 | **Sem distratores no *oracle*** | Só as sessões com evidência; a versão `_s` tem ≈ 50 sessões por pergunta | Risco de efeito teto na memória plana (as duas versões do fato são quase tudo o que há); a E5a mede a direção do efeito, a E5b mede com distratores (risco no §10) |
| 7 | **`supersede` já existe no armazenamento** | `exit_surface(kind="superseded")`: uma transação; o sucessor passa a ter `previous` e fica `consolidated = 1`; recusa sucessor que já tem `previous` (D5); **não** confere `siblings` (RF-15); não há primitivo para marcar um `new root` como consolidado sem sair da `surface` | A consolidação mínima confere `siblings` e “no máximo um `supersede` por `memory`” antes de chamar o armazenamento (D-E5a-8); `new root` fica `consolidated = 0`, o que não afeta a medição |
| 8 | **Cliente LLM com `effort` fixo** | `llm.py`: `EFFORT = "low"` e `MAX_TOKENS = 16000` constantes; `complete_json` exige JSON Schema; `stop_reason` diferente de `end_turn` (inclusive `refusal`) vira `LLMError` | `effort` vira parâmetro do construtor (padrão `low`, a E2 não muda); respostas do leitor e do juiz vêm por JSON Schema (`{"answer": …}`) |
| 9 | **Preços** | Sonnet 5.5: US$ 2,00 por milhão de *tokens* de entrada e US$ 10,00 de saída (`effort` padrão `high`); Haiku 5.5: US$ 0,10 e US$ 0,50 (até 100 mil *tokens* de entrada) | Tabela de preços no código do relatório, citando a data; custo calculado pelos *tokens* devolvidos pela API |
| 10 | **Custo estimado do ensaio completo** | Extração (Haiku): 156 sessões ≈ 540 mil *tokens* de entrada + ≈ 150 mil de saída ≈ US$ 0,13; `consolidation` (Sonnet): 78 × (≈ 4 mil + ≈ 1 mil) ≈ US$ 1,40; respostas (Sonnet): 3 × 78 × (≈ 2 mil + ≈ 200) ≈ US$ 1,40; juiz e diagnóstico (Haiku): 312 × ≈ 1,5 mil ≈ US$ 0,06 | ≈ US$ 3,00 para as 78 perguntas. ***v0.2:*** *reduzido a pedido do responsável (achados 11 e 12)* |

**Revisão v0.2 (13/12/2026)**, a pedido do responsável (“reduza quantidade de teste, quantidade de
perguntas e chamadas. 78 chamadas e 156 sessões é excessivo”); script descartável
`medir_subconjunto.py`, sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 11 | **A evidência está toda nas falas do usuário** | Os 144 turnos `has_answer` das 78 perguntas são do papel `user` (0 do `assistant`) | O `event` leva só as falas do usuário, sem perder o fato antigo nem o novo; o texto cai ≈ 90% (achado 4) (D-E5a-4) |
| 12 | **Subconjunto de 20 perguntas** | As 18 primeiras sem abstenção e as 2 primeiras de abstenção, na ordem do arquivo: 40 sessões, falas do usuário com 804 a 3.514 caracteres (mediana 1.410; 60.939 no total, ≈ 15 mil *tokens*) | Por pergunta: 2 extrações (Haiku), 1 `consolidation` (Sonnet), 2 respostas (Sonnet), 1 juiz (Haiku) = 6 chamadas; 120 no ensaio. Estimativa: extração ≈ US$ 0,01, `consolidation` 20 × (≈ 2 mil + ≈ 800) ≈ US$ 0,24, respostas 40 × (≈ 1 mil + ≈ 200) ≈ US$ 0,16, juiz ≈ US$ 0,01: **≈ US$ 0,42**; piloto de 5 perguntas ≈ US$ 0,11 (D-E5a-1) |

### 2.3 Medições da M5a.1 (13/12/2026)

Scripts descartáveis em `<rascunho>/e5a/scripts/` (`piloto.py`, `depurar_cons.py`); 5 primeiras perguntas do subconjunto (achado 12); credencial lida do `.env` pelo script, nunca exibida. Gasto: US$ 0,0097 (1.ª pergunta, validação) + US$ 0,0575 (5 perguntas, 1.ª rodada) + US$ 0,0255 (depuração da `consolidation`) + US$ 0,0515 (5 perguntas, rodada final) = **US$ 0,1442** (teto US$ 0,20).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 13 | **Custo por pergunta** | Rodada final: 30 chamadas (6 por pergunta), US$ 0,0515 = extração 0,0049, `consolidation` 0,0213, respostas 0,0245, juiz 0,0008; ≈ US$ 0,0103 por pergunta | Ensaio de 20 perguntas ≈ US$ 0,21 (metade da estimativa do achado 12); saldo do orçamento US$ 0,856 (D-E5a-1) |
| 14 | **O Sonnet não devolve o `id` sem `enum`** | 1.ª rodada: 0 `supersede`s e 6 decisões ignoradas: o campo `memory` veio com o `title` (“The user got pre-approved for…”) ou com `"[17]"`; as escolhas em si estavam certas (5K, Rachel, Wells Fargo, yoga). Com `enum` dos `id`s válidos no JSON Schema de cada chamada: 0 ignoradas | §5.4: `memory` e `supersedes` são cadeias com `enum` montado por chamada (`id`s novos; candidatos + `""`); `_matches` do `llm.py` passa a conferir `enum` (M5a.2) |
| 15 | **Qualidade dos `supersede`s** | 9 na rodada final: 6 certos (5K, torneio “considering” → “preparing”, Rachel, Florida × Colorado → Fort Myers, Wells Fargo, yoga); 2 que seriam `merge` ou refinamento (mesmo `title` “dinner party”; falafel); 1 errado (hospedagem em Chicago superada por hospedagem em Fort Myers, viagens diferentes) | O fato da pergunta foi superado certo nas 4 perguntas em que muda de valor; a pergunta de contagem (restaurantes coreanos) não teve `supersede` e foi respondida certo nas duas condições. O erro (R1) existe e é medido na M5a.4 conferindo todos os `supersede`s à mão |
| 16 | **Direção do efeito** | `succession`: 5 `current`; `flat`: 3 `current`, 1 `obsolete` (5K: dá 27:12), 1 `wrong` (Wells Fargo: lista US$ 350 mil e US$ 400 mil sem escolher) | Favorável à sucessão, em amostra pequena (risco do §10); o ensaio de 20 segue sem mudança de desenho |
| 17 | **Concordância do juiz** | 9 de 10 julgamentos conferidos pelo orquestrador; a divergência: resposta que lista o valor antigo e o novo sem escolher foi `wrong` nesta rodada e `abstained` na 1.ª | Critério da M5a.1 atendido (≥ 9 de 10); juiz continua Haiku 5.5 (D-E5a-6); regra refinada na §5.6 |
| 18 | **O diagnóstico da `surface` erra** | 4 de 5 certos; em `6a1eabeb` o juiz marcou `memories_have_obsolete = yes`, mas nenhum `head` nem `excerpt` da `surface` contém “27:12” (consulta ao `memory.db`) | O diagnóstico é indício, não métrica; a M5a.4.2 confere os `supersede`s à mão (já previsto) |

### 2.4 Medições da M5a.4 (13/12/2026)

Scripts descartáveis em `<rascunho>/e5a/m5a4/` (`analisar.py`, `credencial.py`, `docs_m5a4.py`); uma execução de `llm-memory eval` nas 20 perguntas (18 sem abstenção e 2 de abstenção, D-E5a-3) com `--max-cost-usd 0.80`: código de saída 0, 259 s (≈ 4 min 19 s), 20 de 20 `result.json`, 0 decisões ignoradas; conjunto com SHA-256 `821a2034…8620c` (o de sempre); credencial lida do `.env` pelo `eval`, nunca exibida. Gasto do ensaio: **US$ 0,2117** (US$ 0,0106 por pergunta); gasto total da E5a: US$ 0,1442 (piloto) + US$ 0,2117 = **US$ 0,3559** de US$ 1,00 (saldo US$ 0,6441). Resultados por condição na tabela do `stdout`; análise de `result.json` e `memory.db` somente leitura.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 19 | **Resultado por condição (juiz)** | 18 sem abstenção: `succession` 16 `current`, 1 `obsolete`, 0 `wrong`, 1 `abstained`; `flat` 11 `current`, 0 `obsolete`, 7 `wrong`, 0 `abstained`. 2 de abstenção: as duas condições `abstained` nas duas | Diferença de 5 perguntas a favor da `succession` em `current`; em `obsolete` a conta do juiz é 1 × 0 (contra a `succession`), mas o único caso é erro do juiz (achado 20) |
| 20 | **Conferência dos rótulos do juiz** | Li as 40 respostas (36 + 4 de abstenção) com pergunta, resposta esperada e evidência: 36 concordam e 4 divergem. (a) `07741c44` (“onde guardo *inicialmente* os tênis?”, esperado “debaixo da cama”): a `succession` respondeu “debaixo da cama”, igual ao esperado, e o juiz marcou `obsolete`; certo é `current` (o conjunto pergunta pelo valor antigo). (b) `031748ae`: a `succession` deu só o valor atual (5) e disse não saber o inicial; o juiz marcou `abstained`, mas a resposta dá um valor; certo é parcial (`wrong` pela regra da §5.6). (c) `ce6d2d27` e (d) `08e075c7`, `flat`: dizem “há conflito” e concluem “sexta-feira” e “9 meses” (o valor certo); o juiz marcou `wrong`, mas elas escolhem. Em `945e3d21` e `f9e8c073` (`flat`) a resposta declara o conflito e inclina para o valor certo: limítrofes, mantive `wrong`. Nas 4 respostas de abstenção, 4 de 4 concordam | A regra da §5.6 (“lista os dois sem escolher é `wrong`”) deixa a classe limítrofe. Conferido à mão: `succession` 17 `current`, 0 `obsolete`, 0 `abstained`, 1 `wrong`; `flat` 13 a 15 `current`, 3 a 5 `wrong`. A ordem entre as condições não muda; a diferença cai de 5 para 2 a 4 perguntas |
| 21 | **Evidência das 2 perguntas de abstenção** | Chegou **vazia** ao juiz nas duas (`6aeb4375_abs`, `031748ae_abs`): o conjunto não marca `has_answer` nelas. O juiz decidiu só pela resposta esperada (“a informação não basta”) e pelos `title`s | Sem erro: as 4 respostas “não sei” foram `abstained` e certas. A nota *M5a.3* da evidência vazia está confirmada; nenhuma correção |
| 22 | **`supersede`s conferidos à mão (todos os 28)** | **20 certos**, **5 `merge`** (mesmo `title`: `830ce83f` viagem com amigos; `71315a70` série de esculturas; `07741c44` doação de sapatos; `031748ae` “Senior Software Engineer”; `6aeb4375_abs` jantar), **2 refinamentos inofensivos** (`184da446` “lendo o livro” → “lendo e na página 220”; `6aeb4375_abs` falafel “considerando” → “vai servir”) e **1 errado** (`71315a70`: “trabalha numa escultura de oceano abstrata em casa” → “passou 10 a 12 horas na escultura”; perde “em casa”, sem efeito em pergunta alguma). O fato perguntado foi superado nas 16 perguntas em que o valor muda (as outras 2 sem abstenção são a contagem dos restaurantes e `07741c44`, sem `supersede` do fato); `08e075c7` (“6 meses” → “tem um Fitbit”, valor só no `excerpt`) e `89941a93` (“três bicicletas” → “comprou uma híbrida”) trocam o valor sem repeti-lo no `title` novo | Taxa de erro do `supersede`: 1 de 28 (4%) e de baixo impacto, contra 1 de 9 no piloto (achado 15); nenhum erro do tipo “viagem diferente” (R1) apareceu. |
| 23 | **Causa de cada erro** | `succession`: o `obsolete` (`07741c44`) é erro do juiz, não do sistema; o `abstained` (`031748ae`) vem da consolidação **correta** (superou “4 engenheiros” por “5”) numa pergunta que pede também o valor inicial: a `succession` descarta o histórico por desenho, o `flat` o mantém. `flat` (7 `wrong`, 3 a 5 depois da conferência): todos do **leitor** diante dos dois valores sem data no contexto (3 sem escolher: `6a1eabeb`, `852ce960`, `0f05491a`; 4 escolhendo ou inclinando). Nenhuma resposta da `succession` errou por valor antigo na `surface` ou por valor novo não extraído | O ganho da sucessão vem de o leitor não ver o valor antigo; o custo é não responder perguntas sobre o passado (1 de 18 aqui; o conjunto de *knowledge update* cobre pouco isso) |
| 24 | **Diagnóstico da `surface`** | Juiz: `surface_has_obsolete` em 12 de 20 e `surface_has_current` em 17 de 20. Conferido nos 12 `title`s dos `head`s: em 8 não há valor antigo (`6a1eabeb`, `852ce960`, `945e3d21`, `ce6d2d27`, `a1eacc2a`, `184da446`, `4d6b87c8`, `0f05491a`); em 4 há resto do valor antigo, nenhum com efeito na resposta: `830ce83f` (“visitar Rachel em Chicago”), `9ea5eabc` (3 `head`s sobre a viagem ao Havaí), `07741c44` (a resposta esperada é o valor “antigo”), `031748ae_abs` (pergunta de abstenção). Em `08e075c7` o juiz deu `current` = não, mas o `title` 9 diz “tem um Fitbit” e o `excerpt`, “9 meses” | O diagnóstico exagera (12 do juiz, 4 conferidos, 3 nas 18 respondíveis) e erra nos dois sentidos, como no achado 18: é indício, não métrica; a decisão se apoia nas respostas |
| 25 | **Custo por `event` e por `consolidation`** | 40 `event`s e 20 chamadas de `consolidation` (o 1.º `event` de cada pergunta não chama o LLM; *corrigido pelo orquestrador: o texto entregue dizia 40*). Por estágio (US$): extração 0,0179, `consolidation` 0,0860, respostas 0,1045, juiz 0,0033; total 0,2117. Por `event` (extração): **US$ 0,00045**; por chamada de `consolidation`: **US$ 0,0043**; por pergunta: US$ 0,0106 (piloto: 0,0103) | O5, medição inicial: a `consolidation` custa 9,6 vezes a extração por `event` (Sonnet × Haiku e *prompt* maior). Estimativa do achado 13 (US$ 0,21) confirmada |
| 26 | **Guia de D-E5a-7 aplicado (sem decidir)** | Seguir: `succession` com mais `current` (16 × 11; à mão 17 × 13 a 15) e com **menos `obsolete`**? 1 × 0 pelo juiz, 0 × 0 à mão. Ajustar: diferença de até 1 pergunta? não (5; à mão 2 a 4); `surface_has_obsolete` em mais de 2 perguntas? sim pelo juiz (12), 3 a 4 conferidas (achado 24), nenhuma com resposta errada. Parar: `succession` com menos `current` que `flat`? não | O guia, lido à letra, aponta **seguir** pela métrica de respostas (mais `current`) e **ajustar** pelo diagnóstico da `surface` (mais de 2 perguntas); não aponta **parar**. O `obsolete` de 1 × 0 vem do erro do juiz. A leitura é do responsável |
| 27 | **Verificações da M5a.4.3** | Suíte inteira com os `slow`: 3.13, 712 passaram em 49,7 s; 3.12, 712 passaram em 88,5 s; cobertura total 100% nas duas. `llm-memory check` nos 20 `memory.db`: 20 com código 0 (“no problems found”). Busca do valor da credencial (lido do `.env` no script, só contagens): `src/` 0, `tests/` 0, `docs/` 0, `WORKLOG.md` 0, pasta de saída (41 arquivos, com os 20 `memory.db`) 0, `git log --all -p` (2,4 MB) 0 | Critérios de credencial e de integridade dos bancos atendidos; nenhum dado do conjunto nem saída do ensaio no repositório |

## 3. Escopo

**Dentro**
- Leitura do `longmemeval_oracle.json` (*cleaned*), conferência do SHA-256, seleção das 20
  perguntas de D-E5a-3, conversão das falas do usuário de cada sessão em texto de `event`
  (D-E5a-3, D-E5a-4).
- Consolidação mínima descartável: `supersede` e `new root`, um *prompt* por `event` (D-E5a-8).
- Leitor nas duas condições (D-E5a-5) e juiz com diagnóstico da `surface` numa chamada (D-E5a-7).
- Execução por pergunta, com retomada, teto de custo e relatório (D-E5a-9); comando `eval` na CLI.
- `effort` configurável no `AnthropicClient` (D-E5a-6).
- Piloto em 5 perguntas (M5a.1) e ensaio real nas 20 (M5a.4) dentro do orçamento (D-E5a-1 (D19)).

**Fora**
- `merge`, `branch`, `late event`, consolidação na `ingestion` e periódica, registro das decisões
  (RF-07 a RF-15, RNF-06): E3. A consolidação mínima não é a base da E3 (D-E5a-2).
- `longmemeval_s` (com distratores), MemoryAgentBench e a meta do O1 (D22): E5b.
- Ferramentas de leitura e MCP (`list_heads`, `open_memory`): E4. O leitor da E5a recebe a lista
  pronta no *prompt*.
- Baixar o conjunto pelo código: o responsável baixa o arquivo; o comando recebe o caminho.
- Lote de chamadas (Message Batches): o custo estimado não pede (achado 10).

## 4. Princípios

1. **Mesma informação, só a organização muda.** As duas condições usam o mesmo leitor, o mesmo
   *prompt* e as mesmas `memory` extraídas da mesma ingestão; a sucessão só tira da lista o que foi
   superado (D-E5a-5).
2. **A consolidação mínima é descartável.** Fica em `evaluation/`, não em `consolidation/`; a E3 a
   apaga ou a substitui (D-E5a-2).
3. **Nenhuma chamada real em teste.** Toda a suíte usa `FakeClient` e rede bloqueada (RNF-02);
   custo real só no piloto e no ensaio, dentro do orçamento (D-E5a-1).
4. **O custo tem teto.** O comando para antes de começar uma pergunta nova quando o gasto
   acumulado passa do teto, e retoma sem refazer o que terminou (D-E5a-9).
5. **Os dados não entram no repositório.** Conjunto, `memory.db` das perguntas e relatórios ficam
   numa pasta de saída fora do repositório; a credencial nunca aparece em nenhum deles (RNF-03).
6. **O número decide, o responsável escolhe.** O relatório traz os números; seguir, ajustar ou
   parar é decisão do responsável (critério de saída da E5a).

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── llm.py                          + effort no AnthropicClient (padrão "low")
├── evaluation/
│   ├── dataset.py                  load_knowledge_update(path) -> Questions, SHA-256, session_text
│   ├── minimal_consolidation.py    consolidate_event(store, client, event_id) — DESCARTÁVEL (D-E5a-2)
│   ├── answer.py                   contexto das duas condições, answer(client, question, context)
│   ├── judge.py                    judge(...) -> rótulo das duas respostas + diagnóstico, 1 chamada
│   ├── pricing.py                  tabela de preços (achado 9), custo por chamada
│   └── run.py                      run_eval(...): por pergunta, retomada, teto, relatório
└── cli.py                          + eval
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios
(`tests/evaluation/`).

### 5.2 Configuração

| Variável | Obrigatória | Padrão | Regra |
|---|---|---|---|
| `LLM_MEMORY_EXTRACTION_MODEL` | não | `claude-haiku-5-5` | Como na E2 |
| `LLM_MEMORY_CONSOLIDATION_MODEL` | não | `claude-sonnet-5-5` (D18) | Mesma validação do modelo de extração |
| `ANTHROPIC_API_KEY` | para `eval` | — | Como no `ingest` (D-E2-3, variante) |

Modelo do leitor e do juiz: opções do comando `eval` (`--answer-model`, padrão
`claude-sonnet-5-5`; `--judge-model`, padrão `claude-haiku-5-5`), não variáveis de ambiente, porque
só existem na avaliação. `LLM_MEMORY_HOME` não é usada pelo `eval`: cada pergunta tem seu
`memory.db` dentro de `--out`.

### 5.3 Conjunto (`evaluation/dataset.py`) — D-E5a-3, D-E5a-4

- `load_knowledge_update(path)`: lê o JSON, calcula o SHA-256 do arquivo, filtra
  `question_type == "knowledge-update"` e seleciona, na ordem do arquivo, as 18 primeiras sem
  abstenção e as 2 primeiras de abstenção (D-E5a-3, achado 12); recusa arquivo sem as chaves esperadas (`question_id`,
  `question`, `answer`, `question_date`, `haystack_dates`, `haystack_sessions`,
  `haystack_session_ids`) com erro claro, sem citar conteúdo.
- Ordem dos `event`s: a de `haystack_dates` (já ordenada no arquivo, achado 3; o código ordena de
  qualquer forma, estável).
- Texto do `event` (D-E5a-4): só os turnos `user`, na ordem, separados por linha em branco
  (achado 11); `occurred_at` = data da sessão convertida para ISO 8601
  (metadado, D10); `source` = `longmemeval:<haystack_session_id>`.
- Evidência para o juiz: os turnos com `has_answer`, em ordem, marcados com a sessão (antiga ou
  nova). Nunca entram no contexto do leitor.
- *M5a.2:* `load_knowledge_update(path, *, answerable=18, abstention=2)` devolve `Dataset(sha256, questions)`; as
  perguntas vêm primeiro as sem abstenção e depois as de abstenção, cada grupo na ordem do arquivo; os dois
  parâmetros são constantes nomeadas que só os testes mudam (a CLI não os expõe). Arquivo com menos perguntas do
  que o pedido é recusado, com as contagens. O erro é `DatasetError(ValueError)`, sem conteúdo do arquivo. A
  evidência marca `older` o 1.º `event` na ordem das datas e `newer` os demais.

### 5.4 Consolidação mínima (`evaluation/minimal_consolidation.py`) — RF-11 (parcial), RF-15, D-E5a-8

Descartável (D-E5a-2). Depois de cada `ingest`:

1. Candidatos: os `head`s atuais que **não** têm `trigger` do `event` recém-ingerido (exclui as
   `siblings`, RF-15). Sem candidatos (1.º `event`): nenhuma chamada; todas as `memory` novas são
   `new root`.
2. Uma chamada ao modelo de `consolidation` (Sonnet 5.5, `effort` `low`, D-E5a-6) com as `memory`
   novas e os candidatos (`id`, `title`, `excerpts`), pedindo, por `memory` nova,
   `{"memory": <id>, "supersedes": <id do head> | null}`. *Prompt* inicial (ajustado na M5a.1):

```text
You maintain a long-term memory. Each memory is a short English sentence with the excerpts that justify it.
Below are NEW memories, just extracted from one event, and EXISTING memories from earlier events.
For each new memory, decide whether it makes exactly one existing memory obsolete: the new memory gives the current value of the same fact (a changed number, place, status, preference or plan), so the existing one is no longer true.
Answer null when the new memory adds a different fact, refines without contradicting, or you are unsure.
Never pick an existing memory that is merely on the same topic.
```

*M5a.1 (achado 14):* `supersedes` vazio (`""`) quer dizer `null`; o *schema* de cada chamada restringe `memory` aos `id`s novos e `supersedes` aos candidatos e `""` (`enum`), e a mensagem termina com “Return one decision per new memory, using the numbers in brackets as ids.”; cada `memory` aparece como `[id] title` seguido de `excerpts: a | b`.

3. Aplicação, em ordem: `id` desconhecido, `head` que é `sibling`, `head` já escolhido por outra
   `memory` nova, ou `memory` nova repetida → a decisão é ignorada e contada (`ignored`); as
   válidas viram `exit_surface(head, kind="superseded", successor=nova, linked_by="ingestion")`,
   uma transação cada.
4. Devolve `ConsolidationResult(supersedes=[(antigo, novo)], new_roots, ignored, calls,
   input_tokens, output_tokens)`.

*M5a.2:* o código usa o texto do *prompt* medido no piloto (`piloto.py`, `CONS_SYS`), que pede “the id of that existing
memory, or an empty string” no lugar de “null” (a regra de `""` do achado 14). “`memory` nova repetida” é a que
já superou um `head` (D5); uma decisão `""` não conta como repetição. `new_roots` são as `memory` novas que não
superaram nada, inclusive as sem decisão ou com decisão ignorada. `supersedes` e `new_roots` são tuplas. `event` sem
nenhum `head` é `ValueError` (o `ingest` sempre deixa ao menos um). Erro de armazenamento ou do LLM sobe, sem
*fallback*.

### 5.5 Leitor (`evaluation/answer.py`) — D-E5a-5

Contexto por condição, sempre com `title` e `excerpts` de cada `memory`:

| Condição | `memory` no contexto | Ordem | Data |
|---|---|---|---|
| `succession` | Só os `head`s (`heads_list`) | `id` crescente | Não (D10) |
| `flat` | Todas (`head`s e `memories` `superseded`) | `id` crescente (ordem de ingestão) | Não |

Mesmo *prompt* de sistema nas duas: responder à pergunta com base só nas memórias, de forma curta;
dizer que não sabe quando a informação não está lá. A data da pergunta (`question_date`) vai na
mensagem nas duas condições. Saída por JSON Schema `{"answer": string}`; modelo do leitor
(D-E5a-6).

*M5a.3:* `build_context(store, condition, superseded_ids)` reaproveita o formato `[id] title` + `excerpts` da consolidação
mínima. O `Store` não lista as `memories` superadas; `flat` recebe os `id`s antigos dos `supersedes` da consolidação e lê
cada um com `get_memory` (`id` que não é `memory` superada é `ValueError`).

### 5.6 Juiz e diagnóstico (`evaluation/judge.py`) — D-E5a-7

Uma única chamada por pergunta (Haiku 5.5, `effort` `low`) faz o julgamento e o diagnóstico
(D-E5a-7):

- Juiz: recebe a pergunta, a resposta esperada, a evidência (§5.3) e as duas respostas do leitor,
  sem dizer de qual condição cada uma veio (rótulos `A` e `B` em ordem sorteada com semente fixa
  por pergunta); devolve, para cada uma, `"current" | "obsolete" | "wrong" | "abstained"`.
  `current`: dá o valor vigente (mencionar também o antigo, como histórico, ainda é `current`, como
  no juiz do LongMemEval para *knowledge update*); `obsolete`: dá o valor antigo como vigente;
  `abstained`: diz que não sabe. Nas 2 perguntas de abstenção, `abstained` é o acerto.
  *M5a.1 (achado 17):* `abstained` só quando a resposta não dá nenhum valor; a que lista o valor antigo e o novo sem escolher é `wrong`.
- Diagnóstico, na mesma chamada: com os `title`s dos `head`s,
  `{"surface_has_obsolete": bool, "surface_has_current": bool}`, para separar erro da consolidação
  de erro do leitor. *M5a.1 (achado 18):* indício, não métrica (errou 1 de 5 no piloto).

*M5a.3:* o *schema* usa `label_a`, `label_b`, `surface_has_obsolete` e `surface_has_current` (`"yes"`/`"no"`, convertidos a
`bool`); a evidência vai como `(older session) …` e `(newer session) …`, e os `title`s dos `head`s por `id`. Nas perguntas
de abstenção o *prompt* diz que “não sei” é `abstained` (o acerto) e que dar um valor é `wrong`, como a lista acima; o
*prompt* do piloto dizia `current` para esse caso, que o piloto não exercitou (só perguntas com resposta).

### 5.7 Execução e relatório (`evaluation/run.py`, `pricing.py`) — D-E5a-9, O5

- `--out` recebe uma pasta fora do repositório (o comando recusa uma pasta dentro do clone, que é
  achado pelo `pyproject.toml`, como em `config.load`); cada pergunta tem
  `<out>/<question_id>/memory.db` e `<out>/<question_id>/result.json`.
- Retomada: pergunta com `result.json` completo é pulada; pergunta sem ele é refeita do zero (a
  pasta dela é apagada antes).
- Teto: `--max-cost-usd` (obrigatório); antes de começar cada pergunta, se o custo acumulado
  (relatórios existentes + atual) passar do teto, para com código 5 e mensagem com o gasto.
- `result.json`: `question_id`, `is_abstention`, `event_ids`, `memory_ids`, `supersedes`,
  `ignored`, por condição `answer` e `label`, diagnóstico, e por estágio (`extraction`,
  `consolidation`, `answer`, `judge`) chamadas, *tokens* e custo.
- `summary.json` e uma tabela em `stdout`: por condição, contagens de cada `label` (abstenções à
  parte), `supersede`s totais, diagnósticos, custo por estágio, custo por `event` e por
  `consolidation`, SHA-256 do conjunto, modelos e data.
- `--limit N` e `--question-id ID` (repetível) para o piloto e para depurar.
- Sem paralelismo: uma pergunta por vez (simples; 20 perguntas cabem em ≈ 15 min).

*M5a.3:* `memory_ids` é a lista de `id`s por `event`, alinhada a `event_ids`. O `result.json` é gravado por inteiro e por
último; ausente, ilegível, sem algum campo ou de outra pergunta, conta como incompleto e a pasta é refeita. O teto é
“acima”: acumulado igual ao teto não para; o custo de uma pergunta interrompida por erro não entra no acumulado (não há
`result.json`); ao parar no teto o `summary.json` não é gravado. Modelo sem preço na tabela e `question_id` que não é
nome simples de pasta são erros (código 1) antes de qualquer chamada. Custo por `event` = custo da extração ÷ `event`s;
por `consolidation` = custo ÷ chamadas (`null` se não houve nenhuma). Progresso: uma linha por pergunta em `stderr`.

### 5.8 CLI (`cli.py`)

```
llm-memory eval DATASET --out DIR --max-cost-usd X [--limit N] [--question-id ID ...]
                [--answer-model M] [--judge-model M]
```

Códigos: 0 concluído; 1 configuração, entrada inválida ou `LLMError`; 5 teto de custo atingido. O
2 continua para `consolidate` e `serve` (“not implemented (E3–E4)”). Saída em inglês (D-E0-7);
mensagens sem conteúdo de `event`, `title` ou resposta, só `id`s e contagens (princípio 5 da E2).

*M5a.3:* o `eval` não lê `LLM_MEMORY_HOME`: `main` o despacha antes de `config.load`, e os modelos vêm de
`config.load_models` (as mesmas variáveis e regras do `load`, que passa a usá-la). `--out` é conferido por
`config.within_repository` (a regra do `load`). Padrões: leitor `claude-sonnet-5-5` e juiz `claude-haiku-5-5` (D-E5a-6).
Erro de disco (`OSError`) também é código 1.

### 5.9 Dependências

Nenhuma nova: `json`, `hashlib` e `sqlite3` da biblioteca padrão; o SDK `anthropic` da E2.

### 5.10 Segurança e robustez

- Testes com `FakeClient` e rede bloqueada; um teste prova que `--max-cost-usd` para antes de
  qualquer chamada quando o acumulado já passa do teto.
- A credencial nunca aparece em `result.json`, `summary.json`, `memory.db` nem na saída (busca
  literal na M5a.4).
- O conjunto é dado externo: lido só como JSON, nunca executado; o caminho vem do responsável.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| O1 estado vigente primeiro (medição inicial; meta em D22, E5b) | §5.5, §5.6, §5.7 | M5a.3, M5a.4 |
| O5 custo por `event` e por `consolidation` (medição inicial) | §5.7 | M5a.3, M5a.4 |
| RF-11 `supersede` e `new root` (parcial, descartável) | §5.4 | M5a.2 |
| RF-15 `siblings` nunca por `supersede` | §5.4 | M5a.2 |
| RNF-02 sem custo em teste | §4, §5.10 | M5a.2, M5a.3 |
| RNF-03 segredos | §5.2, §5.10 | M5a.3, M5a.4 |
| R1 a `consolidation` liga errado | §5.6 (diagnóstico) | M5a.1, M5a.4 |
| R2 custo acima do esperado | §5.7 (teto) | M5a.1, M5a.3, M5a.4 |
| R7 evidência de preprints | Medição neste projeto | M5a.4 |
| Critério de saída E5a: números registrados e decisão do responsável de seguir, ajustar ou parar; dentro do orçamento (D19) | §5.7, §8 | M5a.4 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M5a.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M5a.1 — Reconhecimento (piloto pago em 5 perguntas)

Objetivo: fechar com dados reais o que a §2.2 não mede: comportamento da consolidação mínima,
concordância do juiz e custo por pergunta. Nenhum código de produção; scripts
descartáveis em `<rascunho>/e5a/`, resultados no WORKLOG. A aprovação da M5a.1 é a aprovação deste
PRD: o código de produção da etapa começa depois dela (Portão do SKILL.md;
`verificar_portao.py`).

- [x] **M5a.1 aprovado** (13/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5a.1.1** — Conjunto conferido sem custo: licença, tamanho, SHA-256, perguntas, sessões, papel da evidência e subconjunto de 20 (achados 1–6, 11, 12) *`medir_lme.py`, `medir_subconjunto.py`*
- [x] **M5a.1.2** — Piloto ponta a ponta nas 5 primeiras perguntas do subconjunto (30 chamadas): `event` só com as falas do usuário, consolidação mínima, duas condições, juiz; presença do fato antigo e do novo entre os `title`s e `supersede`s conferidos à mão *`piloto.py`: 30 chamadas, 9 `supersede`s conferidos (achados 13–16)*
- [x] **M5a.1.3** — Concordância do juiz: o orquestrador confere os 10 julgamentos do piloto contra a evidência *9 de 10 (achado 17)*
- [x] **M5a.1.4** — Ajustes registrados neste PRD (*prompt*s da §5.4 a §5.6, D-E5a-6, estimativa de custo) *`*M5a.1:*` na §5.4 e na §5.6; estimativa no achado 13*

**Critérios de aprovação**

- [x] Gasto do piloto ≤ US$ 0,20, medido pelos *tokens* devolvidos pela API. *US$ 0,1442*
- [x] Custo por pergunta medido e estimativa do ensaio dentro do orçamento (D-E5a-1). *US$ 0,0103 por pergunta; ensaio ≈ US$ 0,21; saldo US$ 0,856*
- [x] Concordância do juiz em ao menos 9 dos 10 julgamentos conferidos (senão, D-E5a-6 passa o juiz ao Sonnet 5.5). *9 de 10*
- [x] Nenhum código no repositório; nenhum dado do conjunto nem credencial dentro dele. *`git status`: só `docs/PRDs/` e `WORKLOG.md` (e a pasta `.claude/` alheia à etapa)*

### M5a.2 — Conjunto, `effort` e consolidação mínima

- [x] **M5a.2 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5a.2.1** — `AnthropicClient(model, effort="low")`; a E2 continua com `low` (§2.1, achado 8); *M5a.1:* `_matches` confere `enum` (achado 14) *`llm.py`, `config.py` (`LLM_MEMORY_CONSOLIDATION_MODEL`): `test_the_effort_goes_to_output_config_and_the_default_stays_low`, `test_a_value_outside_the_enum_is_an_llm_error`, `test_consolidation_model_*`; 17 testes novos, 100%*
- [x] **M5a.2.2** — `evaluation/dataset.py` (§5.3) com um arquivo de teste pequeno no formato do LongMemEval, escrito à mão (nenhum dado real no repositório) *`tests/evaluation/test_dataset.py`: 38 testes sobre `data/longmemeval_small.json`; `dataset.py` 100%*
- [x] **M5a.2.3** — `evaluation/minimal_consolidation.py` (§5.4) com `FakeClient` *`tests/evaluation/test_minimal_consolidation.py`: 24 testes, só `FakeClient` e `Store` em `tmp_path`; `minimal_consolidation.py` 100%*

**Critérios de aprovação**

- [x] Seleção das 20 perguntas de D-E5a-3 (teste nomeado). *`test_the_default_selection_is_the_first_18_without_abstention_and_the_first_2_abstentions`; mutações “seleciona todas as abstenções/sem abstenção” mortas*
- [x] Sessões viram `event`s só com as falas do usuário, na ordem das datas, com `source` e `occurred_at` da §5.3 (teste nomeado). *`test_events_hold_only_the_user_turns_in_date_order_with_source_and_occurred_at`; 4 mutações mortas*
- [x] `sibling` nunca é candidato nem é superada, mesmo que o LLM a escolha (RF-15; teste e mutação). *`test_siblings_are_never_candidates`, `test_a_sibling_chosen_by_the_llm_is_ignored_and_never_superseded`; mutações “sibling vira candidata” e “aplicação aceita qualquer head atual” mortas*
- [x] Um `head` superado no máximo uma vez e uma `memory` nova supera no máximo um `head` (D5; teste e mutação). *`test_a_head_is_superseded_at_most_once_and_the_first_decision_wins`, `test_a_new_memory_supersedes_at_most_one_head`; as duas mutações mortas*
- [x] `id` desconhecido ou repetido é ignorado e contado, sem gravar nada (teste e mutação). *`test_an_unknown_id_is_ignored_and_counted_without_writing_anything` (6 casos, tabelas idênticas antes e depois); mutações de `id` novo, `id` antigo e contagem mortas*
- [x] Primeiro `event` não chama o LLM (teste). *`test_the_first_event_does_not_call_the_llm_and_every_memory_is_a_new_root`: 0 chamadas; mutação “sem candidatos ainda chama o LLM” morta*
- [x] Lint, formatação e suíte rápida limpos; cobertura ≥ 90%. *593 passaram, 9 `slow` fora, 33 s; cobertura total 100%*

### M5a.3 — Leitor, juiz, relatório e `eval` na CLI

- [x] **M5a.3 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M5a.3.1** — `evaluation/answer.py` (§5.5) e `evaluation/judge.py` (§5.6) *`test_answer.py` (10 testes) e `test_judge.py` (11); `answer.py` e `judge.py` 100%*
- [x] **M5a.3.2** — `evaluation/pricing.py` e `evaluation/run.py` (§5.7): retomada, teto, `result.json`, `summary.json` *`test_pricing.py` (5 testes) e `test_run.py` (45); `pricing.py` e `run.py` 100%*
- [x] **M5a.3.3** — `eval` na CLI (§5.8), ajuda e códigos de saída *`tests/test_cli_eval.py` (29 testes) e 10 novos em `test_config.py` (`load_models`, `within_repository`); `cli.py` e `config.py` 100%*

**Critérios de aprovação**

- [x] As duas condições recebem as mesmas `memory`, e só a `succession` omite as superadas (teste nomeado). *`test_both_conditions_get_the_same_memories_and_only_succession_omits_the_superseded`; mutações “succession recebe as superadas”, “flat não recebe”, “fora da ordem de `id`” e “flat sem as superadas no `run`” mortas*
- [x] O leitor nunca recebe a evidência nem a resposta esperada; o juiz não recebe o nome da condição (testes). *`test_the_reader_never_receives_the_evidence_or_the_expected_answer`, `test_the_judge_never_receives_the_name_of_the_condition`; mutações “leitor recebe a resposta esperada”, “leitor recebe a evidência” e “juiz recebe o nome da condição” mortas*
- [x] Exatamente 6 chamadas ao LLM por pergunta com duas sessões (teste com `FakeClient`). *`test_a_question_with_two_sessions_makes_exactly_6_calls_to_the_llm` (2 + 1 + 2 + 1) e `test_the_6_calls_come_in_order_when_one_client_serves_every_stage`*
- [x] Retomada: pergunta com `result.json` completo não chama o LLM de novo; pergunta incompleta é refeita do zero (teste e mutação). *`test_a_complete_question_is_skipped_without_calling_the_llm`, `test_an_incomplete_question_is_redone_from_scratch`; 5 mutações mortas (completo ignorado, pasta não apagada, `result.json` parcial, de outra pergunta, com custo inválido)*
- [x] Teto: com o acumulado acima de `--max-cost-usd`, código 5 antes de qualquer chamada (teste e mutação). *`test_the_ceiling_stops_with_the_accumulated_cost_before_any_call` (0 chamadas), `test_the_ceiling_returns_5_with_the_spent_value_before_any_call`; 7 mutações mortas (sem teto, `>=`, sem os existentes, só antes da 1.ª, sem somar, código 1, código 6)*
- [x] `--out` dentro do repositório é recusado (teste). *`test_eval_refuses_an_out_folder_inside_the_repository` (3 casos: pasta, raiz, mais fundo; nada criado); mutações “aceito” e “não vê a própria raiz” mortas*
- [x] Nenhuma mensagem ou arquivo contém o valor de uma chave falsa definida no ambiente (teste). *`test_no_message_and_no_output_file_contains_the_value_of_the_key` (5 execuções, códigos 1, 1, 0, 5, 1; `stdout`, `stderr` e todos os arquivos de `--out`); 2 mutações (mensagem e `summary.json` com a chave) mortas*
- [x] Lint, formatação e suíte rápida limpos; cobertura ≥ 90%. *703 passaram, 9 `slow` fora, 31,6 s; cobertura total 100%; 35 de 35 mutações mortas*

### M5a.4 — Ensaio real e encerramento

- [x] **M5a.4 aprovado** (13/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência *aprovado pelo responsável: “seguir para a E3, DoD assinada, pode fazer merge e tag”*

**Submilestones**

- [x] **M5a.4.1** — `llm-memory eval` nas 20 perguntas, com `--max-cost-usd` igual ao saldo do orçamento; números na §2.4 (medições da M5a.4) *exit 0, 259 s, 20 `result.json`, US$ 0,2117 (achados 19 e 25)*
- [x] **M5a.4.2** — Análise: por condição, `current`/`obsolete`/`wrong`/`abstained`; diagnósticos da `surface`; todos os `supersede`s conferidos à mão; custo por `event` e por `consolidation` *achados 19 a 26: 28 `supersede`s (20 certos, 5 `merge`, 2 refinamentos, 1 errado); juiz conferido em 40 respostas (36 concordam); custo por `event` US$ 0,00045 e por `consolidation` US$ 0,0043*
- [x] **M5a.4.3** — Suíte inteira (com os `slow`) em 3.13 e 3.12; busca da credencial; `check` limpo nos `memory.db` das perguntas *3.13 e 3.12: 712 passaram (49,7 s e 88,5 s); `check` 20 de 20 com código 0; credencial 0 em tudo (achado 27)*
- [x] **M5a.4.4** — Decisão do responsável registrada: seguir para a E3, ajustar ou parar (D-E5a-7); PRD mãe atualizado ***Seguir para a E3**, decidido pelo responsável em 13/12/2026:* “seguir para a E3, DoD assinada, pode fazer merge e tag”; *PRD mãe v1.21 (§13.4, lições da E5a)*

**Critérios de aprovação**

- [x] 20 de 20 perguntas com `result.json` completo, ou a falta explicada. *20 de 20; 0 decisões ignoradas*
- [x] Gasto total da E5a dentro do orçamento (D-E5a-1). *US$ 0,3559 de US$ 1,00 (piloto 0,1442 + ensaio 0,2117)*
- [x] Credencial: 0 ocorrências em `src/`, `tests/`, documentos, pasta de saída e `git log --all -p`. *0 em todos, valor lido do `.env` só dentro do script (achado 27)*
- [x] Checklist da §8 completo e assinado pelo responsável. *Assinado em 13/12/2026: “seguir para a E3, DoD assinada, pode fazer merge e tag”*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M5a.1 Reconhecimento | E2; D-E5a-1 (orçamento) | 0,5 d |
| M5a.2 Conjunto e consolidação mínima | M5a.1 | 0,5 d |
| M5a.3 Leitor, juiz, relatório e CLI | M5a.2 | 0,5 d |
| M5a.4 Ensaio real e encerramento | M5a.3 | 0,5 d |
| **Total** | | **≈ 2 dias úteis** (o PRD mãe estimava 2 d) |

## 8. Definition of Done da E5a

- [x] Todos os critérios de M5a.1–M5a.4 marcados, com evidência. *M5a.1 aprovada pelo responsável; M5a.2 e M5a.3 por critérios; M5a.4 pelo responsável (13/12/2026)*
- [x] Números das duas condições nas 20 perguntas registrados no PRD (§2.4) e no WORKLOG. *§2.4, achados 19 e 20, e WORKLOG de 13/12/2026*
- [x] Custo por `event` e por `consolidation` registrado (O5, medição inicial). *Achado 25: US$ 0,00045 por `event` e US$ 0,0043 por `consolidation`*
- [x] Decisão do responsável (seguir, ajustar ou parar) registrada, com citação literal. *Seguir para a E3: “seguir para a E3, DoD assinada, pode fazer merge e tag” (WORKLOG, 13/12/2026)*
- [x] Gasto real dentro do orçamento (D-E5a-1 (D19)). *US$ 0,3559 de US$ 1,00*
- [x] Nenhuma credencial no código, na configuração, em relatório, banco ou histórico git; nenhum dado do conjunto no repositório. *Achado 27: 0 ocorrências; `git status` só com `.claude/` fora do controle*
- [x] Documentação suficiente para iniciar a E3 sem contexto adicional (o que a consolidação mínima ensinou, no PRD mãe). *Lições nos achados 22 a 24 e 26; registro no PRD mãe v1.21, §13.4 (“Lições da E5a para a E3 e a E5b”)*
- [x] Merge e tag realizados; PRD mãe atualizado. *Merge `--no-ff` em `feat/memoria-llm` e tag `e5a-medicao-antecipada` (hash no WORKLOG); PRD mãe v1.21*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E5a-1 (D19) | Qual o orçamento de custo real de API da E5a? | M5a.1 | ~~US$ 5 (v0.1)~~ **Proposta v0.2**: US$ 1 no total — piloto da M5a.1 até US$ 0,20 (≈ US$ 0,11 estimado), ensaio da M5a.4 estimado em ≈ US$ 0,42 (achado 12), folga para erro da estimativa; nenhum gasto antes da aprovação **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-2 | Onde fica o código da E5a? | M5a.2 | **Proposta**: em `src/llm_memory/evaluation/`, com testes; o *harness* (conjunto, leitor, juiz, relatório) é permanente e a E5b o amplia; a consolidação mínima fica em `evaluation/minimal_consolidation.py`, marcada como descartável, e a E3 a apaga ou a substitui. Comando `llm-memory eval` (o PRD mãe prevê a avaliação pela CLI, §4). Alternativa recusada na proposta: scripts fora do repositório (a E5b precisaria reescrevê-los, e sem testes o número não é confiável) **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-3 | Qual subconjunto do LongMemEval? | M5a.1 | ~~78 perguntas (v0.1)~~ **Proposta v0.2** (pedido do responsável): 20 das 78 perguntas *knowledge update* de `longmemeval_oracle.json` da versão *cleaned* — as 18 primeiras sem abstenção e as 2 primeiras de abstenção, na ordem do arquivo (achado 12), as de abstenção relatadas à parte; o piloto usa as 5 primeiras delas; 20 bastam para ver a direção do efeito, não para um número fino (isso é E5b); arquivo baixado pelo responsável fora do repositório; SHA-256 conferido e gravado no relatório. O *oracle* tem só as sessões com evidência: barato e direto ao ponto (a hipótese é sobre fato antigo × novo), com o risco de efeito teto do achado 6 **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-4 | O que vira `event`: a sessão inteira ou só os turnos do usuário? | M5a.1 | ~~Sessão inteira, comparada na M5a.1 (v0.1)~~ **Proposta v0.2**: só as falas do usuário — toda a evidência está nelas (achado 11) e o texto cai ≈ 90%; sem a comparação das duas formas no piloto **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-5 | Contra o que a sucessão é comparada? | M5a.3 | ~~`flat` e `flat_dated` (v0.1)~~ **Proposta v0.2**: uma memória plana, `flat`, com as mesmas `memory`, sem datas, na ordem de ingestão: só a organização muda (princípio 1); a sucessão não usa datas (D10). A plana com datas (base mais forte, M3) fica para a E5b. Mesmo leitor e mesmo *prompt* nas duas **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-6 | Quais modelos e `effort` em cada papel? | M5a.1 | **Proposta**: extração Haiku 5.5 `low` (E2, sem mudança); `consolidation` Sonnet 5.5 `low` (D18); leitor Sonnet 5.5 `low` (representa o agente); juiz e diagnóstico Haiku 5.5 `low`, numa chamada por pergunta (*v0.2*), trocados pelo Sonnet 5.5 se a concordância da M5a.1.3 ficar abaixo de 9 em 10. `effort` vira parâmetro do `AnthropicClient`, padrão `low` **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-7 | Como o resultado é medido e como se decide seguir? | M5a.1 | **Proposta**: classes `current`, `obsolete`, `wrong`, `abstained` (§5.6); a métrica principal é o número de `obsolete` e de `current` por condição nas 18 perguntas sem abstenção (*v0.2*). Guia para a decisão do responsável (não automático): **seguir** para a E3 se a sucessão tiver mais `current` e menos `obsolete` que `flat`; **ajustar** (*prompt* da consolidação, repetido só nas perguntas erradas dentro do orçamento) se a diferença for de até 1 pergunta ou se o diagnóstico mostrar `surface_has_obsolete` em mais de 2 perguntas; **parar** e rever a arquitetura se a sucessão tiver menos `current` que `flat` **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). **Aplicado em 13/12/2026:** o responsável decidiu **seguir para a E3** (“seguir para a E3, DoD assinada, pode fazer merge e tag”; achados 19–26). |
| D-E5a-8 | Como funciona a consolidação mínima? | M5a.2 | **Proposta**: §5.4 — um *prompt* por `event`, `memory` novas contra os `head`s de `event`s anteriores (`siblings` fora, RF-15); no máximo um `supersede` por `memory` nova e por `head` (D5); decisões inválidas ignoradas e contadas; `supersede` por `exit_surface` com `linked_by = ingestion`; `new root` fica `consolidated = 0` (achado 7). Nada de `merge`, `branch` ou `late event` **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |
| D-E5a-9 | Como proteger o custo durante o ensaio? | M5a.3 | **Proposta**: `--max-cost-usd` obrigatório, conferido antes de cada pergunta pelo custo calculado a partir dos *tokens* (tabela de preços do achado 9); retomada por pergunta (`result.json` completo é pulado); uma pergunta por vez **Decidido em 13/12/2026** (responsável aprovou o PRD v0.2: “aprovado, pode rodar o piloto”). |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Efeito teto: sem distratores, a memória plana acerta quase tudo e a comparação não separa as condições (achado 6) | `flat` sem datas como base; o diagnóstico mostra se a `surface` ficou limpa mesmo quando o leitor acerta; a E5b repete com `longmemeval_s` |
| Amostra pequena: com 18 perguntas, uma ou duas de diferença podem ser acaso (*v0.2*) | A E5a responde só à direção do efeito; o guia de D-E5a-7 trata diferença de até 1 pergunta como empate; o número fino é da E5b |
| A consolidação mínima supera o fato errado (R1) | Diagnóstico `surface_has_obsolete` / `surface_has_current`; amostra de `supersede`s conferida à mão (M5a.1.3, M5a.4.2) |
| O juiz erra a classe | Concordância medida na M5a.1.4; troca para o Sonnet 5.5 abaixo de 90% (D-E5a-6) |
| Custo acima do estimado (R2) | Piloto pago antes do ensaio; teto por comando e retomada (D-E5a-9) |
| Recusa do modelo (`stop_reason` `refusal`) numa sessão | `LLMError` registrado na pergunta, que fica incompleta e é refeita ou explicada (M5a.4.1); sem *fallback* de modelo nesta etapa |
| A consolidação mínima vira base da E3 sem ter sido desenhada para isso | Fica em `evaluation/`, marcada como descartável (D-E5a-2); a E3 parte do PRD mãe §10 |
