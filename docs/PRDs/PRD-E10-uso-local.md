# PRD E10 — Uso local: a memória global no Claude Code

| Campo | Valor |
|---|---|
| Versão | 1.1 |
| Data | 16/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E10** (§13.1, nova), objetivos O3 e O5, requisitos RF-25, RF-27 e RF-29 (§7.4, §7.5), RNF-01 a RNF-03 (§8), decisões D15, D19 e D22 |
| Pré-requisitos | E0 a E9 concluídas e aprovadas (última: [PRD-E9-escala.md](PRD-E9-escala.md)) |
| Branch | `e10/uso-local`, criada a partir de `feat/memoria-llm` (tag `e10-uso-local` no commit de merge) |
| Status | **M10.6 em andamento** (16/12/2026): instalação real feita e conferida; uso real de 3 dias úteis a partir de 17/12/2026. Antes: **M10.5 aprovada por critérios** (16/12/2026). |

---

## 1. Objetivo

Responder à pergunta da E10: **“Ligada ao Claude Code sem mudar nada do que foi medido, a memória grava as conversas reais e responde com conferência no uso diário?”**

Da E0 à E9, a memória foi construída e medida em conjuntos de avaliação (LongMemEval, MemoryAgentBench). Ela nunca foi usada: `LLM_MEMORY_HOME` não está definida nesta máquina, nenhum cliente MCP a registra e nada alimenta a memória com as conversas do responsável. A E10 liga as peças testadas ao Claude Code, onde o responsável trabalha, sem funcionalidade nova (responsável, 16/12/2026: “se atenha a arquitetura testada”). Ao fim deste PRD:

```
claude                # em qualquer projeto: a sessão é gravada ao compactar e ao terminar;
                      # perguntas sobre fatos passados vão ao subagente memoria, que lê e confere
llm-memory check      # integridade da memória global, como hoje
```

1. **Gravar** cada sessão do Claude Code como `event`s, com as falas do responsável e do assistente e sem saída de ferramentas, em segundo plano, sem gravar a mesma conversa duas vezes;
2. **Ler e conferir** por um subagente `memoria` que repete o *harness* da E7 (o mesmo *prompt*, as mesmas ferramentas, a conferência `CHECK` imposta por hook);
3. **Operar** por uma skill: gravação explícita (“lembre que…”), correção por nova gravação e `check`;
4. **Empacotar** tudo para valer em todos os projetos (memória global) e usar por alguns dias, com custo medido.

A E10 **não** muda extração, `consolidation`, leitura nem esquema (esquema v4), não cria esquecimento e não remove segredos do texto gravado (§3).

## 2. Contexto (estado atual relevante)

### 2.1 Situação do projeto

| Item | Situação em 16/12/2026 | Consequência para este PRD |
|---|---|---|
| Peças testadas | `ingest` (extração e `consolidation`), `consolidate`, `check`, `serve` (MCP com `list_heads`, `search_heads`, `open_memory`, `open_event`, `ingest_event`), `harness.py` (`SYSTEM`, `SEARCH_INSTRUCTIONS`, `CHECK`, 6 + 4 turnos) | A E10 só as chama; nenhum módulo delas muda |
| Uso real | Nenhum: sem `LLM_MEMORY_HOME`, sem registro MCP no Claude Code nem no app desktop | A instalação é parte da etapa |
| Decisões do responsável (16/12/2026) | Memória **global**; falas do assistente **entram**; saídas de ferramentas **não**; sem esquecimento; ater-se à arquitetura testada | Escopo e §5 |
| Leitura sem conferência | O servidor MCP não confere (RF-29, D-E7-2); só o *harness* confere | A leitura do dia a dia vai pelo subagente com o hook, não pelo agente principal |
| Banco | Até a E9, todo banco era descartável (esquemas v2 a v4 “sem migração”) | Com dados reais, o banco deixa de ser descartável: a E10 não muda o esquema, e uma etapa futura que mude vai precisar de migração |

### 2.2 Medições sem custo (16/12/2026)

