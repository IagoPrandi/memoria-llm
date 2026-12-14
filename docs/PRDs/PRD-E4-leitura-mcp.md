# PRD E4 — Leitura e MCP

| Campo | Valor |
|---|---|
| Versão | 1.1 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E4** (§13.1), requisitos RF-22 a RF-26 (§7.4), RF-27 (só `serve`, §7.5), RNF-01 a RNF-03, RNF-05, RNF-07, RNF-08, risco R3, decisões D6, D7, D15, D17, D19, D21, D25 |
| Pré-requisitos | E0, E1, E2, E5a e E3 concluídas (tags `e0-fundacao`, `e1-armazenamento`, `e2-ingestion`, `e5a-medicao-antecipada`, `e3-consolidation`) |
| Branch | `e4/leitura-mcp`, criada a partir de `feat/memoria-llm` (tag `e4-leitura-mcp` no commit de merge) |
| Status | **E4 concluída** (13/12/2026): M4.5 aprovada e Definition of Done assinada pelo responsável (“aprovado, DoD assinada, pode fazer merge e tag”); merge `c777cdc` em `feat/memoria-llm` e tag `e4-leitura-mcp`. Antes: **M4.5 entregue** (13/12/2026). |

---

## Sumário

1. Objetivo
2. Contexto (estado atual relevante)
3. Escopo
4. Princípios
5. Especificação técnica
6. Rastreabilidade com o PRD mãe
7. Milestones, submilestones e critérios de aprovação
8. Definition of Done da E4
9. Decisões
10. Riscos

---

## 1. Objetivo

Responder à pergunta da E4: **“Um agente consegue usar a memória?”**

A E2 grava `event`s e `memory`; a E3 as coloca na árvore (`merge`, `supersede`, `branch`,
`late_event`, `new_root`). Hoje só a CLI escreve, e nada lê: o pacote `read/` está vazio e
`llm-memory serve` devolve “not implemented”. Falta o lado do agente: ler os `title`s, abrir uma
`memory`, seguir a `previous` um salto por vez (D6) e registrar conversas novas. Ao fim deste PRD:

```
llm-memory serve     # servidor MCP local (stdio) com list_heads, open_memory, open_event e ingest_event
```

1. **listar** `id` e `title` de todos os `head`s (`list_heads`, RF-22, RNF-05);
2. **abrir** uma `memory` com os `trigger`s por `event` e os ponteiros para os `event`s e para a
   `previous` (`open_memory`, RF-23, RF-26), sem consolidar na leitura (D-E1-19);
3. **abrir** um `event` com texto, metadados e as `siblings` (`open_event`, RF-24);
4. **registrar** um `event` pelo agente, com extração e `consolidation` como no `ingest` da CLI
   (`ingest_event`, RF-25, D-E3-6);
5. **servir** as quatro ferramentas por MCP local, em stdio (`serve`, RF-25, RF-27).

A E4 **não** mede a qualidade das respostas de um agente com a memória (nova medição da
hipótese, memória plana com datas, `longmemeval_s`, meta do O1): isso é E5b (D22).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 13/12/2026 | Consequência para este PRD |
|---|---|---|
| Armazenamento (E1, E3) | Esquema v2; consultas prontas em [db.py](../../src/llm_memory/storage/db.py): `heads_list`, `get_head`, `get_memory`, `triggers_of`, `get_event`, `path_to_root`; `Store` repete as consultas | A leitura é quase só composição; falta a consulta das `siblings` de um `event` (achado 7) |
| `ingestion` e `consolidation` (E2, E3) | `prepare_event` → `ingest` → `consolidate_pending(linked_by="ingestion")`, orquestrados em `run_ingest` ([cli.py](../../src/llm_memory/cli.py)), que imprime o resultado em `stdout` | `ingest_event` repete o encadeamento sem imprimir nada (em stdio, `stdout` é o canal do protocolo, §5.6) |
| Pacote `read/` | Só `__init__.py`, vazio | Módulo novo (§5.3) |
| CLI | `serve` devolve 2 (“not implemented (E3–E4)”); códigos 0 a 6 em uso | `serve` passa a rodar o servidor (§5.6) |
| Dependências | `anthropic` (execução); `pytest`, `pytest-cov`, `ruff` (desenvolvimento); 26 pacotes no ambiente | O SDK do MCP é dependência nova (achado 8, D-E4-1) |
| Suíte | 887 aprovados, 9 `slow` fora, 44 s; cobertura 100% (meta 90%) | Linha de base da E4 |

### 2.2 Medições sem custo (13/12/2026)

