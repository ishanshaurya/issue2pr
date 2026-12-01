# issue2pr — pre-coding decisions & plan

Single source of truth for what this project is, what is locked, and the build order.
Settled by grilling on 2026-11-27. **Do not reopen a locked decision without the owner asking.**
If code and this file disagree, stop and ask — don't silently pick one.

---

## 1. What the project is and how it works

**issue2pr** is an async coding agent: label a GitHub issue `agent` and it returns a draft PR that fixes it, with test results.
Portfolio project for AI-engineer roles. The owner must be able to explain every line, so the agent loop is hand-written (no frameworks).

### Flow (end state, after P3)

```
GitHub issue labelled "agent"
  → smee.io forwards webhook to the Mac
  → FastAPI server: verify HMAC, dedupe, enqueue
  → single worker:
      1. clone repo to temp dir
      2. start Docker container (deps installed with network ON)
      3. agent phase, network OFF:
           loop: LLM → tool calls → results → LLM … until finish() or cap
      4. harness runs the check command itself → pass / fail
      5. pass → harness commits, pushes agent/issue-<N>, opens DRAFT PR
         fail → harness posts issue comment with verdict + log summary
  → one JSONL log per run
```

### The agent loop (P1 core)

1. System prompt + task text → LLM with tool schemas (native function calling).
2. Model returns tool calls → dispatch each → append results (truncated at 8k chars) to history.
3. Repeat until the model calls `finish(summary)`, or a cap is hit.
4. If the model stops calling tools without `finish`: nudge once, then treat as failure.
5. Harness runs the task's check command independently; the agent's claim is never the verdict.

### Tools (6)

| Tool | Behaviour |
|---|---|
| `read_file(path, start_line?, end_line?)` | Returns numbered lines (truncated at 8k chars). Line range per P1 G14. |
| `list_dir(path)` | Lists entries. |
| `search(pattern, path?)` | Pure-Python regex over files; skips `.git`, `.venv`, `node_modules`, binaries; max 100 matches. |
| `edit_file(path, old_string, new_string)` | Exact string replace; error if `old_string` matches 0 or >1 times. `old_string=""` creates the file **only if it does not exist**. |
| `run(cmd)` | Shell command, `cwd` locked to the repo copy, fixed 60s timeout (P1 G12). P1: host + denylist. P2+: `docker exec`, network off. |
| `finish(summary)` | Ends the run; summary becomes the PR/comment verdict text. |

Git and GitHub are **not** agent tools.

### CLI contract (stable once P1 lands — pg-bug-bench depends on it)

```
issue2pr run --repo <path> --task "<text>" --log <file.jsonl> [--force] [--sandbox host|docker]
```

Edits files in place. The caller passes a disposable copy as `--repo`; the CLI never copies, and the check command runs on that same `--repo` afterwards. If `--repo` is a git repo with uncommitted changes, the CLI refuses (exit 3) unless `--force` is given (P1 G17). `--sandbox` defaults to `host`; `docker` arrives in P2, and until then is rejected with exit 3 (P1 G22). Exit codes:

| Code | Meaning |
|---|---|
| 0 | Agent called `finish` |
| 1 | Agent failed: step or token cap hit, or no `finish` after one nudge (`run_end.stop_reason` says which) |
| 2 | LLM/provider error (all providers failed) |
| 3 | Bad input / config |

---

## 2. Tech stack and locked decisions

Each decision has an ID so commits/PRs can cite it (e.g. "per D7").

### Stack

| Area | Choice |
|---|---|
| Language | Python 3.12, `uv` |
| Layout | `src/issue2pr/` |
| CLI | `argparse` (stdlib) |
| LLM SDK | official `openai` SDK, pointed at each provider's `base_url` |
| Sandbox | Docker via OrbStack, base image `python:3.12-slim` |
| Webhook server | FastAPI + uvicorn |
| Webhook forwarding | smee.io |
| Lint / test | `ruff`, `pytest` |
| CI | GitHub Actions (ruff + pytest), added once the GitHub repo exists |