Fontes: as transcrições locais do Claude Code (`~/.claude/projects/**/*.jsonl`, só contagens, nenhum conteúdo lido), a documentação oficial do Claude Code (páginas de hooks, subagentes, MCP, skills e sessões, lidas em 16/12/2026) e o WORKLOG da E9. Scripts descartáveis no rascunho (`e10/keys.py`, `e10/sizes.py`).

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 1 | **Saída de ferramenta domina a transcrição** | 219 sessões principais: `tool_result` 84,6% dos caracteres, `tool_use` 11,0%, texto do assistente 3,2%, falas do usuário 0,9%, raciocínio 0,3% | O filtro (D-E10-3) reduz a sessão a ≈ 4% do arquivo |
| 2 | **Sessões filtradas cabem num `event`** | Usuário + assistente por sessão: mediana 10,6 mil caracteres, p90 46,7 mil, máximo 170 mil; 0 acima de 200 mil (limite do `event`, D-E2-9); 3 acima de 100 mil | Divisão acima de 200 mil só como proteção (D-E10-6) |
| 3 | **Volume de histórico** | 4,07 milhões de caracteres filtrados (≈ 1,36 milhão de *tokens*) nas 219 sessões guardadas | Acima da janela: é o caso em que a memória se justifica (E9) |
| 4 | **Texto injetado nas falas do usuário** | Marcas no texto “do usuário”: `task-notification` 209, `ide_opened_file` 121, `system-reminder` 45, `command-*` 43 cada, `pasted_content` 43, `ide_selection` 26, `local-command-stdout` 17; 563 entradas `isMeta` | O conversor retira o que o Claude Code injeta (D-E10-3) |
| 5 | **Transcrições de subagentes à parte** | 344 dos 563 arquivos `.jsonl` estão em `<sessão>/subagents/agent-<id>.jsonl`; o relatório do subagente chega à sessão principal como `tool_result` | Subagentes não são gravados (D-E10-4); a leitura do `memoria` não volta à memória |
| 6 | **Sessões em mais de um dia** | 35 das 219 | `occurred_at` de cada `event` é a data do primeiro turno do trecho gravado (D-E10-6) |
| 7 | **Formato da transcrição é interno** | A documentação diz que o formato “muda entre versões” e que scripts que o leem “podem quebrar a qualquer versão” | O conversor aceita só os tipos conhecidos e falha com erro claro no resto (§4, princípio 3); fixtures nos testes |
| 8 | **`SessionEnd` tem 1,5 s** | Orçamento padrão de 1,5 s para todos os hooks `SessionEnd`; sem decisão; não há garantia documentada de que rode numa queda; processo destacado que sobrevive ao Claude Code não é documentado | O hook só dispara um processo em segundo plano (§5.3); a `SessionStart` recupera sessões não gravadas (D-E10-8); comprovar na M10.1 |
| 9 | **`SubagentStop` impõe a conferência** | Com `{"decision": "block", "reason": …}` o subagente não termina e recebe o `reason` como instrução; o hook sabe o `agent_type` e pode ser declarado no próprio subagente | O `CHECK` vira o `reason` do primeiro término (§5.4); comprovar na M10.1 |
| 10 | **O subagente não recebe o *prompt* do Claude Code** | O subagente recebe só o corpo do seu arquivo e dados básicos do ambiente; aceita `tools` com ferramentas MCP, `model`, `maxTurns` | O corpo do arquivo é o `SYSTEM` do *harness*, gerado do código (§5.4) |
| 11 | **Contexto injetado por hook tem teto** | `additionalContext` e saída de hook: 10.000 caracteres; acima disso, só um arquivo e 2.000 de prévia | A lista de `head`s não vai por hook; o hook manda só a data e a contagem de `head`s (§5.4) |
| 12 | **Transcrições somem em 30 dias** | `cleanupPeriodDays` padrão 30 | Sessão não gravada em 30 dias se perde; a recuperação da D-E10-8 roda a cada `SessionStart` |
| 13 | **Custo por sessão** | Piloto da E9 com sessões inteiras (170 sessões, ≈ 3,5 mil *tokens* cada): extração US$ 0,2096 e `consolidation` 1,6593, ≈ US$ 0,011 por sessão; a mediana filtrada daqui (10,6 mil caracteres) é do mesmo tamanho | ≈ US$ 0,011 por sessão no começo, subindo com os `head`s (E9: 0,0044 a 0,0108 por chamada da `consolidation`); orçamento em D-E10-1 |
| 14 | **Escrita em paralelo** | Toda escrita é `BEGIN IMMEDIATE … COMMIT` (`storage/db.py`); a trava de escrita do `serve` vale só dentro do processo | Duas sessões gravando ao mesmo tempo: uma trava de arquivo serializa a gravação do Claude Code (D-E10-7) |

### 2.3 Medições da M10.1 (16/12/2026)

Fontes: Claude Code 2.1.347 em modo `-p` (o executável da extensão do VS Code), projetos e plugin de prova no rascunho (`e10m1/`), `CLAUDE_CONFIG_DIR` isolado para a instalação; conversor descartável (`conv.py`) sobre as transcrições locais; medição paga (`pago.py`) num `LLM_MEMORY_HOME` de rascunho. As execuções de `claude -p` correm no plano do Claude Code, sem a chave da API.

