# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 13/12/2026 — E2: M2.5 aprovada; Definition of Done assinada; README removido do planejamento

**Branch:** `e2/ingestion`. Commits `chore(e2)` (remoção do README) e `docs(e2)` (aprovação), sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** relatório do subagente da M2.5; seção `### 2.4` e §8 do PRD da E2; `git status`.

O responsável: “eu removi readme.md. remova do planejamento, não é para implementar readme. restante está aprovado”.

| Item | Registro |
|---|---|
| M2.5 | Aprovada pelo responsável; revisão do orquestrador: suíte inteira 523 passaram em 36,7 s, cobertura 100%; `check` na pasta do ensaio sem problemas |
| README | Apagado pelo responsável e removido do planejamento: M2.4.3 e o item da DoD marcados como removidos no PRD; `readme` tirado do `pyproject.toml` e as 2 asserções de README de `tests/test_cli.py` (subagente Sonnet, esforço medium, correção pós-aprovação); suíte inteira: 523 passaram, cobertura 100% |
| Definition of Done | Assinada; item do README removido, demais marcados com evidência |
| Pedido do responsável | Sem README nas próximas etapas (registrado também na memória do assistente) |

---

## 13/12/2026 — E2: M2.5 (ensaio real e encerramento) — entregue

**Branch:** `e2/ingestion`. Sem commit: aguarda aprovação e a assinatura da DoD pelo responsável (merge, tag e PRD mãe ficam com ele).

**Documentos abertos antes da tarefa:** `CLAUDE.md`; PRD da E2 (§2.2, §2.3, M2.5, §8); `ingestion/ingest.py`, `cli.py` (`run_ingest`), `config.py` (`load_api_key_from_dotenv`), `llm.py`, `storage/db.py` (esquema); modelo de entrada da M2.4.

**Execução:** subagente Sonnet; nenhum código, teste ou configuração alterado. Scripts e saídas em `C:/Users/iagoo/AppData/Local/Temp/claude/s/491103535331/scratchpad/e2/` (`ensaio_cli.sh`, `ensaio_lib.py`, `consulta.py`, `busca.py`, `saida_*.txt`, pastas `ensaio_cli` e `ensaio_lib`).

**Custo real:** biblioteca US$ 0,00339 (16.850 *tokens* de entrada, 3.406 de saída, 21 chamadas); CLI ≈ US$ 0,00339 (estimado pelo mesmo custo médio, a CLI não imprime *tokens*); M2.5 ≈ US$ 0,0068; com a M2.1 (US$ 0,0076), total da E2 ≈ **US$ 0,0144 de US$ 2,00** (0,7%).

| Submilestone | Entregue |
|---|---|
| M2.5.1 | `llm-memory ingest <arquivo> --source ensaio` nos 20 `event`s (`LLM_MEMORY_HOME` = `ensaio_cli`): 20 de 20 código 0, 59 `memory`, `stderr` vazio; 5,1 a 7,5 s por `event` (113 s, com a partida do `uv`). `ingest()` com `AnthropicClient("claude-haiku-5-5")` em `ensaio_lib`: 59 `memory`, 0 descartes, 21 chamadas (1 nova tentativa, `event` 6), 1,1 a 4,0 s por `event` (37 s) |
| M2.5.2 | `llm-memory check` nas duas pastas: “no problems found”, código 0 |
| M2.5.3 | Suíte inteira em 3.13 e em 3.12; busca da credencial (valor lido do `.env` em memória, só contagens); `.env` ignorado e fora do histórico |

### Evidências

| Execução | Resultado |
|---|---|
| CLI, 20 `event`s | `memory` por `event`: 2, 3, 2, 3, 4, 2, 3, 5, 1, 1, 3, 3, 3, 3, 2, 3, 5, 6, 3, 2 (59); códigos 0; nenhum aviso; `event` 6 levou 7,5 s (provável nova tentativa) |
| Biblioteca, 20 `event`s | as mesmas contagens; 0 descartes (0 de 59 propostas); `event` 6 com 2 chamadas (1.647 entrada, 456 saída); `event` 20 o maior (2.339 entrada) |
| `check` | `ensaio_cli` e `ensaio_lib`: sem problemas, código 0 |
| Consulta somente leitura (`consulta.py`) | cada pasta: 20 `event`s, 59 `head`s, 59 `trigger`s, 59 `excerpts`; 0 não literais; 0 `event` sem `trigger`; 0 `head` com `consolidated` ≠ 0; 0 `title`s repetidos |
| Lint, formatação, suíte rápida | limpos; 514 passaram, 9 `slow` fora, 40 s; cobertura 100% |
| Suíte inteira, Python 3.13 | 523 passaram, 35 s, cobertura 100% |
| Suíte inteira, Python 3.12 (`uv run --python 3.12`) | 523 passaram, 70 s, cobertura 100% (o `uv` recriou o `.venv`, ignorado pelo git) |

