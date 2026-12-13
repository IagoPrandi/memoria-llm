# PRD E0 — Fundação

| Campo | Valor |
|---|---|
| Versão | 1.4 |
| Data | 12/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E0** (§13.1), RNF-01, RNF-02, RNF-03, RNF-08, decisões D16, D23, D24 |
| Pré-requisitos | PRD mãe aprovado (v1.0, 11/12/2026) |
| Branch | `e0/fundacao`, criada a partir de `feat/memoria-llm` (tag `e0-fundacao` no commit de merge) |
| Status | **E0 concluída** (12/12/2026): M0.1 a M0.4 aprovadas, Definition of Done assinada; merge `24d03c4` em `feat/memoria-llm` e tag `e0-fundacao`. Antes: **M0.4 entregue, aguardando aprovação e assinatura da DoD** (12/12/2026): clone novo de `4793ba4`, só os comandos da §1, todos com código 0 (`uv sync` 0,96 s; 74 testes, cobertura 100%); suíte verde também em 3.12.16 (74 testes, 100%); busca de segredos e de dados: 0 chave de API, 0 arquivo de dados, 0 e-mail pessoal; **1 achado** (achado 19): o nome de usuário do Windows aparece em 2 linhas do `WORKLOG.md` (caminho do rascunho); pendentes do orquestrador: M0.4.4 (PRD mãe, DoD, merge, tag) e decisão sobre o achado 19. Antes: **M0.3 concluída e aprovada por critérios** (12/12/2026, commit `6338dea`); próximo: M0.4 (ensaio do zero e encerramento). Antes: **M0.2 concluída e aprovada por critérios** (12/12/2026) |

---

## Sumário

1. Objetivo
2. Contexto
3. Escopo
4. Princípios
5. Especificação técnica
6. Rastreabilidade com o PRD mãe
7. Milestones
8. Definition of Done
9. Decisões
10. Riscos

## 1. Objetivo

Responder à pergunta da E0: **“Consigo rodar o projeto do zero nesta máquina?”**

O repositório tem só o PRD mãe e o WORKLOG. Ao fim deste PRD:

```
uv sync                         # cria o ambiente a partir do lock, do zero
uv run ruff check .             # lint limpo
uv run ruff format --check .    # formatação conferida
uv run pytest                   # suíte passa, com cobertura
uv run llm-memory --help        # CLI com ingest, consolidate, check e serve (ainda sem efeito)
```

1. **criar** o pacote `llm_memory` com a estrutura de pastas do PRD mãe (§9.2);
2. **fixar** Python, dependências e ferramentas num `uv.lock` reprodutível (D24);
3. **ler** a configuração de variáveis de ambiente, recusando pasta de dados dentro do
   repositório (RNF-03, §9.2 do PRD mãe);
4. **expor** a CLI com os quatro comandos de RF-27 como esqueleto;
5. **provar** que um clone novo chega à suíte verde só com os comandos acima.

A E0 **não** grava dados, não chama a API e não implementa nenhum comando de verdade. SQLite,
`head`s e `recovery` são E1; cliente LLM é E2.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 11/12/2026 | Consequência para este PRD |
|---|---|---|
| Repositório | Commit `f4272ca` (PRD mãe v1.0 e WORKLOG) em `feat/memoria-llm`; sem remoto (D23) | Sem push nem CI; evidência é saída de comando local |
| Código | Nenhum | A E0 cria tudo; não há `<legado>` |
| Decisões do mãe | D23 (local, sem CI) e D24 (`uv`, `ruff`, `pytest`, Python 3.12+) tomadas | Ferramentas definidas; restam versões e detalhes (§9) |

### 2.2 Medições sem custo (11/12/2026)

Comandos locais de leitura (`uv --version`, `uv python list`, `git config`, `reg query`), sem
instalar nada e sem rede.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **`uv` instalado** | `uv 0.13.7` (03/11/2026) | Base das ferramentas (D24); versão mínima registrada no README |
| 2 | **Só há Python da Microsoft Store** | Única versão: CPython 3.13.14 em `WindowsApps` | O Python da Store redireciona escritas em `AppData` e muda entre atualizações; proposta de Python gerenciado pelo `uv` (D-E0-1) |
| 3 | **Nenhum Python 3.12** | `uv python list --only-installed`: só 3.13.14 | `requires-python >= 3.12` não seria testado na versão mínima; D-E0-1 |
| 4 | **`ruff` e `pytest` ausentes** | `ruff: command not found`; `uv tool list`: nenhuma | Entram como dependências de desenvolvimento no lock, não como ferramentas globais |
| 5 | **Git converte fim de linha** | `core.autocrlf=true`; aviso "LF will be replaced by CRLF" no primeiro commit | Sem regra, o `ruff format` e o git brigam por fim de linha; `.gitattributes` (D-E0-2) |
| 6 | **Caminhos longos desativados** | `LongPathsEnabled = 0` (limite de 260 caracteres); raiz do repositório com 59 caracteres | Não afeta a E0; registra para RNF-04 na E1 (nome de arquivo = `title`) |
| 7 | **SQLite da biblioteca padrão é recente** | `sqlite3.sqlite_version` = 3.50.4 no Python 3.13.14 | Funções JSON e tabelas `STRICT` disponíveis para a E1 sem dependência extra |
| 8 | **Identidade do git configurada** | `user.name` definido | Commits da etapa sem ajuste de ambiente |

