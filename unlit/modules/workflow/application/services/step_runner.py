import inspect
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.binding import bind_arguments, gate_values
from unlit.modules.workflow.application.logic.engine_arguments import with_engine_value
from unlit.modules.workflow.application.ports.step_journal import StepJournal
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.errors import EngineError, JournalBusy, SlotWaitInterrupted, WalkCancelled
from unlit.modules.workflow.domain.journal import PhaseRecord, PhaseStatus
from unlit.modules.workflow.domain.phases import Step
from unlit.modules.workflow.domain.slots import Seat
from unlit.modules.workflow.domain.step_run import (
    LOG_DIR_PARAMETER,
    NICE_PARAMETER,
    RUN_ID_PARAMETER,
    StepOutcome,
    StepSettings,
)
from unlit.modules.workflow.domain.subtask_summary import SubtaskStatus, SubtaskSummary


class StepRunnerService:
    """Runs one deterministic phase of a subtask, judges it by its gates and records it; records the subtask's status."""

    def __init__(
        self,
        *,
        journal: StepJournal,
        attempts: AttemptService,
        gates: GateEvaluationService,
        clock: Clock,
        settings: StepSettings,
        slots: SlotWaitService,
        cancelled: Callable[[], bool] | None = None,
        stop: StopCheck | None = None,
    ) -> None:
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings
        self._slots = slots
        self._cancelled = cancelled
        self._stop = stop

    def run(self, phase: Step, table: Mapping[str, Any]) -> StepOutcome:
        """Run `phase` once with arguments bound from `table`, judge it, record it and return the verdict.

        The phase is recorded `started` first (an error of that write propagates and the step is not called). The
        step's arguments are bound by name from `table` overlaid by `phase.args`; a step that declares `log_dir` gets a
        new attempt folder `<run folder>/<card>/<phase>.<n>` when there is a run, a step that declares `run_id` gets
        the run's id, and a step that declares `nice` gets `settings.gate_nice`, else the machine's niceness from
        `slots.gate_nice()`, asked only for such a step and once per call; these win over `table` and `args`, and with
        no run (or no niceness) the key is dropped so the step's default applies. No folder is made for a step that does
        not declare `log_dir`. A callable is named by its `__name__`, or its `repr` when it has none.

        A phase marked `heavy` calls its step only while it holds a `gate` slot through the constructor's `slots`, at
        most `settings.gates_max` of them in this process (`None`: the machine's limit alone); its arguments and its
        attempt folder are made before the claim, and the result check, the gates and `when` run after the slot is
        given back, which it is however the step ends. While the slot is withheld the phase is recorded `started` again,
        with its first `started_at`, no end and the wait's detail, once per new detail, then with no detail on the
        grant; a free slot records nothing more, sleeps not and asks no stop. When the constructor's `stop` is asked
        during that wait, the phase is recorded `started` with `SLOT_INTERRUPTED_DETAIL` and `SlotWaitInterrupted`
        propagates: the step is not called and nothing more is recorded. With no `stop` the wait is never ended by one.
        A phase not marked `heavy` claims no slot.

        The step must return a mapping; its gates are then run over `table` with the result under `result` and the
        phase's name. When the gates pass and both `when` and `skip_to` are set, `when` is bound the same way and called:
        a truthy answer gives `skip_to`. A passing phase is recorded `done` and returns `ok` with the result, the gate
        warnings and `skip_to`. A failing gate records `failed` with its message, and its outcome alone has `gate_failed`
        set. Any other `Exception` (a binding error, a non-mapping result, an attempt folder that cannot be made, a
        slot claim the governor cannot decide (`SlotsRefused`), the step's own error, a broken gate's error, the
        predicate's error) records `failed` with `"<class>: <text>"`. A failed outcome carries `detail` and the warnings
        gathered before the failure. A `JournalBusy` raised by the step, a gate or the predicate, and a `BaseException`
        that is not an `Exception`, propagate with nothing more recorded; so does an error of the `done` or `failed`
        write. When `cancelled` (the constructor's) answers `True`, `WalkCancelled` is raised instead of any write, a
        wait's record included, so a step abandoned by its caller records nothing more. The clock is read when the phase
        starts and when it ends. Whether a failure stops the walk is the caller's to decide.
        """
        started_at = self._clock.now()
        self._record(phase, "started", started_at, None, None)
        warnings: list[str] = []
        try:
            result, failure, skip_to = self._judge(phase, table, warnings, started_at)
        except (JournalBusy, SlotWaitInterrupted):
            raise
        except Exception as error:
            detail = f"{type(error).__name__}: {error}"
            self._record(phase, "failed", started_at, self._clock.now(), detail)
            return StepOutcome(ok=False, detail=detail, warnings=warnings)
        if failure is not None:
            self._record(phase, "failed", started_at, self._clock.now(), failure)
            return StepOutcome(ok=False, detail=failure, warnings=warnings, gate_failed=True)
        self._record(phase, "done", started_at, self._clock.now(), None)
        return StepOutcome(ok=True, result=result, warnings=warnings, skip_to=skip_to)

    def record_status(self, status: SubtaskStatus) -> None:
        """Record the subtask with `status`; the journal's errors propagate."""
        self._journal.record_subtask(self._settings.story_id, self._settings.subtask, status)

    def escalate(self, summary: SubtaskSummary, phase_name: str, detail: str | None) -> SubtaskSummary:
        """Mark `summary` `escalated` at `phase_name` with `detail`, record the subtask `escalated`, and return the same
        `summary`. Its results, warnings and skips are kept. A journal error propagates after `summary` was changed."""
        summary.status = "escalated"
        summary.failed_phase = phase_name
        summary.detail = detail
        self.record_status("escalated")
        return summary

    def stop(self, summary: SubtaskSummary, phase_name: str) -> SubtaskSummary:
        """Mark `summary` `stopped` before `phase_name`, with the detail `stopped before <phase_name>`, record the
        subtask `stopped`, and return the same `summary`. `failed_phase` is left as it was; results, warnings and skips
        are kept. A journal error propagates after `summary` was changed."""
        summary.status = "stopped"
        summary.before_phase = phase_name
        summary.detail = f"stopped before {phase_name}"
        self.record_status("stopped")
        return summary

    def _judge(
        self, phase: Step, table: Mapping[str, Any], warnings: list[str], started_at: datetime
    ) -> tuple[Any, str | None, str | None]:
        label = _label(phase.run)
        kwargs = bind_arguments(phase.run, table, phase.args, phase=phase.name, function=label)
        kwargs = with_engine_value(phase.run, kwargs, LOG_DIR_PARAMETER, self._attempt_folder(phase))
        run = self._settings.run
        kwargs = with_engine_value(phase.run, kwargs, RUN_ID_PARAMETER, None if run is None else run.run_id)
        kwargs = with_engine_value(phase.run, kwargs, NICE_PARAMETER, self._nice(phase))
        result = self._call(phase, kwargs, started_at)
        if not isinstance(result, Mapping):
            raise EngineError(
                f"returned {type(result).__name__}, but a deterministic phase must return a mapping: a gate or a later "
                "`when` would read anything else as closed and the run would branch wrongly",
                phase=phase.name,
                function=label,
            )
        values = gate_values(table, phase.name, result)
        verdict = self._gates.evaluate(phase, values, warnings)
        if verdict.kind == "fail":
            return result, verdict.detail["message"], None
        if verdict.kind == "broken":
            raise verdict.detail["error"]
        return result, None, _skip_target(phase, values)

    def _call(self, phase: Step, kwargs: Mapping[str, Any], started_at: datetime) -> Any:
        if not phase.heavy:
            return phase.run(**kwargs)
        settings = self._settings
        seat = Seat(story_id=settings.story_id, card_id=settings.subtask.card_id, phase=phase.name)

        def waiting(detail: str | None) -> None:
            self._record(phase, "started", started_at, None, detail)

        with self._slots.holding("gate", seat, ceiling=settings.gates_max, stop=self._stop, waiting=waiting):
            return phase.run(**kwargs)

    def _attempt_folder(self, phase: Step) -> Path | None:
        run = self._settings.run
        if run is None or LOG_DIR_PARAMETER not in inspect.signature(phase.run).parameters:
            return None
        return self._attempts.open_attempt(run.folder / self._settings.subtask.card_id, phase.name)[1]

    def _nice(self, phase: Step) -> int | None:
        if NICE_PARAMETER not in inspect.signature(phase.run).parameters:
            return None
        if self._settings.gate_nice is not None:
            return self._settings.gate_nice
        return self._slots.gate_nice()

    def _record(
        self, phase: Step, status: PhaseStatus, started_at: datetime, ended_at: datetime | None, detail: str | None
    ) -> None:
        if self._cancelled is not None and self._cancelled():
            raise WalkCancelled
        self._journal.record_phase(
            self._settings.story_id,
            self._settings.subtask.card_id,
            PhaseRecord(phase.name, "deterministic", status, started_at, ended_at, detail),
        )


def _label(fn: object) -> str:
    return getattr(fn, "__name__", repr(fn))


def _skip_target(phase: Step, values: Mapping[str, Any]) -> str | None:
    if phase.when is None or phase.skip_to is None:
        return None
    kwargs = bind_arguments(phase.when, values, phase=phase.name, function=_label(phase.when))
    return phase.skip_to if phase.when(**kwargs) else None
