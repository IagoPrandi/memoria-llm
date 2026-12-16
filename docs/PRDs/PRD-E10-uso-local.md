# PRD E10 — Uso local: a memória global no Claude Code

| Campo | Valor |
|---|---|
| Versão | 1.0 |
| Data | 16/12/2026 |
| Responsável | Responsável pelo projeto (nome a confirmar) |
| PRD mãe | [PRD_memoria-llm.md](PRD_memoria-llm.md) — macroetapa **E10** (§13.1, nova), objetivos O3 e O5, requisitos RF-25, RF-27 e RF-29 (§7.4, §7.5), RNF-01 a RNF-03 (§8), decisões D15, D19 e D22 |
| Pré-requisitos | E0 a E9 concluídas e aprovadas (última: [PRD-E9-escala.md](PRD-E9-escala.md)) |
| Branch | `e10/uso-local`, criada a partir de `feat/memoria-llm` (tag `e10-uso-local` no commit de merge) |
| Status | **PRD v1.0 aprovado** (16/12/2026): D-E10-1 a D-E10-11 decididas (propostas confirmadas); próximo: M10.1 (reconhecimento). Antes: **Rascunho** (16/12/2026). |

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

### 2.3 Medições da M10.1 (dd/mm/aaaa)

*Preenchida na M10.1.*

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

Nomes indicativos; cada responsabilidade com módulo e testes próprios. CLI: `llm-memory hook <evento>` (lê o JSON do hook na entrada padrão) e `llm-memory claude-code record <transcrição>` (o processo de fundo); ambos usam `LLM_MEMORY_HOME` e a chave como os demais comandos.

### 5.2 Conversor (`transcript.py`)

- Lê só as linhas `type: user` e `type: assistant` com `isSidechain` falso e sem `isMeta`; os demais tipos de linha (≈ 20 tipos de metadados, achado 4) são ignorados por lista de tipos conhecidos; um tipo de bloco de conteúdo desconhecido numa linha `user` ou `assistant` é erro (princípio 3).
- Mantém: texto do usuário (string ou blocos `text`) e blocos `text` do assistente. Retira: `tool_use`, `tool_result`, `thinking`, `image`, e as marcas injetadas pelo Claude Code com o seu conteúdo (D-E10-3).
- Saída: trechos `User: …` / `Assistant: …` separados por linha em branco, no formato do `--full-sessions` (E9); turno vazio depois do filtro é omitido.
- Trecho = turnos novos desde a última gravação da sessão (D-E10-5); acima de 200.000 caracteres, corta na fronteira de turno (D-E10-6).

### 5.3 Gravação (`record.py`, `hooks.py`) — RF-27

| Evento | Ação | Tempo |
|---|---|---|
| `PreCompact` | Dispara `claude-code record <transcript_path>` em segundo plano e sai | < 1 s |
| `SessionEnd` | Idem | < 1,5 s (achado 8) |
| `SessionStart` | Dispara em segundo plano: `consolidate` e a recuperação (D-E10-8) | < 1 s |

- O processo de fundo pega uma trava de arquivo exclusiva em `LLM_MEMORY_HOME` (D-E10-7), lê a última posição gravada da sessão a partir do `source` dos `event`s (D-E10-5), converte só o que é novo e chama `ingest` (extração e `consolidation` como hoje). Sem turno novo, sai sem chamar a API.
- Registro da integração: um arquivo de linhas em `LLM_MEMORY_HOME` com data, evento, `session_id`, resultado (`recorded`, `nothing_new`, `failed`) e contagens; nunca texto.

### 5.4 Leitura e conferência (subagente `memoria`) — RF-29

