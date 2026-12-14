# PRD E3 — Consolidation

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E3** (§13.1), requisitos RF-07 (§7.1), RF-08 a RF-11 e RF-13 a RF-15 (§7.2), RF-27 (só `consolidate`, §7.5), RNF-02, RNF-03, RNF-06, RNF-08, risco R1, decisões D4, D5, D9 a D12, D18, D19, D21 |
| Pré-requisitos | E0, E1, E2 e E5a concluídas (tags `e0-fundacao`, `e1-armazenamento`, `e2-ingestion`, `e5a-medicao-antecipada`) |
| Branch | `e3/consolidation`, criada a partir de `feat/memoria-llm` (tag `e3-consolidation` no commit de merge) |
| Status | **E3 concluída** (13/12/2026): M3.5 aprovada e Definition of Done assinada pelo responsável (“aprovado, DoD assinada, pode fazer merge e tag”); merge `e503c4f` em `feat/memoria-llm` e tag `e3-consolidation`. Antes: **M3.5 entregue** (13/12/2026). |

---

## Sumário

1. Objetivo
2. Contexto (estado atual relevante)
3. Escopo
4. Princípios
5. Especificação técnica
6. Rastreabilidade com o PRD mãe
7. Milestones, submilestones e critérios de aprovação
8. Definition of Done da E3
9. Decisões
10. Riscos

---

## 1. Objetivo

Responder à pergunta da E3: **“`memory` novas encontram seu lugar na árvore?”**

A E2 grava cada `event` com suas `memory` como `head`s `pending`; a E5a mostrou, com uma
consolidação mínima que só sabia `supersede`, que a sucessão ajuda o leitor (16 × 11 `current`) e
que falta o `merge` (5 dos 28 `supersede`s eram a mesma coisa). Falta a `consolidation` de
verdade: os cinco resultados da §10.2 do PRD mãe, cada um numa transação, com registro de cada
decisão. Ao fim deste PRD:

```
llm-memory ingest conversa.txt    # grava o event e já consolida as memory pending (RF-07)
llm-memory consolidate            # consolida as memory pending que restarem (periódica, D21)
```

1. **comparar** as `memory` novas de um `event` com os `title`s dos `head`s consolidados
   (passo 1, RF-08);
2. **trazer** o caminho até a raiz de cada `head` relacionado, com os `excerpts` (passo 2, RF-09);
3. **decidir** por `memory` nova um dos cinco resultados — `merge`, `supersede`, `branch`,
   `late_event`, `new_root` — e conferir a decisão no código (passo 3, RF-10, RF-11, RF-15);
4. **aplicar** cada resultado numa transação que grava o efeito e a linha de registro (RNF-06);
5. **substituir** a consolidação mínima da E5a no `llm-memory eval` (D-E5a-2).

A E3 **não** faz leitura nem servidor MCP (`list_heads`, `open_memory`, `open_event`,
`serve`): isso é E4. Não renomeia `title` (D-E1-17) nem consolida na leitura (D-E1-19).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 13/12/2026 | Consequência para este PRD |
|---|---|---|
| Armazenamento (E1) | `head`s na tabela `heads`; `exit_surface` tira um `head` da `surface` como `superseded`, `isolated` ou `merged`, numa transação, com `hook("before_commit")` ([surface.py](../../src/llm_memory/storage/surface.py)) | `supersede`, `merge` e `late_event` usam `exit_surface`; faltam `new_root` e `branch` (achado 1) |
| `ingestion` (E2) | `ingest` grava `event` e `head`s `pending` numa transação e devolve os `id`s ([ingest.py](../../src/llm_memory/ingestion/ingest.py)); RF-07 adiado para a E3 (D-E2-6) | Ponto de extensão pronto: consolidar depois de `add_event_with_heads` |
| Cliente LLM | `LLMClient.complete_json` com JSON Schema; `_matches` confere `enum` (achado 14 do PRD da E5a); `FakeClient` roteirizado; `LLM_MEMORY_CONSOLIDATION_MODEL` (padrão `claude-sonnet-5-5`), `effort` `low` | Sem dependência nova; os testes usam o `FakeClient` (RNF-02) |
| Consolidação mínima (E5a) | [minimal_consolidation.py](../../src/llm_memory/evaluation/minimal_consolidation.py), descartável (D-E5a-2); usada por `evaluation/run.py`; `evaluation/answer.py` importa `_block` dela | A E3 a apaga e o `eval` passa a usar a `consolidation` nova (D-E3-9) |
| CLI | `consolidate` devolve 2 (“not implemented (E3–E4)”); códigos 0 a 5 em uso ([cli.py](../../src/llm_memory/cli.py)) | Código novo 6 para `consolidation` incompleta (D-E3-8) |
| Suíte | 703 aprovados, 9 `slow` fora, 35,0 s; cobertura 100% (meta 90%) | Linha de base da E3 |

### 2.2 Medições sem custo (13/12/2026)

Fonte: o código em `feat/memoria-llm` (`0c24629`) e os 20 `memory.db` do ensaio da M5a.4 (fora do
repositório), lidos em `mode=ro` por `<rascunho>/e3/medir_e5a.py`. Nenhuma chamada à API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Faltam dois primitivos** | `exit_surface` cobre `superseded` (sucessor recebe `previous` e `consolidated = 1`), `isolated` e `merged`. Não há operação que marque um `head` como consolidado sem ligação (`new_root`) nem que dê a um `head` `pending` uma `previous` que já está nas `depths` (`branch`). O esquema v1 já aceita os dois: `heads.previous_id` referencia `memories`, e uma `memory` pode ter vários sucessores (D5); o `check` (`lost_chain`) não se opõe | §5.3: `mark_new_root` e `branch_from`, cada um numa transação |
| 2 | **O estado final não conta a decisão** | `new_root` e `late_event` não deixam `linked_by` (o `CHECK` de `memories` e de `heads` proíbe `linked_by` sem `previous` nem `merged_into`); `supersede` e `branch` terminam iguais (`head` com `previous` nas `depths`) | RNF-06 pede registro próprio: tabela `decisions`, gravada na mesma transação do efeito (D-E3-2) |
| 3 | **O esquema não migra** | `_ensure_schema` aceita só `user_version = 1` e recusa qualquer outro (“never migrates silently”). Bancos v1 existentes: os do ensaio da E2 e os 20 do ensaio da E5a, todos de ensaio | Uma tabela nova exige esquema v2 e decidir o que fazer com bancos v1 (D-E3-3) |
| 4 | **Muitas `memory` por `event`** | 40 `event`s, 306 `memory` (278 `head`s + 28 nas `depths`): **7,65 por `event`**, máximo 15 | Chamar o LLM por `memory` multiplicaria o custo por ≈ 7,7; as chamadas são **por `event`**, com todas as `memory` novas dele (D-E3-4) |
| 5 | **`pending` que nunca se resolve** | 250 dos 278 `head`s seguem `consolidated = 0`: a consolidação mínima não grava `new_root` | A E3 marca todo `new_root` (§5.3); depois de uma `consolidation` completa não sobra `pending` |
| 6 | **Tamanho da lista de `head`s** | `title`: média 64, máximo 120 caracteres (≈ 16 *tokens*); `excerpts` por `trigger`: média 75, máximo 239 caracteres. 13,9 `head`s por banco (máximo 19). Lista com `excerpts` ≈ 35 *tokens* por `head`: 5.000 `head`s ≈ 175 mil *tokens*; só `title`s ≈ 80 mil | O passo 1 manda só `id` e `title` (RF-08); os `excerpts` vão só para os candidatos, no passo 2 (D-E3-4). Filtro da lista fica para a E4 (D17, R3) |
| 7 | **Árvores rasas no LongMemEval** | Profundidade dos 278 `head`s: 250 em 0, 28 em 1; nenhum `branch` nem `late_event` possível no ensaio da E5a | `branch` e `late_event` só aparecem em casos sintéticos: M3.1 e testes da M3.3 |
| 8 | **`title` igual é sinal de `merge`** | 1 par de `head`s com `title` igual nos 20 bancos; os 5 `supersede`s que seriam `merge` (achado 22 do PRD da E5a) tinham o mesmo `title` | O passo 1 marca os candidatos de mesmo `title` (`ids_for_title`, RF-06, D-E1-17) |
| 9 | **Custo de referência** | US$ 0,0043 por chamada de `consolidation` com ≈ 14 `head`s (achado 25 do PRD da E5a); o 1.º `event` de cada pergunta não chama o LLM | Estimativa: até 2 chamadas por `event` ≈ US$ 0,009; ensaio de 20 perguntas ≈ US$ 0,30 (D-E3-1) |

