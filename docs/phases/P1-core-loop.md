# P1: core loop CLI (week 1) · tag `p1`

**Goal:** a hand-written agent that fixes a bug in a local repo from the command line.

**Done when:** `issue2pr run --repo <copy of fixtures/minilib> --task "<text>"` passes ≥9 of 18 runs (6 tasks × 3) on Gemini, caps enforced, JSONL log written, unit tests green.

**Status:** decisions done (G1–G25 confirmed 2026-11-29/30/12-01). Build in progress: 1.1–1.3 done. Next: step 1.4.

## Locked decisions that apply (see `../DECISIONS.md`)

| Area | IDs |
|---|---|
| No framework, loop is ours | D1 |
| LLM providers, wrapper, function calling, fallback | D2, D3, D4, D5 |
| Tools: 6 incl. `finish`, edit/create rule, truncation | D6, D7, D8, D13 |
| Caps and exit codes | D9, D10 |
| Harness verdict (never trust the agent) | D11 |
| Host `run` guard (accepted risk until P2) | D12 |
| JSONL log and cost estimate | D19, D20 |
| Fixture and tests | D21, D22, D23 |
| Secrets, PR/tag rules | D25, D26 |

## P1 decisions (grilled 2026-11-27 → 2026-11-29)

"In DECISIONS.md" = the locked doc was updated to match.

| ID | Decision | Why | In DECISIONS.md |
|---|---|---|---|
| G1 | No Phase 0. Setup (keys, Python 3.12, first commit) stays inside step 1.1. | Decisions already locked; a separate phase adds nothing. | — |
| G2 | CLI edits `--repo` in place. The **caller** makes the temp copy (eval script per task; pg-bug-bench its own). | Keeps the stable CLI contract; copying is the harness's job. | D12 |
| G3 | ~~Token cap = running total of prompt + completion tokens~~ → superseded by G21. Token counting is still prompt + completion per call, summed. | Matches cost estimate (D20). | D9 |
| G4 | Keep D5 sticky fallback as is, even though Groq free tier is ~8K tokens/min. Recheck real limits at 1.8. | Simple; a 429 → exit 2 is honest and visible in the log. | — |
| G5 | Tasks file is `fixtures/tasks.json`, not YAML. | No `pyyaml` dependency. | D21, D22 |
| G6 | Eval is a standalone `scripts/eval_fixture.py` that calls the CLI as a subprocess. | CLI stays `run` only; eval exercises the same contract pg-bug-bench uses. | — |
| G7 | Several tool calls in one turn run in order, 1 step each. Nudge costs no step; its tokens count. | Steps measure real work; tokens stay honest. | — |
| G8 | First commit on `main` = `CLAUDE.md` + `docs/` only. P1 work on branch `p1-core-loop` → PR → tag `p1` after merge. | PR needs a base; P1 diff stays all code. | — |
| G9 | `GEMINI_MODEL`, `GROQ_MODEL`, `OLLAMA_MODEL` required in `.env`, no hardcoded default. Missing → exit 3. Confirm IDs at 1.8. | Docs disagree on current Flash ID; a hardcoded guess breaks silently. | — |
| G10 | CLI exit 0 = "agent called `finish`", nothing more. Verdict = `verdict.check(cmd, runner)`, called by the eval script now and the P3 worker later. | D11 by construction: the agent's claim and the verdict are different modules. | — |
| G11 | Fixture bugs: (1) `paginate` treats page as 0-based, (2) `is_bulk` uses `>` not `>=` 10, (3) `checkout.total` taxes before a flat coupon (2 files), (4) `average_order_value([])` divides by zero, (5) add missing `tests/test_slugify_unicode.py`, (6) distractor: an unrelated test already fails and must stay untouched. | One per D21 category; #3 forces cross-file search; #5 hardened by G19; #6 tests ignoring noise. | D21 |
| G12 | `run` timeout fixed at 60s, set in the runner adapter; not a tool argument. | Model can't loosen its own guardrail. | tool table |
| G13 | Denylist = regex on the raw command, lives only in `HostRunner`. Documented as a speed bump, not security. | P2 swaps the adapter and the denylist goes with it (step 2.3). | — |
| G14 | `read_file(path, start_line?, end_line?)`, output has line numbers. Still 6 tools. | Files longer than 8k chars stay readable (crowdsense). | tool table |
| G15 | No `--log` → `runs/<utc-timestamp>-<run_id>.jsonl`. Default chosen in the CLI, not the loop. | Every run is logged; loop stays path-agnostic. | — |
| G16 | No `finish` after the nudge → `stop_reason="no_finish"` → exit **1**. | Agent failure, same bucket as caps; `run_end.stop_reason` says which. | D10 + exit table |
| G17 | CLI refuses to start if `--repo` is a git repo and `git status --porcelain` is non-empty → exit 3, unless `--force`. Non-git dirs allowed. Lives in `cli.py`. (2026-11-29) | In-place edits must not overwrite unsaved work in a real repo by mistake; caller copies stay clean so they pass. | CLI contract |
| G18 | Anti-cheat check: before the check command, harness overwrites existing `tests/` files from the pristine fixture, then runs the **full suite**. New test files the agent added are kept. (2026-11-30) | Agent can't pass by editing tests or by breaking other features; keeps D11 true. | D11 |
| G19 | Task 5 mutation check: harness breaks slugify's unicode handling in a scratch copy; the agent's new test must **fail** there and pass on the real fix. (2026-11-30) | A useless test can't count as a pass. | D21 |
| G20 | Eval runs each task 3 times (6 × 3 = 18 runs); P1 target ≥9/18. Eval pauses between runs for free-tier rate limits. (2026-11-30) | One run is luck; averaging gives an honest score. | P1 done-when |
| G21 | Caps: 40 tool calls + a per-call context limit (~60k tokens) + a cumulative ceiling (~600k). Starting values; tune at 1.8 after measuring real runs. (2026-11-30) | Re-sent history makes a 200k cumulative cap trip at ~step 15–20, so the step cap could never fire; now both can. | D9 |
| G22 | CLI gets `--sandbox host\|docker`, default `host`. P1 implements host only (docker → exit 3 "not available"); P2 adds docker; P3 worker passes docker; pg-bug-bench keeps host and uses its own container. (2026-11-30) | Keeps the stable contract working for pg-bug-bench (own Postgres + network); adding a flag later is additive. | D14, CLI contract |
| G23 | Create public GitHub repo `ishanshaurya/issue2pr` **before step 1.3**: push `main` + `p1-core-loop`, open the P1 PR at 1.9, add CI (ruff + pytest) then. Only on the owner's go-ahead. (2026-11-30) | D26 needs real PRs; pg-bug-bench needs something to pin and pip-install. No secrets are committed (`.env` ignored). | D26 |
| G24 | `HostRunner` runs commands with secret-looking env vars removed: any name containing `KEY`, `TOKEN`, `SECRET` or `PASSWORD`. Other vars (incl. `PATH`) pass through. (2026-11-30) | API keys from `.env` (1.8) and the P3 GitHub token would otherwise print via `env` into LLM context and the JSONL log. Found by the security review of 1.3. | D12 |
| G25 | `HostRunner` bounds what it waits for and reads: output capped at 1 MB (command killed, `[output truncated at N bytes]` appended); every wait after a kill has a 2s limit, so a child that left the process group and holds the pipe is abandoned, not waited on; the kill ignores "already exited". (2026-12-01) | Found by the security review of 1.3: `yes` for 60s fills memory before D8's 8k truncation runs; an escaped child could hang the runner past the 60s timeout. | D12 |

