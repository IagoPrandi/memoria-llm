# memoria-llm

Memória persistente para LLMs, local e em Python, para Windows. O projeto está na etapa E0
(fundação): o pacote `llm_memory`, a configuração e a CLI `llm-memory` existem como esqueleto, e
nenhum comando faz trabalho de verdade ainda. O plano completo está em
[`docs/PRDs/PRD_memoria-llm.md`](docs/PRDs/PRD_memoria-llm.md).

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
uv run pytest
uv run llm-memory --help
```

O `pytest` mede a cobertura do pacote e reprova abaixo de 90%.

## Comandos

```
uv run llm-memory --version
uv run llm-memory <comando>
```

| Comando | Função prevista | Situação |
|---|---|---|
| `ingest` | ingerir uma conversa na memória | esqueleto |
| `consolidate` | consolidar a memória periodicamente | esqueleto |
| `check` | verificar a integridade da memória | esqueleto |
| `serve` | iniciar o servidor MCP | esqueleto |

Na E0 cada comando carrega a configuração e, se ela for válida, escreve em `stderr` a mensagem
"`<command>`: not implemented (E1–E4)" e sai com código 2. Configuração inválida: a mensagem vai
para `stderr` e o código é 1. Sem comando: a ajuda vai para `stderr` e o código é 2.
`python -m llm_memory` equivale a `llm-memory`. A saída da CLI (ajuda e mensagens) é em inglês
(D-E0-7); este README e os demais documentos são em português.

## Variáveis de ambiente

| Variável | Uso | Regra |
|---|---|---|
| `LLM_MEMORY_HOME` | Pasta de dados da memória | Obrigatória para os comandos, sem valor padrão. Caminho absoluto, **fora** do repositório (nem a raiz dele, nem uma subpasta). A pasta não é criada na E0 |
| `ANTHROPIC_API_KEY` | Chave da API da Anthropic | Reservada para a E2; a E0 não a lê |

Exemplo (PowerShell), com uma pasta fora do repositório:

```
$env:LLM_MEMORY_HOME = "C:\Users\<usuário>\memoria-llm-dados"
uv run llm-memory check
```