### 2.3 Medições da M3.1 (13/12/2026)

Scripts descartáveis em `<rascunho>/e3/` (`piloto_m3_1.py`, saídas `piloto1.json` e `piloto2.json`): as duas chamadas da §5.4 e §5.5 com `claude-sonnet-5-5`, `effort` `low`, sem gravar em banco. Perguntas da E5a: estado depois do 1.º `event` (todas `new_root`), `memory` do 2.º `event` consolidadas (sem nova extração). Cenários sintéticos: 6 `event`s contra um estado único de 11 nós (2 árvores com `depths`).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 10 | **1.ª rodada: `supersede` de detalhe** | 45 `memory` novas, 21 chamadas, US$ 0,0733. Os 5 `merge`s de mesmo `title` da E5a saíram `merge`; mas 19 `supersede`s, dos quais **9 tiram da `surface` um `head` que continua verdadeiro** (“vai servir BBQ coreano” supera “vai servir pratos coreanos, indianos e árabes”; até 5 `memory` sobre o mesmo `head`), e 3 `branch`s apontando para `head` (recusados pela regra 2) | A definição de `supersede` com “ou o refina” é lida como “detalha”: *prompt* restrito (achado 11) |
| 11 | **2.ª rodada: definição restrita** | `supersede` só quando o `head` deixa de ser verdadeiro como está (valor, estado, plano ou decisão mudou) ou quando a nova diz tudo o que ele diz sobre o mesmo fato único; detalhe, parte, exemplo ou próximo passo de um `head` que continua verdadeiro é `new_root`. 21 chamadas, US$ 0,0732: 9 `merge`, 7 `supersede` (0 de detalhe), 2 `branch`, 1 `late_event`, 26 `new_root`; 0 recusas das regras 1 a 3; 1 conflito da regra 4 (`71315a70`: `merge` 5 → 3 e `supersede` 6 → 3 no mesmo lote; o 6 é o `supersede` errado da E5a, que a regra recusa) | *Prompt* da 2.ª rodada na §5.5; refinamento passa a `new_root` (D-E3-10) |
| 12 | **O que muda em relação à E5a** | Nas 5 perguntas: os 5 `merge`s certos; dos 6 `supersede`s certos ou refinamentos da E5a, 5 mantidos e 1 virou `new_root` (`031748ae`: “trilha no Mount Tamalpais” deixou de superar “terraço City View como opção de local”). Sintéticos: 6 de 6 na 1.ª rodada; 5 de 6 na 2.ª (“está na página 220 de Dune” virou `new_root` em vez de superar “está lendo Dune”) | Troca: 9 `supersede`s errados a menos por 1 certo perdido e um refinamento que fica na `surface` ao lado do `head`; decisão do responsável (D-E3-10) |
| 13 | **Candidatos do passo 1** | Média 1,8 por `memory`, máximo 5, 5 de 45 sem candidato (2.ª rodada) | `MAX_CANDIDATES = 5` mantido |
| 14 | **Custo das duas chamadas** | Perguntas da E5a: US$ 0,0100 por `event` (2 chamadas, ≈ 1.770 *tokens* de entrada por chamada), 2,3 vezes a chamada única da E5a (US$ 0,0043); sintéticos US$ 0,0038 por `event` | Estimativa da M3.5 ≈ US$ 0,33 (consolidação ≈ 0,20); gasto da E3 até aqui US$ 0,1465 de US$ 1 (D-E3-1) |
| 15 | **`branch` e `late_event` reconhecidos** | Nos dois `event`s sintéticos com `depths`, `branch` a partir da `memory` das `depths` (Kyoto → “viagem ao Japão em abril”, nunca o `head` dos voos) e `late_event` para “morava no Rio de Janeiro”, nas duas rodadas | Regras 2 e D5 (`head` nunca é `previous` de `branch`) funcionam com o texto da §5.5 |
| 16 | **3.ª rodada: só a correção do *prompt*** | A pedido do responsável, a definição de `supersede` da 1.ª rodada (“ou o refina com um estado mais específico”, D-E3-5) mais a cláusula que faltava no *prompt* da 1.ª rodada (a outra metade de D-E3-5: detalhe, parte, exemplo ou próximo passo de um `head` que continua verdadeiro é `new_root`) e “nunca um `CURRENT`” no `branch` (D5). 21 chamadas, US$ 0,0753: 9 `merge`, 7 `supersede` (**0 de detalhe**), 2 `branch`, 1 `late_event`, 26 `new_root`; 0 recusas das regras 1 a 3; o mesmo conflito da regra 4 (`71315a70`). Sintéticos: **6 de 6** (“página 220 de Dune” volta a superar “está lendo Dune”). E5a: 5 de 5 `merge`s; dos 6 `supersede`s certos ou refinamentos da E5a, 4 mantidos e 2 viraram `new_root` (`031748ae`, como na 2.ª rodada, e `830ce83f` “considera Fort Myers”). Candidatos: média 2,0, máximo 5; US$ 0,0104 por `event` | Os 9 erros da 1.ª rodada vinham da cláusula que faltava no *prompt*, não da regra de D-E3-5: o *prompt* desta rodada fica na §5.5 e **D-E3-10 é retirada**. A diferença de 1 `supersede` perdido entre a 2.ª e a 3.ª rodada é de uma rodada só, dentro da variação do modelo; a M3.5 mede nas 20 perguntas |

