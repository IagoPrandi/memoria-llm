# memoria-llm

Memória persistente para LLMs, local e em Python, para Windows. O projeto está na etapa E2
(ingestão): o pacote `llm_memory` guarda `event`s, `memory`s, `head`s e `trigger`s num só SQLite,
confere a integridade com `llm-memory check` e transforma o texto de uma conversa em `head`s com
`llm-memory ingest`, que extrai as `memory` com um LLM e só grava as que citam trechos literais do
texto. Os comandos `consolidate` e `serve` ainda são esqueleto (E3 e E4). O plano completo está em
[`docs/PRDs/PRD_memoria-llm.md`](docs/PRDs/PRD_memoria-llm.md) e o da etapa em
[`docs/PRDs/PRD-E2-ingestion.md`](docs/PRDs/PRD-E2-ingestion.md).

## Requisitos

- [`uv`](https://docs.astral.sh/uv/) **0.13.7 ou mais novo**. O `uv_build`, usado para montar o
  pacote, acompanha a versão do `uv` (`>=0.13.7,<0.14.0`).
- Nenhum Python instalado à parte: o `uv` baixa e gerencia o Python do projeto (3.13, fixado em
  `.python-version`). O código aceita Python 3.12 ou mais novo (`requires-python = ">=3.12"`).

## Instalação

Na pasta do repositório:

```
uv sync
```

O comando cria o `.venv` a partir do `uv.lock`, baixando o Python 3.13 se preciso.

## Verificação

```
uv run ruff check .
uv run ruff format --check .
uv run pytest -m "not slow"
uv run pytest -m slow
uv run llm-memory --help
```

O `pytest` mede a cobertura do pacote e reprova abaixo de 90%. Os testes marcados como `slow`
(5.000 `head`s sintéticos) rodam à parte.

## Comandos

```
uv run llm-memory --version
uv run llm-memory <comando>
```

| Comando | Função | Situação |
|---|---|---|
| `ingest` | ingerir uma conversa na memória | pronto (E2) |
| `consolidate` | consolidar a memória periodicamente | esqueleto (E3) |
| `check` | verificar a integridade da pasta de dados, sem alterar nada | pronto (E1) |
| `serve` | iniciar o servidor MCP | esqueleto (E4) |

Todo comando carrega a configuração primeiro: configuração inválida vai para `stderr` e o código é
1. Os esqueletos escrevem em `stderr` "`<command>`: not implemented (E3–E4)" e saem com código 2.
Sem comando: a ajuda vai para `stderr` e o código é 2. `python -m llm_memory` equivale a
`llm-memory`. A saída da CLI (ajuda e mensagens) é em inglês (D-E0-7), sempre em UTF-8; este
README e os demais documentos são em português.

### `ingest`

```
llm-memory ingest FILE [--source TEXT] [--occurred-at ISO8601]
```

Lê o texto de uma conversa (UTF-8), pede ao LLM as `memory` que ele sustenta, confere que cada
`excerpt` é um trecho literal do texto e grava o `event` e os `head`s numa só transação. `FILE` é
um caminho ou `-` (entrada padrão). `--source` e `--occurred-at` (ISO 8601) são metadados do
`event`. Os `head`s nascem `pending` (ainda não consolidados).

```
uv run llm-memory ingest conversa.txt --source chat --occurred-at 2026-12-13
uv run llm-memory ingest - < conversa.txt     # cmd ou shell POSIX; no PowerShell, use um arquivo
```

| Código | Saída | Quando |
|---|---|---|
| 0 | `ingested event <id>: memories <id>, <id>` em `stdout` | `event` e `memory` gravados |
| 1 | mensagem em `stderr` | configuração inválida, arquivo ilegível, texto que não é UTF-8 ou vazio, `--occurred-at` inválido ou erro do LLM (sem credencial, limite de uso, rede) |
| 4 | mensagem em `stderr`; nada gravado | o LLM respondeu, mas nenhuma `memory` passou na conferência dos `excerpts` |

Avisos, um por linha em `stderr`, com o código 0: `memory <id> has the same title as head(s) <id>, …`
(o `title` já existe como `head`; não é erro) e `discarded <n> memory/memories: …` (descartadas na
conferência). Nenhuma mensagem traz o texto do `event`, um `excerpt` ou um `title`.

**Credencial.** O `ingest` é o único comando que chama a API da Anthropic. A chave vem, por ordem,
de: a variável `ANTHROPIC_API_KEY` já definida; um arquivo `.env` na raiz do repositório com a
linha `ANTHROPIC_API_KEY=…` (o `.env` é ignorado pelo git); ou `ant auth login`. A variável
definida vence o `.env`. O projeto nunca imprime nem grava a chave; `check` não a lê.

**Modelo e custo.** O modelo padrão é `claude-haiku-5-5`; troque-o com `LLM_MEMORY_EXTRACTION_MODEL`.
Na medição da M2.1 (20 `event`s sintéticos, `effort` `low`), um `event` custou cerca de
US$ 0,00015 e levou em torno de 1,6 s.

### `check`

```
$env:LLM_MEMORY_HOME = "C:\Users\<usuário>\memoria-llm-dados"
uv run llm-memory check
```

Só lê: abre `memory.db` com `mode=ro`, não cria pasta nem arquivo, não apaga nada, não conserta
nada. Todas as verificações são consultas SQL sobre `memory.db`.

| Código | Saída | Quando |
|---|---|---|
| 0 | `check: no problems found` em `stdout` | nenhum problema |
| 3 | um problema por linha em `stdout`, no formato `<code>: <detail>` | ao menos um problema |
| 1 | mensagem em `stderr` | `data folder does not exist`, `not initialized: memory.db not found` (nada é criado) ou configuração inválida |

Exemplo de saída com problemas (código 3):

```
head_in_depths: head 12 is also in memories
orphan_trigger: memory 31 has triggers for events [7] but is neither a head nor in memories
```

A ordem é fixa: pelos `code`s da tabela abaixo e, dentro de cada um, por `id`. O
`detail` traz só `id`s, nomes de arquivo, nomes de tabela e contagens, nunca o `title` nem o texto
de um `event`.

## Pasta de dados

`LLM_MEMORY_HOME` aponta para a pasta de dados; ela é criada **sob demanda**, só por um comando que
abre o armazenamento para gravar (nunca por `check`), e fica **fora** do repositório:

```
LLM_MEMORY_HOME/
└── memory.db      SQLite: events, memories, heads, triggers (a verdade, num só arquivo)
```

- **`memory.db`** tem as tabelas `events`, `memory_ids`, `memories`, `triggers` e `heads`. Os `head`s
  (as memórias na superfície) são linhas de `heads`; criar um `head` e tirá-lo da superfície são
  uma transação cada, então uma queda deixa tudo como estava antes, nunca pela metade. `events`,
  `memories` e `triggers` nunca mudam (o banco recusa `UPDATE` e `DELETE`); `heads` aceita os dois.
  O esquema é a versão 1 (`PRAGMA user_version`); outra versão é recusada, nunca migrada em
  silêncio. Um `memory.db-journal` ao lado dele é uma transação interrompida.
- **`title` repetido** não é problema: dois `head`s podem ter o mesmo `title` (o `id` os distingue) e
  a consulta por `title` devolve todos eles.
- **Ninguém edita o `memory.db` à mão** e só um processo usa a pasta por vez (D15); não há trava
  contra dois processos ao mesmo tempo.

## Quando o `check` acusa um problema

Uma queda no meio de uma gravação não deixa problema a consertar: toda gravação é uma transação, e o
SQLite a desfaz sozinho. O único rastro possível é um `memory.db-journal`, que o `check` acusa como
`hot_journal` e o próximo comando que grava resolve ao abrir o banco.

| Código | O que é | O que fazer |
|---|---|---|
| `hot_journal` | existe `memory.db-journal`: uma transação foi interrompida e não foi desfeita; o `check` **não abre o banco** (abrir o desfaria), então só este problema é relatado | um comando que grava abre o banco e o SQLite desfaz o diário. Não apague o arquivo: sem ele o banco fica inconsistente |
| `sqlite_integrity` | banco ilegível, corrompido ou com chave estrangeira quebrada (`integrity_check` e `foreign_key_check`) | sem conserto automático: restaure `memory.db` da última cópia de segurança |
| `unknown_schema_version` | `memory.db` de outra versão do esquema | use a versão do programa que o criou; não há migração silenciosa |
| `head_in_depths` | um `id` que está em `heads` e em `memories` ao mesmo tempo | sem conserto automático: restaure da cópia de segurança e guarde a saída do `check` para o relato |
| `lost_chain` | uma `memory` superada que nenhum `head` nem `memory` aponta como `previous` | idem |
| `broken_merge` | `memory` fundida cujo destino não existe, ou cujos `trigger`s não chegaram ao destino | idem |
| `head_without_trigger` | um `head` sem nenhum `trigger` | idem |
| `orphan_trigger` | `trigger` de um `id` que não é `head` nem está em `memories` | idem |
| `event_without_trigger` | um `event` que nenhum `trigger` aponta: foi gravado sem `memory` | não acontece pelo `ingest`, que grava o `event` e suas `memory` numa transação só; avise o mantenedor e guarde a saída do `check`, sem editar o `memory.db` à mão |

Não edite o `memory.db` à mão para "consertar" (D15). Faça cópia de segurança de `memory.db`, com
nenhum processo usando a pasta.

## Variáveis de ambiente

| Variável | Uso | Regra |
|---|---|---|
| `LLM_MEMORY_HOME` | Pasta de dados da memória | Obrigatória para os comandos, sem valor padrão. Caminho absoluto, **fora** do repositório (nem a raiz dele, nem uma subpasta). A pasta não é criada por `check` nem pela configuração: só por um comando que grava |
| `LLM_MEMORY_EXTRACTION_MODEL` | Modelo que extrai as `memory` no `ingest` | Opcional; padrão `claude-haiku-5-5`. Nome não vazio e sem espaço |
| `ANTHROPIC_API_KEY` | Chave da API da Anthropic | Só o `ingest` a usa. Se faltar, é lida do `.env` da raiz do repositório; sem ela, vale `ant auth login` |

Exemplo (PowerShell), com uma pasta fora do repositório:

```
$env:LLM_MEMORY_HOME = "C:\Users\<usuário>\memoria-llm-dados"
uv run llm-memory check
```
