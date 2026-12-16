---
name: memoria
description: Writes to the persistent memory what the user states explicitly. Use when the user says "lembre que", "anote que", "guarde que", "remember that", "note that", "keep in mind", or corrects a stored fact with "isso mudou", "está errado", "that changed", "that is wrong"; also to check the memory integrity or consolidate it. Questions about the past go to the memoria agent, not to this skill.
---
# Persistent memory: writing and integrity

This skill writes to the persistent memory through the MCP tool `mcp__plugin_llm-memory_memoria__ingest_event`.
Reading is not part of it: for any question about the user's past facts, preferences, decisions or
events, delegate to the `memoria` agent.

## Explicit recording

When the user asks to remember something ("lembre que...", "anote que...", "remember that..."),
call `ingest_event` once with:

- `text`: the user's own words, literally, exactly as written, without paraphrase, summary,
  translation or added context;
- `source`: `claude-code-explicit`;
- `occurred_at`: the current date and time in ISO 8601 (include the offset), when you know it.

Then tell the user that it was recorded. The tool asks for the user's confirmation at each use;
never try to bypass it. Do not record anything the user did not ask to record.

## Correction

When the user says a stored fact changed or is wrong ("isso mudou", "está errado", "that changed"),
record the new statement the same way: an explicit recording of the user's own words. The
consolidation decides whether the new memory supersedes the old one. Never edit or delete anything
in the memory: events never change and there is no forgetting.

## Integrity

- To check the memory, run `uv run --directory <repository> llm-memory check` and read the exit
  code: 0 is healthy; 1 is a missing configuration or a memory not created yet; 3 means the check
  found problems (report them to the user; fix nothing by hand).
- When `ingest_event` (or the check) reports `pending` memories, run
  `uv run --directory <repository> llm-memory consolidate`: exit code 0 is done and 6 means some
  memory is still `pending` (report it).
- `<repository>` is the folder of the llm-memory repository (the plugin lives in its
  `claude-code` folder).