### 2.3 Medições da M0.1 (11/12/2026)

Projeto descartável em `<rascunho>` (fora do repositório); rede usada, sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 9 | **`uv` instala 3.13 e 3.12 em 6 s** | `uv python install 3.13 3.12`: 2 downloads de 21 MiB, `cpython-3.13.18` e `cpython-3.12.16`, em `%APPDATA%\uv\python` | D-E0-1 confirmada; o Python da Store (3.13.14) fica sem uso |
| 10 | **`sqlite3` idêntico nas duas versões** | 3.13.18 e 3.12.16: `sqlite_version` = 3.53.1 (a da Store, 3.50.4, era mais antiga: achado 7) | JSON e `STRICT` disponíveis em ambas; E1 sem dependência extra |
| 11 | **`uv init --package --build-backend uv` gera menos que a §5.1** | Arquivos: `.gitignore`, `.python-version` (`3.13`), `README.md`, `pyproject.toml`, `src/<nome>/__init__.py` | `.gitattributes`, `__main__.py`, subpacotes, `config.py`, `cli.py` e `tests/` são da M0.2/M0.3 |
| 12 | **O padrão do `uv init` fixa `requires-python = ">=3.13"`** | `pyproject.toml` gerado | A M0.2 escreve `>=3.12` à mão (D-E0-1) |
| 13 | **O `uv init` copia nome e e-mail do git para `authors`** | `authors = [{ name = …, email = … }]` com o e-mail pessoal do git | A M0.2 **não** inclui `authors` com e-mail (RNF-03: nada pessoal no repositório) |
| 14 | **`[project.scripts]` do `uv init` aponta para `proj:main`** | `proj = "proj:main"` | A M0.2/M0.3 aponta `llm-memory = "llm_memory.cli:main"` |
| 15 | **Versões atuais das ferramentas de desenvolvimento** | `ruff 0.17.7`, `pytest 9.2.0`, `pytest-cov 7.1.0` (`uv add --dev`; transitivas: `coverage 7.18.0`, `pluggy 1.7.0`) | `uv add --dev` grava `>=` no grupo `dev`; o lock fixa as versões (§5.2) |
| 16 | **Versões de `anthropic` e `mcp` (só registro)** | `anthropic 2.20.0`, `mcp 2.3.0` (resolução com `uv pip compile`) | Não entram no lock da E0 (D-E0-5); reavaliar na E2 e na E4 |
| 17 | **`uv_build` casa com a versão do `uv`** | `requires = ["uv_build>=0.13.7,<0.14.0"]` | README registra `uv >= 0.13.7` |
| 18 | **Repositório intocado** | `git status`: só PRD, PRD mãe, WORKLOG e `CLAUDE.md` (já existentes) | Critério da M0.1 atendido |

### 2.4 Medições da M0.4 (12/12/2026)

Clone novo de `4793ba4` e busca no histórico das 2 branches (6 commits); sem rede além do cache do `uv`, sem custo. Script de busca descartável (`busca_m0_4.py`) no rascunho; só contagens e nomes de arquivo são registrados.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 19 | **O nome de usuário do Windows está em 2 linhas do `WORKLOG.md`** | `git log --all -p` e `git grep` em `HEAD`: 2 linhas, ambas em `WORKLOG.md` (linhas 87 e 154: caminho completo do script de mutação no rascunho, `…/Users/<usuário>/AppData/…`); entraram nos commits `6e0c87d` (M0.2) e `6338dea` (M0.3); 0 ocorrências em código, testes, configuração, `pyproject.toml` e `uv.lock` | RNF-03 ("nada pessoal no repositório", achado 13) pede 0. Não é segredo, mas é dado pessoal versionado. **Resolvido em 12/12/2026** por decisão do responsável (“Trocar em HEAD e reescrever o histórico”): trecho trocado por `<rascunho>` nos 4 commits afetados com `git filter-branch` (só 2 linhas do `WORKLOG.md` mudam; os commits da M0.2 e da M0.3 ganharam hashes novos: `0127f46`, `406f58a`, `a682927`, `dc2432a`), backup e referências antigas apagados, `git log --all -p`: 0 ocorrências |
| 20 | **Duas cadeias `sk-ant-…` nos testes são valores falsos** | `tests/test_config.py` linhas 303 e 312: duas cadeias com prefixo de chave da API, sentinelas que provam que `ANTHROPIC_API_KEY` não é lida nem aparece em mensagem de erro (`test_load_reads_only_the_home_variable`, `test_load_errors_never_expose_other_variables`) | Credencial falsa em teste (RNF-02), não é chave; um *scanner* de segredos casaria `sk-ant`. Classificado como "valor falso de teste". **Resolvido em 12/12/2026** por decisão do responsável (“Trocar por texto sem prefixo sk-”): viraram texto sentinela sem prefixo, commit `2d54216`; mutações da M0.3 refeitas, 62/62 mortas; `git grep` por `sk-` em `src`, `tests`, `README.md` e `pyproject.toml`: 0 |
| 21 | **`uv run --python 3.12` recria a `.venv` e `uv run` volta ao 3.13 sozinho** | Em 3.12: "Removed virtual environment … Creating virtual environment" (0,77 s) e, na volta, de novo (0,46 s); `uv.lock` e `git status` do clone intactos | Nenhum passo manual para alternar versões; a suíte em 3.12 não deixa o clone sujo |

