# PRD E1 — Armazenamento

| Campo | Valor |
|---|---|
| Versão | 1.1 |
| Data | 13/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E1** (§13.1), requisitos RF-16 a RF-20 e RF-28 (§7.3, §7.5), RF-05 e RF-06 (só os campos e a criação do `head`), RNF-04, RNF-05, objetivo O4, riscos R4 e R5, decisões D5, D8, D10 |
| Pré-requisitos | E0 ([PRD-E0-fundacao.md](PRD-E0-fundacao.md)) concluída (tag `e0-fundacao`) |
| Branch | `e1/armazenamento`, criada a partir de `feat/memoria-llm` (tag `e1-armazenamento` no commit de merge) |
| Status | **E1 concluída** (13/12/2026): M1.8 aprovada pelo responsável, Definition of Done assinada, merge `0fd42a0` em `feat/memoria-llm` e tag `e1-armazenamento`. Antes: M1.8 aprovada e Definition of Done assinada (13/12/2026). |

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

Responder à pergunta da E1: **“Os dados sobrevivem a qualquer queda sem ficar inconsistentes?”**

A E0 deixou o pacote `llm_memory` com `storage/` vazio e a CLI `check` como esqueleto. Ao fim
deste PRD, a camada de armazenamento existe e é testada por injeção de falha:

```
llm-memory check        # lê LLM_MEMORY_HOME e lista problemas de integridade, sem alterar nada
```

1. **guardar** `events`, `memories` e `triggers` no SQLite, com `id`s estáveis e esquema versionado (RF-17, RF-18);
2. **gravar** cada `head` como `.md` em `heads/`, com nome de arquivo válido no Windows (RF-16, RNF-04);
3. **tirar** uma `memory` da `surface` (`superseded` ou `isolated`) em passos que uma queda não corrompe (RF-19, §12.2 do PRD mãe);
4. **recuperar** o estado depois de uma queda em qualquer passo (`recovery`, §12.3);
5. **verificar** a integridade sem alterar nada (`check`, RF-28);
6. **provar** o objetivo O4: queda injetada em cada passo, seguida de `recovery`, deixa `check` sem problemas.

A E1 **não** chama a API, não extrai `memory` de `event`s e não decide onde uma `memory` se encaixa.
Extração e `collision` são E2; `merge`, `rename` e os cinco resultados da `consolidation` são E3;
`list_heads` e o servidor MCP são E4.

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 12/12/2026 | Consequência para este PRD |
|---|---|---|
| Repositório | `feat/memoria-llm` em `c6c832e`; tag `e0-fundacao`; sem remoto (D23) | Sem push nem CI; evidência é saída de comando local |
| Código | `src/llm_memory/` com `config.py`, `cli.py`, `__main__.py` e os quatro subpacotes vazios; 74 testes, cobertura 100% | `storage/` nasce aqui; `check` na CLI passa de esqueleto a comando real |
| Configuração | `config.load()` devolve `Config(home)`; recusa pasta ausente, vazia, relativa e dentro do repositório; **não cria pasta** (D-E0-4) | A E1 cria `LLM_MEMORY_HOME` sob demanda, só nas operações que gravam |
| Dependências | Nenhuma de produção; `sqlite3` da biblioteca padrão (3.53.1, achado 10 da E0) | A E1 não adiciona dependência (RNF-01) |
| PRD mãe | §12.2 e §12.3 descrevem a saída da `surface` e a `recovery` em 3 passos | O protótipo da M1.1 mostra que a ordem do PRD mãe perde uma ligação (achado 17); D-E1-1. A criação de `head` e o `merge` também gravam em dois lugares sem registro (achados 20 e 21); D-E1-9 e D-E1-10 |

### 2.2 Medições sem custo (12/12/2026)

Leitura do PRD mãe e do código da E0; nenhuma instalação, nenhuma rede, nenhum custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **O exemplo de `head` do PRD mãe não traz `linked_by` nem `collides_with`** | §9.3 mostra `id`, `title`, `previous`, `events`, `consolidated`; RF-06 exige `collides_with` e RF-14 exige `linked_by` por ligação; a tabela `memories` tem `linked_by` | O `head` precisa dos dois campos opcionais para que a `memory` que desce ao SQLite leve o `linked_by`; formato em §5.6 (D-E1-5) |
| 2 | **`triggers.memory_id` aponta para `head`s, que não estão no SQLite** | §9.3: a tabela `triggers` “inclusive dos `head`s”; `memories` só tem `superseded` e `isolated` | Uma chave estrangeira para `memories` recusaria os `head`s; é preciso um alocador de `id`s que valha para os dois (D-E1-3) |
| 3 | **O `recovery` do PRD mãe varre todos os `head`s** | §12.3: “todo `.md` cujo `id` já esteja no SQLite é apagado” exige ler o `id` de cada `.md` a cada inicialização | Custo medido no achado 11; D-E1-1 propõe `recovery` guiado por registro |
| 4 | **RNF-05 (`list_heads` ≤ 1 s com 5.000 `head`s) é do PRD mãe sem dono de armazenamento** | O requisito está no §8, e a ferramenta é da E4 | A E1 decide a estrutura que permite cumpri-lo (achado 11, D-E1-6) |
| 5 | **`check` do PRD mãe lista só três problemas** | RF-28: ligações quebradas, `.md` duplicados no SQLite, `pending` sem `trigger` | O protótipo (achado 17) mostra um defeito que essa lista não vê; §5.9 amplia a lista |

### 2.3 Medições da M1.1 (12/12/2026)