| *Harness* da E7–E9 | Subagente `memoria` |
|---|---|
| `SYSTEM` (+ `SEARCH_INSTRUCTIONS` acima de 150 `head`s) | Corpo do arquivo = `SYSTEM` + `SEARCH_INSTRUCTIONS` + uma instrução de início: com até 150 `head`s, chamar `list_heads` primeiro; acima, usar `search_heads` |
| Primeira mensagem: data, `list_heads` (ou a contagem) e a pergunta | `SubagentStart`: data e contagem de `head`s no contexto (achado 11); a pergunta vem do agente principal; o `list_heads` vem pela ferramenta |
| Ferramentas `open_memory`, `open_event` (+ `search_heads`) | `tools`: `list_heads`, `search_heads`, `open_memory`, `open_event` do MCP; sem `ingest_event` |
| `CHECK` depois do primeiro `end_turn` | `SubagentStop`: no primeiro término de cada `agent_id`, `block` com `reason` = `CHECK`; no segundo, libera (achado 9) |
| 6 + 4 turnos; no limite, sem resposta | `maxTurns: 10` no total (D-E10-10) |
| Modelo `LLM_MEMORY_ANSWER_MODEL` (Sonnet) | `model: sonnet` |

A resposta conferida vai ao agente principal, não ao responsável; o agente principal a repassa. Instrução da `description`: delegar ao `memoria` toda pergunta sobre fatos, preferências, decisões ou acontecimentos passados do responsável ou dos seus projetos.

### 5.5 Skill de operação (`skills/memoria`)

- **Gravação explícita** (“lembre que…”): `ingest_event` com a fala literal do responsável, sem paráfrase, `source` `claude-code-explicit`.
- **Correção** (“isso mudou”, “está errado”): é uma gravação explícita da afirmação nova; a `consolidation` decide (`supersede`, E3); nunca editar nem apagar.
- **Integridade**: `llm-memory check` e a leitura dos códigos de saída; `consolidate` quando houver `pending`.
- A leitura não está na skill: vai ao subagente (§5.4).

### 5.6 Segurança e robustez

- RNF-03: a chave continua no ambiente ou no `.env` do repositório; o pacote não a contém; o registro da integração não guarda texto.
- A pasta de dados é global e fora de qualquer repositório (a validação de `LLM_MEMORY_HOME` já recusa caminho dentro do repositório do `llm-memory`).
- Nenhum hook bloqueia a sessão por falha da gravação: a falha vai ao registro (princípio 3) e a sessão segue.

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

- [ ] **M10.1 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.1.1** — Prova do `SubagentStop`, sem custo de API: um subagente de teste é bloqueado uma vez com um texto e continua; o agente principal recebe só a resposta final; o limite de continuações não atrapalha um bloqueio único
- [ ] **M10.1.2** — Prova do `SubagentStart`: a data e uma contagem chegam ao subagente pelo contexto
- [ ] **M10.1.3** — Prova do `SessionEnd` e do `PreCompact`: o processo disparado sobrevive ao fim do Claude Code; tempo de partida de `uv run --directory … llm-memory` medido (limite de 1,5 s)
- [ ] **M10.1.4** — Prova do empacotamento (D-E10-9): subagente, skill, hooks e MCP valem num projeto qualquer
- [ ] **M10.1.5** — Conversor descartável sobre as 219 sessões guardadas: 0 erros de formato; tamanhos conferidos com os achados 1–2
- [ ] **M10.1.6** — Medição paga (D-E10-1): 5 sessões reais filtradas gravadas num banco de rascunho; `memory`s por sessão, parcela de conhecimento geral dito pelo assistente, `title`s conferidos à mão; 3 perguntas por `llm-memory ask`
- [ ] **M10.1.7** — Ajustes registrados neste PRD (§2.3, §5, decisões)

**Critérios de aprovação**

- [ ] Achados 8–11 confirmados ou corrigidos com evidência; se algum mecanismo falhar, decisão proposta antes da M10.2
- [ ] Gasto da M10.1.6 dentro do orçamento de D-E10-1
- [ ] Nenhuma transcrição real, banco real ou segredo dentro do repositório

### M10.2 — Conversor da transcrição

- [ ] **M10.2 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.2.1** — `claude_code/transcript.py` (§5.2) com o filtro da D-E10-3 e os trechos da D-E10-6
- [ ] **M10.2.2** — Fixtures sintéticas com todos os tipos de linha e de bloco medidos no achado 4

**Critérios de aprovação**

