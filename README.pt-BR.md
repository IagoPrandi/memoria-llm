# llm-memory

[English](README.md) | **Português (Brasil)**

Memória persistente para AI Agents.

O `llm-memory` é uma memória de longo prazo inspirada na divisão entre consciente e subconsciente. No consciente (a `surface`) ficam as memórias que são verdade hoje, de acesso fácil ao agente. As memórias superadas ou desatualizadas descem para o subconsciente (as `depths`), abaixo da superfície, e só são consultadas quando necessário. Cada memória nasce de um acontecimento e guarda os trechos que a justificam (os gatilhos). Só entra na janela de contexto o que a pergunta exige, o que usa o contexto com mais eficiência e torna a recuperação dos fatos mais consistente.

Acontecimentos, gatilhos e memórias do subconsciente nunca mudam, o que garante registro contínuo, integridade e continuidade da informação. Isso também reduz o esforço de manutenção: só as pontas de cada árvore de memórias (os `head`s) precisam de cuidado.

## Sumário

- [llm-memory](#llm-memory)
  - [Sumário](#sumário)
  - [Arquitetura](#arquitetura)
    - [Conceitos](#conceitos)
    - [Fluxo](#fluxo)
    - [Memória global no Claude Code](#memória-global-no-claude-code)
    - [Armazenamento e integridade](#armazenamento-e-integridade)
    - [Organização do código](#organização-do-código)
  - [Resultados nos benchmarks](#resultados-nos-benchmarks)
    - [Bases pequenas (≈ 13 sessões por pergunta)](#bases-pequenas--13-sessões-por-pergunta)
    - [Histórico grande (170 sessões, ≈ 600 mil *tokens* por pergunta)](#histórico-grande-170-sessões--600-mil-tokens-por-pergunta)
    - [Custo](#custo)
  - [Requisitos](#requisitos)
  - [Instalação](#instalação)
  - [Configuração](#configuração)
  - [Uso no Claude Code](#uso-no-claude-code)
    - [Instalação](#instalação-1)
    - [O que é gravado](#o-que-é-gravado)
    - [Registro da integração](#registro-da-integração)
    - [Como usar](#como-usar)
    - [Riscos que ficam com o usuário](#riscos-que-ficam-com-o-usuário)
    - [Desinstalar e regenerar](#desinstalar-e-regenerar)
  - [Uso pela CLI](#uso-pela-cli)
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

1. **`ingestion`** (Claude Haiku 5.5): extrai de 0 a N `memory` de cada `event`. O código confere que cada `excerpt` aparece literalmente no texto. Cada `memory` nova vira um `head` `pending`.
2. **`consolidation`** (Claude Sonnet 5.5): compara o `title` novo com os `head`s e decide um resultado, gravado numa transação com o registro da decisão. Roda depois de cada `ingest` e sob demanda; erro do LLM deixa a `memory` `pending`.

   | Resultado | Efeito |
   |---|---|
   | `merge` | Mesma coisa que um `head`: o `event` passa a ser dele. |
   | `supersede` | Torna o `head` obsoleto: aponta para ele por `previous`, e ele desce para as `depths`. |
   | `branch` | Relacionada, sem tornar nada obsoleto: novo ramo. |
   | `late event` | Corresponde a uma `memory` antiga: vai `isolated` para as `depths`. |
   | `new root` | Sem relação: nova árvore. |
3. **Leitura por seleção:** o agente lê `list_heads()`, abre só a `memory` relevante com `open_memory(id)` e, se precisar do passado, segue `previous` um salto por vez. Acima de 150 `head`s, em vez da lista, usa `search_heads` (busca por palavras no `title` e nos `trigger`s).
4. **Conferência** (`llm-memory ask`): depois da resposta inicial, um turno obrigatório verifica se cada parte responde ao que foi perguntado. No limite de turnos não há resposta: a resposta não conferida nunca é devolvida.

### Memória global no Claude Code

Uma única memória por usuário, em `LLM_MEMORY_HOME`, compartilhada por todos os projetos. O plugin só liga as peças acima ao Claude Code; extração, `consolidation`, leitura e esquema são os mesmos.

```mermaid
flowchart LR
  S[Sessão do Claude Code] -->|PreCompact, SessionEnd, SessionStart| HK[llm-memory-hook]
  HK -->|segundo plano| REC[record / recover]
  REC -->|User: e Assistant:| ING[ingestion e consolidation]
  ING --> DB[(memory.db global)]
  P[Pergunta sobre o passado] --> M[subagente memoria]
  M -->|ferramentas de leitura| MCP[servidor MCP]
  MCP --> DB
  W["lembre que..."] -->|skill memoria| MCP
```

- **Gravação:** hooks gravam só as falas do usuário e o texto do assistente, em segundo plano e sem nunca interromper a sessão. A posição já gravada fica no `source` do `event`, e uma trava de arquivo permite uma escrita por vez, então nada é gravado duas vezes.
- **Leitura:** o subagente `memoria` usa o mesmo *harness* do `ask`. O hook `SubagentStop` impõe a conferência antes da resposta.
- **Operação:** a *skill* `memoria`, opcional, grava na hora o que o usuário pedir e roda `check` e `consolidate`.

### Armazenamento e integridade

Tudo fica num único `memory.db` (SQLite), numa pasta fora do repositório. Cada gravação é uma transação: uma queda deixa o estado anterior. `event`s, `trigger`s e `memory` das `depths` nunca mudam. `llm-memory check` verifica a integridade sem alterar nada.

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

Medidos no [LongMemEval](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) (versão *cleaned*), com juiz Claude Sonnet 5.5.

**Condições comparadas:** `agent_checked` é a memória (leitura pelas ferramentas MCP e conferência, como no `llm-memory ask`); `flat_dated` traz todas as memórias extraídas, datadas e sem árvore; `compacted` traz o histórico bruto resumido antes de passar de 150 mil *tokens*; `raw_truncated` traz só as sessões mais recentes que cabem em 150 mil *tokens*.

### Bases pequenas (≈ 13 sessões por pergunta)

| Perguntas | `flat_dated` | memória (`agent_checked`) |
|---|---|---|
| 14 perguntas | 14 | 14 |
| 8 *multi-session* | 7 | 7 |
| 15 inéditas, 3 tipos | 14 | **15** |

### Histórico grande (170 sessões, ≈ 600 mil *tokens* por pergunta)

| | Memória | `flat_dated` | `compacted` | `raw_truncated` |
|---|---|---|---|---|
| Acertos em 3 perguntas | **3** | 3 | 2 | 0 |
| *Tokens* lidos por resposta | 13 a 34 mil | 65 a 69 mil | 13 a 105 mil | ≈ 150 mil |
| Custo por resposta (US$) | **0,047** | 0,136 | 0,093 | 0,301 |

### Custo

| Item | Estimativa (US$) |
|---|---|
| Gravar uma sessão do Claude Code (extração e `consolidation`) | ≈ 0,011, subindo com o número de `head`s |
| `consolidation` por sessão, com 601 a 900 `head`s | ≈ 0,011 (até 60 `head`s: 0,004) |
| Montar a memória de 170 sessões | ≈ 1,8 (uma vez) |
| Responder uma pergunta com a memória | ≈ 0,047 |
| Ler pelo subagente `memoria` no Claude Code | 0 (roda no plano do Claude Code) |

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
| `ANTHROPIC_API_KEY` | sim, para chamar a API | — | Lida do ambiente ou do `.env` na raiz do repositório (`ANTHROPIC_API_KEY=...`); o ambiente vence. O valor nunca aparece em mensagem. |
| `LLM_MEMORY_EXTRACTION_MODEL` | não | `claude-haiku-5-5` | Modelo da extração. |
| `LLM_MEMORY_CONSOLIDATION_MODEL` | não | `claude-sonnet-5-5` | Modelo da `consolidation`. |
| `LLM_MEMORY_ANSWER_MODEL` | não | `claude-sonnet-5-5` | Modelo que responde no `ask`. |
| `OPENROUTER_API_KEY` | só para `eval --conditions rag` | — | *Embeddings* da condição `rag`. Mesma regra da `ANTHROPIC_API_KEY` (ambiente, ou o `.env` na raiz do repositório; o ambiente vence). Sem ela, a execução com `rag` é recusada na partida, antes de qualquer chamada paga. O valor nunca aparece em mensagem, resultado, relatório nem cache. |

O `.env` está no `.gitignore`; nunca o versione.

No Claude Code, `LLM_MEMORY_HOME` é uma pasta global, definida no ambiente do usuário (veja [Uso no Claude Code](#uso-no-claude-code)).

## Uso no Claude Code

Devido a limitações de integração com Claude Desktop (e similares), a memória funciona somente no Claude Code (em outros harness não foi testado). Um plugin local liga a memória ao Claude Code: grava todas as sessões sozinho e responde perguntas sobre o passado por um subagente `memoria`. Uma *skill* opcional grava na hora o que você pedir. O plugin leva subagente, *skill*, *hooks* e o registro do servidor MCP num pacote só, instalado para o usuário e desinstalável de uma vez.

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
6. Confira: encerre uma sessão curta e leia a última linha de `claude-code.jsonl`, na pasta de `LLM_MEMORY_HOME` (`result` `recorded`); depois rode `uv run llm-memory check` (código 0). Os hooks e o servidor MCP rodam por `uv run --directory <repositório>`, então o repositório precisa continuar na mesma pasta.

### O que é gravado

Gravado: as falas do usuário e o texto do assistente. Não é gravado: saída e chamadas de ferramenta, raciocínio, imagens, as marcas que o Claude Code injeta (inclusive `scheduled-task`) e as transcrições de subagentes. O conteúdo colado (`pasted_content`) entra sem a marca. Sessões anteriores à instalação não entram.

Quando grava: antes de cada compactação (`PreCompact`), no fim da sessão (`SessionEnd`) e, ao abrir uma sessão (`SessionStart`), recupera as transcrições de sessões que terminaram sem o hook. A gravação roda em segundo plano e consolida em seguida.

### Registro da integração

Cada gravação e cada recuperação acrescenta uma linha a `claude-code.jsonl`, em `LLM_MEMORY_HOME`, com `result` `recorded`, `nothing_new`, `no_memory` ou `failed` e contagens. Nunca traz texto da conversa. Falha vai só ao registro; a sessão segue normalmente.

### Como usar

Depois de instalado, não há nada a fazer para gravar: toda sessão é gravada sozinha. Basta trabalhar e perguntar.

- **Perguntar:** pergunte normalmente. O agente principal delega ao subagente `memoria`, que lê a memória, confere a resposta e a devolve.
- **Corrigir:** diga o fato novo em uma sessão ("agora moro em X"). Ele é gravado como qualquer fala e a `consolidation` decide se substitui o antigo. Nada é editado nem apagado.
- **Gravar na hora (opcional):** "lembre que..." grava a fala na hora, sem esperar o fim da sessão, pela *skill* `memoria`.
- **Integridade (opcional):** peça à *skill* um `check`, ou um `consolidate` se houver `pending`.

### Riscos que ficam com o usuário

- Segredo ou dado pessoal colado numa sessão fica gravado como está, para sempre: o `event` não muda e não há esquecimento.
- O assistente pode repetir um valor antigo lido da memória, e ele volta como fala nova.
- A primeira delegação ao `memoria` numa sessão nova pode falhar, porque o servidor MCP leva cerca de 5 s para conectar; o agente principal tenta de novo.
- Se o agente principal não delegar, peça "use o agente memoria".
- As transcrições do Claude Code somem em 30 dias; o que não foi gravado antes se perde.

### Desinstalar e regenerar

```bash
claude plugin uninstall llm-memory@llm-memory-local
claude plugin marketplace remove llm-memory-local
```

Remova também as quatro linhas de `permissions.allow`. Os dados em `LLM_MEMORY_HOME` ficam. Depois de mudar o texto de leitura do `harness`, regenere o pacote versionado (um teste confere que ele é idêntico ao gerado):

```bash
uv run python -m llm_memory.claude_code.package
```

## Uso pela CLI

Uso secundário: o uso diário é pelo Claude Code, acima.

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
| `claude-code`, `llm-memory-hook` | Usados pelos hooks do plugin, não à mão. |
| `eval DATASET` | Mede a memória e as condições de comparação em perguntas do LongMemEval. |

Exemplo, com `LLM_MEMORY_HOME` já definida:

```bash
uv run llm-memory ingest conversa.txt --source chat --occurred-at 2026-12-01T10:00:00
uv run llm-memory ask "Em que cidade eu moro?"
uv run llm-memory check
```

O servidor `serve` já vem registrado pelo plugin; sem chave da API, só `ingest_event` falha. Ele não faz a conferência do `ask`.

Avaliação, com os arquivos do LongMemEval baixados fora do repositório (opções em `--help`):

```bash
uv run llm-memory eval longmemeval_oracle.json --out <pasta-fora-do-repositório> \
    --max-cost-usd 1 --limit 5 --haystack longmemeval_s_cleaned.json --distractors 4
```

A condição `rag` é a recuperação clássica (BM25 e *embeddings* fundidos por RRF, até 20 mil *tokens* de contexto), para comparar com a memória. Ela nunca está nas condições padrão: recebe as mesmas sessões, o mesmo leitor e o mesmo juiz das outras, e só o contexto muda. Exige o extra opcional (`uv sync --extra rag`) e a `OPENROUTER_API_KEY`. Os vetores ficam em cache em `<--out>/rag_cache` e, com `rag`, o resumo traz a comparação pareada: acertos com o intervalo de Wilson de 95%, pares discordantes e o teste exato de McNemar, custo e latência por etapa. Rodada da E11 (o `agent` sempre vai com o `agent_checked`; as perguntas *knowledge-update* saem à parte):

```bash
uv sync --extra rag
uv run llm-memory eval longmemeval_m_cleaned.json --out <pasta-fora-do-repositório> \
    --full-sessions --sample-sessions 170 --question-id <id> --question-id <id> \
    --conditions rag,agent,agent_checked,flat_dated --max-cost-usd <limite>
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
- [PRDs de etapa](docs/PRDs/): especificação, achados medidos e milestones de cada etapa. A integração com o Claude Code está em [PRD-E10-uso-local.md](docs/PRDs/PRD-E10-uso-local.md).
- [WORKLOG.md](WORKLOG.md) e [docs/worklog/](docs/worklog/): registro de entregas, aprovações e ensaios.

## Suporte e contato

Mantido por IagoPrandi. O projeto não tem repositório remoto nem rastreador de issues; dúvidas vão direto ao mantenedor.

## Contribuindo

O trabalho segue etapas guiadas por PRD: toda mudança de código parte de um PRD de etapa aprovado, com milestones e critérios de aprovação registrados no WORKLOG. Antes de propor algo, leia o [PRD mãe](docs/PRDs/PRD_memoria-llm.md) e o [CLAUDE.md](CLAUDE.md).

## Licença

UNLICENSED: o repositório não tem arquivo de licença; todos os direitos são do mantenedor.