| # | Achado | Medição | Consequência |
|---|---|---|---|
| 15 | **`SubagentStop` confirmado (achado 9)** | Bloqueio com `reason` → o subagente reescreve a resposta seguindo o texto; o segundo término chega com `stop_hook_active: true` e é liberado; o agente principal recebe só a resposta final, num `tool_result` marcado como relatório de subagente | §5.4: o segundo término é reconhecido por `stop_hook_active`, sem estado em arquivo (*M10.1:*) |
| 16 | **`SubagentStart` confirmado (achado 11)** | `additionalContext` (“data … contagem 42”) chega ao subagente, que o repete; `matcher` filtra por `agent_type`; num plugin, `agent_type` = `<plugin>:<agente>` | Hooks do pacote filtram `llm-memory:memoria` |
| 17 | **Processo de fundo sobrevive ao fim do Claude Code (achado 8)** | Filho criado com `DETACHED_PROCESS`, `CREATE_NEW_PROCESS_GROUP` e `CREATE_BREAKAWAY_FROM_JOB` escreve 8 s depois de o Claude Code sair, em 4 de 4 casos (`SessionEnd` × 3, `PreCompact` manual × 1); o hook leva 25–38 ms | §5.3 confirmada |
| 18 | **A CLI não cabe no `SessionEnd`** | Teto de 1,5 s confirmado: hook de 1 s termina, hook de 3 s sai com “Hook cancelled”. `llm-memory --help` leva 4,9–5,7 s (`import anthropic` 5,0 s); `import llm_memory` 0,14 s, `config` e `storage` 0,23–0,29 s; `uv run --directory` acrescenta 0,15–0,3 s | O hook não pode passar pela `cli.py`; entrada leve em D-E10-12 |
| 19 | **Plugin local confirmado (D-E10-9)** | Num projeto vazio, o plugin carrega subagente, skill, hooks e `.mcp.json`; o subagente chama `list_heads` do `serve` real; marketplace local (`source: directory`) instalado com `--scope user` referencia a pasta sem copiar; `plugin uninstall` deixa a configuração limpa; `plugin validate` passa | §5.1: pacote em `claude-code/`; ferramentas do MCP com o nome `mcp__plugin_<plugin>_<servidor>__<ferramenta>` |
| 20 | **Ferramentas MCP do subagente pedem permissão** | Sem regra de permissão, `list_heads` e `search_heads` são negados no `-p` (no uso interativo, perguntariam a cada leitura) | Regras de permissão na instalação (D-E10-13) |
| 21 | **MCP do plugin demora a conectar** | O `serve` também importa `anthropic` (≈ 5 s): no início da sessão o servidor está `pending`, e a primeira delegação ao subagente falhou em 2 de 2 execuções por ferramenta ainda não carregada; a segunda funcionou | Risco na §10, medido na M10.6; o `serve` não muda (§4, princípio 1) |
| 22 | **Entrada dos hooks em UTF-8** | No Windows, `json.load(sys.stdin)` decodifica em cp1252 e troca os acentos | Os hooks leem `sys.stdin.buffer` como UTF-8 (*M10.1:* §5.6) |
| 23 | **Conversor sem erro de formato (achados 1–2)** | 225 transcrições principais, 0 erros; 224 com fala do usuário; mediana 10,1 mil caracteres, p90 40,0 mil, máximo 169,7 mil, 0 acima de 200 mil; texto filtrado = 0,7% dos bytes do arquivo (o JSON inclui metadados); marcas restantes nas falas do usuário: `scheduled-task` 22, `chunk` 1, `create-pr-command` 1 | Variante proposta em D-E10-3 para `scheduled-task` |
| 24 | **Extração em sessões reais** | 5 sessões deste projeto (10–16 mil caracteres, 11 a 14/12): 33 `memory`s (4 a 9 por sessão), 1 descartada, US$ 0,0554 (≈ 0,011 por sessão, achado 13); 17 de falas do responsável e 16 do assistente; conhecimento geral dito pelo assistente: 2 de 33 (6%, contra ≈ 29% na E9: as `memory` 13 e 14, sobre o Claude Code); 7 `title`s conferidos com os trechos: 1 infiel (a 6 diz que a DoD da E1 não foi assinada; o trecho fala do PRD da E1 aguardando aprovação); 2 de 33 descrevem estado passageiro (6 e 12) | Extração adequada ao domínio; sem mudança (§4, princípio 1); `title` infiel e estado passageiro medidos de novo na M10.6 |
| 25 | **Leitura com conferência sobre a memória real** | 3 perguntas por `llm-memory ask`: 3 corretas segundo a memória (orçamento da E2, README, portão de PRD); 2 a 3 turnos de leitura e 1 de conferência; US$ 0,0522, 0,0518 e 0,0667; a resposta sobre o README repete o fato antigo, porque as sessões que o trouxeram de volta não foram gravadas | Total da M10.1.6: US$ 0,2261 (D-E10-1: até 0,30) |

## 3. Escopo

**Dentro**
- Conversor da transcrição JSONL do Claude Code em texto `User:` / `Assistant:` (formato do `--full-sessions` da E9), com o filtro da D-E10-3.
- Gravação por hooks (`PreCompact`, `SessionEnd`), em segundo plano, serializada e sem duplicar; `consolidate` e recuperação de sessões não gravadas na `SessionStart`.
- Subagente `memoria` com o *prompt*, as ferramentas e a conferência do *harness*; hooks `SubagentStart` (data e contagem) e `SubagentStop` (`CHECK`).
- Skill de operação: gravação explícita, correção por nova gravação, `check`.
- Empacotamento global (D-E10-9), documentação operacional no README e uso real por alguns dias (M10.6).

**Fora**
- Esquecimento, edição ou remoção de `memory` (responsável, 16/12/2026; não-objetivo do PRD mãe, D15).
- Qualquer mudança na extração, na `consolidation`, na leitura, no *harness* ou no esquema (§4, princípio 1).
- Remoção de segredos ou dados pessoais antes de gravar: não faz parte da arquitetura testada; o texto filtrado é gravado como está (risco na §10).
- Gravar as transcrições de subagentes (D-E10-4).
- Importar as sessões antigas (D-E10-2).
- Hook `UserPromptSubmit` e qualquer lembrete a cada mensagem: a delegação ao `memoria` depende da `description` do subagente; a taxa de delegação é medida na M10.6.
- App desktop, ChatGPT, *proxy* ou extensão de navegador (avaliados e preteridos pelo responsável em 16/12/2026).

## 4. Princípios

1. **Só ligar o que foi medido.** Cada etapa do ciclo de vida chama uma peça testada (`ingest`, `consolidate`, `check`, ferramentas de leitura, textos do *harness*); nenhum módulo de `ingestion/`, `consolidation/`, `read/`, `storage/` ou `harness.py` muda de comportamento.
2. **Um texto só.** O *prompt* do subagente e o `CHECK` vêm de `harness.py` na geração do pacote; um teste prova que são iguais.
3. **Falha visível, sem conteúdo.** Formato desconhecido na transcrição, trava, erro da API ou `pending` restante viram uma linha no registro da integração (§5.3), com `session_id`, código e contagens, nunca texto da conversa; nada é engolido.
4. **A conversa não espera a gravação.** Hooks de gravação só disparam o processo de fundo e saem.
5. **Sem custo em teste.** Cliente LLM falso, transcrições sintéticas como fixtures; nenhuma transcrição real no repositório.

## 5. Especificação técnica

### 5.1 Estrutura de código

```
src/llm_memory/claude_code/
├── transcript.py   JSONL → trechos de texto User:/Assistant: (D-E10-3, D-E10-6)
├── record.py       gravação: trava, idempotência por `source`, recuperação (D-E10-5, D-E10-7, D-E10-8)
├── hooks.py        entrada dos hooks (stdin JSON → ação), uma função por evento
└── package.py      gera o subagente e a skill a partir de `harness.py`
claude-code/llm-memory/          pacote instalável (D-E10-9), gerado e versionado
├── agents/memoria.md
├── skills/memoria/SKILL.md
└── hooks e registro do MCP
```

