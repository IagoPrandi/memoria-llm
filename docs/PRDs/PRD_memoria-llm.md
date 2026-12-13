# PRD — memoria-llm: memória de longo prazo para agentes LLM

| Campo | Valor |
|---|---|
| Versão | 1.9 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| Status | **Aprovado** em 11/12/2026 pelo responsável; E0 concluída (12/12/2026); E1: PRD v1.0 e M1.1 aprovados (13/12/2026), em implementação |
| Repositório | Local, `gestao-projetos/memoria-llm`, sem remoto — branch de trabalho `feat/memoria-llm` |
| Escopo de código | `src/llm_memory/`, `tests/` |

**Histórico:** v0.1 diagnóstico, arquitetura e plano por macroetapas (a partir da sessão de desenho de 09 a 11/12/2026) · v0.2 decisão do responsável: D18 (Haiku na extração, Sonnet na `consolidation`) · v0.3 decisões do responsável: D23 (testes locais, sem remoto) e D24 (`uv`, `ruff`, `pytest`, Python 3.12+) · v1.0 aprovado pelo responsável em 11/12/2026 · v1.1 E0: PRD em rascunho · v1.2 E0: M0.1 entregue (PRD v0.3) · v1.3 E0: PRD v1.0 e M0.1 aprovados · v1.4 E0: M0.2 aprovada por critérios · v1.5 E0: M0.3 aprovada por critérios (D-E0-7: CLI em inglês) · v1.6 E0 concluída (merge `24d03c4`, tag `e0-fundacao`); desvios em §13.4 · v1.7 E1: PRD em rascunho (propõe alterar §12.2 e §12.3 por D-E1-1; ainda não aplicado a este documento) · v1.8 E1: PRD v0.2 revisado (propõe também alterar §9.3 e §10.2 por D-E1-9 e D-E1-10; ainda não aplicado) · v1.9 E1: PRD v1.0 e M1.1 aprovados; D-E1-1 a D-E1-10 decididas; desvios da E1 em §13.4

---

## Sumário

1. Contexto e problema
2. Objetivos e métricas de sucesso
3. Não-objetivos
4. Usuários e casos de uso
5. Diagnóstico do estado atual
6. Fontes de dados / insumos
7. Requisitos funcionais
8. Requisitos não funcionais
9. Arquitetura proposta
10. `consolidation`
11. Leitura
12. Integridade e `recovery`
13. Plano de implementação — macroetapas
14. Riscos e mitigação
15. Decisões
16. Referências

Convenção de idioma: o texto é em português; termos da arquitetura, ferramentas, campos, tabelas e
títulos de memórias são em inglês e aparecem em `código` (D14).

---

## 1. Contexto e problema

Um agente LLM perde o que aprendeu ao fim de cada sessão. As soluções de memória existentes
resolvem parte do problema e criam outras:

1. **Fato obsoleto ao lado do vigente:** quando um fato muda, a busca traz a versão antiga e a
   nova juntas, e o LLM nem sempre escolhe a vigente (M1).
2. **Manutenção que degrada:** memórias mantidas pelo próprio agente perdem precisão nas
   atualizações de conhecimento (M2).
3. **Histórico perdido:** soluções que sobrescrevem ou apagam o fato antigo não conseguem
   responder "por que mudou?" nem "o que era antes?" (M3).
4. **Busca por similaridade:** *embeddings* aproximam frases com negação oposta e não distinguem
   "trata do mesmo assunto" de "responde à mesma pergunta" (M4).
5. **Ligações de versão erradas:** quando um LLM decide que um fato substitui outro, um erro
   corrompe a cadeia sem que ninguém perceba (M5).

**Problema central:** dar a um agente LLM uma memória que entregue o estado vigente primeiro,
guarde o histórico e o motivo de cada fato sem carregá-los à toa, e que se mantenha consistente
quando os fatos mudam.

## 2. Objetivos e métricas de sucesso