Scripts descartáveis em `<rascunho>` (`medir_fs.py`, `medir_varredura.py`, `prototipo_12_2.py`, com as saídas `*.saida.txt`), fora do repositório; CPython 3.13.18, SQLite 3.53.1, Windows 11, NTFS, `LongPathsEnabled = 0`. Sem rede e sem custo. Só contagens, nomes de arquivo e tempos são registrados.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 6 | **Caracteres proibidos são recusados pelo sistema de arquivos** | `a:b.md` (`FileNotFoundError`), `a<b.md`, `a"b.md`, `a\|b.md`, `a?b.md`, `a*b.md`, `a\x01b.md` (`OSError`); `Ana lives in Santos..md` (título terminando em ponto) funciona | `title` precisa de normalização para virar nome (RNF-04); o ponto final do `title` não é problema porque o nome termina em `.md` (§5.5) |
| 7 | **Nomes reservados do Windows funcionam com `.md`** | `CON.md`, `con.md`, `NUL.md`, `COM1.md`, `LPT9.md`, `AUX.md`, `PRN.md` e `CON .md`: criados, listados e lidos de volta (`CON.md` devolveu o conteúdo gravado); `x .md` e `x. .md` também | Nenhuma regra para nomes reservados (RNF-04 não os cita); risco registrado na §10 |
| 8 | **Maiúsculas e minúsculas são o mesmo arquivo, e a segunda escrita sobrescreve em silêncio** | `A.md` e `a.md`: uma só entrada (`A.md`), conteúdo final “2” | Gravar `head` **novo** só com criação exclusiva (`open(..., "x")`), nunca com `write_text`; sem isso uma `collision` some sem aviso (RNF-04 “sem perder a `collision`”); D-E1-4 |
| 9 | **Unicode não é normalizado pelo NTFS** | `é.md` composto (NFC) e `e` + acento (NFD): 2 arquivos distintos | `title` entra normalizado em NFC antes de virar nome e antes de ser comparado (D-E1-4) |
| 10 | **Limite de caminho: 259 caracteres no total, mesmo com o nome curto** | Raiz de 72 caracteres: componente de 150 OK; de 200 em diante `FileNotFoundError` (caminho de 272); caminho total de 259 OK e de 260 falha; com o prefixo `\\?\` os de 260 e 264 funcionam | `LongPathsEnabled = 0` (achado 6 da E0) vale. O limite é do caminho inteiro, não do nome; D-E1-4 limita o nome a 100 unidades UTF-16 e `LLM_MEMORY_HOME` a 120 caracteres |
| 11 | **Varredura de 5.000 `head`s lê 1,3 a 1,9 s depois de aquecida, e 73 a 92 s na primeira leitura após escrever** | Cada rodada abrindo, lendo e extraindo o `title` (sequencial): 1,34 a 1,83 s; só abrir e ler bytes: 1,91 a 2,39 s; 4 threads: 1,77 a 1,93 s; 8 threads: 1,37 a 1,47 s; 16 threads: 1,54 a 1,67 s; só listar nomes: 0,022 s; só `os.stat`: 0,17 s; primeira leitura depois de escrever os 5.000 arquivos (10 s para escrevê-los): 92 s e 73 s nas duas execuções (provável varredura do antivírus, não verificada) | O custo é da abertura de cada arquivo (≈ 0,3 ms), não da análise; *threads* não ajudam. **Varrer por chamada não cumpre RNF-05** (1 s) e a primeira varredura pode ser muito pior. D-E1-6: índice de `head`s **em memória**, montado uma vez por processo; o `recovery` não varre (D-E1-1) |
| 12 | **`os.replace` troca o arquivo de forma atômica, mas falha com o arquivo aberto** | Sobre arquivo existente: conteúdo novo, temporário sumiu. Com um leitor aberto (`open` padrão): `PermissionError` `winerror` 5 no `replace` e 32 no `unlink` | Todo *handle* é fechado antes de trocar ou apagar (`with`); sem nova tentativa em D-E1-7: o erro sobe e o `recovery` retoma |
| 13 | **`fsync` de arquivo custa 2,1 ms; `fsync` de diretório não existe no Windows** | 200 gravações com `fsync`: 2,09 ms cada; `os.open` de diretório + `fsync`: `PermissionError` (errno 13) | A durabilidade de um `.md` vem de `flush` + `fsync` do arquivo temporário antes do `os.replace`; a do nome no diretório não é garantida em queda de energia (risco na §10) |
| 14 | **Custo de uma transação SQLite** | 300 transações de 1 `INSERT`: `journal_mode=DELETE` + `synchronous=FULL`: 7,41 ms; `WAL` + `FULL`: 0,83 ms; `WAL` + `NORMAL`: 0,10 ms. `WAL` cria `-wal` e `-shm` | 7 ms por transação é desprezível frente à API (E2); D-E1-2 escolhe `DELETE` + `FULL`: arquivo único, durável em cada `COMMIT` |
| 15 | **`PRAGMA foreign_keys` vem desligado; `AUTOINCREMENT`, `STRICT` e chaves estrangeiras funcionam como o esquema precisa** | `foreign_keys` = 0 por padrão; apagado o maior `id`, o próximo continua maior (`AUTOINCREMENT` não reaproveita); `INSERT` de `id` não alocado: `FOREIGN KEY constraint failed`; texto em coluna `INTEGER STRICT`: `IntegrityError`; `sqlite3.threadsafety` = 3 | Ligar `foreign_keys` em toda conexão (teste); alocador de `id`s com `AUTOINCREMENT` (D-E1-3); tabelas `STRICT` |
| 16 | **Diário quente e `mode=ro`** | Após `os._exit` no meio de uma transação: ficam `hot.db` e `hot.db-journal`. Leitura com `mode=ro`: `OperationalError: attempt to write a readonly database`. Abertura normal: lê e apaga o diário (`hot.db` sozinho no fim) | `check` não pode abrir um banco com diário quente sem alterá-lo: ele **detecta o arquivo `-journal` antes de abrir** e o reporta como problema (§5.9) |
| 17 | **A ordem do PRD mãe perde a ligação `previous` se a queda vem depois do passo 1** | Protótipo `prototipo_12_2.py`, cenário “`head` H superado pela `pending` N”. Ordem do PRD mãe (insere H e confirma; grava N.md; apaga H.md) com o `recovery` do PRD mãe: queda depois do passo 1 → H em `memories`, `H.md` apagado pelo `recovery`, **N.md sem `previous`**; estado final incorreto; `check` do PRD mãe (3 itens) **não vê**. Queda depois do passo 2 e execução sem queda: corretas. Variante com registro de intenção no SQLite (H e a linha de `pending_exits` na mesma transação; passos 2, 3 e fechamento do registro): estado final correto em **todos** os 4 pontos de queda | A ordem do PRD mãe não cumpre O4; D-E1-1 propõe o registro de intenção e `recovery` guiado por ele |

### 2.4 Revisão do rascunho (12/12/2026)

Releitura do PRD v0.1 contra o PRD mãe (§9.3, §10.2, §12) e um script descartável em `<rascunho>` (`medir_link.py`, saídas `medir_link.312.saida.txt` e `medir_link.313.saida.txt`). Sem rede e sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 18 | **`os.link` publica sem sobrescrever, inclusive com outra caixa** | Com `A.md` existente, `os.link("a.md.tmp", "a.md")`: `FileExistsError` (`winerror` 183); `A.md` intacto (conteúdo “1”). Gravar `.tmp` + `flush` + `fsync` + `os.link` + `unlink` do `.tmp`: 1,33 ms (3.12) e 2,91 ms (3.13) por arquivo, 200 arquivos | A nota de implementação da §5.7 deixa de ser condicional: `create_head` publica por `os.link` (D-E1-4); a queda só deixa `.md.tmp`, nunca um `.md` parcial |
| 19 | **Python 3.12 do `uv` traz o mesmo SQLite** | 3.12.16 e 3.13.18: SQLite 3.53.1; `STRICT` e `json_valid`/`json_type` funcionam nas duas | A M1.7.4 (suíte em 3.12) não tem risco de versão do SQLite |
| 20 | **A criação de um `head` grava em dois lugares sem registro de intenção** | RF-03 e §9.3: o `trigger` de um `pending` fica em `triggers` (“inclusive dos `head`s”); o `.md` fica em `heads/`. Leitura da §5.4 v0.1: aloca o `id`, depois `add_trigger` e `create_head` em chamadas separadas. Queda entre as duas: `trigger` sem `head` (`orphan_trigger`) ou `head` sem `trigger` (`head_without_trigger`) | Nenhum `recover()` conserta: `triggers` não aceita `DELETE` (RF-20) e o `recovery` não sabe que `.md` faltou. O4 só cobre a §12.2, mas a pergunta da E1 é “qualquer queda”; D-E1-9 |
| 21 | **O `merge` deixa um `trigger` órfão para sempre** | §10.2: no `merge`, o `event` da `memory` nova N “passa a ser de H” e “o `.md` novo é apagado”. O `trigger` (`event`, N) já está no SQLite e é imutável; N não fica nem em `heads/` nem em `memories` | Depois de todo `merge`, o `check` da §5.9 v0.1 acusaria `orphan_trigger` sem conserto, e `open_event` (RF-24) acharia uma `sibling` sem `title`. É o mesmo padrão da §12.2 (SQLite + dois `.md`); D-E1-10 |
| 22 | **O `rename` (`title coincidence`) troca o nome do arquivo** | §12.1 e RF-12: o `head` muda de `title`; o nome do arquivo acompanha o `title` (RF-16). Criar o nome novo e apagar o antigo são dois passos | Queda entre eles deixa dois `.md` com o mesmo `id` (`head_duplicate_id`). Fica com a E3, que acrescenta o próprio registro de intenção sobre o mecanismo da E1 (§10) |

### 2.5 Medições da M1.7 (13/12/2026)

Ensaio de falha e 5.000 `head`s (`tests/storage/test_ensaio_falha.py`, `tests/storage/test_ensaio_5000_heads.py`) e scripts descartáveis no `<rascunho>` (`probe_m1_7.py`, `probe_real2.py`, `probe_real3.py`, `exp_hot.py`, `exp_fix.py`); CPython 3.13.18, SQLite 3.53.1, Windows 11, NTFS. Sem rede e sem custo.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 23 | **A queda real em `before_commit` deixa um `memory.db-journal` que o SQLite não trata como quente, e a reabertura não o apaga** | Subprocesso com `os._exit(1)` no `hook` `before_commit` (as quatro operações): `memory.db-journal` de 12.824 bytes com os 8 primeiros bytes zero (o SQLite só grava o cabeçalho ao sincronizar o diário, antes do `COMMIT`); `memory.db` de 40.960 bytes intacto, `memories` vazia, `user_version` 1. `check`: só `hot_journal`, sem abrir o banco (hash, `mtime` e lista de arquivos iguais). **Depois de `Store.open` (e do `recover()`): o diário continua lá e o `check` continua dando `hot_journal`.** A primeira transação de escrita (`add_event`) o apaga e o `check` fica limpo. Com um diário de verdade quente (cabeçalho gravado: transação grande com cache de 5 páginas, ou `COMMIT` interrompido), a reabertura o desfaz e o apaga, como no achado 16 (medido: 1 linha antes, o banco volta ao que era) | O critério da M1.7 (“`check` depois do `recover()` **sem nenhum problema**”) e a frase da §5.9 do PRD (“a reabertura faz o SQLite desfazer a transação”) **não valem** para a queda real em `before_commit`; o banco está íntegro (a operação não aconteceu) e nada se perde. **Proposta** (decisão do responsável, a abrir como decisão nova): (A) `Database.open(write=True)` termina com uma escrita mínima (`PRAGMA user_version = 1` dentro de `BEGIN IMMEDIATE … COMMIT`, medido em `exp_fix.py`: o diário some e o `check` fica limpo; custo de uma transação, ≈ 7 ms, achado 14), com teste e mutação na `db.py`; os 4 `xfail` estritos passam a passar e o marcador sai; ou (B) manter o comportamento, documentar no README que `hot_journal` depois dessa queda some na primeira gravação, e reduzir o critério neste ponto a “`check` acusa só `hot_journal`” *D-E1-14 (13/12/2026):* corrigido; `Database.open(write=True)` termina com a transação mínima (`BEGIN IMMEDIATE`, `PRAGMA user_version = 1`, `COMMIT`, pelo `transaction()` existente, depois de conferir o esquema) e o SQLite apaga o diário (proposta A; ≈ 7 ms por abertura; a abertura para ler não muda). Teste de regressão `test_open_for_write_discards_a_journal_with_a_zeroed_header_and_keeps_the_database` em `tests/storage/test_db.py` (diário de 4.612 bytes com os 512 primeiros zerados, montado sem subprocesso: some, e o banco segue igual em esquema, `user_version` e linhas), mais `test_open_for_read_does_not_discard_a_journal_with_a_zeroed_header`, `test_new_database_ends_the_opening_with_user_version_1_and_no_journal` e `test_schema_creation_sets_user_version_in_its_own_transaction`; os 4 `test_after_the_crash_in_before_commit_the_reopening_leaves_check_without_problems[<operação>]` perderam o `xfail` e passam (e agora conferem que o diário sumiu); o teste da “próxima gravação”, que exigia o diário ainda presente depois da reabertura, foi removido. Mutações (`mutar_d_e1_14.py`): sem a transação mínima, a transação vazia, a transação também na abertura para ler e a transação antes de conferir o esquema, 4/4 mortas; as 116 de `db.py` (M1.2) reexecutadas, 116/116 mortas |
| 24 | **Com 5.000 `head`s o `check` leva 27,6 s logo depois de escrever e 1,3 a 1,6 s aquecido; `recover()` guiado leva 9 a 13 ms** | `test_check_and_recover_with_5000_heads_end_without_problems_and_the_times_are_recorded[check\|recover_full_scan]` (`pytest -m slow -s`, 2 execuções): escrever os 5.000 `.md` e o banco 3,7 e 3,9 s; `check` logo depois de escrever 27,593 s; `recover(full_scan=True)` logo depois de escrever 21,305 s; `check` aquecido 1,420 e 1,491 s (e 1,519 s); `recover(full_scan=True)` aquecido 1,150, 1,251 e 1,436 s; `recover()` guiado (sem varredura) 0,009 s nas duas; `check` depois de uma queda de `superseded` 1,322 e 1,590 s; com um `.md` velho reaparecido: `recover()` guiado 0,010 e 0,013 s (não o vê) e `recover(full_scan=True)` 1,236 e 1,323 s (o apaga) | Só registrados, não assertados (achado 11). Confirma o achado 11: o custo é a abertura dos 5.000 arquivos, e a primeira leitura depois de escrever é a lenta (21 a 28 s aqui, contra 73 a 92 s na M1.1); o `recover()` guiado não sofre com isso, como a D-E1-1 previu |
| 25 | **Custo do ensaio com queda real** | Cada caso de queda real (processo que cai, `llm-memory check`, reabertura em outro processo, `llm-memory check`): 0,6 a 0,83 s; a suíte rápida passou de 26 s (977 testes) para 52 s (1.060 testes, mais 4 `xfail`) | Abaixo de 1 s por caso: os testes ficam na suíte rápida (sem `slow`); os 2 de 5.000 `head`s (≈ 85 s) são `slow` |

## 3. Escopo

*M1.8 (D-E1-16 a D-E1-19):* o escopo passa a ser o da §5.0. Saem de “Dentro”: nome de arquivo, formato do `.md`, criação exclusiva, escrita atômica, varredura, índice em memória, `recovery` e os registros de intenção. `collides_with` e o `rename` saem também da E3 (D-E1-17). O restante desta seção fica como registro da v1.0.

**Dentro**
- `storage/`: `layout`, `db`, `filenames`, `head_format`, `heads`, `surface`, `recovery`, `check`.
- Esquema SQLite v1 (`events`, `memory_ids`, `memories`, `triggers`, `pending_creates`, `pending_exits`), `id`s, imutabilidade imposta pelo banco (RF-20).
- Nome de arquivo a partir do `title`, formato do `head` `.md`, criação exclusiva com registro de intenção (D-E1-9), escrita atômica, remoção, varredura e índice em memória.
- Saída da `surface` (`superseded`, `isolated` e `merged`, D-E1-10) e `recovery`, com ponto de injeção de falha em cada passo.
- `check` (biblioteca e comando da CLI), `LLM_MEMORY_HOME` com limite de comprimento, README.
- Testes por regra, mutação, injeção de falha em cada passo e com queda real de processo (M1.7).

**Fora**
- Extração, `trigger`s a partir do texto, decisão de `collision`, cliente LLM (E2).
- `merge`, `rename` (`title coincidence`), `pending` → `consolidated`, `branch`, `late event` como decisão, registro das decisões da `consolidation` (E3). A E1 entrega os primitivos que eles vão usar (§5.7, §5.8; o `merge` como gravação, D-E1-10); a consistência de cada sequência composta é testada na etapa que a compõe. O `rename` e o registro de intenção dele são da E3 (achado 22).
- `list_heads`, `open_memory`, `open_event`, servidor MCP e cache em memória exposto ao agente (E4). A E1 entrega só o índice interno (D-E1-6).
- Comando `recover` na CLI (D-E1-8) e trava contra dois processos ao mesmo tempo (RNF-01, D15; §10).
- Qualquer chamada à API e dependência nova.

## 4. Princípios

1. **O SQLite é a verdade; o `.md` é a superfície.** O corpo do `head` é cópia dos `trigger`s e pode ser regerado a partir do SQLite; o `check` compara os dois.
2. **Intenção gravada antes do efeito.** Toda operação com mais de um arquivo ou banco registra, na mesma transação que a confirma, o que falta fazer; o `recovery` só termina o que está registrado.
3. **Todo passo é refazível.** O `recovery` repetido, ou executado depois de uma queda no meio dele, chega ao mesmo estado.
4. **Nada se sobrescreve em silêncio.** Arquivo novo só por criação exclusiva; `events`, `memories` e `triggers` nunca mudam (o banco recusa `UPDATE` e `DELETE`).
5. **Erro sobe; nada se esconde.** Sem nova tentativa e sem valor padrão que disfarce arquivo ausente ou malformado; `StorageError` com o caminho e a regra violada.
6. **Teste com falha de verdade.** Cada passo da saída da `surface` recebe uma falha injetada; a E1 não fecha sem isso (O4).

## 5. Especificação técnica

### 5.0 Especificação vigente desde a M1.8 (D-E1-16 a D-E1-19)

As §5.1 a §5.10 ficam como registro da M1.2 à M1.7; onde divergem desta seção, vale esta seção.
Ficam obsoletas a §5.5 (nomes de arquivo), a §5.6 (formato do `.md`), a §5.7 (operações em
`heads/`), o `recovery` da §5.8 e os `code`s da §5.9 que olham `heads/` ou os registros de intenção.

**Módulos.** `storage/`: `errors.py`, `layout.py` (só `home` e `db_path`), `db.py` (conexão,
esquema, transações, operações e consultas), `surface.py` (`exit_surface`), `store.py` (fachada) e
`check.py`. Saem `filenames.py`, `head_format.py`, `heads.py` e `recovery.py`.

**Esquema v1 redefinido** (a E1 não tem dado real; uma pasta de teste antiga deve ser apagada):
`events`, `memory_ids`, `triggers` e os gatilhos de imutabilidade como na §5.3; `memories` como na
§5.3, com `linked_by IN ('ingestion', 'periodic')` (D-E1-19); sem `pending_creates` nem
`pending_exits`; tabela nova:

```sql
CREATE TABLE heads (
  id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  previous_id INTEGER REFERENCES memories(id),
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'periodic')),
  consolidated INTEGER NOT NULL CHECK (consolidated IN (0, 1)),
  CHECK ((previous_id IS NULL) = (linked_by IS NULL))
) STRICT;
CREATE INDEX heads_title ON heads(title);   -- collision = mesmo title, não único (D-E1-17)
```

`heads` aceita `UPDATE` e `DELETE` (§12.1 do PRD mãe: o `head` muda ao ser consolidado e ao
receber um `event` por `merge`). Pragmas, `user_version`, `transaction()` e a transação mínima da
abertura para gravar (D-E1-14) continuam como na §5.3.

**Operações** (cada uma numa transação `BEGIN IMMEDIATE … COMMIT`, com `hook("before_commit")`
antes do `COMMIT`; em produção `hook` é `None`):

| Operação | Regra |
|---|---|
| `add_event(text, occurred_at, source, received_at) -> int` | como na §5.4 |
| `create_head(title, *, triggers, hook=None) -> int` | recusa, antes da transação, lista vazia (D-E1-12) e `title` inválido (`normalize_title`: NFC, não vazio, sem caractere de controle nem quebra de linha); aloca o `id` em `memory_ids`, insere a linha de `heads` (`consolidated = 0`, sem `previous`) e os `trigger`s |
| `exit_surface(leaving, *, kind, successor=None, linked_by=None, hook=None)` | dentro da transação: o passo 0 da §5.8 (as mesmas recusas da *M1.5*, lendo `heads` em vez do `.md`); depois insere `leaving` em `memories` (`previous_id` e `linked_by` dele em `superseded` e `isolated`; `merged_into` e o `linked_by` informado em `merged`), em `merged` copia os `trigger`s de `leaving` para o sucessor, em `superseded` atualiza o sucessor (`previous_id = leaving`, `linked_by`, `consolidated = 1`) e apaga a linha de `leaving` em `heads` |
| Consultas | `get_head(id)`, `heads_list() -> [(id, title)]` (base do `list_heads` da E4, RNF-05), `ids_for_title(title)` (NFC; a caixa conta), `triggers_of`, `get_memory`, `get_event` |

`Store.open(layout)` abre para gravar e não roda nenhum `recovery`: uma queda antes do `COMMIT`
deixa o estado anterior, e depois dele o estado novo (O4 garantido pelo SQLite).

**`check`** (§5.9, somente leitura, `mode=ro`, `hot_journal` antes de abrir), 8 `code`s:
`hot_journal`, `sqlite_integrity` (inclui `foreign_key_check`), `unknown_schema_version`,
`head_in_depths` (`id` em `heads` e em `memories`), `lost_chain`, `broken_merge`,
`head_without_trigger`, `orphan_trigger` (`triggers.memory_id` que não está em `heads` nem em
`memories`). Saem `head_malformed`, `leftover_temp_file`, `head_duplicate_id`,
`head_events_mismatch`, `collides_with_missing`, `pending_create`, `pending_exit`,
`broken_previous` e `previous_cycle` (a chave estrangeira e a imutabilidade os impedem; uma
violação aparece em `sqlite_integrity`). A CLI (§5.10) não muda de contrato: códigos 0, 3 e 1.

**Configuração.** Sai o limite de 120 caracteres de `LLM_MEMORY_HOME` (D-E1-19); as demais regras
da E0 continuam.

*M1.8:* refinos que a §5.0 não cobre e que não mudam regra (implementados assim):
- `normalize_title` (em `db.py`) recusa também o substituto isolado (categoria `Cs`: não tem forma em
  UTF-8 e o SQLite não o grava); a mensagem não repete o `title`. O limite de 300 caracteres da M1.3
  não foi levado, porque existia por causa do nome de arquivo (ver a questão no WORKLOG).
- `exit_surface` roda o passo 0 **dentro** da transação (`BEGIN IMMEDIATE` já tomou a trava de
  escrita, então nada muda entre a conferência e a gravação); uma recusa é `StorageError` e o
  `ROLLBACK` não deixa nada. As recusas são as de `_check_preconditions` da M1.5 lendo `heads`
  (`leaving` ou sucessor fora de `heads` ou já em `memories`, `linked_by` fora de
  `ingestion`/`periodic`, e as demais), cada uma com o caminho do banco na mensagem.
- `check` com `hot_journal` relata só ele (o banco não é aberto e o estado é indefinido); com
  `unknown_schema_version` só ele também; um banco ilegível é `sqlite_integrity`. `broken_merge` com
  destino inexistente é uma linha por `memory` fundida, não uma por `trigger`.
- `Layout.create()` cria só `home`. `Store` ganha `get_head`, `heads_list`, `ids_for_title`,
  `triggers_of` e `get_memory` (fachada fina sobre `Database`); saem `recover`, `recovery_report`,
  `read_head`, `scan_heads`, `replace_head`, `delete_head` e `index`. `storage/__init__.py` exporta
  `HeadRow` no lugar de `Head`, `HeadStore` e afins.

**Testes** (D-E1-18): a matriz de quedas fica só em `tests/storage/test_ensaio_falha.py`; a queda
real de processo é `slow`; a meta de cobertura é a do `pyproject.toml` (90%); mutação só para as
regras de integridade (gatilhos, `CHECK` de `heads`, transação única de `exit_surface`, recusa de
lista vazia, D-E1-14).

### 5.1 Estrutura de código

```text
src/llm_memory/storage/
├── __init__.py        API pública: Store, Head, Problem, StorageError, RecoveryReport
├── layout.py          caminhos (home/memory.db, home/heads/); criação sob demanda
├── db.py              conexão, pragmas, esquema (user_version); consultas das cinco tabelas
├── filenames.py       title → nome de arquivo (RNF-04)
├── head_format.py     Head; render e parse estrito do .md
├── heads.py           ler, criar (exclusivo), substituir (atômico), apagar, varrer; HeadIndex
├── surface.py         exit_surface (§12.2, com registro de intenção)
├── recovery.py        recover()
└── check.py           check() → lista de Problem
tests/storage/         um arquivo de teste por módulo
```

Nomes são indicativos; o critério é que cada responsabilidade tenha módulo e testes próprios. *M1.2:* `StorageError` fica em `storage/errors.py` (reexportada por `storage/__init__.py`), para `db`, `layout` e os módulos seguintes importarem sem ciclo; as operações de banco vivem na classe `Database` de `db.py` (consultas e escritas das cinco tabelas), e a fachada `Store` só nasce na M1.4, quando há `head`s para passar pela ponte com `db`. *M1.4:* `Store` nasce em `storage/store.py` (abre só para gravar: `Store.open(layout)`; o `check` lê por conta própria) e delega a `HeadStore`, de `storage/heads.py`, que fala com `Database` e com `heads/`; `surface.py` e `recovery.py` (M1.5) entram na `Store` sem ciclo de importação (`store` importa `heads`, `heads` importa `db`, nunca o contrário). *M1.5:* `surface.py` expõe `exit_surface(db, heads, leaving, *, kind, successor, linked_by, hook)` e os dois helpers do passo 2 que o `recovery` reaproveita (`step_2_done`, `apply_step_2`); `recovery.py` expõe `recover(db, heads, *, full_scan, hook)` e `RecoveryReport`; são funções sobre `Database` e `HeadStore`, e a `Store` as expõe como `Store.exit_surface` e `Store.recover`. `Store.open` roda `recover()` (sem `full_scan`) antes de devolver a `Store` e guarda o relatório em `Store.recovery_report`. *M1.6:* `storage/check.py` expõe `check(home) -> list[Problem]`, `Problem(code, detail)` (imutável; `Problem` é reexportado por `storage/__init__.py`, e a função `check` não, porque o nome esconderia o módulo) e `CODES` (os 17 `code`s na ordem da §5.9). O `check` **não** usa `Store` nem `Database` (`Store.open` cria pastas e roda o `recover`; `Database.open` levanta `StorageError` em versão desconhecida, que o `check` precisa reportar): abre `memory.db` por conexão própria, `mode=ro`, e reaproveita só `parse_bytes`, `render_body`, `matches_title` e `TEMP_SUFFIX`; `db.py`, `heads.py`, `filenames.py` e `head_format.py` não foram alterados.
`Store` é a fachada: abre o banco, expõe os primitivos e passa a ponte entre `db` e `heads`.

### 5.2 Configuração e layout — RNF-01, RNF-03, RNF-04

- `LLM_MEMORY_HOME` ganha uma regra nova, recusada por `config.load()` com mensagem em inglês que nomeia a variável: **no máximo 120 caracteres** depois de `resolve()` (achado 10; D-E1-4). Valor maior é erro de configuração (código 1 na CLI), não truncamento.
- *M1.2:* o limite conta os caracteres do texto do caminho resolvido **sem** o prefixo `\\?\` (o mesmo texto de `_comparable`, sem a caixa), e a regra roda depois das duas regras do repositório (raiz e dentro), para que uma pasta longa dentro do repositório continue recusada pelo motivo mais útil. Mensagem: `LLM_MEMORY_HOME must have at most 120 characters after resolving, but has <n>: <caminho>`. `len()` do Python conta pontos de código, não unidades UTF-16 (um caractere fora do plano básico, como um *emoji*, pesa 1 aqui e 2 no Windows): mantido em pontos de código por D-E1-11.
- Layout: `LLM_MEMORY_HOME/memory.db` e `LLM_MEMORY_HOME/heads/`. A pasta e `heads/` são criadas **sob demanda**, só quando um comando abre o armazenamento para gravar (D-E0-4); `check` nunca cria nada. *M1.2:* `Layout(home)` só guarda caminhos (`db_path`, `heads_dir`); `Layout.create()` cria `home` e `heads/` e é chamado só por `Database.open(..., write=True)`; `Database.open(..., write=False)` não cria nada e recusa banco ausente com `StorageError`.
- Nenhuma variável nova; `ANTHROPIC_API_KEY` continua não lida.

### 5.3 SQLite (`storage.db`) — RF-17, RF-18, RF-20; D-E1-2

Conexão: `sqlite3.connect(path, isolation_level=None)` (transações explícitas), `PRAGMA foreign_keys=ON`, `PRAGMA journal_mode=DELETE`, `PRAGMA synchronous=FULL` em **toda** conexão; escritas dentro de `BEGIN IMMEDIATE ... COMMIT`. O esquema vive em `PRAGMA user_version = 1`; versão desconhecida (maior ou menor sem migração) é `StorageError`, nunca migração silenciosa. *M1.2:* depois de aplicar os três `PRAGMA`s, a conexão **confere** cada valor (`foreign_keys` = 1, `synchronous` = 2, `journal_mode` = `delete`) e recusa com `StorageError` o que não pegou; banco novo (versão 0, sem nenhuma tabela, aberto para gravar) recebe o esquema numa transação, inclusive um `memory.db` de zero byte; versão 0 **com** tabelas é `StorageError`, e a leitura (`mode=ro`, URI por `Path.as_uri()`) nunca inicializa. Os oito gatilhos se chamam `<tabela>_no_update` e `<tabela>_no_delete` (`events`, `memories`, `triggers`) e `pending_creates_no_update` e `pending_exits_no_update`; a mensagem de cada `RAISE(ABORT, ...)` diz a tabela e o comando recusado. Erro do SQLite que sobe de uma operação vira `StorageError` com o caminho do banco e a mensagem do SQLite (que cita restrição e coluna, nunca valores).

```sql
CREATE TABLE events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  text TEXT NOT NULL,
  occurred_at TEXT,            -- ISO 8601; metadado (D10); formato final na E2
  source TEXT,
  received_at TEXT NOT NULL    -- ISO 8601 UTC; metadado (D10)
) STRICT;

CREATE TABLE memory_ids (id INTEGER PRIMARY KEY AUTOINCREMENT) STRICT;   -- D-E1-3

CREATE TABLE memories (          -- só o que saiu da surface (superseded, isolated, merged)
  id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  previous_id INTEGER REFERENCES memories(id),
  isolated INTEGER NOT NULL CHECK (isolated IN (0, 1)),
  merged_into INTEGER REFERENCES memory_ids(id),             -- D-E1-10
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'read', 'periodic')),
  CHECK ((previous_id IS NULL AND merged_into IS NULL) = (linked_by IS NULL)),
  CHECK (isolated = 0 OR previous_id IS NULL),
  CHECK (merged_into IS NULL OR (previous_id IS NULL AND isolated = 0))
) STRICT;
CREATE INDEX memories_previous ON memories(previous_id);

CREATE TABLE triggers (          -- inclusive dos heads (achado 2)
  event_id INTEGER NOT NULL REFERENCES events(id),
  memory_id INTEGER NOT NULL REFERENCES memory_ids(id),
  excerpts TEXT NOT NULL CHECK (json_valid(excerpts) AND json_type(excerpts) = 'array'),
  PRIMARY KEY (event_id, memory_id)
) STRICT;

CREATE TABLE pending_creates (   -- registro de intenção da criação (D-E1-9)
  memory_id INTEGER PRIMARY KEY REFERENCES memory_ids(id),
  title TEXT NOT NULL,
  collides_with INTEGER REFERENCES memory_ids(id)
) STRICT;

