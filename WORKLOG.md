# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 12/12/2026 — E0: M0.2 (Projeto e ferramentas) — aprovada por critérios

**Branch:** `e0/fundacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.2), `docs/PRDs/PRD-E0-fundacao.md` (Status, M0.2, D-E0-1, D-E0-2, D-E0-5, D-E0-6), `docs/PRDs/PRD_memoria-llm.md` (situação das etapas).

**Implementação:** subagente Sonnet (esforço high), nenhuma rodada de correção; conferência dos critérios e commits pelo orquestrador. Submilestones e evidências: entrada "M0.2 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M0.2 é intermediário (nem a M0.1 nem o último) |
| Tudo atendido | M0.2.1 a M0.2.3 e os 3 critérios com evidência (entrada abaixo) |
| Suíte limpa | `uv sync --locked`, `ruff check` e `ruff format --check` limpos; 2 passaram, 0 pulados, 0,10 s; cobertura 100% (meta 90%); mutações 19/19 mortas (relatado pelo subagente; reexecutadas só no último milestone). `git ls-files --eol`: 14 arquivos, todos `i/lf`, exceto os 4 `__init__.py` vazios (`i/none`, sem texto e sem `\r`) |
| Nada a decidir | Nenhuma D-E0 aberta. Refinos `*M0.2:*` sem mudar regra decidida: `__main__.py` e `[project.scripts]` ficam para a M0.3.2 (dependem do `cli`); `readme` só na M0.3.3 (`uv_build` recusa arquivo ausente). A `description` do `pyproject.toml` é texto livre do subagente, sem especificação no PRD |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M0.2`: sem `FALHA` |
| Publicação | Commits `6e0c87d` (código) e o de documentação desta aprovação |

Próximo: M0.3 (Configuração e CLI esqueleto), delegada a subagente novo na mesma tarefa.

---

## 12/12/2026 — E0: M0.2 (Projeto e ferramentas) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 12/12/2026 e 11/12/2026 "M0.1"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, §3, §4, §5.1, §5.2, M0.2, D-E0-1, D-E0-2, D-E0-5, D-E0-6, achados 9 a 18), `pyproject.toml` e `.gitignore` do projeto descartável da M0.1 (rascunho).

Nenhum custo real: sem API; rede só para o `uv sync` (pacotes de desenvolvimento).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M0.2.1 | `pyproject.toml` (`llm-memory` 0.1.0, `requires-python >=3.12`, `dependencies = []`, `uv_build`, grupo `dev`, ruff, pytest com cobertura ≥ 90%), `.python-version` (`3.13`), `uv.lock` (10 pacotes), `.gitignore`, `.gitattributes` |
| M0.2.2 | `src/llm_memory/__init__.py` (`__version__ = "0.1.0"`) e `storage`, `ingestion`, `consolidation`, `read` (só `__init__.py`) |
| M0.2.3 | `tests/test_package.py` (2 testes): `test_package_imports_all_subpackages` e `test_version_matches_pyproject` |

### Evidências (critérios da M0.2)

| Critério | Teste e resultado |
|---|---|
| `uv sync` do lock, lint e formatação limpos | `.venv` apagada e `uv sync --locked`: 10 pacotes, sem erro; `uv lock --check` ok; `ruff check`: "All checks passed!"; `ruff format --check`: "10 files already formatted" |
| `uv run pytest` verde; `i/lf` | 2 passaram, 0 pulados, 0,14 s; cobertura 100%. Arquivos novos (11): 0 bytes `\r`; `git check-attr text eol`: `auto` e `lf`; `git ls-files --eol` (3 arquivos versionados): `i/lf`. O `i/lf` dos novos fica para o orquestrador após o commit |
| Nenhuma dependência de produção | `dependencies = []`; `anthropic` e `mcp` ausentes do `pyproject.toml` e do `uv.lock` (0 ocorrências) |

- **Mutações (19/19 mortas):** script `<rascunho>/mutar_m0_2.py`, saída completa em `mutar_m0_2.saida.txt` (mesma pasta). Sem cada subpacote (pasta removida, 4) ou sem o `__init__.py` dele (4), `test_package_imports_all_subpackages` falha; com `__version__` = `9.9.9`, `test_version_matches_pyproject` falha; com um módulo não coberto, `--cov-fail-under=90` reprova (e sem a opção o mesmo cenário passa: controle); sem o marcador `slow` registrado, `--strict-markers` reprova (e com ele passa: controle); 6 regras do ruff (E501 com `line-length = 100`, I, UP, B, SIM, F) reprovam código de prova. Código restaurado; suíte verde depois. Incluem-se 2 controles, que provam a regra como causa. Na primeira rodada o script deixou `.pyc` velho depois de restaurar a versão (mesmo tamanho, mesmo segundo): corrigido com `PYTHONDONTWRITEBYTECODE` e limpeza de `__pycache__`; a saída guardada é da rodada corrigida.
- **Suíte:** lint e formatação limpos; 2 passaram, 0 pulados, 0,14 s; cobertura total 100%; `llm_memory` 100%.

### Decisões de implementação e desvios