## 3. Escopo

**Dentro**
- `pyproject.toml`, `uv.lock`, `.python-version`, `.gitignore`, `.gitattributes`.
- Pacote `src/llm_memory/` com os subpacotes `storage`, `ingestion`, `consolidation`, `read` vazios
  (só `__init__.py`), e os módulos `config.py` e `cli.py`.
- Configuração de `ruff` e `pytest` (com cobertura) no `pyproject.toml`.
- Configuração por variável de ambiente e sua validação.
- CLI `llm-memory` com `ingest`, `consolidate`, `check` e `serve` como esqueleto.
- Testes da configuração e da CLI; `README.md` com o uso.

**Fora**
- `llm.py`, `mcp_server.py` e as dependências `anthropic` e `mcp` (E2 e E4; D-E0-5).
- Esquema do SQLite, `head`s, `recovery`, normalização de nomes (E1).
- Remoto, CI e *hooks* de pré-commit (D23; D-E0-6).

## 4. Princípios

1. **Do zero, sempre.** Todo critério vale para um clone novo com `uv sync`; nada depende do
   ambiente de quem escreveu.
2. **Nenhuma dependência sem uso.** Pacote entra no lock na etapa que o usa (D-E0-5).
3. **Dados e segredos fora do repositório.** A configuração recusa pasta de dados dentro dele; a
   chave da API nunca é lida na E0.
4. **Esqueleto honesto.** Comando não implementado diz isso e sai com código de erro; nunca finge
   sucesso.

## 5. Especificação técnica

### 5.1 Estrutura de código

