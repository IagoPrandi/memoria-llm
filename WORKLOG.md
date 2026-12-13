# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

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