Nomes indicativos; cada responsabilidade com módulo e testes próprios. CLI: `llm-memory hook <evento>` (lê o JSON do hook na entrada padrão) e `llm-memory claude-code record <transcrição>` (o processo de fundo); ambos usam `LLM_MEMORY_HOME` e a chave como os demais comandos. *M10.1:* a `cli.py` leva ≈ 5 s para iniciar (achado 18); por D-E10-12, os hooks entram por `llm-memory-hook <evento>` (`[project.scripts]` → `claude_code/hooks.py`, só biblioteca padrão, `config` e `storage`), e a `cli.py` ganha só `claude-code record`. *M10.3:* e `claude-code recover <pasta dos projetos>` (a recuperação da `SessionStart`, D-E10-8), que o PRD só nomeava no §5.3; o registro e a trava ficam em `claude_code/registry.py` e `record.py`. Nos arquivos do pacote, o caminho do repositório sai de `${CLAUDE_PLUGIN_ROOT}` (o pacote fica em `claude-code/llm-memory/`), a conferir na M10.5.

### 5.2 Conversor (`transcript.py`)

- Lê só as linhas `type: user` e `type: assistant` com `isSidechain` falso e sem `isMeta`; os demais tipos de linha (≈ 20 tipos de metadados, achado 4) são ignorados por lista de tipos conhecidos; um tipo de bloco de conteúdo desconhecido numa linha `user` ou `assistant` é erro (princípio 3). *M10.2:* qualquer tipo de linha além de `user` e `assistant` é ignorado, sem lista fechada: são 27 tipos medidos, alguns com uma ocorrência só, e nenhum carrega fala; a lista medida fica nas fixtures.
- Mantém: texto do usuário (string ou blocos `text`) e blocos `text` do assistente. Retira: `tool_use`, `tool_result`, `thinking`, `image`, e as marcas injetadas pelo Claude Code com o seu conteúdo (D-E10-3), inclusive `scheduled-task` (variante de D-E10-3, achado 23).
- Saída: trechos `User: …` / `Assistant: …` separados por linha em branco, no formato do `--full-sessions` (E9); turno vazio depois do filtro é omitido.
- Trecho = turnos novos desde a última gravação da sessão (D-E10-5); acima de 200.000 caracteres, corta na fronteira de turno (D-E10-6). *M10.2:* um turno que sozinho passa do limite é `TranscriptError` com a linha (princípio 3), sem cortar a fala; a maior sessão medida tem 170 mil caracteres (achado 23); na M10.3 o erro vai ao registro como qualquer falha.

### 5.3 Gravação (`record.py`, `hooks.py`) — RF-27

| Evento | Ação | Tempo |
|---|---|---|
| `PreCompact` | Dispara `claude-code record <transcript_path>` em segundo plano e sai | < 1 s |
| `SessionEnd` | Idem | < 1,5 s (achado 8) |
| `SessionStart` | Dispara em segundo plano: `consolidate` e a recuperação (D-E10-8) | < 1 s |

- O processo de fundo pega uma trava de arquivo exclusiva em `LLM_MEMORY_HOME` (D-E10-7), lê a última posição gravada da sessão a partir do `source` dos `event`s (D-E10-5), converte só o que é novo e chama `ingest` (extração e `consolidation` como hoje). Sem turno novo, sai sem chamar a API.
- Registro da integração: um arquivo de linhas em `LLM_MEMORY_HOME` com data, evento, `session_id`, resultado (`recorded`, `nothing_new`, `failed`) e contagens; nunca texto.
- Trecho sem `memory` válida (`NoValidMemoryError`, nada gravado): linha `no_memory` no registro com `session_id` e a última linha do trecho; a posição da sessão é a maior entre os `source`s dos `event`s e essas linhas (D-E10-14).
- *M10.3:* em `LLM_MEMORY_HOME`: `claude-code.jsonl` (o registro: `at`, `event`, `session_id`, `result`, `last_line`, `events`, `memories`, `pending`, `code`) e `claude-code.lock` (a trava). `recover` roda na `SessionStart`: na primeira vez só grava a linha `recovery` (D-E10-2); depois grava as transcrições principais `<projeto>/<sessão>.jsonl` (nunca `subagents/`) com `mtime` posterior à última linha `recovery` sem falha e consolida o `pending` (`linked_by="periodic"`). A marca é a hora em que a recuperação começou; se uma transcrição falha, a marca não avança. `record` e `recover` saem com 0 (gravado ou nada novo), 1 (falha, com linha `failed` no registro) ou 6 (sobrou `memory` `pending`, como o `ingest`).

### 5.4 Leitura e conferência (subagente `memoria`) — RF-29

| *Harness* da E7–E9 | Subagente `memoria` |
|---|---|
| `SYSTEM` (+ `SEARCH_INSTRUCTIONS` acima de 150 `head`s) | Corpo do arquivo = `SYSTEM` + `SEARCH_INSTRUCTIONS` + uma instrução de início: com até 150 `head`s, chamar `list_heads` primeiro; acima, usar `search_heads` |
| Primeira mensagem: data, `list_heads` (ou a contagem) e a pergunta | `SubagentStart`: data e contagem de `head`s no contexto (achado 11); a pergunta vem do agente principal; o `list_heads` vem pela ferramenta |
| Ferramentas `open_memory`, `open_event` (+ `search_heads`) | `tools`: `list_heads`, `search_heads`, `open_memory`, `open_event` do MCP; sem `ingest_event` |
| `CHECK` depois do primeiro `end_turn` | `SubagentStop`: no primeiro término de cada `agent_id`, `block` com `reason` = `CHECK`; no segundo, libera (achado 9). *M10.1:* o segundo término chega com `stop_hook_active: true` (achado 15), que basta para liberar, sem estado em arquivo; `matcher` `llm-memory:memoria` (achado 16). *M10.4:* o bloqueio não depende de `LLM_MEMORY_HOME` (`test_subagent_stop_sem_a_pasta_de_dados_ainda_bloqueia_com_o_check`); o `CHECK` leve fica em `claude_code/texts.py`, igual ao do *harness* por teste (princípio 2); o corpo junta `SYSTEM` e `SEARCH_INSTRUCTIONS` como a tabela manda, e a instrução de início desfaz a frase “too many heads” em memória pequena (efeito medido na M10.6) |
| 6 + 4 turnos; no limite, sem resposta | `maxTurns: 10` no total (D-E10-10) |
| Modelo `LLM_MEMORY_ANSWER_MODEL` (Sonnet) | `model: sonnet` |