### 2.4 Medições da M3.5 (13/12/2026)

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 17 | **`eval` real, 20 perguntas** | `uv run llm-memory eval … --max-cost-usd 0.60` com 20 `--question-id`: código 0, 289 s (4 min 49 s). `outcomes`: 10 `merge`, 20 `supersede`, 0 `branch`, 0 `late_event`, 272 `new_root` (302 decisões); 3 recusas, todas da regra 4 (“head já recebeu um merge ou um supersede neste lote”: `184da446` `head` 7, `71315a70` `head` 8, `89941a93` `head` 17) | Esperado: `branch` e `late_event` não aparecem em `event`s de 2 mensagens sem `depths` |
| 18 | **Custo** | US$ 0,3153 (estimativa US$ 0,33): extração 0,0164, `consolidation` 0,1895 (US$ 0,0047 por chamada), resposta 0,1061, juiz 0,0032. Total da E3: 0,2218 + 0,3153 = **US$ 0,5371 de US$ 1** | Dentro de D-E3-1; sobram US$ 0,4629 |
| 19 | **Rótulos do juiz** | Respondíveis (18), `succession`: 17 `current`, 0 `obsolete`, 0 `wrong`, 1 `abstained` (E5a: 16, 1, 0, 1); `flat`: 12, 1, 4, 1 (E5a: 11, 0, 7, 0). Abstenção (2), `succession`: 0, 0, 0, 2; `flat`: 0, 0, 1 `wrong`, 1 `abstained` (E5a: 0, 0, 0, 2). Diagnóstico da `surface`: valor antigo em 9 e atual em 18 de 20 (E5a: 12 e 17) | `succession` não piora e ganha 1 `current`; a diferença do `flat` (11 → 12 `current`, 7 → 4 `wrong`) é variação do modelo, pois a condição é a mesma |
| 20 | **Decisões conferidas à mão** | 30 decisões diferentes de `new_root` (10 `merge`, 20 `supersede`; 3 repetem as de `031748ae` e `6aeb4375` nas perguntas de abstenção, que têm o mesmo histórico, 27 distintas): **27 certas, 0 erradas, 3 discutíveis** (n.º 5 `08e075c7` e n.º 30 `f9e8c073`: decisão certa, mas o `title` novo perdeu o valor que mudou; n.º 9 `4d6b87c8`: `merge` de “pretende assistir a Victoria” com “começar por Victoria e The Last Kingdom”). 7 `supersede`s de refinamento (D-E3-5), todos aceitos. Tabela em `<rascunho>/e3/m3_5/decisoes.md` | Taxa de erro 0 de 30 (0 de 27 distintas), contra 1 de 28 da E5a; as discutíveis vêm da extração, não da `consolidation` |
| 21 | **Contra a E5a** | E5a: 28 `supersede`s (20 certos, 5 que seriam `merge`, 2 refinamentos, 1 errado). Agora: 20 `supersede`s e 10 `merge`s; os 5 `merge`s certos da E5a saíram `merge` (`07741c44`, `6aeb4375`, `830ce83f` e 2 das abstenções) e o errado (`031748ae` “City View Rooftop” → “trilha no Mount Tam”) virou `new_root` | O desenho de duas chamadas troca `supersede` de mesmo fato por `merge`, como previsto na §2.3 |
| 22 | **`supersede`s certos da E5a que não voltaram (achado 16)** | 1 virou `new_root`: `9ea5eabc`, “The user took a recent family trip to Hawaii.” (`head` 1) e “The user went to Paris as a family last month.” (`head` 10); a `succession` continuou `current`, pois o leitor viu os dois. 2 refinamentos ficaram `pending` por recusa da regra 4: `184da446` (“está lendo … A Short History of Nearly Everything” → “está na página 220”, `head` 7) e `71315a70` (“trabalha na escultura abstrata” → “gastou 10–12 horas”, `head` 8); o 3.º `pending` é `89941a93` “The user has a new hybrid bike.” (`head` 17), cuja ligação certa (“quatro bicicletas”) saiu pelo `head` 12. Sintético da M3.1: perdas de 2 de 6; aqui 1 de 24 sem contar os `pending` | Critério da M3.1 (achado 16) medido: 1 `supersede` certo perdido por decisão do modelo e 2 refinamentos à espera de nova rodada; nenhum corrompe a `succession` |
| 23 | **`succession` que não ficou `current`** | Só `031748ae` (`abstained`): a pergunta é “quantos engenheiros no início”; a `consolidation` ligou certo (`head` 9 “lidera cinco” com `previous_id` 6 “lidera 4”) e o `head` 7 ainda diz “4 engenheiros”. A resposta foi “os seus registros não dizem quantos você liderava no início; hoje são cinco” | Erro do leitor (E5a, mesma pergunta, também `abstained`), não da `consolidation` |
| 24 | **`pending`, `check`, suíte e credencial** | `pending`: **3** `head`s com `consolidated = 0` (184da446, 71315a70, 89941a93: as 3 recusas; o `eval` consolida cada `event` uma só vez, sem repetir). `check`: código 0 e “no problems found” nos 20 bancos. Suíte inteira com `slow`: 3.13, 896 aprovados em 66 s; 3.12 (`venv312` fora do projeto), 896 aprovados em 100 s; cobertura 100% nas duas. Credencial: 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, `m3_5/` e `git log --all -p`. `git status --short`: só `.claude/` | Reprova o critério “nenhum `pending`”. Correção possível, sem alterar o `check`: o `eval` chamar `consolidate_pending` mais uma vez depois do `event` (ou `llm-memory consolidate` nos 3 bancos, cerca de US$ 0,01); a regra 4 recusa, de propósito, 2 propostas sobre o mesmo `head` no mesmo lote |
| 25 | **A próxima `consolidation` resolve as recusas** | A pedido do responsável (“sim, rode o consolidate nos 3 bancos”), `llm-memory consolidate` em `184da446`, `71315a70` e `89941a93`: código 0 nos três, `consolidated 1 memory: … new_root 1` em cada; as 3 `memory` viraram `new_root` com `linked_by = periodic` (o `head` disputado já carrega o `event` delas e deixou de ser candidato, RF-15); `pending` 0 e `check` “no problems found” nos 20 bancos. Custo não medido pela CLI; teto de 2 chamadas por banco × US$ 0,0047 ≈ US$ 0,03 | O caminho da D-E3-8 funciona com dados reais: recusa fica `pending` e a execução seguinte decide; o `eval` não repete a consolidação de um `event` (desenho da M3.4), por isso as recusas sobraram nele |

## 3. Escopo

**Dentro**
- Pacote `llm_memory.consolidation`: passos 1–3, regras conferidas pelo código, aplicação.
- Esquema v2: tabela `decisions` (imutável); `mark_new_root`, `branch_from`; `exit_surface` grava a
  linha de `decisions` na mesma transação; consulta `path_to_root`.
- `consolidate_pending`: consolida os `pending` por ordem de `event`; usado pelo `ingest` (RF-07,
  `linked_by = ingestion`) e pelo comando `consolidate` (RF-13, `linked_by = periodic`).
- CLI: `consolidate`; `ingest` passa a consolidar; código 6.
- `eval`: troca a consolidação mínima pela nova; apaga `evaluation/minimal_consolidation.py`.
- Ensaio real dentro do orçamento de D-E3-1.

**Fora**
- `list_heads`, `open_memory`, `open_event`, servidor MCP e consolidação ao iniciar o `serve` (E4;
  D-E3-7).
- Renomear `title` (`title coincidence`, RF-12; D-E1-17) e consolidar na leitura (RF-21; D-E1-19).
- Filtro da lista de `title`s para muitos `head`s (E4; D17).
- `code`s novos no `check` além do que o esquema v2 exige (§5.6).
- Nova medição da hipótese (memória plana com datas, `longmemeval_s`, meta do O1): E5b (D22).

## 4. Princípios

1. **O código decide o que vale.** O LLM propõe; o código confere cada proposta contra as regras
   (§5.5) e recusa a que não passa. O `enum` do JSON Schema reduz o erro, mas não substitui a
   conferência (achado 14 do PRD da E5a; o `FakeClient` não aplica `enum`).
2. **Um resultado, uma transação.** Cada `memory` nova é aplicada numa transação que grava o efeito
   e a linha de `decisions`; uma queda deixa a `memory` `pending`, e a próxima `consolidation` a
   retoma. Sem mecanismo de recuperação próprio.
3. **Nada some em silêncio.** Proposta recusada ou erro do LLM deixa a `memory` `pending`, aparece
   na saída e muda o código de saída (D-E3-8).
4. **Ordem dos `event`s.** Os `pending` são consolidados por ordem de `event`; candidatos são só os
   `head`s já consolidados que não compartilham `event` com a `memory` nova (RF-15).