### Decisions

| ID | Decision | Why |
|---|---|---|
| D1 | No LangChain / LangGraph / any agent framework. Loop, schemas, dispatch are ours. | Owner must explain every line. |
| D2 | $0 budget. LLMs behind one wrapper `llm/client.py`: Gemini Flash free tier (primary) → Groq `openai/gpt-oss-120b` (fallback) → Ollama Qwen-Coder 7B (offline/dev). | No spend. Check current model IDs and free limits at implementation time — don't trust this file for them. |
| D3 | Native function calling via the `tools` param. Ollama is best-effort, not part of any "done" criteria. | Cleaner than parsing JSON from text; small local models are weak at tool calls. |
| D4 | `openai` SDK for HTTP, not raw httpx. | Loop stays ours; SDK only handles transport and retries. |
| D5 | Fallback: on 429 retry once with backoff, then switch to the next provider **for the rest of the run** (sticky). Switch is logged. | One model per stretch of history is easier to debug. |
| D6 | Explicit `finish(summary)` tool ends a run. No tool call without finish → one nudge, then failure. | "Stopped calling tools" happens by accident; finish also gives the verdict text. |
| D7 | `edit_file` with `old_string=""` creates a file only if missing; else error. | Lets the agent add tests without a 7th tool. |
| D8 | Tool results truncated at 8k chars with `[truncated, N more chars]`. | Protects the 200k token budget. Real compaction is P4. |
| D9 | Caps: 40 tool calls; a per-call context limit (~60k tokens); a cumulative ceiling (~600k, prompt + completion across all calls). Numbers are starting values, tuned at step 1.8 from measured runs (P1 G3, G21). Hit → exit 1. | Bounded cost and runaway loops. |
| D10 | Exit codes 0/1/2/3 as in the table above; part of the stable interface. No `finish` after the nudge = exit 1 (P1 G16). | pg-bug-bench reads them. |
| D11 | Harness runs the check command after `finish` and records pass/fail itself. | Never trust the agent's own claim. |
| D12 | P1 `run` executes on the host, guarded: always against a temp copy of the repo (the CLI edits `--repo` in place; the **caller** makes the copy — eval script per task, pg-bug-bench its own; see P1 G2), `cwd` locked to it, timeout, denylist (`git push`, `curl`, `wget`, `sudo`, `rm -rf /`, `~`), and secret-looking env vars (`*KEY*`, `*TOKEN*`, `*SECRET*`, `*PASSWORD*`) stripped from the shell's environment (P1 G24), output capped at 1 MB and waits after a kill time-limited (P1 G25). Risk accepted until P2. | Keeps P1 small; real isolation arrives in P2. |
| D13 | `search` is pure Python, not ripgrep. | No extra dependency on host or in container. |
| D14 | Sandbox (P2): loop on host; temp repo copy bind-mounted into the container; file tools act on the host copy; `run` via `docker exec` (chosen with `--sandbox docker`, P1 G22). Two phases: deps install with network ON, then the **whole agent phase with network OFF** (`--network none`). | Simpler to prove and stricter than "off only during tests". |
| D15 | Agent pushes only `agent/issue-<N>` and opens a **draft** PR; never touches `main`. Git is done by harness code, not by the agent. | Rule holds by construction. |
| D16 | Failed runs: issue comment with verdict + log summary, **no PR**. | No noise PRs. |
| D17 | GitHub auth: fine-grained PAT scoped to demo repos (issues: read; contents + pull requests: write). No GitHub App. | Simplest auth that is still least-privilege. |
| D18 | Webhook (P3): runs locally on the Mac via smee.io; FastAPI; HMAC signature check on every event; dedupe on `X-GitHub-Delivery` + issue number in a local JSON file; in-process queue, **one worker**. No Redis/Celery, no paid hosting. | Free; one run at a time fits free-tier rate limits. "Deploy to a VM" is future work. |
| D19 | Observability: one JSONL file per run, one line per LLM call or tool call: timestamp, kind, model, tokens in/out, latency, cost estimate, tool name, args summary, result size, error. | Debugging + numbers for pg-bug-bench and the write-up. |
| D20 | `cost_estimate` = hypothetical cost at the provider's **paid** list price, from a price table in code, labelled as an estimate. | Fair comparison against Claude Code / Codex in pg-bug-bench. |
| D21 | Fixture: `fixtures/minilib/` (pure Python, ~5 modules, pytest) + `fixtures/tasks.json` with 6 tasks of rising difficulty: off-by-one, wrong operator, 2-file bug, missing edge case, needs a new test, plus a distractor (unrelated failing test the agent must leave alone). Each task = issue text + check command. Exact bugs: P1 G11; check rules: G18–G20. | Fast, controlled dev loop. |
| D22 | Unit tests use a `FakeLLM` that replays scripted responses (no network, no keys, runs in CI). Real-model runs are a separate eval script over `tasks.json`. | Deterministic tests; real evals kept separate. |
| D23 | Tests cover real behaviour (loop stops at caps, edit rejects ambiguous match, sandbox has no network), not trivial asserts. | Owner's rule. |
| D24 | Targets: dev on the fixture; live demo on `ishanshaurya/crowdsense` (Python, ~33 test files). | Realistic demo repo the owner knows. |
| D25 | Secrets only in gitignored `.env`; commit `.env.example` with names only. | Never commit secrets. |
| D26 | One phase = one PR = one git tag (`p1`…`p5`). Commit only when asked. No Claude/AI attribution lines. | Small reviewable PRs; owner controls history. |
| D27 | Hard stop end of week 3. P1–P3 alone is a complete project; P4 is stretch. | Scope control. |