Fonte: os 20 `memory.db` do ensaio da M3.5 (fora do repositório), lidos em `mode=ro` por
`<rascunho>/e4/medir.py`; um banco sintético de 5.000 `head`s (cópia de um deles, `title`s reais
repetidos com sufixo); protótipos descartáveis do SDK do MCP num ambiente virtual próprio em
`<rascunho>/e4/venv_mcp` (`srv.py`, `cli.py`, `thr.py`). Nenhuma chamada à API; nada instalado no
projeto.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Leitura sem módulo** | `read/__init__.py` vazio; `serve` devolve 2 | §5.3 e §5.6 |
| 2 | **`list_heads` é rápido** | 5.000 `head`s: abrir o banco em `mode=ro`, `heads_list` e serializar em JSON levam **7,6 a 16 ms** (5 execuções) | RNF-05 (1 s) atendido com folga, sem índice nem *cache* |
| 3 | **A lista cresce além do contexto** | Bancos reais: 13,8 `head`s em média (máximo 18), `title` com 65 caracteres em média (máximo 142); **90 caracteres por `head`** na lista JSON (`id` e `title`). 5.000 `head`s: 489 mil caracteres, ≈ 120 mil *tokens* (≈ 4 caracteres por *token*); o limite de D17 (40 mil *tokens*) chega perto de **1.600 `head`s**, antes dos 3.000 | D17 continua sem filtro na E4: a maior base real tem 18 `head`s; o limite medido vai para o PRD mãe e a E5b (D-E4-3) |
| 4 | **`open_memory` é pequeno** | JSON de uma `memory` com `trigger`s: 228 caracteres em média, máximo 463; até 2 `trigger`s por `head`; profundidade máxima 1 nos dados reais | Sem paginação; a `previous` vai como ponteiro (`id`), nunca expandida (D6) |
| 5 | **`open_event` carrega o texto inteiro** | `text`: 1.534 caracteres em média, máximo 3.524 nos dados reais; limite 200.000 (D-E2-9). 7,9 `trigger`s por `event` (máximo 13) | Texto inteiro, como pede RF-24; as `siblings` vão como `id` e `title` |
| 6 | **`memory` fora da árvore** | 10 `memory` `merged` (com `merged_into`) e 0 `isolated` nos 20 bancos | Regra de alcance para `merged` e `isolated` (D-E4-4) |
| 7 | **`siblings` duplicadas** | Os `trigger`s são imutáveis: depois de um `merge`, o `event` liga tanto a `memory` `merged` quanto o `head` de destino (que recebeu a cópia do `trigger`, D-E1-10). Uma consulta ingênua devolve as duas | `siblings` = `memory` legíveis com `trigger` do `event` (§5.3, D-E4-4) |
| 8 | **SDK do MCP** | `mcp` 2.3.0 (PyPI): o `FastMCP` da série 1.x virou `MCPServer` (`mcp.server.mcpserver`) e outras APIs mudaram; 29 pacotes no ambiente, **17 novos** em relação ao projeto (`starlette`, `uvicorn`, `cryptography`, `pywin32`, `jsonschema` e dependências) | D-E4-1: SDK oficial com teto de versão maior (`>=2.3,<3`) |
| 9 | **stdio no Windows** | Cliente do SDK (`stdio_client`) com o servidor em subprocesso: *handshake* 0,86 a 0,96 s, chamada 0,07 s; `title` com “ç” chega intacto. `Client(app)` do SDK roda o mesmo servidor em memória, sem subprocesso | Testes em memória na suíte rápida; um teste `slow` com subprocesso real (§5.7) |
| 10 | **Ferramentas síncronas rodam em outra *thread*** | Uma ferramenta `def` do `MCPServer` roda numa *thread* de trabalho, não na que criou o servidor | Conexão SQLite aberta e fechada **por chamada** (`check_same_thread`); `ingest_event` serializado por trava (§5.5) |
| 11 | **Erro inesperado esconde a causa** | Exceção comum numa ferramenta chega ao cliente só como “Error executing tool boom”; `ToolError` chega com a mensagem (“…: refused: id 9 is not a head”) | Erros esperados viram `ToolError` com a mensagem; o resto não é capturado (§5.5) |
| 12 | **Consolidar ao iniciar o `serve` atrasa o *handshake*** | `consolidation`: até 2 chamadas por `event` com `pending`, US$ 0,0047 e alguns segundos cada (medido na E3: §2.3 e §2.4 do PRD da E3); o *handshake* sem isso leva < 1 s (achado 9) | D-E4-5 (D21): o `serve` não consolida ao iniciar |
| 13 | **`stdout` é o canal do protocolo** | Em stdio, o MCP usa `stdout` para JSON-RPC; `_report` e `_report_consolidation` da CLI escrevem em `stdout` | O `serve` e as ferramentas nunca imprimem; mensagens de diagnóstico vão para `stderr` (§5.6) |

### 2.3 Medições da M4.1 (13/12/2026)