5. **Sem custo em teste.** Toda a suíte usa o `FakeClient`; dinheiro só na M3.1 e na M3.5, dentro
   de D-E3-1.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/consolidation/
├── __init__.py
├── candidates.py   passo 1: chamada 1 (memory novas × title dos head consolidados)
├── context.py      passo 2: caminho até a raiz de cada candidato, com excerpts
├── decide.py       passo 3: chamada 2 e conferência das regras (§5.5)
└── run.py          consolidate_event e consolidate_pending; resultado e contagens
src/llm_memory/storage/
├── db.py           esquema v2, decisions, path_to_root, mark_new_root, branch_from
└── surface.py      exit_surface grava a linha de decisions na mesma transação
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios.

### 5.2 Configuração

Sem variável nova. `LLM_MEMORY_CONSOLIDATION_MODEL` (padrão `claude-sonnet-5-5`, D18) já existe
desde a E5a; `effort` `low` nas duas chamadas (o da E5a). `MAX_CANDIDATES = 5` por `memory` nova
(constante; *M3.1:* mantida, média 1,8 e máximo 5 candidatos, achado 13).

### 5.3 Esquema v2 e primitivos (`storage/`) — RNF-06, RF-14

```sql
CREATE TABLE decisions (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  memory_id INTEGER NOT NULL UNIQUE REFERENCES memory_ids(id),  -- a memory nova
  outcome TEXT NOT NULL CHECK (outcome IN
    ('merge', 'supersede', 'branch', 'late_event', 'new_root')),
  target_id INTEGER REFERENCES memory_ids(id),
  linked_by TEXT NOT NULL CHECK (linked_by IN ('ingestion', 'periodic')),
  model TEXT NOT NULL,
  decided_at TEXT NOT NULL,
  CHECK ((outcome = 'new_root') = (target_id IS NULL))
) STRICT
```

Mais os gatilhos de imutabilidade (`UPDATE` e `DELETE` recusados), como em `events`, `memories` e
`triggers`. `target_id`: o `head` H (`merge`, `supersede`), a `previous` (`branch`) ou a `memory`
das `depths` a que o `event` tardio corresponde (`late_event`).

| Resultado | Operação (uma transação, com a linha de `decisions` e `hook("before_commit")`) |
|---|---|
| `merge` em H | `exit_surface(N, kind="merged", successor=H)` |
| `supersede` de H | `exit_surface(H, kind="superseded", successor=N)` |
| `branch` de P | `branch_from(N, previous=P)`: `heads.previous_id = P`, `linked_by`, `consolidated = 1`; P está em `memories`, não `isolated` nem `merged` |
| `late_event` (P) | `exit_surface(N, kind="isolated")`; P só no registro |
| `new_root` | `mark_new_root(N)`: `consolidated = 1` |

Pré-condições comuns, conferidas dentro da transação (recusa = `StorageError`, nada gravado): N é
`head` `pending`; `linked_by` em `ingestion`/`periodic`; N ainda sem linha em `decisions`.
`path_to_root(id)`: a lista de `id`s da `memory` até a raiz, seguindo `previous_id` em `heads` e
`memories`. Esquema v1 recusado ou migrado conforme D-E3-3.

*M3.2:* refinos que não mudam a regra. As operações são `record_merge`, `record_supersede`, `record_branch` (o `branch_from`), `record_late_event` e `record_new_root` (o `mark_new_root`), em `storage/outcomes.py`, com fachada em `Store`; cada uma recebe `linked_by`, `model` e `decided_at` (do chamador; `model` e `decided_at` não vazios) e `hook`. `merge` e `supersede` exigem que H seja outro `head` já consolidado; `branch` e `late_event`, que o alvo esteja em `memories`, nem `isolated` nem `merged`. N tem de ser `head` `pending` sem `previous`. O corpo de `exit_surface` virou `apply_exit` (roda numa transação aberta); `exit_surface` continua igual para quem o chama. Banco v1 é recusado com a mensagem que manda recriá-lo (D-E3-3); `check` não ganhou `code`. `path_to_root` devolve a lista que começa pela própria `memory`; `id` desconhecido ou laço na cadeia são `StorageError`.

### 5.4 Passos 1 e 2 (`candidates.py`, `context.py`) — RF-08, RF-09

- **Lote:** os `head`s `pending` de um `event` (as `memory` novas, N₁…Nₖ) e os candidatos C = `head`s
  com `consolidated = 1` que não têm `trigger` em comum com nenhuma Nᵢ (RF-15).
- **C vazio:** todas viram `new_root` sem chamar o LLM.
- **Chamada 1:** mensagem com N₁…Nₖ (`id`, `title`, `excerpts`) e a lista C (`id`, `title`;
  marcados os de mesmo `title`, achado 8). Resposta: por Nᵢ, até `MAX_CANDIDATES` `id`s de C
  relacionados (`enum` dos `id`s de C), lista vazia se nenhum.
- **Nenhuma Nᵢ com candidato:** todas `new_root`; a chamada 2 não acontece.
- **Contexto (passo 2):** para cada candidato escolhido, `path_to_root` com `title` e `excerpts` de
  cada nó (o `head` e as `memory` das `depths`).

### 5.5 Passo 3 e regras (`decide.py`) — RF-10, RF-11, RF-15

**Chamada 2:** por Nᵢ com candidatos, os caminhos montados no passo 2. Resposta por Nᵢ:
`outcome` (`enum` dos cinco) e `target` (`enum` dos `id`s mostrados a ela, ou `""`). Definições
dadas ao modelo (D-E3-5):

| `outcome` | Quando | `target` |
|---|---|---|
| `merge` | N trata da mesma coisa que o `head` H (título igual ou não; D12) | H, um `head` candidato |
| `supersede` | N torna H obsoleto ou o refina (valor novo do mesmo fato; §9.3). *M3.1 (achados 10 e 16):* detalhe, parte, exemplo ou próximo passo de um H que continua verdadeiro é `new_root` (D-E3-5), dito no *prompt* | H, um `head` candidato |
| `branch` | N se relaciona a uma `memory` das `depths` do caminho sem tornar nada obsoleto | a `memory` das `depths` mais específica |
| `late_event` | N repete uma `memory` antiga, já superada, das `depths` (D11) | essa `memory` |
| `new_root` | Sem relação que se encaixe acima | `""` |

*M3.1:* textos dos *prompts* de sistema medidos na 3.ª rodada (achado 16); a mensagem traz as `memory` como `[id] title` + `excerpts: a | b`, e na chamada 2 cada candidato como `CURRENT`, seguido das `OLDER` do caminho.

```text
CALL 1
You maintain a long-term memory of facts about a user. Each memory is a short English sentence with the literal excerpts that justify it.
Below are NEW memories, just extracted from one event, and the titles of the EXISTING current memories.
For each new memory, list the existing memories about the same subject: the same fact, another value of it (older or newer), or something the new memory continues, details or depends on. Do not list memories that only share a broad topic.
Existing memories marked (same title) have exactly the title of a new memory.
List at most 5, most related first; an empty list when none is related.

CALL 2
You maintain a long-term memory of facts about a user as trees: each memory may point to the older memory it replaces or refines (its previous). CURRENT memories are the leaves; OLDER memories were replaced and are kept below.
For each NEW memory below you see the related trees: each CURRENT memory and its chain of OLDER memories down to the root, with the excerpts that justify each one.
Choose exactly one outcome per new memory:
- merge: the new memory states the same fact as a CURRENT memory (same or different wording, no new value). target = that CURRENT memory.
- supersede: the new memory gives a new value of the fact in a CURRENT memory, or refines it with a more specific state, so the CURRENT one is no longer the latest. target = that CURRENT memory.
- branch: the new memory is a different fact that continues or details an OLDER memory, without replacing anything. target = the most specific OLDER memory it continues. Never a CURRENT memory.
- A new memory that only adds a detail, a part, an example or a next step to a CURRENT memory that stays true is new_root, not supersede and not branch.
- late_event: the new memory repeats the fact of an OLDER memory (an old value reported late), not the current one. target = that OLDER memory.
- new_root: none of the above. target = "".
Only use ids shown for that new memory. Never supersede or merge on topic alone.
```