- **`[project.scripts]` e `__main__.py` ficam para a M0.3.2:** dependem do módulo `cli`. Anotado como `*M0.2:*` nas §5.1, §5.2 e §5.4 do PRD, sem apagar o texto original. A "Árvore" da §5.1 e o item "script `llm-memory`" ficam completos na M0.3.2.
- **Sem `readme` no `pyproject.toml`:** o README é da M0.3.3; testado no rascunho que `uv build` falha com `readme = "README.md"` sem o arquivo. Entra na M0.3.3 (`*M0.2:*` na §5.2).
- **Sem `authors`** (achado 13); `description` em português, escrita pelo subagente, é texto livre e pode ser trocada.
- **Teste de importação exige `__file__`:** sem isso, uma pasta sem `__init__.py` seria pacote de espaço de nomes e passaria.
- **Não feito (fora da M0.2):** `config.py`, `cli.py`, `__main__.py`, `README.md`, `[project.scripts]` (M0.3).

### Pendente

- Aprovação da M0.2 (verificar `i/lf` com `git ls-files --eol` depois do commit).
- Próximo: M0.3 (Configuração e CLI esqueleto).

---

## 12/12/2026 — PRD E0 v1.0 e M0.1 aprovados

**Branch:** `e0/fundacao`. Commit: `docs(e0): PRD da fundação e M0.1 (reconhecimento) aprovada`.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `docs/PRDs/PRD_memoria-llm.md`, `WORKLOG.md`.

O responsável: “aprovado”.

| Item | Registro |
|---|---|
| PRD E0 | v1.0; `[x]` na M0.1 (submilestones, critérios e linha de aprovação); Status |
| PRD mãe | v1.3: cabeçalho, Histórico e "Situação das etapas" |
| Portão | Aberto: M0.2 a M0.4 podem ser implementadas |

Pendente: nome do responsável para os cabeçalhos. Próximo: M0.2 (Projeto e ferramentas).

---

## 11/12/2026 — PRD E0: M0.1 (reconhecimento) — entregue

**Branch:** `e0/fundacao`. Sem commit: o PRD entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `WORKLOG.md`, skill `prd-etapas`.

Pedido do responsável: ao ouvir "Implemente a E0" com o portão fechado, escolheu "Rodar a M0.1 agora" (revoga o "não rode m0.1" de antes).

| Item | Registro |
|---|---|
| Python | `uv python install 3.13 3.12` em 6 s: 3.13.18 e 3.12.16; `sqlite3` 3.53.1 nas duas |
| `uv init --package --build-backend uv` | Gera só `.gitignore`, `.python-version`, `README.md`, `pyproject.toml`, `src/<nome>/__init__.py`; `requires-python >=3.13`; **copia nome e e-mail do git para `authors`** (a M0.2 omite) |
| Versões | `ruff 0.17.7`, `pytest 9.2.0`, `pytest-cov 7.1.0`; só registro: `anthropic 2.20.0`, `mcp 2.3.0` |
| Repositório | Intocado (`git status`); projeto descartável no rascunho da sessão |
| PRD E0 | v0.3: §2.3 (achados 9 a 18), evidências nos submilestones, §5.2 |

Pendente: aprovação do PRD e da M0.1 pelo responsável; nome do responsável para os cabeçalhos.

---

## 11/12/2026 — PRD E0: D-E0-1 a D-E0-6 decididas (v0.2)

**Branch:** `e0/fundacao`. Sem commit: o PRD entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E0-fundacao.md`, `WORKLOG.md`.

O responsável: “aprovo, não rode m0.1”.

| Item | Registro |
|---|---|
| D-E0-1 a D-E0-6 | Decididas como propostas (Python do `uv` 3.13 + suíte em 3.12; `.gitattributes` LF; `argparse`; `LLM_MEMORY_HOME` sem padrão; `anthropic` e `mcp` só na E2/E4; sem *hook* de pré-commit) |
| M0.1 | **Não executada** por ordem do responsável; portão da E0 segue fechado (M0.1 não aprovada) |
| PRD E0 | v0.2: Status e coluna "Proposta padrão" das seis decisões |

Pendente: execução e aprovação da M0.1 (ou dispensa explícita do responsável); nome do
responsável para os cabeçalhos.

---

## 11/12/2026 — PRD E0 Fundação (rascunho)

**Branch:** `e0/fundacao` (criada a partir de `feat/memoria-llm`, `f4272ca`). Sem commit: o PRD
entra no git com a aprovação da M0.1.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD_memoria-llm.md` (inteiro), `WORKLOG.md`,
skill `prd-etapas` (`references/modelo-prd-etapa.md`).

Medições sem custo e sem rede: `uv --version`, `uv python list --only-installed`,
`git config core.autocrlf`, `sqlite3.sqlite_version`, `reg query … LongPathsEnabled`.

| Achado | Medição |
|---|---|
| 1 `uv` | 0.13.7 |
| 2–3 Python | Só CPython 3.13.14 da Microsoft Store; nenhum 3.12 |
| 4 Ferramentas | `ruff` e `pytest` ausentes |
| 5 Fim de linha | `core.autocrlf=true` |
| 6 Caminhos longos | `LongPathsEnabled = 0`; raiz do repositório com 59 caracteres |
| 7 SQLite | 3.50.4 |

