# WORKLOG

Registro das tarefas concluídas no projeto, da mais recente para a mais antiga.

---

## 18/12/2026 — E11 concluída: M11.6 aprovada, merge e tag `e11-rag-comparacao`

**Branch:** `e11/rag-comparacao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `PRD-E11-rag-comparacao.md` (§7 M11.6, §8), `PRD_memoria-llm.md` (cabeçalho, §13.4), `modelo-worklog.md` (§5).

O responsável: “sim” (assina a Definition of Done, depois do pedido de aprovação da M11.6).

Entradas da E11: [docs/worklog/WORKLOG-E11-rag-comparacao.md](docs/worklog/WORKLOG-E11-rag-comparacao.md).

| Item | Registro |
|---|---|
| M11.6 | Aprovada com a M11.6.1 e a M11.6.2 pendentes, sem autorização (rodada em Sonnet, D-E11-12) |
| Definition of Done | Assinada; suíte completa 1.533 aprovados (87 s, cobertura 99,62%); busca literal das duas chaves no `git log --all -p`, no repositório e nas pastas da rodada: 0 |
| Resultado | 43 perguntas inéditas do `longmemeval_m` (170 sessões, `consolidation` em Haiku): memória (`agent_checked`) 39 × `rag` 33 (6 pares discordantes, todos a favor da memória, p = 0,031), `flat_dated` 32 |
| PRDs | Status do PRD da E11 (“E11 concluída”); cabeçalho, situação das etapas, desvios e histórico v1.80 do PRD mãe |
| Merge e tag | Merge `--no-ff` `ea7a394` em `feat/memoria-llm`; tag anotada `e11-rag-comparacao` no merge; `e11/rag-comparacao` avançada até `feat/memoria-llm`; sem push (não pedido) |
| CI | Não há (D23) |

Pendente da E11: rodada em Sonnet (D-E11-12); sessão sem fato do usuário derruba a pergunta no `eval` (achado 23); `eval` sem espera do `retry-after` (achado 24); busca do agente e regra da conferência (`gpt4_8279ba03`, `71017277`).

---

## 16/12/2026 — E10: defeito das janelas de console corrigido (`fix`)

**Branch:** `e10/uso-local`. Commit `46d19cb` (`fix(e10)`), por subagente novo (Sonnet, esforço medium: defeito com causa medida).

**Documentos abertos antes da tarefa:** `hooks.py` (linhas 39–69); `claude-code.jsonl` real.

O responsável: “reiniciei. ao abrir, diversas janelas de terminal abriram. era um comportamento esperado? justifique”.

| Item | Registro |
|---|---|
| Causa | O disparo com `DETACHED_PROCESS` fazia o lançador `.venv/Scripts/python.exe` abrir um console novo e visível a cada `SessionStart` (prova no rascunho: `spawntest.py`, `console=True visible=True`; com `CREATE_NO_WINDOW`, sem console) |
| Correção | `CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP | CREATE_BREAKAWAY_FROM_JOB`; teste de regressão das flags e teste real no Windows sem console (`test_processo_de_fundo_do_venv_nao_abre_janela_visivel`); mutação morta |
| Sobrevivência | `claude -p` no rascunho (`home_fix`, modelo inválido): `recovery` e `session-end` `failed`/`LLMError` gravados depois do fim do Claude Code |
| Suíte | Reexecutada: 1408 passaram, 14 desmarcados, 60,7 s; `hooks.py` 96% |
| Uso real | Registro real depois do reinício: 3 linhas `recovery` às 13:16 (uma por sessão aberta), a primeira só marcou (D-E10-2) |
| `README.md` | Alterado às 10:19 por outra sessão (seção “Memória global no Claude Code (E10)” e passo 6 da instalação); fora deste commit, aguardando o responsável |

Desvio da M10.3 (achado 17 dizia “sobrevive”, mas não media a janela): registrado aqui; regra da §5.3 inalterada.

---

## 16/12/2026 — E10: M10.6 — instalação real (M10.6.1)

**Branch:** `e10/uso-local`. Commit `docs(e10): M10.6.1 instalação real`.

**Documentos abertos antes da tarefa:** `~/.claude/settings.json` (chaves e `permissions`; cópia anterior no rascunho, `e10m1/settings.backup.json`).

O responsável: “sim, pode instalar”.

| Passo | Resultado |
|---|---|
| Pasta de dados | `C:\Users\iagoo\llm-memory-data`, fora de repositórios; `LLM_MEMORY_HOME` de usuário por `setx` |
| Plugin | `claude plugin marketplace add <repo>/claude-code`; `claude plugin install llm-memory@llm-memory-local --scope user`: instalado e habilitado |
| Permissões (D-E10-13) | `permissions.allow` com as 4 ferramentas de leitura do `memoria`; nada mais mudou no `settings.json` |
| Conferência | Sessão `claude -p` curta no rascunho: `recovery` só marcou (0 sessões, D-E10-2); `session-end` `recorded` (1 `event`, 1 `memory`, `source` `claude-code:<sessão>:32`); `llm-memory check` 0 |
| Gasto | Uma extração e uma consolidação de 36 caracteres (centavos de centavo) |

Observação: a `memory` da conferência (“The user asked the assistant to reply only with ok.”) era ruído. O responsável: “apague a pasta de dados e comece limpo”: `memory.db`, `claude-code.jsonl` e `claude-code.lock` apagados; a pasta ficou, vazia. A primeira `SessionStart` depois do reinício marca a recuperação de novo (D-E10-2).

### Pendente
- Reiniciar o VS Code e o Claude Code para carregar a variável e o plugin.
- Uso real de 3 dias úteis (M10.6.2), registro lido ao fim de cada dia; medições (M10.6.3); suíte inteira, PRD mãe e DoD (M10.6.4).

---
## 16/12/2026 — E10: M10.5 (skill, pacote e documentação operacional) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M10.5 é intermediário |
| Subagente | `effort` medium: especificação fechada (arquivos gerados, documentação) |
| Tudo atendido | M10.5.1 a M10.5.3 e os 3 critérios com teste ou seção nomeados |
| Suíte limpa | Reexecutada: 1407 passaram, 14 desmarcados, 55,8 s; cobertura total 99%, `package.py` 95%; códigos de saída da skill conferidos com `cli.py`; pacote sem chave nem caminho da máquina |
| Nada a decidir | Nenhuma D-E10 aberta. Questões do subagente (tempo do `uv run` no `SessionEnd`, já medido em 0,32–0,41 s na M10.3; pasta do repositório na skill) vão às medições da M10.6 |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M10.5`: sem `FALHA` |
| Publicação | Commits `c981ad5` (código) e o de documentação, sem push (não pedido) |

