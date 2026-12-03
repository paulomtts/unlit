from collections.abc import Mapping
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.checkpoint_floor import floor_turn
from unlit.modules.workflow.application.ports.checkpoint_journal import CheckpointJournal
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.domain.adoption import Adoption
from unlit.modules.workflow.domain.checkpoint import CheckpointReason, CheckpointRecord, NextTurn
from unlit.modules.workflow.domain.run_state import RunDeps
from unlit.modules.workflow.domain.step_run import RunPlace


class CheckpointService:
    """Saves the checkpoints of a running subtask's agent, each with the floor of the agent-phase turn it names,
    stamped by the wall clock. `run` is `None` when the walk has no run."""

    def __init__(
        self,
        *,
        journal: CheckpointJournal,
        attempts: AttemptService,
        wall_clock: Clock,
        run: RunPlace | None,
    ) -> None:
        self._journal = journal
        self._attempts = attempts
        self._wall_clock = wall_clock
        self._run = run

    def save(self, deps: RunDeps, state: Mapping[str, Any], reason: CheckpointReason) -> None:
        """Save `state`, the subtask's agent as `Agent.to_dict()` gives it, as the next checkpoint of
        `deps.subtask.card_id`, for `reason`.

        The floor is that of `floor_turn(state, reason, deps.workflow)`: `None` when there is no such turn or no run;
        `deps.adopt` itself when it is for the same `(phase, loop)` (read, never consumed); otherwise the highest attempt
        the run's folder holds for the phase (`AttemptService.next_attempt` less one), from this run. `saved_at` is read
        once from the wall clock; `deps.clock` is never called. The journal's errors propagate; nothing is retried.
        """
        turn = floor_turn(state, reason, deps.workflow)
        floor = None if turn is None else self._floor(deps, turn)
        saved_at = self._wall_clock.now()
        record = CheckpointRecord(deps.workflow.name, deps.workflow.digest(), reason, dict(state), saved_at, floor)
        self._journal.save_checkpoint(deps.subtask.card_id, record)

    def _floor(self, deps: RunDeps, turn: NextTurn) -> Adoption | None:
        if self._run is None:
            return None
        carried = deps.adopt
        if carried is not None and (carried.phase, carried.loop) == (turn.phase, turn.loop):
            return carried
        highest = self._attempts.next_attempt(self._run.folder / deps.subtask.card_id, turn.phase) - 1
        return Adoption(turn.phase, turn.loop, self._run.run_id, highest)