| Busca da credencial (contagens) | Ocorrências |
|---|---|
| `src/` (20 arquivos), `tests/` (18), `README.md`, `docs/` (5), `WORKLOG.md` | 0 |
| `ensaio_cli` e `ensaio_lib` (inclusive os `memory.db`, em bytes) | 0 |
| rascunho `e2/` inteiro (7.757 arquivos, com as saídas gravadas) | 0 |
| `git log --all -p` (2.061.321 bytes) | 0 |
| `git check-ignore .env` / `git log --all --oneline -- .env` | ignorado / vazio |

- **Achado novo:** a nova tentativa, que a M2.1 não viu (0 em 20), apareceu no `event` 6 (aspas tipográficas) e se resolveu sem descarte; ver §2.4, achados 14 a 19.
- **Observação:** a CLI não mostra chamadas nem *tokens*; se o responsável quiser vê-los sem script, seria uma mudança de especificação (proposta: `--verbose` ou linha em `stderr`); não feito.

### Pendente

- Aprovação da M2.5 e assinatura da DoD (§8) pelo responsável; merge `--no-ff`, tag `e2-ingestion` e atualização do PRD mãe.

---

## 13/12/2026 — E2: M2.4 (`ingest` na CLI e documentação) — aprovada por critérios

**Branch:** `e2/ingestion`. Commits de código e de documentação, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** relatórios do subagente (entrega e correção); `git status`, `git diff --stat`; `cli.py` (`run_ingest`).