**Branch:** `e10/uso-local`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos:** PRD E10 (§5.5, §5.6, §10, M10.5), `package.py`, `hooks.py`, `cli.py`, `registry.py`, README.

**Implementação** (subagente Sonnet, esforço medium): `package.py` gera o pacote inteiro em `claude-code/`; `cli.py` ganha o *epilog* do `claude-code`; README ganha a seção "Uso no Claude Code".

| Submilestone | Estado |
|---|---|
| M10.5.1 skill `memoria` | entregue (`skills/memoria/SKILL.md`, em inglês; gatilhos em português e inglês) |
| M10.5.2 pacote global | entregue (marketplace, `plugin.json`, `hooks.json`, `.mcp.json`, agente, skill) |
| M10.5.3 README | entregue (instalação, o que é gravado, registro, custo, riscos, desinstalar, regenerar) |

**Evidências por critério**
- Pacote regenerado idêntico ao versionado: `test_pacote_versionado_e_igual_ao_gerado` (6 arquivos, bytes; nada além do gerado); sem `ANTHROPIC_API_KEY=`, `sk-ant` nem caminho da máquina: `test_pacote_nao_contem_chave_da_api_nem_caminho_da_maquina`.
- `--help` e README: `test_help_do_claude_code_cita_acoes_e_o_aviso_dos_segredos`; README lista os comandos novos e os riscos da §10.
- Suíte rápida: 1407 passed; cobertura total 99%, `package.py` 95%; ruff check e format limpos.

**Ensaio de fumaça** (plano do Claude Code, `--plugin-dir`, cópia do `home6` com 33 `head`s, modelo de extração inválido)
- Resposta: "US$ 2" (memória 21, `event` 4). A primeira delegação falhou por MCP ainda não conectado (achado 21); o agente principal tentou de novo na mesma execução e funcionou.
- `CHECK`: na transcrição do subagente, o texto "Before I accept it, check your answer" chegou como instrução de usuário (linha 25) logo depois do bloqueio do `SubagentStop`.
- Contexto: `additionalContext` "Today is 2026-12-16. The memory has 33 heads."
- Registro `claude-code.jsonl`: `recovery`/`nothing_new` (0 sessões; só marcou) e `session-end`/`failed` com `code` `LLMError`, sem texto.

**`plugin validate`:** `claude-code/llm-memory` e `claude-code` passam (a pasta do plugin só avisa de ícone e licença do diretório; o marketplace pediu `description`, acrescentada). `marketplace add`, `install --scope user`, `list` e `uninstall` testados com `CLAUDE_CONFIG_DIR` do rascunho; a configuração real não foi tocada.

**Decisões e desvios**
- Marketplace com `owner` e `author` genéricos (`llm-memory`), sem nome nem e-mail de pessoa.
- `llm-memory-hook` com evento inválido ou sem argumento já imprime o uso e sai 0 (regra "hook sempre sai 0"); mantido.
- Os comandos usam `uv run`, que acrescenta tempo de partida ao `SessionEnd` (limite de 1,5 s): o ensaio gravou a linha `session-end`, mas o tempo fica para a M10.6.
- README: o pacote não traz o ícone nem a licença que o `validate` sugere para o diretório oficial; não se aplica ao uso local.

### Pendente

- Nenhuma. Próximo: M10.6 (instalação real e uso por 3 dias úteis), que precisa do responsável.

---

## 16/12/2026 — E10: M10.4 (leitura e conferência pelo subagente) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 1 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M10.4 é intermediário |
| Subagente | `effort` medium: especificação fechada (arquivo gerado, regras do hook) |
| Tudo atendido | M10.4.1, M10.4.2 e os 4 critérios com teste nomeado |
| Suíte limpa | Reexecutada: 1401 passaram, 14 desmarcados, 60,4 s; cobertura total 99%, `hooks.py` 96%; `subagent-stop` real sem `LLM_MEMORY_HOME` imprime o bloqueio; mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E10 aberta. Correção da revisão: bloqueio sem depender de `LLM_MEMORY_HOME` (RF-29). Refinos `*M10.4:*`: `CHECK` leve em `texts.py`; segundo término por `stop_hook_active` |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M10.4`: sem `FALHA` |
| Publicação | Commits `406654e` (código), `55e1e51` (entrega do subagente, commitada por engano antes das marcações) e o das marcações de aprovação, sem push (não pedido) |

**Branch:** `e10/uso-local`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** PRD da E10 (§5.4, achados 9 a 11, 15 e 16, M10.4, D-E10-10, D-E10-12); `harness.py` (`SYSTEM`, `SEARCH_INSTRUCTIONS`, `CHECK`, `LIST_LIMIT`); `claude_code/hooks.py`; `storage/db.py` (abertura só de leitura); `teste.md` do rascunho da M10.1.

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M10.4.1 | `claude_code/package.py` (`agent_markdown`, `write_package`, `python -m llm_memory.claude_code.package`) e `claude-code/llm-memory/agents/memoria.md` gerado |
| M10.4.2 | `hooks.py`: eventos `subagent-start` (data e contagem) e `subagent-stop` (`CHECK` no primeiro término); `claude_code/texts.py` com o `CHECK` leve |
| Testes | `test_agent_package.py` (4) e 7 testes novos em `test_hooks.py` |

### Evidências (critérios da M10.4)

| Critério | Teste e resultado |
|---|---|
| Corpo com `SYSTEM` e `SEARCH_INSTRUCTIONS` literais; `reason` = `CHECK` | `test_corpo_contem_system_e_search_instructions_literais`, `test_check_leve_e_igual_ao_do_harness`: passam |
| Primeiro término bloqueia, segundo libera; outro `agent_type` livre | `test_primeiro_termino_bloqueia_com_o_check_e_o_segundo_libera`, `test_outro_agent_type_nunca_e_bloqueado_nem_recebe_contexto`: passam |
| `tools` sem `ingest_event` | `test_tools_sao_so_as_quatro_de_leitura_sem_ingest_event`: passa |
| Lint, formatação, suíte, cobertura | ver abaixo |

- **Mutações:** 4/4 mortas (`<rascunho>/mutacoes_m10_4.json` e `mutacoes_m10_4b.json`): ignorar `stop_hook_active`, bloquear qualquer `agent_type`, `ingest_event` nas `tools`, exigir `home` antes do bloqueio do `subagent-stop` (rodada 1).
- **Suíte:** lint e formatação limpos; 1401 passaram, 14 desmarcados, 54,5 s; cobertura total 99%; `package.py` 92%, `hooks.py` 96%.
- **Tempo do hook** (`uv run llm-memory-hook subagent-stop` com entrada real): 291, 225 e 280 ms.

### Decisões de implementação e desvios

- `test_agent_package.py` no lugar de `test_package.py`: já existe `tests/test_package.py` e o *pytest* (sem `__init__.py`) recusa dois módulos de mesmo nome.
- O segundo término é reconhecido só por `stop_hook_active: true` (M10.1, achado 15); sem estado em arquivo, vale por `agent_id` sem guardá-lo.
- `subagent-start` abre o banco só para leitura (`Database.open(write=False)`), sem importar `read`; sem banco, conta 0 e nada é criado. `hooks.py` passa a importar `storage` (leve, teste de `import` passa).
- `CHECK` repetido em `texts.py` porque o hook não pode importar o `harness`; teste prova a igualdade.
- `subagent-*` não exigem `transcript_path` na entrada; falha (JSON inválido, banco ilegível) segue a regra do `hooks.py`: registro `failed`, `stderr`, saída 0. Sem `LLM_MEMORY_HOME`, o `subagent-start` avisa em `stderr` e sai 0; o `subagent-stop` bloqueia mesmo assim (corrigido na revisão, RF-29: o `CHECK` não depende da pasta; `test_subagent_stop_sem_a_pasta_de_dados_ainda_bloqueia_com_o_check`).

### Pendente

- Nenhuma. Próximo: M10.5 (skill, pacote e documentação operacional).

---
## 16/12/2026 — E10: M10.3 (gravação pelos hooks) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M10.3 é intermediário |
| Subagente | `effort` high: concorrência (trava) e integridade dos dados gravados |
| Tudo atendido | M10.3.1 a M10.3.3 e os 5 critérios com teste nomeado |
| Suíte limpa | Reexecutada: 1388 passaram, 14 desmarcados, 71,1 s; cobertura total 99%, `record.py` 96%, `hooks.py` 95%; teste lento dos dois processos passou (14,3 s); mutações 4/4 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E10 aberta. Refinos `*M10.3:*` sem mudar regra: `claude-code recover`; código 6 com `pending` (como o `ingest`); marca da recuperação só avança sem falha; consolidação depois de cada trecho |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M10.3`: sem `FALHA` |
| Publicação | Commits `fd28c89` (código) e o de documentação, sem push (não pedido) |