Protótipo descartável `<rascunho>/e4/proto_srv.py` (as três ferramentas de leitura sobre SQLite em `mode=ro`, regra de alcance de D-E4-4) e `proto_cli.py` (`stdio_client` do SDK, um subprocesso por banco), nos 20 bancos da M3.5. Nenhuma chamada à API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 14 | **Leitura completa por stdio** | 275 `head`s abertos, toda `previous` seguida até a raiz (profundidade máxima 1), 40 `event`s abertos: **375 chamadas, 0,96 s, 2,6 ms por chamada**; maior resposta 4.849 caracteres; **0** `siblings` duplicadas; `id` inexistente chega como erro com a mensagem | A §5.3 e a §5.5 se sustentam com dados reais |
| 15 | **Resultado sem tipo vira só texto** | Ferramenta anotada `-> dict`: o SDK não gera esquema de saída nem `structuredContent`, só texto JSON indentado; 228.951 caracteres contra 191.564 em JSON compacto (**+19,5%**) | *M4.1:* resultados tipados (§5.5) |

### 2.4 Medições da M4.5 (13/12/2026)

Ensaio real com a API real: `llm-memory serve` por `stdio_client` do SDK `mcp` 2.3.0, pasta nova, 2 `ingest_event`.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 16 | **Ensaio real passa** | Rodada 1 de 3 (teto): *handshake* 3,9 s; `ingest_event` 1,74 s (`new_root` 2) e 5,31 s (`supersede` 1, `merge` 1, `pending` 2, `llm_error` nulo); `list_heads` 0,0 s; 4 `head`s; nenhuma ferramenta com erro | Critério de saída da E4 atendido na 1.ª rodada |
| 17 | **Histórico lido pelo cliente** | `open_memory` 3 (*Marina moved from Curitiba to Florianópolis.*, `head`) → `previous` 1; `open_memory` 1: `state: "depths"`, *Marina lives in Curitiba.*, `previous` nulo; `open_event` 2 devolve o texto e 4 `siblings` | O valor antigo é lido sem escrita |
| 18 | **`ingest_event` devolve `memory_ids` na ordem de criação, não o `head` novo** | `memory_ids` do 2.º `event` = [3, 4, 5, 6]; o último (6) foi fundido na 2 (`open_memory` recusa com *merged into 2*); o `head` com `previous` foi o 3. Duas recusas da regra 4 da `consolidation` (o `head` 1 já recebeu `merge` ou `supersede` no lote; não é a trava do servidor) deixaram 2 memórias `pending`, como na E3 (D-E3-8): o próximo `consolidate` as decide | Cliente deve achar o `head` por `list_heads` e `previous`, não pelo último id; o script do ensaio passou a percorrer os `head`s |
| 19 | **Custo ≤ US$ 0,0103** | 4 chamadas inferidas (3 requisições HTTP no 2.º `event`, 1 no 1.º): 2 extrações × US$ 0,00045 + 2 `consolidation` × US$ 0,0047 (limite superior; 4 decisões no banco, todas com `claude-sonnet-5-5`) | 4,1% do orçamento de US$ 0,25 (D-E4-2); painel de uso do responsável pode conferir |
| 20 | **`check`, suíte e credencial** | `check` código 0, *no problems found*; `ruff` limpo; suíte inteira (com `slow`) 927 aprovados, cobertura 100%: 55,4 s em 3.13 e 65,9 s em 3.12; ocorrências da credencial: 0 em `src/`, `tests/`, `docs/`, `WORKLOG.md`, rascunho do ensaio e `git log --all -p` | Critérios de suíte e credencial atendidos |

## 3. Escopo

**Dentro**
- Pacote `llm_memory.read`: `list_heads`, `open_memory`, `open_event`, sobre o `Store`, com erro
  próprio para `id` que não pode ser lido.
- Consulta nova no armazenamento: `siblings` legíveis de um `event`.
- `llm_memory.mcp_server`: `MCPServer` com as quatro ferramentas e instruções de uso para o agente;
  `ingest_event` com extração e `consolidation` (`linked_by = ingestion`).
- CLI: `llm-memory serve` (stdio); dependência `mcp`.
- Ensaio real com um cliente MCP, dentro do orçamento de D-E4-2.

**Fora**
- Filtro ou paginação da lista de `title`s (D17; D-E4-3): medido aqui, decidido na E5b se uma base
  real passar do limite.
- Ferramenta de acesso a `memory` `isolated` (D25; D-E4-4).
- Consolidar na leitura (RF-21; D-E1-19) e ao iniciar o `serve` (D21; D-E4-5).
- Transportes de rede (`sse`, `streamable-http`), autenticação e mais de um processo (D15).
- Nova medição da hipótese com um agente lendo pela memória: E5b (D22).
- README (o projeto não tem README, decisão do responsável na E2).

## 4. Princípios

1. **Um salto por vez.** Cada ferramenta entrega só o nó pedido e seus ponteiros (`id`s); nunca
   expande a `previous`, nunca mostra os outros sucessores de uma `previous` (D6, RF-26).
2. **Leitura não escreve.** `list_heads`, `open_memory` e `open_event` abrem o banco em `mode=ro`;
   só `ingest_event` grava (D-E1-19).
3. **Nada some em silêncio.** `id` inexistente ou fora de alcance é erro com a causa na mensagem;
   recusa ou erro da `consolidation` no `ingest_event` aparece no resultado como `pending`
   (D-E3-8), nunca como sucesso limpo.