- [ ] Saída retira `tool_use`, `tool_result`, `thinking`, `image`, `isMeta`, `isSidechain` e as marcas injetadas
- [ ] Bloco desconhecido em linha `user`/`assistant` é erro com o tipo na mensagem
- [ ] Trecho a partir de uma posição devolve só os turnos novos; acima de 200.000 caracteres, corte na fronteira de turno
- [ ] Lint, formatação, suíte rápida e cobertura ≥ 90% (RNF-08)

### M10.3 — Gravação pelos hooks

- [ ] **M10.3 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.3.1** — `claude_code/record.py`: trava (D-E10-7), posição pelo `source` (D-E10-5), `ingest` do trecho novo, registro da integração
- [ ] **M10.3.2** — `llm-memory hook pre-compact|session-end|session-start` e `llm-memory claude-code record`
- [ ] **M10.3.3** — Recuperação na `SessionStart` (D-E10-8) e `consolidate`

**Critérios de aprovação**

- [ ] Gravar duas vezes a mesma transcrição sem turno novo não chama a API nem cria `event`
- [ ] Dois processos de gravação ao mesmo tempo terminam sem erro e sem `event` duplicado
- [ ] Falha da API ou formato desconhecido vai ao registro sem texto da conversa; o hook sai com 0
- [ ] Mutação da trava e da idempotência (regras de integridade)
- [ ] Lint, formatação, suíte rápida e cobertura ≥ 90%

### M10.4 — Leitura e conferência pelo subagente

- [ ] **M10.4 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.4.1** — `claude_code/package.py` gera `agents/memoria.md` a partir de `harness.SYSTEM`, `SEARCH_INSTRUCTIONS` e da tabela da §5.4
- [ ] **M10.4.2** — `llm-memory hook subagent-start` (data e contagem) e `hook subagent-stop` (`CHECK` no primeiro término de cada `agent_id`)

**Critérios de aprovação**

- [ ] O corpo gerado contém `SYSTEM` e `SEARCH_INSTRUCTIONS` literais; o `reason` do bloqueio é o `CHECK` literal
- [ ] Primeiro término bloqueia, segundo libera, por `agent_id`; outro `agent_type` nunca é bloqueado
- [ ] `tools` do subagente sem `ingest_event`
- [ ] Lint, formatação, suíte rápida e cobertura ≥ 90%

### M10.5 — Skill, empacotamento e documentação operacional

- [ ] **M10.5 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.5.1** — Skill `memoria` (§5.5)
- [ ] **M10.5.2** — Pacote global (D-E10-9) com subagente, skill, hooks e registro do MCP
- [ ] **M10.5.3** — README: instalação, configuração, o que é gravado e o que não é, registro da integração, custo esperado

**Critérios de aprovação**

- [ ] Pacote regenerado é idêntico ao versionado (teste)
- [ ] `--help` e README citam os novos comandos e os riscos da §10 que ficam com o usuário (segredos gravados como estão)
- [ ] Lint, formatação, suíte rápida e cobertura ≥ 90%

### M10.6 — Uso real e encerramento

- [ ] **M10.6 aprovado** — todos os submilestones entregues e todos os critérios de aprovação atendidos, com evidência

**Submilestones**