| # | Objetivo | Métrica / critério |
|---|---|---|
| O1 | **Estado vigente primeiro** | Em perguntas de atualização de conhecimento, a resposta usa a `memory` vigente; taxa de resposta obsoleta medida na E5 contra a alternativa simples, meta numérica em D22 |
| O2 | **Histórico e motivo rastreáveis** | De qualquer `head` se chega à raiz da árvore e a todos os `event`s de cada `memory`; verificação de integridade com 0 ligações quebradas |
| O3 | **Leitura sob demanda** | `list_heads()` entrega só `id` e `title`; cada ferramenta entrega um nó e seus ponteiros, nunca o conteúdo dos vizinhos (D6) |
| O4 | **Consistência sob falha** | Queda em qualquer passo da gravação ou da saída da `surface` deixa um estado que a `recovery` corrige; testado por injeção de falha em cada passo |
| O5 | **Custo conhecido** | Custo de API por `event` ingerido e por `consolidation` medido e registrado na E5 |

## 3. Não-objetivos

- Busca por *embeddings* ou banco vetorial (D7).
- Uso por vários usuários ou servidor remoto; o uso é local, um processo (D15).
- Edição humana dos arquivos de memória (D15).
- Banco de grafo dedicado (Neo4j, FalkorDB, Kuzu): as ligações são uma árvore simples (§9.3).
- Implementar os objetos da metodologia de gestão em `gestao-projetos/metodologia_memoria_projetos`;
  o projeto é independente (D16).
- Interface gráfica.

## 4. Usuários e casos de uso

| Usuário | Caso de uso |
|---|---|
| Agente LLM (cliente MCP) | Consulta a memória pelas ferramentas de leitura e registra `event`s novos |
| Responsável (operador) | Roda a `consolidation` periódica, a verificação de integridade e a avaliação pela CLI |

- **UC1 – Registrar um `event`:** o agente envia o texto de um acontecimento; o sistema guarda o
  `event` completo e cria uma ou mais `memory` `pending`.
- **UC2 – Responder com o estado vigente:** o agente lê os `title`s em `list_heads()`, abre só a
  `memory` relevante e responde.
- **UC3 – Ver o histórico:** a partir de um `head`, o agente segue `previous` um salto por vez.
- **UC4 – Saber o motivo:** o agente abre os `trigger`s de uma `memory` e, se precisar, o `event`
  completo.
- **UC5 – Consolidar:** novas `memory` encontram seu lugar nas árvores (`merge`, `supersede`,
  `branch`, `late event`, `new root`).
- **UC6 – Recuperar após falha:** ao iniciar, o sistema corrige estados intermediários.

## 5. Diagnóstico do estado atual

### 5.1 Fluxo atual (reconstruído a partir do código)

Não há sistema nem código anterior: o projeto começa do zero. A arquitetura vem da sessão de
desenho de 09 a 11/12/2026, registrada nas decisões D1–D16 (§15).

### 5.2 O que funciona bem e deve ser preservado

Nas soluções pesquisadas, três ideias se mostraram úteis e foram adotadas:

- marcar um fato como superado em vez de apagá-lo (Graphiti, *Memory of Memory*);
- guardar a origem de cada fato (episódios do Graphiti);
- leitura progressiva, como a descoberta de *skills*: primeiro nomes, depois conteúdo.

### 5.3 Problemas encontrados (com evidência)

**Memória de agentes (M)**

| ID | Problema | Evidência | Impacto |
|---|---|---|---|
| M1 | Fato antigo e correção recuperados juntos; o LLM escolhe errado | *When Retrieval Is Not Enough*, arXiv 2610.36308 (preprint, não revisado) | Resposta desatualizada |
| M2 | Memória mantida pelo agente perde acurácia nas atualizações: 92% → 77% no subconjunto *knowledge update* do LongMemEval | *Supersede*, arXiv 2606.27472 (preprint, não revisado) | Manutenção é o gargalo, não a compreensão |
| M3 | Atualização por sobrescrita perde a linhagem; o Mem0 2.0 passou a só acrescentar, sem sucessão | Mem0, arXiv 2504.19413; notas sobre o Mem0 2.0 (abril de 2026) | Sem "o que era antes" nem "por quê" |
| M4 | *Embeddings* aproximam frases com negação oposta; similaridade não equivale a "mesma pergunta" | Análise do desenho, sem medição neste projeto | Consolidação e busca erram em silêncio |
| M5 | Ligações de versão inferidas por LLM, sem precisão medida; cadeias não se formam com extrator fraco | *Agent Zero Memory*, arXiv 2608.29606; *Memory of Memory*, arXiv 2609.25054 (preprints) | Cadeia corrompida sem aviso |
| M6 | Kuzu, banco de grafo embutido, foi arquivado em 10/2025; o Graphiti marcou o suporte como obsoleto | The Register (14/10/2025); PyPI `graphiti-core` 0.29.3 | Dependência de grafo é risco de manutenção |

