from collections.abc import Callable
from pathlib import Path

from unlit.infra.process_fork import fork_session as system_fork_session
from unlit.modules.harness.domain.published import Spawned


class ForkDetacher:
    """Starts a body in a forked child process in its own session; reads no ambient state.

    `leave_scope`, when given, is called with the child's pid to take it out of this process's systemd scope: it answers
    `None`, or why the child may still be in it."""

    def __init__(
        self,
        fork_session: Callable[[Callable[[], None], Path], tuple[int, Callable[[], None], Callable[[], None]]] = system_fork_session,
        leave_scope: Callable[[int], str | None] | None = None,
    ) -> None:
        self._fork_session = fork_session
        self._leave_scope = leave_scope

    def spawn(self, body: Callable[[], None], log: Path) -> Spawned:
        """A child, in its own session, that has not run `body`: it reads from `/dev/null`, appends its output to `log`
        (which must exist), runs `body` on `go` and nothing on `abort`. A failed fork raises its `OSError`.

        The child has left this process's scope before this returns, so everything `body` starts is outside it too. A
        child that may still be in it is no error: the answer's `warning` says so and why."""
        pid, go, abort = self._fork_session(body, log)
        kept = None if self._leave_scope is None else self._leave_scope(pid)
        warning = None if kept is None else f"detach: the run may end when the session that started it ends: {kept}"
        return Spawned(pid=pid, go=go, abort=abort, warning=warning)