**Branch:** `e10/uso-local`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** PRD da E10 (§5.1, §5.3, §5.6, M10.3, D-E10-2, D-E10-5 a D-E10-8, D-E10-12, D-E10-14); `cli.py` (`run_ingest`, `run_consolidate`); `storage/db.py` (conexão de leitura); `serve_with_fakes.py`; `spawn.py` e `hook.py` do rascunho da M10.1.

**Implementação:** subagente Sonnet (esforço high), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M10.3.1 | `claude_code/record.py` (trava `claude-code.lock`, posição = maior entre `source`s e linhas `no_memory`, `ingest` por trecho, `consolidate_pending`) e `registry.py` (registro `claude-code.jsonl`, só biblioteca padrão) |
| M10.3.2 | `claude_code/hooks.py` + `llm-memory-hook` em `[project.scripts]`; `llm-memory claude-code record` na `cli.py` (só acréscimo) |
| M10.3.3 | `recover` (`claude-code recover <pasta>`): primeira vez só marca; depois grava as transcrições alteradas e consolida o `pending` (`periodic`) |
| Testes | `test_record.py` (13), `test_hooks.py` (13), `test_cli_claude_code.py` (6); ajuste de `tests/test_cli.py` (script novo em `pyproject.toml`) e `row` de `test_transcript.py` movido para `transcripts.py` |

### Evidências (critérios da M10.3)

| Critério | Teste e resultado |
|---|---|
| Duas gravações sem turno novo: sem API nem `event` | `test_segunda_gravacao_sem_turno_novo_nao_chama_a_api_nem_cria_event` e `test_trecho_sem_memory_valida_deixa_a_posicao_no_registro` (cliente que falha se chamado): passam |
| Dois processos ao mesmo tempo | `test_dois_processos_gravando_a_mesma_transcricao_terminam_sem_event_duplicado` (`slow`, ≈ 7 s): ambos 0, um `event`; `test_trava_segura_…` prova a trava na unidade |
| Falha da API ou formato desconhecido, sem texto; hook sai 0 | `test_falha_da_api_vai_ao_registro_sem_texto_da_conversa`, `test_formato_desconhecido_vai_ao_registro_com_tipo_e_linha_sem_texto`, `test_entrada_invalida_vai_ao_registro_e_o_hook_sai_com_zero`, `test_sem_home_…`: passam |
| Mutações | 4/4 mortas |
| Lint, formatação, suíte, cobertura | ver abaixo |

- **Mutações:** 4/4 mortas (lista em `<rascunho>/mutacoes_m10_3.json`; saída em `saida_mutacoes_m10_3.txt`).
- **Suíte:** lint e formatação limpos; testes: 1388 passaram, 14 desmarcados, 72 s; cobertura total 99%; `record.py` 96%, `hooks.py` 95%. Tempo do hook (`llm-memory-hook session-end` com entrada real, medido): 321 e 410 ms com `uv run`; 259 e 296 ms pelo executável do ambiente. O processo disparado saiu com `nothing_new` no registro.

### Decisões de implementação e desvios

- `record_transcript` recebe `Config` (e `client_factory`), não só `home`: precisa dos modelos. Os clientes só são criados quando há trecho novo.
- O registro vive em `registry.py` (módulo à parte, só biblioteca padrão) porque os hooks também escrevem nele. Os hooks não importam `storage` (não precisam).
- Linhas do `recover` por sessão levam `event: session-start`; a linha `recovery` é só o resumo (é a marca). Marca = hora de início; com falha em alguma transcrição a linha `recovery` sai `failed` e a marca não avança (refino proposto, para não perder a nova tentativa).
- Saídas da CLI: 6 quando sobra `pending` (como o `ingest`); 1 em falha. `OSError` (transcrição ilegível, pasta ausente) conta como falha esperada, além das cinco da especificação, e `RegistryError` (linha ilegível no registro) é nova.
- Consolidação por trecho (cada `ingest` é seguido de `consolidate_pending`), para não deixar `pending` se o trecho seguinte falhar.

### Pendente

- Nenhuma. Próximo: M10.4 (leitura e conferência pelo subagente).

---


## 16/12/2026 — E10: D-E10-14 decidida

**Branch:** `e10/uso-local`. Commit `docs(e10): D-E10-14 decidida — posição de trecho sem memory no registro`.