## 6. Fontes de dados / insumos

| Insumo | Origem | Situação |
|---|---|---|
| `event`s | Texto enviado pelo agente (ferramenta `ingest_event`) ou pela CLI | A definir o formato na E2 |
| LLM para `ingestion` e `consolidation` | API da Anthropic (SDK oficial em Python) | Haiku 5.5 na extração de `title`s e `trigger`s, Sonnet 5.5 na `consolidation` (D18); custo real com orçamento em D19 |
| Avaliação | LongMemEval (*knowledge update*), MemoryAgentBench (*FactConsolidation*) | Não verificados neste projeto; conferir licença e formato na MN.1 da E5 |

## 7. Requisitos funcionais

### 7.1 `ingestion` (`llm_memory.ingestion`)

- **RF-01** Todo `event` é guardado completo no SQLite: `text`, `occurred_at`, `source`,
  `received_at` (D3). `occurred_at` e `received_at` são metadados e não entram em nenhuma decisão
  (D10).
- **RF-02** O LLM extrai de 1 a N `memory` de cada `event`; cada uma tem um `title` em inglês, frase
  simples com sujeito, verbo e objeto, que se sustenta sozinho (D1, D14).
- **RF-03** Cada `memory` tem, por `event`, um `trigger`: a lista dos `excerpts` literais do
  `event` que justificam o `title`, escolhidos pelo LLM (D2).
- **RF-04** O código confere que cada `excerpt` aparece literalmente no texto do `event`; se algum
  não aparecer, pede nova seleção ao LLM, até o limite de D20.
- **RF-05** Cada `memory` nova vira um `head` `pending` (`consolidated: false`) em `heads/`.
- **RF-06** `collision`: se já existe arquivo com o mesmo `title`, a `memory` nova é gravada com
  sufixo no nome e o campo `collides_with`, e a `consolidation` a trata primeiro (D13).
- **RF-07** `event` que modifica algo de forma explícita dispara a `consolidation` já na
  `ingestion` (D9).

### 7.2 `consolidation` (`llm_memory.consolidation`)

- **RF-08** Passo 1: o LLM compara o `title` novo com os `title`s dos `head`s.
- **RF-09** Passo 2: para cada `head` relacionado, uma consulta traz o caminho até a raiz, e o LLM
  identifica onde a `memory` nova se encaixa.
- **RF-10** Passo 3: o LLM compara os `trigger`s ou os `event`s para decidir o resultado.
- **RF-11** Resultados e efeitos (§10.2): `merge`, `supersede`, `branch`, `late event`,
  `new root`.
- **RF-12** `title coincidence`: títulos iguais sem relação levam o LLM a renomear uma das
  `memory` (D13).
- **RF-13** A `consolidation` roda na `ingestion` (RF-07), periodicamente (D21) e na leitura
  (RF-21).
- **RF-14** Toda ligação registra quem a criou em `linked_by` (`ingestion`, `read`, `periodic`).
- **RF-15** A `consolidation` nunca liga por `supersede` `memory` que são `siblings` (mesmo
  `event`).

### 7.3 Armazenamento (`llm_memory.storage`)

- **RF-16** `head`s ficam em `.md` numa única pasta `heads/`; nome do arquivo = `title`; o `title`
  também fica no arquivo (D8).
- **RF-17** `memory` `superseded` e `isolated`, `event`s e `trigger`s ficam no SQLite (D8).
- **RF-18** Toda ligação usa `id` estável, válido nos `.md` e no SQLite.
- **RF-19** Saída da `surface` em ordem fixa, e `recovery` na inicialização (§12).
- **RF-20** Imutabilidade (§12.1).