### Still open (decide when P4 starts, not before)

- Repo map format and size budget in the system prompt.
- History compaction trigger and method.
- Which model runs the search sub-agent.
- Metrics for before/after (steps, tokens, pass rate on `tasks.json`) — how many runs per task.

---

## 3. Plan

Each step is roughly one commit. Each phase ends with its PR and git tag.
**Steps, status and phase-specific decisions live in [`phases/`](phases/README.md).** This section keeps only the done-when line per phase.

### P1 — core loop CLI (week 1) · tag `p1` → [`phases/P1-core-loop.md`](phases/P1-core-loop.md)

**Done when:** `issue2pr run --repo <copy of fixtures/minilib> --task "<text>"` passes ≥9 of 18 runs (6 tasks × 3) on Gemini, caps enforced, JSONL log written, unit tests green.

### P2 — Docker sandbox (weeks 1–2) · tag `p2` → [`phases/P2-docker-sandbox.md`](phases/P2-docker-sandbox.md)

**Done when:** each run uses a fresh container, `run` executes inside it with network off, verdict = pass/fail + test output summary.

### P3 — GitHub webhook (week 2) · tag `p3` → [`phases/P3-github-webhook.md`](phases/P3-github-webhook.md)

**Done when:** labelling an issue `agent` on the demo repo triggers a background run; pass → draft PR on `agent/issue-<N>` with one-line verdict + test results; fail → issue comment; duplicate events ignored.

### P4 — context engineering (week 3, stretch) · tag `p4` → [`phases/P4-context-engineering.md`](phases/P4-context-engineering.md)

Repo map in system prompt, history compaction, search sub-agent. Measure before/after on `tasks.json` (steps, tokens, pass rate). Resolve the "Still open" list first.

### P5 — polish (week 3) · tag `p5` → [`phases/P5-polish.md`](phases/P5-polish.md)

README with architecture diagram, demo GIF/recording on crowdsense, numbers from P4 (or P1–P3 if P4 skipped). Blog post.
