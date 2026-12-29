"""Turn a GitHub `issues` webhook payload into an agent task (prototype for P3).

Standard library only. The P3 worker will own the real version; this one pins the rules down early.
"""

from __future__ import annotations

from dataclasses import dataclass

AGENT_LABEL = "agent"
MAX_BODY_CHARS = 4000


@dataclass(frozen=True)
class IssueTask:
    repo: str
    number: int
    text: str


def wants_agent(payload: dict) -> bool:
    """Only a newly added `agent` label on an open issue starts a run."""
    issue = payload.get("issue") or {}
    label = (payload.get("label") or {}).get("name")
    return (
        payload.get("action") == "labeled"
        and label == AGENT_LABEL
        and issue.get("state") == "open"
        and "pull_request" not in issue
    )


def task_from_payload(payload: dict) -> IssueTask | None:
    """The task text for the agent, or None when this delivery should not start a run."""
    if not wants_agent(payload):
        return None
    issue = payload["issue"]
    body = (issue.get("body") or "").strip()
    if len(body) > MAX_BODY_CHARS:
        body = body[:MAX_BODY_CHARS] + "\n[truncated]"
    text = f"Fix GitHub issue #{issue['number']}: {issue.get('title', '').strip()}"
    if body:
        text += f"\n\n{body}"
    return IssueTask(repo=payload["repository"]["full_name"], number=issue["number"], text=text)