## Module design

Vocabulary from `/codebase-design`: **module**, **interface**, **seam**, **adapter**, **depth**.

```
cli.py ── builds adapters, maps RunResult → exit code (D10)
  │
  └─► loop.run_agent(task, llm, toolbox, log, caps) -> RunResult
          │            │         │        │
          │            │         │        └─ log.RunLog.event(kind, **fields)
          │            │         └─ tools.Toolbox(root, runner)
          │            │                 .schemas · .call(name, args) -> ToolResult
          │            │                         │
          │            │                         └─ SEAM: Runner.run(cmd) -> CommandResult
          │            │                              P1: HostRunner (denylist, 60s, cwd=root)
          │            │                              P2: DockerRunner (docker exec, --network none)
          │            └─ SEAM: LLM.chat(messages, tools) -> Turn
          │                   ProviderChain (Gemini → Groq → Ollama, sticky, price table)
          │                   FakeLLM (scripted Turns, tests)
          └─ messages history owned here, nowhere else

scripts/eval_fixture.py ── copy fixture → subprocess `issue2pr run` → verdict.check(task.check, HostRunner) → read JSONL
```

| Module | Interface (what a caller must know) | Hides (the depth) |
|---|---|---|
| `loop.run_agent` | `(task, llm, toolbox, log, caps) -> RunResult(stop_reason, steps, tokens, summary)` | history, cap checks, nudge-once, call ordering, logging each event |
| `LLM` seam | `chat(messages, tools) -> Turn(text, tool_calls, usage{in, out, cost_usd, estimated}, provider, model)` | provider config, retry, sticky fallback + switch log, usage-missing estimate, price table (D20) |
| `Toolbox` | `schemas`, `call(name, args) -> ToolResult(text, error, finished)` | arg validation, path confinement to `root`, exact-match edit rules, regex search walk, truncation (D8), errors as text |
| `Runner` seam | `run(cmd) -> CommandResult(exit_code, output, timed_out)` | subprocess vs `docker exec`, timeout, denylist (host only) |
| `RunLog` | `event(kind, **fields)` | timestamp, run_id, JSON encoding, flush per line |
| `verdict.check` | `(cmd, runner) -> Verdict(passed, output_tail)` | running the check through the same runner the agent used |

Seam reasoning (deletion test; "one adapter = hypothetical seam, two = real"):