4. **`stdout` é do protocolo.** O servidor nunca escreve em `stdout`; nenhuma mensagem de
   diagnóstico traz texto de `event`, `excerpt` ou `title`.
5. **Sem custo em teste.** Servidor testado em memória com o `FakeClient` (RNF-02); dinheiro só na
   M4.5, dentro de D-E4-2.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/
├── read/
│   ├── __init__.py     reexporta as três funções e ReadError
│   └── reader.py       list_heads, open_memory, open_event (sobre o Store)
├── storage/db.py       + readable_siblings(event_id)
├── storage/store.py    + readable_siblings
├── mcp_server.py       build_server(...) -> MCPServer; quatro ferramentas; instruções
└── cli.py              serve
tests/
├── read/test_reader.py
├── test_mcp_server.py           servidor em memória (Client(app)), FakeClient
└── test_cli_serve.py            serve; teste slow com subprocesso e stdio real
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios.

### 5.2 Configuração

Sem variável nova. O `serve` usa `LLM_MEMORY_HOME`, `LLM_MEMORY_EXTRACTION_MODEL` e
`LLM_MEMORY_CONSOLIDATION_MODEL` (como o `ingest`) e lê `ANTHROPIC_API_KEY` do `.env` da raiz ao
iniciar (D-E2-3). Credencial ausente não impede o `serve` de iniciar: as três ferramentas de
leitura não usam o LLM, e `ingest_event` devolve o erro de credencial (§5.5).

### 5.3 Leitura (`read/reader.py`) — RF-22, RF-23, RF-24, RF-26, D6, D25

Cada função recebe um `Store` aberto e devolve um `dict` pronto para JSON (campos em inglês,
RNF-07).

| Função | Devolve |
|---|---|
| `list_heads(store)` | `{"heads": [{"id": int, "title": str}, …]}`, por `id`, todos os `head`s (`pending` incluídos) |
| `open_memory(store, id)` | `{"id", "title", "state": "head" \| "depths", "consolidated": bool, "previous": int \| null, "triggers": [{"event_id": int, "excerpts": [str, …]}, …]}`; `consolidated` é sempre `true` nas `depths` |
| `open_event(store, id)` | `{"id", "text", "occurred_at", "source", "siblings": [{"id": int, "title": str}, …]}` |

Regras:
- **Legível** = `head` ou `memory` das `depths` com `isolated = 0` e `merged_into` nulo
  (D-E4-4). `open_memory` de um `id` que não é legível (inexistente, `isolated` ou `merged`) é
  `ReadError` com o `id` e o motivo (`no memory with id 9`, `memory 9 is isolated`,
  `memory 9 was merged into 4`).
- `open_memory` nunca consolida: um `pending` sai com `consolidated: false` (D-E1-19).
- `open_memory` não devolve sucessores, nem caminho até a raiz (D6, RF-26).
- `open_event` de `id` inexistente é `ReadError`. `siblings` = `memory` legíveis com `trigger`
  do `event`, por `id` (consulta `readable_siblings`, achado 7); `received_at` não sai (D10:
  metadado de chegada, não do fato).

### 5.4 Armazenamento — achado 7

`Database.readable_siblings(event_id) -> list[tuple[int, str]]`: `(id, title)` de `heads` e de
`memories` com `isolated = 0` e `merged_into` nulo que têm `trigger` do `event`, por `id`.
Somente leitura; sem mudança de esquema (continua v2).

### 5.5 Servidor (`mcp_server.py`) — RF-25, D-E3-6

`build_server(config, client_factory) -> MCPServer`, com nome `llm-memory`, versão do pacote e
`instructions` (em inglês) que ensinam a leitura: chamar `list_heads`, escolher pelos `title`s,
abrir com `open_memory`, seguir `previous` para o histórico (um salto por vez), abrir o `event`
quando o `excerpt` não basta; registrar conversas com `ingest_event`.

| Ferramenta | Parâmetros | Resultado |
|---|---|---|
| `list_heads` | — | §5.3 |
| `open_memory` | `id: int` | §5.3 |
| `open_event` | `id: int` | §5.3 |
| `ingest_event` | `text: str`, `occurred_at: str \| None`, `source: str \| None` | `{"event_id", "memory_ids": [...], "discarded": int, "outcomes": {"merge": n, …}, "refusals": [{"memory_id", "rule"}], "llm_error": str \| null, "pending": int}` |

Regras:
- **Conexão por chamada:** cada ferramenta abre o `Store` (leitura em `mode=ro`; `ingest_event`
  para escrita) e o fecha ao terminar (achado 10). Banco ausente: as ferramentas de leitura
  devolvem erro que manda registrar um `event` primeiro; `ingest_event` cria a pasta e o banco
  como o `ingest`.