**Implementação:** subagente Sonnet (esforço medium), 1 rodada de correção (entrada inválida criava a pasta de dados e o `memory.db` antes de recusar; agora `prepare_event` valida tudo antes do cliente e do `Store`); conferência dos critérios, leitura dos pontos de integração e commits pelo orquestrador. Submilestones e evidências: entrada "M2.4 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M2.4 é intermediário |
| Subagente | `effort` medium: integração ao fluxo e documentação, especificação fechada |
| Tudo atendido | M2.4.1 a M2.4.3 e os 3 critérios com teste nomeado, inclusive o critério de saída da E2 (`test_the_twenty_m21_events_become_pending_heads_and_check_is_clean`) |
| Suíte limpa | Lint e formatação limpos; 514 passaram, 9 lentos à parte, 32,1 s; cobertura 100%; mutações 7/7 mortas (relatado pelo subagente, `<rascunho>/e2/mutar_m2_4.py`) |
| Nada a decidir | Nenhuma D-E2 aberta. Refinos `*M2.4:*`: credencial ausente (o SDK levanta `TypeError` “Could not resolve authentication method” no envio) vira a `LLMError` da §5.4, só esse caso; preparo da entrada antes do `Store` (§5.3) |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M2.4`: sem `FALHA` |

Próximo: M2.5 (ensaio real e encerramento), com custo real dentro de D-E2-4.

---

## 13/12/2026 — E2: M2.4 (`ingest` na CLI e documentação) — entregue

**Branch:** `e2/ingestion`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; PRD da E2 (linhas 108–122, 144–153, 240–266, 363–380, D-E2-7); `cli.py`, `tests/test_cli.py`, `ingestion/ingest.py`, `errors.py`, `llm.py`, `config.py`, `tests/conftest.py`; `README.md` (seções de comandos, `check` e variáveis); SDK `anthropic` instalado (`_client.py`, onde nasce o `TypeError` sem credencial).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M2.4.1 | `cli.py`: `ingest FILE [--source] [--occurred-at]`; `main(argv, *, client_factory=AnthropicClient, repo_root=None)` (injeção só para teste); `FILE` ou `-` (bytes de `sys.stdin.buffer`); `NoValidMemoryError` → 4; `IngestionError`, `LLMError`, `ConfigError`, `StorageError` → 1; `load_api_key_from_dotenv` só no `ingest`, antes de criar o cliente; avisos em `stderr` |
| M2.4.2 | Esqueletos `consolidate` e `serve` com “not implemented (E3–E4)”; ajuda do `ingest` sem “(not implemented)” |
| M2.4.3 | `README.md`: seção `ingest` (exemplos com arquivo e `-`, códigos 0/1/4, avisos), credencial (`.env`, variável, `ant auth login`), `LLM_MEMORY_EXTRACTION_MODEL`, custo ≈ US$ 0,00015 por `event`; `event_without_trigger` já estava na tabela do `check` |
| `llm.py` | `TypeError` “Could not resolve authentication method” (levantado ao enviar o pedido) vira `LLMError` com a mensagem da §5.4; outro `TypeError` sobe; anotado `*M2.4:*` na §5.4 |
| Testes | `tests/test_cli_ingest.py` (27, 1 `slow`), `tests/ingestion/data/events_m21.json` (19 KB, 20 textos sintéticos com `title`s reais do Haiku e `excerpts` literais), `tests/test_llm.py` (+2), `tests/test_cli.py` adaptado (`ingest` deixa de ser esqueleto; “E3–E4”) |

### Evidências (critérios da M2.4)

| Critério | Teste e resultado |
|---|---|
| CLI com `FakeClient` e rede bloqueada | `test_cli_ingest.py`: código 0 com a linha de saída; 4 sem nada gravado; 1 para arquivo ausente, UTF-8 inválido (arquivo e entrada padrão), `--occurred-at` inválido, configuração inválida, `LLMError` e pasta de dados que é arquivo; entrada padrão; avisos em `stderr`; saída UTF-8 redirecionada (`slow`, subprocesso); o cliente real não é construído quando há injeção; `.env` lido só pelo `ingest` |
| 20 `event`s da M2.1 | `test_the_twenty_m21_events_become_pending_heads_and_check_is_clean` |
| Lint, formatação, suíte, cobertura | limpos; 514 passaram; cobertura 100% |

- **Mutações:** ver relatório; script em `C:/Users/iagoo/AppData/Local/Temp/claude/s/491103535331/scratchpad/e2/mutar_m2_4.py`. Exigida: sem a conversão do `TypeError` → `test_no_credentials_at_all_becomes_the_credentials_llm_error`.
- **Correção da revisão:** `ingestion/ingest.py` ganhou `prepare_event` (`PreparedEvent`: texto normalizado, `source` e `occurred_at` validados); a CLI o chama antes do cliente e do `Store`. Entrada inválida (texto vazio ou acima do limite, `--occurred-at` ruim, `--source` com quebra de linha) é código 1 sem criar pasta nem `memory.db` (`test_invalid_input_returns_1_and_creates_neither_folder_nor_database`, 4 casos). Anotado `*M2.4:*` na §5.3. `ingest()` mantém a assinatura (testes da M2.3 intactos).

### Pendente

- Aprovação da M2.4. Próximo: M2.5 (ensaio real, do orquestrador).

---

## 13/12/2026 — E2: M2.3 (Cliente LLM e extração) — aprovada por critérios

**Branch:** `e2/ingestion`. Commits de código e de documentação, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** relatório do subagente; `git status`; diff de `config.py`; estrutura de `llm.py` (`grep`).

**Implementação:** subagente Sonnet (esforço medium), 0 rodada de correção; conferência dos critérios, leitura dos pontos de integração e commits pelo orquestrador. Submilestones e evidências: entrada "M2.3 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M2.3 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (cliente, *prompt* e novas tentativas fixados na M2.1) |
| Tudo atendido | M2.3.1 a M2.3.4 e os 6 critérios com teste nomeado (entrada abaixo) |
| Suíte limpa | Lint e formatação limpos; 489 passaram, 8 lentos à parte, 13,4 s; cobertura 100%; mutações 17/17 mortas (relatado pelo subagente, `<rascunho>/e2/mutar_m2_3.py`) |
| Nada a decidir | Nenhuma D-E2 aberta. Questões do subagente, todas refinos sem mudar regra: variável vazia definida vence o `.env` e valor vazio no `.env` conta como ausente; `.env` ilegível é `ConfigError` (sem esconder erro); `NoValidMemoryError` para o código 4; linha `invalid title` só quando o `title` é o único erro; validação própria do schema (só os tipos usados); credencial ausente faz o SDK levantar `TypeError` — tratado na M2.4: o `ingest` converte esse caso específico na mensagem da §5.4, sem captura genérica |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M2.3`: sem `FALHA` |

