# memoria-llm

Memória persistente para LLMs, local e em Python, para Windows. O projeto está na etapa E1
(armazenamento): o pacote `llm_memory` guarda `event`s, `memory`s e `trigger`s num SQLite, grava os
`head`s como `.md`, tira uma `memory` da superfície sem que uma queda a corrompa e confere a
integridade com `llm-memory check`. Os comandos `ingest`, `consolidate` e `serve` ainda são
esqueleto (E2 a E4). O plano completo está em
[`docs/PRDs/PRD_memoria-llm.md`](docs/PRDs/PRD_memoria-llm.md) e o da etapa em
[`docs/PRDs/PRD-E1-armazenamento.md`](docs/PRDs/PRD-E1-armazenamento.md).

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
| `ingest` | ingerir uma conversa na memória | esqueleto (E2) |
| `consolidate` | consolidar a memória periodicamente | esqueleto (E3) |
| `check` | verificar a integridade da pasta de dados, sem alterar nada | pronto (E1) |
| `serve` | iniciar o servidor MCP | esqueleto (E4) |

Todo comando carrega a configuração primeiro: configuração inválida vai para `stderr` e o código é
1. Os esqueletos escrevem em `stderr` "`<command>`: not implemented (E2–E4)" e saem com código 2.
Sem comando: a ajuda vai para `stderr` e o código é 2. `python -m llm_memory` equivale a
`llm-memory`. A saída da CLI (ajuda e mensagens) é em inglês (D-E0-7), sempre em UTF-8; este
README e os demais documentos são em português.

### `check`

```
$env:LLM_MEMORY_HOME = "C:\Users\<usuário>\memoria-llm-dados"
uv run llm-memory check
```

Só lê: abre `memory.db` com `mode=ro`, não cria pasta nem arquivo, não apaga nada, não conserta
nada e não roda o `recovery`. Pode levar um tempo com milhares de `head`s (lê cada `.md`).

| Código | Saída | Quando |
|---|---|---|
| 0 | `check: no problems found` em `stdout` | nenhum problema |
| 3 | um problema por linha em `stdout`, no formato `<code>: <detail>` | ao menos um problema |
| 1 | mensagem em `stderr` | `data folder does not exist`, `not initialized: memory.db not found` (nada é criado) ou configuração inválida |

Exemplo de saída com problemas (código 3):

```
leftover_temp_file: ana-lives-in-santos.md.tmp: temporary file left by an interrupted write
pending_create: memory 12: head creation interrupted; the recovery is pending
```

A ordem é fixa: pelos `code`s da tabela abaixo e, dentro de cada um, por nome de arquivo ou `id`. O
`detail` traz só `id`s, nomes de arquivo, nomes de tabela e contagens, nunca o `title` nem o texto
de um `event`.

## Pasta de dados

`LLM_MEMORY_HOME` aponta para a pasta de dados; ela é criada **sob demanda**, só por um comando que
abre o armazenamento para gravar (nunca por `check`), e fica **fora** do repositório:

```
LLM_MEMORY_HOME/
├── memory.db      SQLite: events, memories, triggers e os registros de intenção (a verdade)
└── heads/         um .md por head ainda na superfície (a superfície, gerada do SQLite)
```

- **`memory.db`** tem as tabelas `events`, `memory_ids`, `memories`, `triggers`, `pending_creates` e
  `pending_exits`; `events`, `memories` e `triggers` nunca mudam (o banco recusa `UPDATE` e
  `DELETE`). O esquema é a versão 1 (`PRAGMA user_version`); outra versão é recusada, nunca migrada
  em silêncio. Um `memory.db-journal` ao lado dele é uma transação interrompida.
- **Nome do arquivo de um `head`** vem do `title`: tudo em minúsculas, cada espaço vira `-` e os
  caracteres que o Windows proíbe (`<>:"/\|?*` e controles) viram `_`, com no máximo 100
  caracteres; por exemplo, "Ana lives in Santos." vira `ana-lives-in-santos..md`. Se o nome já
  existe, o arquivo novo se chama `<nome> (<id>).md` (com um espaço antes do `(`, o que nunca
  coincide com o nome de outro `title`; D-E1-13). O `title` verdadeiro, o `id` e os `event`s ficam
  **dentro** do arquivo; o nome é só um rótulo.