### 7.4 Leitura e servidor MCP (`llm_memory.read`, `llm_memory.mcp_server`)

- **RF-21** Se o agente abre uma `memory` `pending`, ela é consolidada antes de ser entregue; se
  sair da `surface`, não é entregue (D9).
- **RF-22** `list_heads()` devolve `id` e `title` de cada `head`.
- **RF-23** `open_memory(id)` devolve os `trigger`s de cada `event` e os ponteiros para os `event`s
  e para a `previous`.
- **RF-24** `open_event(id)` devolve `text`, `occurred_at`, `source` e os `title`s das `siblings`.
- **RF-25** Um servidor MCP local expõe `list_heads`, `open_memory`, `open_event` e
  `ingest_event`.
- **RF-26** Uma `memory` nunca expõe os outros sucessores da sua `previous` (D6).

### 7.5 Operação (`llm_memory.cli`)

- **RF-27** CLI com `ingest`, `consolidate` (periódica), `check` (integridade) e `serve` (MCP).
- **RF-28** `check` lista ligações quebradas, `.md` duplicados no SQLite e `pending` sem
  `trigger`, sem alterar nada.

## 8. Requisitos não funcionais

| ID | Requisito |
|---|---|
| RNF-01 | **Local:** um processo, Windows como plataforma principal; Python e SQLite da biblioteca padrão |
| RNF-02 | **Sem custo em teste:** a suíte usa um cliente LLM falso; nenhum teste chama a API |
| RNF-03 | **Segredos:** a chave da API vem de variável de ambiente e nunca aparece em log, arquivo ou histórico |
| RNF-04 | **Nomes de arquivo:** `title` vira nome de arquivo válido no Windows (caracteres proibidos, maiúsculas e minúsculas equivalentes, tamanho máximo) sem perder a `collision` |
| RNF-05 | **Desempenho:** `list_heads()` em até 1 s com 5.000 `head`s |
| RNF-06 | **Rastreabilidade:** cada decisão da `consolidation` é registrada com resultado, `memory` envolvidas e `linked_by` |
| RNF-07 | **Idioma:** termos, ferramentas, campos e `title`s em inglês; `excerpts` no idioma do `event` |
| RNF-08 | **Testes:** cada regra com teste nomeado e mutação registrada (skill prd-etapas, §7) |

## 9. Arquitetura proposta

### 9.1 Fluxo

```mermaid
flowchart LR
  A[Agente / CLI] -->|ingest_event| I[ingestion]
  I -->|event, triggers| DB[(SQLite: depths)]
  I -->|pending head| H[heads/*.md: surface]
  H --> C[consolidation]
  DB --> C
  C -->|merge, supersede, branch, new root| H
  C -->|superseded, isolated| DB
  A -->|list_heads, open_memory, open_event| R[read]
  R --> H
  R --> DB
  R -->|pending escolhida| C
```

### 9.2 Organização de pastas

```text
memoria-llm/
├── pyproject.toml
├── src/llm_memory/
│   ├── storage/        heads .md, SQLite, ids, recovery
│   ├── ingestion/      extração, verificação de excerpts, collision
│   ├── consolidation/  passos 1–3, resultados, rename, merge
│   ├── read/           list_heads, open_memory, open_event
│   ├── llm.py          cliente da API e cliente falso para testes
│   ├── mcp_server.py
│   └── cli.py
├── tests/
├── docs/PRDs/
└── WORKLOG.md
```

Os dados ficam fora do repositório, numa pasta definida por variável de ambiente, com `heads/` e
`memory.db`.

### 9.3 Modelo de dados

**Ligações** (D4, D5): `event` ⇅ `memory` (origem; `memory` que compartilham um `event` são
`siblings`) e `memory` → `previous` (a que torna a outra obsoleta, ou a refina, aponta para ela).
As `memory` formam árvores: no máximo uma `previous`, vários sucessores; `head`s são as folhas.

**`head`** (`heads/<title>.md`):

```markdown
---
id: 87
title: Ana lives in Santos.
previous: 42
events: [31, 58]
consolidated: true
---
## Event 31
- Ana contou que estava cansada da cidade
- decidiu se mudar para Santos
```

O corpo é cópia dos `trigger`s; a referência é a tabela `triggers`.