### Entregue

- `docs/PRDs/PRD-E0-fundacao.md` v0.1: objetivo, achados 1–8, escopo, especificação (ferramentas,
  configuração, CLI esqueleto), milestones M0.1–M0.4, DoD, decisões D-E0-1 a D-E0-6 com proposta.
- PRD mãe v1.1: §13.4 com a E0 em rascunho.

### Pendências e observações

- Aprovação do PRD da E0 (= aprovação da M0.1 depois de executada); decisões D-E0-1 a D-E0-6.
- Nome do responsável para os cabeçalhos.

---

## 11/12/2026 — PRD mãe aprovado (v1.0)

**Branch:** `feat/memoria-llm`. Commit: `docs: PRD mãe do memoria-llm aprovado (v1.0)`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD_memoria-llm.md` (inteiros).

O responsável, sobre o PRD mãe v0.3: “Aprovo”.

| Item | Registro |
|---|---|
| PRD mãe | v1.0: Versão, Status, Histórico e §13.4 ("Aprovado") |
| Git | Primeiro commit do repositório (PRD mãe e WORKLOG) |

Pendente: nome do responsável para o cabeçalho. Próximo: PRD da E0 (Fundação).

---

## 11/12/2026 — PRD mãe: D23 e D24 decididas (v0.3)

**Branch:** `feat/memoria-llm`. Sem commit: o PRD mãe segue aguardando aprovação.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entradas de 11/12/2026),
`docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §13.4, §15).

O responsável, sobre a proposta da D23: “teste rodando local”; sobre a da D24: “sim”.

| Item | Registro |
|---|---|
| D23 | Decidida como proposta: sem remoto e sem CI por ora; suíte local no Windows |
| D24 | Decidida como proposta: `uv`, `ruff`, `pytest`, Python 3.12 ou superior |
| PRD mãe | v0.3: cabeçalho, histórico, §13.4 e §15 (D23 e D24 movidas para "Tomadas") |

Pendente: aprovação do PRD mãe; nome do responsável para o cabeçalho.

---

## 11/12/2026 — PRD mãe: D18 decidida (v0.2)

**Branch:** `feat/memoria-llm`. Sem commit: o PRD mãe segue aguardando aprovação.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada "PRD mãe (rascunho)"),
`docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §6, §13.4, §15).

O responsável: “haiku como padrão para extrair gatilhos e intitular memoria, sonnet para consolidar”.

| Item | Registro |
|---|---|
| D18 | Decidida com a variante do responsável: Haiku 5.5 (`claude-haiku-5-5`) na extração de `trigger`s e `title`s; Sonnet 5.5 (`claude-sonnet-5-5`) na `consolidation`; ambos configuráveis. Proposta original: Sonnet 5.5 nas duas |
| PRD mãe | v0.2: cabeçalho, histórico, §6, §13.4 e §15 (D18 movida para "Tomadas") |

Pendente: aprovação do PRD mãe; nome do responsável para o cabeçalho.

---

## 11/12/2026 — PRD mãe (rascunho)

**Branch:** `feat/memoria-llm` (repositório criado nesta tarefa, sem commits). Sem commit: aguarda
aprovação.

**Documentos abertos antes da tarefa:** skill `prd-etapas` (`SKILL.md`,
`references/modelo-prd-mae.md`, `references/modelo-worklog.md`, `scripts/verificar_prd.py`);
`../metodologia_memoria_projetos/00_README.md` (inteiro) e os títulos de seção de
`01_PRINCIPIOS_E_ARQUITETURA.md`, `04_METODO_DE_TRABALHO_RESUMIVEL.md` e
`05_GOVERNANCA_CONTINUA.md`; a sessão de desenho da arquitetura de 09 a 11/12/2026.

Nenhum custo real: só leitura e escrita de documentos.

O responsável: “crie o prd”.

Parâmetros respondidos pelo responsável antes da escrita: pasta nova irmã (`memoria-llm`), Python,
servidor MCP + API da Anthropic, projeto independente da metodologia.

### Entregue

- `docs/PRDs/PRD_memoria-llm.md` v0.1: problema e objetivos (O1–O5), diagnóstico com evidências
  (M1–M6), requisitos RF-01 a RF-28 e RNF-01 a RNF-08, arquitetura (fluxo, pastas, modelo de
  dados), `consolidation`, leitura, integridade e `recovery`, plano E0–E5, riscos R1–R7, decisões
  tomadas D1–D16 e em aberto D17–D25.
- Repositório `git` em `gestao-projetos/memoria-llm`, branch `feat/memoria-llm`.

### Pendências e observações

- Aprovação do PRD mãe.
- Nome do responsável para o cabeçalho do PRD.
- Decisões em aberto: D23 e D24 são necessárias na E0; D18–D20 na E2.
- Próximo passo depois da aprovação: PRD da E0 (Fundação), a aprovar antes de qualquer código
  (Portão da skill).

---