- [ ] **M10.6.1** — Instalação nesta máquina com `LLM_MEMORY_HOME` global
- [ ] **M10.6.2** — Uso real por 3 dias úteis (D-E10-1), registro da integração lido ao fim de cada dia
- [ ] **M10.6.3** — Medições: sessões gravadas sobre sessões encerradas, `event`s duplicados, `check`, `pending`, parcela de `memory` dita pelo assistente, delegações ao `memoria`, conferências feitas, respostas conferidas pelo responsável, custo por dia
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
| D-E10-3 | O que entra no texto do `event` | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: falas do usuário e texto do assistente (responsável, 16/12/2026); fora `tool_use`, `tool_result`, `thinking`, `image`, `isMeta` e as marcas injetadas (`system-reminder`, `task-notification`, `ide_opened_file`, `ide_selection`, `command-*`, `local-command-*`) com o conteúdo; de `pasted_content`, sai a marca e fica o texto colado, porque foi trazido pelo responsável |
| D-E10-4 | Gravar as transcrições de subagentes? | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: não. São trabalho de ferramenta (achado 5); o relatório chega à sessão principal como `tool_result`, já fora pela D-E10-3; e a leitura do `memoria` não volta à memória |
| D-E10-5 | Como saber o que já foi gravado | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: pelo `source` de cada `event`: `claude-code:<sessão>:<última linha gravada>`, até 200 caracteres (D-E2-9); a posição vive na mesma transação do `event`, sem arquivo de estado nem mudança de esquema |
| D-E10-6 | Um `event` por quê, e com que data | M10.2 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: um `event` por gravação (os turnos novos desde a anterior, `PreCompact` ou `SessionEnd`), com `occurred_at` do primeiro turno do trecho (achado 6); acima de 200 mil caracteres, vários `event`s cortados na fronteira de turno |
| D-E10-7 | Escrita em paralelo | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: trava de arquivo exclusiva em `LLM_MEMORY_HOME` em toda gravação do Claude Code; o segundo processo espera; a idempotência (D-E10-5) é conferida dentro da trava |
| D-E10-8 | Sessão encerrada sem `SessionEnd` (queda, tempo esgotado) | M10.3 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: na `SessionStart`, gravar os turnos novos das transcrições alteradas desde a última recuperação, de todos os projetos, antes de rodarem os 30 dias (achado 12) |
| D-E10-9 | Como instalar globalmente | M10.1 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: plugin local do Claude Code (subagente, skill, hooks e MCP num pacote só, instalado para o usuário, desinstalável de uma vez); comprovar na M10.1.4. Alternativa: copiar os arquivos para `~/.claude/` e registrar o MCP com `claude mcp add --scope user` |
| D-E10-10 | Limite de turnos do `memoria` | M10.4 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: `maxTurns: 10` no total, no lugar de 6 + 4 por fase; no limite, a saída sai marcada como parcial pelo Claude Code, em vez de não haver resposta (D-E7-4). Desvio do RF-29 registrado, medido na M10.6 (quantas leituras atingem o limite) |
| D-E10-11 (D22) | Meta do uso real | M10.6 | **Decidido em 16/12/2026** (responsável confirmou a proposta). **Proposta**: (a) 100% das sessões encerradas gravadas, 0 `event`s duplicados, `check` sem problemas; (b) conferência em 100% das leituras do `memoria`; (c) gasto dentro de D-E10-1. Qualidade das respostas e taxa de delegação medidas e registradas, sem meta (amostra de poucos dias) |

## 10. Riscos

| Risco | Mitigação |
|---|---|
| Formato da transcrição muda numa versão do Claude Code (achado 7) | Lista de tipos conhecidos; erro com o tipo no registro; recuperação regrava depois do conserto (D-E10-8) |
| `SessionEnd` não roda ou é cortado em 1,5 s (achado 8) | `PreCompact` também grava; recuperação na `SessionStart`; tempo medido na M10.1.3 |
| O assistente repete um valor antigo lido da memória e ele volta como fala nova, podendo levar a um `supersede` para o valor antigo | Medido na M10.6 (`decisions` com `supersede` de valor igual a um anterior); sem mudança de arquitetura na E10 |
| ≈ 29% de `memory` de conhecimento geral dito pelo assistente (E9) | Medido na M10.1.6 e na M10.6; decisão para uma etapa futura |
| Segredo ou dado pessoal colado numa sessão fica gravado para sempre (o `event` não muda) | Fora da arquitetura testada; documentado no README; pasta de dados fora de repositórios |
| O agente principal não delega ao `memoria` quando deveria | `description` do subagente; taxa de delegação medida na M10.6 |
| A extração erra no domínio de código e projetos | Medido à mão na M10.1.6 antes de qualquer código |
| Mudança de esquema numa etapa futura com dados reais | A E10 não muda o esquema; a próxima etapa que mudar precisa de migração |
