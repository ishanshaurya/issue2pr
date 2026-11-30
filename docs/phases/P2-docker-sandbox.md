# P2: Docker sandbox (weeks 1–2) · tag `p2`

**Goal:** run the agent safely: every run gets a fresh container, and commands run inside it with the network off.

**Done when:** each run uses a fresh container, `run` executes inside it with network off, verdict = pass/fail + test output summary.

**Status:** not started. Grill the open questions below before step 2.1.

## Locked decisions that apply (see `../DECISIONS.md`)

| Area | IDs |
|---|---|
| Sandbox shape: loop on host, bind-mounted copy, deps phase network ON, agent phase network OFF | D14 |
| Host guard being replaced | D12, P1 G13 |
| Verdict independent of agent | D11, P1 G10 |
| Tests prove real behaviour (network really off) | D23 |

## How it plugs into P1

P1 put a **Runner seam** in place for this. P2 adds a second adapter, `DockerRunner`, and swaps it in. The loop, `Toolbox`, `RunLog` and LLM code should not change. `verdict.check(cmd, runner)` gets the container for free.

## Steps

| # | Step | Done when | Status |
|---|---|---|---|
| 2.1 | Install OrbStack; image based on `python:3.12-slim`. | `docker run hello-world` works. | todo |
| 2.2 | Sandbox module: create container, bind-mount temp copy, deps phase (network on), switch to agent phase (network off), teardown. | Container always removed, even on crash. | todo |
| 2.3 | `DockerRunner` adapter: `run` via `docker exec`; `--sandbox docker` accepted (G22); drop host denylist as the main guard. | Fixture eval still ≥9/18 (G20). | todo |
| 2.4 | Test: network is really off (`curl` / socket attempt fails inside the agent phase). | Test green. | todo |
| 2.5 | Verdict includes test output summary. | Shown in log and CLI output. | todo |
| 2.6 | Offline spike: run crowdsense's full test suite in the container with network off, no API keys, within the timeout (P3-G1). | Suite passes offline, or a note on what blocks it. | todo |

## To grill before starting

- How deps get installed: detect `pyproject.toml` / `requirements.txt`, or a per-repo install command (crowdsense needs checking).
- How to go from network ON to OFF: `docker network disconnect` on one container, or two containers.
- File ownership on the bind mount (container user vs host user) so host-side file tools and in-container tests agree.
- Image caching so each run doesn't reinstall deps from scratch.