**Documentos abertos antes da tarefa:** `ingestion/ingest.py` (docstring: nada é gravado sem `memory` válida); PRD da E10 (§5.3, M10.3).

O responsável: “explique melhor” e, depois da explicação, “concordo com A, pode seguir”.

| Item | Registro |
|---|---|
| D-E10-14 | Opção A: linha `no_memory` no registro da integração com `session_id` e última linha; posição = maior entre `source`s e essas linhas; propagada à §5.3 |
| Motivo | Sem isso, o critério 1 da M10.3 falharia em trechos sem `memory` (nova chamada à API a cada tentativa) |

Próximo: M10.3, delegada a subagente novo.

---

## 16/12/2026 — E10: M10.2 (conversor da transcrição) — entregue e aprovada por critérios

**Aprovação por critérios** (orquestrador; 0 rodada de correção do subagente).

| Condição (SKILL.md §3) | Conferência do orquestrador |
|---|---|
| Milestone elegível | M10.2 é intermediário |
| Subagente | `effort` medium: especificação fechada no PRD (formato e filtro) |
| Tudo atendido | M10.2.1, M10.2.2 e os 4 critérios com teste ou comando nomeado |
| Suíte limpa | Reexecutada: 1357 passaram, 13 desmarcados, 72,8 s; cobertura total 100%, `transcript.py` 100%; mutações 3/3 mortas (relatado pelo subagente) |
| Nada a decidir | Nenhuma D-E10 aberta. Turno único acima de 200 mil → erro: refino `*M10.2:*` (princípio 3; caso não coberto pelo PRD). Tipo de linha desconhecido ignorado: refino `*M10.2:*`. Escolhas menores (linha em branco, `local-command-stderr`, papéis) sem mudar regra |
| Documentos consistentes | `verificar_prd.py` e `verificar_portao.py --milestone M10.2`: sem `FALHA` |
| Publicação | Commits `8bf5bfe` (código) e o de documentação, sem push (não pedido) |

**Branch:** `e10/uso-local`. Commits de código e de documentação, sem push (não pedido).

**Documentos abertos antes da tarefa:** PRD da E10 (§5.2, M10.2, D-E10-3 a D-E10-6); `full_session_text` em `evaluation/dataset.py`; `conv.py` do rascunho da M10.1 (regras das marcas).

**Implementação:** subagente Sonnet (esforço medium), por delegação do orquestrador; aguarda a revisão dele.

| Submilestone | Entregue |
|---|---|
| M10.2.1 | `src/llm_memory/claude_code/transcript.py`: `read_turns`, `chunks`, `TranscriptError`; só biblioteca padrão e `MAX_EVENT_CHARS` (sem `anthropic` no import) |
| M10.2.2 | Fixtures sintéticas geradas em `tmp_path` (27 tipos de linha, todos os tipos de bloco, `isMeta`, `isSidechain`, 11 marcas injetadas, `pasted_content`, `chunk`, turno vazio); nenhuma transcrição real |
| Testes | `tests/claude_code/test_transcript.py` (32 testes) |

### Evidências (critérios da M10.2)

| Critério | Teste e resultado |
|---|---|
| Saída retira `tool_use`, `tool_result`, `thinking`, `image`, `isMeta`, `isSidechain` e as marcas | `test_retira_saida_de_ferramenta_e_raciocinio`, `test_ignora_meta_e_subagente`, `test_retira_marca_injetada_com_o_conteudo`: passam |
| Bloco desconhecido é erro com o tipo na mensagem | `test_bloco_desconhecido_e_erro_com_tipo_e_linha`: passa (mensagem com tipo e linha, sem conteúdo) |
| Só turnos novos; corte na fronteira de turno | `test_trecho_a_partir_da_linha_devolve_so_turnos_novos`, `test_corte_acima_do_limite_na_fronteira_de_turno`: passam |
| Lint, formatação, suíte rápida, cobertura ≥ 90% | ruff e format limpos; 1357 passaram, 13 desmarcados |

- **Mutações:** 3/3 mortas (lista em `C:/Users/iagoo/AppData/Local/Temp/claude/s/822444562923/scratchpad/e10m1/mutacoes_m10_2.json`).
- **Suíte:** lint e formatação limpos; testes: 1357 passaram, 13 desmarcados, 68 s; cobertura total 100%; `claude_code/transcript.py` 100%.

### Decisões de implementação e desvios

- Turno único acima de 200.000 caracteres: `TranscriptError` com a linha (o PRD não cobre; proposta: manter, pois cortar no meio da fala quebraria a fronteira de turno; alternativa a decidir na M10.3).
- Tipo de linha desconhecido é ignorado, sem lista fechada (nota `*M10.2:*` na §5.2).
- Linha em branco no JSONL é pulada (conta na numeração); linha `user`/`assistant` sem `message.content` ou com bloco `text` sem texto é erro.
- Blocos `document`, `redacted_thinking`, `server_tool_use` e `web_search_tool_result` aceitos e retirados; `stderr` incluído em `local-command-*`.

### Pendente

- Nenhuma. Próximo: M10.3 (gravação pelos hooks), delegada a subagente novo.

---

## 16/12/2026 — E10: PRD v1.1 e M10.1 aprovados

**Branch:** `e10/uso-local`. Commit `docs(e10): PRD da uso-local e M10.1 (reconhecimento) aprovada`, sem push (D23).

**Documentos abertos antes da tarefa:** entrada anterior deste WORKLOG; PRD da E10 (já no contexto).

O responsável: “aprovo”.

| Item | Registro |
|---|---|
| M10.1 | Aprovada; todos os submilestones e critérios marcados |
| D-E10-12 | Decidida: `llm-memory-hook <evento>` como entrada leve; propagada à §5.1 |
| D-E10-13 | Decidida: só as 4 ferramentas de leitura liberadas; propagada à §5.5 |
| D-E10-3 | Variante decidida: `scheduled-task` retirada com o conteúdo; propagada à §5.2 |
| Portão | Aberto |

Próximo: M10.2 (conversor), por subagente.

---

## 16/12/2026 — E10: M10.1 (reconhecimento) — entregue

**Branch:** `e10/uso-local`. Sem commit: aguarda aprovação (a aprovação da M10.1 abre o portão).

**Documentos abertos antes da tarefa:** skill prd-etapas (`SKILL.md`, `modelo-worklog.md` §2, cabeçalho de `aplicar_lote.py`); PRD da E10 (inteiro); entrada anterior deste WORKLOG; `cli.py`, `config.py`, `llm.py`, `evaluation/pricing.py`, `harness.py` (trechos).