CREATE TABLE pending_exits (     -- registro de intenção da saída (D-E1-1, D-E1-10)
  memory_id INTEGER PRIMARY KEY REFERENCES memories(id),
  kind TEXT NOT NULL CHECK (kind IN ('superseded', 'isolated', 'merged')),
  leaving_file TEXT NOT NULL,      -- nome do .md que sai (o recovery não varre)
  successor_id INTEGER REFERENCES memory_ids(id),
  successor_file TEXT,             -- nome do .md do sucessor
  linked_by TEXT CHECK (linked_by IN ('ingestion', 'read', 'periodic')),
  CHECK ((kind = 'isolated') = (successor_id IS NULL)),
  CHECK ((successor_id IS NULL) = (successor_file IS NULL))
) STRICT;
```

Imutabilidade (§12.1, RF-20): `BEFORE UPDATE` e `BEFORE DELETE` em `events`, `memories` e `triggers` com `RAISE(ABORT, ...)`; `pending_creates` e `pending_exits` só aceitam `INSERT` e `DELETE`. `INSERT` em `triggers` só acontece dentro da transação de `create_head` (D-E1-9) ou do passo 1 de `exit_surface` com `merged` (D-E1-10); não há `add_trigger` público.

### 5.4 `id`s — RF-18; D-E1-3

- `events.id`: `AUTOINCREMENT`.
- Todo `id` de `memory` nasce em `memory_ids` (`INSERT INTO memory_ids DEFAULT VALUES`), **na mesma transação** que grava os `trigger`s dele e a linha de `pending_creates` (D-E1-9), e **antes** de existir o `.md`; é o mesmo `id` no `head` `.md` e, depois, em `memories`. O `AUTOINCREMENT` nunca reaproveita `id` confirmado (achado 15); uma transação desfeita não deixa nada que aponte para o `id`.
- `Store.add_event(...) -> int`; `Store.create_head(title, *, triggers, collides_with=None) -> int` (§5.7, D-E1-9). *M1.2:* os nomes das operações de banco são `Database.add_event`, `Database.create_memory_record(title, triggers, collides_with=None, hook=None)` (passo 1 de `create_head`; `triggers` é uma lista de `Trigger(event_id, excerpts)`; `excerpts` vira JSON com `ensure_ascii=False`) e `Database.record_exit(memory_id, *, kind, title, leaving_file, previous_id, memory_linked_by, successor_id, successor_file, linked_by, hook)` (passo 1 da §5.8: deriva `isolated` e `merged_into` de `kind` e, em `merged`, copia os `trigger`s de `leaving` para o sucessor, tudo na mesma transação); `hook("before_commit")` roda dentro da transação, antes do `COMMIT`. Apagam a intenção `delete_pending_create` e `delete_pending_exit` (linha ausente é `StorageError`). A alocação é interna (um `INSERT INTO memory_ids` dentro de `create_memory_record`, sem método próprio), sem chamada pública separada (*v0.2:* a v0.1 alocava em transação própria e tinha `add_trigger` público; achado 20).

### 5.5 Nomes de arquivo (`storage.filenames`) — RF-16, RNF-04; D-E1-4

`stem(title)`:
1. normaliza o `title` em NFC (achado 9); recusa `title` vazio ou só com espaços, com quebra de linha ou caractere de controle, ou acima de 300 caracteres (`StorageError`);
2. substitui cada caractere de `<>:"/\|?*` e de controle por `_` (achado 6);
2a. *D-E1-13:* passa tudo para minúsculas (`str.lower()`) e troca cada espaço (categoria Unicode `Zs`) por `-`; o sufixo ` (<id>)` mantém o espaço, e por isso nunca coincide com um `stem`;
3. corta em **100 unidades UTF-16** (a contagem do Windows), sem partir um par substituto (achado 10);
4. o nome é `<stem>.md`; nomes reservados do Windows **não** têm tratamento (achado 7).

*M1.3:* `storage/filenames.py` expõe `normalize_title(title)` (passo 1: devolve o `title` em NFC ou recusa), `replace_forbidden`, `utf16_length`, `cut_utf16`, `stem`, `file_name` (`<stem>.md`), `file_name_with_id` (`<stem> (<id>).md`) e `matches_title(name, title, id)`, que diz se `name` é um dos dois nomes do `title` (para o `check`, `head_malformed`, e para o `recovery`): comparação exata, com a caixa, porque o Windows guarda o nome como foi criado; `title` ou `id` inválido é `StorageError`, não `False`. Onde o PRD é omisso, escolhido o mais estrito: (a) o limite de 300 conta pontos de código depois da NFC; (b) quebra de linha inclui as de `str.splitlines()` (`\n`, `\r`, `\x0b`, `\x0c`, `\x1c` a `\x1e`, `\x85`, U+2028 e U+2029); (c) o substituto isolado (categoria `Cs`) é recusado, porque não tem forma em UTF-8 e quebraria a gravação do `.md`; (d) as mensagens de erro nunca repetem o `title`; (e) o `stem` não apara `-` nem ponto do fim, nem o de um corte que termina em `-` (`x-.md` e `x..md` funcionam, achados 6 e 7); (f) com D-E1-13, a ordem implementada é NFC, recusas, troca de proibidos e controles por `_`, `lower()`, `Zs` por `-` e corte (o `lower()` pode mudar o comprimento, como em `İ`, por isso o corte vem depois).

*M1.3 (substituído por D-E1-13 em 13/12/2026):* o `stem` preservava a caixa. O critério “dois `title` que só diferem na caixa dão o mesmo `stem`” vale como “dão nomes que o Windows trata como o mesmo arquivo” (achado 8): `stem("Ana") != stem("ana")`, `casefold()` igual e, no Windows, o segundo `open(..., "xb")` falha com `FileExistsError`; quem resolve é a criação exclusiva com sufixo ` (<id>)` (M1.4). Dois `title` que só diferem em caracteres trocados por `_` ou depois do corte dão o mesmo `stem` e caem no mesmo caminho.

`Store.create_head(...)` publica com **criação exclusiva** por `os.link` (achados 8 e 18). Se `<stem>.md` já existir (inclusive com outra caixa, ou porque o `stem` truncado coincidiu), o nome passa a `<stem> (<id>).md`; o `id` é único, então a segunda tentativa só falha por erro de verdade (`StorageError`). O **`title` verdadeiro está no frontmatter**; o nome é só um rótulo. O nome nunca é usado para decidir `collision`: quem decide é o `title` exato (NFC) lido do `head` (E2), por meio do índice (D-E1-6).

`title` iguais (`collision`, D13): a E1 só guarda o campo `collides_with` (id do `head` com o mesmo `title`), que o chamador informa.

### 5.6 Formato do `head` (`storage.head_format`) — RF-16; D-E1-5

```markdown
---
id: 87
title: Ana lives in Santos.
previous: 42
linked_by: ingestion
collides_with: 55
events: [31, 58]
consolidated: true
---
## Event 31
- Ana contou que estava cansada da cidade
- decidiu se mudar para Santos
## Event 58
- ...
```

- Ordem fixa das linhas; `previous`, `linked_by` e `collides_with` só aparecem quando definidos; `previous` e `linked_by` andam juntos (como no esquema). `events` em ordem crescente de `id`.
- UTF-8 sem BOM, fim de linha `\n` (`newline="\n"`), arquivo termina em `\n`.
- Análise **estrita e própria** (sem biblioteca de YAML, RNF-01): `title` é tudo o que vem depois de `title: ` até o fim da linha; linha desconhecida, campo repetido, ordem trocada, `\r` ou campo obrigatório ausente é `StorageError` com o nome do arquivo. O corpo não é interpretado.
- Corpo: para cada `event` em `events`, `## Event <id>` e um item `- ` por `excerpt` (continuação de linha recuada com 2 espaços). É **regerado** a partir do SQLite (princípio 1); o `check` o compara com a regeração.

*M1.3:* `storage/head_format.py` expõe `Head` (imutável), `render(head, triggers) -> str` (frontmatter e corpo), `render_body(triggers) -> str` (só o corpo, para o `check` comparar com o corpo devolvido por `parse`), `parse(text, name) -> (Head, corpo)` e `parse_bytes(data, name)` (UTF-8 estrito; o BOM cai na regra da primeira linha). `Head` valida os campos ao ser criado e `parse` repassa o erro com o nome do arquivo. Os `event_id`s dos `trigger`s passados a `render` têm de ser **exatamente** `head.events`, na mesma ordem (a de `Database.triggers_of`); divergência é `StorageError`, sem ordenar nem completar. Onde o PRD é omisso, escolhido o mais estrito:
  - `events` nunca é vazio (todo `head` nasce com ao menos um `trigger`, RF-03 e D-E1-12): `events: []` é recusado por `Head` e por `parse`; o formato aceito é `events: [31, 58]` (colchetes, vírgula e um espaço, inteiros ≥ 1 sem zeros à esquerda e sem dígitos que não sejam `0`–`9`);
  - `id`, `previous` e `collides_with` são inteiros ≥ 1 sem zeros à esquerda; `linked_by` é `ingestion`, `read` ou `periodic` (os valores do esquema); `consolidated` é exatamente `true` ou `false`;
  - o arquivo tem de terminar em `\n` e a primeira linha tem de ser `---` exatamente (um BOM, um espaço ou `----` são recusados); a linha de fechamento é a primeira linha igual a `---`; dentro do frontmatter, uma linha vazia, sem `: ` ou de campo desconhecido é recusada como “linha desconhecida”;
  - `title` é validado como em §5.5 (NFC, sem controle nem quebra de linha, até 300 caracteres): um `title` fora de NFC ou vazio num `.md` é valor malformado;
  - em `render_body`, um `excerpt` com `\r` (não cabe no formato, que não admite `\r`), com substituto isolado ou que não seja texto é `StorageError`; a quebra só conta para `\n` (continuação recuada com 2 espaços, inclusive linha vazia). **O chamador (`create_head`, M1.4) deve gerar o corpo antes de abrir a transação do passo 1**, para que a recusa não deixe uma linha em `pending_creates` que o `recovery` não consegue refazer;
  - as mensagens de erro nunca repetem `title`, `excerpt` ou o conteúdo de uma linha: só o nome do arquivo, o número da linha, o nome do campo e a regra.

### 5.7 Operações de `head` (`storage.heads`) — RF-16, RF-20

| Operação | Regra |
|---|---|
| `create_head(title, *, triggers, collides_with=None)` | três passos (D-E1-9): (1) `BEGIN IMMEDIATE`: aloca o `id`, insere os `trigger`s (`event`s já existentes) e a linha de `pending_creates`; `COMMIT`; (2) gera o `.md` a partir do SQLite (`consolidated: false`, sem `previous`), grava `<nome>.md.tmp` com `flush` e `fsync`, publica por `os.link` em `<stem>.md` ou, se existir, em `<stem> (<id>).md` (§5.5, achado 18), apaga o `.tmp`; (3) apaga a linha de `pending_creates`. Devolve o `id` |
| `replace_head(head)` | mesmo arquivo: grava `<nome>.md.tmp` com `flush` e `fsync` e faz `os.replace` (achado 12); o `title` e o `id` não mudam (E3 trata `rename`) |
| *M1.3:* corpo antes da transação | `create_head` gera o texto do `.md` (`render`, que recusa `excerpt` com `\r`) **antes** de abrir a transação do passo 1; uma recusa depois do `COMMIT` deixaria um `pending_creates` que o `recovery` não refaz |
| *D-E1-12:* recusa de lista vazia | `create_head` com `triggers` vazio é `StorageError` antes de abrir a transação (todo `head` nasce com pelo menos um `trigger`, RF-03); implementado na M1.4 |
| `delete_head(id)` | apaga o arquivo; ausente é `StorageError` |
| `read_head(id)` / `scan_heads()` | análise estrita; `scan_heads` lê todos os `.md` (ignora `.tmp`) |
| `HeadIndex` | `id → (title, nome, previous, events, consolidated)`, mais `title → [id]`, montado por uma varredura na primeira vez que é usado e mantido pelas operações acima **no mesmo processo** (D-E1-6) |

*M1.4:* `storage/heads.py` expõe `HeadStore` (`create_head`, `replace_head`, `delete_head`, `read_head`, `scan_heads`, `index`), `HeadIndex`, `HeadEntry` (`id`, `title`, `name`, `previous`, `events`, `consolidated`), `HeadFile` (`name`, `head`, `body`) e `scan_directory(heads_dir)`, que lê a pasta sem banco (o `check` da M1.6 pode usá-la). Onde o PRD é omisso, escolhido o mais estrito:
  - `read_head(id)` devolve o `Head` e confere que o `id` do arquivo é o pedido; `replace_head`, `delete_head` e `read_head` acham o arquivo pelo índice (`id → nome`), então a primeira chamada de um processo paga a varredura; `create_head` **não** monta o índice (só o acompanha, se já existe); `ids_for_title` valida e normaliza o `title` consultado (NFC; a caixa conta) e devolve uma cópia, em ordem crescente de `id`;
  - `replace_head` recusa `title` diferente do arquivo e arquivo ausente (não cria); `hook("after_tmp")` roda com o `.tmp` gravado e o arquivo antigo no lugar; a falha antes do `os.replace` (inclusive o `PermissionError`, que sobe como `StorageError` sem nova tentativa) deixa o arquivo antigo intacto **e o `.tmp` onde ficou**, como numa queda: o `recovery` (M1.5) o apaga; nenhum erro é "limpo" às escondidas;
  - o `.md.tmp` é aberto em modo binário `wb`: um `.tmp` antigo (queda anterior) é lixo sem dono e é truncado, para não bloquear a criação nem a troca; um `.md` nunca é sobrescrito (só `os.link`);
  - se o passo 2 falha depois do `COMMIT` (nome e nome com ` (<id>)` ocupados, disco cheio, *handle* alheio), a exceção sobe como `StorageError` e a linha de `pending_creates` **fica**: é o estado que o `recovery` refaz;
  - `scan_directory` lê só nomes que terminam em `.md` (o `.md.tmp` e qualquer outro arquivo, como `Thumbs.db`, são ignorados); `.md` malformado, ilegível ou pasta ausente é `StorageError`; dois `.md` com o mesmo `id` **não** são recusados na varredura (o `check` os lista) mas sim ao montar o `HeadIndex`, com os dois nomes na mensagem;
  - `HeadStore` recusa um `Database` aberto só para leitura.

*M1.5:* o `recovery` não varre (§5.8), então `HeadStore` ganhou primitivos **por nome de arquivo**, que não consultam nem montam o índice (se ele já está montado, acompanham-no): `read_file(name)` (ausente é `None`; malformado é `StorageError`), `replace_file(name, head, hook)` (o miolo de `replace_head`, que agora só acha o nome pelo índice e o repassa), `delete_file(name, memory_id)` (o miolo de `delete_head`; a linha do índice só sai se guarda esse `id` com esse nome), `published_name(memory_id, title)` (qual dos dois nomes do `title` tem o `id` no frontmatter; no máximo dois arquivos lidos), `finish_create(pending, hook)` (o passo 2 de `create_head` refeito a partir da linha de `pending_creates`) e `remove_temp_files()` (só `.md.tmp`; devolve quantos). O comportamento de `replace_head` e `delete_head` não mudou (o script de mutação da M1.4 foi adaptado ao novo texto e reexecutado: 101/101 mortas).

*v0.2:* a nota da v0.1 que deixava `os.link` para medir na M1.4 foi resolvida pelo achado 18: `os.link` funciona e recusa o nome existente em outra caixa; não há caminho alternativo com `open(..., "x")`.

### 5.8 Saída da `surface` e `recovery` (`storage.surface`, `storage.recovery`) — RF-19; D-E1-1, D-E1-9, D-E1-10

`Store.exit_surface(leaving, *, kind, successor=None, linked_by=None, hook=None)`, com `kind` em `superseded`, `isolated`, `merged`:

| Passo | O que acontece | Se a queda vier depois dele |
|---|---|---|
| 0 | confere as pré-condições: o `.md` de `leaving` existe; `isolated` sem `successor`, os outros dois com `successor` e `linked_by`; o `.md` do `successor` existe; em `superseded`, ele não tem `previous`; em `merged`, `leaving` não tem `previous` e não compartilha `event` com o `successor` | nada mudou |
| 1 | `BEGIN IMMEDIATE`: insere `leaving` em `memories` (`previous_id` e `linked_by` vêm do `.md` dele em `superseded` e `isolated`; em `merged`, `merged_into = successor` e o `linked_by` informado) **e** a linha de `pending_exits` (com os nomes dos dois `.md`, do `HeadIndex`); em `merged`, insere também um `trigger` (`event`, `successor`) para cada `trigger` de `leaving`, com os mesmos `excerpts`; `COMMIT` | `recovery` refaz 2 e 3 |
| 2 | `superseded`: `replace_head` do `.md` do sucessor com `previous = leaving.id`, `linked_by` e `consolidated = true`. `merged`: `replace_head` do `.md` do sucessor com `events` e corpo regerados do SQLite (`id`, `title`, `previous` e `consolidated` dele não mudam). `isolated`: nada | `recovery` refaz 3 (e 2, se faltou) |
| 3 | `delete_head(leaving.id)` | `recovery` fecha 4 |
| 4 | apaga a linha de `pending_exits` | estado final |