```text
memoria-llm/
├── .gitattributes        * text=auto eol=lf (D-E0-2)
├── .gitignore            .venv/, __pycache__/, .coverage, htmlcov/, *.db
├── .python-version       3.13 (D-E0-1)
├── pyproject.toml        projeto, script llm-memory, ruff, pytest, cobertura
├── uv.lock
├── README.md             instalação, comandos, variáveis de ambiente
├── src/llm_memory/
│   ├── __init__.py       __version__
│   ├── __main__.py       python -m llm_memory
│   ├── config.py         leitura e validação das variáveis de ambiente
│   ├── cli.py            argparse; subcomandos esqueleto
│   ├── storage/__init__.py
│   ├── ingestion/__init__.py
│   ├── consolidation/__init__.py
│   └── read/__init__.py
└── tests/
    ├── test_config.py
    └── test_cli.py
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios.

*M0.2:* `__main__.py` depende de `cli.main` e é criado na M0.3.2, junto de `cli.py`; a M0.2 entrega `__init__.py` e os quatro subpacotes. A linha `pyproject.toml` da árvore ("script llm-memory") também só se completa na M0.3.2 (ver §5.2). O teste de fumaça da M0.2 está em `tests/test_package.py`.

*M0.3:* `__main__.py` e `cli.py` entregues na M0.3.2; `config.py` na M0.3.1; testes em `tests/test_config.py` e `tests/test_cli.py`.

### 5.2 Ferramentas e `pyproject.toml` — D24, D-E0-1, D-E0-3

- `requires-python = ">=3.12"`; `.python-version` = `3.13`, com Python gerenciado pelo `uv`
  (`uv python install`), não o da Store (achado 2). *M0.1:* o `uv init` gera `>=3.13` e `authors`
  com o e-mail do git; a M0.2 escreve `>=3.12` e **omite `authors`** (achados 12 e 13).
- *Build backend*: `uv_build`; *layout* `src/`.
- Dependências de produção: nenhuma na E0 (CLI com `argparse`, D-E0-3).
- *M0.2:* `[project.scripts]` (`llm-memory = "llm_memory.cli:main"`, achado 14) **não** entra na M0.2: o módulo `cli` é da M0.3.2, e declarar o ponto de entrada antes dele geraria um comando instalado que falha ao rodar. A M0.3.2 o declara. Pelo mesmo motivo `readme = "README.md"` só entra quando o README existir (M0.3.3): `uv_build` recusa `readme` apontando para arquivo ausente. *M0.3:* feito: `[project.scripts]` (M0.3.2) e `readme = "README.md"` (M0.3.3) declarados; `uv sync` reinstalou o pacote e o `uv.lock` não mudou (`uv lock --check` ok).
- Dependências de desenvolvimento (grupo `dev`): `ruff`, `pytest`, `pytest-cov`, com versões
  fixadas no lock.
- `ruff`: `target-version = "py312"`, `line-length = 100`, regras `E`, `F`, `I`, `UP`, `B`,
  `SIM`; `ruff format` como formatador.
- `pytest`: `testpaths = ["tests"]`, marcador `slow` registrado; `addopts` com
  `--cov=llm_memory --cov-report=term-missing` e meta de cobertura do pacote ≥ 90%
  (`--cov-fail-under=90`).

### 5.3 Configuração (`llm_memory.config`) — RNF-01, RNF-03

| Variável | Uso | Regra |
|---|---|---|
| `LLM_MEMORY_HOME` | Pasta de dados (`heads/`, `memory.db`) | Obrigatória para comandos que usam dados; caminho absoluto; **fora** do repositório; criada sob demanda só a partir da E1 (D-E0-4) |
| `ANTHROPIC_API_KEY` | Chave da API | Não lida na E0; o nome fica reservado e documentado (E2) |

- `load()` devolve um objeto imutável (`dataclass(frozen=True)`) com `home: Path`.
- Recusa, com mensagem que nomeia a variável: ausente, vazia, relativa, igual ou dentro da raiz do
  repositório (comparação depois de `resolve()`, sem diferenciar maiúsculas e minúsculas no
  Windows).
- Nenhum valor de variável aparece em mensagem de erro além do caminho de `LLM_MEMORY_HOME`.

*M0.3:* refinos que não mudam regra decidida:
- **Raiz do repositório:** o PRD não dizia como achá-la; é o primeiro ancestral do arquivo `config.py` que contém `pyproject.toml` (`config.find_repo_root`). Se nenhum for achado, `ConfigError` (sem fallback). `load(environ=None, repo_root=None)`: `None` = `os.environ` e descoberta automática; os dois são injetáveis para os testes com `tmp_path`. Numa instalação que não seja o clone (sem `pyproject.toml` acima), o erro é explícito e a CLI sai com código 1.
- **Exceção e objeto:** `config.ConfigError` e `config.Config` (`@dataclass(frozen=True)`, campo `home: Path`, já resolvido).
- **Comparação:** sobre o texto do caminho depois de `resolve()`, com `os.path.normcase` e **sem o prefixo `\\?\`** (e `\\?\UNC\`), que o `resolve()` do Windows mantém e deixaria passar uma pasta dentro do repositório (risco da §10); igual e dentro são regras separadas, e "dentro" exige o separador (`repo-dados` ao lado de `repo` é válido).
- **Valor não é aparado:** só a checagem de vazio ignora espaços; um valor com espaço à frente é relativo e recusado.
- **Mensagens:** todas nomeiam `LLM_MEMORY_HOME`; as de relativa, raiz e dentro citam o caminho dado e (as duas últimas) a raiz do repositório, que não é valor de variável.
- *M0.3 (D-E0-7):* mensagens em inglês, todas com `LLM_MEMORY_HOME`: "`LLM_MEMORY_HOME` is not set: provide the absolute path of the data folder, outside the repository"; "… is empty: …"; "… must be an absolute path, but got '<valor>'"; "… must not be the repository root (<raiz>): <caminho>"; "… must not be inside the repository (<raiz>): <caminho>"; "could not locate the repository root: no folder above <arquivo> contains pyproject.toml, so it is not possible to check that `LLM_MEMORY_HOME` is outside it". Os testes conferem os trechos "is not set", "is empty", "absolute path", "repository root" e "inside the repository".

### 5.4 CLI (`llm_memory.cli`) — RF-27 (esqueleto)

- Entrada `llm-memory` (`[project.scripts]`) e `python -m llm_memory`. *M0.2:* ambas são criadas na M0.3.2 (ver §5.1 e §5.2).
- `--version` imprime `llm_memory.__version__`; `--help` lista os quatro subcomandos.
- `ingest`, `consolidate`, `check`, `serve`: carregam a configuração (`config.load()`) e, se
  válida, escrevem em `stderr` "`<comando>`: não implementado (E1–E4)" e saem com código 2. *D-E0-7:* toda a saída da CLI é em inglês: "`<command>`: not implemented (E1–E4)"; mensagens de erro de configuração também em inglês (nomeando a variável).
- Configuração inválida: mensagem de `config` em `stderr`, código 1.
- Sem subcomando: ajuda e código 2.

*M0.3:* refinos que não mudam regra decidida:
- `--version` imprime só `llm_memory.__version__` (sem o nome do programa); `--help` e `--version` não carregam a configuração e terminam com `SystemExit(0)` do `argparse`, assim como `-h` e `<comando> --help`.
- Sem subcomando, a ajuda sai em `stderr` (é erro de uso, código 2), sem carregar a configuração.
- `main()` força UTF-8 em `stderr`: com a saída redirecionada o Windows usaria a página de código ANSI, que perderia o travessão de "E1–E4" e acentos no caminho de `LLM_MEMORY_HOME` (CLAUDE.md: UTF-8). *M0.3 (D-E0-7):* `stdout` só leva texto em inglês (ajuda e versão) e não é reconfigurado.
- *M0.3 (D-E0-7):* a ajuda é a padrão do `argparse` (`-h, --help`, `--version`), com descrições dos quatro subcomandos em inglês (`COMMAND`, título `commands`); `<comando> --help` também lista "not implemented".
- Subcomando desconhecido é recusado pelo `argparse` (código 2, sem carregar a configuração); as mensagens internas do `argparse` (`usage:`, `invalid choice`) ficam em inglês, sem tradução (D-E0-7).

### 5.5 Segurança e robustez

- Nenhum segredo lido, gravado ou registrado na E0.
- `.gitignore` cobre `*.db` e `.venv/` para impedir dados ou ambiente no repositório.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RNF-01 Local, Windows, biblioteca padrão | §5.2, §5.3 | M0.2, M0.3 |
| RNF-02 Sem custo em teste | §3 (nenhum cliente LLM na E0), §5.2 | M0.2 |
| RNF-03 Segredos fora do repositório | §5.3, §5.5 | M0.3, M0.4 |
| RNF-08 Teste nomeado e mutação por regra | §7 | M0.3 |
| RF-27 CLI (esqueleto) | §5.4 | M0.3 |
| Critério de saída E0: ambiente recriado do zero e suíte vazia passando com lint limpo | §1, §5.2 | M0.4 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M0.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M0.1 — Reconhecimento (Python gerenciado, `uv init` e versões das dependências)

Objetivo: confirmar com execução real o que a §2.2 só inferiu. Nenhum código de produção; scripts
e projetos descartáveis no rascunho da sessão, resultados no WORKLOG. Usa rede (download do Python
e consulta ao índice de pacotes), sem custo. A aprovação da M0.1 é a aprovação deste PRD: o código
de produção da etapa começa depois dela.

- [x] **M0.1 aprovado** (12/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M0.1.1** — `uv python install 3.13 3.12` num projeto descartável: tempo, pasta e versões *6 s; 3.13.18 e 3.12.16 em `%APPDATA%\uv\python` (achado 9)*
- [x] **M0.1.2** — `uv init --package --build-backend uv` descartável: estrutura gerada comparada à §5.1 *achados 11 a 14, 17*
- [x] **M0.1.3** — Versões atuais de `ruff`, `pytest` e `pytest-cov` no índice; versões de `anthropic` e `mcp` só registradas (para E2 e E4) *achados 15 e 16*
- [x] **M0.1.4** — Ajustes registrados neste PRD (§2.3, §5, decisões) *§2.3 e §5.2 (sem `authors`, `requires-python`, script)*

**Critérios de aprovação**

- [x] Python 3.13 e 3.12 gerenciados pelo `uv` rodam `python -c "import sqlite3"` com sucesso. *3.13.18 e 3.12.16: `sqlite3` 3.53.1 (achado 10)*
- [x] Nenhum arquivo criado no repositório além deste PRD, do PRD mãe e do WORKLOG. *`git status` após a M0.1 (achado 18)*

### M0.2 — Projeto e ferramentas

Objetivo: repositório instalável do zero, com lint, formatação e testes rodando.

- [x] **M0.2 aprovado** (12/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M0.2.1** — `pyproject.toml`, `.python-version`, `uv.lock`, `.gitignore`, `.gitattributes` (§5.1, §5.2) *`pyproject.toml`: `llm-memory` 0.1.0, `requires-python >=3.12`, `dependencies = []`, `uv_build>=0.13.7,<0.14.0`, grupo `dev` (`ruff>=0.17.7`, `pytest>=9.2.0`, `pytest-cov>=7.1.0`), ruff (`py312`, 100, `E F I UP B SIM`), pytest (`testpaths`, marcador `slow`, `--cov=llm_memory --cov-report=term-missing --cov-fail-under=90`); sem `authors`, sem `readme`, sem `[project.scripts]` (refinos `*M0.2:*` na §5.2). `.python-version` = `3.13`. `uv.lock` com 10 pacotes (ruff 0.17.7, pytest 9.2.0, pytest-cov 7.1.0, coverage 7.18.0, pluggy 1.7.0 etc.), sem caminho nem e-mail pessoal. `.gitignore`: `.venv/`, `__pycache__/`, `.coverage`, `htmlcov/`, `*.db`. `.gitattributes`: `* text=auto eol=lf` (`git check-attr`: `text: auto`, `eol: lf`)*
- [x] **M0.2.2** — Pacote `llm_memory` com `__version__`, `__main__.py` e os quatro subpacotes vazios *`src/llm_memory/__init__.py` com `__version__ = "0.1.0"` (mesma string do `pyproject.toml`, sem dependência; `test_version_matches_pyproject` compara com `importlib.metadata.version("llm-memory")`); `storage`, `ingestion`, `consolidation` e `read` com `__init__.py` vazio. `__main__.py` fica para a M0.3.2 (`*M0.2:*` na §5.1)*
- [x] **M0.2.3** — Teste de fumaça `test_package_imports_all_subpackages` *`tests/test_package.py`: importa os quatro subpacotes e exige `__file__` (um subpacote só com pasta, sem `__init__.py`, seria pacote de espaço de nomes e passaria sem essa checagem); mutações: 19/19 mortas, script `mutar_m0_2.py` no rascunho*

**Critérios de aprovação**

- [x] `uv sync` a partir do lock termina sem erro; `uv run ruff check .` e `uv run ruff format --check .` limpos. *`.venv` apagada e `uv sync --locked`: 10 pacotes instalados, sem erro; `uv lock --check` ok; `ruff check`: "All checks passed!"; `ruff format --check`: "10 files already formatted"*
- [x] `uv run pytest` verde; `git ls-files --eol` mostra `i/lf` em todos os arquivos de texto versionados. *2 passaram, 0 pulados, 0,14 s (do zero: 0,41 s); cobertura 100% (meta 90%). Sem `git add`, o `i/lf` foi conferido pelo orquestrador após o commit (`git ls-files --eol`: 14 arquivos, todos `i/lf`, exceto os 4 `__init__.py` vazios, `i/none`, sem texto e sem `\r`): `git ls-files --eol` hoje só lista os 3 arquivos já versionados, todos `i/lf`; nos 11 arquivos novos, 0 bytes `\r` e `git check-attr text eol` = `auto` e `lf`*
- [x] Nenhuma dependência de produção no `pyproject.toml` (D-E0-5). *`dependencies = []`; `anthropic` e `mcp` ausentes do `pyproject.toml` e do `uv.lock`*

### M0.3 — Configuração e CLI esqueleto

Objetivo: configuração validada e CLI com os quatro comandos, documentadas no README.

- [x] **M0.3 aprovado** (12/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M0.3.1** — `config.load()` com as regras da §5.3 e testes por regra *`src/llm_memory/config.py` (`ConfigError`, `Config`, `find_repo_root`, `load`); `tests/test_config.py`: 37 testes, um por regra (ausente, vazia, relativa, raiz, dentro, caixa, prefixo `\\?\`, válida, sem criar pasta, só `LLM_MEMORY_HOME` lida); refinos `*M0.3:*` na §5.3*
- [x] **M0.3.2** — CLI da §5.4 e testes por comando e por código de saída *`src/llm_memory/cli.py`, `src/llm_memory/__main__.py`, `[project.scripts] llm-memory = "llm_memory.cli:main"`; `tests/test_cli.py`: 35 testes chamando `main([...])` direto (mais `runpy` e 3 subprocessos para `python -m llm_memory`; `test_output_is_utf8_when_redirected` prova o travessão de "not implemented (E1–E4)" e `test_error_message_with_non_ascii_path_is_utf8_when_redirected` o caminho acentuado); saída toda em inglês (D-E0-7); `uv run llm-memory --help` e `uv run python -m llm_memory --help`: código 0; `uv.lock` inalterado; refinos `*M0.3:*` na §5.4*
- [x] **M0.3.3** — `README.md`: instalação, comandos, variáveis de ambiente, versão mínima do `uv` *`README.md` em português (`uv >= 0.13.7`, achado 17; `uv sync`; os quatro comandos de verificação; os quatro subcomandos como esqueleto com código 2; `LLM_MEMORY_HOME` obrigatória e `ANTHROPIC_API_KEY` reservada; Python 3.13 gerenciado pelo `uv`, código aceita >= 3.12); `readme = "README.md"` no `pyproject.toml`; `test_pyproject_declares_the_llm_memory_script`*
- [x] **M0.3.4** — Mutação de cada regra da §5.3 e da §5.4 (remover a regra, ver o teste falhar, restaurar), registrada *62/62 mortas, refeitas após a D-E0-7 com os textos em inglês (27 em `config.py`, 31 em `cli.py`/`__main__.py`, 4 no `pyproject.toml`/README); script `mutar_m0_3.py` e saída `mutar_m0_3.saida.txt` no rascunho; relatado pelo subagente*

**Critérios de aprovação**

- [x] Testes nomeados para: variável ausente, vazia, relativa, igual à raiz do repositório, dentro dele (inclusive com maiúsculas diferentes), válida. *`test_load_rejects_missing_variable`, `test_load_rejects_empty_or_blank_variable`, `test_load_rejects_relative_home`, `test_load_rejects_home_equal_to_repo_root`, `test_load_rejects_home_inside_repo`, `test_load_rejects_home_inside_repo_case_insensitive` (e `..._equal_to_repo_root_case_insensitive`), `test_load_accepts_valid_home_outside_repo`*
- [x] Testes nomeados para: `--version`, `--help`, cada subcomando com configuração válida (código 2) e inválida (código 1), sem subcomando. *`test_main_version_prints_package_version_and_exits_zero`, `test_main_help_lists_the_four_subcommands_and_exits_zero`, `test_subcommand_with_valid_config_returns_2_and_reports_not_implemented[ingest|consolidate|check|serve]`, `test_subcommand_with_missing_config_returns_1_and_reports_the_variable[...]`, `test_main_without_subcommand_prints_help_and_returns_2`*
- [x] Cobertura do pacote ≥ 90%; lint e formatação limpos. *74 passaram, 0 pulados, 0,8 s; cobertura total 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); `ruff check`: "All checks passed!"; `ruff format --check`: "16 files already formatted"*
- [x] Todas as mutações mortas (relatado pelo subagente, script e saída no rascunho). *62/62 mortas; suíte dos dois módulos verde depois de restaurar; `git status` só com os arquivos da M0.3*

### M0.4 — Ensaio do zero e encerramento

Objetivo: provar o critério de saída da E0 num clone novo e encerrar a etapa.

- [x] **M0.4 aprovado** (12/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M0.4.1** — Clone local novo da branch numa pasta do rascunho; só os comandos da §1; saída registrada *`git clone --branch e0/fundacao` em `<rascunho>/clone_m0_4` (0,2 s), HEAD `4793ba4`; `CLAUDE.md` (sem versionar) não vem no clone. Sem variável de ambiente e sem `pip`, nesta ordem, todos com código 0: `uv sync` (0,96 s; CPython 3.13.18, `.venv` criada, 10 pacotes instalados, `llm-memory==0.1.0` construído do clone), `uv run ruff check .` ("All checks passed!", 0,47 s), `uv run ruff format --check .` ("15 files already formatted", 0,15 s; o repositório real diz 16 porque o `ruff` 0.17 também confere `.md` e conta o `CLAUDE.md` sem versionar), `uv run pytest` (74 passaram, 0 pulados, 0,81 s de teste, 2,71 s de ponta a ponta; cobertura total 100%, meta 90%), `uv run llm-memory --help` (código 0, 0,21 s; lista `ingest`, `consolidate`, `check` e `serve`). `uv sync --locked` (0,06 s, código 0) e `git diff uv.lock` vazio: o lock não muda. `git status` do clone vazio no fim (só `.venv`, `.coverage`, `.pytest_cache`, `.ruff_cache` e `__pycache__`, ignorados). `git ls-files --eol`: 16 arquivos `i/lf w/lf` e 4 `__init__.py` vazios `i/none w/none` (esperado); 0 bytes `\r` nos 20 arquivos versionados*
- [x] **M0.4.2** — Suíte também no Python 3.12 (`uv run --python 3.12 pytest`) (D-E0-1) *`uv run --python 3.12 python --version`: CPython 3.12.16; `uv run --python 3.12 pytest`: 74 passaram, 0 pulados, 0,92 s, cobertura 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); `uv run --python 3.12 ruff check .`: "All checks passed!"; todos com código 0. De volta ao 3.13 com `uv run pytest` (a `.venv` é recriada sozinha pelo `.python-version`): CPython 3.13.18, 74 passaram, 0,77 s, cobertura 100%; depois `uv sync --locked`, `ruff check` e `ruff format --check` também com código 0 e `git status` do clone vazio. Nenhuma falha em 3.12 (achado 21)*
- [x] **M0.4.3** — Busca de segredos e de dados no repositório e no histórico *`busca_m0_4.py` (rascunho; só leitura) sobre o repositório real e o clone: `git log --all -p` (2 branches, 6 commits, 2.803 linhas), `git log --all --name-only --pretty=format:` (20 caminhos), `git grep` em `HEAD` e `uv.lock`; resultados idênticos nos dois. (a) `sk-ant`: 2 linhas em `tests/test_config.py` (valores falsos de teste, achado 20); `sk-`: as mesmas 2; `ANTHROPIC_API_KEY=`: 0; `ANTHROPIC_API_KEY`/`api_key` (sem caixa): 14 linhas no histórico e 12 em `HEAD`, em `README.md` (1), `WORKLOG.md` (2), este PRD (2 em `HEAD`), `config.py` (1) e `tests/test_config.py` (6), todas como **nome, sem valor** (README e `config.py` dizem "reservada, não lida"; o PRD e o WORKLOG citam o nome); `Bearer `: 0; `password`: 0. (b) `*.db`, `*.sqlite*`, `heads/`, `memory.db`: 0 caminhos no histórico e 0 em `git ls-files`. (c) e-mail pessoal do git: 0 linhas no histórico, 0 em `HEAD` e 0 em `uv.lock`; nome de usuário do Windows: **2 linhas** em `WORKLOG.md` (achado 19), 0 em `uv.lock`; nome (`user.name`) do git: 0. `uv.lock`: 0 em todos os padrões. Contagens medidas em `4793ba4`, antes das edições desta entrega (que citam os nomes dos padrões)*
- [x] **M0.4.4** — PRD mãe (§13.4, cabeçalho), Definition of Done, merge `--no-ff` em `feat/memoria-llm` e tag `e0-fundacao` merge e tag feitos em 12/12/2026

**Critérios de aprovação**

- [x] No clone novo: `uv sync`, lint, formatação, `pytest` e `llm-memory --help` passam sem nenhum passo manual extra. *M0.4.1: cinco comandos com código 0, sem variável de ambiente nem `pip`; 74 passaram, cobertura 100%; `uv sync --locked` sem mudar o lock; clone limpo*
- [x] Suíte verde em Python 3.13 e 3.12. *M0.4.2: 74 passaram nas duas (3.13.18 e 3.12.16), cobertura 100% nas duas, 0,77 s e 0,92 s*
- [x] `git log --all -p` sem chave de API, sem `*.db` e sem pasta de dados. *M0.4.3: 0 chave de API (as 2 cadeias de teste com prefixo de chave eram sentinelas falsas, trocadas no commit `2d54216`, achado 20; o nome `ANTHROPIC_API_KEY` aparece sem valor), 0 `*.db`/`*.sqlite*`/`heads/`/`memory.db`. O nome de usuário do Windows em 2 linhas do `WORKLOG.md` (achado 19) foi removido de todo o histórico (reescrita autorizada); `git log --all -p`: 0 ocorrências*
- [x] Checklist da §8 completo e assinado pelo responsável. **Assinado pelo responsável em 12/12/2026** (“tudo aprovado. pode fechar e0”) *evidências dos itens da §8 que os resultados provam, na própria §8*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M0.1 Reconhecimento | PRD mãe aprovado; D-E0-1 | 0,15 d |
| M0.2 Projeto e ferramentas | M0.1; D-E0-1, D-E0-2, D-E0-5 | 0,25 d |
| M0.3 Configuração e CLI | M0.2; D-E0-3, D-E0-4 | 0,4 d |
| M0.4 Ensaio do zero e encerramento | M0.3 | 0,2 d |
| **Total** | | **≈ 1 dia útil** (o PRD mãe estimava 1 d) |

## 8. Definition of Done da E0

**Assinada pelo responsável em 12/12/2026**: “tudo aprovado. pode fechar e0”. Ensaio do zero repetido em clone novo do commit final `bcf5e82`: `uv sync`, lint, formatação, `pytest` (74 passaram, cobertura 100%) e `llm-memory --help` com código 0; `uv run --python 3.12 pytest` 74 passaram; `uv sync --locked` sem mudar o lock.

- [x] Todos os critérios de M0.1–M0.4 marcados, com evidência. *M0.1 a M0.3 já marcados; os da M0.4 têm evidência acima e foram aprovados e assinados pelo responsável em 12/12/2026*
- [x] Clone novo chega à suíte verde só com `uv sync` e `uv run`. *M0.4.1: clone de `4793ba4`, `uv sync` e `uv run` (`ruff check`, `ruff format --check`, `pytest`, `llm-memory --help`), todos com código 0; 74 passaram, cobertura 100%; `uv sync --locked` sem mudar o lock*
- [x] Suíte verde em Python 3.13 e 3.12; cobertura do pacote ≥ 90%. *M0.4.2: 74 passaram em 3.13.18 (0,81 s e 0,77 s) e em 3.12.16 (0,92 s); cobertura 100% nas duas, meta 90%*
- [x] Configuração recusa pasta de dados dentro do repositório. *`test_load_rejects_home_inside_repo` e `test_load_rejects_home_inside_repo_case_insensitive` (M0.3), verdes no clone, em 3.13 e 3.12 (74 passaram)*
- [x] Nenhuma credencial no código, na configuração, em log ou no histórico git. *M0.4.3: 0 chave de API real no histórico (`git log --all -p`), em `HEAD` e em `uv.lock`; as 2 cadeias de teste com prefixo de chave foram trocadas por texto sentinela (achado 20, commit `2d54216`) e `ANTHROPIC_API_KEY` só aparece como nome; 0 `*.db`, `heads/` e `memory.db`; nenhum log gravado pela E0. Achado 19 resolvido: o nome de usuário do Windows foi removido de todo o histórico (reescrita autorizada pelo responsável); `git log --all -p`: 0 ocorrências**decisão pendente** (proposta: trocar o trecho por `<rascunho>` em `HEAD`, em commit próprio, ou aceitar o risco; reescrever o histórico não vale a pena sem remoto e com 6 commits, mas é possível antes do primeiro push)*
- [x] README suficiente para iniciar a E1 sem contexto adicional. *Aprovado pelo responsável em 12/12/2026. `README.md` (M0.3.3) cobre instalação, os 5 comandos, os 4 subcomandos como esqueleto com código 2 e as variáveis de ambiente; a releitura para "iniciar a E1 sem contexto" é do responsável*
- [x] Merge e tag realizados; PRD mãe atualizado. *Merge `--no-ff` `24d03c4` em `feat/memoria-llm`, tag anotada `e0-fundacao`; PRD mãe v1.6 (cabeçalho, histórico, §13.4 e desvios), 12/12/2026* *(M0.4.4: merge `--no-ff` em `feat/memoria-llm`, tag `e0-fundacao`, PRD mãe §13.4 e cabeçalho)*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E0-1 | Qual Python usar, já que só existe o da Microsoft Store e nenhum 3.12 (achados 2 e 3)? | M0.1 | **Proposta**: Python gerenciado pelo `uv`, 3.13 em `.python-version`; `requires-python >= 3.12` e a suíte também em 3.12 no ensaio final (M0.4.2). O da Store fica sem uso no projeto. **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-2 | Como evitar o conflito de fim de linha com `core.autocrlf=true` (achado 5)? | M0.2 | **Proposta**: `.gitattributes` com `* text=auto eol=lf`; não mexer na configuração global do git. **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-3 | Qual biblioteca para a CLI? | M0.3 | **Proposta**: `argparse` da biblioteca padrão; quatro subcomandos não justificam dependência (RNF-01). **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-4 | `LLM_MEMORY_HOME` tem valor padrão? | M0.3 | **Proposta**: não; ausente é erro claro nos comandos que usam dados. Evita gravar dados num lugar que o responsável não escolheu. **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-5 | `anthropic` e `mcp` entram no lock já na E0? | M0.2 | **Proposta**: não; entram na E2 e na E4, quando usadas (Princípio 2). A M0.1 só registra as versões. **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-6 | *Hook* de pré-commit para `ruff`? | M0.2 | **Proposta**: não por ora; sem CI (D23), o lint roda nos critérios de cada milestone. Reavaliar se aparecer commit sem lint. **Decidido em 11/12/2026** (responsável confirmou a proposta) |
| D-E0-7 | Os textos internos do `argparse` (`usage:`, `options:`, `invalid choice`, `the following arguments are required`) saem em inglês na CLI; o resto é português. Traduzir? (`CLAUDE.md`: ortografia correta e idioma da UI) | M0.3 | **Proposta**: traduzir (~40 linhas: formatador com prefixo `uso:`, título `opções`, subclasse de `ArgumentParser.error` com as mensagens em português), com teste por mensagem, em rodada de correção da M0.3 pelo mesmo subagente. Alternativa: manter em inglês (menos código, mas a CLI mistura dois idiomas). **Decidido em 12/12/2026 com a variante** (implementado na M0.3): o responsável pediu “manter textos internos e cli em inglês” e, perguntado, escolheu “Tudo em inglês”: **toda a saída da CLI** (ajuda, descrições, “not implemented”, erros de configuração) passa a ser em inglês, junto com os textos do `argparse`; README e documentos seguem em português |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Download do Python pelo `uv` falhar (rede, proxy) | M0.1 mede antes de qualquer código; alternativa é instalar o 3.12/3.13 do python.org |
| Comparação de caminhos no Windows (maiúsculas, `\\?\`, unidades) deixar passar pasta dentro do repositório | Testes com maiúsculas diferentes e caminho relativo resolvido (M0.3) |
| Versão nova de `ruff` mudar a formatação | Versão fixada no lock; atualização só como tarefa própria |