O responsável: “implemente e10”.

**Execução:** orquestrador (a M10.1 não é delegada). Claude Code 2.1.347 em `-p` (plano do Claude Code, sem a chave da API); tudo no rascunho `e10m1/`.

| Submilestone | Resultado |
|---|---|
| M10.1.1 `SubagentStop` | Bloqueio uma vez, resposta reescrita, segundo término com `stop_hook_active: true` liberado; o agente principal recebe só o relatório final (achado 15) |
| M10.1.2 `SubagentStart` | Data e contagem chegam pelo `additionalContext`; num plugin, `agent_type` = `<plugin>:<agente>` (achado 16) |
| M10.1.3 `SessionEnd`/`PreCompact` | Filho destacado sobrevive em 4 de 4; hook 25–38 ms; teto de 1,5 s confirmado (1 s termina, 3 s “Hook cancelled”); `llm-memory --help` 4,9–5,7 s por `import anthropic` (achados 17 e 18) |
| M10.1.4 Plugin | Subagente, skill, hooks e MCP num projeto vazio; `list_heads` do `serve` real chamado pelo subagente; marketplace local instalado e removido num `CLAUDE_CONFIG_DIR` isolado; permissão das ferramentas MCP necessária; MCP leva ≈ 5 s para conectar (achados 19 a 21) |
| M10.1.5 Conversor | 225 transcrições, 0 erros; mediana 10,1 mil, p90 40,0 mil, máximo 169,7 mil, 0 acima de 200 mil; `scheduled-task` 22 restantes (achado 23) |
| M10.1.6 Medição paga | 5 sessões, 33 `memory`s, US$ 0,0554; 17 do responsável, 16 do assistente, 2 de conhecimento geral; 1 `title` infiel em 7; 3 perguntas pelo `ask`, 3 corretas segundo a memória, US$ 0,1707 (achados 24 e 25) |
| M10.1.7 PRD | §2.3 (achados 15–25), anotações `*M10.1:*` em §5.1, §5.4, §5.6; D-E10-12, D-E10-13, variante de D-E10-3; riscos |

### Evidências (critérios da M10.1)

| Critério | Resultado |
|---|---|
| Achados 8–11 confirmados ou corrigidos | 9, 10 e 11 confirmados; 8 confirmado no fim de sessão e corrigido no tempo de partida da CLI → D-E10-12 proposta antes da M10.2 |
| Gasto dentro de D-E10-1 | US$ 0,2261 de 0,30 (gravação 0,0554 + `ask` 0,1707) |
| Nada real no repositório | `git status` sem arquivo novo; bancos e saídas no rascunho |

### Pendente

- Aprovação da M10.1 (e, com ela, do PRD ajustado).
- D-E10-12 (entrada dos hooks; necessária na M10.3), D-E10-13 (permissões; M10.5) e a variante de D-E10-3 (`scheduled-task`; M10.2).

---

## 16/12/2026 — E10: PRD v1.0 aprovado

**Branch:** `e10/uso-local`. Commit do PRD, do README e do `.gitignore`, sem push (sem remoto, D23).

**Documentos abertos antes da tarefa:** skill prd-etapas (Portão, §4); PRD da E10 (Status, §9); entrada anterior deste WORKLOG.

O responsável: “aprovado, inclua o README e deixe .claude fora do git”.

| Item | Registro |
|---|---|
| PRD | v1.0 aprovado; D-E10-1 a D-E10-11 decididas com as propostas (D19: US$ 0,30 na M10.1, US$ 1,50 na M10.6; D22: meta em D-E10-11; sem importar as sessões antigas; plugin local; `maxTurns: 10`, desvio do RF-29 aceito) |
| README | Entra no git (antes fora, decisão anterior do responsável revista) |
| `.claude/` | Fora do git: `.claude/` no `.gitignore` |
| Portão | Continua fechado até a aprovação da M10.1 (a aprovação da M10.1 é a do reconhecimento) |

Próximo: M10.1 (reconhecimento), com o orquestrador.

---

## 16/12/2026 — E10: PRD uso local (rascunho)

**Branch:** `e10/uso-local` criada a partir de `feat/memoria-llm`. Sem commit: aguarda aprovação.

**Documentos abertos antes da tarefa:** `CLAUDE.md`; skill prd-etapas (`SKILL.md`, `modelo-prd-etapa.md`, `modelo-worklog.md` §1 e §6); `WORKLOG.md` (entradas de 15/12/2026); PRD mãe (cabeçalho, §3, §7.4, §7.5, §8, §13.1, §13.4, §15); PRD da E9 (cabeçalho e §1); `harness.py`, `mcp_server.py`, `config.py`, `ingestion/text.py`, `storage/db.py` (trechos); documentação oficial do Claude Code (hooks, subagentes, MCP, skills, sessões).

Nenhum custo real: só contagens das transcrições locais.

O responsável: “das 11 etapas que você trouxe, remova esquecimento. as falas do assistente entram, mas saídas de ferramentas não. a memória é global.” e “sim, escreva o PRD da E10”.

### Entregue
- `docs/PRDs/PRD-E10-uso-local.md` v0.1: objetivo, 14 achados, escopo, especificação (conversor, gravação por hooks, subagente `memoria`, skill, pacote), 6 milestones (M10.1 a M10.6), 11 decisões propostas.
- PRD mãe v1.61: cabeçalho, histórico, E10 em §13.1 e §13.4 (“PRD em rascunho”); D19 → D-E10-1, D22 → D-E10-11.

### Medições que sustentam o PRD (scripts descartáveis no rascunho: `e10/keys.py`, `e10/sizes.py`)
- 563 transcrições, 344 de subagentes; 219 sessões principais com fala do usuário.
- Caracteres: `tool_result` 84,6%, `tool_use` 11,0%, assistente 3,2%, usuário 0,9%, raciocínio 0,3%.
- Usuário + assistente por sessão: mediana 10,6 mil, p90 46,7 mil, máximo 170 mil; 0 acima de 200 mil; total ≈ 1,36 milhão de *tokens*.
- Documentação: `SubagentStop` com `block` devolve o `reason` ao subagente; subagente recebe só o próprio *prompt*; `SessionEnd` com 1,5 s; contexto por hook até 10.000 caracteres; formato da transcrição interno; transcrições apagadas em 30 dias.

### Pendências e observações
- Aprovação do PRD; decisões D-E10-1 a D-E10-11 (D-E10-1 e D-E10-9 necessárias na M10.1).
- Nenhum código da E10 antes da aprovação.

---

## 15/12/2026 — E9 concluída: M9.7 aprovada, merge e tag `e9-escala`

