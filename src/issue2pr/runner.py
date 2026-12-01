import os
import re
import signal
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

DEFAULT_TIMEOUT_SECONDS = 60
DEFAULT_MAX_OUTPUT_BYTES = 1_000_000
KILL_GRACE_SECONDS = 2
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


def _kill_group(proc: subprocess.Popen) -> None:
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except ProcessLookupError:  # already exited between our check and the kill
        pass


@dataclass(frozen=True)
class CommandResult:
    exit_code: int
    output: str
    timed_out: bool = False


class Runner(Protocol):
    def run(self, cmd: str) -> CommandResult: ...


class HostRunner:
    """Runs shell commands on the host, with cwd locked to `root`."""

    def __init__(
        self,
        root: Path,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        max_output_bytes: int = DEFAULT_MAX_OUTPUT_BYTES,
    ):
        self.root = Path(root)
        self.timeout = timeout
        self.max_output_bytes = max_output_bytes

    def run(self, cmd: str) -> CommandResult:
        for pattern in DENYLIST:
            if re.search(pattern, cmd):
                return CommandResult(
                    BLOCKED_EXIT_CODE, f"blocked: command matches denylist {pattern!r}"
                )

        # Own process group so a kill takes the whole tree, not just the shell.
        proc = subprocess.Popen(
            cmd,
            shell=True,
            cwd=self.root,
            env=_safe_env(),
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )

        chunks: list[bytes] = []
        truncated = False

        def read_output() -> None:
            nonlocal truncated
            size = 0
            while data := proc.stdout.read1(65536):
                room = self.max_output_bytes - size
                chunks.append(data[:room])
                size += min(len(data), room)
                if len(data) > room:
                    truncated = True
                    _kill_group(proc)
                    return

        # Daemon: if a descendant escaped the process group and holds the pipe open,
        # we abandon this thread instead of waiting on it forever.
        reader = threading.Thread(target=read_output, daemon=True)
        reader.start()
        reader.join(self.timeout)
        timed_out = reader.is_alive()
        if timed_out:
            _kill_group(proc)
        reader.join(KILL_GRACE_SECONDS)

        try:
            exit_code = proc.wait(timeout=KILL_GRACE_SECONDS)
        except subprocess.TimeoutExpired:
            _kill_group(proc)
            exit_code = TIMEOUT_EXIT_CODE
            timed_out = True

        output = b"".join(chunks).decode("utf-8", errors="replace")
        if truncated:
            output += f"\n[output truncated at {self.max_output_bytes} bytes]"
        if timed_out:
            output += f"\n[timed out after {self.timeout:g}s]"
            exit_code = TIMEOUT_EXIT_CODE
        return CommandResult(exit_code, output, timed_out)