A resposta conferida vai ao agente principal, não ao responsável; o agente principal a repassa. Instrução da `description`: delegar ao `memoria` toda pergunta sobre fatos, preferências, decisões ou acontecimentos passados do responsável ou dos seus projetos.

### 5.5 Skill de operação (`skills/memoria`)

- **Gravação explícita** (“lembre que…”): `ingest_event` com a fala literal do responsável, sem paráfrase, `source` `claude-code-explicit`.
- **Correção** (“isso mudou”, “está errado”): é uma gravação explícita da afirmação nova; a `consolidation` decide (`supersede`, E3); nunca editar nem apagar.
- **Integridade**: `llm-memory check` e a leitura dos códigos de saída; `consolidate` quando houver `pending`.
- *M10.1:* permissões por D-E10-13: só as 4 ferramentas de leitura em `permissions.allow`; `ingest_event` pede confirmação a cada gravação explícita.
- A leitura não está na skill: vai ao subagente (§5.4).
- *M10.5:* o pacote inteiro (marketplace `llm-memory-local`, plugin, hooks, `.mcp.json`, subagente e skill) sai de `claude_code/package.py`; a skill dá os códigos de saída do `check` (0, 1, 3) e do `consolidate` (0, 6), pede `occurred_at` em ISO 8601 quando conhecido e manda a leitura ao subagente. O `.mcp.json` não leva `env`: `LLM_MEMORY_HOME` vem do ambiente do usuário.

### 5.6 Segurança e robustez

- RNF-03: a chave continua no ambiente ou no `.env` do repositório; o pacote não a contém; o registro da integração não guarda texto.
- A pasta de dados é global e fora de qualquer repositório (a validação de `LLM_MEMORY_HOME` já recusa caminho dentro do repositório do `llm-memory`).
- Nenhum hook bloqueia a sessão por falha da gravação: a falha vai ao registro (princípio 3) e a sessão segue.
- *M10.1:* os hooks leem a entrada padrão como UTF-8 (`sys.stdin.buffer`), não na codificação do sistema (achado 22).

## 6. Rastreabilidade com o PRD mãe

| Requisito | Onde | Milestone |
|---|---|---|
| RF-25 servidor MCP local | §5.4, §5.5 | M10.4, M10.5 |
| RF-27 operação pela CLI (`hook`, `claude-code record`) | §5.1, §5.3 | M10.3 |
| RF-29 conferência antes de responder | §5.4 | M10.4 |
| RNF-01 local, um processo de escrita por vez | §5.3 (trava) | M10.3 |
| RNF-02 sem custo em teste | §4 | M10.2–M10.5 |
| RNF-03 segredos | §5.6 | M10.6 |
| O5 custo conhecido | D-E10-1, §5.3 (registro) | M10.1, M10.6 |
| Critério de saída E10: uso real dentro do orçamento, meta de D-E10-11 atingida ou desvio explicado | §7 | M10.6 |

## 7. Milestones, submilestones e critérios de aprovação

A aprovação de cada milestone é dada pelo responsável depois de conferir os critérios; um milestone intermediário (nem a M10.1 nem o último) que passa em todos eles, sem pendência nem decisão aberta, é aprovado por critérios, commitado e seguido do próximo (SKILL.md da skill prd-etapas, §3). Um milestone só fecha quando **todos** os seus critérios estão atendidos e as evidências foram registradas no WORKLOG/commit.

### M10.1 — Reconhecimento (mecanismos do Claude Code e extração em sessões reais)

Objetivo: comprovar na prática os achados 8–11 e medir a extração no domínio de código e projetos. Nenhum código de produção; scripts e arquivos de prova no rascunho, `LLM_MEMORY_HOME` de rascunho, resultados no WORKLOG. A aprovação da M10.1 é a aprovação deste PRD.

- [x] **M10.1 aprovado** (16/12/2026) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M10.1.1** — Prova do `SubagentStop`, sem custo de API: um subagente de teste é bloqueado uma vez com um texto e continua; o agente principal recebe só a resposta final; o limite de continuações não atrapalha um bloqueio único *achado 15; `e10m1/proj1`, `logs/run1.json`*
- [x] **M10.1.2** — Prova do `SubagentStart`: a data e uma contagem chegam ao subagente pelo contexto *achado 16; `logs/hooks.jsonl`*
- [x] **M10.1.3** — Prova do `SessionEnd` e do `PreCompact`: o processo disparado sobrevive ao fim do Claude Code; tempo de partida de `uv run --directory … llm-memory` medido (limite de 1,5 s) *achados 17 e 18; `e10m1/proj2`, `proj3`, `logs/child.log`*
- [x] **M10.1.4** — Prova do empacotamento (D-E10-9): subagente, skill, hooks e MCP valem num projeto qualquer *achados 19 a 21; `e10m1/plugin`, `proj4`, `logs/run5.jsonl`, `run6.json`*
- [x] **M10.1.5** — Conversor descartável sobre as 219 sessões guardadas: 0 erros de formato; tamanhos conferidos com os achados 1–2 *achado 23; `e10m1/conv.py`*
- [x] **M10.1.6** — Medição paga (D-E10-1): 5 sessões reais filtradas gravadas num banco de rascunho; `memory`s por sessão, parcela de conhecimento geral dito pelo assistente, `title`s conferidos à mão; 3 perguntas por `llm-memory ask` *achados 24 e 25; `e10m1/pago.py`, `home6/`*
- [x] **M10.1.7** — Ajustes registrados neste PRD (§2.3, §5, decisões) *§2.3; anotações `*M10.1:*` na §5; D-E10-12, D-E10-13 e variante de D-E10-3 na §9; risco na §10*