**Branch:** `e9/escala` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; M9.7 e §8 do PRD da E9; cabeçalho e §13.4 do PRD mãe.

O responsável: “aceito o desvio, aprovo a M9.7 e autorizo o encerramento”.

| Item | Registro |
|---|---|
| M9.7 | Aprovada: 3 perguntas do `longmemeval_m` (170 sessões); `agent_checked` 3 × `compacted` 2 × `raw_truncated` 0 × `flat_dated` 3; meta (a) 1,27 e 1,45; desvio aceito na meta (b) (34,0 mil *tokens* em `4f54b7c9`) |
| Definition of Done | Assinada; itens marcados com evidência; credencial 0 ocorrências; *hash* do dataset inalterado |
| PRDs | Status do PRD E9 (“E9 concluída”); PRD mãe v1.60: situação das etapas, resultado, lições e desvios da E9 |
| Merge e tag | Aprovação `5b9b720`; merge `--no-ff` `4471a7b` em `feat/memoria-llm`; tag anotada `e9-escala` no merge; `e9/escala` avançada até `feat/memoria-llm`; sem push (sem remoto, D23) |
| Gasto real da E9 | ≈ US$ 11,01 (D19): M9.1.4 0,02; piloto 3,78; M9.7.2 7,21 |

Entradas da E9: [docs/worklog/WORKLOG-E9-escala.md](docs/worklog/WORKLOG-E9-escala.md).

Pendente: `README.md` fora do git (decisão do responsável); PRD da E9 com 53 KB (acima de 50 KB).

Próximo: a definir pelo responsável (candidatos: `consolidation` medida com e sem, num conjunto com muitas atualizações do mesmo fato; extração sem as falas do assistente); uma nova etapa começa pelo PRD, aprovado antes de qualquer código.

---

## 15/12/2026 — Teste descartável: MemoryAgentBench, fase 2 (respostas)

**Branch:** `feat/memoria-llm`. Nenhum código no repositório; script e saídas no rascunho (`mab/answer_phase2.py`, `out_phase2/`); banco da fase 1 só lido. Registro refeito (ver a fase 1).

**Custo real autorizado:** “autorizo a fase 2 com 10 perguntas e teto de US$ 4,00”.

| Item | Registro |
|---|---|
| Perguntas | 10 inéditas, na ordem do arquivo: `eeda8a6d`, `2ce6a0f2` (*multi-session*); `gpt4_385a5000`, `gpt4_4edbafa2`, `8c18457d`, `gpt4_85da3956`, `gpt4_78cf46a3` (*temporal-reasoning*); `15745da0`, `7527f7e2`, `58bf7951` (*single-session-user*). Os 9 *knowledge-update* do contexto já tinham sido usados |
| Desenho | Um banco (100 sessões, 539 `head`s) para todas; `agent` e `agent_checked` (uma chamada ao *harness*), `flat_dated`; juiz da E8 com “I don't know.” na vaga da `agent_plain` (não roda; rótulo descartado, `abstained` nas 10) |
| Resultado | `agent` 9/10 `correct`, `agent_checked` 9/10, `flat_dated` 9/10; rótulos idênticos; limite do *harness* nunca atingido |
| Único erro | `7527f7e2` (gabarito US$ 800; as três dão US$ 1.200, `other_version`): `supersede` da bolsa de US$ 800 (sessão 82) pela da Gucci de US$ 1.200 (sessão 90), compras diferentes; fato anterior à data da pergunta |
| Gasto | US$ 3,2143 (fases 1 e 2: US$ 5,7415) |
| O5 | Por resposta: `agent` US$ 0,1414 (70 mil *tokens* de entrada), `agent_checked` 0,2332 (115 mil), `flat_dated` 0,0852 (42 mil); juiz 0,0030. E8 (64 `head`s): 0,0274, 0,0439, 0,0107 |

Conclusão: com ≈ 100 sessões, a memória empata com a `flat_dated` e custa mais. O responsável: “o modelo de memoria serve quando o contexto é grande demais. se o contexto for pequeno, claro que o LLM irá conseguir responder "bem"”.

---

## 15/12/2026 — Teste descartável: MemoryAgentBench, fase 1 (ingestão)

**Branch:** `feat/memoria-llm`. Nenhum código no repositório; scripts e saídas no rascunho (`mab/ingest_phase1.py`, `measure.py`, `out_phase1/`). Registro refeito: a primeira gravação se perdeu quando outra sessão descartou as alterações sem commit do WORKLOG.

Pedido do responsável: “teste no memoryagentbench”; o *dataset* fornece contexto e gabarito, sem ser alterado (“se o contexto do benchmark não é simplesmente um texto corrido, se possui uma cadeia de eventos, então pode ser utilizado”). **Custo real autorizado:** “autorizo a fase 1, só a ingestão com teto de US$ 2,50”.

| Item | Registro |
|---|---|
| Fonte | MemoryAgentBench (MIT), *split* `Accurate_Retrieval`, contexto `longmemeval_s*` da linha 17: 111 sessões com “Chat Time”, 60 perguntas que compartilham o histórico. *FactConsolidation* descartado: um texto só, fatos numerados, sem cadeia de eventos |
| Ingestão | Um banco para todas as perguntas; sessões na ordem do contexto (que é a de data), só falas do usuário, `consolidation` depois de cada `event` (como o `eval`) |
| Gasto | US$ 2,5272 (teto conferido antes de cada `event`): extração 0,0748; `consolidation` 2,4524 (97%) |
| Resultado | 100 de 111 sessões; parou no teto antes da sessão 100. 597 `memory`s, 0 descartadas, 2 recusas; 539 `head`s; `merge` 31, `supersede` 25, `late_event` 2, `new_root` 537; 15,6 min |
| Crescimento | `consolidation` por `event`: US$ 0,0086 (sessões 0–9, até 62 `head`s), 0,0149 (10–39), 0,0279 (40–79), 0,0401 (80–99, até 539 `head`s); entrada da chamada 1 de 3,4 mil para 18,9 mil *tokens* por `event`: ela lista todos os `head`s (`find_candidates`) |
| Leitura (sem custo) | `list_heads` com 539 `head`s: 88 mil caracteres (52 mil sem `trigger`s); contexto da `flat_dated`: 112 mil caracteres |

Conclusão: com ≈ 100 sessões, o custo da `consolidation` por `event` cresce linearmente com os `head`s (o total, com o quadrado), e a leitura carrega ≈ 25 mil *tokens* de `list_heads` por turno.

---

## 15/12/2026 — E8 concluída: M8.11 aprovada, merge e tag `e8-sintese-list-heads`

