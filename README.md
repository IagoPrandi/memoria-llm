# llm-memory

**English** | [Português (Brasil)](README.pt-BR.md)

Persistent memory for AI Agents.

`llm-memory` is a long-term memory inspired by the split between the conscious and the subconscious. The conscious (the `surface`) holds the memories that are true today, easy for the agent to reach. Superseded or outdated memories sink into the subconscious (the `depths`), below the surface, and are consulted only when needed. Each memory is born from an event and keeps the excerpts that justify it (the triggers). Only what the question requires enters the context window, which uses context more efficiently and makes fact retrieval more consistent.

Events, triggers and memories in the depths never change, which guarantees continuous records, integrity and continuity of information. It also reduces maintenance effort: only the tips of each memory tree (the `head`s) need care.

## Table of contents

- [llm-memory](#llm-memory)
  - [Table of contents](#table-of-contents)
  - [Architecture](#architecture)
    - [Concepts](#concepts)
    - [Flow](#flow)
    - [Global memory in Claude Code](#global-memory-in-claude-code)
    - [Storage and integrity](#storage-and-integrity)
    - [Code layout](#code-layout)
  - [Benchmark results](#benchmark-results)
    - [Small datasets (≈ 13 sessions per question)](#small-datasets--13-sessions-per-question)
    - [Large history (170 sessions, ≈ 600k *tokens* per question)](#large-history-170-sessions--600k-tokens-per-question)
    - [Cost](#cost)
  - [Requirements](#requirements)
  - [Installation](#installation)
  - [Configuration](#configuration)
  - [Usage in Claude Code](#usage-in-claude-code)
    - [Setup](#setup)
    - [What is recorded](#what-is-recorded)
    - [Integration log](#integration-log)
    - [How to use](#how-to-use)
    - [Risks that stay with the user](#risks-that-stay-with-the-user)
    - [Uninstall and regenerate](#uninstall-and-regenerate)
  - [Usage from the CLI](#usage-from-the-cli)
  - [Development](#development)
  - [Documentation](#documentation)
  - [Support and contact](#support-and-contact)
  - [Contributing](#contributing)
  - [License](#license)

## Architecture

### Concepts

| Term | What it is |
|---|---|
| `event` | Full text of an occurrence (a conversation, for example), stored as it arrived, with `occurred_at` and `source`. Never changes. |
| `memory` | A fact extracted from an `event`: a `title` in English (a subject-verb-object sentence that stands on its own) and its `trigger`s. |
| `trigger` | `event` ⇅ `memory` link: the literal excerpts (`excerpts`) of the `event` that justify the `title`, verified by code, and a telegraphic `description` of those excerpts. |
| `previous` | `memory` → `memory` link to the memory it makes obsolete or refines. `memory` items form trees: at most one `previous`, several successors. |
| `head` | Leaf of a tree: the current state. The `head`s form the `surface`; the rest stays in the `depths`. |

Old and new are relations between `memory` items, not dates: dates are only metadata and take part in no decision.

### Flow

```mermaid
flowchart LR
  A[Agent / CLI] -->|ingest_event| I[ingestion]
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

1. **`ingestion`** (Claude Haiku 5.5): extracts 0 to N `memory` items from each `event`. Code verifies that each `excerpt` appears literally in the text. Each new `memory` becomes a `pending` `head`.
2. **`consolidation`** (Claude Sonnet 5.5): compares the new `title` with the `head`s and decides on an outcome, recorded in one transaction together with the decision log. It runs after every `ingest` and on demand; an LLM error leaves the `memory` `pending`.

   | Outcome | Effect |
   |---|---|
   | `merge` | Same thing as a `head`: the `event` becomes part of it. |
   | `supersede` | Makes the `head` obsolete: points to it through `previous`, and it sinks into the `depths`. |
   | `branch` | Related, without making anything obsolete: new branch. |
   | `late event` | Matches an older `memory`: goes `isolated` into the `depths`. |
   | `new root` | Unrelated: new tree. |
3. **Selective reading:** the agent reads `list_heads()`, opens only the relevant `memory` with `open_memory(id)` and, if it needs the past, follows `previous` one hop at a time. Above 150 `head`s, instead of the list it uses `search_heads` (keyword search over the `title` and the `trigger`s).
4. **Verification** (`llm-memory ask`): after the initial answer, a mandatory turn checks that each part answers what was asked. When the turn limit is reached there is no answer: an unverified answer is never returned.

### Global memory in Claude Code

A single memory per user, in `LLM_MEMORY_HOME`, shared by all projects. The plugin only connects the pieces above to Claude Code; extraction, `consolidation`, reading and schema are the same.

```mermaid
flowchart LR
  S[Claude Code session] -->|PreCompact, SessionEnd, SessionStart| HK[llm-memory-hook]
  HK -->|background| REC[record / recover]
  REC -->|User: and Assistant:| ING[ingestion and consolidation]
  ING --> DB[(global memory.db)]
  P[Question about the past] --> M[memoria subagent]
  M -->|read tools| MCP[MCP server]
  MCP --> DB
  W["remember that..."] -->|memoria skill| MCP
```

- **Recording:** hooks record only the user's messages and the assistant's text, in the background and never interrupting the session. The already-recorded position is kept in the `event`'s `source`, and a file lock allows one write at a time, so nothing is recorded twice.
- **Reading:** the `memoria` subagent uses the same *harness* as `ask`. The `SubagentStop` hook enforces the verification before the answer.
- **Operation:** the optional `memoria` *skill* records on the spot whatever the user asks and runs `check` and `consolidate`.

### Storage and integrity

Everything lives in a single `memory.db` (SQLite), in a folder outside the repository. Each write is a transaction: a crash leaves the previous state. `event`s, `trigger`s and `memory` items in the `depths` never change. `llm-memory check` verifies integrity without changing anything.

### Code layout

```text
src/llm_memory/
├── storage/        SQLite, ids, transactions, check
├── ingestion/      extraction, verification of excerpts and description
├── consolidation/  steps 1–3 and the five outcomes
├── read/           list_heads, open_memory, open_event
├── evaluation/     LongMemEval dataset, conditions, judge, cost
├── harness.py      reading and verification before answering
├── llm.py          Anthropic API client and fake client for tests
├── mcp_server.py   MCP server (stdio)
├── claude_code/    session recording, hooks and Claude Code package generation
└── cli.py

claude-code/        Claude Code package (local marketplace and `llm-memory` plugin), generated
```

## Benchmark results

Measured on [LongMemEval](https://huggingface.co/datasets/xiaowu0162/longmemeval-cleaned) (*cleaned* version), with Claude Sonnet 5.5 as the judge.

**Conditions compared:** `agent_checked` is the memory (reading through the MCP tools and verification, as in `llm-memory ask`); `flat_dated` brings all extracted memories, dated and without a tree; `compacted` brings the raw history summarized before it exceeds 150k *tokens*; `raw_truncated` brings only the most recent sessions that fit in 150k *tokens*.

### Small datasets (≈ 13 sessions per question)

| Questions | `flat_dated` | memory (`agent_checked`) |
|---|---|---|
| 14 questions | 14 | 14 |
| 8 *multi-session* | 7 | 7 |
| 15 unseen, 3 types | 14 | **15** |

### Large history (170 sessions, ≈ 600k *tokens* per question)

| | Memory | `flat_dated` | `compacted` | `raw_truncated` |
|---|---|---|---|---|
| Correct answers in 3 questions | **3** | 3 | 2 | 0 |
| *Tokens* read per answer | 13k to 34k | 65k to 69k | 13k to 105k | ≈ 150k |
| Cost per answer (US$) | **0.047** | 0.136 | 0.093 | 0.301 |

### Cost

| Item | Estimate (US$) |
|---|---|
| Recording one Claude Code session (extraction and `consolidation`) | ≈ 0.011, growing with the number of `head`s |
| `consolidation` per session, with 601 to 900 `head`s | ≈ 0.011 (up to 60 `head`s: 0.004) |
| Building the memory of 170 sessions | ≈ 1.8 (one time) |
| Answering one question with the memory | ≈ 0.047 |
| Reading through the `memoria` subagent in Claude Code | 0 (runs on the Claude Code plan) |

## Requirements

- Windows (main platform and the only one on which the test suite is run).
- [uv](https://docs.astral.sh/uv/), which installs the Python 3.13 pinned in `.python-version` (the project accepts Python 3.12 or later).
- An Anthropic API key, for `ingest`, `consolidate`, `ask` and `eval`. `check` and reading through the MCP server do not call the API.

## Installation

In the repository folder (there is no remote to clone from):

```bash
uv sync
uv run llm-memory --version
```

Expected output:

```text
0.1.0
```

## Configuration

| Variable | Required | Default | Use |
|---|---|---|---|
| `LLM_MEMORY_HOME` | yes, except for `eval` | — | Absolute path of the data folder (`memory.db`), outside the repository. |
| `ANTHROPIC_API_KEY` | yes, to call the API | — | Read from the environment or from the `.env` at the repository root (`ANTHROPIC_API_KEY=...`); the environment wins. The value never appears in any message. |
| `LLM_MEMORY_EXTRACTION_MODEL` | no | `claude-haiku-5-5` | Extraction model. |
| `LLM_MEMORY_CONSOLIDATION_MODEL` | no | `claude-sonnet-5-5` | `consolidation` model. |
| `LLM_MEMORY_ANSWER_MODEL` | no | `claude-sonnet-5-5` | Model that answers in `ask`. |
| `OPENROUTER_API_KEY` | only for `eval --conditions rag` | — | Embeddings of the `rag` condition. Same rule as `ANTHROPIC_API_KEY` (environment, or the `.env` at the repository root; the environment wins). Without it the `rag` run is refused at the start, before any paid call. The value never appears in any message, result, report or cache. |

`.env` is in `.gitignore`; never commit it.

In Claude Code, `LLM_MEMORY_HOME` is a global folder, set in the user's environment (see [Usage in Claude Code](#usage-in-claude-code)).

## Usage in Claude Code

Because of integration limitations with Claude Desktop (and similar), the memory works only in Claude Code (other harnesses were not tested). A local plugin connects the memory to Claude Code: it records every session on its own and answers questions about the past through a `memoria` subagent. An optional *skill* records on the spot whatever you ask. The plugin bundles subagent, *skill*, *hooks* and the MCP server registration in a single package, installed for the user and removable in one step.

### Setup

1. In the repository folder: `uv sync`.
2. Set `LLM_MEMORY_HOME` as a user environment variable, pointing to a global folder outside any repository. On Windows (applies to new terminals):

   ```bash
   setx LLM_MEMORY_HOME "C:\Users\<user>\llm-memory-data"
   ```

   On POSIX, `export LLM_MEMORY_HOME=~/llm-memory-data` in the *shell* profile. The `ANTHROPIC_API_KEY` key stays in the environment or in the repository's `.env`; the package does not contain it.
3. Register the local marketplace and install the plugin:

   ```bash
   claude plugin marketplace add <repository>/claude-code
   claude plugin install llm-memory@llm-memory-local --scope user
   ```

   Claude Code then references the repository folder, without copying it.
4. Allow without a confirmation prompt only the four read tools, in `permissions.allow` of `~/.claude/settings.json`. `ingest_event` keeps asking for confirmation on every use:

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

5. Restart Claude Code.
6. Check: end a short session and read the last line of `claude-code.jsonl`, in the `LLM_MEMORY_HOME` folder (`result` `recorded`); then run `uv run llm-memory check` (exit code 0). The hooks and the MCP server run through `uv run --directory <repository>`, so the repository must stay in the same folder.

### What is recorded

Recorded: the user's messages and the assistant's text. Not recorded: tool output and calls, reasoning, images, the markers Claude Code injects (including `scheduled-task`) and subagent transcripts. Pasted content (`pasted_content`) is recorded without the marker. Sessions that predate the installation are not included.

When it records: before each compaction (`PreCompact`), at the end of the session (`SessionEnd`) and, when a session opens (`SessionStart`), it recovers the transcripts of sessions that ended without the hook. Recording runs in the background and consolidates right after.

### Integration log

Each recording and each recovery appends a line to `claude-code.jsonl`, in `LLM_MEMORY_HOME`, with `result` `recorded`, `nothing_new`, `no_memory` or `failed` and counts. It never contains conversation text. A failure goes only to the log; the session continues normally.

### How to use

Once installed, there is nothing to do to record: every session is recorded automatically. Just work and ask.

- **Ask:** ask normally. The main agent delegates to the `memoria` subagent, which reads the memory, verifies the answer and returns it.
- **Correct:** state the new fact in a session ("I now live in X"). It is recorded like any other message and `consolidation` decides whether it replaces the old one. Nothing is edited or deleted.
- **Record on the spot (optional):** "remember that..." records the message immediately, without waiting for the end of the session, through the `memoria` *skill*.
- **Integrity (optional):** ask the *skill* for a `check`, or a `consolidate` if there are `pending` items.

### Risks that stay with the user

- A secret or personal data pasted into a session stays recorded as is, forever: the `event` does not change and there is no forgetting.
- The assistant may repeat an old value read from the memory, and it comes back as a new message.
- The first delegation to `memoria` in a new session may fail, because the MCP server takes about 5 s to connect; the main agent tries again.
- If the main agent does not delegate, ask "use the memoria agent".
- Claude Code transcripts disappear after 30 days; whatever was not recorded before then is lost.

### Uninstall and regenerate

```bash
claude plugin uninstall llm-memory@llm-memory-local
claude plugin marketplace remove llm-memory-local
```

Also remove the four `permissions.allow` lines. The data in `LLM_MEMORY_HOME` stays. After changing the `harness` reading text, regenerate the versioned package (a test checks that it is identical to the generated one):

```bash
uv run python -m llm_memory.claude_code.package
```

## Usage from the CLI

Secondary use: daily use is through Claude Code, above.

```bash
uv run llm-memory --help
```

| Command | What it does |
|---|---|
| `ingest FILE` | Ingests a conversation (text file, or `-` for *stdin*) and consolidates. Options: `--source`, `--occurred-at ISO8601`. |
| `consolidate` | Consolidates the `pending` `memory` items. |
| `check` | Verifies memory integrity without changing anything. |
| `ask QUESTION` | Answers from the memory, with verification before printing. Option: `--date YYYY-MM-DD` (the date the model takes as today). |
| `serve` | Starts the MCP server over stdio, with `list_heads`, `search_heads` (for large memories), `open_memory`, `open_event` and `ingest_event`. |
| `claude-code`, `llm-memory-hook` | Used by the plugin's hooks, not by hand. |
| `eval DATASET` | Measures the memory and the comparison conditions on LongMemEval questions. |

Example, with `LLM_MEMORY_HOME` already set:

```bash
uv run llm-memory ingest conversa.txt --source chat --occurred-at 2026-12-01T10:00:00
uv run llm-memory ask "Which city do I live in?"
uv run llm-memory check
```

The `serve` server comes already registered by the plugin; without an API key, only `ingest_event` fails. It does not perform the `ask` verification.

Evaluation, with the LongMemEval files downloaded outside the repository (options in `--help`):

```bash
uv run llm-memory eval longmemeval_oracle.json --out <folder-outside-the-repository> \
    --max-cost-usd 1 --limit 5 --haystack longmemeval_s_cleaned.json --distractors 4
```

The `rag` condition is the classic retrieval (BM25 and embeddings fused by RRF, up to 20 thousand *tokens* of context), to compare with the memory. It is never in the default conditions: it gets the same sessions, the same reader and the same judge as the others, and only the context changes. It needs the optional extra (`uv sync --extra rag`) and `OPENROUTER_API_KEY`. The vectors are cached in `<--out>/rag_cache`, and with `rag` the summary adds the paired comparison: correct answers with the 95% Wilson interval, discordant pairs and the exact McNemar test, cost and latency per stage. Round of E11 (`agent` always goes with `agent_checked`; the *knowledge-update* questions are reported apart):

```bash
uv sync --extra rag
uv run llm-memory eval longmemeval_m_cleaned.json --out <folder-outside-the-repository> \
    --full-sessions --sample-sessions 170 --question-id <id> --question-id <id> \
    --conditions rag,agent,agent_checked,flat_dated --max-cost-usd <limit>
```

Exit codes:

| Code | Meaning |
|---|---|
| 0 | Success. |
| 1 | Missing or invalid configuration; for `check`, memory not yet created. |
| 2 | No subcommand given. |
| 3 | `check` found problems. |
| 4 | `ingest`: no valid `memory` extracted; nothing recorded. |
| 5 | `eval`: cost ceiling reached. |
| 6 | `ingest`, `consolidate`: a `memory` was left `pending`. |
| 7 | `ask`: turn limit reached, no answer. |

In `claude-code`, 0 is recorded or nothing new, 1 is failure (the `failed` line is in the log) and 6 is recorded with a `memory` still `pending`.

## Development

```bash
uv sync
uv run ruff check .
uv run ruff format --check .
uv run pytest
```

The suite uses a fake LLM client and never calls the API. Minimum coverage is 90% (`--cov-fail-under=90` in `pyproject.toml`).

## Documentation

The project documents are written in Portuguese (Brazil).

- [Parent PRD](docs/PRDs/PRD_memoria-llm.md): problem, requirements, architecture, plan by stages and decisions.
- [Stage PRDs](docs/PRDs/): specification, measured findings and milestones of each stage. The Claude Code integration is in [PRD-E10-uso-local.md](docs/PRDs/PRD-E10-uso-local.md).
- [WORKLOG.md](WORKLOG.md) and [docs/worklog/](docs/worklog/): log of deliveries, approvals and trials.

## Support and contact

Maintained by IagoPrandi. The project has no remote repository or issue tracker; questions go straight to the maintainer.

## Contributing

Work follows PRD-guided stages: every code change starts from an approved stage PRD, with milestones and approval criteria recorded in the WORKLOG. Before proposing anything, read the [parent PRD](docs/PRDs/PRD_memoria-llm.md) and [CLAUDE.md](CLAUDE.md).

## License

UNLICENSED: the repository has no license file; all rights belong to the maintainer.
