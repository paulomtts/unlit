import subprocess

from unlit.infra.child_processes import ChildProcesses
from unlit.modules.harness.domain.errors import ProbeTimedOutError

PROBE_TIMEOUT = 10.0
"""Seconds a probe gets before it is killed and reported as timed out."""


class SubprocessProbeRunner:
    """Runs a probe as a real child process: silently, in `/`, in a session of its own, for at most `timeout`
    seconds."""

    def __init__(self, processes: ChildProcesses, timeout: float = PROBE_TIMEOUT) -> None:
        self._processes = processes
        self._timeout = timeout

    def run(self, argv: list[str]) -> int:
        """The exit code of `argv`, negative when a signal ended it. `OSError` propagates when it cannot start;
        `ProbeTimedOutError` (with `seconds` the timeout) is raised when it does not end in time, after it is killed."""
        try:
            return self._processes.run_silently(argv, timeout=self._timeout)
        except subprocess.TimeoutExpired as error:
            raise ProbeTimedOutError(self._timeout) from error