- `hook(nome)` é chamado depois de cada passo (`after_step_1` … `after_step_4`), dentro do passo 2 depois do `.tmp` gravado e antes do `os.replace` (`after_tmp`) e dentro da transação do passo 1 antes do `COMMIT` (`before_commit`); os testes levantam uma exceção no ponto desejado. `create_head` recebe o mesmo `hook` (`before_commit`, `after_step_1`, `after_tmp`, `after_link`, `after_step_2`, `after_step_3`). Em produção `hook` é `None`; não há estado global nem variável de ambiente.
- `recover() -> RecoveryReport`, chamado quando um comando abre o armazenamento para gravar: (a) apaga os `.md.tmp` de `heads/`; (b) para cada linha de `pending_creates`, em ordem de `memory_id`: se nem `<stem>.md` nem `<stem> (<id>).md` têm esse `id` no frontmatter, executa o passo 2 de `create_head`; apaga a linha; (c) para cada linha de `pending_exits`, em ordem de `memory_id`: se o passo 2 não está feito (`superseded`: o `.md` do sucessor não tem `previous == memory_id`; `merged`: os `events` do `.md` do sucessor ≠ os `event_id`s de `triggers` dele), executa o passo 2; apaga o `.md` de `memory_id` se existir; apaga a linha. É **idempotente** e **não varre** os `head`s: os nomes vêm de `pending_creates.title` (§5.5) e de `pending_exits.leaving_file`/`successor_file`, e ele lê no máximo dois `.md` por linha (*v0.2:* a v0.1 não dizia como achar o `.md` de um `id` sem varrer; o nome deriva do `title`, que de um `head` não está no SQLite). O relatório diz o que fez (para teste e para o log do comando).
- `recover(full_scan=True)` aplica também a regra do PRD mãe (§12.3): apaga todo `.md` cujo `id` já está em `memories` (varredura completa; achado 11). Existe como proteção contra o `.md` apagado que reaparece depois de queda de energia (achado 13); quando chamá-lo é decisão da E4 (início do `serve`).
- *M1.5:* onde o PRD é omisso, escolhido o mais estrito:
  - **Passo 0 recusa também** (para a recusa vir antes de qualquer gravação, em vez de o banco recusar no passo 1): `kind` desconhecido; `linked_by` em `isolated` (seria descartado); `linked_by` fora de `ingestion`/`read`/`periodic`; sucessor igual a `leaving`; `leaving` ou sucessor já em `memories` (arquivo velho ou saída em andamento: `recover` primeiro); `isolated` com `leaving` que tem `previous` (o `CHECK` do esquema); `previous` de `leaving` que não está em `memories` (chave estrangeira); `.md` cujo `id` não é o que o índice diz. O evento compartilhado em `merged` é medido nos `trigger`s do SQLite, não nos `events` do `.md`. Recusa = `StorageError` sem repetir `title` nem texto de `event`, e o teste confere o banco e os bytes de `heads/` antes e depois.
  - **`hook`:** `isolated` chama `after_step_2` (a fronteira do passo, sem efeito) mas **não** tem `after_tmp`, porque o `.md.tmp` é do `replace_head` do sucessor e `isolated` não tem passo 2. Dentro do `recover`, os pontos são `after_temp_cleanup`, `after_create_step_2`, `after_create_step_3`, `after_exit_step_2`, `after_exit_step_3`, `after_exit_step_4`, `after_stale_delete` e, repassados do passo 2 refeito, `after_tmp` e `after_link`.
  - **`recover`: o que recusa.** Sucessor ausente (pelo `successor_file`), com outro `id`, ou, em `superseded`, com `previous` que não é nem ausente nem `memory_id` (refazer o passo 2 sobrescreveria outra ligação) é `StorageError`, a linha fica e nada é alterado. O `.md` apagado no passo 3 é o do `leaving_file` **cujo `id` é `memory_id`**: se o nome foi reaproveitado por outro `head` depois do passo 3, o arquivo vivo não é tocado. Um `.md` ilegível ou malformado num dos nomes lidos é `StorageError`; como `Store.open` roda o `recover`, a abertura falha até o operador corrigir (o `check`, M1.6, mostra a linha pendente).
  - **`Store.open` e o índice:** `Store.open` roda `recover()` antes de qualquer uso; o índice só é montado na primeira consulta, depois do `recover`, então já reflete o disco. `recover()` chamado numa `Store` com o índice já montado o mantém coerente (os primitivos por nome o acompanham).
  - **`RecoveryReport`:** `temp_files_deleted` (contagem), `heads_republished`, `creates_closed`, `successors_updated`, `leaving_files_deleted`, `exits_closed` e `stale_files_deleted` (tuplas de `id`s; nas saídas, o `memory_id` da linha) e a propriedade `did_nothing`; nunca `title` nem texto de `event`. Com `full_scan=True`, a varredura roda **depois** da recuperação guiada.
- *Esta seção altera o §12.2 e o §12.3 do PRD mãe (D-E1-1) e o efeito do `merge` no §10.2 (D-E1-10); a alteração entra em §13.4 do PRD mãe como desvio na aprovação.*

### 5.9 `check` (`storage.check`) — RF-28

`check(home) -> list[Problem]` (`Problem(code, detail)`), **somente leitura**: o banco abre com `mode=ro` (URI por `Path.as_uri()`); se existir `memory.db-journal`, é reportado **antes** de abrir (achado 16) e o banco não é aberto. Não cria pasta nem arquivo. Problemas (um `code` cada, em inglês):

| `code` | Condição |
|---|---|
| `hot_journal` | existe `memory.db-journal` |
| `sqlite_integrity` | `PRAGMA integrity_check` ou `foreign_key_check` com resultado |
| `unknown_schema_version` | `user_version` ≠ 1 |
| `head_malformed` | `.md` que a análise estrita recusa, ou nome que não é `<stem>.md` nem `<stem> (<id>).md` do `title` |
| `leftover_temp_file` | `.md.tmp` em `heads/` |
| `head_duplicate_id` | dois `.md` com o mesmo `id` |
| `head_in_depths` | `.md` cujo `id` está em `memories` (os “`.md` duplicados no SQLite” do PRD mãe) |
| `broken_previous` | `previous` de um `head`, ou `previous_id` de uma linha de `memories`, que não está em `memories` (inclusive o que aponta para um `head`, D5) |
| `previous_cycle` | cadeia de `previous` que volta a si mesma |
| `lost_chain` | `memory` em `memories` com `isolated = 0` e `merged_into` nulo que nenhum `head` nem `memories.previous_id` aponta como `previous` (achado 17) |
| `broken_merge` | `merged_into` que não é `head` nem está em `memories`, ou `trigger` da `memory` `merged` sem o `trigger` correspondente no destino (D-E1-10) |
| `head_without_trigger` | `head` sem nenhuma linha em `triggers` (inclui os `pending` sem `trigger` do PRD mãe) |
| `head_events_mismatch` | `events` do frontmatter ≠ `event_id`s de `triggers` do `head`; ou corpo ≠ regeração a partir de `triggers` |
| `orphan_trigger` | `triggers.memory_id` que não é `head` nem está em `memories` |
| `collides_with_missing` | `collides_with` que não está em `memory_ids` |
| `pending_create` | linha em `pending_creates` (um `recovery` está pendente; D-E1-9) |
| `pending_exit` | linha em `pending_exits` (um `recovery` está pendente) |

*M1.6:* onde o PRD é omisso, escolhido o mais estrito (nenhum item muda regra decidida):
- **Entrada.** `check(home)` com pasta de dados ou `memory.db` ausente levanta `StorageError` (“data folder does not exist: <pasta>”, “not initialized: memory.db not found in <pasta>”), que a CLI converte em código 1 (§5.10); todo o resto é problema **devolvido**, nunca exceção. O `home` relativo é resolvido.
- **`hot_journal` e `unknown_schema_version`:** o banco não é aberto (o primeiro) ou não é lido além de `user_version` (o segundo), então só as verificações que olham `heads/` (`head_malformed`, `leftover_temp_file`, `head_duplicate_id`) rodam junto.
- **`sqlite_integrity`:** uma linha por resultado de `integrity_check` e de `foreign_key_check`; um `sqlite3.Error` ao abrir ou ler (arquivo que não é banco, tabela ausente) também é `sqlite_integrity` (“cannot read the database: …”). **Achado (M1.6):** numa conexão `mode=ro` o `PRAGMA integrity_check` **não confere os `CHECK` do esquema** (numa conexão comum, sim; SQLite 3.53.1, medido): uma linha que burlou os `CHECK` (só entra desligando-os) só aparece se outra verificação a acusar. *Proposta:* manter `mode=ro`, que é a garantia estrutural de que o `check` não grava; alternativa: conexão comum com `PRAGMA query_only=ON`, que enxerga os `CHECK` mas abre o arquivo para escrita.
- **`head_malformed`** cobre também: nome que não é o do `title` (o arquivo segue pelas demais verificações); arquivo em `heads/` que não é `.md` nem `.md.tmp` (inclusive `.MD` e `Thumbs.db`); `.md` que não é arquivo ou não pode ser lido; `heads/` ausente ou ilegível. Um `.md` ilegível ou malformado fica de fora das demais verificações **dele**, e o conjunto de `head`s passa a ser desconhecido: `orphan_trigger`, `lost_chain` e o destino de `broken_merge` não rodam (um arquivo ruim não vira uma linha de problema por `trigger`); as outras continuam.
- **`head_duplicate_id`:** um problema por `id`, com todos os nomes; cada `.md` duplicado segue pelas outras verificações.
- **`head_without_trigger` e `head_events_mismatch`:** um `head` sem `trigger` é só `head_without_trigger`; `head_events_mismatch` dá um problema por arquivo (primeiro os `events`; o corpo só se os `events` batem); um corpo que não se regera (`excerpt` com `\r` ou que não é texto, JSON ilegível) conta como divergente.
- **`broken_previous`** vale também para a linha de `memories` cujo `previous_id` não está em `memories` (a chave estrangeira a acusa em `sqlite_integrity` ao mesmo tempo); **`previous_cycle`** olha a cadeia de `memories.previous_id`, um problema por laço, com os `id`s do laço; **`lost_chain`** conta como ligação o `previous` de qualquer `.md` válido e o `previous_id` de `memories`; **`broken_merge`** exige no destino o mesmo `event` **e** os mesmos `excerpts`, um problema por `memory`; **`orphan_trigger`** é um problema por `memory_id` e inclui o `id` de uma criação interrompida até o `recovery` (a §5.9 não o exclui); **`collides_with_missing`** olha só o `collides_with` dos `.md` (o de `pending_creates` tem chave estrangeira).
- **Ordem:** pelos `code`s da tabela e, dentro de cada um, por `id` do `head` (arquivos) e depois por `id` da `memory`; independe da ordem em que o sistema lista a pasta.
- *M1.7:* **diário não quente (achado 23; D-E1-14).** O `hot_journal` é a existência do arquivo `memory.db-journal`, como a tabela diz, e é isso que o `check` mede (sem abrir o banco, que o desfaria). Uma queda real em `before_commit` deixa um diário que o SQLite não considera quente (cabeçalho ainda não gravado): o banco está íntegro, e só uma transação de escrita apaga o arquivo. Por isso `Database.open(write=True)` termina com uma transação mínima de escrita (D-E1-14): a reabertura da `Store` apaga o diário, e a expectativa abaixo (“depois do `recover`, nenhum problema”) vale em todos os pontos, inclusive este na queda real. Só `check` e leitura, que não gravam, deixam o arquivo onde está.
- **Entre uma queda e o `recover`** o `check` acusa o `pending_create` ou o `pending_exit` e os derivados (por exemplo `leftover_temp_file`, `head_in_depths`, `head_events_mismatch`, `lost_chain`, `orphan_trigger`); depois do `recover`, nenhum problema (provado por ponto de queda em `test_check.py`; o ensaio completo é da M1.7).

### 5.10 CLI `check` — RF-27 (parte); D-E1-8

- `llm-memory check` carrega a configuração e chama `check(home)`. Sem problemas: imprime `check: no problems found` em `stdout` e sai com **0**. Com problemas: um por linha em `stdout` (`<code>: <detail>`) e código **3**.
- Pasta de dados ou `memory.db` inexistente: mensagem em `stderr` (“data folder does not exist” / “not initialized: memory.db not found”) e código **1** (não há o que verificar; não se cria nada).
- Configuração inválida: como na E0 (código 1). Saída da CLI em inglês (D-E0-7); documentos em português.
- `ingest`, `consolidate` e `serve` continuam esqueleto (“not implemented (E2–E4)”; o texto da mensagem muda de “E1–E4”, com teste).
- *M1.6:* mensagens exatas: `data folder does not exist: <pasta>` e `not initialized: memory.db not found in <pasta>` (a pasta resolvida, como nas mensagens de configuração), as do `StorageError` de `check()`; um `memory.db` de zero byte não é “ausente” (é `unknown_schema_version`, código 3). O texto de ajuda do `check` passa a ser “check the integrity of the memory without changing anything”. `main()` agora força UTF-8 também em `stdout` (nomes de arquivo acentuados nas linhas de problema): a nota da E0 de que `stdout` não era reconfigurado valia enquanto só a ajuda e a versão saíam por ele. Constantes `EXIT_PROBLEMS = 3` e `EXIT_NOTHING_TO_CHECK = 1`. O que o operador faz com cada `code` está no `README.md`.

### 5.11 Segurança e robustez

