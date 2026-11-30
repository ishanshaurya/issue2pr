# Phase plans

One file per phase. Each file owns that phase's steps, status, phase-specific decisions and open questions.

- **Locked project-wide decisions live in [`../DECISIONS.md`](../DECISIONS.md)** (D1–D27). Phase files cite them by ID.
- Decisions made while grilling a phase are recorded in that phase's file (G-numbers). If one changes a locked decision, `DECISIONS.md` is updated too, and the phase file says so.
- Before starting a phase: grill its "To grill before starting" list, record answers, then build.

| Phase | When | File | Status |
|---|---|---|---|
| P1: core loop CLI | week 1 | [P1-core-loop.md](P1-core-loop.md) | decisions done (G1–G23), build not started |
| P2: Docker sandbox | weeks 1–2 | [P2-docker-sandbox.md](P2-docker-sandbox.md) | steps planned, 4 questions to grill |
| P3: GitHub webhook | week 2 | [P3-github-webhook.md](P3-github-webhook.md) | steps planned, 5 questions + safety gaps to grill |
| P4: context engineering (stretch) | week 3 | [P4-context-engineering.md](P4-context-engineering.md) | 4 open questions; steps after |
| P5: polish | week 3 | [P5-polish.md](P5-polish.md) | steps planned, 2 questions to grill |

Rules: one phase = one PR = one git tag. Hard stop end of week 3. P1–P3 alone is a complete project.
