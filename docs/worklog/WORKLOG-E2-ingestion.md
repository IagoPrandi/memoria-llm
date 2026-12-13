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