**`events`**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER PK | Identificador estável |
| `text` | TEXT | Texto completo |
| `occurred_at` | TEXT | Quando aconteceu (metadado) |
| `source` | TEXT | Origem (conversa, documento) |
| `received_at` | TEXT | Quando chegou (metadado) |

**`memories`** (`superseded` e `isolated`)

| Coluna | Tipo | Descrição |
|---|---|---|
| `id` | INTEGER PK | O mesmo `id` que a `memory` tinha como `head` |
| `title` | TEXT | Frase em inglês |
| `previous_id` | INTEGER | Ligação → `previous`; indexada |
| `isolated` | INTEGER | 1 para `late event` |
| `linked_by` | TEXT | `ingestion`, `read` ou `periodic` |

**`triggers`** (ligação `event` ⇅ `memory`, inclusive dos `head`s)

| Coluna | Tipo | Descrição |
|---|---|---|
| `event_id` | INTEGER | PK composta |
| `memory_id` | INTEGER | PK composta |
| `excerpts` | TEXT | Lista JSON de trechos literais |

## 10. `consolidation`

### 10.1 Passos

1. Comparar o `title` novo com os `title`s dos `head`s (`collision` primeiro).
2. Para cada `head` relacionado, trazer o caminho até a raiz.
3. Comparar os `trigger`s ou `event`s e decidir.

### 10.2 Resultados

| Resultado | Efeito | Onde fica a `memory` nova |
|---|---|---|
| Trata da mesma coisa que o `head` H (título igual ou não) | `merge`: o `event` passa a ser de H; H mantém `id` e `title`; o `.md` novo é apagado | `surface` (H) |
| Torna H obsoleto | `supersede`: aponta para H; H desce para as `depths` | `surface` |
| Relacionada, sem tornar nada obsoleto | `branch` a partir da `memory` mais específica do caminho | `surface` |
| Corresponde a uma `memory` antiga que já existe | `late event`, sem ligação com a árvore | `depths`, `isolated` |
| Sem relação | `new root` | `surface` |

`title coincidence`: títulos iguais sem relação → o LLM renomeia uma das duas e a `consolidation`
segue.

## 11. Leitura

| Ferramenta | Devolve | Fonte |
|---|---|---|
| `list_heads()` | `id` e `title` de cada `head` | Campo `title` de cada `.md` |
| `open_memory(id)` | `trigger`s por `event`, ponteiros para `event`s e `previous` | `.md` ou SQLite |
| `open_event(id)` | `text`, `occurred_at`, `source`, `title`s das `siblings` | SQLite |
| `ingest_event(text, occurred_at, source)` | `id`s do `event` e das `memory` criadas | — |

`memory` `isolated` não são alcançadas pelas ferramentas de leitura (D25).

## 12. Integridade e `recovery`

### 12.1 Imutabilidade

- `memory` nas `depths` nunca mudam; `event`s e `trigger`s nunca mudam.
- Um `head` muda só ao passar de `pending` para `consolidated`, ao ser renomeado por
  `title coincidence` e ao receber um `event` por `merge`.

### 12.2 Saída da `surface` (`superseded` ou `isolated`)

1. Insere a `memory` no SQLite e confirma a transação.
2. Grava o `.md` novo, se houver.
3. Apaga o `.md` antigo.

### 12.3 `recovery`

Na inicialização, todo `.md` cujo `id` já esteja no SQLite é apagado. A concorrência é coberta
pela transação do SQLite (processo único, RNF-01).

## 13. Plano de implementação — macroetapas

### 13.1 Visão geral

```mermaid
flowchart LR
  E0[E0 Fundação] --> E1[E1 Armazenamento]
  E1 --> E2[E2 Ingestion]
  E2 --> E3[E3 Consolidation]
  E3 --> E4[E4 Leitura e MCP]
  E4 --> E5[E5 Avaliação]
```