- **LLM: real seam.** Two adapters in P1 already (`ProviderChain`, `FakeLLM`). Providers are *config* inside `ProviderChain`, not classes: a `GeminiProvider` class would only rename `base_url`/`model`, so it fails the deletion test.
- **Runner: real seam.** One adapter in P1, but D14 commits the second (`DockerRunner`) in P2. P2 then touches one file and no loop/tool code. `verdict.check` takes a runner too, so the check runs in the container in P2 for free.
- **Toolbox: one module, not 6.** The loop never knows tool names. Truncation lives here, so every tool result is shaped in one place.
- **Exit-code mapping lives only in `cli.py`.** `stop_reason` is the loop's language; exit codes are the CLI contract's (D10).
- **Cost lives in the LLM module**, beside the model name it depends on. The log just writes what it's handed.
- **Tests cross the same interfaces callers do:** `Toolbox.call` with a `tmp_path` root; `run_agent` with `FakeLLM` + real `Toolbox` on a tmp fixture copy; `HostRunner` directly for timeout and denylist. No mocking past an interface.

## Build order

Leaves first, so every step is testable without API keys until the real provider (1.8). Each step ≈ one commit on `p1-core-loop`.

| # | Step | Done when | Status |
|---|---|---|---|
| 1.1 | Scaffold (`uv`, `pyproject.toml` + `issue2pr` entry point, `src/issue2pr/`, `.gitignore`, `.env.example`, ruff + pytest) + first commit on `main` (G8) | `uv run issue2pr --help`; `uv run pytest` runs | done |
| 1.2 | Fixture `fixtures/minilib/` + `fixtures/tasks.json` (G11, 6 tasks) | each check command fails as shipped (distractor task's own failing test excluded) | done |
| 1.3 | `Runner` seam + `HostRunner` (G12, G13, G24) | tests: timeout fires, denylist blocks, cwd locked | done |
| 1.4 | `Toolbox`: 6 tools, schemas, truncation, path confinement (G14) | tests: edit 0/>1 match rejected, create-only-if-missing, path escape rejected, truncation marker, `finish` sets `finished` | todo |
| 1.5 | `RunLog` (D19) | test: one valid JSON line per event, flushed | todo |
| 1.6 | `LLM` seam: `Turn`, `FakeLLM` (D22) | FakeLLM replays a script | todo |
| 1.7 | `loop.run_agent` + CLI + exit codes (G7, G15, G16, G17, G21, G22) | FakeLLM tests: step cap, token cap, nudge then fail, finish → exit 0; uncommitted `--repo` → exit 3, `--force` overrides | todo |
| 1.8 | `ProviderChain`: confirm model IDs + limits, retry, sticky fallback, price table (D5, D20, G4, G9) | one real call per provider; test: fallback switches after one retry and stays | todo |
| 1.9 | `verdict.check` + `scripts/eval_fixture.py` (G6, G10, G18–G20) | tests restored + full suite + mutation check (G18, G19); 3 runs/task (G20): per-run pass/fail, steps, tokens; ≥9/18 on Gemini | todo |

## Environment facts (checked 2026-11-27)

- `uv` 0.11.5 installed. Python 3.12 not installed (system has 3.14); uv fetches 3.12 on first sync.
- Ollama not installed (best-effort per D3; not needed for P1 done).
- Repo has no commits yet; `CLAUDE.md` and `docs/` untracked.
- Gemini OpenAI-compatible base URL: `https://generativelanguage.googleapis.com/v1beta/openai/`. Current Flash model ID differs between copies of the docs; confirm in AI Studio at 1.8.
- Groq `openai/gpt-oss-120b` free tier: about 30 requests/min, **8K tokens/min**, 200K tokens/day.

## Notes: fixture and eval hardening (2026-11-30)

Why: the first fixture plan could give a fake or lucky score. Decisions:

- Agent can edit tests to pass → harness restores `tests/` from pristine before the check (G18).
- Check ran one test only → now runs the full suite, so a fix that breaks another feature fails (G18).
- Task 5 passed on any passing test → mutation check: the new test must fail on broken slugify (G19).
- One run per task is luck → 3 runs per task, target ≥9/18 (G20).
- No noise test → 6th task: unrelated failing test the agent must leave alone (G11 #6).
- Eval is slower (18 runs) → pause between runs; Groq 8K tokens/min is a poor fallback here (G4).
- The 6 tasks are a test, not the product: the agent is general. Real unseen repos come in P3 (crowdsense) and pg-bug-bench.
- Risk: tuning prompts until these tasks pass = overfitting to the exam. Keep the task mix varied.

## Open before build (found 2026-11-30, not decided)

- **System prompt:** content, wording of the `finish` rule, how it describes the tools. The score depends on it, and no step covers writing or tuning it (suggest: v1 in 1.7, tune in 1.9).
- **Free-tier budget for the eval:** 18 runs × ~40 calls ≈ 700 LLM calls; check Gemini's daily request limit at 1.8 and set pauses/run order accordingly (G4, G20).
- **G12 vs real repos:** fixed 60s `run` timeout may be too short for crowdsense's suite (P3).
