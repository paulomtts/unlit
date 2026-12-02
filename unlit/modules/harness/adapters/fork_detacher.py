from collections.abc import Callable
from pathlib import Path

from unlit.infra.process_fork import fork_session as system_fork_session
from unlit.modules.harness.domain.published import Spawned


class ForkDetacher:
    """Starts a body in a forked child process in its own session; reads no ambient state."""

    def __init__(
        self,
        fork_session: Callable[[Callable[[], None], Path], tuple[int, Callable[[], None], Callable[[], None]]] = system_fork_session,
    ) -> None:
        self._fork_session = fork_session

    def spawn(self, body: Callable[[], None], log: Path) -> Spawned:
        """A child, in its own session, that has not run `body`: it reads from `/dev/null`, appends its output to `log`
        (which must exist), runs `body` on `go` and nothing on `abort`. A failed fork raises its `OSError`."""
        pid, go, abort = self._fork_session(body, log)
        return Spawned(pid=pid, go=go, abort=abort)