**Conferência no código** (recusa = Nᵢ fica `pending`, D-E3-8):
1. `merge`/`supersede`: `target` é um candidato mostrado a Nᵢ e ainda é `head`.
2. `branch`/`late_event`: `target` está nas `depths` de um caminho mostrado a Nᵢ, não é `isolated`
   nem `merged`. *D5:* um `head` nunca é `previous` de um `branch` (deixaria de ser folha).
3. `new_root` com `target` ≠ `""`, ou outro `outcome` com `""`: recusa.
4. Dentro do lote, um mesmo H recebe no máximo um `merge` ou `supersede`; o segundo é recusado
   (aplicação na ordem dos `id`s de N).
5. As recusas do armazenamento (`StorageError`, por exemplo `merge` com `event` em comum) também
   deixam Nᵢ `pending`.

*M3.3:* as duas chamadas vêm antes de qualquer aplicação; depois, tudo é aplicado na ordem dos `id`s (inclusive as `new_root` sem relacionados), e a regra 1 (“ainda é `head`”) e a 4 são conferidas na hora de aplicar, com o estado já mudado pelas anteriores do lote. `isolated` e `merged` (regra 2) não aparecem nas `depths` de um caminho; se aparecessem, o armazenamento recusaria e valeria a regra 5. Decisão ausente ou repetida na chamada 2 recusa só aquela Nᵢ.

### 5.6 Execução (`run.py`) — RF-07, RF-13, RF-14

- `consolidate_event(store, client, event_id, *, linked_by, model)` → resultado com as contagens por
  `outcome`, as recusas (`memory_id` e regra, sem texto), chamadas e *tokens*.
- `consolidate_pending(store, client, *, linked_by, model)`: os `event`s com `head` `pending`, por
  `id` crescente; para no primeiro `event` com recusa ou `LLMError` (preserva a ordem, princípio 4)
  e devolve o acumulado e o motivo da parada.

*M3.3:* quem captura o `LLMError` é `consolidate_event`, que sabe quantas chamadas e *tokens* já gastou: o motivo fica em `EventResult.llm_error`, e `consolidate_pending` pára no `event` que tem recusa ou `llm_error` (`PendingResult.stopped_event`). `calls` e *tokens* contam só as chamadas concluídas. `event` inexistente é `StorageError`; `event` sem `head` `pending` não faz nada (0 chamadas). Nenhuma outra exceção é capturada.
- `check`: aceita o esquema v2; nenhum `code` novo (as regras de `decisions` estão no esquema).

### 5.7 CLI (`cli.py`) — RF-27, D-E3-6, D-E3-7

- `llm-memory consolidate`: `consolidate_pending(linked_by="periodic")`. `stdout`:
  `consolidated 12 memories: merge 2, supersede 3, branch 1, late_event 0, new_root 6`; `stderr`:
  uma linha por recusa e o número de `pending` restantes. Códigos: 0 (nenhum `pending` restante),
  1 (configuração ou credencial), 6 (sobrou `pending`).
- `llm-memory ingest`: depois de gravar, `consolidate_pending(linked_by="ingestion")`; a linha atual
  de `stdout` ganha a de cima. Falha na `consolidation` não desfaz o `event` (já gravado): código 6.
- `eval`: a condição `succession` usa `consolidate_event`; o `summary.json` troca a lista de
  `supersede`s pelas contagens por `outcome`; `minimal_consolidation.py` e seus testes saem;
  `answer.py` deixa de importar `_block` dele (D-E3-9).
- *M3.4:* `N memories left pending` conta `memory` (não `event`s); singular (`1 memory`) com uma só; `consolidate` abre o `Store` como o `ingest` (pasta de dados sem banco: cria o banco vazio e sai 0); o `ingest` cria os dois clientes antes de gravar (falha de fábrica não grava nada); credencial ausente só aparece na primeira chamada do LLM; quando a `consolidation` para por um `LLMError` igual a `llm.NO_CREDENTIALS` o código é 1 (a credencial pode vir do perfil `ant auth login`, por isso nada confere `ANTHROPIC_API_KEY`), e qualquer outro `LLMError` ou recusa sai 6; `.env` ilegível ou variável de modelo inválida também sai 1. `flat` do `eval` = todas as `memory` extraídas (`head`s e `memories`).

### 5.8 Dependências

Nenhuma nova.

### 5.9 Segurança e robustez

- Mensagens de recusa e de erro trazem `id`s e regras, nunca `title`, `excerpt` nem texto do
  `event` (princípio 5 da E2).
- Queda em `before_commit` de cada resultado: a `memory` segue `pending`, nenhuma linha em
  `decisions`, e a `consolidation` seguinte a aplica (critério de saída da E3 no PRD mãe).

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RF-07 `consolidation` na `ingestion` | §5.7 | M3.4 |
| RF-08 passo 1 (`title`s) | §5.4 | M3.3 |
| RF-09 passo 2 (caminho até a raiz) | §5.3, §5.4 | M3.2, M3.3 |
| RF-10 passo 3 (`trigger`s) | §5.5 | M3.3 |
| RF-11 cinco resultados | §5.3, §5.5 | M3.2, M3.3 |
| RF-13 na `ingestion` e periódica | §5.6, §5.7 | M3.3, M3.4 |
| RF-14 `linked_by` | §5.3 | M3.2 |
| RF-15 sem `supersede` entre `siblings` | §5.4 | M3.3 |
| RF-27 `consolidate` na CLI | §5.7 | M3.4 |
| RNF-02 sem custo em teste | §4, §7 | M3.2–M3.4 |
| RNF-03 segredos | §5.9 | M3.5 |
| RNF-06 registro das decisões | §5.3 | M3.2 |
| RNF-08 testes e mutações | §7 | M3.2–M3.4 |
| R1 ligações erradas | §2.2, M3.1, M3.5 | M3.1, M3.5 |
| D21 `consolidation` periódica | D-E3-7 | M3.4 |
| Critério de saída E3: cada resultado coberto por teste com o cliente falso, com falha em `before_commit` por resultado; ensaio real registrado | §5.3, §5.9, M3.5 | M3.2, M3.3, M3.5 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M3.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M3.1 — Reconhecimento (*prompts* das chamadas 1 e 2 com o Sonnet 5.5)

Objetivo: medir, dentro do orçamento de D-E3-1, o que a §2.2 não mede: se as duas chamadas acertam
os resultados nos casos conhecidos da E5a e em casos sintéticos de `branch` e `late_event`,
quantos candidatos o passo 1 devolve, *tokens* e custo por `event`. Nenhum código de produção;
scripts descartáveis em `<rascunho>/e3/`, sobre cópias dos bancos da E5a e bancos sintéticos.
A aprovação da M3.1 é a aprovação deste PRD: o código de produção da etapa começa depois dela
(Portão do SKILL.md; `verificar_portao.py`).

- [x] **M3.1 aprovado** (13/12/2026; com o critério dos `supersede`s certos pendente até a M3.5, responsável)

**Submilestones**