- **`.md.tmp`** é um arquivo temporário de uma escrita em andamento; só sobra depois de uma queda.
- **Limite de 120 caracteres:** `LLM_MEMORY_HOME` tem de ter no máximo 120 caracteres depois de
  resolvido (o Windows sem `LongPathsEnabled` aceita 259 no caminho inteiro, e a pasta ainda recebe
  `\heads\<nome>.md.tmp`). Mais que isso é erro de configuração (código 1), não truncamento.
- **Ninguém edita os arquivos à mão** e só um processo usa a pasta por vez (D15); não há trava
  contra dois processos ao mesmo tempo.

## Quando o `check` acusa um problema

O `recovery` termina o que uma queda deixou registrado (`pending_creates` e `pending_exits`). Ele
roda **quando um comando abre o armazenamento para gravar**, a partir da E2; não existe comando
`recover` (D-E1-8), e na E1 ele é função de biblioteca, provada pelos testes. Por isso, depois de
uma queda, um `pending_create` ou `pending_exit` não se resolve com `check`: o próximo comando que
grava o termina sozinho, e os problemas derivados somem junto.

| Código | O que é | O que fazer |
|---|---|---|
| `pending_create`, `pending_exit` | uma criação de `head` ou uma saída da superfície foi interrompida; o `recovery` está pendente | nada à mão: o `recovery` roda quando um comando abre a pasta para gravar. Enquanto isso, é normal o `check` acusar também `orphan_trigger`, `head_in_depths`, `head_events_mismatch`, `lost_chain` e `leftover_temp_file` da mesma operação |
| `leftover_temp_file` | `.md.tmp` em `heads/`: escrita interrompida | o `recovery` o apaga na próxima abertura para gravação |
| `hot_journal` | existe `memory.db-journal`: uma transação foi interrompida e não foi desfeita; o `check` **não abre o banco** (abrir o desfaria) | um comando que grava abre o banco e o SQLite desfaz o diário. Não apague o arquivo: sem ele o banco fica inconsistente |
| `head_in_depths` | um `.md` cujo `id` já está em `memories` (por exemplo, um arquivo apagado que reapareceu depois de queda de energia) | se vier com `pending_exit`, o `recovery` o apaga; sem `pending_exit`, é o caso de `recover(full_scan=True)`, que a E4 decide quando chamar |
| `unknown_schema_version` | `memory.db` de outra versão do esquema | use a versão do programa que o criou; não há migração silenciosa |
| `sqlite_integrity` | banco ilegível, corrompido ou com chave estrangeira quebrada | sem conserto automático: restaure `memory.db` e `heads/` da última cópia de segurança |
| `head_malformed`, `head_duplicate_id` | `.md` fora do formato, com nome que não é o do `title`, arquivo que não é `.md` nem `.md.tmp`, `heads/` ilegível ou dois `.md` com o mesmo `id` | sem conserto automático: restaure da cópia de segurança. O texto do problema diz o arquivo e a regra |
| `broken_previous`, `previous_cycle`, `lost_chain`, `broken_merge` | ligações entre `memories` quebradas (`previous`, `merge`) | sem conserto automático: restaure da cópia de segurança e guarde a saída do `check` para o relato |
| `head_without_trigger`, `head_events_mismatch`, `orphan_trigger`, `collides_with_missing` | o `head` e o banco discordam (o banco é a verdade) | sem conserto automático: restaure da cópia de segurança e guarde a saída do `check` para o relato |

Não edite os `.md` nem o `memory.db` à mão para "consertar" (D15): um `.md` é regerado do SQLite, mas
na E1 não há comando que o faça. Faça cópia de segurança de `memory.db` e de `heads/` juntos, com
nenhum processo usando a pasta.

## Variáveis de ambiente

| Variável | Uso | Regra |
|---|---|---|
| `LLM_MEMORY_HOME` | Pasta de dados da memória | Obrigatória para os comandos, sem valor padrão. Caminho absoluto, **fora** do repositório (nem a raiz dele, nem uma subpasta), com no máximo 120 caracteres depois de resolvido. A pasta não é criada por `check` nem pela configuração: só por um comando que grava |
| `ANTHROPIC_API_KEY` | Chave da API da Anthropic | Reservada para a E2; a E1 não a lê |

Exemplo (PowerShell), com uma pasta fora do repositório:

```
$env:LLM_MEMORY_HOME = "C:\Users\<usuário>\memoria-llm-dados"
uv run llm-memory check
```