**Branch:** `e8/sintese-list-heads` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; M8.11 e §8 do PRD da E8; cabeçalho, RF-03/RF-22 e §13.4 do PRD mãe.

O responsável: “aprovado, assino a DoD, faça o merge e a tag”.

| Item | Registro |
|---|---|
| M8.11 | Aprovada: 15 perguntas inéditas com 10 distratores, `agent_checked` 15 × `agent_plain` 14, 0 pioras; US$ 2,5018 de US$ 2,80 |
| Definition of Done | Assinada; itens marcados com evidência; credencial 0 ocorrências; `consolidation` sem mudança |
| PRDs | Status do PRD E8 (“E8 concluída”); PRD mãe v1.57: situação das etapas, RF-03a e RF-22, resultado, lições e desvios da E8 |
| Merge e tag | Aprovação `01270f3`; merge `--no-ff` `d72a83b` em `feat/memoria-llm`; tag anotada `e8-sintese-list-heads` no merge; `e8/sintese-list-heads` avançada até `feat/memoria-llm`; sem push (não pedido; sem remoto, D23) |
| Gasto real da E8 | ≈ US$ 6,05 (D19), cada execução dentro do orçamento decidido |

Entradas da E8 (com os dois testes descartáveis do reconhecimento): [docs/worklog/WORKLOG-E8-sintese-list-heads.md](docs/worklog/WORKLOG-E8-sintese-list-heads.md).

Pendente: PRD da E8 com 62 KB (acima de 50 KB, como os da E1, E3 e E5a); falsos positivos de forma na marca de paráfrase (achado 34), sem efeito na resposta.

Próximo: a definir pelo responsável; uma nova etapa começa pelo PRD, aprovado antes de qualquer código.

---

## 14/12/2026 — E7 concluída: M7.5 aprovada, merge e tag `e7-harness-conferencia`

**Branch:** `e7/harness-conferencia` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5; M7.5 e §8 do PRD da E7; cabeçalho e §13.4 do PRD mãe.

O responsável: “assino a DoD da E7, escreva o PRD da E8”.

| Item | Registro |
|---|---|
| M7.5 | Aprovada: ensaio em 14 perguntas inéditas com 4 distratores, meta de D-E7-6 atingida (`agent_checked` 14 × `flat_dated` 14, 0 regressões); US$ 0,83 de US$ 1,00 |
| Definition of Done | Assinada; itens marcados com evidência; credencial 0 ocorrências; extração, `consolidation`, armazenamento, leitura e MCP sem mudança |
| PRDs | Status do PRD E7 (“E7 concluída”); situação das etapas, cabeçalho e histórico v1.49 do PRD mãe |
| Merge e tag | Aprovação `7b45404`; merge `--no-ff` `0ff544c` em `feat/memoria-llm`; tag anotada `e7-harness-conferencia` no merge; `e7/harness-conferencia` avançada até `feat/memoria-llm`; sem push (não pedido; sem remoto, D23) |

Entradas da E7: [docs/worklog/WORKLOG-E7-harness-conferencia.md](docs/worklog/WORKLOG-E7-harness-conferencia.md). Os dois testes descartáveis da `description`, reconhecimento da E8, foram para o arquivo da E8.

Próximo: PRD da E8 (síntese no `list_heads`), a aprovar antes de qualquer código.

---

## 14/12/2026 — E6 concluída: M6.5 aprovada, merge e tag `e6-leitura-extracao`

**Branch:** `e6/leitura-extracao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, §2.4, M6.5, §8 e D-E6-1 do PRD da E6; cabeçalho, O3, §7.4, §11, §13.4 e D6 do PRD mãe.

O responsável: “aprovado, assino a DoD da E6, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M6.5 | Aprovada pelo responsável com a parte (b) da meta de D-E6-9 não atingida (`agent` 9 × `flat_dated` 10); desvio aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências (achado 21 do PRD da E6) |
| PRDs | PRD da E6 (“E6 concluída”, achado 22); PRD mãe v1.44: cabeçalho, histórico, O3, D6, RF-22 a RF-24, §11, situação, lições e desvios (§13.4) |
| Merge e tag | Aprovação `5afa1b4`; merge `--no-ff` `ff5c859` em `feat/memoria-llm`; tag anotada `e6-leitura-extracao` no merge; `e6/leitura-extracao` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Leitura no modelo de *skill*, extração com valores no `title`, juiz Sonnet e distratores; ensaio US$ 0,5657, etapa US$ 1,8015 (com o reconhecimento e o teste da conferência); 1.018 testes com `slow`, cobertura 100% |

Entradas da E6: [docs/worklog/WORKLOG-E6-leitura-extracao.md](docs/worklog/WORKLOG-E6-leitura-extracao.md).

Próximo: PRD da E7 (memória integrada ao *harness* do agente, com conferência obrigatória antes de responder), a aprovar antes de qualquer código.
Pendente da E6: nenhum. Fora do controle de versão: `.claude/skills/` (não é desta etapa).

---

## 14/12/2026 — E5b concluída: M5b.4 aprovada, merge e tag `e5b-avaliacao`

**Branch:** `e5b/avaliacao` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M5b.4, §8 e D-E5b-5 a D-E5b-7 do PRD da E5b; cabeçalho, situação das etapas, §13.4 e decisões do PRD mãe.

O responsável: “aprovado, assino a DoD da E5b, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M5b.4 | Aprovada pelo responsável com a meta (b) do O1 não atingida (`agent` 19 × `flat_dated` 22); desvio aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências (achado 25 do PRD da E5b) |
| PRDs | PRD da E5b (“E5b concluída”); PRD mãe v1.42: cabeçalho, histórico, situação das etapas, lições e desvios (§13.4), D17, D22 e D25 fechadas |
| Merge e tag | Aprovação `0f7ac8a`; merge `--no-ff` `6725eae` em `feat/memoria-llm`; tag anotada `e5b-avaliacao` no merge; `e5b/avaliacao` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Avaliação com `agent`, `flat_dated` e juiz novo; ensaio em 26 perguntas, US$ 0,5576 (etapa US$ 0,7070); 965 testes com `slow`, cobertura 100% |

Entradas da E5b: [docs/worklog/WORKLOG-E5b-avaliacao.md](docs/worklog/WORKLOG-E5b-avaliacao.md).

Próximo: E6 (leitura por seleção e extração com valores): PRD v1.0 e M6.1 já aprovados pelo responsável; branch `e6/leitura-extracao` a criar de `feat/memoria-llm`.
Pendente da E5b: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E4 concluída: M4.5 aprovada, merge e tag `e4-leitura-mcp`

**Branch:** `e4/leitura-mcp` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M4.5 e §8 do PRD da E4; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “aprovado, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M4.5 | Aprovada pelo responsável |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p` |
| PRDs | PRD da E4 v1.1 (“E4 concluída”); PRD mãe v1.33: cabeçalho, histórico, situação das etapas, lições e desvios da E4 (§13.4) |
| Merge e tag | Aprovação `34fd055`; merge `--no-ff` `c777cdc` em `feat/memoria-llm`; tag anotada `e4-leitura-mcp` no merge; `e4/leitura-mcp` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | Servidor MCP `llm-memory serve` com quatro ferramentas; ensaio real com histórico lido por `previous`; 927 testes com `slow`, cobertura 100%; gasto ≤ US$ 0,0103 de US$ 0,25 |
| Observação | A diferença só de fim de linha em `tests/conftest.py` (deixada pela M4.3) foi guardada em `git stash` (`stash@{0}`) para o merge; não tem mudança de conteúdo |

