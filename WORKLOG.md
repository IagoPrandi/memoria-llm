# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 13/12/2026 — E1: M1.8 aprovada; Definition of Done assinada

**Branch:** `e1/armazenamento`. Commits: `6626f83` (`feat(e1): M1.8 — heads no SQLite e enxugamento`)
e o `docs(e1)` desta entrada.

**Documentos abertos antes da tarefa:** relatório do subagente da M1.8; `git status`, `git diff
--stat`; `surface.py` (`exit_surface`), `db.py` (esquema `heads`, `create_head`), diff de
`config.py`; Status, M1.8 e §8 do PRD da E1; `references/modelo-worklog.md` §5.

O responsável: “aprovado, pode fazer o merge e a tag”.

| Item | Registro |
|---|---|
| Subagente | `effort` high: integridade de dados persistidos (esquema e transações) |
| Revisão do orquestrador | Escopo do diff só em `storage/`, `config.py`, testes, README, PRD e WORKLOG; `pyproject.toml`, `uv.lock` e `.gitignore` intocados. Lint e formatação limpos; `uv run pytest -q` (inteira, 3.13): 320 passaram em 6,4 s, cobertura 100%; `verificar_prd.py` e `verificar_portao.py --milestone M1.8` OK; busca dos termos removidos em `src/` e `tests/`: 0 linhas |
| Python 3.12 | 320 passaram (relatado pelo subagente) |
| Mutações | 10/10 mortas, só regras de integridade (relatado pelo subagente; `mutar_m1_8.py` no rascunho) |
| Segredos | 0 `*.db` e 0 `heads/` no histórico; 0 `ANTHROPIC_API_KEY` com valor; `sk-ant-` só como prefixo citado em documentos |
| Refinos `*M1.8:*` | sem o limite de 300 caracteres do `title` (existia pelo nome de arquivo; teto, se preciso, na E3); recusa do substituto isolado mantida; `check` com `hot_journal` ou `unknown_schema_version` relata só esse problema |
| Definition of Done | Assinada; itens marcados com evidência |

---

## 13/12/2026 — E1: M1.8 (`head`s no SQLite e enxugamento) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda revisão do orquestrador.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; `docs/PRDs/PRD-E1-armazenamento.md` (§5.0 e M1.8, colados na tarefa); `src/llm_memory/storage/` (`db.py`, `surface.py`, `store.py`, `layout.py`, `check.py`, `__init__.py`, `normalize_title` de `filenames.py`); `src/llm_memory/config.py` (regra dos 120 caracteres); `tests/storage/` e `tests/` (estrutura, `test_db.py`, `test_check.py`, `test_ensaio_falha.py`, `test_cli.py`, `test_config.py`); `README.md` (`check`, pasta de dados, o que fazer quando o `check` acusa).

### Entregue
- `src/llm_memory/storage/db.py`: esquema v1 redefinido (tabela `heads`, índice `heads_title`, `linked_by` sem `read`, sem `pending_*`), `HeadRow`, `normalize_title`, `create_head`, `get_head`, `heads_list`, `ids_for_title`; saem `create_memory_record`, `record_exit`, `delete_pending_*` e as consultas de `pending_*`.
- `src/llm_memory/storage/surface.py`: `exit_surface` numa transação, com o passo 0 lendo `heads`, as inserções em `memories`, a cópia de `trigger`s (`merged`), a atualização do sucessor (`superseded`) e a remoção da linha de `heads`.
- `src/llm_memory/storage/store.py`: fachada fina sobre `Database` e `exit_surface`, sem `recovery`.
- `src/llm_memory/storage/check.py`: 8 `code`s por consulta SQL em `mode=ro`.
- `src/llm_memory/storage/layout.py`, `storage/__init__.py`, `config.py`: layout só com `home` e `db_path`; reexport enxuto; sem o limite de 120 caracteres.
- Apagados: `filenames.py`, `head_format.py`, `heads.py`, `recovery.py` e `test_filenames.py`, `test_head_format.py`, `test_heads.py`, `test_recovery.py`, `test_ensaio_5000_heads.py`.
- `tests/`: `test_db.py` (128), `test_surface.py` (33), `test_check.py` (38), `test_ensaio_falha.py` (16, 8 `slow`), `test_layout.py` (6), `test_store.py` (6), `test_cli.py` (52), `test_config.py` (39); total 320 (eram 1.067).
- `README.md`: `check`, pasta de dados e tabela dos 8 `code`s, sem `heads/`, `recovery` nem o limite de 120 caracteres.
- `docs/PRDs/PRD-E1-armazenamento.md`: Status, notas de evidência da M1.8 e da §8, refinos `*M1.8:*` na §5.0.

### Evidências (critérios da M1.8)
| Critério | Evidência |
|---|---|
| Falha em `before_commit` e queda real | `test_ensaio_falha.py`: exceção (4 operações) e queda real com `os._exit(1)` (4 + 4 com diário quente, `slow`); banco igual (dump) e `check == []` |
| Estado de cada saída; recusas sem alterar o banco | `test_surface.py` (33 testes, 24 recusas; `refused()` confere o dump igual) |
| Um teste por `code`; `check` não altera nada | `test_check.py` (38); `test_check_changes_nothing_and_creates_nothing[4 estados]` |
| `heads_list()` com 5.000 `head`s < 1 s | `test_heads_list_with_5000_heads_takes_less_than_a_second` (não precisou de `slow`) |
| Busca de termos proibidos | 0 linhas em `src` e `tests` |
| Suíte 3.13 e 3.12, cobertura, lint, mutações | 3.13.18: 312 rápidos em 4,6 s + 8 lentos em 2,9 s; 3.12.16: 312 em 6,2 s + 8 em 2,7 s; 320 juntos em 7,3 s e 8,0 s; cobertura 100% (449 instruções); `ruff` limpo; mutações 10/10 mortas (`mutar_m1_8.py` no rascunho): imutabilidade (2), `CHECK` de `heads`, `exit_surface` em duas transações, lista vazia em `create_head`, D-E1-14, `foreign_keys`, `BEGIN IMMEDIATE`, `broken_merge` sem `excerpts`, `hot_journal` |
| Conferência real (pasta temporária, `LLM_MEMORY_HOME`) | script com 6 `event`s, 5 `head`s e as 3 saídas: `llm-memory check` saiu 0 (`check: no problems found`); pasta ausente saiu 1 (`data folder does not exist: ...`, nada criado); `trigger` órfão inserido à mão com `foreign_keys` desligado saiu 3 (`sqlite_integrity: foreign_key_check: ...` e `orphan_trigger: memory 999 ...`) |

### Decisões de implementação e desvios
- `*M1.8:*` anotados na §5.0 do PRD: `normalize_title` recusa também o substituto isolado; o passo 0 roda dentro da transação; `check` com `hot_journal` ou `unknown_schema_version` relata só esse problema; `Store` ganha as consultas e perde `recover`, `read_head` e afins.
- Questão com proposta: a `normalize_title` da M1.3 limitava o `title` a 300 caracteres, por causa do nome de arquivo; a §5.0 lista só NFC, vazio, controle e quebra de linha, então o limite não foi levado. Proposta: manter sem limite (o SQLite aceita qualquer tamanho); se o responsável quiser um teto contra `title` gigante vindo do LLM, a E3 o impõe ao validar a saída do modelo.
- Questão com proposta: o critério pede “`check` sem problemas” depois da queda real com o diário do cabeçalho zerado, mas o `check` acusa `hot_journal` enquanto o arquivo existir; os testes conferem `check == []` **depois** da reabertura da `Store` (que apaga o diário, D-E1-14), como o critério diz (“reabertura da `Store` e `check` sem problemas”).
- A cobertura só de lentos (`-m slow`) fica abaixo de 90% porque o `addopts` aplica `--cov-fail-under` a qualquer seleção; a suíte inteira e a rápida passam.

### Pendente
- M1.8.5: DoD, merge e tag (responsável).

---

## 13/12/2026 — E1: M1.8 (`head`s no SQLite) incluída; D-E1-16 a D-E1-19 decididas; M1.7 substituída