- [x] **M3.1.1** — Piloto nas 5 perguntas da E5a com `supersede` que seria `merge` (`830ce83f`, `71315a70`, `07741c44`, `031748ae`, `6aeb4375_abs`, achado 22 do PRD da E5a), reaproveitando a extração gravada (sem chamar o Haiku): resultado por `memory` comparado com a conferência à mão da E5a *3 rodadas; 5 de 5 `merge` em todas; achados 10 a 12 e 16*
- [x] **M3.1.2** — 6 cenários sintéticos curtos (2 a 3 `event`s cada): `branch`, `late_event`, `merge` com `title` diferente, `supersede`, refinamento e `new_root` *6 `event`s contra um estado com 2 árvores; 6 de 6 (1.ª e 3.ª) e 5 de 6 (2.ª); achados 12, 15 e 16*
- [x] **M3.1.3** — Medição: candidatos por `memory` no passo 1 (média, máximo; revisar `MAX_CANDIDATES`), *tokens* e custo por `event`, proporção de propostas que as regras da §5.5 recusariam *candidatos 2,0 (máx. 5); US$ 0,0104 por `event` (3.ª rodada); 0 recusas das regras 1 a 3, 1 da regra 4 (achados 11, 13, 14, 16)*
- [x] **M3.1.4** — Ajustes registrados neste PRD (§2.3, texto dos *prompts* na §5.4 e §5.5, decisões) *§2.3, §5.2, §5.5 (definição e *prompts*); D-E3-10 proposta e retirada (achado 16)*

**Critérios de aprovação**

- [x] Gasto total da M3.1 registrado e dentro do orçamento de D-E3-1. *US$ 0,2218 de US$ 1 (3 rodadas)*
- [x] Os 5 casos da E5a saem como `merge` (ou o desvio é explicado e levado a decisão) e nenhum dos 20 `supersede`s certos daquelas perguntas vira outro resultado. *5 de 5 `merge` nas 3 rodadas; 2 `supersede`s certos viraram `new_root` na 3.ª (achado 16).* ***Pendente até a M3.5** (responsável, 13/12/2026): aceito o prompt da 3.ª rodada; a M3.5 mede os `supersede`s perdidos nas 20 perguntas* *Medido na M3.5 (achados 19 e 25): 5 de 5 `merge`; dos `supersede`s certos da E5a, 1 virou `new_root` (`9ea5eabc`, resposta `current`) e 1 refinamento ficou `pending` e virou `new_root`; aceito pelo responsável na aprovação da M3.5 (13/12/2026)*
- [x] Cada um dos cinco resultados aparece ao menos uma vez nos cenários sintéticos, com a resposta esperada. *6 de 6 na 3.ª rodada (achado 16)*
- [x] Nenhum dado do LongMemEval nem credencial dentro do repositório. *scripts e saídas só em `<rascunho>/e3/`; credencial: 0 ocorrências nas saídas e nos documentos*

### M3.2 — Esquema v2 e primitivos de aplicação

Objetivo: o armazenamento sabe aplicar os cinco resultados e registrar cada um, sem LLM.

- [x] **M3.2 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M3.2.1** — Esquema v2 com `decisions` e gatilhos de imutabilidade; bancos v1 tratados como em D-E3-3; `check` aceita v2 *`db.py` (`SCHEMA_VERSION = 2`, `decisions`, `decisions_no_update`/`_no_delete`); `test_a_v1_database_is_refused_with_a_message_that_says_to_recreate_it`, `test_unknown_schema_version_is_reported[1]`, `test_check_is_clean_on_a_v2_database_with_the_five_outcomes_applied`*
- [x] **M3.2.2** — `mark_new_root`, `branch_from` e `exit_surface` com registro, cada um numa transação com `hook("before_commit")` (§5.3) *`storage/outcomes.py`: `record_new_root`, `record_branch`, `record_merge`, `record_supersede`, `record_late_event`; `test_hook_runs_inside_the_transaction_after_effect_and_decision[5 resultados]`*
- [x] **M3.2.3** — `path_to_root` (caminho de `head` e de `memory`, até a raiz) *`Database.path_to_root`; `test_path_to_root_of_a_head_with_a_two_level_chain`, `test_path_to_root_of_a_memory_of_the_depths`, `test_path_to_root_of_a_root_is_only_itself`*

**Critérios de aprovação**

- [x] Um teste por resultado prova efeito e linha de `decisions` gravados juntos, com `target_id` e `linked_by` certos. *`test_merge_exits_…`, `test_supersede_exits_…`, `test_branch_gives_…`, `test_late_event_exits_…`, `test_new_root_consolidates_…` em `test_outcomes.py`: 5 de 5*
- [x] Falha em `before_commit` em cada um dos cinco resultados deixa o banco igual ao de antes (consulta das cinco tabelas). *`test_failure_at_before_commit_leaves_every_table_as_before[5 resultados]`: as seis tabelas e `sqlite_sequence` iguais*
- [x] `branch_from` recusa `previous` que é `head`, `isolated`, `merged` ou inexistente; toda operação recusa N já consolidado ou já com linha em `decisions`. *`test_branch_and_late_event_refuse_a_target_outside_the_open_depths` (10), `test_a_consolidated_new_is_refused` e `test_a_new_that_already_has_a_decision_is_refused` (5 cada)*
- [x] `UPDATE` e `DELETE` em `decisions` recusados pelo banco. *`test_update_and_delete_on_decisions_are_refused_by_the_database`*
- [x] Mutação registrada para cada regra de integridade nova (relatada pelo subagente, todas mortas). *45 de 45 mortas (`<rascunho>/e3/mutar_m3_2.py`)*
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%. *814 passaram, 9 desmarcados; cobertura total 100%*

### M3.3 — Passos 1–3, regras e `consolidate_pending`

Objetivo: do lote de `memory` novas aos resultados aplicados, com o `FakeClient`.

- [x] **M3.3 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M3.3.1** — Passo 1 (`candidates.py`): lote, candidatos sem `siblings`, chamadas evitadas (C vazio; nenhuma Nᵢ com candidato), `enum` por chamada, marca de mesmo `title`
  *Evidência:* `tests/consolidation/test_candidates.py` (16 testes) e `test_consolidate_run.py::test_without_candidates_…`, `…::test_with_no_related_memory_only_call_1_happens`; consultas novas em `tests/storage/test_store.py` (4).
- [x] **M3.3.2** — Passos 2 e 3 (`context.py`, `decide.py`): caminhos com `excerpts`, *schema* com `enum`, as cinco regras da §5.5
  *Evidência:* `test_context.py` (5 testes) e `test_decide.py` (26 casos: *schema*, *prompt* literal, regras 1 a 5, decisão ausente ou repetida).
- [x] **M3.3.3** — `consolidate_event` e `consolidate_pending` (§5.6): ordem dos `event`s, parada na primeira recusa ou `LLMError`, contagens, *tokens*
  *Evidência:* `test_consolidate_run.py` (28 casos): `test_pending_goes_through_the_events_in_ascending_order`, `test_pending_stops_at_the_first_event_with_a_refusal`, `test_pending_stops_at_the_first_llm_error_and_reports_it`; *tokens* 200/20 em duas chamadas.

**Critérios de aprovação**

- [x] Cada um dos cinco resultados sai de um roteiro do `FakeClient` e fica gravado (teste por resultado).
  *Evidência:* `test_merge_is_recorded`, `test_supersede_is_recorded`, `test_branch_is_recorded`, `test_late_event_is_recorded`, `test_new_root_chosen_in_call_2_is_recorded` e `test_all_five_outcomes_in_one_batch` (`decisions` e efeito conferidos).