**Critérios de aprovação**

- [x] Achados 8–11 confirmados ou corrigidos com evidência; se algum mecanismo falhar, decisão proposta antes da M10.2 *achados 15–18; achado 18 corrige o tempo do hook → D-E10-12*
- [x] Gasto da M10.1.6 dentro do orçamento de D-E10-1 *US$ 0,2261 de 0,30 (achado 25)*
- [x] Nenhuma transcrição real, banco real ou segredo dentro do repositório *`git status` sem arquivo novo; scripts, bancos e saídas só em `e10m1/` no rascunho*

### M10.2 — Conversor da transcrição

- [x] **M10.2 aprovado** (16/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M10.2.1** — `claude_code/transcript.py` (§5.2) com o filtro da D-E10-3 e os trechos da D-E10-6 *`test_retira_marca_injetada_com_o_conteudo`*
- [x] **M10.2.2** — Fixtures sintéticas com todos os tipos de linha e de bloco medidos no achado 4 *`test_ignora_os_tipos_de_linha_de_metadados`*

**Critérios de aprovação**

- [x] Saída retira `tool_use`, `tool_result`, `thinking`, `image`, `isMeta`, `isSidechain` e as marcas injetadas *`test_retira_saida_de_ferramenta_e_raciocinio`*
- [x] Bloco desconhecido em linha `user`/`assistant` é erro com o tipo na mensagem *`test_bloco_desconhecido_e_erro_com_tipo_e_linha`*
- [x] Trecho a partir de uma posição devolve só os turnos novos; acima de 200.000 caracteres, corte na fronteira de turno *`test_trecho_a_partir_da_linha_devolve_so_turnos_novos`*
- [x] Lint, formatação, suíte rápida e cobertura ≥ 90% (RNF-08) *`ruff check`, `ruff format --check`, `pytest -m "not slow"`*

### M10.3 — Gravação pelos hooks

- [x] **M10.3 aprovado** (16/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M10.3.1** — `claude_code/record.py`: trava (D-E10-7), posição pelo `source` (D-E10-5), `ingest` do trecho novo, registro da integração *`test_so_os_turnos_depois_da_posicao_vao_ao_event`*
- [x] **M10.3.2** — `llm-memory hook pre-compact|session-end|session-start` e `llm-memory claude-code record` *`test_hook_de_gravacao_dispara_o_record_destacado_e_sai_com_zero`*
- [x] **M10.3.3** — Recuperação na `SessionStart` (D-E10-8) e `consolidate` *`test_recuperacao_so_marca_na_primeira_vez_e_grava_so_o_alterado_depois`, `test_recuperacao_consolida_o_pending_que_sobrou`*

**Critérios de aprovação**

- [x] Gravar duas vezes a mesma transcrição sem turno novo não chama a API nem cria `event` *`test_segunda_gravacao_sem_turno_novo_nao_chama_a_api_nem_cria_event`, `test_trecho_sem_memory_valida_deixa_a_posicao_no_registro`*
- [x] Dois processos de gravação ao mesmo tempo terminam sem erro e sem `event` duplicado *`test_dois_processos_gravando_a_mesma_transcricao_terminam_sem_event_duplicado`, `test_trava_segura_o_segundo_gravador_ate_o_primeiro_terminar`*
- [x] Falha da API ou formato desconhecido vai ao registro sem texto da conversa; o hook sai com 0 *`test_falha_da_api_vai_ao_registro_sem_texto_da_conversa`, `test_formato_desconhecido_vai_ao_registro_com_tipo_e_linha_sem_texto`, `test_entrada_invalida_vai_ao_registro_e_o_hook_sai_com_zero`*
- [x] Mutação da trava e da idempotência (regras de integridade) *`mutar.py` com `mutacoes_m10_3.json`: 4/4 mortas (trava, posição pelo `source`, linha `no_memory`, primeira recuperação)*
- [x] Lint, formatação, suíte rápida e cobertura ≥ 90% *`ruff check`, `ruff format --check`, `pytest -m "not slow"`*

### M10.4 — Leitura e conferência pelo subagente

- [x] **M10.4 aprovado** (16/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M10.4.1** — `claude_code/package.py` gera `agents/memoria.md` a partir de `harness.SYSTEM`, `SEARCH_INSTRUCTIONS` e da tabela da §5.4 *`test_pacote_versionado_e_igual_ao_gerado`*
- [x] **M10.4.2** — `llm-memory hook subagent-start` (data e contagem) e `hook subagent-stop` (`CHECK` no primeiro término de cada `agent_id`) *`test_subagent_start_traz_a_data_e_a_contagem_de_heads`*

**Critérios de aprovação**

- [x] O corpo gerado contém `SYSTEM` e `SEARCH_INSTRUCTIONS` literais; o `reason` do bloqueio é o `CHECK` literal *`test_corpo_contem_system_e_search_instructions_literais`, `test_check_leve_e_igual_ao_do_harness`*
- [x] Primeiro término bloqueia, segundo libera, por `agent_id`; outro `agent_type` nunca é bloqueado *`test_primeiro_termino_bloqueia_com_o_check_e_o_segundo_libera`, `test_outro_agent_type_nunca_e_bloqueado_nem_recebe_contexto`*
- [x] `tools` do subagente sem `ingest_event` *`test_tools_sao_so_as_quatro_de_leitura_sem_ingest_event`*
- [x] Lint, formatação, suíte rápida e cobertura ≥ 90% *`ruff check`, `ruff format --check`, `pytest -m "not slow"`*

### M10.5 — Skill, empacotamento e documentação operacional

- [x] **M10.5 aprovado** (16/12/2026, por critérios) — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [x] **M10.5.1** — Skill `memoria` (§5.5) *`test_skill_cobre_as_tres_operacoes_e_nao_le`*
- [x] **M10.5.2** — Pacote global (D-E10-9) com subagente, skill, hooks e registro do MCP *`test_pacote_versionado_e_igual_ao_gerado`, `test_hooks_chamam_o_llm_memory_hook_de_cada_evento`, `test_mcp_registra_o_servidor_sem_env`*
- [x] **M10.5.3** — README: instalação, configuração, o que é gravado e o que não é, registro da integração, custo esperado *seção “Uso no Claude Code” do `README.md`*

**Critérios de aprovação**

- [x] Pacote regenerado é idêntico ao versionado (teste) *`test_pacote_versionado_e_igual_ao_gerado`, `test_pacote_nao_contem_chave_da_api_nem_caminho_da_maquina`*
- [x] `--help` e README citam os novos comandos e os riscos da §10 que ficam com o usuário (segredos gravados como estão) *`test_help_do_claude_code_cita_acoes_e_o_aviso_dos_segredos`; README, “Riscos que ficam com o usuário”*
- [x] Lint, formatação, suíte rápida e cobertura ≥ 90% *`ruff check`, `ruff format --check`, `pytest -m "not slow"`*

### M10.6 — Uso real e encerramento

- [ ] **M10.6 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.6.1** — Instalação nesta máquina com `LLM_MEMORY_HOME` global *`setx LLM_MEMORY_HOME`, `claude plugin install llm-memory@llm-memory-local --scope user`; sessão de conferência gravada (`claude-code.jsonl`: `recovery` e `session-end` `recorded`); `llm-memory check` 0; dados da conferência apagados a pedido do responsável*
- [ ] **M10.6.2** — Uso real por 3 dias úteis (D-E10-1), registro da integração lido ao fim de cada dia
- [ ] **M10.6.3** — Medições (*M10.5:* incluir o tempo do `SessionEnd` com `uv run` e se a skill acha a pasta do repositório para `check` e `consolidate`): sessões gravadas sobre sessões encerradas, `event`s duplicados, `check`, `pending`, parcela de `memory` dita pelo assistente, delegações ao `memoria`, conferências feitas, respostas conferidas pelo responsável, custo por dia
- [ ] **M10.6.4** — Suíte inteira com os lentos; PRD mãe; Definition of Done

**Critérios de aprovação**

- [ ] Meta de D-E10-11 atingida ou desvio explicado
- [ ] Gasto dentro do orçamento de D-E10-1
- [ ] Nenhuma credencial em código, pacote, registro da integração, banco ou histórico git
- [ ] Checklist da §8 completo e assinado pelo responsável

### Resumo e sequência

| Milestone | Depende de | Esforço estimado |
|---|---|---|
| M10.1 Reconhecimento | E9; D-E10-1, D-E10-9 | 0,75 d |
| M10.2 Conversor | M10.1; D-E10-3, D-E10-6 | 0,5 d |
| M10.3 Gravação | M10.2; D-E10-5, D-E10-7, D-E10-8 | 1 d |
| M10.4 Leitura e conferência | M10.1; D-E10-10 | 0,75 d |
| M10.5 Skill, pacote e documentação | M10.3, M10.4 | 0,5 d |
| M10.6 Uso real e encerramento | M10.5; D-E10-11 | 0,5 d + 3 dias úteis de uso |
| **Total** | | **≈ 4 dias úteis de trabalho + 3 de uso** |

## 8. Definition of Done da E10

- [ ] Todos os critérios de M10.1–M10.6 marcados, com evidência.
- [ ] Sessões do Claude Code gravadas sem duplicata e sem saída de ferramenta, em todos os projetos.
- [ ] Toda leitura pelo `memoria` passou pela conferência imposta pelo hook.
- [ ] Extração, `consolidation`, leitura, *harness* e esquema v4 sem mudança (`git diff` desses módulos vazio, salvo a CLI).
- [ ] Nenhuma credencial no código, no pacote, no registro da integração, no banco de rascunho ou no histórico git.
- [ ] Documentação suficiente para instalar em outra máquina sem contexto adicional.
- [ ] Merge e tag realizados; PRD mãe atualizado.

## 9. Decisões

| # | Pergunta | Necessária em | Proposta padrão |
|---|---|---|---|
| D-E10-1 (D19) | Orçamento da etapa | M10.1 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: M10.1.6 até US$ 0,30 (5 sessões ≈ US$ 0,06 e 3 perguntas pelo `ask` ≈ 0,15, achado 13); M10.6 até US$ 1,50 por 3 dias úteis (≈ 10 sessões por dia, US$ 0,011 a 0,03 cada). A leitura pelo `memoria` roda no plano do Claude Code, sem custo de API |
| D-E10-2 | Importar as sessões guardadas (219, ≈ 1,36 milhão de *tokens*, achado 3)? | M10.6 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: não na E10. Custaria ≈ US$ 2,5 a 4 (achado 13) antes de saber se a gravação funciona no dia a dia; reavaliar depois da M10.6, lembrando que as transcrições somem em 30 dias (achado 12) |
| D-E10-3 | O que entra no texto do `event` | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: falas do usuário e texto do assistente (responsável, 16/12/2026); fora `tool_use`, `tool_result`, `thinking`, `image`, `isMeta` e as marcas injetadas (`system-reminder`, `task-notification`, `ide_opened_file`, `ide_selection`, `command-*`, `local-command-*`) com o conteúdo; de `pasted_content`, sai a marca e fica o texto colado, porque foi trazido pelo responsável. **Variante decidida em 16/12/2026** (responsável confirmou a proposta; M10.1, achado 23): incluir `scheduled-task` na lista das marcas retiradas com o conteúdo: é o *prompt* guardado de uma tarefa agendada, repetido a cada disparo, não uma fala do responsável naquele momento (22 ocorrências); `chunk` e `create-pr-command` (1 cada) ficam como estão |
| D-E10-4 | Gravar as transcrições de subagentes? | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: não. São trabalho de ferramenta (achado 5); o relatório chega à sessão principal como `tool_result`, já fora pela D-E10-3; e a leitura do `memoria` não volta à memória |
| D-E10-5 | Como saber o que já foi gravado | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: pelo `source` de cada `event`: `claude-code:<sessão>:<última linha gravada>`, até 200 caracteres (D-E2-9); a posição vive na mesma transação do `event`, sem arquivo de estado nem mudança de esquema |
| D-E10-6 | Um `event` por quê, e com que data | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: um `event` por gravação (os turnos novos desde a anterior, `PreCompact` ou `SessionEnd`), com `occurred_at` do primeiro turno do trecho (achado 6); acima de 200 mil caracteres, vários `event`s cortados na fronteira de turno |
| D-E10-7 | Escrita em paralelo | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: trava de arquivo exclusiva em `LLM_MEMORY_HOME` em toda gravação do Claude Code; o segundo processo espera; a idempotência (D-E10-5) é conferida dentro da trava |
| D-E10-8 | Sessão encerrada sem `SessionEnd` (queda, tempo esgotado) | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: na `SessionStart`, gravar os turnos novos das transcrições alteradas desde a última recuperação, de todos os projetos, antes de rodarem os 30 dias (achado 12) |
| D-E10-9 | Como instalar globalmente | M10.1 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: plugin local do Claude Code (subagente, skill, hooks e MCP num pacote só, instalado para o usuário, desinstalável de uma vez); comprovar na M10.1.4. Alternativa: copiar os arquivos para `~/.claude/` e registrar o MCP com `claude mcp add --scope user` |
| D-E10-10 | Limite de turnos do `memoria` | M10.4 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: `maxTurns: 10` no total, no lugar de 6 + 4 por fase; no limite, a saída sai marcada como parcial pelo Claude Code, em vez de não haver resposta (D-E7-4). Desvio do RF-29 registrado, medido na M10.6 (quantas leituras atingem o limite) |
| D-E10-11 (D22) | Meta do uso real | M10.6 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: (a) 100% das sessões encerradas gravadas, 0 `event`s duplicados, `check` sem problemas; (b) conferência em 100% das leituras do `memoria`; (c) gasto dentro de D-E10-1. Qualidade das respostas e taxa de delegação medidas e registradas, sem meta (amostra de poucos dias) |
| D-E10-12 | Entrada dos hooks, que precisa partir em menos de 1,5 s (achado 18) | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: comando próprio `llm-memory-hook <evento>` (nova linha em `[project.scripts]`, apontando para `claude_code/hooks.py`), que importa só a biblioteca padrão, `config` e `storage` (≈ 0,3 s com o `uv run`) e dispara `llm-memory claude-code record` destacado (achado 17). A `cli.py` só ganha `claude-code record`. Alternativa: manter `llm-memory hook` adiando os `import`s pesados dentro da `cli.py`, o que reorganiza o módulo inteiro |
| D-E10-14 | Trecho que não rende `memory` válida: o `ingest` não grava, a posição no `source` não avança e o trecho voltaria à API | M10.3 | **Decidido em 16/12/2026** (responsável escolheu a opção A). **Proposta**: o registro da integração ganha a linha `no_memory` com `session_id` e última linha; a posição é a maior entre os `source`s e essas linhas. Sem mudança de esquema; registro apagado custa no máximo uma tentativa a mais. Alternativas preteridas: aceitar a nova tentativa (B) e arquivo de estado (C, revogaria parte da D-E10-5) |
| D-E10-13 | Permissões das ferramentas MCP (achado 20) | M10.5 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: a instalação (README) acrescenta a `permissions.allow` do `~/.claude/settings.json` só as 4 ferramentas de leitura do `memoria` (`list_heads`, `search_heads`, `open_memory`, `open_event`); `ingest_event`, usado pela skill na gravação explícita, continua pedindo confirmação a cada uso, para o responsável ver o que vai ser gravado |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Formato da transcrição muda numa versão do Claude Code (achado 7) | Lista de tipos conhecidos; erro com o tipo no registro; recuperação regrava depois do conserto (D-E10-8) |
| `SessionEnd` não roda ou é cortado em 1,5 s (achado 8) | `PreCompact` também grava; recuperação na `SessionStart`; tempo medido na M10.1.3 |
| O assistente repete um valor antigo lido da memória e ele volta como fala nova, podendo levar a um `supersede` para o valor antigo | Medido na M10.6 (`decisions` com `supersede` de valor igual a um anterior); sem mudança de arquitetura na E10 |
| ≈ 29% de `memory` de conhecimento geral dito pelo assistente (E9) | Medido na M10.1.6 e na M10.6; decisão para uma etapa futura |
| Segredo ou dado pessoal colado numa sessão fica gravado para sempre (o `event` não muda) | Fora da arquitetura testada; documentado no README; pasta de dados fora de repositórios |
| O agente principal não delega ao `memoria` quando deveria | `description` do subagente; taxa de delegação medida na M10.6 |
| A extração erra no domínio de código e projetos | Medido à mão na M10.1.6 antes de qualquer código: 1 `title` infiel em 7 conferidos, 2 de 33 com estado passageiro (achado 24); medido de novo na M10.6 |
| O MCP do plugin ainda não conectou na primeira delegação da sessão (achado 21) | Sessões interativas são longas e o servidor conecta em ≈ 5 s; falhas da primeira delegação contadas na M10.6 |
| Mudança de esquema numa etapa futura com dados reais | A E10 não muda o esquema; a próxima etapa que mudar precisa de migração |