**Branch:** `e1/armazenamento`. Commits: `1035e5c` (M1.7 entregue, preservada sem aprovação) e o
`docs(e1)` desta entrada. Código da M1.8 delegado em seguida.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD_memoria-llm.md` (inteiro),
`docs/PRDs/PRD-E1-armazenamento.md` (§1 a §5.8, M1.7, §8 a §10 por trecho), `src/llm_memory/storage/`
(`__init__.py`, `store.py`, `layout.py`, `errors.py`, `db.py`, `surface.py`, contorno de
`check.py`), `src/llm_memory/cli.py`, contagem de linhas e de testes de `src/` e `tests/`, skill
`prd-etapas` (`SKILL.md` §7).

Análise de excesso pedida pelo responsável (“analise o prd-e1 para determinar se houve
implementação de testes em excesso e over engeneering…”): ≈ 2.100 linhas em `storage/` contra
≈ 7.500 de testes (1.067 casos); a mesma matriz de quedas em 5 arquivos; `check` com 17 `code`s
contra 3 do RF-28; a D8 (`head`s em `.md`, que ninguém lê diretamente, D15) apontada como causa
raiz de nomes de arquivo, parser próprio, registros de intenção, `recovery`, índice em memória e
da maior parte do `check`; e riscos de excesso nas etapas seguintes (`rename` com registro de
intenção, matriz de quedas na E3, consolidação na leitura, hipótese só testada na E5).

O responsável: “mudar heads para SQLite. manter: late event grava memórias isolated. suas demais propostas estão aceitas”.
Perguntado se o plano incluía o ajuste das demais etapas (“está incluso o ajuste das demais
etapas?”), o plano ganhou a tabela por etapa e foi aprovado.

| Item | Registro |
|---|---|
| D-E1-16 | `head`s na tabela `heads` do SQLite; criação e saída da `surface` numa transação cada; sem `heads/`, `pending_creates`, `pending_exits` nem `recovery`; esquema v1 redefinido (§5.0 do PRD da E1). Substitui D-E1-1, D-E1-4, D-E1-5, D-E1-6, D-E1-7, D-E1-13 e, em parte, D-E1-9 |
| D-E1-17 | Sem `collides_with`, sufixo e `rename`; `title` repetido é índice não único (RF-06, RF-12, D13) |
| D-E1-18 | Matriz de quedas só em `test_ensaio_falha.py`; queda real `slow`; cobertura 90%; mutação só em integridade |
| D-E1-19 | Sem o limite de 120 caracteres em `LLM_MEMORY_HOME`; sem consolidação na leitura e sem `linked_by = read` (RF-21, D9). Mantido: `late event` → `isolated` (D11) |
| M1.7 | Entregue e não aprovada; substituída pela M1.8; M1.7.5 (encerramento) transferida para a M1.8.5 |
| PRD-E1 | v1.1: Status curto, §3 e §5.0 novas, M1.8, resumo, DoD, decisões, riscos |
| PRD mãe | v1.10: D8, D9 e D13 alteradas; RF-06, RF-12, RF-13, RF-14, RF-16, RF-17, RF-19, RF-21, RNF-04, RNF-08, O4, UC5, UC6, §9, §10.2, §11, §12.4, §13 (E5a nova entre E2 e E3; E3 3 d; E4 2 d; E5 vira E5b), R4, R5 |
| Skill `prd-etapas` | Ajuste da §7 (mutação só em integridade, sem reexecutar as anteriores; matriz de falha num arquivo; processo real como lento; Status curto; cobertura do `pyproject`) |

O histórico do Status do PRD da E1 até a M1.7 fica no commit `1035e5c`.

### Pendente

- M1.8.1 a M1.8.4: implementação por subagente (Sonnet, esforço high: integridade de dados persistidos).
- M1.8.5: DoD, merge e tag, com autorização do responsável.

---

## 13/12/2026 — E1: revisão da M1.7 pelo orquestrador; D-E1-14 e D-E1-15 decididas

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação da M1.7 e assinatura da Definition of Done.

**Documentos abertos antes da tarefa:** relatórios do subagente da M1.7 e da correção do achado 23, `git diff src/` (`db.py`), `docs/PRDs/PRD-E1-armazenamento.md` (M1.7, §8, §9), `WORKLOG.md` (entrada da M1.7).

O responsável, sobre as duas questões da entrega: achado 23 — “Escrita mínima ao abrir (Recomendado)” (D-E1-14); sentinelas `sk-ant-` da E0 no histórico — “Aceitar como estão (Recomendado)” (D-E1-15).

| Item | Conferência do orquestrador |
|---|---|
| Incidente da reexecução de mutações | `git diff HEAD -- src pyproject.toml uv.lock .gitignore` vazio antes da correção: `src/` idêntico ao commit `108f112` |
| Correção D-E1-14 | `db.py`: `Database.open(write=True)` termina com `_discard_stale_journal()` (transação com `PRAGMA user_version = 1`); diff de 13 linhas, leitura inalterada; os 4 testes do ensaio real em `before_commit` sem `xfail`, passando |
| Lint e formatação | `ruff check` e `ruff format --check` limpos (38 arquivos) |
| Suíte inteira (com os lentos) | 3.13.18: 1.067 passaram, 0 `xfail`, 0 pulados, 307,7 s; 3.12.16: 1.067 passaram, 209,2 s; cobertura 100% (1.091 instruções) nas duas; o `uv run` seguinte voltou sozinho ao 3.13 |
| Mutações reexecutadas pelo orquestrador, em sequência | 761/761 mortas: M1.2 116/116, M1.3 168/168, M1.4 101/101, M1.5 129/129, M1.6 150/150, M1.7 12/12, D-E1-14 4/4, M0.3 adaptada 62/62, M0.2 (E0) 19/19; saídas em `<rascunho>/e1/orq_m1_7/`; hash do `git diff` de `src/` e `tests/` igual antes e depois |
| Documentos | `verificar_prd.py` OK nos três PRDs; números da revisão acrescentados à M1.7.4, ao critério da suíte e à §8 |

Pendente: aprovação da M1.7 e assinatura da Definition of Done pelo responsável; depois, encerramento (commits, merge `--no-ff` em `feat/memoria-llm`, tag `e1-armazenamento`, PRD mãe).

---

## 13/12/2026 — E1: M1.7 (ensaio de falha e encerramento) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação e assinatura da Definition of Done.

**Documentos abertos antes da tarefa:** `CLAUDE.md` do repositório (sem arquivo inútil, sem *fallback* que esconda erro, grafia, UTF-8 na interface), skill `prd-etapas` (`SKILL.md` §3, §5, §7 e §8; `references/modelo-worklog.md` §2 e §5), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §1, §4, §5.8, §5.9, M1.7, §8, decisões, §10, anotações `*M1.2:*` a `*M1.6:*`), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §12, §13.4; só leitura), `WORKLOG.md` (entradas de 13/12/2026 da M1.2 à M1.6 e "E0: M0.4 — entregue", "E0 concluída"), `src/llm_memory/storage/{store,surface,recovery,heads,check}.py` e `cli.py`, `tests/storage/test_check.py` (estado rico, `Crash`, `crash_at`, queda seguida de `recover`), `README.md` (linha de `hot_journal`), `<rascunho>/e1/mutar_m1_2.py` a `mutar_m1_6.py` e `mutar_m0_3_e1.py`, `mutar_m0_2.py` e `busca_m0_4.py` da E0.

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos em `tmp_path`; o nome de usuário do Windows e o e-mail do git só foram lidos dentro do script de busca, que imprime contagens e nomes de arquivo. Nenhum arquivo de `src/`, `pyproject.toml`, `uv.lock`, `.gitignore`, `CLAUDE.md` ou do PRD mãe foi alterado (SHA-256 conferido depois de todas as mutações).

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele. M1.7.5 (PRD mãe, assinatura da DoD, merge e tag) **não é desta entrega**: ***Pendente de autorização do responsável***.

| Submilestone | Entregue |
|---|---|
| M1.7.1 | `tests/storage/test_ensaio_falha.py`: 23 casos por exceção no `hook` (`test_a_crash_by_exception_then_check_recover_check_ends_without_problems`) e 23 com `Store.recover()` explícito, mais a conferência da cobertura da matriz |
| M1.7.2 | o mesmo arquivo: 19 casos com queda real (`os._exit(1)` num subprocesso; `python -m llm_memory check`, reabertura da `Store` em outro processo, `check` de novo) e 20 testes do diário do SQLite (4 operações × 5 testes, 4 deles `xfail` estritos: achado 23) |
| M1.7.3 | `tests/storage/test_ensaio_5000_heads.py`: 2 execuções `slow` (5.000 `head`s, `check`, `recover()`, `recover(full_scan=True)`, queda e `.md` velho) e 1 teste rápido do construtor |
| M1.7.4 | suíte inteira em 3.13 e 3.12; busca no histórico (`<rascunho>/e1/busca_m1_7.py`); 8 scripts de mutação reexecutados |
| M1.7.5 | não feito: ***Pendente de autorização do responsável*** |
| Documentos | PRD da E1: Status, §2.5 (achados 23 a 25), refino `*M1.7:*` na §5.9, evidências ao lado de cada submilestone, critério e item da §8 (caixas **desmarcadas**), linha nova na §10; este WORKLOG |

### Evidências (critérios da M1.7)

**Matriz operação × ponto de queda.** Estado de partida: 10 `head`s e `memories` (dois `title`s iguais com `collides_with`, cadeia `c1 → c2 → c3` com `previous`, `isolated`, `merged`, mais `Op Old` e `Op New`); `check` = `[]` antes de cada caso. A coluna “check antes” é a lista **assertada** (ordem da §5.9), igual na exceção (M1.7.1) e na queda real (M1.7.2). “Depois” é `check` = `[]` e o estado igual ao da execução sem queda.

| Operação | Ponto | `check` antes do `recover` | Depois | M1.7.1 (exceção) | M1.7.2 (queda real) |
|---|---|---|---|---|---|
| `create_head` | `before_commit` | nada (exceção desfaz); **queda real: `hot_journal`** | nada; estado de antes | passa | **não passa** (ver abaixo) |
| `create_head` | `after_step_1` | `orphan_trigger`, `pending_create` | nada | passa | passa |
| `create_head` | `after_tmp` | `leftover_temp_file`, `orphan_trigger`, `pending_create` | nada | passa | passa |
| `create_head` | `after_link` | `leftover_temp_file`, `pending_create` | nada | passa | passa |
| `create_head` | `after_step_2` | `pending_create` | nada | passa | passa |
| `create_head` | `after_step_3` | nada (estado final) | nada | passa | passa |
| `superseded` | `before_commit` | nada; **queda real: `hot_journal`** | nada; estado de antes | passa | **não passa** |
| `superseded` | `after_step_1` | `head_in_depths`, `lost_chain`, `pending_exit` | nada | passa | passa |
| `superseded` | `after_tmp` | `leftover_temp_file`, `head_in_depths`, `lost_chain`, `pending_exit` | nada | passa | passa |
| `superseded` | `after_step_2` | `head_in_depths`, `pending_exit` | nada | passa | passa |
| `superseded` | `after_step_3` | `pending_exit` | nada | passa | passa |
| `superseded` | `after_step_4` | nada (estado final) | nada | passa | passa |
| `isolated` | `before_commit` | nada; **queda real: `hot_journal`** | nada; estado de antes | passa | **não passa** |
| `isolated` | `after_step_1` | `head_in_depths`, `pending_exit` | nada | passa | passa |
| `isolated` | `after_step_2` | `head_in_depths`, `pending_exit` | nada | passa | passa |
| `isolated` | `after_step_3` | `pending_exit` | nada | passa | passa |
| `isolated` | `after_step_4` | nada (estado final) | nada | passa | passa |
| `merged` | `before_commit` | nada; **queda real: `hot_journal`** | nada; estado de antes | passa | **não passa** |
| `merged` | `after_step_1` | `head_in_depths`, `head_events_mismatch`, `pending_exit` | nada | passa | passa |
| `merged` | `after_tmp` | `leftover_temp_file`, `head_in_depths`, `head_events_mismatch`, `pending_exit` | nada | passa | passa |
| `merged` | `after_step_2` | `head_in_depths`, `pending_exit` | nada | passa | passa |
| `merged` | `after_step_3` | `pending_exit` | nada | passa | passa |
| `merged` | `after_step_4` | nada (estado final) | nada | passa | passa |

`isolated` não tem passo 2 e, por isso, nem `after_tmp`. Os `code`s derivados somem com o `recover()` (§5.9, `*M1.6:*`). O estado final foi comparado linha a linha (7 tabelas) e byte a byte (cada `.md`) com o de uma execução idêntica sem queda.

**Diário do SQLite (queda real em `before_commit`).** Saída exata, observada nas quatro operações (script `probe_real3.py`, `superseded`):

```text
subprocesso: código 1, stdout "crash:before_commit", stderr vazio
memory.db-journal: 12824 bytes; primeiros 32 bytes: 000000000000000000000000155ab91a0000000a000002000000100000000000
memory.db: 40960 bytes; select count(*) from memories -> (0,); user_version -> (1,)
check: [Problem(code='hot_journal', detail='memory.db-journal exists: a transaction was interrupted and is not rolled back; the database was not opened')]
depois de Store.open (recover): memory.db-journal existe? True
depois da primeira transação de escrita (add_event): memory.db-journal existe? False; check -> []
```

| Caso | `check` antes | Reabertura da `Store` | `check` depois |
|---|---|---|---|
| Queda natural em `before_commit` (4 operações) | só `hot_journal`; hash, `mtime` e lista de arquivos de `memory.db` e do diário iguais antes e depois; banco não aberto | banco igual ao de antes (sem `memories`, sem intenção, sem `.md`); **diário continua** | **`hot_journal` (não passa)**; 4 `xfail` estritos |
| Idem, e depois a primeira gravação | — | — | diário apagado; `check` = `[]` |
| Diário quente de verdade (cabeçalho gravado; transação grande com cache de 5 páginas dentro do `hook`; 4 operações) | só `hot_journal`, banco intacto | o SQLite desfaz a transação e apaga o diário; banco igual ao de antes | `[]` |

**Achado 23 (PRD §2.5):** o SQLite só grava o cabeçalho do diário ao sincronizá-lo, antes do `COMMIT`; uma queda dentro da transação do passo 1 (`before_commit`) deixa um arquivo com cabeçalho zerado, que o SQLite não trata como quente e que **só some na próxima transação de escrita** (não na abertura, nem no `recover()`). O banco está íntegro e a operação não aconteceu; nada se perde, mas o `check` acusa `hot_journal` até a próxima gravação, o que contradiz o critério da M1.7 e a frase da §5.9. **Não corrigi o código.** Propostas (decisão do responsável; escolha que muda a especificação): **A (recomendada)** `Database.open(write=True)` termina com uma escrita mínima (`PRAGMA user_version = 1` dentro de `BEGIN IMMEDIATE … COMMIT`; medido em `<rascunho>/e1/exp_fix.py`: o diário some e o `check` fica limpo; custo de uma transação, ≈ 7 ms, achado 14), com teste e mutação em `db.py`; os 4 `xfail` passam a passar e o marcador sai. **B** manter, ajustar a linha de `hot_journal` do `README.md` (“a primeira gravação desfaz o diário”) e reduzir o critério neste ponto a “`check` acusa só `hot_journal`”.

**5.000 `head`s (M1.7.3)** — `pytest -m slow -s`, 3.13.18, NTFS; só registrados (achado 24):

| Operação | Execução 1 (começa por `check`) | Execução 2 (começa por `recover(full_scan=True)`) |
|---|---|---|
| Escrever 5.000 `.md` e o banco | 3,710 s | 3,902 s |
| `check`, logo depois de escrever | **27,593 s** | — |
| `check`, aquecido | 1,420 s | 1,491 s e 1,519 s |
| `recover(full_scan=True)`, logo depois de escrever | — | **21,305 s** |
| `recover(full_scan=True)`, aquecido | 1,150 s e 1,251 s | 1,436 s |
| `recover()` guiado (sem varredura) | 0,009 s | 0,009 s |
| `check` depois de uma queda de `superseded` no meio | 1,322 s | 1,590 s |
| `recover()` guiado com um `.md` velho reaparecido (não o vê) | 0,010 s | 0,013 s |
| `recover(full_scan=True)` com o `.md` velho (o apaga) | 1,236 s | 1,323 s |

`check` = `[]` e `recover()` sem nada a refazer no estado de 5.000; depois da queda: `head_in_depths`, `lost_chain`, `pending_exit`, e a abertura da `Store` fecha a linha, atualiza o sucessor e apaga o `.md`; `check` limpo.

**Suíte inteira (M1.7.4)** — `uv run pytest` (com os lentos), lint e formatação limpos (38 arquivos):

| Python | Aprovados | `xfail` | Pulados | Tempo | Cobertura |
|---|---|---|---|---|---|
| 3.13.18 | 1.063 | 4 (estritos, achado 23) | 0 | 210,45 s | 100% (1.086 instruções; todos os módulos 100%) |
| 3.12.16 | 1.063 | 4 | 0 | 230,29 s | 100% |
| 3.13.18, rápida (`-m "not slow"`) | 1.060 | 4 | 0 (3 desmarcados) | 52,31 s | 100% |

A suíte rápida era de 977 testes e 26 s na M1.6: +87 testes (86 do ensaio e 1 do construtor de 5.000) e +26 s (cada caso de queda real leva 0,6 a 0,83 s, abaixo do limite de 1 s para `slow`). Depois do `uv run --python 3.12`, o `uv run` seguinte voltou sozinho ao 3.13 (achado 21 da E0).

**Busca no histórico** (`<rascunho>/e1/busca_m1_7.py`; só contagens; 22 commits, 3 branches, 14.820 linhas de `git log --all -p`, 40 caminhos em `git log --all --name-only`, 40 arquivos em `HEAD`; a árvore sem commit também varrida):

| Padrão | `log --all -p` | `git grep` em `HEAD` | Árvore sem commit | Classificação |
|---|---|---|---|---|
| `sk-ant` | 10 linhas em 3 arquivos | 3 linhas em 2 arquivos | 0 | texto em PRD e WORKLOG da E0 (o padrão, sem valor) e os sentinelas falsos de teste |
| `sk-ant-` com corpo de 10+ caracteres | **4 linhas** (`tests/test_config.py`) | 0 | 0 | **2 sentinelas falsos de teste da E0** (adicionados em `a682927`, removidos de `HEAD` em `2d54216`; achado 20 da E0); só no histórico |
| `sk-` com corpo de 20+ caracteres | 4 (as mesmas) | 0 | 0 | idem |
| `ANTHROPIC_API_KEY=` com valor | 0 | 0 | 0 | — (5 linhas de documentos com o nome, sem valor) |
| `ANTHROPIC_API_KEY`, `api_key` (o nome) | 37 em 6 arquivos | 20 em 6 arquivos | 0 | nome, sem valor |
| `Bearer `, `password` | 5 e 5 (documentos da E0) | 2 e 2 | 0 | texto dos PRDs |
| `*.db`, `*.db-journal`, `*.sqlite*`, `memory.db`, `heads/` (qualquer arquivo), `heads/*.md`, `*.md.tmp` (nomes) | 0 em 40 caminhos | 0 em `git ls-files` | — | — |
| Nome de usuário do Windows | 0 | 0 | 0 | — |
| E-mail do git | 0 | 0 | 0 | — |
| `user.name` do git | 0 | 0 | 0 | — |

Ressalva ao critério “sem chave de API”: o prefixo `sk-ant-` com corpo existe em 4 linhas do histórico, mas são os sentinelas **falsos** já classificados no achado 20 da E0; zerar até isso exigiria reescrever o histórico (como no achado 19 da E0): decisão do responsável.

**Mutações reexecutadas** (nenhum script precisou de adaptação: todos os trechos ainda ocorrem uma vez e as suítes-base estão verdes; saídas em `<rascunho>/e1/*.reexec_m1_7.saida.txt`; cada mutação roda só os testes do módulo, restauração byte a byte; `git status` e SHA-256 de `pyproject.toml`, `uv.lock`, `.gitignore` e `CLAUDE.md` iguais depois):

| Script | Escopo | Mortas / total | Vivas |
|---|---|---|---|
| `mutar_m1_2.py` | M1.2: `config`, `layout`, `db` | 116/116 | 0 |
| `mutar_m1_3.py` | M1.3: `filenames`, `head_format` | 168/168 | 0 |
| `mutar_m1_4.py` | M1.4: `heads`, `store` (já adaptado na M1.5) | 101/101 | 0 |
| `mutar_m1_5.py` | M1.5: `surface`, `recovery`, `heads`, `store` | 129/129 | 0 |
| `mutar_m1_6.py` | M1.6: `check`, `storage/__init__`, `cli` | 150/150 | 0 |
| `mutar_m0_3_e1.py` | M0.3 da E0, adaptada na M1.6 | 62/62 | 0 |
| `mutar_m0_2.py` (E0) | M0.2: pacote, `pyproject`, `pytest`, `ruff` (ainda se aplica) | 19/19 | 0 |
| `mutar_m1_7.py` (novo) | o próprio ensaio: `recover` sem cada passo, `previous` perdido, passo 2 de `superseded` e `merged` removidos, passos 3 e 4 removidos, `hot_journal` removido | 12/12 | 0 |

Total: 757/757 mortas, 0 vivas. A primeira tentativa de reexecução foi interrompida por engano (o laço rodou `mutar_m1_2.py` sem a variável `DRY`, que esse script não tem, e o redirecionamento cortava a saída); parei a tarefa, `db.py` ficou com uma mutação, que restaurei a partir de `HEAD` (`git show`), e reexecutei tudo do zero com a saída em arquivo; o resultado acima é só dessa segunda execução.

### Decisões de implementação e desvios

- **Achado 23 (reprovado, não corrigido):** ver acima e PRD §2.5. Os 4 testes que exprimem a expectativa do PRD (`test_after_the_crash_in_before_commit_the_reopening_leaves_check_without_problems[<operação>]`) são `xfail(strict=True)`: passam a falhar (como erro) no dia em que a correção entrar, e o marcador sai. Nenhum teste foi enfraquecido: o caso de diário quente de verdade, o do banco igual ao de antes e o da primeira gravação passam.
- **Ponto `before_commit` fora da matriz da queda real:** nele o `check` antes é `hot_journal` (não o `[]` da exceção); fica na seção do diário do mesmo arquivo, não na matriz.
- **Construção do estado de 5.000 `head`s** direto no SQLite e em arquivos (criar 5.000 pela API custaria uma transação e um `fsync` cada); o estado passa no `check`, e o construtor tem um teste rápido com 30 `head`s.
- **Não feito (fora da entrega):** M1.7.5 (PRD mãe: §13.4, §12.2, §12.3, cabeçalho; DoD assinada; merge `--no-ff`; tag `e1-armazenamento`) — ***Pendente de autorização do responsável***. O `README.md` não foi alterado (só PRD, WORKLOG e testes): a linha de `hot_journal` acompanha a decisão do achado 23.

### Correção do achado 23 (D-E1-14)

O responsável decidiu pela proposta A (D-E1-14, PRD §9): `Database.open(write=True)` termina com uma transação mínima de escrita, para o SQLite apagar o `memory.db-journal` que uma queda real antes do `COMMIT` deixa. Subagente Sonnet (esforço high), por delegação do orquestrador; sem commit, aguarda a revisão dele.

**Arquivos**

| Arquivo | Mudança |
|---|---|
| `src/llm_memory/storage/db.py` | `Database.open(write=True)`, depois de `_configure()` e `_ensure_schema()`, chama o novo `_discard_stale_journal()`: `with self.transaction(): PRAGMA user_version = 1` (`BEGIN IMMEDIATE … COMMIT` do `transaction()` existente). `write=False` não muda. Docstring de `open` cita D-E1-14 e o achado 23 |
| `tests/storage/test_db.py` | 4 testes novos (abaixo) e `from pathlib import Path` |
| `tests/storage/test_ensaio_falha.py` | os 4 `xfail(strict=True)` de `test_after_the_crash_in_before_commit_the_reopening_leaves_check_without_problems[<operação>]` saíram, e o teste passou a conferir também que o diário sumiu; removido `test_after_the_crash_in_before_commit_the_next_write_transaction_discards_the_journal` (exigia o diário ainda presente depois da reabertura; a correção o torna falso, e o que ele provava está no teste acima); docstring do módulo atualizada |
| `docs/PRDs/PRD-E1-armazenamento.md` | Status, achado 23 (`*D-E1-14 (13/12/2026):* corrigido; …`), refino `*M1.7:*` da §5.9, evidências de M1.7.2, M1.7.4 e da §8 (caixas **desmarcadas**), D-E1-14 (“Aplicada”) e linha de risco. PRD mãe e `README.md` não foram alterados: a linha de `hot_journal` do README (“um comando que grava abre o banco e o SQLite desfaz o diário”) passa a valer também para este caso |

**Testes novos em `tests/storage/test_db.py`**

- `test_open_for_write_discards_a_journal_with_a_zeroed_header_and_keeps_the_database` (regressão): `memory.db-journal` de 4.612 bytes (512 zerados e páginas depois), montado à mão, sem subprocesso; depois de `Database.open(write=True)` o arquivo some, esquema, `user_version` e linhas (`iterdump`) iguais, o uso segue e a pasta só tem `heads` e `memory.db`. Compara o estado lógico, não o SHA-256: a transação regrava a página 1 e o contador de alterações do arquivo muda.
- `test_open_for_read_does_not_discard_a_journal_with_a_zeroed_header`: leitura não escreve; diário e banco com os mesmos bytes.
- `test_new_database_ends_the_opening_with_user_version_1_and_no_journal`: o caso de banco novo (esquema, versão 1, sem transação aberta, sem diário).
- `test_schema_creation_sets_user_version_in_its_own_transaction`: a versão nasce com o esquema (uma queda entre o esquema e a transação mínima não pode deixar tabelas com `user_version` 0). Existe porque a mutação “`user_version` não gravado no banco novo” ficou viva na primeira reexecução (a transação mínima regrava a versão): nenhum teste distinguia.

**Suíte** (3.13.18, `uv run pytest -m "not slow"`): 1.064 passaram, 0 `xfail`, 0 pulados, 3 desmarcados (lentos), 44,60 s; cobertura 100% (1.091 instruções; `db.py` 176/176); `ruff check` e `ruff format --check` limpos (38 arquivos); `verificar_prd.py` OK. Antes: 1.060 passaram e 4 `xfail`, 52 s. A suíte inteira com os lentos e em 3.12 não foi reexecutada depois da correção (só `db.py`, que a `Store` usa, mudou).

**Mutações**

| Script | Escopo | Mortas / total |
|---|---|---|
| `<rascunho>/e1/mutar_d_e1_14.py` (novo; saída em `mutar_d_e1_14.saida.txt`) | sem a transação mínima; transação vazia (`BEGIN IMMEDIATE; COMMIT` sem escrever, que não apaga o diário); transação também na abertura para ler; transação antes de conferir o esquema | 4/4 |
| `<rascunho>/e1/mutar_m1_2.py` (saída em `mutar_m1_2.d_e1_14.saida.txt`) | as 116 de `db.py`, `config` e `layout` reexecutadas, sem adaptar | 116/116 |

A mutação “sem a transação mínima” é morta pelo teste de regressão e pelos 4 do ensaio, cada um sozinho; a “transação vazia” também (o SQLite só apaga o diário se algo é gravado). A primeira reexecução de `mutar_m1_2.py` deu 115/116 (saída em `mutar_m1_2.d_e1_14.1a_execucao.saida.txt`); o teste do esquema acima a matou. Restauração byte a byte e `git status` conferidos depois.

**Efeito colateral a registrar:** abrir para gravar passa a pedir o bloqueio de escrita já na abertura (o `sqlite3` espera até 5 s por outro processo gravando; a primeira escrita já fazia isso). Custo ≈ 7 ms por abertura (achado 14).

### Pendente

- Revisão do orquestrador e aprovação da M1.7 (último milestone: DoD assinada pelo responsável).
- (Decisão sobre o achado 23 tomada e aplicada: D-E1-14, ver acima.) Decisão sobre o prefixo `sk-ant-` dos sentinelas da E0 no histórico (aceitar como está ou reescrever).
- M1.7.5: PRD mãe, merge, tag.

---

## 13/12/2026 — E1: M1.6 aprovada por critérios

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** relatório do subagente da M1.6, `git diff --stat`, `docs/PRDs/PRD-E1-armazenamento.md` (§5.9, §5.10, M1.6), `docs/PRDs/PRD_memoria-llm.md` (§13.4).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M1.6 é intermediário (penúltimo) |
| Tudo atendido | 4 submilestones e 4 critérios com teste nomeado (um por `code` da §5.9; `check` sem alterar nada, inclusive com `hot_journal`; CLI 0/3/1; queda seguida de `check` e `recover`, 23 casos) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos (36 arquivos); `pytest -m "not slow"`: 977 passaram, 23,6 s; cobertura 100% (`check.py` 193/193, `cli.py` 48/48); mutações 150/150 da M1.6 e 62/62 da M0.3 adaptada ao texto novo da CLI (relatado pelo subagente; 0 vivas nas saídas; `<rascunho>/e1/mutar_m1_6.py`, `mutar_m0_3_e1.py`) |
| Execução real | `LLM_MEMORY_HOME` no `<rascunho>`: pasta ausente → `data folder does not exist`, código 1; pasta vazia → `not initialized: memory.db not found`, código 1, pasta continua vazia; depois de `create_head` × 2 e `exit_surface` (`superseded`) → `check: no problems found`, código 0, um só `.md` (`synthetic-head-b.md`); com um `.md.tmp` deixado → `leftover_temp_file`, código 3 |
| Nada a decidir | Refinos `*M1.6:*` mais estritos que o PRD, sem mudar regra decidida: `integrity_check` em `mode=ro` não confere `CHECK` (o banco já os impõe na escrita); arquivo em `heads/` que não é `.md` nem `.md.tmp` (ex.: `Thumbs.db`) é `head_malformed`; `.md` malformado suspende `orphan_trigger`, `lost_chain` e destino do `merge` para não dar falso positivo; `stdout` da CLI em UTF-8 |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M1.6` OK |
| Escopo do diff | `storage/check.py` (novo), `cli.py`, `storage/__init__.py`, `tests/storage/test_check.py`, `tests/test_cli.py`, `README.md`, PRD da E1 e WORKLOG |

Commits: `feat(e1): M1.6 — check, CLI e documentação` e `docs(e1): M1.6 aprovada por critérios`.

---

## 13/12/2026 — E1: M1.6 (`check`, CLI e documentação) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md` do repositório (sem arquivo inútil, sem *fallback* que esconda erro, grafia, UTF-8 na interface), skill `prd-etapas` (`SKILL.md` inteiro: §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 13/12/2026 "M1.5 … — entregue" e "M1.5 aprovada por critérios"), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §2, §4, §5.1 a §5.11 com as anotações `*M1.2:*` a `*M1.5:*`, M1.6, D-E1-1, D-E1-8, D-E1-10, D-E1-13, achados 16 e 17), `docs/PRDs/PRD-E0-fundacao.md` (§5.4 e D-E0-7, por busca nas linhas 198 a 212 e no M0.3), `README.md`, `src/llm_memory/{cli,config}.py`, `src/llm_memory/storage/{db,heads,filenames,head_format,layout,store,errors,__init__}.py`, o início de `surface.py` e `recovery.py`, `tests/test_cli.py`, `tests/storage/test_surface.py` e `test_recovery.py` (os ajudantes de queda e de estado), `<rascunho>/e1/mutar_m1_5.py` e `<rascunho>/mutar_m0_3.py` (scripts-modelo).

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos (títulos, eventos e trechos inventados) em `tmp_path`; a pasta do ensaio manual da CLI fica no `<rascunho>`, fora do repositório.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M1.6.1 | `storage/check.py`: `check(home) -> list[Problem]`, `Problem(code, detail)` (imutável, reexportado por `storage/__init__.py`) e `CODES`; os 17 `code`s da §5.9, somente leitura (conexão própria `mode=ro`, sem `Store` nem `Database`; `hot_journal` antes de abrir; nada criado, apagado nem consertado; `detail` só com `id`s, nomes de arquivo, tabelas e contagens); ordem determinística (pelos `code`s da §5.9, dentro de cada um por `id`) |
| M1.6.2 | `cli.py`: `llm-memory check` real (`run_check`): `check: no problems found` em `stdout` e código 0; um problema por linha `<code>: <detail>` em `stdout` e código 3; pasta ou `memory.db` ausente em `stderr` e código 1 (nada é criado); configuração inválida como na E0 (código 1); `stdout` também em UTF-8; `ingest`, `consolidate` e `serve` com "not implemented (E2–E4)"; ajuda do `check` sem "(not implemented)" |
| M1.6.3 | `README.md`: estado (E1), comando `check` com saídas e códigos 0, 3 e 1, exemplo, "Pasta de dados" (`memory.db`, `heads/`, nome em minúsculas com `-`, sufixo ` (<id>)`, D-E1-13, limite de 120 caracteres), "Quando o `check` acusa um problema" (uma linha por `code`; `pending_create` e `pending_exit` são `recovery` pendente, que roda quando um comando abre o armazenamento para gravar, a partir da E2; nada se edita à mão, D15). Nenhum arquivo novo de documentação |
| M1.6.4 | `<rascunho>/e1/mutar_m1_6.py`, saída em `mutar_m1_6.saida.txt`: 150/150 mortas; `<rascunho>/e1/mutar_m0_3_e1.py` (E0 adaptada), saída em `mutar_m0_3_e1.saida.txt`: 62/62 mortas |
| Testes | `tests/storage/test_check.py` (103 testes novos), `tests/test_cli.py` (53 testes: 35 da E0, parte deles adaptada ao `check` real e à mensagem "E2–E4", e 18 novos) |

### Evidências (critérios da M1.6)

| Critério | Teste e resultado |
|---|---|
| Um teste por `code` da §5.9: exatamente esse problema | em `test_check.py`, sobre o estado rico (dois `head`s com o mesmo `title` e `collides_with`, cadeia `c1 → c2 → c3`, `isolated`, `merged`; copiado de um modelo montado pela `Store`) e corrompido de propósito (arquivo ou SQL direto): `test_hot_journal_is_reported_and_the_database_is_not_opened`, `test_sqlite_integrity_reports_a_foreign_key_violation`, `test_unknown_schema_version_is_reported[0\|2]`, `test_head_malformed_reports_an_md_that_the_strict_parse_refuses`, `test_leftover_temp_file_is_reported`, `test_head_duplicate_id_is_reported_once_with_both_names`, `test_head_in_depths_reports_an_md_whose_id_is_already_in_memories`, `test_broken_previous_reports_a_head_whose_previous_is_another_head`, `test_previous_cycle_reports_a_loop_between_two_memories`, `test_lost_chain_reports_a_superseded_memory_that_nobody_points_to`, `test_broken_merge_reports_a_destination_that_is_neither_a_head_nor_in_memories`, `test_head_without_trigger_reports_a_head_that_has_no_trigger`, `test_head_events_mismatch_reports_events_that_differ_from_the_triggers`, `test_orphan_trigger_reports_a_trigger_of_a_memory_that_is_neither_a_head_nor_in_memories`, `test_collides_with_missing_reports_a_collides_with_that_was_never_allocated`, `test_pending_create_reports_a_creation_that_the_recovery_has_not_finished`, `test_pending_exit_reports_an_exit_that_the_recovery_has_not_finished`; `assert_only` exige a lista de um só problema, o `code` e trechos do `detail`, e que nenhum `detail` traga `title`, `event` ou `excerpt`; as variantes de cada `code` estão no PRD |
| Banco e pastas sem problemas | `test_rich_clean_state_has_no_problems` (confere 2 `superseded`, 1 `isolated`, 1 `merged`, `previous`, `collides_with`, trecho com quebra de linha), `test_an_empty_database_with_an_empty_heads_folder_has_no_problems`, `test_the_rich_state_stays_clean_after_the_recovery` |
| `check` não altera nada | `test_check_changes_nothing_and_creates_nothing[clean\|corrupted\|hot_journal\|database_not_readable]` (hash, tamanho e `mtime` de cada arquivo e a lista de `home`, antes e depois), `test_check_changes_nothing_with_a_hot_journal_and_a_corrupted_state`, `test_check_hashes_of_the_database_and_of_every_md_are_equal_before_and_after`, `test_check_does_not_create_a_missing_heads_folder`, `test_check_works_on_files_marked_read_only`, `test_the_database_is_opened_read_only`, `test_check_leaves_only_the_database_and_the_heads_folder_in_the_data_folder` |
| CLI 0, 3 e 1; `stdout` e `stderr` | `test_check_with_no_problems_prints_the_message_on_stdout_and_returns_0`; 3: `test_check_with_one_problem_prints_one_line_on_stdout_and_returns_3`, `test_check_with_several_problems_prints_one_per_line_in_order_and_returns_3`; 1: `test_check_with_a_missing_data_folder_returns_1_on_stderr_and_creates_nothing`, `test_check_with_a_missing_database_returns_1_on_stderr_and_creates_nothing`, `test_check_with_an_invalid_configuration_returns_1_on_stderr`, `test_check_with_a_home_of_more_than_120_characters_returns_1`; UTF-8 redirecionado: `test_check_problem_lines_with_a_non_ascii_file_name_are_utf8_on_stdout_when_redirected`; esqueletos: `test_skeleton_subcommand_with_valid_config_returns_2_and_reports_not_implemented[…]` ("not implemented (E2–E4)") |
| Depois de cada queda da M1.5, `check` acusa `pending_create` ou `pending_exit`; depois do `recover`, nada | `test_check_reports_the_pending_row_after_a_crash_and_nothing_after_the_recovery[<operação>-<ponto>]` (23 casos: `create_head` 6 pontos, `superseded` e `merged` 6, `isolated` 5, sem `after_tmp`); nos pontos que já são estado final (`before_commit`, `after_step_3` da criação, `after_step_4` da saída) a lista é vazia sem `recover` |
| Suíte | `ruff check` e `ruff format --check` limpos; 977 testes rápidos passaram, 0 pulados, 26 s (os 856 da M1.5 incluídos); 1 lento passou (28 s); cobertura `check.py` 100% (193/193), `cli.py` 100% (48/48), total 100% |

- **Mutações (150/150 mortas):** script `<rascunho>/e1/mutar_m1_6.py`, saída em `mutar_m1_6.saida.txt` (a execução anterior, a segunda, com 1 viva, está em `mutar_m1_6.1a_execucao.saida.txt`); cada uma roda só o arquivo de teste do módulo (`test_check.py` ou `test_cli.py`, sem os lentos), com `uv run --no-sync`, sem `.pyc`, restauração byte a byte e as suítes verdes depois. 107 em `check.py` (entrada; cada `code` removido, invertido e com o limite trocado; a ordem; o conjunto de `head`s desconhecido; as condições de `lost_chain`, `broken_merge` e `orphan_trigger`; as exceções de `_body_matches`), 2 em `storage/__init__.py` e 41 em `cli.py` (códigos 0, 3 e 1; `stdout` x `stderr`; formato da linha; UTF-8 de `stdout` e `stderr`; ajuda; esqueletos; configuração). Execuções: a primeira deixou 4 vivas (`.MD` sem caixa, `events` e corpo no mesmo arquivo, corpo vazio com `trigger`s que não se regeram, e 1 equivalente: `sorted(a) != sorted(b)` em `events`, retirada do script); a segunda deixou 1 viva (corpo que só difere por espaço); 4 testes novos; a terceira: todas mortas. Equivalentes não executadas: o `ORDER BY` das consultas por `id`.
- **Script da E0:** `mutar_m0_3.py` dependia do texto antigo de `cli.py` ("E1–E4", "(not implemented)" do `check`, `load()` sem atribuição, a ordem de `load()` e do ramo sem subcomando) e, desde a M1.2, da chamada de `_comparable` em `config.py` (uma mutação já estava defasada); adaptado em `<rascunho>/e1/mutar_m0_3_e1.py` (o `check` deixou de ser esqueleto: as mutações de "retorna 0" valem só para `ingest`, `consolidate` e `serve`, mais uma para `run_check`) e reexecutado: 62/62 mortas, `mutar_m0_3_e1.saida.txt`.
- **Ensaio manual** (`<rascunho>/e1/ensaio_cli.py`, pasta de dados no `<rascunho>`): estado limpo, `uv run llm-memory check`: `check: no problems found`, código 0; depois de uma queda simulada de `create_head` em `after_tmp` (sem `recover`): `leftover_temp_file: crashed-head.md.tmp: temporary file left by an interrupted write`, `orphan_trigger: memory 5 has triggers for events [5] but is neither a head file nor in memories` e `pending_create: memory 5: head creation interrupted; the recovery is pending`, código 3; pasta ausente: `data folder does not exist: <pasta>`, código 1; pasta sem `memory.db`: `not initialized: memory.db not found in <pasta>`, código 1, e a pasta continua vazia; `serve`: `serve: not implemented (E2–E4)`, código 2.

### Decisões de implementação e desvios

Refinos `*M1.6:*` anotados nas §5.1, §5.9 e §5.10 do PRD; o PRD é omisso e escolhi o mais estrito, sem mudar regra decidida (propostas abaixo para o orquestrador):

1. **Achado: o `integrity_check` de uma conexão `mode=ro` não confere os `CHECK` do esquema** (numa conexão comum, sim; SQLite 3.53.1, medido no rascunho com `exp_integrity*.py`). Uma linha que burlou os `CHECK` (só entra com `PRAGMA ignore_check_constraints`) passa em `sqlite_integrity`. **Proposta:** manter `mode=ro`, que é a garantia estrutural de que o `check` não grava e é o que a §5.9 pede; os `CHECK` valem em toda gravação feita pela API. Alternativa: conexão comum com `PRAGMA query_only=ON`, que vê os `CHECK`, mas abre o arquivo para escrita.
2. **`hot_journal` e `unknown_schema_version` não impedem as verificações de `heads/`:** o banco não é aberto (ou só se lê `user_version`), mas `head_malformed`, `leftover_temp_file` e `head_duplicate_id` olham só a pasta e continuam. **Proposta:** manter (mais informação, nada de banco).
3. **`head_malformed` é mais largo que a §5.9:** cobre também arquivo em `heads/` que não é `.md` nem `.md.tmp` (inclusive `.MD`, `Thumbs.db` e `desktop.ini`, que o Windows pode criar), `.md` que não é arquivo ou não pode ser lido e `heads/` ausente ou ilegível. **Consequência a decidir:** um `Thumbs.db` na pasta faz o `check` sair com 3. **Proposta:** manter (o mais estrito; D15: ninguém mexe na pasta); se incomodar no uso real, a lista de nomes ignorados vira decisão do responsável. O `scan_directory` da M1.4 ignora esses arquivos, o `check` não.
4. **Um `.md` ilegível ou malformado torna o conjunto de `head`s desconhecido** e `orphan_trigger`, `lost_chain` e o destino de `broken_merge` não rodam (senão um arquivo ruim vira uma linha por `trigger`, e uma `heads/` apagada vira uma por `trigger` do banco). As demais verificações, dos outros arquivos e do banco, continuam. **Proposta:** manter; consertado o arquivo, o `check` seguinte roda tudo.
5. **`orphan_trigger` acusa também o `id` de uma criação interrompida** (`pending_create` antes do passo 2 de `create_head`): a §5.9 não o exclui. Fica o texto literal; o README avisa que os derivados somem com o `recovery`. **Proposta:** manter.
6. **`broken_previous` na linha de `memories` aparece junto de `sqlite_integrity`** (a chave estrangeira já a acusa); `lost_chain` conta o `previous` de qualquer `.md` válido; `previous_cycle` olha só a cadeia de `memories.previous_id`; `collides_with_missing` só o `collides_with` dos `.md` (o de `pending_creates` tem chave estrangeira); `broken_merge` compara `event` e `excerpts`.
7. **Mensagens da CLI com o caminho:** `data folder does not exist: <pasta>` e `not initialized: memory.db not found in <pasta>` (a §5.10 dá o texto sem o caminho; o texto pedido continua contido). Vêm do `StorageError` de `check()`; `memory.db` de zero byte não é "ausente" (é `unknown_schema_version`, código 3).
8. **`stdout` passa a ser UTF-8** (`main()` reconfigura os dois fluxos): a nota da E0 (§5.4, "`stdout` não é reconfigurado") valia enquanto só ajuda e versão saíam por ele; os nomes de arquivo das linhas de problema podem ter acento. Nenhuma mudança no PRD da E0.
9. **`check` não é reexportado por `storage/__init__.py`** (o nome da função esconderia o módulo `storage.check`); só `Problem`. O PRD (§5.1) lista `Problem` entre a API pública e não cita `check`.
10. **Pendência da M1.5 (ponto 2 da entrega):** `Store.open` falha se o `recover` achar o que não sabe consertar. Com o `check` pronto, o operador vê a linha pendente (`pending_create` ou `pending_exit`) sem abrir para gravar. **Proposta:** manter como está (princípio 5).
- **Não feito (fora da M1.6):** ensaio completo de falha e queda real de processo (M1.7), 5.000 `head`s com `check` (M1.7.3), decisão de quando chamar `recover(full_scan=True)` (E4), comando `recover` (D-E1-8).

### Pendente

- Aprovação da M1.6.
- Decisões ou ciência do orquestrador: itens 1 a 5 acima (todos com proposta de manter).
- Próximo: M1.7 (ensaio de falha e encerramento).

---

## 13/12/2026 — E1: M1.5 aprovada por critérios

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** relatório do subagente da M1.5, `src/llm_memory/storage/recovery.py` (inteiro), `git diff --stat`, `docs/PRDs/PRD-E1-armazenamento.md` (§5.8, M1.5), `docs/PRDs/PRD_memoria-llm.md` (§13.4).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M1.5 é intermediário |
| Tudo atendido | 3 submilestones e 5 critérios com teste nomeado; matriz operação × ponto de queda completa (`create_head` 6 pontos; `superseded` e `merged` 6; `isolated` 5, sem `after_tmp` porque não tem passo 2), por `recover()` direto e por reabertura da `Store`, comparada byte a byte com a execução sem queda |
| Suíte limpa | `ruff check` e `ruff format --check` limpos (34 arquivos); `pytest -m "not slow"`: 856 passaram, 15,7 s; cobertura 100% (`surface.py` 87/87, `recovery.py` 74/74, `heads.py` 196/196, `store.py` 50/50); mutações 129/129 da M1.5 e 101/101 da M1.4 reexecutada após o refactor de `heads.py` (relatado pelo subagente; 0 vivas nas duas saídas; `<rascunho>/e1/mutar_m1_5.py`, `mutar_m1_4.reexec_m1_5.saida.txt`) |
| Nada a decidir | Refinos `*M1.5:*` mais estritos que o PRD, sem mudar regra decidida: `Store.open` falha com `StorageError` se o `recover` achar o que não sabe consertar (princípio 5; o `check` da M1.6 lê sem a `Store`); passo 0 recusa também o que o banco recusaria depois; o `recover` não apaga `leaving_file` cujo `id` é outro (nome reaproveitado); `full_scan` nunca roda no `Store.open` (decisão da E4) |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M1.5` OK |
| Escopo do diff | `storage/surface.py`, `storage/recovery.py` (novos), `heads.py` (primitivos por nome; `replace_head`/`delete_head` delegam sem mudar comportamento), `store.py`, `__init__.py`, testes, PRD da E1 e WORKLOG; `db.py`, `filenames.py`, `head_format.py` intocados |

Commits: `feat(e1): M1.5 — saída da surface e recovery` e `docs(e1): M1.5 aprovada por critérios`.

---

## 13/12/2026 — E1: M1.5 (saída da `surface` e `recovery`) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 13/12/2026 "M1.4 … — entregue" e "M1.4 aprovada por critérios", com a nota para a M1.5), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §4, §5.3, §5.7 com as anotações `*M1.3:*` e `*M1.4:*`, §5.8, M1.5, D-E1-1, D-E1-7, D-E1-9, D-E1-10, achados 13, 17, 20 e 21, §10), `src/llm_memory/storage/{db,heads,store,filenames,head_format,__init__}.py`, `tests/storage/{test_heads,test_store}.py`, `<rascunho>/e1/mutar_m1_4.py` (script-modelo) e `<rascunho>/e1/prototipo_12_2.py` (cenário de queda da M1.1).

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos (títulos e trechos inventados) e `tmp_path`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M1.5.1 | `storage/surface.py`: `exit_surface` em quatro passos para `superseded`, `isolated` e `merged` (passo 0 só lê; passo 1 por `Database.record_exit`, com os nomes dos dois `.md` tirados do índice; passo 2 por `replace_file` do sucessor; passos 3 e 4), com os pontos de `hook`; `step_2_done` e `apply_step_2` (compartilhados com o `recovery`); `Store.exit_surface` |
| M1.5.2 | `storage/recovery.py`: `recover(db, heads, full_scan, hook)` guiado por `pending_creates` e `pending_exits`, sem varrer (lê no máximo dois `.md` por linha); `RecoveryReport`; `full_scan` (regra do PRD mãe); `Store.recover`; `Store.open` roda `recover()` e guarda `Store.recovery_report`. Em `storage/heads.py`, primitivos por nome de arquivo: `read_file`, `replace_file`, `delete_file`, `published_name`, `finish_create`, `remove_temp_files` (`replace_head` e `delete_head` agora delegam a `replace_file` e `delete_file`, sem mudar o comportamento) |
| M1.5.3 | `<rascunho>/e1/mutar_m1_5.py`, saída em `mutar_m1_5.saida.txt`: 129/129 mortas |
| Testes | `tests/storage/test_surface.py` (74), `tests/storage/test_recovery.py` (77), `tests/storage/test_heads.py` (+16), `tests/storage/test_store.py` (+5) |

### Evidências (critérios da M1.5)

Matriz operação × ponto de queda (cada célula é um teste parametrizado: depois da exceção injetada, `recover()` direto e, à parte, abertura de uma `Store` nova; o resultado é igual, linha a linha e byte a byte, ao de uma execução idêntica sem queda; `before_commit` volta ao estado de antes):

| Operação | `before_commit` | `after_step_1` | `after_tmp` | `after_link` | `after_step_2` | `after_step_3` | `after_step_4` |
|---|---|---|---|---|---|---|---|
| `create_head` | sim | sim | sim | sim | sim | sim (passo 3 é o último) | — |
| `exit_surface` `superseded` | sim | sim | sim | — | sim | sim | sim |
| `exit_surface` `isolated` | sim | sim | **não existe** (sem passo 2) | — | sim | sim | sim |
| `exit_surface` `merged` | sim | sim | sim | — | sim | sim | sim |

| Critério | Teste e resultado |
|---|---|
| Saída: um teste por ponto, nos três resultados | `test_superseded_crash_then_recover_reaches_the_normal_end[<ponto>]` (6), `test_merged_crash_then_recover_reaches_the_normal_end[<ponto>]` (6), `test_isolated_crash_then_recover_reaches_the_normal_end[<ponto>]` (5), `test_reopening_the_store_after_a_crash_reaches_the_normal_end[<tipo>-<ponto>]` (17); `isolated` sem `after_tmp`: `test_isolated_has_no_step_2_and_therefore_no_after_tmp_point` |
| `create_head`: um teste por ponto | `test_create_head_crash_then_recover_leaves_one_md_with_the_id_and_the_stored_triggers[<ponto>]` (6), `..._then_reopening_the_store_...[<ponto>]` (6); com o nome natural ocupado: `test_create_head_crash_with_the_natural_name_taken_recovers_with_the_id_suffix[<ponto>]` (6) |
| Idempotência | `test_recover_repeated_gives_the_same_state_and_the_second_run_does_nothing`; `test_recover_interrupted_in_the_middle_and_repeated_gives_the_same_state[<ponto>-<ocorrência>-recover\|reopen]` (32: oito pontos de `hook` do `recover`, cada ocorrência) |
| `full_scan` | `test_full_scan_deletes_an_md_whose_id_is_already_in_memories_with_no_pending_row[superseded\|isolated\|merged]`; sem `full_scan` o `.md` fica (`test_recover_without_full_scan_leaves_a_stale_md_with_no_pending_row_alone`, `test_opening_the_store_does_not_run_the_full_scan`) |
| Pré-condições do passo 0 | 20 funções `test_step_0_refuses_…` (e a de bytes) em `test_surface.py`: cada um confere `StorageError`, `hook` nunca chamado, nada de texto de `event` na mensagem e banco e bytes de `heads/` iguais antes e depois |
| Sem varredura | `test_recover_reads_at_most_two_files_per_row_and_never_scans_the_heads` |
| Suíte | `ruff check` e `ruff format --check` limpos; 856 passaram, 0 pulados, 17 s (os 684 da M1.4 incluídos); 1 lento passou (27 s: montagem 22,4 s logo depois de escrever, 0,73 s aquecida; consulta mediana 7,4 µs, p99 12,1 µs, máxima 162 µs); cobertura `surface.py` 100% (87/87), `recovery.py` 100% (74/74), `heads.py` 100% (196/196), `store.py` 100% (50/50), total 100% |

- **Mutações (129/129 mortas):** script `<rascunho>/e1/mutar_m1_5.py`, saída em `mutar_m1_5.saida.txt`; cada uma roda só os arquivos de teste dos módulos afetados (`surface.py`: `test_surface` e `test_recovery`; `recovery.py`: `test_recovery`, `test_surface` e `test_store`; `heads.py`: `test_heads`, `test_recovery` e `test_surface`; `store.py`: `test_store`, `test_surface` e `test_recovery`), com `uv run --no-sync`, sem `.pyc`, restauração byte a byte e as suítes verdes depois. 53 em `surface.py`: cada pré-condição do passo 0 (16), passo 1 (`previous_id`, `linked_by` por tipo, `title`, nomes dos arquivos, `successor_id`, `linked_by` da linha, `hook`, `after_step_1` removido e antes de gravar), passo 2 (não feito, `previous`, `linked_by`, `consolidated`, `events` do `merged` não regerados, `consolidated`/`previous` do sucessor sobrescritos no `merged`, arquivo errado, `hook`, `step_2_done` em cada ramo), passos 3 e 4 e a ordem dos quatro. 39 em `recovery.py`: (a) limpeza, (b) criação (não refeita, sempre relatada, linha apagada antes, fora de ordem, `hook`), (c) saída (passo 2, `leaving`, linha, ordem, sucessor ausente, `id` do sucessor, `id` do `leaving_file`, índice), `full_scan` (não aplicado, sempre, condição invertida, antes da guiada, sem apagar, sem relato), relatório e os sete pontos de `hook`. 27 em `heads.py` (os primitivos novos) e 10 em `store.py` (abertura e fachada). A primeira execução deixou 1 viva (`remove_temp_files` sem virar `StorageError` quando o `unlink` falha): 1 teste novo, e as 129 reexecutadas, todas mortas. Nenhuma equivalente.
- **Script da M1.4:** `replace_head` e `delete_head` passaram a delegar a `replace_file` e `delete_file`; nove trechos de `mutar_m1_4.py` foram adaptados (os textos movidos de lugar) e as 101 mutações da M1.4 reexecutadas: 101/101 mortas, `mutar_m1_4.reexec_m1_5.saida.txt`. A M1.7.4 reexecuta todos os scripts.

### Decisões de implementação e desvios

Refinos `*M1.5:*` anotados nas §5.1, §5.7 e §5.8 do PRD, sem mudar regra decidida (o PRD é omisso; escolhido o mais estrito):

1. **Passo 0 recusa mais do que a §5.8 lista (proposta):** `kind` desconhecido, `linked_by` em `isolated`, `linked_by` fora dos três valores, sucessor igual a `leaving`, `leaving` ou sucessor já em `memories`, `isolated` com `leaving` que tem `previous` (o `CHECK` do esquema recusaria no passo 1), `previous` de `leaving` fora de `memories` (chave estrangeira) e `.md` cujo `id` não é o do índice. Tudo isso o banco recusaria (ou descartaria em silêncio, no caso de `linked_by` em `isolated`); aqui recusa antes de qualquer gravação.
2. **`recover` recusa em vez de sobrescrever (proposta):** sucessor ausente ou com outro `id`, ou `superseded` cujo sucessor já tem outro `previous`, é `StorageError`; a linha fica e nada muda. **Consequência a decidir:** como `Store.open` roda o `recover`, um `.md` malformado ou uma linha nesse estado impede a abertura até o operador corrigir. **Alternativa:** `Store.open` capturar o erro e abrir mesmo assim, deixando o `check` (M1.6) reportar a linha. **Proposta:** manter (princípio 5: erro sobe, nada se esconde); reavaliar na M1.6/M1.7 se o operador precisar abrir para diagnosticar.
3. **`.md` do `leaving_file` com outro `id` não é apagado:** o nome pode ter sido reaproveitado depois do passo 3 por um `head` vivo; apagar seria perda de dado. Não está na §5.8 ("apaga o `.md` de `memory_id` (por `leaving_file`) se existir"): leio como "o `.md` que tem o `id` de `memory_id`".
4. **`isolated` chama `after_step_2`** (fronteira sem efeito) e não tem `after_tmp`; o critério do PRD já previa a ausência.
5. **Pontos de `hook` do `recover`** (a §5.8 pede, sem dar nomes): `after_temp_cleanup`, `after_create_step_2/3`, `after_exit_step_2/3/4`, `after_stale_delete`, e `after_tmp`/`after_link` repassados do passo 2 refeito.
6. **`full_scan` depois da guiada;** `Store.open` nunca o roda (§5.8: decisão da E4).
7. **Refactor em `heads.py` sem mudar comportamento:** `replace_head` e `delete_head` delegam aos primitivos por nome. `db.py`, `filenames.py` e `head_format.py` não foram alterados; `cli.py`, `config.py`, `pyproject.toml`, `uv.lock`, `.gitignore`, `CLAUDE.md` e o PRD mãe também não.
8. **Custo de `exit_surface`:** usa o índice (nome dos arquivos, como a §5.8 manda), então a primeira chamada de um processo paga a montagem (0,7 s aquecida; 19 a 25 s logo depois de escrever 5.000 arquivos, achado 11); o `recover` não paga.
- **Não feito (fora da M1.5):** `check` (M1.6), CLI e README (M1.6), queda real de processo com `os._exit` e 5.000 `head`s (M1.7), decisão de quando chamar `recover(full_scan=True)` (E4).

### Pendente

- Aprovação da M1.5.
- Decisão sobre o ponto 2 (abertura que falha enquanto uma linha de recuperação não pode ser terminada).
- Próximo: M1.6 (`check`, CLI e documentação operacional).

---

## 13/12/2026 — E1: M1.4 aprovada por critérios

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** relatório do subagente da M1.4, `src/llm_memory/storage/{heads,store,__init__}.py` (`create_head`, `replace_head`, `delete_head`, `Store`), `docs/PRDs/PRD-E1-armazenamento.md` (§5.7, M1.4), `docs/PRDs/PRD_memoria-llm.md` (§13.4).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M1.4 é intermediário |
| Tudo atendido | 4 submilestones e 3 critérios com teste nomeado; consulta `title → ids` abaixo de 1 ms também na máxima medida (106,9 µs) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos (30 arquivos); `pytest -m "not slow"`: 684 passaram, 4,8 s; `pytest -m slow`: 1 passou, 20,5 s (montagem 17,0 s logo após escrever, 0,71 s aquecida; mediana 6,9 µs, p99 9,6 µs, máxima 106,9 µs); cobertura 100% (`heads.py` 163/163, `store.py` 36/36); mutações 101/101 mortas, 0 vivas na saída (relatado pelo subagente; `<rascunho>/e1/mutar_m1_4.py`) |
| Nada a decidir | Refinos `*M1.4:*` sem mudar regra decidida: varredura ignora arquivos que não são `.md` (o `check` da M1.6 decide se os lista); `.md.tmp` antigo é truncado (nunca um `.md`); teste asserta o p99 e registra a máxima; `Store` só abre para gravar. Nota para a M1.5: o `recover()` não varre, então precisa de primitivos por nome de arquivo (`leaving_file`, `successor_file`), não por `id` via índice |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M1.4` OK |
| Escopo do diff | `storage/heads.py`, `storage/store.py`, `storage/__init__.py`, `tests/storage/test_heads.py`, `tests/storage/test_store.py`, PRD da E1 e WORKLOG; `db.py`, `filenames.py`, `head_format.py` intocados |

Commits: `feat(e1): M1.4 — heads em disco e índice` e `docs(e1): M1.4 aprovada por critérios`.

---

## 13/12/2026 — E1: M1.4 (`head`s em disco e índice) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 13/12/2026 "M1.2 … — entregue", "M1.2 aprovada por critérios", "M1.3 … — entregue" e "M1.3 aprovada por critérios"), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §4, §5.1, §5.4 a §5.8, M1.4, D-E1-4, D-E1-6, D-E1-7, D-E1-9, D-E1-12, D-E1-13, achados 8, 11, 12, 13, 18 e 20, anotações `*M1.2:*` e `*M1.3:*`), `src/llm_memory/storage/{db,filenames,head_format,layout,errors,__init__}.py`, `tests/storage/{test_db,test_filenames,test_head_format}.py`, `pyproject.toml`, `<rascunho>/e1/mutar_m1_3.py` e `medir_link.py` (scripts-modelo) e `medir_varredura.py` da M1.1.

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos (títulos e trechos inventados em inglês) e `tmp_path`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M1.4.1 | `storage/heads.py`: `HeadStore` com `create_head` (três passos de D-E1-9, seis pontos de `hook`, publicação por `os.link`, sufixo ` (<id>)`), `replace_head` (`.tmp` com `flush` e `fsync`, `os.replace`, `hook("after_tmp")`), `delete_head`, `read_head`, `scan_heads`; `scan_directory(heads_dir)` (leitura sem banco); `storage/store.py`: fachada `Store` (`open`, `add_event` e as cinco operações); `storage/__init__.py` reexporta `Store`, `HeadStore`, `HeadIndex`, `HeadEntry`, `HeadFile` |
| M1.4.2 | `HeadIndex` e `HeadEntry` (`id → (title, nome, previous, events, consolidated)` e `title → [ids]`), montado na primeira vez que `HeadStore.index` é pedido e mantido por `create_head`, `replace_head` e `delete_head` |
| M1.4.3 | `test_the_index_answers_title_to_ids_in_under_a_millisecond_with_5000_heads` (`@pytest.mark.slow`) |
| M1.4.4 | `<rascunho>/e1/mutar_m1_4.py`, saída em `mutar_m1_4.saida.txt`: 101/101 mortas |
| Testes | `tests/storage/test_heads.py` (79 rápidos e 1 lento), `tests/storage/test_store.py` (6) |

### Evidências (critérios da M1.4)

| Critério | Teste e resultado |
|---|---|
| `create_head` com nome livre | `test_create_head_with_a_free_name_publishes_the_natural_name_and_returns_the_id`: `ana-lives-in-santos..md`, `id` 1 |
| Mesmo nome em outra caixa | `test_create_head_with_the_same_name_in_another_case_gets_the_id_suffix_and_keeps_the_first` (`title`s que só diferem na caixa dão o mesmo nome, D-E1-13: o segundo vira `ana-lives-in-santos (2).md`, o primeiro com os mesmos bytes); `test_create_head_does_not_overwrite_a_file_whose_name_differs_only_in_case` (arquivo alheio com outra caixa no disco, Windows); `test_create_head_uses_the_id_suffix_when_the_cut_stem_collides` |
| `.md` com `events` e corpo regerados dos `trigger`s | `test_the_created_file_has_the_events_and_body_regenerated_from_the_stored_triggers`; `test_the_created_file_is_generated_from_sqlite_and_not_from_the_argument` (argumento em ordem decrescente, arquivo em ordem crescente) |
| `pending_creates` vazia ao fim | `test_pending_creates_is_empty_and_no_temp_file_is_left_at_the_end`; `test_create_head_runs_the_three_steps_calling_the_hook_points_in_order` (estado em cada um dos seis pontos) |
| `triggers` vazio recusado sem gravar nada (D-E1-12) | `test_create_head_with_empty_triggers_is_refused_without_writing_anything` (`[]` e `()`: nada em `memory_ids`, `triggers`, `pending_creates`, nenhum arquivo) |
| `excerpt` com `\r` recusado sem gravar nada | `test_create_head_with_a_carriage_return_excerpt_is_refused_without_writing_anything` (o texto do `excerpt` não aparece no erro) |
| `.tmp` ignorado na varredura | `test_scan_heads_ignores_temp_files_and_files_that_are_not_md` |
| `replace_head` sem deixar `.tmp` | `test_replace_head_swaps_the_content_and_leaves_no_temp_file` |
| Falha antes do `os.replace` deixa o arquivo antigo intacto | `test_a_failure_before_the_replace_keeps_the_old_file_intact` (exceção em `after_tmp`), `test_a_failure_while_writing_the_replacement_keeps_the_old_file_intact` (`fsync` falha) |
| `delete_head` de `id` ausente é erro | `test_delete_head_of_an_absent_id_is_an_error`, `test_delete_head_twice_is_an_error_the_second_time`, `test_delete_head_of_a_file_removed_behind_the_back_is_an_error_and_keeps_the_index` |
| Arquivo aberto impede a troca e o erro sobe (achado 12) | `test_an_open_file_blocks_the_replace_and_the_error_rises_without_a_retry` (`os.replace` chamado 1 vez; arquivo antigo e índice intactos; passa depois de fechar o leitor); o mesmo para `delete_head` |
| Índice atualizado por `create`, `replace` e `delete` | `test_the_index_is_updated_by_create_head`, `…_by_replace_head`, `…_by_delete_head`; `test_create_head_does_not_build_the_index` |
| `title → ids` < 1 ms com 5.000 `head`s | teste lento: p99 das 5.000 consultas assertado < 1 ms; medido 9,5 a 13,8 µs |
| Cobertura ≥ 90%; lint, formatação e suíte limpos | `ruff check` e `ruff format --check` limpos (30 arquivos); 684 passaram, 0 pulados, 4,5 s (os 599 da M1.3 incluídos); cobertura `heads.py` 100% (163/163), `store.py` 100% (36/36), total 100% |
| Todas as mutações mortas | 101/101 |

- **Medição (M1.4.3, 3 execuções do teste lento, 5.000 `head`s, Python 3.13, NTFS, `pytest -m slow -s`, cada uma 22 a 28 s):** montagem do índice logo depois de escrever os arquivos 24,75 s, 19,02 s e 18,75 s (o caso ruim do achado 11); montagem aquecida (segundo `Store`) 0,81 s, 0,68 s e 0,69 s; consulta `title → ids` (5.000 consultas por execução) mediana 6,5 a 7,2 µs, p99 9,5 a 13,8 µs, máxima 90 a 314 µs. O tempo de montagem só é registrado (antivírus).
- **Mutações (101/101 mortas):** script `<rascunho>/e1/mutar_m1_4.py`, saída completa em `mutar_m1_4.saida.txt`. Cada mutação roda só o arquivo de teste do módulo (`test_heads.py` para `heads.py`, `test_store.py` para `store.py`, sem os lentos), com `uv run --no-sync`, sem `.pyc`, restauração byte a byte e as duas suítes verdes depois. `create_head` e o arquivo temporário: título sem NFC; `triggers` vazio aceito e recusado só depois do passo 1; corpo sem validar e validado depois do passo 1; `hook` e `collides_with` fora do passo 1; cada um dos pontos `after_step_1`, `after_step_2`, `after_step_3`, `after_tmp`, `after_link` removido; passo 3 omitido e antes do passo 2; passo 1 depois do passo 2; `id` devolvido errado; texto gerado dos argumentos e não do SQLite; `head` já consolidado; `collides_with` fora do arquivo; codificação errada; `.tmp` em modo texto, sem `flush`, sem `fsync`, `fsync` antes do `flush`, em `xb`, com *handle* de escrita ou de leitura nunca fechado, com outro sufixo, sem virar `StorageError`; publicação sobrescrevendo (duas variantes); nome existente sem sufixo, qualquer `OSError` caindo no sufixo, erro sem virar `StorageError`; sufixo sem o `id`; segundo nome ocupado aceito; nome natural sempre com `id`; `.tmp` não apagado e erro de apagar sem virar `StorageError`; índice sem acompanhar a criação, sempre montado na criação, com o nome natural. `replace_head`: `title` mutável; texto sem os `trigger`s do SQLite; arquivo ausente aceito; gravação direta sem `.tmp`; `after_tmp` removido e depois da troca; cópia no lugar do `os.replace`; nova tentativa; `PermissionError` engolido ou sem virar `StorageError`; índice sem atualizar, com a linha antiga e antes da troca. `delete_head`, `read_head` e `scan_heads`: arquivo não apagado, `id` ausente aceito, arquivo ausente ignorado, nova tentativa, erro sem virar `StorageError`, índice sem atualizar e atualizado antes; `id` do arquivo não conferido, análise sem o nome; `.tmp` e outros arquivos lidos (3 variantes), sem ordem por `id` (2), `.md` malformado ignorado, pasta ausente aceita, duplicado recusado na varredura, erro de leitura sem virar `StorageError`. `HeadIndex` e `HeadStore`: remontado a cada uso, sem varredura, sem NFC, sem distinguir a caixa, `id`s fora de ordem, lista interna devolvida, `title` inválido aceito, `id` repetido aceito, remover e substituir ausente aceitos, linha antiga reinserida, `_entry` sem `previous`, sem `events`, sem `consolidated`, com o nome errado, banco só de leitura aceito. `store.py` (11). A primeira execução deixou 3 vivas (erro do `unlink` do `.tmp`; nome do arquivo na análise de `read_head`; erro de leitura na varredura): 3 testes novos, e as 101 reexecutadas, todas mortas. Nenhuma equivalente.
- **Suíte:** lint e formatação limpos; 684 passaram, 0 pulados, 4,5 s; cobertura total 100%; teste lento: 1 passou, 22,8 s.

### Decisões de implementação e desvios

Refinos `*M1.4:*` anotados nas §5.1 e §5.7 do PRD, sem mudar regra decidida (o PRD é omisso; escolhido o mais estrito, salvo o ponto 1):

1. **Arquivo que não termina em `.md` na varredura (proposta):** `scan_directory` ignora qualquer nome que não termine em `.md` (`.md.tmp` por regra, e também `Thumbs.db`, `desktop.ini` etc.). **Alternativa mais estrita:** recusar tudo o que não for `.md` nem `.md.tmp`; **proposta:** manter o que está (o Windows cria `Thumbs.db` e `desktop.ini` sozinho) e deixar o `check` (M1.6) listar o que não é `head`.
2. **`.tmp` antigo:** o `.md.tmp` abre em `wb`, então um `.tmp` deixado por uma queda é truncado (e não bloqueia a criação nem a troca); um `.md` nunca é sobrescrito. **Alternativa:** `xb`, erro enquanto o `recovery` não rodar.
3. **Falha depois do passo 1 deixa o estado de queda:** `pending_creates` e o `.tmp` ficam (inclusive para o erro de “os dois nomes ocupados”); a falha de `replace_head` deixa o `.tmp`. Nada é desfeito às escondidas; é o `recovery` (M1.5) que limpa.
4. **Índice e custo da primeira chamada:** `replace_head`, `delete_head` e `read_head` acham o arquivo pelo índice, então a primeira chamada de um processo paga a varredura (0,7 s aquecida; 19 a 25 s logo depois de escrever 5.000 arquivos); `create_head` não monta o índice. O `recover()` da M1.5 não pode usar essas operações por `id` (não varre): precisará de primitivos por **nome** (`pending_exits.leaving_file`), a acrescentar na M1.5.
5. **Teste de desempenho:** assertado o p99 das 5.000 consultas (< 1 ms), não a máxima (um tique do sistema numa consulta de 7 µs derrubaria o teste sem defeito do índice); a máxima fica registrada (90 a 314 µs).
6. **`Store`:** só abre para gravar (`Store.open(layout)`), e `HeadStore` recusa um `Database` de leitura; o `check` lê por conta própria. `db.py`, `filenames.py` e `head_format.py` não foram alterados.
7. **API fora do PRD:** `scan_directory`, `HeadFile`, `HeadEntry`, `Store.index` e a recusa de `title` inválido em `ids_for_title`.
- **Não feito (fora da M1.4):** `exit_surface`, `recover`, `check`, CLI; testes de queda em cada ponto de `hook` (M1.5).

### Pendente

- Aprovação da M1.4.
- Próximo: M1.5 (saída da `surface` e `recovery`).

---

## 13/12/2026 — E1: M1.3 aprovada por critérios; D-E1-13 decidida

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** relatórios do subagente da M1.3 (entrega e correção), `src/llm_memory/storage/{filenames,head_format,__init__}.py`, `docs/PRDs/PRD-E1-armazenamento.md` (§5.5, §5.7, M1.3, §9, §10), `docs/PRDs/PRD_memoria-llm.md` (§13.4).

O responsável, sobre a caixa do nome de arquivo (proposta: manter a caixa e reescrever o critério): “tudo minusculo e espaço é substituido por traço "-"”. Registrado como D-E1-13 (proposta recusada) e devolvido ao mesmo subagente para correção.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M1.3 é intermediário |
| Tudo atendido | 3 submilestones e 3 critérios com teste nomeado; o critério da caixa vale ao pé da letra depois da D-E1-13; `file_name("Ana lives in Santos.")` = `ana-lives-in-santos..md` |
| Suíte limpa | `ruff check` e `ruff format --check` limpos (26 arquivos); `pytest -m "not slow"`: 599 passaram, 2,6 s; cobertura 100% (`filenames.py` 49/49, `head_format.py` 135/135); mutações 168/168 mortas, 0 vivas na saída (relatado pelo subagente; `<rascunho>/e1/mutar_m1_3.py`); nenhum caractere invisível nos fontes |
| Nada a decidir | D-E1-13 decidida e aplicada. Refinos `*M1.3:*` mais estritos que o PRD, sem mudar regra decidida: recusa de `excerpt` com `\r`, de `events: []` (coerente com D-E1-12), de substituto isolado e de quebras de linha Unicode no `title` |
| Documentos consistentes | `verificar_prd.py` OK; `verificar_portao.py --milestone M1.3` OK |
| Escopo do diff | `storage/filenames.py`, `storage/head_format.py`, `storage/__init__.py` (reexporta `Head`), dois arquivos de teste, PRD da E1 e WORKLOG |

Anotado pelo orquestrador: §5.7 (*M1.3:* `create_head` gera o corpo antes da transação do passo 1); §10 (texto de `event` com `\r\n` fica para a E2 decidir); PRD mãe §13.4 com o desvio de RF-16 (nome em minúsculas e `-`).

Commits: `feat(e1): M1.3 — nome de arquivo e formato do head` e `docs(e1): M1.3 aprovada por critérios; D-E1-13 decidida`.

---

## 13/12/2026 — E1: M1.3 (nome de arquivo e formato do `head`) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 13/12/2026 "M1.2 … — entregue" e "M1.2 aprovada por critérios"), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §4, §5.5, §5.6, §5.7 só para o uso futuro, M1.3, D-E1-4, D-E1-5, D-E1-11, D-E1-12, achados 1 e 6 a 10, anotações `*M1.2:*`), `src/llm_memory/storage/{db,errors,__init__}.py`, `tests/storage/{test_db,test_layout}.py`, `pyproject.toml` (ruff e pytest), `mutar_m1_2.py` e `mutar_m1_2.saida.txt` (`<rascunho>`, script-modelo).

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos (títulos e trechos inventados em inglês) e `tmp_path`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M1.3.1 | `storage/filenames.py`: `normalize_title` (NFC e recusas), `replace_forbidden`, `utf16_length`, `cut_utf16`, `replace_spaces`, `stem` (D-E1-13: minúsculas e `-` no lugar do espaço), `file_name` (`<stem>.md`), `file_name_with_id` (`<stem> (<id>).md`), `matches_title(name, title, id)` (para o `check` e o `recovery`) |
| M1.3.2 | `storage/head_format.py`: `Head` (imutável, valida os campos), `render(head, triggers)`, `render_body(triggers)`, `parse(text, name) -> (Head, corpo)` e `parse_bytes(data, name)`; `Head` reexportado por `storage/__init__.py` |
| M1.3.3 | `<rascunho>/e1/mutar_m1_3.py`, saída em `mutar_m1_3.saida.txt`: 168/168 mortas |
| Testes | `tests/storage/test_filenames.py` (187), `tests/storage/test_head_format.py` (195) |

### Evidências (critérios da M1.3)

| Critério | Teste e resultado |
|---|---|
| Cada caractere proibido; controle | `test_each_forbidden_character_becomes_an_underscore` (9), `test_a_name_built_from_each_forbidden_character_can_be_created_on_disk` (9, cria o arquivo), `test_title_with_a_control_character_is_refused`, `test_replace_forbidden_turns_every_control_character_into_an_underscore` (65 pontos de código): verdes |
| `title` terminando em ponto e em espaço | `test_title_ending_with_a_dot_keeps_the_dot_and_the_name_is_valid_on_disk`, `test_title_ending_with_a_space_ends_with_a_dash_and_the_name_is_valid_on_disk` (nomes `ana-lives-in-santos..md` e `ana-lives-in-santos-.md` criados no disco) |
| `title` vazio, com quebra de linha, acima de 300 | `test_empty_or_whitespace_only_title_is_refused` (6), `test_title_with_a_line_break_is_refused` (11), `test_title_with_300_characters_is_accepted` e `test_title_with_more_than_300_characters_is_refused` (301 recusado), `test_title_length_counts_characters_after_nfc` |
| Corte sem partir par substituto (*emoji*) | `test_cut_does_not_split_a_surrogate_pair` (99 `a` + *emoji*: 99 unidades), `test_cut_counts_an_emoji_as_two_utf16_units`, `test_cut_keeps_a_surrogate_pair_that_fits_exactly`, `test_cut_never_exceeds_100_utf16_units_wherever_the_emoji_falls` |
| NFC e NFD dão o mesmo nome | `test_nfc_and_nfd_titles_give_the_same_stem_and_name`, `test_stem_is_in_nfc_form` |
| Caixa, espaço e sufixo (D-E1-13) | `test_titles_that_differ_only_in_case_give_the_same_stem_and_name` (o critério literal vale), `test_stem_uses_lower_and_not_casefold`, `test_each_space_becomes_a_dash`, `test_every_unicode_space_separator_becomes_a_dash` (NBSP, U+3000 etc.), `test_lower_that_changes_the_length_is_applied_before_the_cut` (`İ`), `test_a_suffixed_name_never_equals_the_natural_name_of_another_title` (`a (57)` → `a-(57).md` ≠ `a (57).md`) |
| `render` seguido de `parse` devolve o mesmo `Head` | `test_render_followed_by_parse_returns_the_same_head` (8 combinações, com e sem `previous`/`linked_by`/`collides_with`), `test_render_writes_every_field_in_the_fixed_order` (texto exato da §5.6) |
| Campo repetido, fora de ordem, desconhecido, ausente, `\r`, `title` com `: ` | `test_parse_refuses_a_repeated_field` (7), `test_parse_refuses_fields_out_of_order` (7), `test_parse_refuses_an_unknown_or_malformed_line` (12), `test_parse_refuses_a_missing_required_field` (4), `test_parse_refuses_a_carriage_return_in_the_header` e `…_in_the_body_and_in_one_header_line`, `test_parse_title_is_everything_after_title_colon_space_to_the_end_of_the_line`: verdes |
| O corpo é regerado | `test_body_is_regenerated_with_the_same_text_for_the_same_triggers`, `test_body_is_regenerated_from_the_triggers_stored_in_the_database` (`Database.triggers_of` → `render` → `parse`) |
| Cobertura ≥ 90%; lint, formatação e suíte limpos | `ruff check` e `ruff format --check` limpos (26 arquivos); 599 passaram, 0 pulados, 3,7 s (as 217 da M1.2 incluídas); cobertura `filenames.py` 100% (49/49), `head_format.py` 100% (135/135), total 100% |
| Todas as mutações mortas | 168/168 |

- **Mutações (168/168 mortas):** script `<rascunho>/e1/mutar_m1_3.py`, saída completa em `mutar_m1_3.saida.txt` (mesma pasta). Cada mutação roda só o arquivo de teste do módulo (`test_filenames.py` ou `test_head_format.py`), com `uv run --no-sync`, sem `.pyc`, restauração byte a byte e as duas suítes verdes depois. `filenames.py` (70): NFC removido, trocado por NFD e por NFKC; `title` vazio e só com espaços aceitos; quebra de linha aceita e conjunto reduzido a `\n` e `\r`; controle aceito e limitado a U+0000–U+001F; substituto isolado aceito; limite de 300 em 301 e 299, `>` virando `>=`, recusa removida, comprimento contado antes da NFC; mensagens que repetem o `title` (3); cada um dos 9 caracteres proibidos fora da lista; controle não trocado, trocado só abaixo de U+0020, `_` virando `-` e vazio; troca removida do `stem`; D-E1-13: sem `lower()`, `casefold()`, maiúsculas, `lower()` depois do corte, espaço sem troca, só o espaço ASCII trocado, espaço por `_` e removido, categoria errada; corte em 101 e 99, removido, em pontos de código, `>` virando `>=`, um caractere a mais, peso do *emoji*, de U+FFFF e de U+10000; aparo de `-` e ponto no fim e de `-` no começo, tratamento de nome reservado; extensão; sufixo do id (5 variantes, uma com `-` no lugar do espaço); id não validado, zero, booleano e não inteiro aceitos; `matches_title` só com um dos nomes, sem caixa, com qualquer id e por prefixo. `head_format.py` (98): `Head` mutável e cada validação (id, NFC, par `previous`/`linked_by`, `linked_by`, `periodic`, `collides_with`, `events` vazio e não tupla, ordem crescente, repetidos, `consolidated`, número booleano, zero e não inteiro); `render` sem conferir os `events`, conferindo só o conjunto, com o corpo antes; `---` trocado, ordem dos campos (4 variantes), campos opcionais sempre escritos, nome do `collides_with`, `events` sem espaço e sem colchetes, `consolidated` em maiúscula e fixo, sem a linha de fechamento, sem `\n` final, CRLF, BOM; corpo (`#` a menos e a mais, `*` e sem espaço, continuação com 4, 1 e 0 espaços ou descartada, `splitlines`, sem `\n` final, sem os `excerpt`, sem validar, `\r`, substituto, texto repetido no erro); `parse` sem o nome no erro (2), BOM e bytes inválidos (3), `\r`, sem `\n` final, primeira linha, fechamento aparado e por prefixo, campo desconhecido e linha sem separador, separador `:` e último `: `, repetido, ordem (2), valor aparado, fechamento ausente, campo obrigatório (5), corpo aparado e cortado (3), `collides_with`, `previous`, `linked_by`, `events`, `consolidated` e `title` ignorados ou aparados (6), regex de número (3) e de `events` (4), `consolidated` (3). A primeira execução (antes da D-E1-13) deixou 1 viva (`\d` no lugar de `[0-9]`: o `id` `1٥` ainda é recusado pelo primeiro dígito, mas `\d*` aceitaria o resto); o caso `id: 1٥` entrou em `test_parse_refuses_a_malformed_id` e a execução seguinte matou as 159. Depois da D-E1-13 entraram 10 mutações em `filenames.py` e as 168 foram reexecutadas, todas mortas. Nenhuma equivalente.
- **Suíte:** lint e formatação limpos; 599 passaram, 0 pulados, 3,7 s; cobertura total 100%.

### Decisões de implementação e desvios

Refinos `*M1.3:*` anotados nas §5.5 e §5.6 do PRD, sem mudar regra decidida (o PRD é omisso; escolhido o mais estrito):

- **Caixa, espaço e sufixo (D-E1-13, decidida pelo responsável após a primeira entrega):** o `stem` passa tudo para minúsculas (`str.lower()`, não `casefold()`) e troca cada `Zs` por `-`; ordem NFC, recusas, `_`, `lower()`, `Zs` por `-`, corte (o `lower()` pode alongar o texto, como em `İ`, e o corte vem depois). O critério “mesmo `stem` na caixa” vale literalmente. O sufixo ` (<id>)` mantém o espaço, e um `stem` nunca tem espaço: `a (57)` dá `a-(57).md`, diferente de `a (57).md` (o sufixo de `a` com `id` 57). `matches_title` continua exato.
- **Fim do `stem`:** não apara `-` nem ponto, nem o de um corte que termina em `-` (`x-.md` e `x..md` funcionam, achados 6 e 7); testado também no disco.
- **`events` nunca vazio:** `Head` e `parse` recusam `events: []` (todo `head` nasce com `trigger`, RF-03 e D-E1-12). **Proposta alternativa:** aceitar `events: []` no formato e deixar `head_without_trigger` (M1.6) para o `check`.
- **`excerpt` com `\r`:** `render_body` recusa (`StorageError`), porque o formato não admite `\r`; o texto de um `event` do Windows pode trazer `\r\n`. **Proposta:** a E2 normaliza os `excerpt`s (`\r\n` → `\n`) antes de `create_head`, ou a M1.4 aceita a normalização só no corpo (a verdade fica no SQLite). Em todo caso, a M1.4 deve gerar o corpo **antes** de abrir a transação do passo 1, senão a recusa deixaria um `pending_creates` que o `recovery` não refaz.
- **Além do PRD, recusado:** substituto isolado no `title` (categoria `Cs`) e no `excerpt`; quebras de linha Unicode (U+2028, U+2029, `\x85` etc.) no `title`; `title` fora de NFC ou inválido dentro de um `.md`; arquivo sem `\n` final; primeira linha diferente de `---` (BOM incluído).
- **API:** `matches_title(name, title, id)` e `parse_bytes` não estavam no PRD (úteis ao `check`, ao `recovery` e à `heads` da M1.4); `Head` entrou em `storage/__init__.py` (§5.1). `db.py` não foi alterado.
- **Não feito (fora da M1.3):** `heads.py`, `Store`, publicação por `os.link`, `HeadIndex`, `check`, `recovery`.

### Pendente

- Aprovação da M1.3.
- Questão para o orquestrador/responsável, sem decisão do subagente: `excerpt` com `\r` (recusado, hoje).
- Próximo: M1.4 (`head`s em disco e índice).

---

## 13/12/2026 — E1: M1.2 aprovada por critérios; D-E1-11 e D-E1-12 decididas

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** relatório do subagente da M1.2, `git diff` (`config.py`, PRD da E1), `src/llm_memory/storage/{__init__,layout,db}.py`, `docs/PRDs/PRD-E1-armazenamento.md` (M1.2, §9), `docs/PRDs/PRD_memoria-llm.md` (§13.4).

O responsável, sobre as duas questões da entrega: D-E1-11 “pontos de código, não é para ter emoji no caminho”; D-E1-12 “Recusar (Recomendado)”.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M1.2 é intermediário |
| Tudo atendido | 4 submilestones e 3 critérios com teste nomeado e número (PRD, M1.2) |
| Suíte limpa | `ruff check` e `ruff format --check` limpos (22 arquivos); `pytest -m "not slow"`: 217 passaram, 9,2 s; cobertura 100% (`db.py` 171/171, `layout.py` 19/19, `config.py` 51/51); mutações 116/116 mortas (relatado pelo subagente; `<rascunho>/e1/mutar_m1_2.py`) |
| Nada a decidir | D-E1-11 (pontos de código: confirma o implementado) e D-E1-12 (recusa de lista vazia, regra da M1.4) decididas pelo responsável; refinos `*M1.2:*` (classe `Database`, `Store` só na M1.4, `StorageError` em `errors.py`, conferência dos `PRAGMA`s) não mudam regra |
| Documentos consistentes | `verificar_prd.py` OK nos três PRDs; `verificar_portao.py --milestone M1.2` OK |
| Escopo do diff | Só `config.py`, `storage/`, `tests/`, PRD da E1 e WORKLOG; `cli.py`, `pyproject.toml`, `uv.lock` e PRD mãe intocados pelo subagente |

Commits: `feat(e1): M1.2 — esquema SQLite, ids e layout` e `docs(e1): M1.2 aprovada por critérios; D-E1-11 e D-E1-12 decididas`.

---

## 13/12/2026 — E1: M1.2 (esquema SQLite, `id`s e layout) — entregue

**Branch:** `e1/armazenamento`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 12 e 13/12/2026 da E1 e "M0.3 … entregue" da E0, como formato), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro: §4, §5.1 a §5.4, §5.8 e §5.11, M1.2, D-E1-2, D-E1-3, D-E1-9, D-E1-10, achados 14 a 16, 20 e 21), `src/llm_memory/config.py`, `src/llm_memory/cli.py`, `src/llm_memory/storage/__init__.py`, `tests/test_config.py`, `tests/test_cli.py`, `tests/test_package.py`, `pyproject.toml`, `mutar_m0_3.py` (`<rascunho>`, script-modelo).

Nenhum custo real: sem API, sem rede, nenhum segredo lido; dados de teste sintéticos em `tmp_path`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M1.2.1 | `config.py`: `MAX_HOME_LENGTH = 120` e `_plain` (caminho sem o prefixo `\\?\`); `storage/layout.py`: `Layout` (`db_path`, `heads_dir`, `create()` sob demanda) |
| M1.2.2 | `storage/db.py`: `Database.open(layout, write=...)`, `PRAGMA`s conferidos em toda conexão, `SCHEMA_STATEMENTS` (seis tabelas `STRICT`, índice `memories_previous`, oito gatilhos), `user_version = 1`, recusa de versão desconhecida; `storage/errors.py`: `StorageError` |
| M1.2.3 | `Database.add_event`, `create_memory_record` (alocação, `trigger`s e `pending_creates` numa transação), `record_exit` (`memories` + `pending_exits`, e cópia dos `trigger`s em `merged`), `delete_pending_create`/`delete_pending_exit`, consultas `get_event`, `triggers_of`, `get_memory`, `pending_creates`, `pending_exits` |
| M1.2.4 | `<rascunho>/e1/mutar_m1_2.py`, saída em `mutar_m1_2.saida.txt`: 116/116 mortas |
| Testes | `tests/storage/test_layout.py` (8), `tests/storage/test_db.py` (127), `tests/test_config.py` (+8, total 45) |

### Evidências (critérios da M1.2)

| Critério | Teste e resultado |
|---|---|
| Pasta e banco criados sob demanda; nada criado em leitura | `test_open_for_write_creates_folder_heads_and_database_on_demand`, `test_open_for_read_creates_nothing_when_home_is_missing`, `test_open_for_read_creates_nothing_when_only_home_exists`, `test_open_for_read_keeps_database_bytes_and_creates_no_heads_folder`, `test_create_makes_home_and_heads_on_demand_including_missing_parents` (layout): verdes |
| `foreign_keys` ligada em toda conexão | `test_foreign_keys_is_on_in_every_connection[write\|read]` (duas conexões cada), `test_foreign_keys_refuse_a_row_that_points_to_an_unallocated_id`; `test_storage_error_is_raised_when_a_pragma_does_not_hold` (um pragma que não pega derruba a abertura) |
| `id` nunca reaproveitado depois de queda simulada | `test_memory_id_is_never_reused_after_a_simulated_crash` (confirma, fecha a conexão, abre outra: `id` maior) e `test_memory_id_is_not_reused_even_if_the_last_allocation_row_disappears` (remove a última linha avulsa de `memory_ids`: o próximo `id` continua maior) |
| `UPDATE` e `DELETE` recusados em `events`, `memories`, `triggers` | `test_update_and_delete_are_refused_in_immutable_tables` (3 tabelas × 2 comandos; contagens intactas), `test_update_with_a_real_change_is_refused_and_the_row_is_unchanged` |
| `memories` recusa `previous_id` sem `linked_by`, `isolated` com `previous_id`, `merged_into` com `previous_id` ou `isolated`, `id` não alocado | `test_memories_refuses_previous_id_without_linked_by`, `..._isolated_with_previous_id`, `..._merged_into_with_previous_id`, `..._merged_into_with_isolated`, `..._an_id_that_was_not_allocated`, mais os formatos válidos em `test_memories_accepts_the_valid_shapes` |
| `pending_exits` recusa `isolated` com sucessor e `superseded`/`merged` sem sucessor | `test_pending_exits_refuses_isolated_with_successor`, `test_pending_exits_refuses_superseded_or_merged_without_successor[superseded\|merged]` |
| `UPDATE` recusado em `pending_creates` e `pending_exits` | `test_update_is_refused_in_the_intent_tables[pending_creates\|pending_exits]`; `test_intent_tables_accept_insert_and_delete` |
| `triggers` recusa `excerpts` que não é lista JSON | `test_triggers_refuses_excerpts_that_are_not_a_json_array` (objeto, texto, número, `null`, malformado, vazio, truncado) e `test_triggers_accepts_excerpts_that_are_a_json_array` |
| Transação de criação desfeita não deixa `trigger` nem `pending_creates` | `test_create_memory_record_undone_by_an_exception_leaves_nothing` (exceção no `before_commit`), `test_create_memory_record_with_an_invalid_second_trigger_leaves_nothing`, `test_create_memory_record_runs_in_a_single_transaction` |
| Versão de esquema desconhecida | `test_unknown_newer_schema_version_is_a_storage_error[write\|read]` (banco intacto, caminho na mensagem), `test_version_zero_with_existing_tables_is_a_storage_error_and_is_not_migrated` |
| `LLM_MEMORY_HOME` com mais de 120 caracteres | `test_load_rejects_home_with_more_than_120_characters` (121) e `test_load_accepts_home_with_exactly_120_characters` em `tests/test_config.py`; com prefixo `\\?\` (Windows): `test_load_does_not_count_the_extended_length_prefix` |
| Cobertura ≥ 90%; lint e formatação limpos; suíte inteira verde | 217 passaram, 0 pulados, 5,6 s; cobertura total 100% (`db.py` 171/171, `layout.py` 19/19, `errors.py` 1/1, `config.py` 51/51); `ruff check` limpo; `ruff format --check`: 22 arquivos já formatados; sem `ResourceWarning` (`-W error::ResourceWarning` em `tests/storage`) |
| Todas as mutações mortas | 116/116 |

- **Mutações (116/116 mortas):** script `<rascunho>/e1/mutar_m1_2.py`, saída completa em `mutar_m1_2.saida.txt` (mesma pasta). Cada mutação roda só o arquivo de teste do módulo afetado (`tests/test_config.py`, `tests/storage/test_layout.py` ou `tests/storage/test_db.py`), com `uv run --no-sync`, sem `.pyc`, restauração byte a byte e suíte dos três arquivos verde depois. `config.py` (11): limite 121 e 119, `>` virando `>=`, regra removida, comprimento do valor escrito, prefixo contado, mensagem sem a variável e sem o limite, truncamento em vez de erro, `_plain` sem os dois prefixos. `layout.py` (8): nomes do banco e de `heads`, `create()` sem `heads/`, sem `parents`, com `exist_ok=False`, construção que já cria, erro do sistema de arquivos sem `StorageError` e sem caminho. `db.py` conexão e transação (23): sem `create()` ao gravar, criação ao ler, leitura sem recusar banco ausente e sem `mode=ro`, sem `isolation_level=None` (gravação e leitura), cada `PRAGMA` removido, trocado ou não conferido, conexão que não fecha ao falhar, `BEGIN` no lugar de `BEGIN IMMEDIATE`, sem `COMMIT`, sem `ROLLBACK`, escrita em conexão de leitura, erro do SQLite sem virar `StorageError` e sem caminho. Versão (7). Esquema (47): `STRICT` por tabela (6), `AUTOINCREMENT` (2), índice (2), colunas, cada chave estrangeira e cada `CHECK` de `memories`, `triggers`, `pending_creates` e `pending_exits`, e os gatilhos por tabela, por comando e os dois de `pending_*`. Operações e consultas (22). A primeira execução deixou 3 vivas: `isolation_level` da conexão de leitura (o teste só olhava a de gravação; ganhou o caso `read`) e os dois `ORDER BY memory_id` de `pending_creates`/`pending_exits`, **equivalentes** (a coluna é o `rowid`, que já sai em ordem; nenhum teste os distingue); as duas ficam listadas no script como "equivalente, não executada".
- **Suíte:** lint e formatação limpos; 217 passaram, 0 pulados, 5,6 s; cobertura total 100%.

### Decisões de implementação e desvios

Refinos `*M1.2:*` anotados nas §5.1 a §5.4 do PRD, sem mudar regra decidida:

- **120 caracteres (§5.2):** conta os pontos de código do caminho resolvido sem `\\?\`; a regra roda depois das duas do repositório (uma pasta longa dentro do repositório é recusada por estar dentro).
- **`StorageError` e `Database` (§5.1):** `storage/errors.py` evita ciclo de importação; as operações vivem na classe `Database`; a fachada `Store` fica para a M1.4 (nada a passar entre `db` e `heads` ainda).
- **`PRAGMA`s conferidos (§5.3):** depois de aplicar, a conexão lê cada valor e recusa o que não pegou (princípio 5). Banco novo = versão 0 sem tabela, aberto para gravar (inclui `memory.db` de zero byte); versão 0 com tabelas é erro; leitura nunca inicializa.
- **Erros do SQLite (§5.3, §5.11):** viram `StorageError` com o caminho do banco e a mensagem do SQLite (restrição e coluna, nunca valores; testado com texto sentinela).
- **`record_exit` (§5.4, §5.8):** deriva `isolated` e `merged_into` de `kind`; em `merged` copia os `trigger`s dentro da mesma transação (passo 1 completo, sem arquivos). `memory_linked_by` (coluna de `memories`) e `linked_by` (coluna de `pending_exits`) são parâmetros separados; a pré-condição do passo 0 (sem `event` compartilhado) é da M1.5, mas o banco já recusa (`UNIQUE`) e desfaz tudo.
- **Não feito (fora da M1.2):** `Store`, `create_head` completo, `.md`, `recover`, `check`, CLI (`cli.py` intacto).

### Questões para o responsável (sem decisão do subagente)

- **Unidades do limite de 120:** o PRD diz "caracteres"; `len()` conta pontos de código, e o Windows conta unidades UTF-16 (o achado 10 mede o caminho em unidades). Um caminho com caractere fora do plano básico (por exemplo, um *emoji*) pesa 1 aqui e 2 no Windows, e o orçamento da D-E1-4 (120 + 127 = 247 de 259) tem folga de 12. Proposta: manter pontos de código (caso raro, folga cobre até 12 desses caracteres); se preferir rigor, contar unidades UTF-16 (`len(texto.encode("utf-16-le")) // 2`), mudança de uma linha.
- **`create_memory_record` com lista vazia de `trigger`s:** o banco aceita e o `check` a acusaria depois (`head_without_trigger`). O PRD não diz se a criação deve recusar. Proposta: recusar com `StorageError` na M1.4 (`create_head`), onde a regra "todo `head` tem `trigger`" é do chamador; aqui o primitivo continua permissivo.

### Pendente

- Aprovação da M1.2.
- Próximo: M1.3 (nome de arquivo e formato do `head`).

---

## 13/12/2026 — E1: PRD (v1.0) e M1.1 (reconhecimento) aprovados; D-E1-1 a D-E1-10 decididas

**Branch:** `e1/armazenamento`.

**Documentos abertos antes da tarefa:** `docs/PRDs/PRD-E1-armazenamento.md` (cabeçalho, M1.1, §9), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §13.4), `WORKLOG.md`.

O responsável: “concordo com as propostas e aprovo o prd e m1.1”.

| Item | Registro |
|---|---|
| PRD E1 | v1.0; Status “PRD v1.0 e M1.1 aprovados”; M1.1.1 a M1.1.6 e os dois critérios marcados; linha `**M1.1 aprovado** (13/12/2026)` |
| Decisões | D-E1-1 a D-E1-10 decididas (responsável confirmou as propostas) |
| PRD mãe | v1.9: cabeçalho, histórico, §13.4 (E1 em implementação) e “Desvios da E1 em relação a este PRD” (§9.3, §10.2, §12.2, §12.3, RF-28, limite de `LLM_MEMORY_HOME`); o texto dessas seções é reescrito no encerramento da E1 |
| Git | `docs(e1): PRD do armazenamento e M1.1 (reconhecimento) aprovada`; `CLAUDE.md` fica fora do commit (não versionado, sem pedido do responsável) |

### Pendências e observações

- Próxima: M1.2 (esquema SQLite, `id`s e layout), delegada a subagente quando o responsável pedir.
- `CLAUDE.md` continua sem versionar.

---

## 12/12/2026 — E1: revisão do PRD (v0.2) e propostas para as decisões em aberto

**Branch:** `e1/armazenamento`. Sem commit: o PRD entra no git com a aprovação do PRD e da M1.1.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md`), `docs/PRDs/PRD-E1-armazenamento.md` (inteiro), `docs/PRDs/PRD_memoria-llm.md` (§7 a §15), `WORKLOG.md` (entrada anterior).

Nenhum custo real: sem API, sem rede, nenhum segredo lido. Script descartável em `<rascunho>` (`e1/medir_link.py`, saídas `medir_link.312.saida.txt` e `medir_link.313.saida.txt`).

O responsável: “revise prd-e1. faça proposta para as decisões em aberto”.

| Item | Registro |
|---|---|
| Achados 18 e 19 (medidos) | `os.link` publica sem sobrescrever e recusa `a.md` quando existe `A.md` (`winerror` 183), 1,3 a 2,9 ms por criação com `fsync`; Python 3.12.16 e 3.13.18 com SQLite 3.53.1, `STRICT` e JSON funcionando. A nota condicional da §5.7 sobre `os.link` foi resolvida |
| Achados 20 a 22 (leitura) | A criação de `head` grava `trigger`s e `.md` sem registro de intenção (queda deixa `orphan_trigger` ou `head_without_trigger` que nada conserta); o `merge` do §10.2 deixa o `trigger` da `memory` nova órfão para sempre; o `rename` da E3 pode deixar dois `.md` com o mesmo `id` (risco para a E3) |
| Lacuna corrigida | O `recover()` da v0.1 não tinha como achar o `.md` de um `id` sem varrer: `pending_exits` passa a guardar `leaving_file` e `successor_file` |
| Decisões novas | D-E1-9 (criação de `head` em três passos com `pending_creates`) e D-E1-10 (`merge` como terceira saída da `surface`, coluna `memories.merged_into`), com proposta e alternativas. D-E1-1 e D-E1-3 refinadas; D-E1-2, D-E1-4 a D-E1-8 mantidas |
| Consistência | Referências ao achado 16 corrigidas para 17 (§2.1, achado 5); `check` passa de 15 a 17 códigos (`broken_merge`, `pending_create`); milestones, esforço (≈ 3,7 d) e Definition of Done atualizados |
| PRD mãe | v1.8: cabeçalho, histórico e §13.4; §9.3, §10.2, §12.2 e §12.3 continuam sem alteração até a aprovação |

### Pendências e observações

- Aprovação do PRD (v0.2) e da M1.1, com decisão sobre D-E1-1 a D-E1-10.
- `CLAUDE.md` ainda sem versionar: o `verificar_portao.py --etapa E1` continua listando-o como arquivo fora de `docs/PRDs/`.

---

## 12/12/2026 — E1: PRD do armazenamento (rascunho) e M1.1 (reconhecimento) entregue

**Branch:** `e1/armazenamento` criada a partir de `feat/memoria-llm` (`c6c832e`). Sem commit: o PRD entra no git com a aprovação do PRD e da M1.1.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` inteiro; `references/modelo-prd-etapa.md`, `references/modelo-worklog.md`), `WORKLOG.md` (inteiro), `docs/PRDs/PRD_memoria-llm.md` (inteiro), `docs/PRDs/PRD-E0-fundacao.md` (inteiro, como modelo), `pyproject.toml`, `src/llm_memory/cli.py`, `README.md`.

Nenhum custo real: sem API, sem rede, nenhum segredo lido. Scripts descartáveis em `<rascunho>` (`e1/medir_fs.py`, `medir_varredura.py`, `prototipo_12_2.py`, com as saídas `*.saida.txt`); só contagens, nomes e tempos foram registrados.

O responsável: “implemente e1”.

Portão: `verificar_portao.py --etapa E1` deu `FALHA` (sem PRD da E1). Em vez de código, foram escritos o PRD e as medições; **nenhum arquivo de código, teste, configuração ou dependência foi tocado**.

| Item | Registro |
|---|---|
| PRD E1 | `docs/PRDs/PRD-E1-armazenamento.md` v0.1: objetivo, achados 1 a 17, escopo, especificação (§5.1 a §5.11), rastreabilidade, 7 milestones (M1.1 a M1.7, ≈ 3,3 d), Definition of Done, decisões D-E1-1 a D-E1-8 com proposta, riscos. `verificar_prd.py`: OK |
| PRD mãe | v1.7: cabeçalho, histórico e §13.4 ("PRD em rascunho"). §12.2 e §12.3 **não** foram alteradas: a alteração proposta (D-E1-1) só entra com a aprovação |
| Achado central (17) | A ordem do PRD mãe para a saída da `surface` (insere, grava o sucessor, apaga o antigo) perde a ligação `previous` se a queda vier depois do passo 1: o `recovery` do PRD mãe apaga o `.md` antigo, o sucessor fica sem `previous`, e o `check` de 3 itens do PRD mãe não vê. Protótipo: com registro de intenção no SQLite (`pending_exits`), os 4 pontos de queda terminam corretos |
| Achados de ambiente (6 a 16) | Caracteres proibidos recusados; nomes reservados (`CON.md`) aceitos; `A.md` e `a.md` são o mesmo arquivo e a segunda escrita sobrescreve em silêncio (criação exclusiva obrigatória); NFC e NFD são arquivos distintos; limite de 259 no caminho total (`LongPathsEnabled = 0`); varredura de 5.000 `head`s: 1,3 a 1,9 s aquecida e 73 a 92 s na primeira leitura (RNF-05 não cabe numa varredura por chamada); `os.replace` e `unlink` falham com o arquivo aberto (winerror 5 e 32); sem `fsync` de diretório; transação SQLite 7,4 ms (`DELETE`/`FULL`) contra 0,83 ms (`WAL`/`FULL`); diário quente impede leitura com `mode=ro` |
| Estado do repositório | `git status`: só `PRD-E1-armazenamento.md` e `CLAUDE.md` novos; PRD mãe e WORKLOG alterados. `verificar_portao.py --etapa E1`: `FALHA` esperada (PRD não aprovado) |

### Pendências e observações

- **Aprovação do PRD e da M1.1** pelo responsável (as duas se aprovam juntas) e decisão sobre D-E1-1 a D-E1-8 (propostas no §9 do PRD). A D-E1-1 altera o PRD mãe (§12.2, §12.3, §9.3) e é a mais importante.
- Nenhum código da E1 antes disso.
- Pendentes da E0: nome do responsável para os cabeçalhos; `CLAUDE.md` ainda sem versionar (o `verificar_portao.py` o lista como arquivo fora de `docs/PRDs/`).

---

## 12/12/2026 — E0 concluída: M0.4 aprovada, merge e tag `e0-fundacao`

**Branch:** `e0/fundacao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (M0.4, §8), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho, §13.4), skill `prd-etapas` (`references/modelo-worklog.md` §5).

O responsável: “tudo aprovado. pode fechar e0”.

| Item | Registro |
|---|---|
| M0.4 | Aprovada (12/12/2026): ensaio do zero em clone novo, suíte em 3.13 e 3.12, busca de segredos e de dados |
| Definition of Done | Assinada; 7 itens marcados com evidência. Conferências finais: `git log --all -p` com 0 ocorrência do nome de usuário do Windows e 0 chave; 0 `*.db`; `<legado>`: não existe |
| PRDs | PRD E0 v1.4 ("E0 concluída"); PRD mãe v1.6: situação das etapas, desvios e histórico |
| Merge e tag | Aprovação `9cf21b0`; merge `--no-ff` `24d03c4` em `feat/memoria-llm`; tag anotada `e0-fundacao` no merge; `e0/fundacao` avançada até `feat/memoria-llm` |
| CI | Não há (D23: testes locais, sem remoto); sem push |

Próximo: PRD da E1 (Armazenamento), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E0: nome do responsável para os cabeçalhos dos PRDs; `CLAUDE.md` ainda sem versionar.

---

## 12/12/2026 — E0: M0.4 aprovada; Definition of Done assinada

**Branch:** `e0/fundacao`. Commit: `docs(e0): M0.4 aprovada; Definition of Done assinada`.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (M0.4, §8, §2.4), `docs/PRDs/PRD_memoria-llm.md`.

O responsável: “tudo aprovado. pode fechar e0”.

| Item | Registro |
|---|---|
| Revisão do orquestrador | Suíte, lint, formatação e `verificar_prd.py` reexecutados; mutações reexecutadas: 19/19 (M0.2) e 62/62 (M0.3) mortas; ensaio do zero repetido em clone novo de `bcf5e82` (5 comandos com código 0; 74 passaram em 3.13 e 3.12; cobertura 100%; `uv sync --locked` sem mudança) |
| M0.4 | Aprovada: M0.4.1 a M0.4.3 e os 4 critérios marcados; M0.4.4 fecha no commit de encerramento |
| Definition of Done | Assinada; 6 de 7 itens marcados com evidência; o sétimo (merge, tag, PRD mãe) fecha no encerramento |

Próximo: merge `--no-ff` em `feat/memoria-llm` e tag `e0-fundacao`.

---

## 12/12/2026 — E0: achados 19 e 20 decididos e resolvidos

**Branch:** `e0/fundacao`. Commit de código `fix(e0): sentinelas de teste sem prefixo de chave de API`; a documentação entra junto da entrega da M0.4.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.4), `docs/PRDs/PRD-E0-fundacao.md` (§2.4, M0.4, §8).

O responsável (achado 19): “Trocar em HEAD e reescrever o histórico”. (achado 20): “Trocar por texto sem prefixo sk-”.

| Item | Registro |
|---|---|
| Achado 19 | Antes: backup da branch e do `WORKLOG.md`/PRD no rascunho. `git filter-branch` em `da2078c..e0/fundacao`, trocando o caminho do rascunho por `<rascunho>` no `WORKLOG.md`; árvores idênticas às antigas, exceto 2 linhas; hashes novos `0127f46`, `406f58a`, `a682927`, `dc2432a`; backup, `refs/original`, *reflog* e objetos antigos apagados (`gc --prune=now`); `git log --all -p`: 0 ocorrências do nome. Sem remoto: nada a reescrever fora do repositório local |
| Achado 20 | Subagente Sonnet trocou as 2 cadeias em `tests/test_config.py`; lint e formatação limpos, 74 passaram, cobertura 100%; mutações da M0.3 62/62 mortas; `git grep` por `sk-` em `src`, `tests`, `README.md`, `pyproject.toml`: 0 |

---

## 12/12/2026 — E0: M0.4 (Ensaio do zero e encerramento) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação e assinatura da Definition of Done.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (as quatro entradas mais recentes: "M0.3 … aprovada por critérios", "D-E0-7 decidida", "M0.3 — revisão do orquestrador; D-E0-7 aberta" e "M0.3 … — entregue"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, M0.4, §8, D-E0-1, D-E0-7), `docs/PRDs/PRD_memoria-llm.md` (cabeçalho e §13.4, só leitura), `README.md`, `tests/test_config.py` (linhas 296 a 325).

Nenhum custo real: sem API, sem chave lida; rede só o cache do `uv` (nenhum download de Python: 3.13.18 e 3.12.16 já instalados). `<rascunho>` = `…/scratchpad` do `claude/s/832426880366` no diretório temporário do sistema.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele. Nenhum arquivo de código, teste, configuração, README, `pyproject.toml`, `uv.lock` ou dado foi alterado: só o PRD e este WORKLOG.

### M0.4.1 — Clone novo, só os comandos da §1

`git clone --branch e0/fundacao <repositório> <rascunho>/clone_m0_4` (apagado antes; 0,2 s, código 0). HEAD do clone: `4793ba4` (igual ao do repositório). Nenhuma variável de ambiente (`UV_*`, `VIRTUAL_ENV`, `PYTHON*`, `LLM_MEMORY_*`, `ANTHROPIC_*`: nenhuma definida) e nenhum `pip`. Dentro do clone:

| Comando | Código | Tempo | Resultado |
|---|---|---|---|
| `uv sync` | 0 | 0,96 s | CPython 3.13.18; `.venv` criada; 10 pacotes resolvidos e instalados (`llm-memory==0.1.0` construído do clone; `ruff==0.17.7`, `pytest==9.2.0`, `pytest-cov==7.1.0`, `coverage==7.18.0`, `pluggy==1.7.0`) |
| `uv run ruff check .` | 0 | 0,47 s | "All checks passed!" |
| `uv run ruff format --check .` | 0 | 0,15 s | "15 files already formatted" (o repositório real diz 16: o `ruff` 0.17 também confere `.md` e o `CLAUDE.md` sem versionar entra na conta) |
| `uv run pytest` | 0 | 2,71 s (0,81 s de teste) | 74 passaram, 0 pulados, 0 falharam; cobertura total 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); "Required test coverage of 90% reached" |
| `uv run llm-memory --help` | 0 | 0,21 s | `usage: llm-memory [-h] [--version] COMMAND ...`; lista `ingest`, `consolidate`, `check` e `serve`, cada um "(not implemented)" |
| `uv sync --locked` | 0 | 0,06 s | "Checked 10 packages"; `git diff --exit-code uv.lock`: código 0 |

- **`git status` do clone:** vazio; só `.venv`, `.coverage`, `.pytest_cache`, `.ruff_cache` e `__pycache__` aparecem em `git status --ignored`.
- **`git ls-files --eol` do clone:** 16 arquivos `i/lf w/lf` e 4 `__init__.py` vazios `i/none w/none` (esperado); script em Python: 0 bytes `\r` nos 20 arquivos versionados.

### M0.4.2 — Python 3.12

| Comando | Código | Tempo | Resultado |
|---|---|---|---|
| `uv run --python 3.12 python --version` | 0 | 0,77 s | `Python 3.12.16`; "Removed virtual environment … Creating virtual environment", 10 pacotes em 206 ms |
| `uv run --python 3.12 pytest` | 0 | 4,65 s (0,92 s de teste) | `platform win32 -- Python 3.12.16`; 74 passaram, 0 pulados; cobertura total 100%, meta 90% |
| `uv run --python 3.12 ruff check .` | 0 | 0,14 s | "All checks passed!" |
| `uv run python --version` (de volta ao `.python-version`) | 0 | 0,46 s | `Python 3.13.18`; a `.venv` é recriada sozinha |
| `uv run pytest` (3.13) | 0 | 2,03 s (0,77 s de teste) | 74 passaram, 0 pulados; cobertura total 100% |
| `uv sync --locked`; `uv run ruff check .`; `uv run ruff format --check .`; `uv run llm-memory --help` | 0; 0; 0; 0 | 0,06 s; 0,15 s; 0,10 s; 0,22 s | Limpos; `git status` do clone vazio e HEAD `4793ba4` |

Nenhum teste falhou em 3.12.

### M0.4.3 — Busca de segredos e de dados

Script descartável `<rascunho>/busca_m0_4.py` (só leitura: `git log`, `git grep`, leitura do `uv.lock`; o e-mail e o nome de usuário vêm de `git config user.email` e do ambiente só para a busca e não são impressos). Conjuntos: `git log --all -p` (2 branches, 6 commits, 2.803 linhas), `git log --all --name-only --pretty=format:` (20 caminhos distintos), `git grep` em `HEAD` e `uv.lock`; repositório real e clone dão contagens idênticas. Medido em `4793ba4`, antes das edições desta entrega.

| Padrão | `log -p` (linhas) | `HEAD` (linhas) | `uv.lock` | Classificação |
|---|---|---|---|---|
| `sk-ant` | 2 (`tests/test_config.py`) | 2 (mesmo arquivo) | 0 | Valores **falsos** de teste (`test_load_reads_only_the_home_variable`, `test_load_errors_never_expose_other_variables`); não são chave |
| `sk-` | 2 (`tests/test_config.py`, as mesmas) | 2 | 0 | Idem |
| `ANTHROPIC_API_KEY=` | 0 | 0 | 0 | — |
| `ANTHROPIC_API_KEY` e `api_key` (sem caixa) | 14 em 5 arquivos (`README.md` 1, `WORKLOG.md` 2, PRD E0 4, `config.py` 1, `tests/test_config.py` 6) | 12 em 5 arquivos (PRD E0: 2) | 0 | **Nome, sem valor**; nenhum valor aparece (README e `config.py`: "reservada, não lida"; testes: sentinelas falsas) |
| `Bearer ` | 0 | 0 | 0 | — |
| `password` | 0 | 0 | 0 | — |
| `*.db`, `*.sqlite*`, `heads/`, `memory.db` (nomes) | 0 em 20 caminhos | 0 em `git ls-files` | — | — |
| E-mail pessoal do git | 0 | 0 | 0 | — |
| Nome (`user.name`) do git | 0 | 0 | 0 | — |
| **Nome de usuário do Windows** | **2** (`WORKLOG.md`) | **2** (`WORKLOG.md`, linhas 87 e 154) | 0 | **Achado 19**: caminho do script de mutação no rascunho, nos commits `6e0c87d` e `6338dea` |

Metadados de commit (autor, data) ficam fora de `log -p`; não são achado. Nenhum valor de e-mail ou de usuário foi escrito em arquivo nem neste registro.

### Evidências (critérios da M0.4)

| Critério | Evidência |
|---|---|
| No clone novo: `uv sync`, lint, formatação, `pytest`, `llm-memory --help` sem passo manual | M0.4.1: cinco comandos com código 0; 74 passaram, cobertura 100%; `uv sync --locked` sem mudar o lock; clone limpo |
| Suíte verde em Python 3.13 e 3.12 | M0.4.2: 74 passaram em 3.13.18 e em 3.12.16, cobertura 100% nas duas |
| `git log --all -p` sem chave de API, `*.db` ou pasta de dados | M0.4.3: 0 chave (2 sentinelas falsas e o nome `ANTHROPIC_API_KEY` sem valor), 0 `*.db`/`*.sqlite*`/`heads/`/`memory.db`. Ressalva: achado 19 (usuário do Windows em 2 linhas do `WORKLOG.md`) |
| Checklist da §8 completo e assinado | Evidências escritas ao lado de cada item da §8; merge, tag, PRD mãe e assinatura **pendentes do orquestrador e do responsável** |

### Decisões de implementação e desvios

- **Nenhum desvio da especificação.** Falha ou reprovação: nenhuma; nada foi corrigido.
- **Achado 19:** o nome de usuário do Windows estava em 2 linhas do `WORKLOG.md` (caminho do rascunho). Resolvido por decisão do responsável: trecho trocado por `<rascunho>` e histórico reescrito (ver entrada "achados 19 e 20 decididos").
- **Achado 20:** as duas cadeias de teste com prefixo de chave de API eram sentinelas falsas; o responsável decidiu trocá-las por texto sem o prefixo (commit `2d54216`, mutações 62/62).
- **Achado 21:** `uv run --python 3.12` recria a `.venv` e o `uv run` seguinte volta ao 3.13 sozinho (sem passo manual).
- **Não feito (fica com o orquestrador, M0.4.4):** PRD mãe (§13.4, cabeçalho, histórico), Definition of Done assinada, merge `--no-ff` em `feat/memoria-llm`, tag `e0-fundacao`.

### Pendente

- Revisão do orquestrador (reexecutar os scripts de mutação `mutar_m0_2.py` e `mutar_m0_3.py`, suíte inteira) e aprovação da M0.4.
- Decisão sobre os achados 19 e 20.
- M0.4.4: PRD mãe, DoD assinada pelo responsável, merge e tag.

---

## 12/12/2026 — E0: M0.3 (Configuração e CLI esqueleto) — aprovada por critérios

**Branch:** `e0/fundacao`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entradas da M0.3 e de D-E0-7), `docs/PRDs/PRD-E0-fundacao.md` (M0.3, §5.3, §5.4, §9), `docs/PRDs/PRD_memoria-llm.md` (situação das etapas).

**Implementação:** subagente Sonnet (esforço high), 1 rodada de correção (aplicar D-E0-7, decidida pelo responsável); conferência dos critérios, leitura dos pontos de integração e commits pelo orquestrador. Submilestones e evidências: entrada "M0.3 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M0.3 é intermediário (nem a M0.1 nem o último) |
| Tudo atendido | M0.3.1 a M0.3.4 e os 4 critérios com teste nomeado (entrada abaixo) |
| Suíte limpa | `uv sync --locked`, lint e formatação limpos; 74 passaram, 0 pulados, 0,77 s; cobertura 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); mutações 62/62 mortas (relatado pelo subagente; reexecutadas só no último milestone); 0 bytes `\r`; `git ls-files --eol` sem arquivo fora de `i/lf` |
| Nada a decidir | D-E0-7 decidida pelo responsável e implementada. Refinos `*M0.3:*` sem mudar regra decidida: raiz do repositório = primeiro ancestral com `pyproject.toml` (sem achar: erro, sem fallback); prefixo `\\?\` removido antes de comparar; valor da variável não é aparado; `--version` imprime só a versão; sem subcomando: ajuda em `stderr`, código 2 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M0.3`: sem `FALHA` |
| Publicação | Commits `6338dea` (código) e o de documentação desta aprovação |

Pendente: oferta ao responsável de reabrir os refinos acima, se discordar. Próximo: M0.4 (Ensaio do zero e encerramento), delegada a subagente novo na mesma tarefa.

---

## 12/12/2026 — E0: D-E0-7 decidida (CLI toda em inglês)

**Branch:** `e0/fundacao`. Sem commit: a M0.3 volta ao subagente para a correção.

**Documentos abertos antes da tarefa:** `WORKLOG.md`, `docs/PRDs/PRD-E0-fundacao.md` (§5.4, §9).

O responsável: “manter textos internos e cli em inglês”. Perguntado se isso valia para toda a CLI ou só para o `argparse`, escolheu “Tudo em inglês”.

| Item | Registro |
|---|---|
| D-E0-7 | Decidida com variante: ajuda, descrições, “not implemented (E1–E4)” e erros de configuração em inglês; README e documentos em português |
| PRD E0 | §9 (decisão), §5.4 (anotação `*D-E0-7:*`), Status |

Próximo: o subagente da M0.3 traduz as mensagens, a ajuda e os testes; depois, nova revisão.

---

## 12/12/2026 — E0: M0.3 — revisão do orquestrador; D-E0-7 aberta

**Branch:** `e0/fundacao`. Sem commit: a M0.3 espera a decisão D-E0-7.

**Documentos abertos antes da tarefa:** `WORKLOG.md` (entrada da M0.3), `docs/PRDs/PRD-E0-fundacao.md` (M0.3, §5.3, §5.4, §9).

| Item | Registro |
|---|---|
| Conferência | Diff restrito ao escopo (`config.py`, `cli.py`, `__main__.py`, testes, README, `pyproject.toml`; `uv.lock` intacto); `uv sync --locked`, lint e formatação limpos; 74 passaram, cobertura 100%; `llm-memory --help` sai com 0 e `check` sem configuração com 1; `verificar_prd.py` e `verificar_portao.py` sem `FALHA`; mutações 62/62 mortas (relatado pelo subagente) |
| Por que não é aprovada por critérios | O subagente levantou que os textos internos do `argparse` (`usage:`, `options:`, mensagens de erro) ficam em inglês, contra a regra de idioma e ortografia do `CLAUDE.md`. É mudança de UI: vira **D-E0-7** (proposta: traduzir), que cabe ao responsável (SKILL.md §3, condição 4) |

Pendente: decisão do responsável sobre D-E0-7; depois, aprovação da M0.3.

---

## 12/12/2026 — E0: M0.3 (Configuração e CLI esqueleto) — entregue

**Branch:** `e0/fundacao`. Sem commit: aguarda aprovação. Entrada ajustada depois da D-E0-7 (toda a saída da CLI em inglês): os números, os testes e as mutações abaixo são os da versão final.

**Documentos abertos antes da tarefa:** `CLAUDE.md`, skill `prd-etapas` (`SKILL.md` §3, §5, §7; `references/modelo-worklog.md` §2), `WORKLOG.md` (entradas de 12/12/2026 "M0.2 aprovada por critérios", "M0.2 entregue" e "PRD E0 v1.0 e M0.1 aprovados"), `docs/PRDs/PRD-E0-fundacao.md` (inteiro: §1, §3, §4, §5.1 a §5.5, M0.3, D-E0-3, D-E0-4, riscos da §10, anotações `*M0.2:*`, achados 14 e 17), `docs/PRDs/PRD_memoria-llm.md` (RF-27), `pyproject.toml`, `tests/test_package.py`, `src/llm_memory/__init__.py`, `mutar_m0_2.py` (rascunho, script-modelo).

Nenhum custo real: sem API, sem rede, nenhum segredo lido.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M0.3.1 | `src/llm_memory/config.py`: `ConfigError` (mensagens em inglês, D-E0-7), `Config` (`frozen`, `home: Path`), `find_repo_root`, `load(environ=None, repo_root=None)` |
| M0.3.2 | `src/llm_memory/cli.py` (`main`, `argparse`, quatro subcomandos; ajuda, descrições e mensagens em inglês, D-E0-7), `src/llm_memory/__main__.py`, `[project.scripts] llm-memory = "llm_memory.cli:main"` no `pyproject.toml`; `uv sync` reinstalou o pacote |
| M0.3.3 | `README.md` em português (cita a mensagem "not implemented (E1–E4)" e a saída da CLI em inglês); `readme = "README.md"` no `pyproject.toml` |
| M0.3.4 | Mutação das regras das §5.3 e §5.4: 62/62 mortas |
| Testes | `tests/test_config.py` (37 testes), `tests/test_cli.py` (35 testes) |

### Evidências (critérios da M0.3)

| Critério | Teste e resultado |
|---|---|
| Config: ausente, vazia, relativa, raiz, dentro (inclusive com caixa diferente), válida | `test_load_rejects_missing_variable`, `test_load_rejects_empty_or_blank_variable`, `test_load_rejects_relative_home`, `test_load_rejects_home_equal_to_repo_root`, `test_load_rejects_home_inside_repo`, `test_load_rejects_home_inside_repo_case_insensitive`, `test_load_accepts_valid_home_outside_repo`: todos verdes; a mensagem de cada recusa nomeia `LLM_MEMORY_HOME` (`test_load_error_messages_name_the_variable`) |
| CLI: `--version`, `--help`, subcomandos com config válida (2) e inválida (1), sem subcomando | `test_main_version_prints_package_version_and_exits_zero`, `test_main_help_lists_the_four_subcommands_and_exits_zero`, `test_subcommand_with_valid_config_returns_2_and_reports_not_implemented[ingest\|consolidate\|check\|serve]`, `test_subcommand_with_missing_config_returns_1_and_reports_the_variable[...]`, `test_main_without_subcommand_prints_help_and_returns_2` |
| Cobertura ≥ 90%; lint e formatação limpos | 74 passaram, 0 pulados, 0,8 s; cobertura total 100% (`config.py` 45/45, `cli.py` 29/29, `__main__.py` 2/2); `ruff check` limpo; `ruff format --check`: 16 arquivos já formatados |
| Todas as mutações mortas | 62/62 mortas |

- **Mutações (62/62 mortas, refeitas após a D-E0-7):** script `<rascunho>/mutar_m0_3.py`, saída completa em `mutar_m0_3.saida.txt` (mesma pasta); a versão anterior à D-E0-7 está em `mutar_m0_3_v1.py` e `mutar_m0_3_v1.saida.txt` (62/62 também). Cada mutação roda só os testes do módulo afetado (`tests/test_config.py` ou `tests/test_cli.py`), com `uv run --no-sync` e sem `.pyc`; restauração byte a byte e suíte verde depois. `config.py` (27): ausente, vazia, só espaços, relativa, igual à raiz, dentro, sem `normcase`, sem `resolve()` (home e raiz), prefixos `\\?\` e `\\?\UNC\`, irmão com mesmo prefixo, as 6 mensagens sem o nome da variável, criação de pasta, leitura de `ANTHROPIC_API_KEY`, exposição de outra variável, `os.environ` ignorado, `Config` mutável, descoberta da raiz, marcador, ancestral mais distante, raiz não encontrada sem erro. `cli.py`/`__main__.py` (31): `--version` (valor e remoção), `--help` (remoção no programa e nos subcomandos, e cada um dos quatro subcomandos ausente na lista), código 0 para cada subcomando com config válida, código de "não implementado", mensagem em `stdout`, sem nome do comando, sem "(E1–E4)", sem `load()`, código de config inválida (geral e por subcomando), mensagem do `ConfigError` em `stdout` ou ausente, sem subcomando (código 0, sem ajuda, ajuda em `stdout`, config avaliada antes), `argv` ignorado, UTF-8 de `stderr`, `__main__` sem `SystemExit`. `pyproject.toml`/README (4): `[project.scripts]` removido ou apontando para outro destino, `readme` removido, `README.md` ausente.
- **Suíte:** lint e formatação limpos; 74 passaram, 0 pulados, 0,8 s; cobertura total 100%. `uv sync --locked` e `uv lock --check` ok: `uv.lock` inalterado (o script e o `readme` não entram no lock). `uv run llm-memory --help` e `uv run python -m llm_memory --help`: código 0; `llm-memory check` sem `LLM_MEMORY_HOME`: código 1; com ela válida: código 2.

### Decisões de implementação e desvios

Todos são refinos `*M0.3:*` nas §5.1, §5.2, §5.3 e §5.4 do PRD, sem mudar regra decidida:

- **Raiz do repositório (§5.3):** primeiro ancestral de `config.py` com `pyproject.toml`; ausente = `ConfigError`. `repo_root` e `environ` injetáveis em `load()`. Numa instalação fora do clone, a raiz não é achada e a CLI sai com código 1 (erro explícito, sem fallback).
- **Prefixo `\\?\` (§5.3, risco da §10):** o `resolve()` do Windows o mantém (medido: `\\?\C:\...\dados` continua com o prefixo), o que deixaria passar uma pasta dentro do repositório; é removido antes de comparar. A comparação usa texto com `normcase`, porque a comparação de `Path` no Windows já ignora a caixa e esconderia a mutação da regra.
- **Valor da variável não é aparado:** só a checagem de vazio ignora espaços.
- **`--version` imprime só a versão; sem subcomando a ajuda vai para `stderr` (§5.4):** o PRD não diz o fluxo de saída da ajuda; código 2 indica erro de uso.
- **UTF-8 forçado em `stderr` (§5.4):** sem isso, com a saída redirecionada, o Python do Windows usa a página de código ANSI (medido: acentos saíam como bytes cp1252); regra do `CLAUDE.md`. Depois da D-E0-7, `stdout` só leva texto em inglês e deixou de ser reconfigurado; `stderr` continua porque leva o travessão de "E1–E4" e o caminho do usuário (pode ter acento). Coberto por `test_output_is_utf8_when_redirected` e `test_error_message_with_non_ascii_path_is_utf8_when_redirected`.
- **D-E0-7 (toda a saída da CLI em inglês):** ajuda padrão do `argparse` com descrições em inglês, `commands`/`COMMAND`, "`<command>`: not implemented (E1–E4)" e as seis mensagens do `ConfigError` em inglês, todas com `LLM_MEMORY_HOME`; os textos do `argparse` não foram traduzidos. README, PRDs e WORKLOG seguem em português. Anotado como `*M0.3 (D-E0-7):*` nas §5.3 e §5.4 do PRD.
- **Não feito (fora da M0.3):** `llm.py`, `mcp_server.py`, criação da pasta de dados (E1), leitura de `ANTHROPIC_API_KEY` (E2).

### Pendente

- Aprovação da M0.3.
- Próximo: M0.4 (Ensaio do zero e encerramento).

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
