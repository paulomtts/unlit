import threading
from collections.abc import Callable
from typing import Any, Literal, get_args

Command = Literal["pause", "cancel"]


class StopSignal:
    """A run's cooperative stop: once it fires, every registered agent is paused.

    `trigger(story_id)` is an escalation, and the first story to escalate becomes `primary`.
    `request(command)` is a live control, `unlit pause` or `unlit cancel`: it records `requested`
    and never touches `primary`. An agent is any object with a `pause()` method.
    `abort()` is the one stop that does not wait for work to finish: the run is being torn down.
    """

    def __init__(self) -> None:
        self.triggered = False
        self.primary: str | None = None
        self.requested: Command | None = None
        self.aborted = False
        self._agents: set[Any] = set()
        self._kills: list[Callable[[], None]] = []
        self._lock = threading.RLock()

    def trigger(self, story_id: str) -> bool:
        """Pause every registered agent; True only for the first escalation, which becomes `primary`."""
        first = self.primary is None
        self.triggered = True
        if first:
            self.primary = story_id
        self._pause_all()
        return first

    def request(self, command: Command) -> bool:
        """Pause every registered agent for a control; True iff `requested` changed.

        `cancel` overrides `pause`; `pause` after `cancel` and a repeated command leave `requested`
        as it was. `primary` is never touched. An unknown command raises `ValueError` before any effect.
        """
        if command not in get_args(Command):
            raise ValueError(f"unknown control command: {command!r}")
        self.triggered = True
        self._pause_all()
        if self.requested == "cancel" or self.requested == command:
            return False
        self.requested = command
        return True

    def abort(self) -> None:
        """Mark the signal `aborted` and fired, call every kill given to `on_abort`, then pause every registered
        agent. `requested` and `primary` are left as they were. A second call does nothing."""
        with self._lock:
            if self.aborted:
                return
            self.aborted = True
            self.triggered = True
            for kill in self._kills:
                kill()
        self._pause_all()

    def on_abort(self, kill: Callable[[], None]) -> Callable[[], None]:
        """Have `abort` call `kill`, at once when the signal is already aborted. Answers the withdrawal: once it has
        returned, `kill` is not running and will not be called. Safe from any thread."""
        with self._lock:
            if self.aborted:
                kill()
            else:
                self._kills.append(kill)

        def withdraw() -> None:
            with self._lock:
                if kill in self._kills:
                    self._kills.remove(kill)

        return withdraw

    def stop_requested(self) -> bool:
        """Whether the signal was triggered or a control was requested on it."""
        return self.triggered

    def register(self, agent: Any) -> None:
        """Track `agent`; pause it at once if the signal already fired."""
        self._agents.add(agent)
        if self.triggered:
            agent.pause()

    def unregister(self, agent: Any) -> None:
        """Stop tracking `agent`. A no-op for an agent never registered."""
        self._agents.discard(agent)

    def _pause_all(self) -> None:
        for agent in list(self._agents):
            agent.pause()
