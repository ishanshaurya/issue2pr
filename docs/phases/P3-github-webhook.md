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

- Check command for a real issue (no `tasks.json` there): the repo's full test suite, or a command named in the issue / a repo config file?
- Task text format: issue title + body only, or also labels and comments?
- Worker calls `run_agent` in-process or shells out to the CLI?
- Re-labelling the same issue later: new run, or ignored as a duplicate?
- `agent/issue-<N>` branch already exists from an earlier run: overwrite, or new suffix?
- Where the dedupe JSON and run logs live on the Mac.