Próximo: M2.4 (`ingest` na CLI e documentação), delegada a subagente novo.

---

## 13/12/2026 — E2: M2.3 (Cliente LLM e extração) — entregue

**Branch:** `e2/ingestion`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; PRD da E2 (linhas 108–122, 144–153, 165–224, 258–266, 341–362 e as decisões D-E2-3, D-E2-5, D-E2-8); `ingestion/verify.py`, `text.py`, `errors.py`; `storage/store.py` (`add_event_with_heads`, `ids_for_title`); `config.py`; `tests/test_config.py`, `tests/ingestion/test_verify.py`, `tests/storage/test_store.py`; SDK `anthropic` 2.20.0 instalado (assinatura do cliente, hierarquia das exceções, transporte falso); rascunho `medir_api_final.py` e `mutar_m2_2.py`.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M2.3.1 | `llm.py`: `LLMClient` (Protocol), `LLMReply`, `LLMError`, `AnthropicClient(model, *, client=None)` (`max_tokens` 16.000, `effort` `low`, saída estruturada, `max_retries=2` do SDK; `stop_reason` ≠ `end_turn`, bloco de texto ausente, JSON inválido ou fora do schema e erros do SDK viram `LLMError` curto) e `FakeClient(replies)` |
| M2.3.2 | `ingestion/extract.py`: `SYSTEM_PROMPT` e `SCHEMA` da M2.1, `extract(client, text)` → `ExtractionResult`; até 2 novas tentativas na mesma conversa, lista inteira de volta; descarte do que continua recusado |
| M2.3.3 | `ingestion/ingest.py`: `ingest(store, client, raw_text, *, source, occurred_at)` → `IngestResult`; `TitleWarning`; `NoValidMemoryError` em `errors.py` (nada gravado) |
| M2.3.4 | `config.py`: `Config.extraction_model` (`LLM_MEMORY_EXTRACTION_MODEL`, padrão `claude-haiku-5-5`) e `load_api_key_from_dotenv(repo_root, environ)` |
| Testes | `tests/test_llm.py` (23), `tests/ingestion/test_extract.py` (13), `tests/ingestion/test_ingest.py` (14), `tests/test_config.py` (+24; 1 adaptado); `tests/conftest.py` (fixture `block_network`) e `tests/ingestion/conftest.py` (autouse) |

### Evidências (critérios da M2.3)

| Critério | Teste e resultado |
|---|---|
| Cenários do `FakeClient` | `test_ingest.py` e `test_extract.py`: literal na 1.ª chamada; paráfrase corrigida na 1.ª (`test_a_paraphrase_is_fixed_on_the_first_retry_and_saved`) e na 2.ª nova tentativa (`test_a_paraphrase_is_fixed_by_the_second_retry`); descarte só daquela `memory` com 3 chamadas; todas descartadas não gravam; `title`s iguais viram uma; aviso de `title` igual a `head` com os `id`s |
| `AnthropicClient` com transporte falso | `test_llm.py`: parâmetros enviados (modelo, `max_tokens`, `output_config`), `refusal` e `max_tokens`, 401/429/500/400, erro de conexão e *timeout*, nenhuma mensagem contém a chave falsa |
| Rede bloqueada | `block_network` autouse em `tests/ingestion/` e `usefixtures` em `test_llm.py`; `test_the_network_is_blocked` |
| `.env` | chave copiada; variável vence; arquivo ausente ou sem a linha; aspas, BOM, CRLF; valor nunca impresso; arquivo ilegível ou não UTF-8 é `ConfigError` sem o conteúdo |
| Mutação | 17/17 mortas |
| Lint, formatação, suíte, cobertura | limpos; 489 passaram; cobertura 100% |

- **Mutações:** 17 de 17 mortas; script em `C:/Users/iagoo/AppData/Local/Temp/claude/s/491103535331/scratchpad/e2/mutar_m2_3.py`. Exigidas: (a) sem o limite de 2 novas tentativas e (b) limite de 3 → `test_a_paraphrase_after_two_retries_discards_only_that_memory`; (c) `.env` vence a variável definida → `test_a_defined_variable_wins_over_the_dotenv`. Extras (todas mortas): aspas do `.env`, valor vazio copiado, modelo com espaço, `ingest` grava sem `memory`, aviso sem `id`s, entrada sem validar antes do LLM, nova tentativa sem a resposta anterior, linha `invalid title`, `stop_reason` ignorado, `effort`, `max_tokens`, saída fora do schema aceita, 401 como status genérico, descartes não contados.
- **Suíte:** 489 passaram, 8 `slow` não selecionados, cerca de 14 s; cobertura total 100%; `llm.py`, `extract.py`, `ingest.py`, `config.py` e `errors.py` a 100%.

