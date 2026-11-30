# P4: context engineering (week 3, stretch) · tag `p4`

**Goal:** a smarter, cheaper agent.

**Done when:** repo map, history compaction and a search sub-agent are in, with before/after numbers measured on `fixtures/tasks.json` (steps, tokens, pass rate).

**Status:** stretch (D27). Only starts if P1–P3 are done. Resolve the open list first.

## Locked decisions that apply (see `../DECISIONS.md`)

| Area | IDs |
|---|---|
| Stretch, hard stop end of week 3 | D27 |
| Truncation is the only context control until now | D8 |
| Numbers come from the JSONL log | D19, D20 |

## Where it lands in the P1 design

- Repo map → system prompt built in `loop` (or a prompt module).
- Compaction → inside `loop.run_agent`, which owns history. Callers don't change.
- Search sub-agent → a second `LLM` adapter use inside `Toolbox.search` or a new tool.

## Steps

To be written after the open questions are settled.

## Open (from DECISIONS.md "Still open")

- Repo map format and size budget in the system prompt.
- History compaction trigger and method.
- Which model runs the search sub-agent.
- Metrics for before/after (steps, tokens, pass rate on `tasks.json`) (runs per task: 3, per P1 G20).