- [x] Cada regra da §5.5 tem teste de recusa: a `memory` fica `pending`, sem linha em `decisions`, e a recusa traz `id` e regra, sem texto.
  *Evidência:* `test_rule_1_…` (3), `test_rule_2_…` (4 casos), `test_rule_3_…` (5), `test_rule_4_…` (6), `test_rule_5_…` e as quatro conferências da chamada 1 (`test_each_call_1_check_refuses_only_that_memory`); `assert_stays_pending` confere `pending`, sem `decision` e que nenhum `title`, `excerpt` ou texto de `event` aparece na regra.
- [x] Nenhuma `sibling` aparece como candidata (RF-15), inclusive depois de um `merge` que copiou `trigger`s.
  *Evidência:* `test_a_sibling_already_consolidated_is_not_a_candidate`, `test_a_head_that_received_a_merge_of_the_batch_stops_being_a_candidate`, `test_resume_after_a_merge_no_longer_offers_the_merged_head`.
- [x] Retomada: `consolidate_pending` depois de uma queda no meio de um lote aplica só o que faltou.
  *Evidência:* `test_resume_after_a_crash_applies_only_what_is_missing` (2.ª `record_new_root` levanta; a nova chamada decide só a `memory` restante, 1 chamada, 2 linhas em `decisions`).
- [x] Mutação registrada para cada regra de integridade nova (relatada pelo subagente, todas mortas).
  *Evidência:* 65 de 65 mortas (`<rascunho>/e3/mutar_m3_3.py`, saída em `mutacoes_m3_3.txt`); um mutante equivalente descartado.
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%; nenhum teste chama a API.
  *Evidência:* lint e formatação limpos; 893 aprovados, 9 `slow` fora; cobertura 100% (`consolidation/*`, `storage/db.py`, `storage/store.py`); só `FakeClient`, rede bloqueada (`conftest.py` da pasta).

### M3.4 — `consolidate`, `ingest` e `eval` na CLI

Objetivo: a `consolidation` no fluxo principal (RF-07, RF-13, RF-27) e no `eval`.

- [x] **M3.4 aprovado** (13/12/2026, por critérios)

**Submilestones**

- [x] **M3.4.1** — `llm-memory consolidate` (§5.7): saída, códigos 0, 1 e 6, ajuda *`run_consolidate` e `_report_consolidation` em `cli.py`; `tests/test_cli_consolidate.py` (12 testes de `consolidate`), `tests/test_cli.py` ajustado*
- [x] **M3.4.2** — `ingest` consolida depois de gravar; código 6 com o `event` preservado *`run_ingest` com 2.º cliente (modelo da `consolidation`); 6 testes em `test_cli_consolidate.py` e `test_cli_ingest.py` ajustado (26 testes)*
- [x] **M3.4.3** — `eval` com a `consolidation` nova; `minimal_consolidation.py` e testes apagados; `summary.json` com contagens por `outcome` *`evaluation/run.py` (`decisions`, `outcomes`, `refusals`; `flat` com todas as `memory`) e `answer.py` (`_block` próprio); 7 chamadas por pergunta; `tests/evaluation` (113) e `test_cli_eval.py` (29) passam*

**Critérios de aprovação**

- [x] Testes de CLI (rede bloqueada, `FakeClient`) para os três códigos do `consolidate` e para o `ingest` com `consolidation` que falha. *`test_consolidate_decides_…` (0), `test_consolidate_exits_6_on_a_refusal_…` e `…_on_an_llm_error_…` (6), `…_unreadable_dotenv_…`, `…_invalid_model_variable_…` e `test_consolidate_without_credentials_exits_1_…` (1); `test_ingest_exits_6_keeping_the_event_and_heads_when_the_consolidation_is_refused` e `…_llm_fails`; sem credencial na `consolidation`: `test_ingest_without_credentials_in_the_consolidation_exits_1_keeping_the_event`; `linked_by` `ingestion`/`periodic` conferido em `decisions`; nenhuma saída traz texto de `memory`*
- [x] `grep -r minimal_consolidation src tests` sem resultado; testes do `eval` passam com a `consolidation` nova. *`grep` sem resultado (`.pyc` antigos apagados); `test_result_json_has_the_fields_…` (`decisions`, `outcomes`, `refusals`), `test_a_refused_proposal_stays_pending_…`, `test_flat_gets_every_extracted_memory_once_…` e `test_flat_with_the_merged_and_isolated_memories_…`*
- [x] Mutação registrada para cada regra de integridade nova (relatada pelo subagente, todas mortas). *40 de 40 mortas (`<rascunho>/e3/mutar_m3_4.py`, saída em `mutacoes_m3_4.txt`): código 6 no `consolidate` e no `ingest`, `linked_by`, modelo do 2.º cliente, mapeamento de `NO_CREDENTIALS` para 1, `llm_error` do `eval`, `flat` com todas as `memory`*
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%. *lint e formatação limpos; 887 aprovados, 9 `slow` fora; cobertura total 100%*

### M3.5 — Ensaio real e encerramento

Objetivo: a `consolidation` real nas 20 perguntas da E5a, comparada com o achado 22 do PRD da E5a, e o
encerramento da etapa.

- [x] **M3.5 aprovado** (13/12/2026)

**Submilestones**

- [x] **M3.5.1** — `llm-memory eval` nas mesmas 20 perguntas, com a saída fora do repositório; gasto somado *Código 0, 289 s, US$ 0,3153; saída em `<rascunho>/e3/m3_5/saida` (achados 17 a 19)*
- [x] **M3.5.2** — Conferência à mão de todas as decisões diferentes de `new_root`, comparada com os 28 `supersede`s da E5a (20 certos, 5 `merge`, 2 refinamentos, 1 errado) *30 decisões: 27 certas, 0 erradas, 3 discutíveis; `decisoes.md` (achados 20 a 23)*
- [x] **M3.5.3** — `check` em todos os bancos; suíte inteira (com `slow`) em 3.12 e 3.13; busca da credencial *`check` 0 nos 20; 896 aprovados em 3.13 e em 3.12; credencial 0 (achado 24)*

**Critérios de aprovação**

- [x] Gasto total da E3 dentro de D-E3-1. *US$ 0,5371 de US$ 1 (achado 18)*
- [x] Nenhum `pending` restante nos 20 bancos; `check` com código 0 em todos. *depois do `consolidate` nos 3 bancos com recusa (achado 25): `pending` 0 e `check` 0 nos 20*
- [x] Taxa de decisões erradas (conferidas à mão) registrada e não maior que a da E5a (1 de 28); `current` da `succession` registrado ao lado do da E5a (16). *0 de 30 erradas (E5a 1 de 28); `current` 17 contra 16 (achados 19 e 20)*
- [x] Credencial: 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, pasta de saída e `git log --all -p`. *0 em todos os alvos (achado 24)*
- [x] Checklist da §8 completo e assinado pelo responsável. *Aguarda o responsável* *assinado pelo responsável em 13/12/2026*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M3.1 Reconhecimento | E5a; D-E3-1 decidida | 0,5 d |
| M3.2 Esquema v2 e primitivos | M3.1; D-E3-2, D-E3-3 | 0,75 d |
| M3.3 Passos 1–3 e regras | M3.2; D-E3-4, D-E3-5, D-E3-8 | 1 d |
| M3.4 CLI, `ingest` e `eval` | M3.3; D-E3-6, D-E3-7, D-E3-9 | 0,5 d |
| M3.5 Ensaio real e encerramento | M3.4; D-E3-1 | 0,5 d |
| **Total** | | **≈ 3,25 dias úteis** (o PRD mãe estimava 3 d) |

## 8. Definition of Done da E3