- **`ingest_event`** = `prepare_event` → `ingest` → `consolidate_pending(linked_by="ingestion")`
  com dois clientes (modelos de extração e de `consolidation`), como `run_ingest`, mas sem
  imprimir. Serializado por uma `threading.Lock` do servidor: duas chamadas simultâneas não
  consolidam o mesmo `pending` (um processo, D15). `pending` = `memory` com `consolidated = 0`
  depois da chamada.
- **Erros:** `ReadError`, `IngestionError` (inclui `NoValidMemoryError`: nada gravado),
  `LLMError` da extração (inclui credencial ausente), `StorageError` e `ConfigError` viram
  `ToolError` com a mensagem original (achado 11). Recusa ou erro do LLM **na `consolidation`**
  não é erro: o `event` já está gravado e o resultado traz `refusals`, `llm_error` e `pending`
  (D-E3-8). Qualquer outra exceção não é capturada.
- Nenhuma ferramenta escreve em `stdout` ou `stderr` (achado 13).
- *M4.3:* a fábrica de clientes roda a cada `ingest_event`, dentro da trava, na ordem extração e `consolidation` (como `run_ingest`); o banco ausente é testado antes de abrir (`layout.db_path.is_file()`), e a mensagem é `no memory database yet: call ingest_event to record an event first`.
- *M4.1:* cada ferramenta declara o tipo do resultado (`TypedDict` ou modelo `pydantic`), para o SDK gerar o esquema de saída e o `structuredContent`; com `-> dict`, o cliente recebe só texto JSON indentado, 19,5% maior (achado 15).

### 5.6 CLI (`cli.py`) — RF-27, D-E4-5

`llm-memory serve`: carrega a configuração (código 1 se inválida, mensagem em `stderr`), lê a
credencial do `.env` e roda `build_server(...).run("stdio")` até o cliente fechar; código 0 ao
terminar. Não consolida ao iniciar (D-E4-5). Ajuda: “start the MCP server (stdio)”. A docstring
do módulo deixa de citar `serve` como esqueleto. *M4.4:* sem subcomando a CLI segue devolvendo 2 (`EXIT_NO_COMMAND`, antes `EXIT_NOT_IMPLEMENTED`); a mensagem “not implemented” deixou de existir.

Registro num cliente (exemplo para o Claude Code, documentado nesta seção e na ajuda do `serve`):

```
claude mcp add llm-memory --env LLM_MEMORY_HOME=<pasta> -- uv run --directory <repositório> llm-memory serve
```

### 5.7 Testes

- `read/`: uma função por regra da §5.3 (estados `head`, `depths`, `pending`, `merged`,
  `isolated`, inexistente; `siblings` sem duplicata depois de `merge`; nenhum sucessor exposto).
- Servidor em memória (`Client(build_server(...))` do SDK), com `FakeClient` e rede bloqueada:
  lista de ferramentas e esquemas; os quatro resultados; erros como `ToolError` com a mensagem;
  `ingest_event` com recusa da `consolidation` (`pending` > 0, sem erro); duas chamadas
  simultâneas a `ingest_event` sem decisão duplicada; leitura não altera o banco (*hash* do
  arquivo igual antes e depois).
- `slow`: `llm-memory serve` em subprocesso com o `stdio_client` do SDK; `list_heads`, 
  `open_memory` e `open_event` sobre um banco preparado; nada além do protocolo em `stdout`.
- Mutação (§7 da skill): regra de alcance (`isolated`, `merged`), `mode=ro` na leitura, trava do
  `ingest_event`, `consolidated` na leitura, `ToolError` com mensagem.

### 5.8 Dependências

`mcp>=2.3,<3` em `[project].dependencies` (D-E4-1); `uv.lock` atualizado. O teto evita a próxima
quebra de API, como a da 1.x para a 2.x (achado 8). Testes assíncronos usam o `anyio`, que já vem
com o `mcp`.

### 5.9 Segurança e robustez

- Transporte só stdio, sem porta aberta (D15).
- A credencial nunca aparece em resultado de ferramenta nem em mensagem de erro (RNF-03); os
  erros do `LLMError` já são sanitizados desde a E2.
- `text` do `ingest_event` passa pela mesma validação do `ingest` (`prepare_event`: NFC, `\n`,
  200.000 caracteres, D-E2-2, D-E2-9).

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RF-22 `list_heads` | §5.3 | M4.2 |
| RF-23 `open_memory` com `trigger`s e ponteiros | §5.3 | M4.2 |
| RF-24 `open_event` com `siblings` | §5.3, §5.4 | M4.2 |
| RF-25 servidor MCP com as quatro ferramentas | §5.5 | M4.3 |
| RF-26 sem os outros sucessores da `previous` | §5.3 | M4.2 |
| RF-27 `serve` | §5.6 | M4.4 |
| RNF-01 local, um processo | §5.5, §5.9 | M4.3 |
| RNF-02 sem custo em teste | §5.7 | M4.2–M4.4 |
| RNF-03 segredos | §5.9 | M4.3, M4.5 |
| RNF-05 `list_heads` em até 1 s com 5.000 `head`s | achado 2, §5.3 | M4.2 |
| RNF-07 idioma | §5.3, §5.5 | M4.2, M4.3 |
| RNF-08 testes e mutação | §5.7 | M4.2–M4.4 |
| R3 / D17 lista de `title`s | achado 3, D-E4-3 | M4.1, M4.5 |
| D21 `consolidation` ao iniciar o `serve` | D-E4-5 | M4.4 |
| D25 `isolated` | D-E4-4 | M4.2 |
| Critério de saída E4: um cliente MCP conecta, registra um `event` e lê o histórico de um `head` | §5.5, §5.6 | M4.4 (teste `slow`), M4.5 (ensaio real) |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M4.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M4.1 — Reconhecimento (leitura e MCP com dados reais, sem custo)