| # | Macroetapa | Pergunta que responde | Entregáveis principais | Critério de saída | Esforço |
|---|---|---|---|---|---|
| **E0** | **Fundação** | “Consigo rodar o projeto do zero nesta máquina?” | `pyproject.toml`, pacote `llm_memory`, CLI esqueleto, configuração por variável de ambiente, lint, formatação, pytest | Ambiente recriado do zero e suíte vazia passando com lint limpo | 1 d |
| **E1** | **Armazenamento** | “Os dados sobrevivem a qualquer queda sem ficar inconsistentes?” | SQLite (`events`, `memories`, `triggers`), `head` `.md`, `id`s, nomes de arquivo (RNF-04), saída da `surface`, `recovery`, `check` | Injeção de falha em cada passo de §12.2 seguida de `recovery` deixa `check` sem problemas (O4) | 3 d |
| **E2** | **Ingestion** | “Um `event` vira `memory` com `trigger`s literais?” | Cliente LLM (real e falso), extração, verificação de `excerpts`, `collision`, `ingest` na CLI | `event`s de teste viram `pending` com `excerpts` conferidos; ensaio real dentro do orçamento (D19) | 3 d |
| **E3** | **Consolidation** | “`memory` novas encontram seu lugar na árvore?” | Passos 1–3, os cinco resultados, `rename`, `merge`, consolidação explícita e periódica, registro das decisões | Cada resultado de §10.2 coberto por teste com o cliente falso; ensaio real registrado | 4 d |
| **E4** | **Leitura e MCP** | “Um agente consegue usar a memória?” | `list_heads`, `open_memory`, `open_event`, `ingest_event`, consolidação na leitura, servidor MCP | Um cliente MCP conecta, registra um `event` e lê o histórico de um `head` | 3 d |
| **E5** | **Avaliação** | “A memória responde com o estado vigente melhor que a alternativa simples?” | Harness de avaliação, comparação com memória plana, custo por `event` | O1 e O5 medidos e registrados; meta de D22 atingida ou desvio explicado | 3 d |

### 13.2 Sequência e paralelismo

- **Caminho crítico:** E0 → E1 → E2 → E3 → E4 → E5.
- **Em paralelo:** nenhum previsto. A parte só de leitura da E4 depende apenas da E1, mas a
  consolidação na leitura (RF-21) depende da E3; separar a E4 em duas fica para o PRD dela.

### 13.3 Marcos de valor

| Marco | Ao fim de | Valor entregue |
|---|---|---|
| Base confiável | E1 | Armazenamento que não fica inconsistente |
| Memória que aprende | E3 | `event`s viram árvores consolidadas |
| Memória utilizável | E4 | Agente usa a memória por MCP |
| Resultado medido | E5 | Evidência de que o estado vigente vem primeiro |

### 13.4 Situação das etapas

| Etapa | Situação (13/12/2026) | Onde |
|---|---|---|
| PRD mãe | **Aprovado** v1.0 (11/12/2026) | Este arquivo, WORKLOG |
| E0 | **Concluída** (12/12/2026): PRD v1.3, M0.1 a M0.4 aprovadas, Definition of Done assinada; merge `24d03c4` em `feat/memoria-llm`, tag `e0-fundacao` | [PRD-E0-fundacao.md](PRD-E0-fundacao.md) |
| E1 | **Em implementação** (13/12/2026): PRD v1.0 e M1.1 (reconhecimento, achados 1 a 22) aprovados pelo responsável; M1.2 a M1.6 aprovadas por critérios; D-E1-1 a D-E1-13 decididas; próxima: M1.7 (ensaio de falha e encerramento) | [PRD-E1-armazenamento.md](PRD-E1-armazenamento.md) |
| E2–E5 | Não iniciadas | — |