### Decisões de implementação e desvios

- *Refino da M2.2 (anotado na §5.5):* toda `memory` recusada entra na nova tentativa; a recusada só pelo `title` ganha `memory N: invalid title`. Se um `title` inválido vem junto de `excerpts` ruins, a linha é a dos `excerpts` (a forma da §5.5).
- `NoValidMemoryError(IngestionError)` é a escolha para “nenhuma `memory` válida” (a CLI mapeia no código 4, antes do tratamento geral de `IngestionError`). Uma lista vazia devolvida pelo LLM também cai aí, sem nova tentativa (a conferência não recusa nada).
- Sem `jsonschema` (não há dependência nova): `llm.py` valida só o subconjunto usado (`object`, `array`, `string`, `required`, `additionalProperties`, `items`); outro tipo de schema é `ValueError`.
- `FakeClient` devolve 100 *tokens* de entrada e 10 de saída por chamada; chamada além do roteiro é `AssertionError`.
- `load_api_key_from_dotenv` devolve `bool`; variável definida, mesmo vazia, vence o arquivo; valor vazio no arquivo é como linha ausente; primeira ocorrência da chave vale. Arquivo ilegível ou que não é UTF-8 é `ConfigError` (sem o conteúdo).
- `test_load_reads_only_the_home_variable` virou `test_load_reads_only_the_home_and_model_variables` (a chave continua fora).

### Pendente

- Aprovação da M2.3.
- Sem a chave, o SDK só falha na chamada, com `TypeError` (“Could not resolve authentication method”), que o `AnthropicClient` não converte em `LLMError`. Proposta para a M2.4: o `ingest` da CLI testa `ANTHROPIC_API_KEY` no ambiente depois de `load_api_key_from_dotenv` e, se falta, recusa com a mensagem da §5.4 (credenciais do `ant` também resolvem pelo SDK, então a conversão em `AnthropicClient` pode ser preferível; decisão do orquestrador).

---

## 13/12/2026 — E2: M2.2 (Texto, conferência literal e gravação conjunta) — aprovada por critérios

**Branch:** `e2/ingestion`. Commits de código e de documentação, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** relatório do subagente; `git status`, `git diff --stat`; diff de `storage/db.py` e `pyproject.toml`; `.gitignore`.