Entradas da E4: [docs/worklog/WORKLOG-E4-leitura-mcp.md](docs/worklog/WORKLOG-E4-leitura-mcp.md).

Próximo: PRD da E5b (Avaliação), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E4: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E3 concluída: M3.5 aprovada, merge e tag `e3-consolidation`

**Branch:** `e3/consolidation` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); M3.5 e §8 do PRD da E3; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “aprovado, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M3.5 | Aprovada pelo responsável; critério pendente da M3.1 medido na M3.5 e aceito |
| Definition of Done | Assinada; itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p`; nenhum dado do LongMemEval no repositório |
| PRDs | PRD da E3 v1.0 (“E3 concluída”); PRD mãe v1.30: cabeçalho, histórico, situação das etapas, lições e desvios da E3 (§13.4), D21 |
| Merge e tag | Aprovação `0d3e87c`; merge `--no-ff` `e503c4f` em `feat/memoria-llm`; tag anotada `e3-consolidation` no merge; `e3/consolidation` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Desvio de ordem | O script que marcava as caixas da M3.5 e da DoD falhou (contagem esperada errada) e o commit de aprovação `0d3e87c` entrou sem as marcas; o merge e a tag seguiram. As marcas entraram no commit de encerramento, depois do merge; o conteúdo dos documentos e do código no merge é o aprovado |
| Resultado | `consolidation` com os cinco resultados, cada um numa transação com linha em `decisions`; `ingest` e `consolidate` na CLI; ensaio real: 0 de 30 decisões erradas, `succession` 17 `current`; 887 testes rápidos e 896 com `slow`, cobertura 100%; gasto ≈ US$ 0,57 de US$ 1 |

Entradas da E3: [docs/worklog/WORKLOG-E3-consolidation.md](docs/worklog/WORKLOG-E3-consolidation.md).

Próximo: PRD da E4 (Leitura e MCP), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E3: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E5a concluída: M5a.4 aprovada, merge e tag `e5a-medicao-antecipada`

**Branch:** `e5a/medicao-antecipada` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M5a.4, §2.4 e §8 do PRD da E5a; cabeçalho, situação das etapas e decisões do PRD mãe.

O responsável: “seguir para a E3, DoD assinada, pode fazer merge e tag”.

| Item | Registro |
|---|---|
| M5a.4 | Aprovada pelo responsável |
| Decisão (D-E5a-7) | Seguir para a E3 |
| Definition of Done | Assinada; todos os itens marcados com evidência; credencial: 0 ocorrências em código, documentos, saídas do ensaio e `git log --all -p`; nenhum dado do LongMemEval no repositório |
| PRDs | Status do PRD da E5a (“E5a concluída”); PRD mãe v1.21: cabeçalho, histórico, situação das etapas, lições e desvios da E5a (§13.4), D19 |
| Merge e tag | Aprovação `a398ae7`; merge `--no-ff` `6f83bc5` em `feat/memoria-llm`; tag anotada `e5a-medicao-antecipada` no merge; `e5a/medicao-antecipada` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `llm-memory eval`: sucessão 16 × 11 `current` (0 × 7 `wrong`) em 18 perguntas *knowledge update*; 28 `supersede`s, 1 errado; US$ 0,00045 por `event` e US$ 0,0043 por `consolidation`; gasto da E5a US$ 0,3559 de US$ 1; 712 testes, cobertura 100% |

Entradas da E5a: [docs/worklog/WORKLOG-E5a-medicao-antecipada.md](docs/worklog/WORKLOG-E5a-medicao-antecipada.md).

Próximo: PRD da E3 (Consolidation), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E5a: nenhum. Fora do controle de versão: `.claude/skills/readme/` (não é desta etapa).

---

## 13/12/2026 — E2 concluída: M2.5 aprovada, merge e tag `e2-ingestion`

**Branch:** `e2/ingestion` → `feat/memoria-llm`.

**Documentos abertos antes da tarefa:** `references/modelo-worklog.md` §5 (ordem do encerramento); Status, M2.5 e §8 do PRD da E2; cabeçalho e situação das etapas do PRD mãe.

O responsável: “eu removi readme.md. remova do planejamento, não é para implementar readme. restante está aprovado”.

| Item | Registro |
|---|---|
| M2.5 | Aprovada pelo responsável |
| Definition of Done | Assinada; item do README removido pelo responsável; credencial: 0 ocorrências em código, documentos, bancos e `git log --all -p`; `.env` ignorado e fora do histórico |
| PRDs | Status do PRD da E2 (“E2 concluída”); PRD mãe v1.14: cabeçalho, histórico, situação das etapas e desvios da E2 |
| Merge e tag | Remoção do README `c5c2fcf`; aprovação `d7de70b`; merge `--no-ff` `de27679` em `feat/memoria-llm`; tag anotada `e2-ingestion` no merge; `e2/ingestion` avançada até `feat/memoria-llm`; sem remoto (D23), sem push nem CI |
| Resultado | `llm-memory ingest` real: Haiku 5.5 com `effort` `low`, `excerpts` literais conferidos, até 2 novas tentativas, `event` e `head`s numa transação; 523 testes, cobertura 100%; custo real ≈ US$ 0,00017 por `event`; gasto da E2 ≈ US$ 0,014 de US$ 2 |

Entradas da E2: [docs/worklog/WORKLOG-E2-ingestion.md](docs/worklog/WORKLOG-E2-ingestion.md).

Próximo: PRD da E5a (Medição antecipada), a aprovar antes de qualquer código (Portão do SKILL.md).
Pendente da E2: nenhum.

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