**Desvios da E1 em relação a este PRD** (aprovados com o PRD da E1 em 13/12/2026; o texto das seções citadas é reescrito no encerramento da E1):
- §12.2 e §12.3: a saída da `surface` grava um registro de intenção (`pending_exits`) na mesma transação que insere a `memory` no SQLite, e o `recovery` termina só o que está registrado, sem varrer os `head`s; a regra “apagar todo `.md` cujo `id` está no SQLite” vira a varredura opcional `recover(full_scan=True)` (D-E1-1; achado 17 da E1: a ordem atual perde a ligação `previous`).
- §9.3: tabelas novas `memory_ids` (alocador único de `id`s, D-E1-3), `pending_creates` (criação de `head` com registro de intenção, D-E1-9) e `pending_exits`; coluna nova `memories.merged_into` (D-E1-10); o `head` ganha os campos opcionais `linked_by` e `collides_with` (D-E1-5).
- §10.2: no `merge`, a `memory` nova vai para `memories` com `merged_into`, seus `trigger`s são copiados para o `head` de destino, e o `.md` dela é apagado como terceira saída da `surface` (D-E1-10).
- RF-28: o `check` verifica 17 problemas, não 3 (§5.9 do PRD da E1).
- `LLM_MEMORY_HOME` limitada a 120 caracteres (D-E1-4).
- RF-16 (“nome do arquivo = `title`”): o nome é o `title` em minúsculas, com espaço trocado por `-`, caracteres proibidos por `_` e corte em 100 unidades UTF-16; o `title` exato fica no arquivo (D-E1-4, D-E1-13).

**Desvios da E0 em relação a este PRD:**
- Toda a saída da CLI é em inglês (D-E0-7, decidida pelo responsável); o PRD mãe não fixava o idioma.
- `config.load()` acha a raiz do repositório pelo primeiro ancestral com `pyproject.toml` e falha com erro claro se não achar (numa instalação fora do clone, a CLI sai com código 1); o PRD mãe não dizia como a raiz seria descoberta (§9.2).
- Python gerenciado pelo `uv` (3.13 em `.python-version`; suíte também em 3.12), em vez do Python da Microsoft Store (D-E0-1).
- Duração: ≈ 1 dia, como estimado.

## 14. Riscos e mitigação

| ID | Risco | Prob. | Impacto | Mitigação |
|---|---|---|---|---|
| R1 | A `consolidation` liga `memory` erradas (M5) | Média | Alto | `linked_by` para auditoria; testes por resultado; medição na E5 |
| R2 | Custo de API acima do esperado | Média | Médio | Cliente falso nos testes; orçamento decidido (D19); custo medido (O5) |
| R3 | A lista de `title`s cresce além do que cabe no contexto | Média | Médio | Medir na E4; filtro só se necessário (D17) |
| R4 | Queda entre gravar no SQLite e nos `.md` | Baixa | Alto | Ordem fixa (§12.2), `recovery`, testes de injeção de falha |
| R5 | Restrições de nome de arquivo do Windows (caracteres, maiúsculas, tamanho) | Alta | Médio | Normalização do nome que preserva a `collision` (RNF-04), testada na E1 |
| R6 | O LLM parafraseia em vez de copiar os `excerpts` | Média | Médio | Verificação literal e nova tentativa (RF-04, D20) |
| R7 | As evidências M1, M2 e M5 vêm de preprints não revisados | Média | Baixo | Tratadas como indício; a E5 mede neste projeto |

## 15. Decisões

**Tomadas** (sessão de desenho de 09 a 11/12/2026)