- Nenhum segredo lido, gravado ou registrado; nenhum `title` ou `event` real em teste ou em log; dados de teste sintéticos em `tmp_path`.
- Nenhuma credencial no repositório; `*.db` e `heads/` continuam fora do versionamento (`.gitignore` da E0).
- Exceções de armazenamento são `StorageError` com o caminho e a regra, sem texto de `event` no erro.

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RF-16 `head`s em `.md` numa pasta; nome do arquivo = `title` (D8) | §5.5, §5.6, §5.7 | M1.3, M1.4 |
| RF-17 `superseded`, `isolated`, `event`s e `trigger`s no SQLite | §5.3 | M1.2 |
| RF-18 `id` estável, válido nos `.md` e no SQLite | §5.3, §5.4 | M1.2 |
| RF-19 Saída da `surface` em ordem fixa e `recovery` | §5.8 | M1.5, M1.7 |
| RF-20 Imutabilidade (§12.1) | §5.3 (gatilhos), §5.7 | M1.2, M1.4 |
| RF-28 `check` sem alterar nada | §5.9, §5.10 | M1.6 |
| RF-05 / RF-06 (só a criação do `head`, com registro de intenção, e os campos `previous`, `linked_by`, `collides_with`) | §5.6, §5.7, §5.8 (D-E1-9) | M1.3, M1.4, M1.5 |
| §10.2 `merge` (só a gravação: `trigger` para o destino, saída da `memory` nova; a decisão é da E3) | §5.3, §5.8 (D-E1-10) | M1.5, M1.7 |
| RNF-01 Local, biblioteca padrão | §5.2, §5.6 | M1.2 a M1.6 |
| RNF-03 Segredos e dados fora do repositório | §5.2, §5.11 | M1.2, M1.7 |
| RNF-04 Nome de arquivo válido no Windows, sem perder a `collision` | §5.5 | M1.3 |
| RNF-05 `list_heads` ≤ 1 s com 5.000 `head`s (estrutura) | §5.7 (`HeadIndex`), achado 11 | M1.4 |
| RNF-08 Teste nomeado e mutação por regra | §7 | M1.2 a M1.6 |
| Objetivo O4 / risco R4 | §5.8 | M1.5, M1.7 |
| Risco R5 (nomes de arquivo do Windows) | §5.5 | M1.3 |
| Critério de saída E1: injeção de falha em cada passo de §12.2 seguida de `recovery` deixa `check` sem problemas | §5.8, §5.9 | M1.5, M1.7 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone
intermediário (nem a M1.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta,
é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um
milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram
registradas no WORKLOG/commit.

### M1.1 — Reconhecimento (sistema de arquivos do Windows, SQLite e a ordem da §12.2)

Objetivo: medir o que a §2.2 só infere. Nenhum código de produção; scripts descartáveis em
`<rascunho>`, resultados na §2.3 e no WORKLOG. A aprovação da M1.1 é a aprovação deste PRD: o
código de produção da etapa começa depois dela (Portão do SKILL.md; `verificar_portao.py`).

- [x] **M1.1 aprovado** (13/12/2026, pelo responsável, junto com o PRD v1.0) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.1.1** — Nomes de arquivo, caixa, Unicode, comprimento e `os.replace` no NTFS desta máquina *`medir_fs.py`: achados 6 a 10 e 12; saída em `medir_fs.saida.txt`*
- [x] **M1.1.2** — Custo da varredura de 5.000 `head`s, `fsync` e transação SQLite por modo de diário *`medir_varredura.py` e `medir_fs.py`: achados 11, 13 e 14*
- [x] **M1.1.3** — Comportamento do SQLite: chaves estrangeiras, `AUTOINCREMENT`, `STRICT`, diário quente com `mode=ro` *`medir_fs.py`: achados 15 e 16*
- [x] **M1.1.4** — Protótipo da saída da `surface` com falha injetada: ordem do PRD mãe contra o registro de intenção *`prototipo_12_2.py`: achado 17*
- [x] **M1.1.5** — Ajustes registrados neste PRD (§2.3, §5, decisões D-E1-1 a D-E1-8) *§2.3, §5.2 a §5.10 e §9*
- [x] **M1.1.6** — Revisão do rascunho: `os.link` e SQLite do Python 3.12 medidos; criação, `merge` e `rename` relidos contra o PRD mãe; decisões D-E1-9 e D-E1-10 *`medir_link.py`: achados 18 e 19; leitura: achados 20 a 22; §2.4, §5.3 a §5.9, §9 (v0.2)*

**Critérios de aprovação**

- [x] Cada achado da §2.3 e da §2.4 medido por script tem a medição e a saída guardada no `<rascunho>`. *saídas `medir_fs.saida.txt`, `medir_varredura.saida.txt`, `prototipo_12_2.saida.txt`, `medir_link.312.saida.txt`, `medir_link.313.saida.txt`*
- [x] Nenhuma alteração no repositório além deste PRD, do PRD mãe e do WORKLOG; nenhum dado real nem segredo. *`git status`: só os três arquivos e o `CLAUDE.md` já existente*

### M1.2 — Esquema SQLite, `id`s e layout

Objetivo: banco que se cria sozinho, com as seis tabelas, imutabilidade imposta e `id`s alocados antes de existirem.

- [x] **M1.2 aprovado** (13/12/2026, por critérios; D-E1-11 decidida pelo responsável) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.2.1** — `storage/layout.py` e `config`: regra de 120 caracteres em `LLM_MEMORY_HOME` (§5.2) e testes por regra *`config.py` (`MAX_HOME_LENGTH`, `_plain`), `storage/layout.py` (`Layout`); `tests/test_config.py` (+8 testes) e `tests/storage/test_layout.py` (8 testes)*
- [x] **M1.2.2** — `storage/db.py`: conexão com os `PRAGMA`s, esquema v1, `user_version`, recusa de versão desconhecida (§5.3) *`Database.open`, `SCHEMA_STATEMENTS` (seis tabelas `STRICT`, índice, oito gatilhos), `StorageError` em `storage/errors.py`; `tests/storage/test_db.py`*
- [x] **M1.2.3** — `Store.add_event`, alocação interna de `id` com `trigger`s e `pending_creates` na mesma transação, inserção em `memories` e `pending_exits`, consultas (§5.4, D-E1-9) *`Database.add_event`, `create_memory_record`, `record_exit`, `delete_pending_create`/`delete_pending_exit` e as consultas `get_event`, `triggers_of`, `get_memory`, `pending_creates`, `pending_exits`; sem `Store` nem `add_trigger`/`allocate_memory_id` públicos (ver §5.1 e §5.4, `*M1.2:*`)*
- [x] **M1.2.4** — Mutação de cada regra da §5.2 a §5.4 (remover a regra, ver o teste falhar, restaurar), registrada *`<rascunho>/e1/mutar_m1_2.py`, saída em `mutar_m1_2.saida.txt`: 116/116 mortas (mais 2 equivalentes não executadas: o `ORDER BY memory_id` de `pending_creates` e `pending_exits` coincide com a ordem do `rowid`); cada mutação roda só o arquivo de teste do módulo (`test_config.py`, `test_layout.py` ou `test_db.py`)*

**Critérios de aprovação**

- [x] Testes nomeados para: pasta e banco criados sob demanda; `foreign_keys` ligada em toda conexão; `id` de `memory_ids` nunca reaproveitado depois de uma queda simulada; `UPDATE` e `DELETE` recusados em `events`, `memories` e `triggers`; `memories` recusa `previous_id` sem `linked_by`, `isolated` com `previous_id`, `merged_into` com `previous_id` ou com `isolated` e `id` não alocado; `pending_exits` recusa `isolated` com sucessor e `superseded`/`merged` sem sucessor; `UPDATE` recusado em `pending_creates` e `pending_exits`; `triggers` recusa `excerpts` que não é lista JSON; transação de criação desfeita não deixa `trigger` nem `pending_creates`; versão de esquema desconhecida; `LLM_MEMORY_HOME` com mais de 120 caracteres. *Testes (todos em `tests/storage/test_db.py`, salvo indicação): sob demanda: `test_open_for_write_creates_folder_heads_and_database_on_demand`, `test_open_for_read_creates_nothing_when_home_is_missing`, `test_open_for_read_creates_nothing_when_only_home_exists`, `test_open_for_read_keeps_database_bytes_and_creates_no_heads_folder` e, em `test_layout.py`, `test_create_makes_home_and_heads_on_demand_including_missing_parents`; `foreign_keys`: `test_foreign_keys_is_on_in_every_connection[write|read]` e `test_foreign_keys_refuse_a_row_that_points_to_an_unallocated_id`; `id` não reaproveitado: `test_memory_id_is_never_reused_after_a_simulated_crash` e `test_memory_id_is_not_reused_even_if_the_last_allocation_row_disappears`; imutabilidade: `test_update_and_delete_are_refused_in_immutable_tables` (`events`, `memories`, `triggers`; `UPDATE` e `DELETE`); `memories`: `test_memories_refuses_previous_id_without_linked_by`, `..._isolated_with_previous_id`, `..._merged_into_with_previous_id`, `..._merged_into_with_isolated`, `..._an_id_that_was_not_allocated`; `pending_exits`: `test_pending_exits_refuses_isolated_with_successor` e `..._superseded_or_merged_without_successor[superseded|merged]`; `test_update_is_refused_in_the_intent_tables[pending_creates|pending_exits]`; `test_triggers_refuses_excerpts_that_are_not_a_json_array` (7 casos); criação desfeita: `test_create_memory_record_undone_by_an_exception_leaves_nothing`, `test_create_memory_record_with_an_invalid_second_trigger_leaves_nothing`; versão: `test_unknown_newer_schema_version_is_a_storage_error[write|read]` e `test_version_zero_with_existing_tables_is_a_storage_error_and_is_not_migrated`; limite: `test_load_rejects_home_with_more_than_120_characters` e `test_load_accepts_home_with_exactly_120_characters` (`tests/test_config.py`)*
- [x] Cobertura do módulo ≥ 90%; lint e formatação limpos; suíte inteira verde (as 74 da E0 incluídas). *217 testes passaram, 0 pulados, 5,6 s (as 74 da E0 incluídas); cobertura: `db.py` 100%, `layout.py` 100%, `errors.py` 100%, `config.py` 100%, total 100%; `ruff check` e `ruff format --check` limpos*
- [x] Todas as mutações mortas (relatado pelo subagente, script e saída no rascunho). *116/116 mortas (relatado pelo subagente)*

### M1.3 — Nome de arquivo e formato do `head`

Objetivo: `title` vira nome válido no Windows sem perder a `collision`; o `.md` tem formato estrito, que vai e volta sem perda.

- [x] **M1.3 aprovado** (13/12/2026, por critérios; D-E1-13 decidida pelo responsável) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.3.1** — `storage/filenames.py`: normalização NFC, substituição, corte em 100 unidades UTF-16, recusas (§5.5) *`normalize_title`, `replace_forbidden`, `replace_spaces`, `utf16_length`, `cut_utf16`, `stem`, `file_name`, `file_name_with_id`, `matches_title`; `tests/storage/test_filenames.py` (187 testes); refinos `*M1.3:*` na §5.5; D-E1-13 aplicada (`replace_spaces`, `stem` em minúsculas)*
- [x] **M1.3.2** — `storage/head_format.py`: `Head`, `render` e `parse` estrito (§5.6) *`Head`, `render`, `render_body`, `parse`, `parse_bytes`; `Head` reexportado por `storage/__init__.py`; `tests/storage/test_head_format.py` (195 testes); refinos `*M1.3:*` na §5.6*
- [x] **M1.3.3** — Mutação de cada regra da §5.5 e da §5.6, registrada *`<rascunho>/e1/mutar_m1_3.py`, saída em `mutar_m1_3.saida.txt`: 168/168 mortas (70 em `filenames.py`, 98 em `head_format.py`); cada mutação roda só o arquivo de teste do módulo; a primeira execução (antes da D-E1-13) deixou 1 viva em `head_format.py` (`\d` no lugar de `[0-9]` na regex de número: o caso `id: 1٥` foi acrescentado); depois da D-E1-13 entraram 10 mutações em `filenames.py` (minúsculas e `Zs` por `-`) e as 168 foram reexecutadas, todas mortas*

**Critérios de aprovação**

- [x] Testes nomeados para: cada caractere proibido; caractere de controle; `title` terminando em ponto e em espaço; `title` vazio, com quebra de linha e acima de 300 caracteres; corte sem partir par substituto (com *emoji*); NFC e NFD dão o mesmo nome; dois `title` que só diferem na caixa dão o mesmo `stem`; o `stem` fica em minúsculas e cada espaço vira `-` (D-E1-13); `<stem> (<id>).md` nunca coincide com o nome de outro `title`. *Todos em `tests/storage/test_filenames.py`: proibidos: `test_each_forbidden_character_becomes_an_underscore` (9 caracteres), `test_all_forbidden_characters_together_become_underscores`, `test_a_name_built_from_each_forbidden_character_can_be_created_on_disk` (cria o arquivo de verdade); controle: `test_title_with_a_control_character_is_refused` (7 casos) e `test_replace_forbidden_turns_every_control_character_into_an_underscore` (U+0000 a U+001F, U+007F, U+0080 a U+009F); ponto e espaço: `test_title_ending_with_a_dot_keeps_the_dot_and_the_name_is_valid_on_disk` (`ana-lives-in-santos..md`) e `test_title_ending_with_a_space_ends_with_a_dash_and_the_name_is_valid_on_disk` (`ana-lives-in-santos-.md`), mais `test_a_cut_that_ends_in_a_dash_keeps_the_dash_and_the_name_is_valid_on_disk`; vazio: `test_empty_or_whitespace_only_title_is_refused` (6 casos); quebra de linha: `test_title_with_a_line_break_is_refused` (11 casos) e `test_title_with_a_trailing_line_break_is_refused`; 300: `test_title_with_300_characters_is_accepted`, `test_title_with_more_than_300_characters_is_refused`, `test_title_length_counts_characters_after_nfc`; corte: `test_cut_does_not_split_a_surrogate_pair` (99 `a` + *emoji* + `b` → 99 unidades), `test_cut_counts_an_emoji_as_two_utf16_units`, `test_cut_keeps_a_surrogate_pair_that_fits_exactly`, `test_cut_never_exceeds_100_utf16_units_wherever_the_emoji_falls`, `test_cut_keeps_100_characters_and_drops_the_rest`; NFC e NFD: `test_nfc_and_nfd_titles_give_the_same_stem_and_name`, `test_stem_is_in_nfc_form`; caixa (D-E1-13; o critério literal vale): `test_titles_that_differ_only_in_case_give_the_same_stem_and_name`, `test_stem_is_lowercase_for_accented_and_non_latin_letters`, `test_stem_uses_lower_and_not_casefold` (`Straße` → `straße`); espaço: `test_each_space_becomes_a_dash`, `test_every_unicode_space_separator_becomes_a_dash` (6 separadores `Zs`, NBSP e U+3000 incluídos), `test_a_zero_width_character_that_is_not_a_space_separator_is_kept`, `test_no_stem_ever_contains_a_space`; ordem do `lower()` e do corte: `test_lower_that_changes_the_length_is_applied_before_the_cut` (`İ` × 100 → `i̇` × 50, 100 unidades); sufixo que não colide: `test_a_suffixed_name_never_equals_the_natural_name_of_another_title` (`a (57)` → `a-(57).md`, diferente de `a (57).md`, o sufixo de `a` com `id` 57; os dois coexistem no disco) e `test_matches_title_refuses_the_suffixed_name_of_another_title_that_looks_alike`; nomes reservados sem tratamento: `test_windows_reserved_names_get_no_special_treatment` (8 casos, cria o arquivo)*
- [x] Testes nomeados para o formato: `render` seguido de `parse` devolve o mesmo `Head` (com e sem `previous`, `linked_by`, `collides_with`); campo repetido, fora de ordem, desconhecido, ausente, `\r` e `title` com `: ` dentro; o corpo é regerado. *Todos em `tests/storage/test_head_format.py`: ida e volta: `test_render_followed_by_parse_returns_the_same_head` (8 combinações: todos os campos, nenhum opcional, só `previous` e `linked_by`, só `collides_with`, `consolidated` falso, `linked_by` `read` e `periodic`, um só `event`), mais `test_render_writes_every_field_in_the_fixed_order` (texto exato do exemplo da §5.6); repetido: `test_parse_refuses_a_repeated_field` (7 campos); fora de ordem: `test_parse_refuses_fields_out_of_order` (7 trocas); desconhecido: `test_parse_refuses_an_unknown_or_malformed_line` (12 linhas) e `test_parse_refuses_an_unknown_field_at_the_start_and_at_the_end_of_the_header`; ausente: `test_parse_refuses_a_missing_required_field` (4 campos); `\r`: `test_parse_refuses_a_carriage_return_in_the_header` e `test_parse_refuses_a_carriage_return_in_the_body_and_in_one_header_line`; `title` com `: `: `test_parse_title_is_everything_after_title_colon_space_to_the_end_of_the_line` e `test_render_followed_by_parse_keeps_a_title_with_colons_and_spaces`; corpo regerado: `test_body_is_regenerated_with_the_same_text_for_the_same_triggers` e `test_body_is_regenerated_from_the_triggers_stored_in_the_database` (usa `Database.triggers_of`); valores malformados, BOM, UTF-8 inválido, fim sem `\n`, `events` divergentes dos `trigger`s e nome do arquivo no erro: testes homônimos no mesmo arquivo*
- [x] Cobertura dos dois módulos ≥ 90%; lint, formatação e suíte limpos; todas as mutações mortas. *599 testes passaram, 0 pulados, 3,7 s (as 217 da M1.2 incluídas); cobertura: `filenames.py` 100% (49/49), `head_format.py` 100% (135/135), total 100%; `ruff check` e `ruff format --check` limpos; mutações 168/168 (relatado pelo subagente)*

### M1.4 — `head`s em disco e índice

Objetivo: criar, trocar, apagar e varrer `head`s sem sobrescrever nada em silêncio.

- [x] **M1.4 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.4.1** — `storage/heads.py`: `create_head` (três passos com `pending_creates`, publicação por `os.link`, sufixo ` (<id>)`), `replace_head`, `delete_head`, `read_head`, `scan_heads` (§5.7, D-E1-9) *`HeadStore` (`create_head` com os pontos de `hook` `before_commit`, `after_step_1`, `after_tmp`, `after_link`, `after_step_2`, `after_step_3`; `replace_head` com `after_tmp`; `delete_head`; `read_head`; `scan_heads`) e `scan_directory` em `storage/heads.py`; fachada `Store` em `storage/store.py` (`open`, `add_event` e as cinco operações); `storage/__init__.py` reexporta `Store`, `HeadStore`, `HeadIndex`, `HeadEntry`, `HeadFile`; `tests/storage/test_heads.py` (79 testes rápidos e 1 lento) e `tests/storage/test_store.py` (6); refinos `*M1.4:*` nas §5.1 e §5.7; `db.py`, `filenames.py` e `head_format.py` não foram alterados*
- [x] **M1.4.2** — `HeadIndex` em memória, mantido pelas operações (D-E1-6) *`HeadIndex` (`add`, `remove`, `replace`, `get`, `ids_for_title`) e `HeadEntry` em `storage/heads.py`; montado por `HeadStore.index` na primeira vez que é pedido, acompanhado por `create_head` (só se já montado), `replace_head` e `delete_head`; dois `.md` com o mesmo `id`: `StorageError` com os dois nomes (`test_the_index_refuses_two_files_with_the_same_id_and_names_both`)*
- [x] **M1.4.3** — Medição de 5.000 `head`s sintéticos (teste marcado `slow`): consulta ao índice e montagem, valores registrados *`test_the_index_answers_title_to_ids_in_under_a_millisecond_with_5000_heads` (`pytest -m slow -s`, 3 execuções, Python 3.13, NTFS): montagem logo depois de escrever os 5.000 arquivos 24,75 s, 19,02 s e 18,75 s; montagem aquecida (segundo `Store`) 0,81 s, 0,68 s e 0,69 s; consulta `title → ids` (5.000 consultas por execução): mediana 6,5 a 7,2 µs, p99 9,5 a 13,8 µs, máxima 90 a 314 µs; 10 dos 5.000 `head`s repetem o `title` e a consulta devolve os 10 `id`s. A montagem logo depois de escrever é o caso ruim do achado 11 (antivírus), por isso só é registrada*
- [x] **M1.4.4** — Mutação de cada regra da §5.7, registrada *`<rascunho>/e1/mutar_m1_4.py`, saída em `mutar_m1_4.saida.txt`: 101/101 mortas (90 em `heads.py`, 11 em `store.py`); cada mutação roda só o arquivo de teste do módulo (`test_heads.py` ou `test_store.py`, sem os lentos); a primeira execução deixou 3 vivas (erro do `unlink` do `.tmp` sem virar `StorageError`; nome do arquivo na análise de `read_head`, que o teste não alcançava porque o índice já falhava antes; erro de leitura de um `.md` na varredura), cobertas com 3 testes novos e todas as 101 reexecutadas; nenhuma equivalente (a limpeza de listas vazias do `HeadIndex.remove` foi removida do código por ser equivalente)*

**Critérios de aprovação**

- [x] Testes nomeados para: `create_head` com nome livre; com o mesmo nome em outra caixa (sufixo ` (<id>)` e o primeiro arquivo intacto); o `.md` criado traz os `events` e o corpo regerados dos `trigger`s gravados; `create_head` com `triggers` vazio recusado sem gravar nada (D-E1-12); `pending_creates` vazia ao fim; `.tmp` ignorado na varredura; `replace_head` troca o conteúdo sem deixar `.tmp`; falha antes do `os.replace` deixa o arquivo antigo intacto; `delete_head` de `id` ausente é erro; arquivo aberto impede a troca e o erro sobe (achado 12); índice atualizado por `create`, `replace` e `delete`. *Todos em `tests/storage/test_heads.py`: nome livre: `test_create_head_with_a_free_name_publishes_the_natural_name_and_returns_the_id`; mesmo nome em outra caixa: `test_create_head_with_the_same_name_in_another_case_gets_the_id_suffix_and_keeps_the_first` (`title`s que só diferem na caixa dão o mesmo nome, D-E1-13: o segundo vira `<stem> (2).md` e o primeiro fica com os mesmos bytes), `test_create_head_does_not_overwrite_a_file_whose_name_differs_only_in_case` (arquivo alheio `Ana-Lives-In-Santos..md` no disco, só no Windows) e `test_create_head_uses_the_id_suffix_when_the_cut_stem_collides`; `events` e corpo regerados: `test_the_created_file_has_the_events_and_body_regenerated_from_the_stored_triggers` e `test_the_created_file_is_generated_from_sqlite_and_not_from_the_argument` (argumento em ordem decrescente, arquivo em ordem crescente); `triggers` vazio (D-E1-12): `test_create_head_with_empty_triggers_is_refused_without_writing_anything` (`[]` e `()`; nenhuma linha em `memory_ids`, `triggers`, `pending_creates`, nenhum arquivo); `pending_creates` vazia ao fim: `test_pending_creates_is_empty_and_no_temp_file_is_left_at_the_end` e `test_create_head_runs_the_three_steps_calling_the_hook_points_in_order` (estado de arquivos, `pending_creates` e `triggers` em cada um dos seis pontos); `.tmp` ignorado: `test_scan_heads_ignores_temp_files_and_files_that_are_not_md`; troca sem `.tmp`: `test_replace_head_swaps_the_content_and_leaves_no_temp_file`; falha antes do `os.replace`: `test_a_failure_before_the_replace_keeps_the_old_file_intact` (exceção em `after_tmp`) e `test_a_failure_while_writing_the_replacement_keeps_the_old_file_intact` (`fsync` falha); `delete_head` ausente: `test_delete_head_of_an_absent_id_is_an_error`, `test_delete_head_twice_is_an_error_the_second_time`, `test_delete_head_of_a_file_removed_behind_the_back_is_an_error_and_keeps_the_index`; arquivo aberto (achado 12, só no Windows): `test_an_open_file_blocks_the_replace_and_the_error_rises_without_a_retry` (`os.replace` chamado 1 vez, arquivo antigo intacto, troca passa depois de fechar o leitor) e `test_an_open_file_blocks_the_delete_and_the_error_rises_without_a_retry`; índice: `test_the_index_is_updated_by_create_head`, `test_the_index_is_updated_by_replace_head`, `test_the_index_is_updated_by_delete_head`; `excerpt` com `\r`: `test_create_head_with_a_carriage_return_excerpt_is_refused_without_writing_anything` (nem `id`, nem `trigger`, nem `pending_creates`, nem arquivo; o texto do `excerpt` não aparece no erro); também `test_a_failure_in_before_commit_leaves_no_id_no_trigger_no_pending_and_no_file`, `test_create_head_writes_the_temp_file_with_flush_before_fsync`, `test_replace_head_writes_the_temp_file_with_flush_before_fsync`, `test_every_handle_is_closed_before_a_replace_or_a_delete`*
- [x] O índice responde a `title → ids` em menos de 1 ms com 5.000 `head`s; o tempo de montagem fica registrado (não é assertado: depende do antivírus, achado 11). *`test_the_index_answers_title_to_ids_in_under_a_millisecond_with_5000_heads` (`@pytest.mark.slow`): assertado o p99 das 5.000 consultas < 1 ms (medido 9,5 a 13,8 µs; máxima 90 a 314 µs só registrada, porque um tique do sistema numa consulta de 7 µs não é defeito do índice); montagem registrada em M1.4.3 (0,68 a 0,81 s aquecida; 18,75 a 24,75 s logo depois de escrever)*
- [x] Cobertura do módulo ≥ 90%; lint, formatação e suíte limpos; todas as mutações mortas. *684 testes rápidos passaram, 0 pulados, 4,5 s (os 599 da M1.3 incluídos; mais 1 lento, 22,8 s, com `-m slow`); cobertura: `heads.py` 100% (163/163), `store.py` 100% (36/36), total 100%; `ruff check` e `ruff format --check` limpos; mutações 101/101 (relatado pelo subagente)*

### M1.5 — Saída da `surface` e `recovery`

Objetivo: a regra central do PRD (D-E1-1): queda em qualquer passo, e o `recovery` termina o trabalho.

- [x] **M1.5 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.5.1** — `storage/surface.py`: `exit_surface` nos quatro passos, para `superseded`, `isolated` e `merged`, com `hook` (§5.8, D-E1-10) *`exit_surface`, `step_2_done`, `apply_step_2` em `storage/surface.py`; `Store.exit_surface`; `HeadStore.read_file`, `replace_file` e `delete_file` (por nome de arquivo, sem índice); `tests/storage/test_surface.py` (74 testes); refinos `*M1.5:*` nas §5.1, §5.7 e §5.8*
- [x] **M1.5.2** — `storage/recovery.py`: `recover()` guiado por `pending_creates` e `pending_exits`, e `recover(full_scan=True)` (§5.8, D-E1-9) *`recover`, `RecoveryReport` em `storage/recovery.py`; `Store.recover` e `recover()` em `Store.open` (relatório em `Store.recovery_report`); `HeadStore.published_name`, `finish_create` e `remove_temp_files`; `tests/storage/test_recovery.py` (77 testes), `tests/storage/test_heads.py` (+16 testes dos primitivos) e `tests/storage/test_store.py` (+5)*
- [x] **M1.5.3** — Mutação de cada regra da §5.8, registrada *`<rascunho>/e1/mutar_m1_5.py`, saída em `mutar_m1_5.saida.txt`: 129/129 mortas (53 em `surface.py`, 39 em `recovery.py`, 27 em `heads.py`, 10 em `store.py`; cada uma roda só os arquivos de teste dos módulos afetados); a primeira execução deixou 1 viva (`remove_temp_files` sem virar `StorageError` no erro do `unlink`), coberta com 1 teste novo e as 129 reexecutadas; nenhuma equivalente. Como `replace_head` e `delete_head` passaram a delegar a `replace_file` e `delete_file`, o script da M1.4 teve nove trechos adaptados e foi reexecutado: 101/101 mortas (`mutar_m1_4.reexec_m1_5.saida.txt`)*

**Critérios de aprovação**

- [x] Para `superseded`, `isolated` **e** `merged`, um teste nomeado por ponto de queda (`before_commit`, `after_step_1`, `after_tmp`, `after_step_2`, `after_step_3`, `after_step_4`): depois da exceção injetada e de `recover()`, o estado é o do fim normal (`memories`; `.md` do sucessor com `previous`, ou com os `events` e o corpo do `merge`; `.md` de saída apagado; `pending_exits` vazia). Nesta milestone a conferência é por consulta direta; o `check` entra na M1.6 e na M1.7. *Em `tests/storage/test_surface.py`, parametrizados por ponto (`check_crash_then_recover`: o estado que a queda deixa é conferido antes do `recover`; depois, `memories`, `.md` do sucessor, `.md` de saída, `pending_exits` e todas as linhas e bytes são iguais aos de uma execução idêntica sem queda; o índice coincide com o disco): `test_superseded_crash_then_recover_reaches_the_normal_end[<ponto>]` (6), `test_merged_crash_then_recover_reaches_the_normal_end[<ponto>]` (6; `events` e corpo do `merge` conferidos em `assert_normal_end`) e `test_isolated_crash_then_recover_reaches_the_normal_end[<ponto>]` (5: **`isolated` não tem passo 2 e, por isso, nem `after_tmp`**, registrado em `test_isolated_has_no_step_2_and_therefore_no_after_tmp_point`); `before_commit` volta ao estado de antes. Também por abertura de uma `Store` nova (`recover()` na abertura): `test_reopening_the_store_after_a_crash_reaches_the_normal_end[<tipo>-<ponto>]` (17). Fim normal: `test_the_normal_end_has_memories_the_successor_updated_and_the_leaving_file_gone[<tipo>]` e `test_the_hook_points_run_in_order_and_each_leaves_the_state_of_its_step[<tipo>]`; mais `test_superseded_of_a_head_with_a_previous_keeps_the_previous_and_its_linked_by`, `test_merged_changes_only_the_events_and_the_body_of_the_successor_head[True|False]`, `test_the_pending_row_carries_the_file_names_from_the_index_even_with_the_id_suffix` e, só no Windows, `test_an_open_successor_file_blocks_step_2_and_the_recovery_finishes_after_it_is_closed[superseded|merged]` (D-E1-7)*
- [x] Para `create_head`, um teste nomeado por ponto de queda (`before_commit`, `after_step_1`, `after_tmp`, `after_link`, `after_step_2`, `after_step_3`): depois de `recover()`, um único `.md` com o `id`, os `trigger`s gravados e `pending_creates` vazia; queda em `before_commit` não deixa `id`, `trigger` nem `.md` (D-E1-9). *Em `tests/storage/test_recovery.py`: `test_create_head_crash_then_recover_leaves_one_md_with_the_id_and_the_stored_triggers[<ponto>]` (6; um só `.md` com o `id`, `events` e corpo iguais aos `trigger`s do SQLite, `pending_creates` vazia, igual à criação sem queda; `before_commit`: nenhuma linha em `memory_ids` nem `triggers` e nenhum arquivo) e `test_create_head_crash_then_reopening_the_store_leaves_one_md_with_the_id_and_the_triggers[<ponto>]` (6). Nome natural de outro `head`: `test_create_head_crash_with_the_natural_name_taken_recovers_with_the_id_suffix[<ponto>]` (6; `ana-lives (2).md`, o primeiro intacto), `test_recover_publishes_with_the_id_suffix_when_another_head_took_the_natural_name`, `test_recover_does_not_republish_a_head_already_published_with_the_id_suffix` e `test_recover_republishes_with_the_collides_with_and_the_title_of_the_pending_row`*
- [x] `recover()` repetido, e `recover()` interrompido no meio e repetido, dão o mesmo estado (idempotência). *`test_recover_repeated_gives_the_same_state_and_the_second_run_does_nothing` (cenário misto: uma criação, três saídas, um `.md.tmp`; segunda e terceira execução e uma abertura nova não mudam nada) e `test_recover_interrupted_in_the_middle_and_repeated_gives_the_same_state[<ponto>-<ocorrência>-recover|reopen]` (32: cada um dos oito pontos de `hook` do `recover`, em cada ocorrência, interrompido e refeito por `recover()` e por `Store.open`, igual ao estado sem interrupção); `test_recover_calls_each_hook_point_the_expected_number_of_times`, `test_full_scan_interrupted_and_repeated_gives_the_same_state`, `test_recover_processes_the_pending_creates_in_memory_id_order` e `..._exits_in_memory_id_order`*
- [x] `recover(full_scan=True)` apaga o `.md` cujo `id` já está em `memories`, sem linha em `pending_exits` (queda de energia, achado 13). *`test_full_scan_deletes_an_md_whose_id_is_already_in_memories_with_no_pending_row[superseded|isolated|merged]` (o `.md` reaparece depois de uma saída terminada; estado final igual ao do fim normal); `test_recover_without_full_scan_leaves_a_stale_md_with_no_pending_row_alone`, `test_opening_the_store_does_not_run_the_full_scan`, `test_full_scan_after_the_guided_recovery_counts_a_leaving_file_only_once`, `test_full_scan_keeps_every_md_whose_id_is_not_in_memories` e `test_full_scan_removes_a_stale_md_from_an_index_built_after_it_reappeared`. Sem varredura no `recover()` comum: `test_recover_reads_at_most_two_files_per_row_and_never_scans_the_heads` (30 `head`s; `scan_directory` recusa se chamada; lidos só o sucessor e o `leaving_file`; o índice nem é montado)*
- [x] Pré-condições (passo 0) recusam: `.md` ausente, sucessor já com `previous` (`superseded`), `isolated` com sucessor, `superseded` ou `merged` sem sucessor, `merged` com `leaving` que tem `previous` ou compartilha `event` com o destino; nada muda no banco. *Em `tests/storage/test_surface.py`, cada um confere `StorageError`, o `hook` nunca chamado, o texto de `event` fora da mensagem e o banco e os bytes de `heads/` iguais antes e depois (`assert_refused_and_nothing_changed`): `test_step_0_refuses_a_leaving_head_that_has_no_file`, `..._a_leaving_file_removed_behind_the_back`, `..._a_successor_that_has_no_file`, `..._a_successor_file_removed_behind_the_back`, `..._superseded_when_the_successor_already_has_a_previous`, `..._isolated_with_a_successor`, `..._superseded_and_merged_without_a_successor[superseded|merged]`, `..._merged_when_the_leaving_head_has_a_previous`, `..._merged_when_leaving_and_successor_share_an_event`; mais as recusas de refino `*M1.5:*` (`linked_by` em `isolated`, sem `linked_by`, `linked_by` desconhecido, `kind` desconhecido, sucessor igual a `leaving`, `isolated` com `previous`, `previous` fora de `memories`, `leaving` ou sucessor já em `memories`, `.md` com outro `id`) e `test_a_refusal_at_step_0_keeps_the_database_and_the_files_byte_for_byte`*
- [x] Cobertura dos módulos ≥ 90%; lint, formatação e suíte limpos; todas as mutações mortas. *856 testes rápidos passaram, 0 pulados, 17 s (os 684 da M1.4 incluídos; mais 1 lento, 27 s, com `-m slow`); cobertura: `surface.py` 100% (87/87), `recovery.py` 100% (74/74), `heads.py` 100% (196/196), `store.py` 100% (50/50), total 100%; `ruff check` e `ruff format --check` limpos; mutações 129/129 (relatado pelo subagente)*

### M1.6 — `check`, CLI e documentação operacional

Objetivo: integração ao fluxo principal: o operador verifica a integridade pela CLI.

- [x] **M1.6 aprovado** (13/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.6.1** — `storage/check.py`: os 17 problemas da §5.9, somente leitura *`check(home)`, `Problem`, `CODES` em `storage/check.py` (os 17 `code`s, uma verificação cada); conexão própria `mode=ro`, sem `Store` nem `Database`; `hot_journal` antes de abrir; `tests/storage/test_check.py` (103 testes); `Problem` reexportado por `storage/__init__.py`; refinos `*M1.6:*` nas §5.1 e §5.9*
- [x] **M1.6.2** — `llm-memory check` real: códigos 0, 1 e 3, saída em inglês (§5.10); mensagem dos demais comandos “not implemented (E2–E4)” *`cli.py` (`run_check`, `EXIT_PROBLEMS = 3`, `EXIT_NOTHING_TO_CHECK = 1`; `stdout` também em UTF-8; ajuda do `check` sem “(not implemented)”; mensagem dos esqueletos “E2–E4”); `tests/test_cli.py` (53 testes, 18 novos ou adaptados); refino `*M1.6:*` na §5.10*
- [x] **M1.6.3** — `README.md` (comando `check`, layout da pasta de dados, limite de 120 caracteres, códigos de saída) e documentação operacional da pasta de dados *`README.md`: estado (E1), comando `check` com saídas e códigos 0, 3 e 1, exemplo de saída, “Pasta de dados” (`memory.db`, `heads/`, nome de arquivo em minúsculas com `-`, sufixo ` (<id>)`, D-E1-13, `.md.tmp`, limite de 120 caracteres, D15) e “Quando o `check` acusa um problema” (o que fazer com cada um dos 17 `code`s; `pending_create` e `pending_exit` são `recovery` pendente, que roda quando um comando abre o armazenamento para gravar, a partir da E2; nada se edita à mão); nenhum arquivo novo de documentação*
- [x] **M1.6.4** — Mutação de cada regra da §5.9 e §5.10, registrada *`<rascunho>/e1/mutar_m1_6.py`, saída em `mutar_m1_6.saida.txt`: 150/150 mortas (107 em `check.py`, 2 em `storage/__init__.py`, 41 em `cli.py`); cada uma roda só o arquivo de teste do módulo (`test_check.py` ou `test_cli.py`, sem os lentos); a primeira execução deixou 4 vivas: 3 cobertas com testes novos (extensão `.MD` sem caixa, `events` e corpo diferentes no mesmo arquivo, corpo vazio com `trigger`s que não se regeram) e 1 equivalente (`sorted(a) != sorted(b)` na comparação de `events`, que `Head` e a consulta já ordenam), retirada do script; a segunda deixou 1 (corpo que só difere por espaço em volta), coberta com 1 teste novo; a terceira, todas mortas. Equivalentes não executadas: o `ORDER BY` das consultas por `id` (a ordem do `rowid` já é a do `id`). Como `cli.py` mudou, o `mutar_m0_3.py` da E0 foi adaptado em `mutar_m0_3_e1.py` (textos “E1–E4” e “(not implemented)” do `check`, `config = load()`, a chamada de `_comparable` de `config.py` da M1.2; o `check` deixou de ser esqueleto e tem as mutações no script da M1.6) e reexecutado: 62/62 mortas (`mutar_m0_3_e1.saida.txt`)*

**Critérios de aprovação**

- [x] Um teste nomeado por `code` da §5.9: o estado corrompido de propósito produz **exatamente** esse problema; e um teste de banco e pastas sem problemas (`check` devolve lista vazia). *Em `tests/storage/test_check.py`, sobre um estado rico montado com a API (`Store`: dois `head`s com o mesmo `title` e `collides_with`, cadeia `c1 → c2 → c3` com `previous` e `linked_by`, `isolated` e `merged`) e corrompido de propósito por arquivo ou SQL direto; `assert_only` confere a lista inteira (um só problema, o `code` esperado, trechos do `detail`) e que nenhum `detail` traz `title`, texto de `event` ou de `excerpt`. Sem problemas: `test_rich_clean_state_has_no_problems` (confere que o estado tem 2 `superseded`, 1 `isolated`, 1 `merged`, `previous` e `collides_with`), `test_an_empty_database_with_an_empty_heads_folder_has_no_problems`, `test_the_rich_state_stays_clean_after_the_recovery`. `hot_journal`: `test_hot_journal_is_reported_and_the_database_is_not_opened` (e `…_does_not_open_a_database_that_would_not_open`, `…_skips_the_database_checks_but_keeps_the_heads_folder_checks`); `sqlite_integrity`: `test_sqlite_integrity_reports_a_foreign_key_violation`, `…_reports_what_integrity_check_finds`, `…_reports_a_file_that_is_not_a_database`, `…_reports_a_table_that_cannot_be_read`; `unknown_schema_version`: `test_unknown_schema_version_is_reported[0|2]` (e `…_skips_the_database_checks_but_keeps_the_heads_folder_checks`); `head_malformed`: `test_head_malformed_reports_an_md_that_the_strict_parse_refuses`, `…_a_file_name_that_is_not_the_name_of_its_title`, `…_invalid_utf8`, `…_a_file_that_is_not_md_nor_md_tmp`, `…_an_md_with_an_uppercase_extension`, `…_a_folder_named_like_an_md`, `…_a_file_that_cannot_be_read`, `…_a_missing_heads_folder_and_nothing_else`, mais as duas do conjunto de `head`s desconhecido; `leftover_temp_file`: `test_leftover_temp_file_is_reported`; `head_duplicate_id`: `test_head_duplicate_id_is_reported_once_with_both_names`; `head_in_depths`: `test_head_in_depths_reports_an_md_whose_id_is_already_in_memories`; `broken_previous`: `test_broken_previous_reports_a_head_whose_previous_is_another_head` (D5), `…_a_head_whose_previous_does_not_exist`, `…_a_memories_row_that_points_to_nothing`; `previous_cycle`: `test_previous_cycle_reports_a_loop_between_two_memories`, `…_a_memory_that_is_its_own_previous`, `…_is_reported_once_and_only_with_the_ids_of_the_loop`; `lost_chain`: `test_lost_chain_reports_a_superseded_memory_that_nobody_points_to`, `…_the_predecessor_of_a_successor_that_lost_its_previous`, `…_does_not_report_isolated_nor_merged_memories`; `broken_merge`: `test_broken_merge_reports_a_destination_that_is_neither_a_head_nor_in_memories`, `…_a_trigger_that_is_missing_at_the_destination`, `…_a_trigger_whose_excerpts_differ_at_the_destination` (e `test_a_merge_destination_that_left_the_surface_is_not_a_broken_merge`); `head_without_trigger`: `test_head_without_trigger_reports_a_head_that_has_no_trigger`; `head_events_mismatch`: `test_head_events_mismatch_reports_events_that_differ_from_the_triggers`, `…_a_body_that_differs_from_the_regeneration`, `…_a_body_that_cannot_be_regenerated` (e as variantes de corpo vazio, só espaço, não lista, não JSON); `orphan_trigger`: `test_orphan_trigger_reports_a_trigger_of_a_memory_that_is_neither_a_head_nor_in_memories`; `collides_with_missing`: `test_collides_with_missing_reports_a_collides_with_that_was_never_allocated`; `pending_create`: `test_pending_create_reports_a_creation_that_the_recovery_has_not_finished`; `pending_exit`: `test_pending_exit_reports_an_exit_that_the_recovery_has_not_finished`. Ordem e contrato: `test_the_codes_are_the_seventeen_of_the_spec_in_the_order_of_the_table`, `test_problems_are_ordered_by_the_codes_of_the_spec_and_then_by_file_and_id`, `test_problems_of_the_same_code_follow_the_head_id_and_not_the_file_name`, `test_the_order_does_not_depend_on_the_order_in_which_the_folder_is_listed`, `test_the_same_state_always_gives_the_same_list`, `test_problem_is_immutable`; pasta ou banco ausente: `test_a_missing_data_folder_is_a_storage_error_and_nothing_is_created`, `test_a_missing_database_is_a_storage_error_and_nothing_is_created`. Depois de cada queda simulada da M1.5 (sem `recover`): `test_check_reports_the_pending_row_after_a_crash_and_nothing_after_the_recovery[<operação>-<ponto>]` (23: `create_head` 6 pontos, `superseded` e `merged` 6, `isolated` 5): `pending_create` ou `pending_exit` presente (e `leftover_temp_file` em `after_tmp`) nos pontos que deixam trabalho registrado, lista vazia nos que já são estado final (`before_commit`, `after_step_3` da criação, `after_step_4` da saída), e lista vazia depois do `recover` (pela abertura de uma `Store` nova)*
- [x] `check` não altera nada: hashes de `memory.db` e de cada `.md` iguais antes e depois, e nenhum arquivo criado, inclusive com `memory.db-journal` presente (`hot_journal`). *`test_check_changes_nothing_and_creates_nothing[clean|corrupted|hot_journal|database_not_readable]` (hash, tamanho e `mtime` de cada arquivo e a lista de pastas e arquivos de `home`, antes e depois), `test_check_changes_nothing_with_a_hot_journal_and_a_corrupted_state`, `test_check_hashes_of_the_database_and_of_every_md_are_equal_before_and_after` (SHA-256 de `memory.db` e de cada `.md`), `test_check_does_not_create_a_missing_heads_folder`, `test_check_works_on_files_marked_read_only` (banco e `.md` com o atributo somente leitura: nada tenta gravar), `test_the_database_is_opened_read_only` (a URI é `mode=ro`), `test_check_leaves_only_the_database_and_the_heads_folder_in_the_data_folder` (nenhum `-journal`); sem pasta ou sem banco nada é criado (`test_a_missing_data_folder_…`, `test_a_missing_database_…`, e na CLI `test_check_with_a_missing_data_folder_returns_1_on_stderr_and_creates_nothing` e `…_database_…`). O diário quente: um `memory.db-journal` falso, criado **depois** de montar o estado (qualquer abertura de escrita o apagaria); o `check` não abre o banco, e `test_hot_journal_does_not_open_a_database_that_would_not_open` prova isso com um `memory.db` ilegível*
- [x] CLI: testes nomeados para código 0, 3 (um problema e vários) e 1 (pasta ausente, `memory.db` ausente, configuração inválida); a saída vai para `stdout` e as mensagens de erro para `stderr`. *Em `tests/test_cli.py`: código 0: `test_check_with_no_problems_prints_the_message_on_stdout_and_returns_0` (`stdout` exatamente `check: no problems found`, `stderr` vazio); código 3: `test_check_with_one_problem_prints_one_line_on_stdout_and_returns_3`, `test_check_with_several_problems_prints_one_per_line_in_order_and_returns_3`, `test_check_reports_a_pending_recovery_with_the_hot_journal_code`; código 1: `test_check_with_a_missing_data_folder_returns_1_on_stderr_and_creates_nothing`, `test_check_with_a_missing_database_returns_1_on_stderr_and_creates_nothing`, `test_check_with_an_invalid_configuration_returns_1_on_stderr`, `test_check_with_a_home_of_more_than_120_characters_returns_1` (e as `test_subcommand_with_*` da E0, que seguem valendo para os quatro comandos); UTF-8 com a saída redirecionada: `test_check_problem_lines_with_a_non_ascii_file_name_are_utf8_on_stdout_when_redirected`, `test_check_with_no_problems_prints_on_stdout_when_redirected`, `test_output_is_utf8_when_redirected`; `python -m llm_memory check`: `test_python_dash_m_runs_check_and_exits_with_its_code`; esqueletos: `test_skeleton_subcommand_with_valid_config_returns_2_and_reports_not_implemented[ingest|consolidate|serve]` (“not implemented (E2–E4)”), `test_skeleton_commands_do_not_run_check`, `test_check_help_exits_zero_and_no_longer_says_not_implemented`, `test_main_help_no_longer_says_that_check_is_not_implemented`; `test_check_does_not_alter_the_data_folder`*
- [x] Cobertura do módulo ≥ 90%; lint, formatação e suíte limpos; todas as mutações mortas. *977 testes rápidos passaram, 0 pulados, 26 s (os 856 da M1.5 incluídos; mais 1 lento, 28 s, com `-m slow`); cobertura: `check.py` 100% (193/193), `cli.py` 100% (48/48), total 100%; `ruff check` e `ruff format --check` limpos; mutações 150/150 da M1.6 e 62/62 da E0 adaptada (relatado pelo subagente)*

### M1.7 — Ensaio de falha e encerramento

Objetivo: provar O4 com queda de verdade e encerrar a etapa.

- [ ] **M1.7 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência ***Substituído pela M1.8** (responsável, 13/12/2026): entregue (commit `1035e5c`) e não aprovado; o ensaio é refeito sobre os `head`s no SQLite e o encerramento passa para a M1.8.5*

**Submilestones**

- [ ] **M1.7.1** — Ensaio de injeção de falha completo: cada passo da §12.2, nos três resultados (`superseded`, `isolated`, `merged`), e cada passo de `create_head`, com `recover()` e `check` (biblioteca) sem problemas *`tests/storage/test_ensaio_falha.py`: `test_a_crash_by_exception_then_check_recover_check_ends_without_problems[<operação>-<ponto>]` e `test_a_crash_by_exception_then_an_explicit_recover_ends_without_problems[<operação>-<ponto>]`, 23 casos cada (`create_head` 6 pontos; `superseded` 6; `isolated` 5, sem `after_tmp`; `merged` 6), sobre um estado rico (10 `head`s e `memories`: dois `title`s iguais com `collides_with`, cadeia `c1 → c2 → c3` com `previous`, `isolated`, `merged`); `check` antes com a lista **inteira** de `code`s assertada, na ordem da §5.9, e o `detail` de cada um com o `id` certo e sem `title` nem texto de `event`; `recover()` pela reabertura da `Store` (o segundo `recover` não encontra nada) e `check` == `[]`; o estado final (todas as linhas das 7 tabelas e os bytes de cada `.md`) é igual ao de uma execução sem queda (em `before_commit`: ao de antes da operação); `test_the_expected_matrix_covers_every_crash_point_of_the_four_operations` (23 pontos). Mutação do próprio ensaio: 12/12 mortas (`mutar_m1_7.py`: o `recover` sem cada um dos seus 6 passos, `previous` perdido na saída, passo 2 de `superseded` e de `merged` removidos, passos 3 e 4 removidos, `hot_journal` removido). Matriz no WORKLOG*
- [ ] **M1.7.2** — Ensaio com queda real: subprocesso termina com `os._exit` em cada ponto de queda; o processo seguinte roda `check`, `recover()` e `check` *`test_a_real_process_crash_then_check_recover_check_ends_without_problems[<operação>-<ponto>]` (19 casos, os pontos de M1.7.1 menos `before_commit`): `sys.executable -c` com o `hook` chamando `os._exit(1)` (confere `stdout == "crash:<ponto>"`, código 1 e `stderr` vazio), `python -m llm_memory check` (código 3 e os `code`s esperados, ou código 0 e `check: no problems found`), reabertura da `Store` em outro processo e `check` de novo (código 0); cada caso 0,6 a 0,83 s (sem `slow`). **`before_commit` (achado 23)**: `test_a_crash_inside_the_step_1_transaction_leaves_a_journal_that_check_reports_without_opening[<operação>]` (4: só `hot_journal`; hash, `mtime` e lista de arquivos iguais; `llm-memory check` código 3), `test_after_the_crash_in_before_commit_the_reopening_leaves_the_database_as_it_was[<operação>]` (4: banco igual ao de antes, sem intenção, sem `.md`) e `test_a_truly_hot_journal_is_reported_by_check_and_undone_by_reopening_the_store[<operação>]` (4: diário quente de verdade, com o cabeçalho gravado, forçado por uma transação grande com cache de 5 páginas dentro do `hook`; `check` acusa `hot_journal` sem abrir o banco; a reabertura o desfaz e o apaga; banco igual ao de antes; `check` limpo). **Corrigido (D-E1-14, achado 23):** `test_after_the_crash_in_before_commit_the_reopening_leaves_check_without_problems[<operação>]` (4, antes `xfail` estritos: a reabertura da `Store` apaga o diário e o `check` dá `[]`)*
- [ ] **M1.7.3** — 5.000 `head`s sintéticos: `check` e `recover()` completos; tempos registrados *`tests/storage/test_ensaio_5000_heads.py`: `test_check_and_recover_with_5000_heads_end_without_problems_and_the_times_are_recorded[check|recover_full_scan]` (`slow`; 5.000 `head`s, 1.000 `memories`, 6.000 `event`s e `trigger`s, 10 `title`s repetidos com `collides_with`; `check` == `[]`, `recover()` e `recover(full_scan=True)` sem nada a refazer, queda de `superseded` no meio dos 5.000 com `check` esperado, `recover()` e `check` limpo, `.md` velho reaparecido só pela varredura completa) e `test_the_builder_makes_a_state_that_check_accepts_in_small` (rápido, 30 `head`s). Tempos (achado 24): `check` 27,6 s logo depois de escrever e 1,4 a 1,5 s aquecido; `recover(full_scan=True)` 21,3 s logo depois de escrever e 1,2 a 1,4 s aquecido; `recover()` guiado 0,009 s; sem asserção de tempo*
- [ ] **M1.7.4** — Suíte inteira em Python 3.13 e 3.12; busca de segredos e de dados no histórico; reexecução dos scripts de mutação de todas as milestones *suíte: 3.13.18 e 3.12.16, `uv run pytest`: 1.063 passaram, 4 `xfail`, 0 pulados, 210 s e 230 s, cobertura 100% (1.086 instruções, todos os módulos 100%); `ruff check` e `ruff format --check` limpos (38 arquivos); busca no histórico (`busca_m1_7.py`, só contagens): 22 commits, 14.820 linhas de `git log --all -p`, 40 caminhos distintos: 0 `*.db`, `*.db-journal`, `*.sqlite*`, `memory.db`, `heads/`, 0 nome de usuário do Windows, 0 e-mail do git, 0 `ANTHROPIC_API_KEY=` com valor, 0 chave de 20 ou mais caracteres; o prefixo `sk-ant-` aparece em 4 linhas de `tests/test_config.py` (2 sentinelas falsos de teste da E0, adicionados em `a682927` e removidos de `HEAD` em `2d54216`, achado 20 da E0); mutações reexecutadas sem adaptar nenhum script (os trechos ainda ocorrem uma vez): M1.2 116/116, M1.3 168/168, M1.4 101/101, M1.5 129/129, M1.6 150/150, M0.3 adaptada (`mutar_m0_3_e1.py`) 62/62, M0.2 da E0 19/19, ensaio da M1.7 12/12; 0 vivas. **D-E1-14 (13/12/2026):** `mutar_m1_2.py` reexecutado depois da correção: 116/116 (a mutação “`user_version` não gravado no banco novo” ficou viva na primeira reexecução, porque a transação mínima regrava a versão; o teste `test_schema_creation_sets_user_version_in_its_own_transaction` a matou) e `mutar_d_e1_14.py` 4/4; os números de suíte inteira acima são os da entrega **Revisão do orquestrador depois da D-E1-14 (13/12/2026):** `uv run pytest` (com os lentos): 1.067 passaram, 0 `xfail`, 0 pulados, em 3.13.18 (307,7 s) e em 3.12.16 (209,2 s), cobertura 100% (1.091 instruções); `ruff check` e `ruff format --check` limpos; mutações reexecutadas em sequência, 761/761 mortas (M1.2 116, M1.3 168, M1.4 101, M1.5 129, M1.6 150, M1.7 12, D-E1-14 4, M0.3 adaptada 62, M0.2 19), árvore de `src/` e `tests/` igual antes e depois*
- [ ] **M1.7.5** — PRD mãe (§13.4, §12.2, §12.3, cabeçalho), Definition of Done, merge `--no-ff` em `feat/memoria-llm` e tag `e1-armazenamento` ***Pendente de autorização do responsável*** ***Transferido para a M1.8.5** (13/12/2026)*

**Critérios de aprovação**

- [ ] Para cada ponto de queda e cada operação (`create_head` e os três resultados de `exit_surface`): `check` antes (os problemas esperados do estado intermediário), `recover()`, `check` depois **sem nenhum problema**. As quatro operações passam nos dois ensaios (M1.7.1 e M1.7.2). *M1.7.1: 23 pontos × 2 variantes, todos passam (matriz no WORKLOG). M1.7.2: 23 pontos de queda real passam; o ponto `before_commit` (4 operações) passou a passar com a D-E1-14 (achado 23): a abertura para gravar faz o SQLite apagar o diário sem cabeçalho, e depois de `recover()` o `check` dá `[]` (os 4 testes que eram `xfail` estritos); com diário quente de verdade (cabeçalho gravado) também passa. Critério atendido em 23 de 23 pontos por exceção e em 23 de 23 por queda real*
- [ ] Suíte verde em Python 3.13 e 3.12; cobertura do pacote ≥ 90%. *M1.8: 320 passaram em 3.13.18 (7,3 s) e em 3.12.16 (8,0 s), 0 `xfail`, cobertura 100%; `ruff check` e `ruff format --check` limpos; mutações 10/10 mortas*
- [ ] `git log --all -p` sem chave de API, sem `*.db`, sem pasta de dados e sem dado pessoal. *M1.7.4: 0 `*.db`, 0 pasta de dados, 0 nome de usuário do Windows, 0 e-mail, 0 valor de `ANTHROPIC_API_KEY`; **ressalva:** 4 linhas com o prefixo `sk-ant-` (2 sentinelas falsos de teste da E0, achado 20, só no histórico; `HEAD` tem 0 com corpo de chave). Para zerar até isso seria preciso reescrever o histórico, como no achado 19 da E0 (decisão do responsável)*
- [ ] Checklist da §8 completo e assinado pelo responsável. ***Pendente de autorização do responsável***

### M1.8 — `head`s no SQLite e enxugamento

Objetivo: pôr os `head`s numa tabela do SQLite, para que criar um `head` e tirar uma `memory` da
`surface` sejam uma transação cada (§5.0); remover o que existia só por causa dos `.md`; enxugar
os testes (D-E1-18); encerrar a etapa. Incluída pelo responsável em 13/12/2026 (D-E1-16 a D-E1-19).

- [x] **M1.8 aprovado** (13/12/2026, pelo responsável) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M1.8.1** — Esquema v1 redefinido (tabela `heads`, sem `pending_creates` e `pending_exits`, `linked_by` sem `read`), `create_head` e as consultas da §5.0 em `db.py` e `store.py`; `normalize_title` movida para `db.py`; `layout.py` sem `heads/`; `config.py` sem o limite de 120 caracteres *`tests/storage/test_db.py` (128 testes: esquema de 5 tabelas, `heads_title` não único, `CHECK`s de `heads`, `create_head`, consultas), `test_layout.py` (6), `test_config.py::test_load_accepts_a_long_home`; 320 passaram na suíte inteira*
- [x] **M1.8.2** — `exit_surface` (`superseded`, `isolated`, `merged`) numa transação, com o passo 0 lendo `heads` *`tests/storage/test_surface.py` (33 testes: 24 recusas do passo 0 com banco igual, efeito de `superseded`, `isolated` e `merged`, `hook`)*
- [x] **M1.8.3** — `check` com os 8 `code`s da §5.0; CLI sem mudança de contrato; `README.md` sem `heads/`, sem `recovery` e com os 8 `code`s *`tests/storage/test_check.py` (38 testes, um por `code`), `tests/test_cli.py` (52, contrato 0, 3 e 1 igual); `README.md` com os 8 `code`s, sem `heads/` e sem `recovery`*
- [x] **M1.8.4** — Remoção de `filenames.py`, `head_format.py`, `heads.py`, `recovery.py` e dos testes deles e de `test_ensaio_5000_heads.py`; matriz de quedas só em `test_ensaio_falha.py`; suíte em Python 3.13 e 3.12; mutações das regras de integridade *4 módulos e 5 arquivos de teste apagados; `test_ensaio_falha.py` (16 testes, 8 `slow`); 3.13.18: 312 rápidos + 8 lentos, 3.12.16: idem, cobertura 100%; mutações 10/10 mortas (`mutar_m1_8.py`)*
- [x] **M1.8.5** — PRD mãe (§13.4, cabeçalho), Definition of Done, merge `--no-ff` em `feat/memoria-llm` e tag `e1-armazenamento` *autorizado pelo responsável em 13/12/2026 (“aprovado, pode fazer o merge e a tag”); hashes no WORKLOG*

**Critérios de aprovação**

- [x] Falha em `before_commit` de `create_head` e de cada saída (`superseded`, `isolated`, `merged`): banco igual ao de antes e `check` sem problemas; queda real com `os._exit` no mesmo ponto (`slow`), reabertura da `Store` e `check` sem problemas (O4) *`test_a_failure_before_the_commit_leaves_the_database_as_it_was[4 operações]` (rápido) e `test_a_real_crash_before_the_commit_leaves_nothing_after_reopening[4]` mais `test_a_truly_hot_journal_is_reported_by_check_and_undone_by_reopening_the_store[4]` (`slow`, `os._exit(1)`)*
- [x] Cada saída deixa `heads`, `memories` e `triggers` no estado da §5.0; cada recusa do passo 0 não altera o banco *`test_superseded_moves_leaving_to_memories_and_links_the_successor`, `test_isolated_moves_leaving_to_memories_as_isolated_and_touches_no_other_head`, `test_merged_points_leaving_to_the_successor_and_copies_the_triggers`; recusas: `refused()` confere o dump do banco igual em 24 casos de `test_surface.py`*
- [x] Um teste por `code` do `check`; o `check` não altera nada (hash de `memory.db`, nenhum arquivo criado), inclusive com `memory.db-journal` *`test_check.py`: 1 teste (ou mais) por `code`, `test_check_changes_nothing_and_creates_nothing[clean|corrupted|hot_journal|database_not_readable]` (hash e lista de arquivos) e `test_check_changes_nothing_with_a_hot_journal_and_a_corrupted_state`*
- [x] `heads_list()` com 5.000 `head`s em menos de 1 s (RNF-05) *`test_heads_list_with_5000_heads_takes_less_than_a_second` (`test_db.py`): 5.000 `head`s em menos de 1 s (medido em 0,01 s; o teste inteiro leva 0,2 s, sem `slow`)*
- [x] Nenhuma referência a `heads_dir`, `pending_creates`, `pending_exits`, `recover`, `collides_with`, `filenames` ou `head_format` em `src/` e `tests/` *`grep -rn "heads_dir\|pending_creates\|pending_exits\|recover\|collides_with\|filenames\|head_format" src tests`: 0 linhas*
- [x] Suíte verde em Python 3.13 e 3.12 (rápida e lentos); cobertura do pacote ≥ 90%; lint e formatação limpos; mutações das regras de integridade mortas *3.13.18: 312 rápidos (4,6 s) + 8 lentos (2,9 s), 320 juntos em 7,3 s; 3.12.16: 312 (6,2 s) + 8 (2,7 s), 320 em 8,0 s; 0 desmarcados além dos 8 `slow`; cobertura 100% (449 instruções); `ruff check` e `ruff format --check` limpos; mutações 10/10 mortas*
- [x] Checklist da §8 completo e assinado pelo responsável. *assinado em 13/12/2026 (“aprovado, pode fazer o merge e a tag”)*

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M1.1 Reconhecimento | E0; D-E1-1 a D-E1-10 | 0,3 d (feita na redação e na revisão) |
| M1.2 Esquema, `id`s e layout | M1.1; D-E1-2, D-E1-3, D-E1-9, D-E1-10 | 0,5 d |
| M1.3 Nome de arquivo e formato do `head` | M1.2; D-E1-4, D-E1-5 | 0,5 d |
| M1.4 `head`s em disco e índice | M1.3; D-E1-6, D-E1-7, D-E1-9 | 0,6 d |
| M1.5 Saída da `surface` e `recovery` | M1.4; D-E1-1, D-E1-9, D-E1-10 | 0,8 d |
| M1.6 `check`, CLI e documentação | M1.5; D-E1-8 | 0,5 d |
| M1.7 Ensaio de falha e encerramento | M1.6 | 0,5 d (substituída pela M1.8) |
| M1.8 `head`s no SQLite e enxugamento | M1.7; D-E1-16 a D-E1-19 | 0,8 d |
| **Total** | | **≈ 4,5 dias úteis** (+0,8 d da M1.8; o PRD mãe estimava 3 d; v0.1: 3,3 d; +0,4 d de D-E1-9 e D-E1-10) |

## 8. Definition of Done da E1

- [x] Todos os critérios de M1.1 a M1.6 e da M1.8 marcados, com evidência (M1.7 substituída pela M1.8).
- [x] Falha antes do `COMMIT` de `create_head` e de cada saída da `surface` (`superseded`, `isolated` e `merged`), por exceção e por queda real, deixa o banco como antes e `check` sem problemas (O4, D-E1-16). *M1.8: `test_ensaio_falha.py`, 16 testes (4 operações × exceção, repetição depois da falha, queda real e queda com diário quente; os 8 de queda real são `slow`)*
- [x] `events`, `memories` e `triggers` nunca mudam: o banco recusa `UPDATE` e `DELETE` (RF-20). *M1.8: `test_update_and_delete_are_refused_in_immutable_tables` (6 casos) e `test_heads_accepts_update_and_delete`; mutações dos gatilhos mortas (2/2)*
- [x] Criar um `head` e cada saída da `surface` são uma única transação; não existe `heads/` nem `recovery` (D-E1-16). *M1.8: mutação “`exit_surface` em duas transações” morta por `test_a_failure_before_the_commit_leaves_the_database_as_it_was[superseded]`; busca por `heads_dir`, `recover` etc. em `src` e `tests`: 0 linhas*
- [x] `check` não altera nada, nem com diário quente (RF-28). *M1.8: `test_check_changes_nothing_and_creates_nothing[clean|corrupted|hot_journal|database_not_readable]` e `test_check_changes_nothing_with_a_hot_journal_and_a_corrupted_state` (hash e lista de arquivos iguais)*
- [x] Suíte verde em Python 3.13 e 3.12; cobertura do pacote ≥ 90%. *M1.8: 320 passaram (312 rápidos e 8 lentos) em 3.13.18 e 3.12.16, cobertura 100%; reexecutada pelo orquestrador em 3.13: 320 passaram em 6,4 s*
- [x] Nenhuma credencial no código, na configuração, em log, relatório, banco ou histórico git; nenhum `*.db` nem pasta de dados no repositório. *M1.8 (orquestrador): 0 `*.db` e 0 `heads/` no histórico; 0 `ANTHROPIC_API_KEY` com valor em `git log --all -p`; `sk-ant-` só como prefixo citado em 9 linhas de documentos, sem valor (D-E1-15)*
- [x] Nenhuma dependência de produção nova. *`pyproject.toml`, `uv.lock` e `.gitignore` sem alteração em toda a M1.8 (`git diff --quiet`); `dependencies = []`*
- [x] README e documentação operacional suficientes para iniciar a E2 sem contexto adicional. *M1.8: `README.md` reescrito: `check` com 0, 3 e 1, pasta de dados só com `memory.db`, os 8 `code`s e o que fazer, sem `heads/`, sem `recovery` e sem o limite de 120 caracteres* ***Pendente de autorização do responsável***
- [x] Merge e tag realizados; PRD mãe atualizado (D8, §9, §12 e §13 conforme D-E1-16 a D-E1-19). *PRD mãe v1.10 (`7868e53`) e v1.11; merge `0fd42a0` e tag `e1-armazenamento`*

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E1-1 | Como a saída da `surface` e o `recovery` evitam a perda da ligação `previous` que o PRD mãe deixa (achado 17) e a varredura de todos os `head`s a cada inicialização (achados 3 e 11)? | M1.1 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: registro de intenção no SQLite. Passo 1 insere a `memory` que sai **e** a linha de `pending_exits` na mesma transação; os passos 2 e 3 são os do PRD mãe; o passo 4 apaga a linha. `recover()` só termina o que está registrado (sem varrer) e é idempotente; a regra do PRD mãe (“apagar todo `.md` cujo `id` está no SQLite”) fica em `recover(full_scan=True)`. Alternativas: (A) manter a ordem do PRD mãe: perde a ligação se a queda vier depois do passo 1 (medido) e o `check` de 3 itens não vê; (B) gravar o `.md` do sucessor primeiro, e o `recovery` varrer os `head`s procurando `previous` que aponta para outro `head`: correto, mas varre 5.000 arquivos a cada inicialização (1,3 a 1,9 s aquecido; 73 a 92 s na primeira leitura, achado 11). Altera §12.2, §12.3 e §9.3 (nova tabela) do PRD mãe. *v0.2:* a linha guarda os nomes dos dois `.md` (`leaving_file`, `successor_file`), senão o `recovery` teria de varrer para achar o arquivo de um `id`; o mesmo mecanismo cobre a criação (D-E1-9) e o `merge` (D-E1-10) **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-2 | Qual modo de diário e quais `PRAGMA`s do SQLite? | M1.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: `journal_mode=DELETE`, `synchronous=FULL`, `foreign_keys=ON`, tabelas `STRICT`, transações explícitas com `BEGIN IMMEDIATE`. Um só arquivo (`memory.db`), cada `COMMIT` durável, 7,4 ms por transação (achado 14). `WAL` faria 0,83 ms, mas gera `-wal` e `-shm` e complica o `check` somente leitura (achado 16) |
| D-E1-3 | Como os `id`s de `memory` são gerados, já que `head`s não estão no SQLite (achado 2)? | M1.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: tabela `memory_ids` com `AUTOINCREMENT` como alocador único; `memories.id` e `triggers.memory_id` têm chave estrangeira para ela; `events.id` com `AUTOINCREMENT`. Nunca reaproveita `id` (achado 15); o `id` é alocado antes do `.md`. *v0.2:* a alocação entra na mesma transação dos `trigger`s e da linha de `pending_creates` (D-E1-9), em vez de transação própria; some o `add_trigger` público |
| D-E1-4 | Como `title` vira nome de arquivo (RNF-04), sem perder a `collision`? | M1.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: NFC; `<>:"/\|?*` e controles viram `_`; corte em 100 unidades UTF-16; nome `<stem>.md`, ou `<stem> (<id>).md` se já existir (criação exclusiva); o `title` verdadeiro fica no frontmatter e só ele decide `collision`; nomes reservados sem tratamento (aceitos com `.md`, achado 7); `LLM_MEMORY_HOME` até 120 caracteres para o caminho total caber em 259 (120 + `\heads\` 7 + 100 + ` (<id>)` até 13 + `.md.tmp` 7 = 247, sobram 12); publicação por `os.link`, medida na revisão (achado 18). Alternativa: usar o prefixo `\\?\` em todas as operações e dispensar o limite — mas as demais ferramentas do Windows não abririam os arquivos (D15 dispensa edição manual, mas o diagnóstico fica pior) **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-5 | Qual o formato do `head` e como é lido? | M1.3 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: o do §5.6 (ordem fixa; `previous`, `linked_by`, `collides_with` opcionais; UTF-8, `\n`), análise estrita própria, sem YAML (RNF-01); corpo regerado do SQLite e comparado pelo `check`. Alternativa: YAML por biblioteca — nova dependência (RNF-01) e aceita muita coisa que o `check` não deveria aceitar **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-6 | Como cumprir RNF-05 (`list_heads` ≤ 1 s com 5.000 `head`s) se a varredura leva 1,3 a 1,9 s (achado 11)? | M1.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: `HeadIndex` em memória, montado por uma varredura quando o processo precisa dele e mantido pelas operações de `heads` (processo único, D15); nada novo no disco. A E4 expõe `list_heads` sobre ele; a E2 usa o mesmo índice para achar `title` iguais. Alternativas: tabela de índice no SQLite (mais um estado a manter consistente com os `.md`, sem ganho para um processo só); relaxar RNF-05 (decisão do PRD mãe) **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-7 | Repetir `os.replace` e `unlink` quando o Windows recusa por arquivo aberto (achado 12)? | M1.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: não repetir; o erro sobe como `StorageError`, e o `recovery` retoma na próxima abertura. Repetição escondida mascararia a causa; reavaliar se aparecer no ensaio real da E2 **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-8 | Como o operador usa `check` e `recovery` na CLI, se `ingest`, `consolidate` e `serve` só chegam nas E2 a E4? | M1.6 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: `check` real, somente leitura, com códigos 0 (sem problemas), 3 (problemas, um por linha) e 1 (pasta, banco ou configuração inválidos); **nenhum comando `recover` novo** (RF-27 fica com os quatro comandos): o `recovery` roda quando um comando abre o armazenamento para gravar, a partir da E2. Na E1 ele é função de biblioteca, provada pelos testes. Alternativa: comando `recover` (um quinto comando, desvio do RF-27) |
| D-E1-9 | Como criar um `head` sem que uma queda deixe `trigger` sem `.md` ou `.md` sem `trigger` (achado 20), se `triggers` não aceita `DELETE`? | M1.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: registro de intenção também na criação. `create_head` em três passos (§5.7): uma transação aloca o `id`, grava os `trigger`s e a linha de `pending_creates` (com o `title` e o `collides_with`); depois o `.md` é **gerado do SQLite** e publicado por `os.link`; por fim a linha é apagada. `recover()` refaz o `.md` que faltou, achando o nome pelo `title` da linha, sem varrer. Custo: uma tabela, um código no `check` (`pending_create`), ≈ 0,2 d. A E2 chama só `add_event` e `create_head`. Alternativas: (A) manter a v0.1 (alocar, `add_trigger`, `create_head` separados): queda no meio deixa `orphan_trigger` ou `head_without_trigger` que nada conserta; (B) gravar o `.md` antes dos `trigger`s: queda deixa `head_without_trigger`, e o `recovery` só o acharia varrendo; (C) deixar para a E2: a E2 teria de mudar o esquema (versão 2) e refazer o ensaio de falha **Em parte substituída por D-E1-16 em 13/12/2026:** a criação continua numa transação, sem `pending_creates` nem passo de arquivo. |
| D-E1-10 | Onde fica a `memory` nova depois de um `merge`, se o `trigger` dela é imutável e o `.md` é apagado (achado 21)? | M1.2 | **Decidido em 13/12/2026** (responsável confirmou a proposta). **Proposta**: o `merge` é a **terceira saída da `surface`** (`kind = merged`), na mesma máquina de 4 passos: o passo 1 insere a `memory` em `memories` com `merged_into = H` (coluna nova, com `linked_by`), copia os `trigger`s dela para H e grava `pending_exits`; o passo 2 regera o `.md` de H do SQLite; o passo 3 apaga o `.md` da `memory` nova. A E1 entrega só a gravação, testada com queda em cada passo; **quando** fazer `merge` continua sendo da E3. Assim `orphan_trigger` continua significando defeito, e `open_event` (E4) acha o `title` da `sibling` em `memories`. Custo ≈ 0,2 d. Alternativas: (A) deixar para a E3: o esquema v1 não teria onde pôr a `memory` `merged`, e a E3 migraria o esquema e mudaria o `check`; (B) permitir `DELETE` do `trigger` da `memory` `merged`: quebra RF-20 e apaga a origem do `event` (D3). Altera §9.3 (coluna nova) e §10.2 (“o `.md` novo é apagado” passa a ser o passo 3) do PRD mãe *D-E1-16:* o `merge` continua como terceira saída, numa transação. |
| D-E1-11 | O limite de 120 caracteres de `LLM_MEMORY_HOME` conta pontos de código (`len()`) ou unidades UTF-16 (a contagem do Windows, achado 10)? Levantada na entrega da M1.2 | M1.2 | **Decidido em 13/12/2026 pelo responsável: pontos de código** (“pontos de código, não é para ter emoji no caminho”); confirma a proposta e a implementação da M1.2. Folga do orçamento da D-E1-4: 12 **Sem efeito desde D-E1-19 (13/12/2026):** o limite saiu. |
| D-E1-12 | `create_head` aceita lista vazia de `trigger`s? O banco aceita, e o `check` só acusaria depois (`head_without_trigger`). Levantada na entrega da M1.2 | M1.4 | **Decidido em 13/12/2026** (responsável confirmou a proposta): recusar com `StorageError` antes de abrir a transação (RF-03; princípio 5); teste e mutação na M1.4 |
| D-E1-13 | O nome do arquivo preserva a caixa do `title` (o critério da M1.3 pedia o mesmo `stem` para `title`s que só diferem na caixa)? Levantada na entrega da M1.3 | M1.3 | Proposta (manter a caixa e reescrever o critério) **recusada pelo responsável em 13/12/2026**: “tudo minusculo e espaço é substituido por traço "-"”. Vale: `stem` em minúsculas (`str.lower()`) e cada espaço (`Zs`) trocado por `-`; o sufixo continua ` (<id>)`, com espaço, o que o torna impossível de coincidir com um `stem`. Ex.: “Ana lives in Santos.” → `ana-lives-in-santos..md`. Corrigido na M1.3 **Substituída por D-E1-16 em 13/12/2026** (`head`s no SQLite). |
| D-E1-14 | Como o diário do SQLite com cabeçalho zerado, deixado por uma queda real antes do `COMMIT`, deixa de aparecer no `check` depois da reabertura (achado 23)? Levantada na entrega da M1.7 | M1.7 | **Decidido em 13/12/2026** (responsável confirmou a proposta A): `Database.open(write=True)` termina com uma transação mínima de escrita (`BEGIN IMMEDIATE`, `PRAGMA user_version = 1`, `COMMIT`), e o SQLite apaga o diário; ≈ 7 ms por abertura. Teste de regressão e mutação em `db.py`; os 4 casos `xfail` do ensaio real passam a passar. Alternativa recusada: manter e documentar. **Aplicada** (13/12/2026): ver o achado 23 (§2.5) |
| D-E1-15 | Os dois textos falsos de teste com prefixo `sk-ant-` da E0 (achado 20 da E0), já trocados em `HEAD` (`2d54216`), continuam em 4 linhas do histórico: reescrever? Levantada na entrega da M1.7 | M1.7 | **Decidido em 13/12/2026** (responsável confirmou a proposta): aceitar como estão; não são chaves reais e a E0 já decidiu não reescrever o histórico por eles. A DoD registra a ressalva |
| D-E1-16 | Os `head`s continuam em `.md` (D8)? Levantada na análise de excesso da E1 (13/12/2026): ninguém lê os `.md` diretamente (D15; o agente lê por MCP) e eles causam nomes de arquivo, parser próprio, registros de intenção, `recovery`, índice em memória e a maior parte do `check` | M1.8 | **Decidido pelo responsável em 13/12/2026** (“mudar heads para SQLite”): tabela `heads` no SQLite; criação e saída da `surface` numa transação cada; sem `heads/`, `pending_creates`, `pending_exits` nem `recovery`; esquema v1 redefinido (sem dado real). Especificação na §5.0; altera D8, §9.3 e §12 do PRD mãe |
| D-E1-17 | `collision` precisa de `collides_with`, sufixo no nome e `rename` por `title coincidence`? | M1.8 | **Decidido pelo responsável em 13/12/2026** (proposta aceita): não; `title` repetido é só um índice não único (`heads_title`), consultado por `ids_for_title`; sai o `rename` da E3 (RF-12, D13) |
| D-E1-18 | Como enxugar os testes? | M1.8 | **Decidido pelo responsável em 13/12/2026** (proposta aceita): matriz de quedas só em `test_ensaio_falha.py`; queda real de processo como `slow`; meta de cobertura do `pyproject.toml` (90%); mutação só para regras de integridade |
| D-E1-19 | O que sai junto com os `.md`? | M1.8 | **Decidido pelo responsável em 13/12/2026** (propostas aceitas): sai o limite de 120 caracteres de `LLM_MEMORY_HOME` (o motivo era o caminho dos `.md`, D-E1-4); sai a consolidação na leitura (RF-21) e, com ela, o valor `read` de `linked_by`. Mantido: `late event` grava `memory` `isolated` (D11) |

## 10. Riscos

*M1.8 (D-E1-16):* sem `.md`, deixam de existir os riscos de queda de energia sobre um `.md`, da varredura lenta, do nome reservado do Windows, do antivírus no `replace`, da divergência do corpo e do `rename` em dois passos; a E3 compõe cada resultado numa transação. Os demais seguem.

| Risco | Mitigação |
|---|---|
| Queda de energia (não só do processo) pode fazer o `.md` apagado reaparecer, ou perder um `.md` recém-trocado, porque o Windows não permite `fsync` de diretório (achado 13) | A durabilidade do SQLite é `FULL`; os `.md` seguem `flush` + `fsync` antes de trocar; `check` acusa `head_in_depths` e `pending_exit`; `recover(full_scan=True)` corrige (D-E1-1); a E4 decide chamá-lo no início do `serve` |
| A varredura demora muito logo depois de gravar muitos arquivos (73 a 92 s, achado 11) | O índice em memória (D-E1-6) paga a varredura uma vez por processo; `recovery` e `collision` não varrem; o `check`, comando do operador, aceita a demora e a mensagem diz o que está fazendo |
| Dois processos usando a mesma pasta ao mesmo tempo (`serve` e `check` ou `ingest`) | Fora do escopo (RNF-01, D15): `check` só lê; o SQLite serializa escritas com `BEGIN IMMEDIATE`; `heads/` não tem trava. Documentado no README; trava só se a E4 mostrar necessidade |
| Nome reservado do Windows (`CON.md`) quebrar em outra versão do Windows ou em ferramenta antiga (achado 7) | Medido como aceito aqui; sem tratamento por ora (RNF-04 não os cita); teste que documenta o comportamento atual |
| Antivírus ou indexador abrindo o arquivo no momento do `replace` ou do `unlink` (achado 12) | Erro explícito (D-E1-7) e `recovery` idempotente; observar no ensaio real da E2 |
| O esquema v1 precisar de migração nas E2 a E4 (formato do `event`, `occurred_at`, `source`) | `user_version` e recusa de versão desconhecida desde já; a E2 escreve a migração quando precisar (decisão dela) |
| O corpo do `head` divergir do SQLite por erro de regeração | `check` compara com a regeração (`head_events_mismatch`); teste de ida e volta (M1.3) |
| Protótipo da M1.1 simplifica (um sucessor, um `head`) e a E3 compõe o `exit_surface` com outras operações | A E3 injeta falha em cada passo das sequências dela, em cima dos primitivos testados aqui (§3, “Fora”) |
| Texto de `event` com `\r\n` (Windows) gera `excerpt` com `\r`, que o formato do `head` recusa (*M1.3*) | A E2 decide como normalizar o fim de linha do `event` antes de gravá-lo, mantendo os `excerpts` literais (RF-04); até lá, `create_head` recusa com `StorageError` sem gravar nada |
| Queda real antes do `COMMIT` deixa um `memory.db-journal` que o SQLite não trata como quente (*M1.7*, achado 23) | Resolvido pela D-E1-14: `Database.open(write=True)` termina com uma transação mínima de escrita, que o apaga (≈ 7 ms por abertura, achado 14). A abertura para gravar passa a pedir o bloqueio de escrita já ao abrir (o `sqlite3` espera até 5 s por outro processo gravando, o que a primeira escrita já fazia); a abertura para ler não muda |
| `rename` (`title coincidence`) troca o nome do arquivo em dois passos e uma queda deixa dois `.md` com o mesmo `id` (achado 22) | `check` acusa `head_duplicate_id`; a E3 acrescenta o registro de intenção do `rename` (tabela nova e migração para `user_version = 2`, decisão dela) sobre o mecanismo de D-E1-1 |