- [x] Todos os critérios de M3.1–M3.5 marcados, com evidência. *M3.1 aprovada pelo responsável; M3.2–M3.4 por critérios; M3.5 com todos os critérios atendidos depois do `consolidate` nos 3 bancos (achado 25); critério da M3.1 pendente medido na M3.5*
- [x] Os cinco resultados da §10.2 do PRD mãe são aplicados numa transação cada, com linha em `decisions`; falha em `before_commit` coberta por resultado. *Na `eval` real saíram `merge` (10), `supersede` (20) e `new_root` (272), todos com linha em `decisions`; `branch` e `late_event` só nos sintéticos da M3.1 e nos testes (M3.2, M3.3)*
- [x] `ingest` e `consolidate` deixam a `memory` consolidada ou `pending` com o motivo na saída; nada some em silêncio. *Cumprido (M3.4); no ensaio, as 3 recusas ficaram `pending` com o motivo em `result.json` e o `consolidate` seguinte as decidiu (achado 25)*
- [x] Nenhuma chamada real à API na suíte; gasto real total dentro de D-E3-1. *896 aprovados em 3.13 e 3.12 sem credencial na suíte; ≈ US$ 0,57 de US$ 1 (US$ 0,5371 medidos + até ≈ US$ 0,03 do `consolidate`)*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. *0 ocorrências (achado 24)*
- [x] `evaluation/minimal_consolidation.py` apagado (D-E5a-2). *Apagado na M3.4*
- [x] Documentação suficiente para iniciar a E4 sem contexto adicional (PRDs e WORKLOG; sem README). *PRD da E3 (§2.4) e WORKLOG atualizados*
- [x] Merge e tag realizados; PRD mãe atualizado. *merge `--no-ff` `e503c4f` em `feat/memoria-llm`, tag `e3-consolidation`; PRD mãe v1.30*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E3-1 (D19) | Qual o orçamento de custo real de API para a E3? | M3.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: **US$ 1** para a E3 inteira. Estimativa (achado 9): M3.1 ≈ US$ 0,10 (5 perguntas sem nova extração + 6 cenários sintéticos); M3.5 ≈ US$ 0,30 (20 perguntas, extração, até 2 chamadas de `consolidation` por `event`, leitor e juiz). Gasto somado a cada rodada; rodada interrompida no limite |
| D-E3-2 | Como registrar cada decisão (RNF-06), se o estado final não a conta (achado 2)? | M3.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: tabela `decisions` no SQLite (§5.3), imutável, uma linha por `memory` nova, gravada na mesma transação do efeito. Alternativa: arquivo de *log* — sem mudar o esquema, mas sem garantia de que efeito e registro andam juntos |
| D-E3-3 | O que fazer com bancos v1 (achado 3)? | M3.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). Responsável: não há memória real (só bancos de ensaio). **Proposta**: **sem migração**: o esquema passa a v2 e um banco v1 é recusado com mensagem que manda recriá-lo; os únicos bancos v1 conhecidos são de ensaio (E2, E5a). Alternativa: migração aditiva v1 → v2 ao abrir para escrita, numa transação que só cria `decisions` (≈ 1 função e 3 testes). **Se o responsável já guarda memória real num `LLM_MEMORY_HOME`, a alternativa é a recomendada** |
| D-E3-4 | Quantas chamadas ao LLM e com o quê (achados 4, 6 e 9)? | M3.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: por `event`, até **2** chamadas com o modelo da `consolidation` (Sonnet 5.5, `effort` `low`): a 1.ª com os `title`s de todos os `head`s consolidados (até 5 candidatos por `memory` nova); a 2.ª só com os caminhos dos candidatos, com `excerpts`. Nenhuma chamada sem candidato. Alternativa: 1 chamada com todos os `head`s e `excerpts`, como na E5a — mais barata hoje (≈ 14 `head`s), mas cresce ≈ 2,2 vezes mais rápido com a lista |
| D-E3-5 | Definições operacionais dos cinco resultados | M3.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: as da §5.5: refinamento é `supersede` (§9.3 do PRD mãe); `branch` só a partir de `memory` das `depths` (um `head` nunca vira `previous`, D5); `late_event` só aponta para `memory` das `depths`; relação apenas com um `head` que não é `merge` nem `supersede` vira `new_root`. Revisar com os números da M3.1 |
| D-E3-6 (D9) | Como o `ingest` dispara a `consolidation` (RF-07)? | M3.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: **sempre**, logo depois de gravar, consolidando todos os `pending` por ordem de `event` (`linked_by = ingestion`). Detectar “modificação explícita” pediria outra classificação do LLM, com custo e um ponto de erro a mais; a E5a consolidou todo `event` a US$ 0,0043 |
| D-E3-7 (D21) | Como a `consolidation` periódica é disparada? | M3.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: comando `llm-memory consolidate`, sem agendador; consolidar ao iniciar o `serve` fica para a E4 |
| D-E3-8 | O que acontece com proposta recusada ou erro do LLM? | M3.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: a `memory` fica `pending`, sem linha em `decisions`; a recusa sai em `stderr` (`id` e regra) e o comando termina com código **6**; `consolidate_pending` para no `event` da recusa para manter a ordem. A próxima `consolidation` decide de novo, já com o estado novo. Alternativa: transformar a recusa em `new_root` — esconderia o erro (CLAUDE.md) |
| D-E3-9 (D-E5a-2) | O que fazer com a consolidação mínima e o `eval`? | M3.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: apagar `minimal_consolidation.py` e seus testes; o `eval` usa a `consolidation` nova; `summary.json` passa a ter contagens por `outcome`. O ensaio da M3.5 é o próprio `eval` |
| D-E3-10 | Uma `memory` que refina um `head` que continua verdadeiro (“está na página 220 de Dune” × “está lendo Dune”) supera o `head` ou vira `new_root` (achados 10 a 12)? Altera D-E3-5 (“refinamento é `supersede`”) | M3.3 | **Retirada em 13/12/2026** (3.ª rodada, achado 16): a pedido do responsável (“sim, rode a terceira rodada só com a correção”), a correção do *prompt* sem mudar a regra eliminou os `supersede`s de detalhe e manteve o refinamento como `supersede`; D-E3-5 fica como decidida. **Proposta**: **`new_root`**, com o *prompt* da 2.ª rodada (§5.5): `supersede` só quando o `head` deixa de ser verdadeiro como está. Nas 5 perguntas da E5a: 9 `supersede`s errados de detalhe a menos, 1 `supersede` certo perdido (`031748ae`) e o refinamento fica na `surface` ao lado do `head`; o ganho da sucessão (achado 23 do PRD da E5a) vem de mudanças de valor, que continuam `supersede`. Alternativa: manter D-E3-5 e medir uma 3.ª variante do *prompt* que separe “o mesmo fato, mais específico” de “detalhe de um plano maior” (≈ US$ 0,07) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| O LLM liga `memory` erradas (R1), agora com cinco resultados em vez de um | Regras no código (§5.5); registro em `decisions` para auditoria; conferência à mão na M3.1 e na M3.5 |
| `branch` e `late_event` quase não aparecem nos dados reais (achado 7) | Cenários sintéticos na M3.1 e testes por resultado na M3.3; medição maior na E5b |
| A lista de `title`s cresce além do contexto (R3) | Só `title`s no passo 1 (achado 6); filtro na E4 (D17) |
| Recusas repetidas deixam `memory` `pending` para sempre | Código 6 e contagem em toda execução; proporção de recusas medida na M3.1 e na M3.5 |
| Gasto acima do orçamento | Soma por rodada e parada no limite (D-E3-1); suíte sem API (RNF-02) |
| Mudança de esquema invalida bancos de ensaio | D-E3-3 decidida antes da M3.2 |