**Implementação:** subagente Sonnet (esforço high), 0 rodada de correção; conferência dos critérios, leitura dos pontos de integração e commits pelo orquestrador. Submilestones e evidências: entrada "M2.2 … — entregue" abaixo.

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M2.2 é intermediário |
| Subagente | `effort` high: integridade de dados persistidos (gravação conjunta numa transação) |
| Tudo atendido | M2.2.1 a M2.2.5 e os 5 critérios com teste nomeado (entrada abaixo) |
| Suíte limpa | Lint e formatação limpos; 416 passaram, 8 lentos à parte (8 passaram), 6,1 s; cobertura 100%; mutações 18/18 mortas (relatado pelo subagente, `<rascunho>/e2/mutar_m2_2.py`) |
| Nada a decidir | Nenhuma D-E2 aberta. Questões do subagente: (1) nova tentativa para `memory` recusada só pelo `title` — refino para a M2.3, sem mudar D-E2-5 (toda `memory` recusada entra na nova tentativa): linha `memory N: invalid title`; (2) escolhas onde o PRD é omisso (`source` vazio aceito, `excerpt` só de espaços aceito se literal, gravação sem limite de 300 nem deduplicação, que são da conferência) — refinos anotados `*M2.2:*`, sem mudar regra |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M2.2`: sem `FALHA` |
| Fora do subagente | `.gitignore` com `.env`: alteração do responsável, anterior à delegação; commit próprio |

Próximo: M2.3 (Cliente LLM e extração), delegada a subagente novo.

---

## 13/12/2026 — E2: M2.2 (Texto, conferência literal e gravação conjunta) — entregue

**Branch:** `e2/ingestion`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; PRD da E2 (linhas 57–72, 108–122, 154–164, 190–238, 252–256, 317–339, 419–431); `src/llm_memory/storage/` (`db.py` 20–145 e 196–357, `store.py`, `check.py` 20–60 e 95–181, `errors.py`, `__init__.py`); `tests/storage/` (fixtures e alguns testes de `test_db.py`, `test_check.py`, `test_ensaio_falha.py`, `test_store.py`); `README.md` (seção do `check`); `pyproject.toml`.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M2.2.1 | `ingestion/text.py`: `normalize_event_text(bytes \| str)` (UTF-8 estrito, BOM, `\r\n`/`\r` → `\n`, NFC; recusa vazio, só espaços, > 200.000 caracteres depois da normalização, substituto isolado), `decode_event_bytes`, `validate_occurred_at`, `validate_source`, `validate_received_at`, `received_at_now`; `ingestion/errors.py`: `IngestionError(ValueError)` |
| M2.2.2 | `ingestion/verify.py`: `verify_memories(texto, [(title, excerpts)])` → `Verification(memories, refusals)`; `Refusal(position, title_error, no_excerpts, bad_excerpts)` com índices a partir de 1; NFC dos `excerpts`, redução de repetidos, união de `title`s iguais em ordem estável, `title` até 300 caracteres |
| M2.2.3 | `Database.add_event_with_heads` e `Store.add_event_with_heads`: recusas antes da transação, uma transação, `hook("before_commit")` dentro; `create_head` e `add_event` fatorados em `_insert_head` e `_insert_event` (mesmo SQL, comportamento da E1 igual) |
| M2.2.4 | `check`: `event_without_trigger` (9.º `code`, depois de `orphan_trigger`; `detail` `event <id> has no trigger`); README atualizado |
| M2.2.5 | `uv add anthropic` → `anthropic>=2.20.0` em `pyproject.toml` e `uv.lock`; nenhum uso no código |
| Testes | `tests/ingestion/test_text.py` (53), `tests/ingestion/test_verify.py` (25); em `tests/storage/`: `test_db.py` (20 da gravação conjunta, 10 delas casos de recusa), `test_check.py` (4 novos e 4 adaptados), `test_store.py` (1), `test_ensaio_falha.py` (1 novo e fixture adaptada) |

### Evidências (critérios da M2.2)

| Critério | Teste e resultado |
|---|---|
| `\r\n`/`\r`, NFD, BOM, vazio, só espaços, limite, substituto isolado | `test_text.py`: `test_crlf_and_cr_become_lf`, `test_nfd_becomes_nfc`, `test_bom_is_removed_from_bytes`, `test_empty_or_whitespace_only_text_is_refused`, `test_text_above_the_limit_is_refused_with_counts_and_no_text`, `test_a_lone_surrogate_is_refused_without_the_text`; 53 passam |
| Literal aceito; paráfrase, vazio, lista vazia, NFD | `test_verify.py`: `test_a_literal_excerpt_is_accepted`, `test_a_paraphrase_is_refused_by_index`, `test_an_empty_excerpt_is_refused_by_index`, `test_an_empty_excerpt_list_is_refused_as_no_excerpts`, `test_an_nfd_excerpt_against_an_nfc_text_is_accepted_after_the_normalization`; 25 passam |
| Gravação conjunta, recusa antes da transação, falha em `before_commit`, `check` | `test_db.py`: `test_add_event_with_heads_creates_the_event_the_pending_heads_and_the_triggers`, `..._refuses_before_the_transaction_and_writes_nothing` (10 casos), `..._undone_by_an_exception_in_before_commit_leaves_nothing`; `test_ensaio_falha.py`: `test_a_failure_in_the_joint_write_leaves_the_database_as_it_was`; `test_check.py`: `test_a_joint_write_leaves_no_problem_for_check`, `test_an_event_alone_after_add_event_is_reported_after_a_clean_state` |
| Mutações | 18/18 mortas (abaixo) |
| Lint, formatação, suíte, cobertura | limpos; 416 passaram; cobertura 100% |

- **Mutações:** 18 de 18 mortas; script em `C:/Users/iagoo/AppData/Local/Temp/claude/s/491103535331/scratchpad/e2/mutar_m2_2.py`. As três exigidas: (a) `event` gravado antes, em transação separada → `test_add_event_with_heads_undone_by_an_exception_in_before_commit_leaves_nothing`; (b) sem a recusa de `excerpts` vazio e (c) sem a conferência de substring → `test_add_event_with_heads_refuses_before_the_transaction_and_writes_nothing`. Extras (todas mortas): sem a recusa de `excerpt` vazio, de lista de `memory` vazia, `hook` fora da transação, `consolidated = 1`, `check` sem o novo `code`, e 9 em `text.py` e `verify.py` (CRLF, NFC, limite, BOM, só espaços, NFC do `excerpt`, `excerpt` vazio, união de `title`s, repetidos, 300 caracteres). Uma primeira rodada deixou viva a mutação de “repetidos mantidos” (código redundante); o código foi simplificado e a mutação morreu.
- **Suíte:** lint e formatação limpos; testes: 416 passaram, 8 `slow` não selecionados (os 8 do ensaio de queda passam à parte), cerca de 9 s; cobertura total 100%; módulos novos (`text.py`, `verify.py`, `errors.py`) 100%.

### Decisões de implementação e desvios

- `ruff format --check .` também confere o Markdown e já falhava no bloco de código da §5.4 do PRD (comentário alinhado e linha em branco): reformatado com `ruff format` (3 linhas, sem mudar o conteúdo).
- A fixture de `test_ensaio_falha.py` tinha um `event` avulso (sem `head`); com o novo `code` o `check` o acusaria. Ganhou o `head` “Avulso”. Em `test_check.py`, os testes que apagam o `trigger` de um `head` passaram a esperar também `event_without_trigger` (ordem e corrupção geral) ou a manter o `event` ligado a outro `head` (`head_without_trigger`).
- `source`: além de uma linha e 200 caracteres, recusa substituto isolado (o SQLite não o grava); `source` vazio é aceito (a §5.3 não o proíbe).
- `verify_memories`: `excerpt` só de espaços, se for substring, é aceito (a §5.5 só pede “não vazio”); `title` inválido ou com mais de 300 caracteres recusa a `memory` com a regra em `title_error` (sem o texto). A gravação não repete o limite de 300 (a §5.6 manda só `normalize_title`).
- `add_event_with_heads` compara `excerpt` e `text` sem normalizar e não recusa `excerpts` repetidos nem `title`s repetidos (D-E1-17).

### Pendente

- Aprovação da M2.2.
- Questão para a M2.3: a §5.5 só prevê duas formas de linha na nova tentativa (`excerpts … are not exact copies` e `no excerpts`); uma `memory` recusada só por `title` inválido não tem forma. Proposta: tratá-la como `memory N: invalid title` na mesma lista (ou descartá-la sem nova tentativa, já que o `title` é do LLM e raro).

---

## 13/12/2026 — E2: PRD v1.0 e M2.1 (reconhecimento) aprovados; D-E2-1 a D-E2-9 decididas

**Branch:** `e2/ingestion`. Commit `docs(e2): PRD da ingestion e M2.1 (reconhecimento) aprovada`, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** `.gitignore`; `.env` (só o nome da variável, valor oculto); PRD da E2 (o que foi escrito nesta sessão).

Custo real autorizado: US$ 2 (D-E2-4). Gasto da M2.1: US$ 0,0076.

O responsável: “orçamento de 2 dolares. .env adiciona com a credencial. prossiga.”

| Item | Registro |
|---|---|
| D-E2-4 (D19) | Decidida com a variante do responsável: US$ 2 para a E2 |
| D-E2-3 | Decidida com a variante do responsável: credencial no `.env` da raiz (já existia e está no `.gitignore`); o `ingest` a copia para o ambiente quando a variável falta (§5.2) |
| D-E2-1, 2, 5 a 9 | Decididas como proposta (“prossiga” depois do pedido de aprovação com as propostas) |
| M2.1 | 20 `event`s sintéticos; `effort` `low`: 61/61 `excerpts` literais na 1.ª resposta, 3,05 `memory` por `event`, US$ 0,00015 e 1,6 s por `event`; `medium`: 64/64, +19% de saída, sem ganho; *prompt* ajustado (inglês sempre; “The user”) zera os 2 desvios de `title`; achados 9 a 13 |
| Efeito no PRD | `effort` `low` (§5.4); *prompt* final e formato da nova tentativa (§5.5, refino *M2.1:* a nova tentativa devolve todas as `memory`); nenhuma decisão alterada |
| Observação | O caminho da nova tentativa não ocorreu com dados reais; fica provado pelo `FakeClient` na M2.3 e observado na M2.5 |
| PRD mãe | v1.13: situação das etapas, D19 e D20 decididas, anotações em RF-01 e RF-07 |

Próximo: M2.2 (texto, conferência literal e gravação conjunta), delegada a subagente.

---

## 13/12/2026 — E2: PRD Ingestion (rascunho)

**Branch:** `e2/ingestion` criada a partir de `feat/memoria-llm`. Sem commit: o PRD vai para o git
com a aprovação da M2.1.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skills `prd-etapas` (SKILL.md,
`modelo-prd-etapa.md`, `modelo-worklog.md`) e `claude-api` (README do Python, saída estruturada);
`WORKLOG.md` (entrada de encerramento da E1); PRD mãe (§1 a §16); PRD da E1 (trechos sobre a E2,
riscos); `storage/db.py`, `storage/store.py`, `storage/check.py` (cabeçalho e `CODES`), `cli.py`,
`config.py`, `pyproject.toml`.

Nenhum custo real: nenhuma chamada à API.

O responsável: “implemente e2”.

### Entregue
- `docs/PRDs/PRD-E2-ingestion.md` v0.1: objetivo, 8 achados sem custo, escopo, especificação (§5.1
  a §5.10), rastreabilidade, 5 milestones (M2.1 reconhecimento com custo real; M2.2 texto,
  conferência e gravação conjunta; M2.3 cliente LLM e extração; M2.4 CLI e documentação; M2.5
  ensaio real e encerramento), Definition of Done, D-E2-1 a D-E2-9 propostas.
- PRD mãe v1.12: situação das etapas (“PRD em rascunho”); D19 → D-E2-4, D20 → D-E2-5.

### Medições que sustentam o PRD (`<rascunho>/e2/medir.py`; ambiente virtual descartável para o SDK)
- Achado 1: 1 `add_event` + 3 `create_head` = 16,8 ms por `event`.
- Achado 2: `event` sem `trigger` não é acusado pelo `check` (nenhum dos 8 `code`s).
- Achado 3: `create_head` aceita `trigger` com `excerpts = []`.
- Achados 4 e 5: `excerpt` com `\r` é aceito pelo armazenamento; NFD não é substring de NFC.
- Achado 6: `anthropic` 2.20.0, 16 pacotes, 31 MB; `messages.parse`, `output_config`, `max_retries`.
- Achado 7: Haiku 5.5 a US$ 0,10/0,50 por milhão de *tokens*; ≈ US$ 0,001 por `event` estimado.
- Achado 8: sem `ANTHROPIC_API_KEY` e sem `ant` nesta máquina.

### Pendências e observações
- Aprovação do PRD; decisões D-E2-1 a D-E2-9 (D-E2-4, orçamento, e a credencial configurada são
  necessárias antes da M2.1).
- Nenhum código da E2 antes da aprovação (`verificar_portao.py --etapa E2`: ver saída na
  revisão desta tarefa).

---

## 13/12/2026 — E1 concluída: M1.8 aprovada, merge e tag `e1-armazenamento`

**Branch:** `e1/armazenamento` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do
encerramento); Status, M1.8 e §8 do PRD da E1; lista de entradas do WORKLOG.

O responsável: “aprovado, pode fazer o merge e a tag”.

| Item | Registro |
|---|---|
| M1.8 | Aprovada pelo responsável; M1.7 substituída pela M1.8 (não aprovada, registro em `1035e5c`) |
| Definition of Done | Assinada; itens marcados com evidência (segredos: 0 `*.db`, 0 `heads/`, 0 chave com valor no histórico; `pyproject.toml`, `uv.lock` e `.gitignore` intocados) |
| PRDs | Status do PRD da E1 (“E1 concluída”); PRD mãe v1.11: cabeçalho, histórico e situação das etapas |
| Merge e tag | Aprovação `2936b08`; merge `--no-ff` `0fd42a0` em `feat/memoria-llm`; tag anotada `e1-armazenamento` no merge; `e1/armazenamento` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `storage/` com 449 instruções e 320 testes (eram ≈ 2.100 linhas e 1.067 testes); `head`s no SQLite, uma transação por gravação, `check` com 8 `code`s |

Entradas da E1: [docs/worklog/WORKLOG-E1-armazenamento.md](docs/worklog/WORKLOG-E1-armazenamento.md).

Próximo: PRD da E2 (Ingestion), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E1: nenhum. Observação: as entradas da E0 continuam neste arquivo (o encerramento da
E0 não as arquivou); arquivá-las fica a critério do responsável.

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
