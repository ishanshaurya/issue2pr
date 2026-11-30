import os
import re
import signal
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

DEFAULT_TIMEOUT_SECONDS = 60
BLOCKED_EXIT_CODE = 126
TIMEOUT_EXIT_CODE = 124

# Speed bump, not security (G13): a determined model can obfuscate a command past
# these. Real isolation is the P2 Docker runner, which replaces this adapter.
DENYLIST = [
    r"\bgit\s+push\b",
    r"\b(curl|wget)\b",
    r"\bsudo\b",
    r"\brm\s+(-\S+\s+)*(/|~)",
]

# Variables the model's shell must not inherit (G24): keys loaded from .env would
# otherwise show up in `env` output, which goes to the LLM and the JSONL log.
SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASSWORD", re.IGNORECASE)


def _safe_env() -> dict[str, str]:
    return {k: v for k, v in os.environ.items() if not SECRET_NAME.search(k)}


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    output: str
    timed_out: bool = False


class Runner(Protocol):
    def run(self, cmd: str) -> CommandResult: ...


class HostRunner:
    """Runs shell commands on the host, with cwd locked to `root`."""

    def __init__(self, root: Path, timeout: float = DEFAULT_TIMEOUT_SECONDS):
        self.root = Path(root)
        self.timeout = timeout

    def run(self, cmd: str) -> CommandResult:
        for pattern in DENYLIST:
            if re.search(pattern, cmd):
                return CommandResult(
                    BLOCKED_EXIT_CODE, f"blocked: command matches denylist {pattern!r}"
                )

        # Own process group so a timeout kills the whole tree, not just the shell.
        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=self.root,
            env=_safe_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            start_new_session=True,
        )
        try:
            output, _ = proc.communicate(timeout=self.timeout)
        except subprocess.TimeoutExpired:
            os.killpg(proc.pid, signal.SIGKILL)
            output, _ = proc.communicate()
            return CommandResult(
                TIMEOUT_EXIT_CODE, f"{output}\n[timed out after {self.timeout:g}s]", timed_out=True
            )
        return CommandResult(proc.returncode, output)