Objetivo: fechar com dados reais o que a §5 assume. Os achados 1–13 (§2.2) já vêm de protótipos
descartáveis; a M4.1 os completa com as três ferramentas de leitura num protótipo descartável,
servidas por stdio sobre os 20 bancos da M3.5. Nenhum código de produção; scripts em
`<rascunho>/e4/`, resultados no WORKLOG. A aprovação da M4.1 é a aprovação deste PRD: o código de
produção da etapa começa depois dela (Portão do SKILL.md; `verificar_portao.py`).

- [x] **M4.1 aprovado** (13/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M4.1.1** — Achados 1–13 medidos (§2.2), com os scripts no rascunho *`medir.py`, `srv.py`, `cli.py`, `thr.py`*
- [x] **M4.1.2** — Protótipo de leitura por stdio nos 20 bancos: todo `head` aberto, toda `previous` seguida até a raiz, todo `event` aberto; tamanhos e tempos registrados *`proto_srv.py`, `proto_cli.py`; achados 14 e 15*
- [x] **M4.1.3** — Decisões D-E4-1 a D-E4-5 decididas pelo responsável e propagadas à §5 *§9; a §5 já seguia as propostas*

**Critérios de aprovação**

- [x] Nenhum custo real; nenhum dado do LongMemEval nem segredo dentro do repositório. *bancos e scripts só no rascunho*
- [x] Nenhuma alteração em `src/`, `tests/`, `pyproject.toml` ou `uv.lock`. *`git status --short`*

### M4.2 — Leitura (`read/`) e `siblings`

Objetivo: as três funções de leitura sobre o `Store` (§5.3, §5.4).

- [x] **M4.2 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M4.2.1** — `readable_siblings` no `Database` e no `Store` (§5.4) — *`test_readable_siblings_leaves_out_merged_and_isolated`*
- [x] **M4.2.2** — `list_heads`, `open_memory`, `open_event` e `ReadError` em `read/reader.py` (§5.3) — *`uv run --no-sync pytest -q tests/read`*

**Critérios de aprovação**

- [x] Testes nomeados para cada regra da §5.3: `head`, `depths`, `pending` com `consolidated: false`, `merged`, `isolated` e inexistente recusados com o motivo; `siblings` sem duplicata depois de `merge`; nenhum sucessor exposto. — *`test_open_memory_of_a_consolidated_head`, `test_open_memory_of_the_depths_is_consolidated_and_exposes_no_successor`, `test_open_memory_of_a_pending_head_is_not_consolidated_and_stays_pending`, `test_open_memory_refuses_a_merged_memory_with_the_reason`, `test_open_memory_refuses_an_isolated_memory_with_the_reason`, `test_open_memory_refuses_a_missing_id`, `test_open_event_lists_readable_siblings_without_duplicates_after_a_merge`*
- [x] `list_heads` com 5.000 `head`s em menos de 1 s (teste `slow`, RNF-05). — *`test_list_heads_with_5000_heads_takes_under_one_second`*
- [x] Mutação registrada para cada regra de integridade nova (alcance de `isolated` e `merged`; `consolidated` na leitura), todas mortas. — *`mutacoes_m4_2.json`: 6/6 mortas*
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%. — *`uv run --no-sync ruff check && uv run --no-sync ruff format --check && uv run --no-sync pytest -q -m "not slow"`*

### M4.3 — Servidor MCP (`mcp_server.py`)

Objetivo: as quatro ferramentas num `MCPServer`, com `ingest_event` completo (§5.5).

- [x] **M4.3 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M4.3.1** — Dependência `mcp>=2.3,<3` no `pyproject.toml` e no `uv.lock` (D-E4-1) — *`uv lock --check`*
- [x] **M4.3.2** — `build_server` com `list_heads`, `open_memory`, `open_event` e `instructions` (§5.5) — *`test_the_server_lists_the_four_tools_with_input_and_output_schemas`, `test_the_three_read_tools_return_structured_results`*
- [x] **M4.3.3** — `ingest_event` com extração, `consolidation` e trava; mapeamento de erros para `ToolError` — *`test_ingest_event_saves_extracts_and_consolidates_with_the_two_models`, `test_each_expected_error_reaches_the_client_as_a_tool_error_with_its_message`*

**Critérios de aprovação**

- [x] Testes em memória (`Client` do SDK, `FakeClient`, rede bloqueada) para as quatro ferramentas, para cada erro da §5.5 com a mensagem original e para a recusa da `consolidation` como resultado (não erro). — *`test_the_three_read_tools_return_structured_results`, `test_ingest_event_saves_extracts_and_consolidates_with_the_two_models`, `test_each_expected_error_reaches_the_client_as_a_tool_error_with_its_message`, `test_a_storage_error_reaches_the_client_with_its_message`, `test_a_consolidation_refusal_is_a_result_with_the_memory_left_pending`, `test_a_consolidation_llm_error_is_a_result_with_the_memory_left_pending`, `test_reading_without_a_database_says_to_ingest_first_and_creates_nothing`*
- [x] Duas chamadas simultâneas a `ingest_event` não geram decisão duplicada nem `StorageError`; leitura não altera o arquivo do banco. — *`test_two_simultaneous_ingest_events_never_duplicate_a_decision_nor_fail`, `test_reading_never_changes_the_database_file`*
- [x] Mutação registrada para cada regra de integridade nova (trava, `mode=ro`, erro sem mensagem), todas mortas. — *`mutar.py mutacoes_m4_3.json`: 7/7 mortas*
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%. — *`uv run --no-sync ruff check`, `ruff format --check`, `pytest -q -m "not slow"`: 917 passaram, cobertura 100%*

### M4.4 — `serve` na CLI

Objetivo: o servidor no fluxo principal (RF-27), testado por stdio real.

- [x] **M4.4 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M4.4.1** — `llm-memory serve` (§5.6): configuração, credencial, códigos 0 e 1, ajuda e docstring — *`test_serve_loads_the_key_runs_over_stdio_exits_0_and_prints_nothing`, `test_serve_help_shows_the_claude_code_registration`*
- [x] **M4.4.2** — Teste `slow`: `serve` em subprocesso com o `stdio_client` do SDK; registra um `event` (`FakeClient` injetado por variável de teste ou fábrica) e lê o histórico de um `head` com `previous` — *`test_serve_over_real_stdio_records_an_event_and_reads_the_history`*

**Critérios de aprovação**

- [x] Testes de CLI para configuração inválida (código 1, mensagem em `stderr`) e para o servidor sem credencial (inicia; `ingest_event` devolve erro de credencial). — *`test_serve_with_an_invalid_config_exits_1_on_stderr_without_starting`, `test_serve_without_a_credential_starts_and_ingest_event_returns_the_credential_error`*
- [x] Teste `slow` passa e confirma que nada além do protocolo sai em `stdout`. — *`test_serve_over_real_stdio_records_an_event_and_reads_the_history`*
- [x] `ruff check`, `ruff format --check` e suíte rápida limpos; cobertura ≥ 90%. — *`uv run --no-sync ruff check`, `ruff format --check` e `uv run --no-sync pytest -q -m "not slow"`*

### M4.5 — Ensaio real e encerramento

Objetivo: um cliente MCP real conecta ao `llm-memory serve` com a API real, registra `event`s e lê
o histórico de um `head` (critério de saída da E4).

- [x] **M4.5 aprovado** (13/12/2026, pelo responsável) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M4.5.1** — Script no rascunho com o `stdio_client` do SDK: `uv run llm-memory serve` sobre uma pasta nova; 2 `ingest_event` em que o 2.º muda um valor do 1.º; `list_heads`; `open_memory` do `head` novo, da `previous` e `open_event` *`m4_5/ensaio.py`, `saida_1_*.json`; achados 16 a 18*
- [x] **M4.5.2** — Custo real medido e somado (D-E4-2); `check` sem problemas na pasta do ensaio *achados 19 e 20; `llm-memory check` na `m4_5/dados_1`*
- [x] **M4.5.3** — Suíte inteira (com `slow`) em 3.13 e 3.12; busca da credencial; PRD mãe atualizado *`m4_5/suite313.txt`, `m4_5/credencial.py`; PRD mãe v1.33*

**Critérios de aprovação**

- [x] O histórico do `head` é lido pelo cliente MCP: `open_memory` do `head` aponta a `previous`, e `open_memory` dela devolve o valor antigo. *`m4_5/saida_1_memory_head_3.json`, `saida_1_memory_previous.json`*
- [x] Gasto real dentro de D-E4-2. *achado 19: ≤ US$ 0,0103 de US$ 0,25 (limite superior)*
- [x] Suíte inteira verde em 3.13 e 3.12; cobertura ≥ 90%. *`uv run --no-sync pytest -q` (927 aprovados, 100%); `UV_PROJECT_ENVIRONMENT=<rascunho>/venv312 uv run --python 3.12 pytest -q` (927 aprovados, 100%)*
- [x] Credencial: 0 ocorrências em `src/`, `tests/`, `docs/`, `WORKLOG.md`, saídas do ensaio e `git log --all -p`. *`m4_5/credencial.py`: 0 em todos*
- [x] Checklist da §8 completo e assinado pelo responsável. *assinada em 13/12/2026 (“aprovado, DoD assinada, pode fazer merge e tag”)*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M4.1 Reconhecimento | E3; D-E4-1 a D-E4-5 | 0,25 d |
| M4.2 Leitura | M4.1; D-E4-4 | 0,5 d |
| M4.3 Servidor MCP | M4.2; D-E4-1 | 0,5 d |
| M4.4 `serve` na CLI | M4.3; D-E4-5 | 0,25 d |
| M4.5 Ensaio real e encerramento | M4.4; D-E4-2 | 0,5 d |
| **Total** | | **≈ 2 dias úteis** (o PRD mãe estimava 2 d) |

## 8. Definition of Done da E4

- [x] Todos os critérios de M4.1–M4.5 marcados, com evidência. *M4.1 a M4.4 marcados; M4.5 aprovada pelo responsável*
- [x] Um cliente MCP conecta, registra um `event` e lê o histórico de um `head` (ensaio real). *`m4_5/ensaio.py`, `saida_1_*.json`*
- [x] Leitura sem escrita e sem consolidação; `merged` e `isolated` fora de alcance (D-E4-4). *`test_reading_never_changes_the_database_file`, `test_open_memory_refuses_a_merged_memory_with_the_reason`, `test_open_memory_refuses_an_isolated_memory_with_the_reason`*
- [x] Nenhuma chamada real à API na suíte; gasto real dentro de D-E4-2. *suíte com rede bloqueada e `FakeClient`; achado 19*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git. *`m4_5/credencial.py`*
- [x] Documentação suficiente para iniciar a E5b sem contexto adicional (PRDs e WORKLOG; sem README). *PRDs e WORKLOG; PRD da E4 com §2.4*
- [x] Merge e tag realizados; PRD mãe atualizado (incluindo D17 com o limite medido). *merge `--no-ff` `c777cdc` em `feat/memoria-llm`, tag `e4-leitura-mcp`; PRD mãe v1.33*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E4-1 | Como implementar o servidor MCP (achado 8)? | M4.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: SDK oficial, `mcp>=2.3,<3` (17 pacotes novos no ambiente). Testes em memória com o `Client` do SDK (achado 9). Alternativa: JSON-RPC em stdio escrito à mão, só com a biblioteca padrão — sem dependência, mas o projeto passaria a manter o protocolo (*handshake*, esquemas, versões) |
| D-E4-2 (D19) | Qual o orçamento de custo real de API para a E4? | M4.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: **US$ 0,25** para a E4 inteira. Estimativa: só a M4.5 gasta; 2 `event`s × (extração US$ 0,0005 + até 2 chamadas de `consolidation` × US$ 0,0047) ≈ US$ 0,02; o resto é folga para repetir o ensaio |
| D-E4-3 (D17) | Filtrar a lista de `title`s na E4 (achado 3)? | M4.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: **não**. `list_heads` devolve todos os `head`s; a maior base real tem 18. Registrar no PRD mãe que o limite de 40 mil *tokens* chega perto de 1.600 `head`s (não 3.000) e que D17 passa para a E5b, com a medição de uma base maior |
| D-E4-4 (D25) | O que a leitura alcança fora dos `head`s e das `depths` (achados 6 e 7)? | M4.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: `isolated` e `merged` **fora de alcance**: `open_memory` recusa com o motivo; não aparecem nas `siblings`. A `merged` já está representada pelo `head` que recebeu seus `trigger`s (D-E1-10); a `isolated` fica abaixo de tudo, como no PRD mãe (§11). Reavaliar na E5b |
| D-E4-5 (D21) | O `serve` consolida os `pending` ao iniciar (resto de D-E3-7)? | M4.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: **não**. Consolidar antes do *handshake* custa até 2 chamadas por `event` com `pending`, segundos cada, e falha sem credencial (achado 12); `ingest_event` já consolida, e o comando `consolidate` cobre o resto. O `pending` é lido como está, com `consolidated: false` (D-E1-19) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| A lista de `title`s passa do contexto do agente (R3) | Limite medido (achado 3); D17 na E5b com base maior (D-E4-3) |
| Quebra de API do SDK do MCP (a 2.x já quebrou a 1.x) | Teto `<3` (D-E4-1); testes em memória e `slow` por stdio |
| Escrita em `stdout` corrompe o protocolo | Nenhuma impressão no servidor; teste `slow` confere `stdout` (achado 13) |
| `ingest_event` concorrente com `llm-memory consolidate` em outro processo | As regras de aplicação da E3 recusam `head` que já saiu de `pending` (`StorageError`, vira `ToolError`); uso local de um processo (D15) |
| Gasto acima do orçamento | Só a M4.5 gasta; custo somado e parada no limite (D-E4-2) |
