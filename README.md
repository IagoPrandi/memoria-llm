# llm-memory

Memória persistente para LLMs, local e em Python.

**Estado:** experimental, em desenvolvimento (versão 0.1.0). Etapas E0 a E9 concluídas em 15/12/2026; sem repositório remoto e sem CI.

O `llm-memory` dá a um agente LLM uma memória de longo prazo que entrega primeiro o estado vigente de cada fato, guarda o histórico e o motivo de cada mudança sem carregá-los à toa, e se mantém consistente quando os fatos mudam. Não usa *embeddings* nem banco vetorial: o agente lê os títulos das memórias e escolhe o que abrir, como na descoberta de *skills*. O acesso é por um servidor MCP local ou pela CLI, que também responde perguntas com conferência obrigatória antes de devolver a resposta.

## Sumário

- [Arquitetura](#arquitetura)
- [Resultados nos benchmarks](#resultados-nos-benchmarks)
- [Requisitos](#requisitos)
- [Instalação](#instalação)
- [Configuração](#configuração)
- [Uso](#uso)
- [Uso no Claude Code](#uso-no-claude-code)
- [Desenvolvimento](#desenvolvimento)
- [Documentação](#documentação)
- [Suporte e contato](#suporte-e-contato)
- [Contribuindo](#contribuindo)
- [Licença](#licença)

## Arquitetura

### Conceitos

| Termo | O que é |
|---|---|
| `event` | Texto completo de um acontecimento (uma conversa, por exemplo), guardado como chegou, com `occurred_at` e `source`. Nunca muda. |
| `memory` | Um fato extraído de um `event`: um `title` em inglês (frase sujeito-verbo-objeto que se sustenta sozinha) e os seus `trigger`s. |
| `trigger` | Ligação `event` ⇅ `memory`: os trechos literais (`excerpts`) do `event` que justificam o `title`, conferidos por código, e uma `description` telegráfica desses trechos. |
| `previous` | Ligação `memory` → `memory` que ela torna obsoleta ou refina. As `memory` formam árvores: no máximo uma `previous`, vários sucessores. |
| `head` | Folha de uma árvore: o estado vigente. Os `head`s formam a `surface`; o resto fica nas `depths`. |

Antigo e novo são relações entre `memory`, não datas: as datas são só metadados e não entram em nenhuma decisão.

### Fluxo

```mermaid
flowchart LR
  A[Agente / CLI] -->|ingest_event| I[ingestion]
  I -->|event, triggers| DB[(SQLite: depths)]
  I -->|pending head| H[(SQLite heads: surface)]
  H --> C[consolidation]
  DB --> C
  C -->|merge, supersede, branch, new root| H
  C -->|superseded, isolated| DB
  A -->|list_heads, search_heads, open_memory, open_event| R[read]
  R --> H
  R --> DB
```

1. **`ingestion`** (Claude Haiku 5.5 por padrão): extrai de 1 a N `memory` de cada `event`. O código confere que cada `excerpt` aparece literalmente no texto e pede nova seleção até 2 vezes; a `description` com palavra fora dos trechos é marcada como paráfrase (`[paraphrase]`). Cada `memory` nova vira um `head` `pending`.
2. **`consolidation`** (Claude Sonnet 5.5 por padrão): em até 2 chamadas por `event`, compara o `title` novo com os `head`s, percorre o caminho até a raiz dos relacionados e decide um resultado, gravado numa transação com o registro da decisão (tabela `decisions`):

   | Resultado | Efeito |
   |---|---|
   | `merge` | Trata da mesma coisa que um `head`: o `event` passa a ser dele; o `head` mantém `id` e `title`. |
   | `supersede` | Torna o `head` obsoleto: aponta para ele por `previous`, e ele desce para as `depths`. |
   | `branch` | Relacionada, sem tornar nada obsoleto: novo ramo a partir da `memory` mais específica do caminho. |
   | `late event` | Corresponde a uma `memory` antiga que já existe: vai `isolated` para as `depths`. |
   | `new root` | Sem relação: nova árvore. |

   Roda depois de cada `ingest` e sob demanda (`llm-memory consolidate`). Recusa ou erro do LLM deixa a `memory` `pending`.
3. **Leitura por seleção:** o agente lê `list_heads()` (`id`, `title`, `previous` e as `description`s dos `trigger`s de cada `head`; acima de 150 `head`s, no *harness*, só a contagem e a busca `search_heads`, descrita abaixo), abre só a `memory` relevante com `open_memory(id)` e, se precisar do passado, segue `previous` um salto por vez. A `memory` aberta entrega os `trigger`s, o `title` da `previous` e o texto datado dos seus `event`s (acima de 20.000 caracteres, só janelas de 1.000 em torno dos trechos); nunca os outros sucessores da `previous`.
4. **Harness com conferência** (`llm-memory ask`): o laço do agente roda dentro do projeto. Depois da resposta inicial (até 6 turnos de ferramentas), um turno obrigatório de conferência (até 4 turnos) verifica se cada parte responde exatamente ao que foi perguntado, conforme o que foi aberto. No limite de turnos não há resposta: a resposta não conferida nunca é devolvida.

### Escala (E9)

Nenhuma chamada recebe uma lista que cresce com o histórico. Os limiares:

| Limiar | Valor | Efeito |
|---|---|---|
| `K_PER_NODE` | 20 | Acima de 60 `head`s elegíveis, a `consolidation` recebe, por `memory` nova, só os 20 melhores candidatos da busca (bm25) mais os de mesmo `title`. |
| `LIST_LIMIT` | 150 `head`s | No *harness* (`ask`, `eval`), acima disso a primeira mensagem traz só a contagem de `head`s e o modelo ganha `search_heads`. |
| `search_heads(query, limit)` | 20 por padrão, no máximo 50 | Os `head`s cujo `title` ou `triggers` mais casam com as palavras da consulta, no formato do `list_heads`. Busca por palavras, não por sentido: o modelo pesquisa várias vezes antes de concluir que não há registro. Também é uma ferramenta do servidor MCP. |
| `FLAT_LIMIT` | 200 mil *tokens* | `flat_dated` não roda (`not_run`, fora do juiz) se a mensagem estimada passa disso. |
| `COMPACT_AT` e `SUMMARY_MAX` | 150 mil e 10 mil *tokens* | Condição `compacted`: resume o contexto acumulado antes de passar de 150 mil, com resumo de até 10 mil. `raw_truncated` guarda as sessões mais recentes que cabem em 150 mil. |

O `result.json` de cada pergunta guarda `per_event` (por `event`: `head`s antes de consolidar e uso e custo da extração e da consolidação); o resumo do `eval` traz, por pergunta, a razão do custo da `consolidation` por `event` nos 50 últimos sobre os 50 primeiros acima de 60 `head`s (alvo: até 1,5) e o custo por faixa de `head`s (0-60, 61-300, 301-600, 601-900, 901+). Um `result.json` sem `per_event` é recusado: use outra pasta `--out`.

*Tokens* são estimados por caracteres ÷ 3. O ensaio sem custo (`tests/evaluation/test_scale_rehearsal.py`) roda o `eval` num histórico sintético de 210 `event`s acima de todos os limiares e confere o teto de cada mensagem.

### Armazenamento e integridade

Tudo fica num único `memory.db` (SQLite, biblioteca padrão), numa pasta fora do repositório. Tabelas principais: `events`, `heads`, `memories` (`superseded`, `isolated`, `merged`), `triggers`, `decisions` e `memory_ids` (alocador único de `id`s). Cada gravação é uma transação: uma queda deixa o estado anterior. `event`s, `trigger`s e `memory` das `depths` nunca mudam; um `head` muda só ao ser consolidado e ao receber um `event` por `merge`. `llm-memory check` verifica a integridade sem alterar nada.

### Organização do código

```text
src/llm_memory/
├── storage/        SQLite, ids, transações, check
├── ingestion/      extração, conferência dos excerpts e da description
├── consolidation/  passos 1–3 e os cinco resultados
├── read/           list_heads, open_memory, open_event
├── evaluation/     conjunto LongMemEval, condições, juiz, custo
├── harness.py      leitura e conferência antes de responder
├── llm.py          cliente da API da Anthropic e cliente falso para testes
├── mcp_server.py   servidor MCP (stdio)
├── claude_code/    gravação das sessões, hooks e geração do pacote do Claude Code
└── cli.py

claude-code/        pacote do Claude Code (marketplace local e plugin `llm-memory`), gerado
```

## Resultados nos benchmarks

Medidos no [LongMemEval](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) (versão *cleaned*), com juiz Claude Sonnet 5.5. As amostras são pequenas: os números indicam direção, não taxa fina.

**Condições comparadas:** `agent_checked` é a memória (leitura pelas ferramentas MCP e conferência, como no `llm-memory ask`); `flat_dated` traz todas as memórias extraídas, datadas e sem árvore; `compacted` traz o histórico bruto resumido antes de passar de 150 mil *tokens*; `raw_truncated` traz só as sessões mais recentes que cabem em 150 mil *tokens*.

### Bases pequenas (≈ 13 sessões por pergunta)

| Etapa | Perguntas | `flat_dated` | memória (`agent_checked`) |
|---|---|---|---|
| E7 | 14 | 14 | 14 |
| E8 | 8 *multi-session* | 7 | 7 |
| E8 | 15 inéditas, 3 tipos | 14 | **15** |

A memória empata com `flat_dated` e a supera por 1. A conferência não piorou nenhuma resposta.

### Histórico grande (170 sessões, ≈ 600 mil *tokens* por pergunta)

| | Memória | `flat_dated` | `compacted` | `raw_truncated` |
|---|---|---|---|---|
| Acertos em 3 perguntas | **3** | 3 | 2 | 0 |
| *Tokens* lidos por resposta | 13 a 34 mil | 65 a 69 mil | 13 a 105 mil | ≈ 150 mil |
| Custo por resposta (US$) | **0,047** | 0,136 | 0,093 | 0,301 |

- A compactação perdeu itens no resumo, e o contexto truncado não alcança evidências antigas.
- Com a busca, o custo da `consolidation` por sessão sobe pouco com o tamanho da memória: de US$ 0,0044 (até 60 `head`s) para US$ 0,0108 (601 a 900). Sem busca, chegava a US$ 0,040 com 539 `head`s.
- Montar a memória custa ≈ US$ 1,8 por pergunta (uma vez). A compactação gasta ≈ US$ 1,3 em resumos.
- Nesse conjunto, 98,7% das decisões da `consolidation` criaram uma raiz nova: as sessões tratam de assuntos sem relação entre si. O acerto veio da busca e da conferência. O ganho de ligar versões de um fato numa base grande ainda não foi medido.

## Requisitos

- Windows (plataforma principal e a única em que a suíte é rodada).
- [uv](https://docs.astral.sh/uv/), que instala o Python 3.13 fixado em `.python-version` (o projeto aceita Python 3.12 ou superior).
- Uma chave da API da Anthropic, para `ingest`, `consolidate`, `ask` e `eval`. `check` e a leitura pelo servidor MCP não chamam a API.

## Instalação

Na pasta do repositório (não há remoto para clonar):

```bash
uv sync
uv run llm-memory --version
```

Saída esperada:

```text
0.1.0
```

## Configuração

| Variável | Obrigatória | Padrão | Uso |
|---|---|---|---|
| `LLM_MEMORY_HOME` | sim, exceto no `eval` | — | Caminho absoluto da pasta dos dados (`memory.db`), fora do repositório. |
| `ANTHROPIC_API_KEY` | para chamar a API | — | Lida do ambiente ou do `.env` na raiz do repositório (`ANTHROPIC_API_KEY=...`); o ambiente vence. O valor nunca aparece em mensagem. |
| `LLM_MEMORY_EXTRACTION_MODEL` | não | `claude-haiku-5-5` | Modelo da extração. |
| `LLM_MEMORY_CONSOLIDATION_MODEL` | não | `claude-sonnet-5-5` | Modelo da `consolidation`. |
| `LLM_MEMORY_ANSWER_MODEL` | não | `claude-sonnet-5-5` | Modelo que responde no `ask`. |

O `.env` está no `.gitignore`; nunca o versione.

No uso pelo Claude Code, `LLM_MEMORY_HOME` aponta uma pasta global, fora de qualquer repositório, e é definida no ambiente do usuário (veja [Uso no Claude Code](#uso-no-claude-code)). A chave fica no ambiente ou no `.env` da raiz do repositório; o pacote do Claude Code não a contém.

## Uso

```bash
uv run llm-memory --help
```

| Comando | O que faz |
|---|---|
| `ingest FILE` | Ingere uma conversa (arquivo de texto ou `-` para *stdin*) e consolida. Opções: `--source`, `--occurred-at ISO8601`. |
| `consolidate` | Consolida as `memory` `pending`. |
| `check` | Verifica a integridade da memória sem alterar nada. |
| `ask QUESTION` | Responde a partir da memória, com conferência antes de imprimir. Opção: `--date YYYY-MM-DD` (a data que o modelo toma como hoje). |
| `serve` | Inicia o servidor MCP por stdio, com `list_heads`, `search_heads` (para memória grande), `open_memory`, `open_event` e `ingest_event`. |
| `claude-code record TRANSCRIPT` | Grava os turnos novos da transcrição de uma sessão do Claude Code. Opção: `--event`. Rodado pelos hooks, não à mão. |
| `claude-code recover PROJECTS_DIR` | Grava as transcrições alteradas desde a última recuperação, em todos os projetos, e consolida. Rodado pelo hook de abertura. |
| `llm-memory-hook EVENTO` | Entrada leve dos hooks: `pre-compact`, `session-end`, `session-start`, `subagent-start` ou `subagent-stop`. Sai sempre com 0; a falha vai ao registro. |
| `eval DATASET` | Mede as condições `agent_plain`, `agent`, `agent_checked` e `flat_dated` em perguntas do LongMemEval; `compacted` e `raw_truncated` são para os históricos grandes do `longmemeval_m`. |

Exemplo, com `LLM_MEMORY_HOME` já definida:

```bash
uv run llm-memory ingest conversa.txt --source chat --occurred-at 2026-12-01T10:00:00
uv run llm-memory ask "Em que cidade eu moro?"
uv run llm-memory check
```

Registrar o servidor no Claude Code:

```bash
claude mcp add llm-memory --env LLM_MEMORY_HOME=<pasta-dos-dados> -- \
    uv run --directory <caminho-do-repositório> llm-memory serve
```

Sem chave da API, o servidor inicia e só `ingest_event` falha. O servidor não faz a conferência do `ask`.

Avaliação, com os arquivos do LongMemEval baixados fora do repositório:

```bash
uv run llm-memory eval longmemeval_oracle.json --out <pasta-fora-do-repositório> \
    --max-cost-usd 1 --limit 5 --haystack longmemeval_s_cleaned.json --distractors 4
```

Opções do `eval` da E9 (escala):

| Opção | Efeito |
|---|---|
| `--conditions LISTA` | Condições a rodar, separadas por vírgula, entre `agent_plain`, `agent`, `agent_checked`, `flat_dated`, `compacted` e `raw_truncated`. Padrão: as quatro da E8, com as mesmas chamadas de antes. `agent` e `agent_checked` saem da mesma chamada e vão juntas; sem `agent_plain`, o resumo não traz o objetivo O1. Nome desconhecido ou repetido é erro, e retomar uma pasta de saída com outras condições também. |
| `--full-sessions` | Ingere as sessões inteiras (turnos `User:` e `Assistant:`), não só as do usuário. Exige `answer_session_ids` em todo registro do arquivo. |
| `--sample-sessions N` | Mantém as sessões de evidência (`answer_session_ids`) e sorteia as demais (semente fixa por pergunta) até N por pergunta. Também exige `answer_session_ids`. |

Ensaio do `longmemeval_m` (piloto de uma pergunta, ≈ US$ 4,2 estimados, teto de US$ 6):

```bash
uv run llm-memory eval longmemeval_m_cleaned.json --out <pasta-fora-do-repositório> \
    --max-cost-usd 6 --limit 1 --full-sessions --sample-sessions 170 \
    --conditions agent,agent_checked,flat_dated,compacted,raw_truncated
```

Códigos de saída:

| Código | Significado |
|---|---|
| 0 | Sucesso. |
| 1 | Configuração ausente ou inválida; no `check`, memória ainda não criada. |
| 2 | Nenhum subcomando informado. |
| 3 | `check` encontrou problemas. |
| 4 | `ingest`: nenhuma `memory` válida extraída; nada gravado. |
| 5 | `eval`: teto de custo atingido. |
| 6 | `ingest`, `consolidate`: sobrou `memory` `pending`. |
| 7 | `ask`: limite de turnos atingido, sem resposta. |

No `claude-code`, 0 é gravado ou nada novo, 1 é falha (a linha `failed` está no registro) e 6 é gravado com `memory` ainda `pending`.

## Uso no Claude Code

Um plugin local liga a memória ao Claude Code: grava as sessões sozinho, responde perguntas sobre o passado por um subagente `memoria` e grava afirmações explícitas por uma *skill*. O plugin leva subagente, *skill*, *hooks* e o registro do servidor MCP num pacote só, instalado para o usuário e desinstalável de uma vez.

### Instalação

1. Na pasta do repositório: `uv sync`.
2. Defina `LLM_MEMORY_HOME` como variável de ambiente do usuário, com uma pasta global fora de qualquer repositório. No Windows (vale para novos terminais):

   ```bash
   setx LLM_MEMORY_HOME "C:\Users\<usuário>\llm-memory-data"
   ```

   Em POSIX, `export LLM_MEMORY_HOME=~/llm-memory-data` no perfil do *shell*. A chave `ANTHROPIC_API_KEY` fica no ambiente ou no `.env` do repositório; o pacote não a contém.
3. Registre o marketplace local e instale o plugin:

   ```bash
   claude plugin marketplace add <repositório>/claude-code
   claude plugin install llm-memory@llm-memory-local --scope user
   ```

   O Claude Code passa a referenciar a pasta do repositório, sem copiá-la.
4. Libere sem pedir confirmação só as quatro ferramentas de leitura, em `permissions.allow` do `~/.claude/settings.json`. `ingest_event` continua pedindo confirmação a cada uso:

   ```json
   {
     "permissions": {
       "allow": [
         "mcp__plugin_llm-memory_memoria__list_heads",
         "mcp__plugin_llm-memory_memoria__search_heads",
         "mcp__plugin_llm-memory_memoria__open_memory",
         "mcp__plugin_llm-memory_memoria__open_event"
       ]
     }
   }
   ```

5. Reinicie o Claude Code.

### O que é gravado

Gravado: as falas do usuário e o texto do assistente. Não é gravado: saída e chamadas de ferramenta, raciocínio, imagens, as marcas que o Claude Code injeta (inclusive `scheduled-task`) e as transcrições de subagentes. O conteúdo colado (`pasted_content`) entra sem a marca. Sessões anteriores à instalação não entram.

Quando grava: antes de cada compactação (`PreCompact`), no fim da sessão (`SessionEnd`) e, na abertura de uma sessão, a recuperação (`SessionStart`) das transcrições alteradas desde a última recuperação, para cobrir sessões que terminaram sem o hook. A primeira recuperação só marca a data. A gravação roda em segundo plano e consolida em seguida.

### Registro da integração

Cada gravação e cada recuperação acrescenta uma linha a `claude-code.jsonl`, na pasta de `LLM_MEMORY_HOME`, com `at`, `event`, `session_id`, `result` e contagens (de sessões, de `event`s, de `memory` e de `pending`). Nunca traz texto da conversa nem mensagem de exceção. Resultados:

| `result` | Significado |
|---|---|
| `recorded` | Houve turnos novos e foram gravados. |
| `nothing_new` | Nada novo desde a última gravação. |
| `no_memory` | Os turnos novos não renderam `memory` válida; o trecho fica marcado como tratado e não é extraído de novo. |
| `failed` | Falhou; o campo `code` traz só o nome do erro. A sessão do Claude Code segue normalmente. |

### Como usar

- **Perguntar:** pergunte normalmente. O agente principal delega ao subagente `memoria`, que lê a memória, confere a resposta contra a pergunta antes de devolvê-la e responde no plano do Claude Code.
- **Gravação explícita:** "lembre que...", "anote que...". A *skill* `memoria` chama `ingest_event` com a sua fala literal, sem paráfrase (`source` `claude-code-explicit`).
- **Correção:** "isso mudou", "está errado". É uma nova gravação explícita; a `consolidation` decide se a `memory` nova substitui a antiga. Nada é editado nem apagado.
- **Integridade:** a *skill* também roda `llm-memory check` e `consolidate` quando há `pending`.

### Custo esperado

Cerca de US$ 0,011 por sessão gravada (extração e `consolidation`), subindo com o número de `head`s. A leitura pelo `memoria` roda no plano do Claude Code, sem custo de API.

### Riscos que ficam com o usuário

- Segredo ou dado pessoal colado numa sessão fica gravado como está, para sempre: o `event` não muda e não há esquecimento.
- O assistente pode repetir um valor antigo lido da memória, e ele volta como fala nova.
- O servidor MCP do plugin leva cerca de 5 s para conectar; a primeira delegação ao `memoria` numa sessão nova pode falhar (o agente principal tenta de novo).
- A delegação depende da `description` do subagente: se o agente principal não delegar, peça "use o agente memoria".
- As transcrições do Claude Code somem em 30 dias; o que não foi gravado antes disso se perde.

### Desinstalar e regenerar

```bash
claude plugin uninstall llm-memory@llm-memory-local
claude plugin marketplace remove llm-memory-local
```

Remova também as quatro linhas de `permissions.allow`. Os dados em `LLM_MEMORY_HOME` ficam. Depois de mudar o texto de leitura do `harness`, regenere o pacote versionado (um teste confere que ele é idêntico ao gerado):

```bash
uv run python -m llm_memory.claude_code.package
```

## Desenvolvimento

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

A suíte usa um cliente LLM falso e nunca chama a API. A cobertura mínima é 90% (`--cov-fail-under=90` no `pyproject.toml`).

## Documentação

- [PRD mãe](docs/PRDs/PRD_memoria-llm.md): problema, requisitos, arquitetura, plano por etapas e decisões.
- [PRDs de etapa](docs/PRDs/): especificação, achados medidos e milestones de cada etapa (E0 a E9).
- [WORKLOG.md](WORKLOG.md) e [docs/worklog/](docs/worklog/): registro de entregas, aprovações e ensaios.

## Suporte e contato

Mantido por IagoPrandi. O projeto não tem repositório remoto nem rastreador de issues; dúvidas vão direto ao mantenedor.

## Contribuindo

O trabalho segue etapas guiadas por PRD: toda mudança de código parte de um PRD de etapa aprovado, com milestones e critérios de aprovação registrados no WORKLOG. Antes de propor algo, leia o [PRD mãe](docs/PRDs/PRD_memoria-llm.md) e o [CLAUDE.md](CLAUDE.md).

## Licença

UNLICENSED: o repositório não tem arquivo de licença; todos os direitos são do mantenedor.
