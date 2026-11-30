# P3: GitHub webhook (week 2) · tag `p3`

**Goal:** labelling an issue starts a run automatically.

**Done when:** labelling an issue `agent` on the demo repo triggers a background run; pass → draft PR on `agent/issue-<N>` with one-line verdict + test results; fail → issue comment; duplicate events ignored.

**Status:** not started. Grill the open questions below before step 3.1.

## Locked decisions that apply (see `../DECISIONS.md`)

| Area | IDs |
|---|---|
| Branch + draft PR only, git done by harness | D15 |
| Failed run → comment, no PR | D16 |
| Fine-grained PAT | D17 |
| Local FastAPI + smee.io, HMAC, dedupe, one worker | D18 |
| Live target crowdsense | D24 |
| Secrets in `.env` | D25 |

## How it plugs into P1/P2

The worker is a third caller of the same pieces: copy repo → `run_agent` (or the CLI) with `DockerRunner` → `verdict.check` → PR or comment. No new agent logic.

## Steps

| # | Step | Done when | Status |
|---|---|---|---|
| 3.1 | PAT setup (D17), GitHub client: read issue, clone, push branch, open draft PR, comment. | Manual script opens a draft PR on a test repo. | todo |
| 3.2 | FastAPI endpoint: HMAC verify, filter `issues.labeled` with label `agent`. | Bad signature → 401; other events ignored. | todo |
| 3.3 | Dedupe store (JSON file) + in-process queue + one worker (D18). | Replayed delivery is ignored (test). | todo |
| 3.4 | Worker: clone → sandbox → loop → verdict → PR or comment (D15, D16). | End-to-end on fixture repo pushed to GitHub. | todo |
| 3.5 | smee.io wiring + run on crowdsense. | Labelling a real crowdsense issue produces a draft PR or comment. | todo |

## To grill before starting

- Task text format: issue title + body only, or also labels and comments?
- Worker calls `run_agent` in-process or shells out to the CLI?
- Re-labelling the same issue later: new run, or ignored as a duplicate?
- `agent/issue-<N>` branch already exists from an earlier run: overwrite, or new suffix?
- Where the dedupe JSON and run logs live on the Mac.

## P3 decisions (grilled 2026-11-30)

| ID | Decision | Why |
|---|---|---|
| P3-G1 | Real-issue check = the repo's **full test suite**. Before it runs, any existing test file the agent modified is reverted from git (new test files are kept). First confirm via the P2 step 2.6 spike that crowdsense's suite runs offline. | No hidden tests on real issues; this keeps the P1 anti-cheat idea (G18) and keeps "pass" meaningful for the demo. |

## Gaps to grill before starting (found 2026-11-30)

- Who may trigger a run (only labels set by repo collaborators?) and how untrusted issue text is handled (prompt injection into an agent with `run`).
- PAT stays in the harness: never in the container env or the repo copy.
- Crash mid-run: the in-memory queue is lost; does the dedupe store record "running" vs "done" so a restart can resume or retry?
- Fixed 60s `run` timeout vs crowdsense's suite length (P1 G12).