| # | Decisão | Data | Efeito no PRD |
|---|---|---|---|
| D1 | `memory` = `title` (frase sujeito-verbo-objeto escrita pelo LLM, que se sustenta sozinha) + `trigger`s | 11/12/2026 | RF-02, §9.3 |
| D2 | `trigger` = lista de trechos literais do `event` escolhidos pelo LLM, conferidos pelo código; podem estar espalhados pelo texto | 11/12/2026 | RF-03, RF-04 |
| D3 | O `event` é guardado completo e sempre ligado às suas `memory` | 11/12/2026 | RF-01, §9.3 |
| D4 | Um único tipo de ligação; o sentido dá o significado: `event` ⇅ `memory`, `memory` → `previous` | 11/12/2026 | §9.3 |
| D5 | As `memory` formam árvores: no máximo uma `previous`, vários sucessores; `head`s são as folhas | 11/12/2026 | §9.3, RF-11 |
| D6 | Cada nó entrega só a si mesmo e seus ponteiros; leitura um salto por vez | 11/12/2026 | RF-22–RF-26, O3 |
| D7 | Leitura como descoberta de *skills*: o LLM lê os `title`s e escolhe; sem *embeddings* | 11/12/2026 | §3, §11 |
| D8 | `head`s em `.md` (nome do arquivo = `title`, `title` também no arquivo); `superseded`, `isolated`, `event`s e `trigger`s no SQLite; migrar tudo ao SQLite pode vir depois | 11/12/2026 | RF-16, RF-17 |
| D9 | `consolidation` na `ingestion` (modificação explícita), periódica e na leitura | 11/12/2026 | RF-07, RF-13, RF-21 |
| D10 | Antigo e novo são relações entre `memory`, não datas; datas são só metadados | 11/12/2026 | RF-01, §10 |
| D11 | `late event` (corresponde a uma `memory` antiga que já existe) vai `isolated` para as `depths` | 11/12/2026 | §10.2 |
| D12 | `merge` quando duas `memory` tratam da mesma coisa, com título igual ou não; o `head` mantém `id` e `title`; os `event`s ficam separados | 11/12/2026 | §10.2, `triggers` |
| D13 | `collision` de títulos é sinal de confluência; `title coincidence` leva a renomear uma das duas | 11/12/2026 | RF-06, RF-12 |
| D14 | Termos, ferramentas, campos e `title`s em inglês | 11/12/2026 | RNF-07 |
| D15 | Uso local, um processo; ninguém edita os arquivos à mão | 11/12/2026 | §3, RNF-01 |
| D16 | Python; servidor MCP local + API da Anthropic; projeto independente da metodologia de gestão, na pasta `gestao-projetos/memoria-llm` | 11/12/2026 | §6, §9.2 |
| D18 | Modelos configuráveis; padrão Claude Haiku 5.5 (`claude-haiku-5-5`) para extrair `trigger`s e escrever `title`s, Claude Sonnet 5.5 (`claude-sonnet-5-5`) para a `consolidation`. Proposta original (Sonnet 5.5 nas duas) **decidida em 11/12/2026 com a variante do responsável** | 11/12/2026 | §6, E2, E3 |
| D23 | Sem remoto e sem CI por ora; a suíte roda localmente no Windows. **Decidido em 11/12/2026** (responsável confirmou a proposta) | 11/12/2026 | E0, RNF-01 |
| D24 | Ambiente com `uv`, `ruff` (lint e formatação), `pytest` e Python 3.12 ou superior. **Decidido em 11/12/2026** (responsável confirmou a proposta) | 11/12/2026 | E0 |

**Em aberto**

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D17 | Como filtrar a lista de `title`s quando ela crescer? | E4 | **Proposta**: medir tokens e tempo na E4; filtro só acima de 3.000 `head`s ou 40 mil tokens |
| D19 | Qual o orçamento de custo real de API para ensaios e avaliação? | E2 | **Proposta**: o responsável define um valor na MN.1 da E2; nenhum gasto antes disso |
| D20 | Quantas novas tentativas quando um `excerpt` não é literal? | E2 | **Proposta**: 2; depois, a `memory` não é criada e o caso é registrado |
| D21 | Como a `consolidation` periódica é disparada? | E3 | **Proposta**: comando `consolidate` na CLI e ao iniciar o servidor MCP; sem agendador |
| D22 | Qual a meta numérica do O1? | E5 | **Proposta**: definir depois de medir a alternativa simples na MN.1 da E5 |
| D25 | As `memory` `isolated` precisam de alguma ferramenta de acesso? | E4 | **Proposta**: não por ora, coerente com ficarem abaixo de tudo; reavaliar na E5 |

## 16. Referências

- Metodologia de gestão (projeto separado): `../metodologia_memoria_projetos/00_README.md`.
- Graphiti / Zep: <https://github.com/getzep/graphiti>.
- Mem0: <https://www.arxiv.org/pdf/2504.19413>.
- *Supersede*: <https://arxiv.org/pdf/2606.27472>.
- *When Retrieval Is Not Enough*: <https://arxiv.org/html/2610.36308v1>.
- *Memory of Memory*: <https://arxiv.org/pdf/2609.25054>.
- *Agent Zero Memory*: <https://arxiv.org/pdf/2608.29606>.
- Kuzu arquivado: <https://www.theregister.com/2025/10/14/kuzudb_abandoned/>.
- pgvector 0.8.0 (alternativa descartada): <https://www.postgresql.org/about/news/pgvector-0.8.0-released-2952/>.
