from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

from unlit.kernel.time import Clock
from unlit.modules.workflow.application.logic.adoption import (
    adoptable_attempt,
    declined_warning,
    recorded_phase,
    reused_warning,
)
from unlit.modules.workflow.application.logic.binding import gate_values
from unlit.modules.workflow.application.logic.brief import compose_brief
from unlit.modules.workflow.application.logic.dispatch import (
    append_feedback,
    broken_gate_message,
    build_dispatch,
    resolve_target,
    timeout_for,
)
from unlit.modules.workflow.application.logic.engine_notes import engine_notes
from unlit.modules.workflow.application.logic.limit_wait import (
    INTERRUPTED_DETAIL,
    limit_deadline,
    waited_warning,
    waiting_detail,
)
from unlit.modules.workflow.application.logic.near_limit import near_limit_warning
from unlit.modules.workflow.application.logic.note_card import note_path
from unlit.modules.workflow.application.logic.phase_role import base_role, phase_role
from unlit.modules.workflow.application.logic.step_cost import cost_payload
from unlit.modules.workflow.application.ports.agent_launcher import AgentLauncher
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.ports.notices import Notices
from unlit.modules.workflow.application.ports.phase_journal import PhaseJournal
from unlit.modules.workflow.application.ports.recorded_runs import RecordedRuns
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.ports.sleeper import Sleeper
from unlit.modules.workflow.application.ports.stop_check import StopCheck
from unlit.modules.workflow.application.services.attempt_service import AttemptService
from unlit.modules.workflow.application.services.gate_evaluation import GateEvaluationService
from unlit.modules.workflow.application.services.slot_wait import SlotWaitService
from unlit.modules.workflow.domain.dispatch import RESULT_NAME, STDOUT_NAME, Adopted, RunnerSettings, Target, Verdict
from unlit.modules.workflow.domain.errors import (
    AgentPhaseFailed,
    EngineError,
    GitError,
    JournalBusy,
    LimitWaitInterrupted,
    RecordedRunUnreadable,
    WalkCancelled,
)
from unlit.modules.workflow.domain.journal import AttemptRecord, PhaseRecord, PhaseStatus
from unlit.modules.workflow.domain.phases import AgentPhase
from unlit.modules.workflow.domain.prompt import RenderedPrompt
from unlit.modules.workflow.domain.roles import RoleBundle
from unlit.modules.workflow.domain.slots import Seat

NOTE_PHASE = "review"
"""The phase whose gates are bound with `note_file` for a card that declares a note."""


class AgentRunnerService:
    """Runs one agent phase of a card to a terminal outcome.

    `warnings` starts empty and collects, across calls, every gate warning, every one-shot redispatch, every
    usage-limit wait, every attempt that ran near its limit and every reused or declined recorded attempt.

    The gates of the phase named `NOTE_PHASE`, at each evaluation in `run` and in `adopt`, are bound with `note_file`
    set, over any `note_file` the context holds, when `note_path(context["card_details"])` declares a note and
    `context["worktree"]` is not `None`: `{"path": str(<worktree> / <declared path>), "size": <size>, "tracked":
    <tracked>}`, the note read again through `files` at that evaluation. `<size>` is the file's length in bytes, or
    `None` when the real place of the note path is not inside the real place of the worktree, when no regular file is
    there, or when reading it raises an `OSError`. `<tracked>` is `None` unless `<size>` is above 0; then it is whether
    `git -C <worktree> ls-files --error-unmatch -- <declared path>` succeeds through `git`: `True` when it does, `False`
    when it fails with exit code 1, `None` on any other `GitError`. Nothing about the note raises. Any other phase or
    card is bound from the context and the result alone, and neither `files` nor `git` is called.
    """

    def __init__(
        self,
        *,
        roles: RoleFiles,
        launcher: AgentLauncher,
        journal: PhaseJournal,
        attempts: AttemptService,
        gates: GateEvaluationService,
        clock: Clock,
        settings: RunnerSettings,
        sleeper: Sleeper,
        stop: StopCheck,
        recorded: RecordedRuns,
        notices: Notices,
        slots: SlotWaitService,
        files: Files,
        git: GitPort,
        cancelled: Callable[[], bool] | None = None,
    ) -> None:
        self._roles = roles
        self._launcher = launcher
        self._journal = journal
        self._attempts = attempts
        self._gates = gates
        self._clock = clock
        self._settings = settings
        self._sleeper = sleeper
        self._stop = stop
        self._recorded = recorded
        self._notices = notices
        self._slots = slots
        self._files = files
        self._git = git
        self._cancelled = cancelled
        self.warnings: list[str] = []

    def run(self, phase: AgentPhase, context: Mapping[str, Any], rendered: RenderedPrompt) -> Any:
        """Run `phase` and return its result: the validated result's JSON dump, or `None` for a phase with no result.

        Before anything is recorded or launched, the bundle `base_role` names is loaded once and laid over by
        `phase_role` for the launcher's default harness (a repository's `prompt` replaces the role's system text and
        methodology, a `model` is the default harness's, a role that is no bundle runs on the reviewer's bundle under
        its own name; a `RoleBundleError` propagates), its harness and model resolved, and `context["worktree"]` read; a
        resolution failure, or a worktree missing or `None`, raises `EngineError` naming the phase. Then the phase is
        recorded `started` and attempts run, each recorded `started` before its launch and again with how it ended. An
        attempt is retried within `phase.retry.max_attempts` (1 with no retry block) on the outcomes `phase.retry.on`
        names, each failure's detail fed back to the next brief; the first `harness_error` of a call that did not time
        out gets one more dispatch that spends no budget; a broken gate ends the phase at once. A usage-limit hit spends
        neither: when `limit_deadline` gives a time, the phase is recorded `started` with `waiting_detail`, the runner
        sleeps in slices of at most `settings.poll_interval` seconds until then, asking the stop check before each
        slice, records the phase `started` with no detail, appends `waited_warning` and dispatches again with the same
        feedback; when it gives none, the phase ends `harness_error` with its refusal as the detail. A stop asked for
        during a wait records the phase `started` with `INTERRUPTED_DETAIL` and raises `LimitWaitInterrupted`. On `ok`
        the phase is recorded `done`; otherwise `failed` with the detail, and `AgentPhaseFailed` is raised carrying the
        outcome, the detail and any result the attempt made.

        Each launch holds a governor slot of the class `agent` through the constructor's `slots`, at most
        `settings.agents_max` of them in this process (`None` leaves the limit to the machine): the attempt's folder,
        prompt and `started` record are made before the claim, its classification, gates, end record and near-limit
        flag after the slot is given back. While the slot is withheld the phase is recorded `started` with the waiting
        detail `slot_waiting_detail` gives, once per distinct text, and again with no detail when it is granted; a free
        slot records nothing more, sleeps nothing and asks no stop. A stop asked for during that wait records the phase
        `started` with `SLOT_INTERRUPTED_DETAIL` and raises `SlotWaitInterrupted`, a `LimitWaitInterrupted`, with
        nothing launched and the attempt's last record `started`. The slot is given back when the launch ends or
        raises. A usage-limit wait runs between attempts and holds no slot.

        Each brief carries `phase.instructions` and the engine notes of `phase.notes`; each attempt's timeout is the
        run's entry for the phase, else `phase.limit`, else the run's `harness_timeout`, else the default. A note name
        that is no engine note fails the phase as any other exception after `started` does. A launched attempt that did
        not time out and ran at least `NEAR_LIMIT_SHARE` of its timeout, whatever its outcome, appends
        `near_limit_warning` to `warnings` and records a `warning` notice with the code `step_near_limit`, that text,
        its duration and its timeout, under the card's story and card, the phase and the attempt's number; a store that
        refuses the notice changes nothing else. A launch that returned with a `usage`, whatever the attempt's outcome,
        records one `step_cost` notice with `cost_payload("agent", usage)` under the card's story and card, the phase
        and the attempt's number, once the slot is given back; a launch that raises, or one with no usage, records none.

        After `started`: `JournalBusy` and `LimitWaitInterrupted` (`SlotWaitInterrupted` included) propagate with
        nothing more recorded; any other `Exception` (`SlotsRefused` from a claim the governor cannot decide included,
        with nothing launched) records the phase `failed` with `"<class>: <text>"` and propagates unchanged, never
        redispatched; a `BaseException` that is not an `Exception` propagates with nothing more recorded.

        Once `cancelled` (the constructor's) answers `True`, no attempt folder is opened, nothing is launched and
        nothing is recorded: `WalkCancelled` is raised instead, wherever the call is.
        """
        names = self._launcher.harnesses()
        role = phase_role(phase, self._roles.load(base_role(phase, self._roles.names())), names.default)
        target = resolve_target(
            role, self._settings.harness_map, names.names, default_harness=names.default, phase=phase.name
        )
        cwd = self._worktree(context, phase.name)
        started_at = self._clock.now()
        self._record_phase(phase.name, "started", started_at, None, None)
        budget = 1 if phase.retry is None else phase.retry.max_attempts
        retry_on = () if phase.retry is None else phase.retry.on
        feedback: list[str] = []
        redispatched = False
        counted = 0
        waits = 0
        unknown_waits = 0
        try:
            while True:
                n, verdict = self._attempt(phase, context, rendered, tuple(feedback), target, role, cwd, started_at)
                if verdict.status == "ok":
                    self._record_phase(phase.name, "done", started_at, self._clock.now(), None)
                    return verdict.result
                if verdict.limit is not None:
                    waits += 1
                    if verdict.limit.resets_at is None:
                        unknown_waits += 1
                    until, refusal = limit_deadline(verdict.limit, waits, unknown_waits, self._clock.now(), self._settings)
                    if until is None:
                        verdict = replace(verdict, detail=refusal)
                        break
                    self._wait_out(phase.name, started_at, verdict.limit.kind, until)
                    self.warnings.append(waited_warning(phase.name, n, verdict.limit.kind, until))
                    continue
                if verdict.status == "harness_error" and not redispatched and not verdict.timed_out:
                    redispatched = True
                    self.warnings.append(
                        f"phase {phase.name!r}: attempt {n} ended harness_error ({verdict.detail}); dispatching once more"
                    )
                    continue
                counted += 1
                if verdict.fatal or verdict.status not in retry_on or counted >= budget:
                    break
                feedback.append(verdict.detail or verdict.status)
        except (JournalBusy, LimitWaitInterrupted):
            raise
        except Exception as error:
            self._record_phase(phase.name, "failed", started_at, self._clock.now(), f"{type(error).__name__}: {error}")
            raise
        detail = verdict.detail or verdict.status
        self._record_phase(phase.name, "failed", started_at, self._clock.now(), detail)
        raise AgentPhaseFailed(phase.name, outcome=verdict.status, detail=detail, result=verdict.result)

    def adopt(self, phase: AgentPhase, context: Mapping[str, Any], *, source_run: str, floor: int) -> Adopted | None:
        """Reuse the run `source_run`'s recorded `ok` attempt at `phase` of this card instead of dispatching.

        The phase is looked up in `source_run` as `recorded_phase` finds it, under whichever story holds the card, and
        its attempt chosen by `adoptable_attempt` above `floor`. With none, `None` is returned and nothing is warned or
        written. The chosen attempt's result file is read again and judged by `phase.result`, and `phase`'s gates run
        against it in `context` (a gate's warning is appended to `warnings`). A result that is no longer `ok`, a gate
        that fails or is broken, or a `source_run` whose records cannot be read declines: `declined_warning` is
        appended, nothing is recorded or launched, and `None` is returned. Otherwise the phase is recorded `done` in
        this run, with the recorded phase's `started_at` and the clock's time, `reused_warning` is appended, and the
        result is returned as `Adopted`; no attempt is recorded and nothing is launched. An `EngineError` from binding a
        gate, and any error from the `done` record, propagate with no warning appended.
        """
        try:
            run = self._recorded.read(source_run)
        except RecordedRunUnreadable as error:
            return self._decline(phase.name, None, source_run, f"its events cannot be read: {error.reason}")
        found = recorded_phase(run, self._settings.card_id, phase.name)
        if found is None:
            return None
        attempt = adoptable_attempt(found.attempts, floor)
        if attempt is None:
            return None
        verdict = self._attempts.read_result(None if phase.result is None else attempt.result_path, phase.result)
        if verdict.status != "ok":
            return self._decline(phase.name, attempt.n, source_run, verdict.detail or verdict.status)
        gates = self._gates.evaluate(phase, self._gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, gates.detail["message"])
        if gates.kind == "broken" and gates.detail is not None:
            return self._decline(phase.name, attempt.n, source_run, broken_gate_message(phase.name, gates.detail))
        self._record_phase(phase.name, "done", found.phase.started_at, self._clock.now(), None)
        self.warnings.append(reused_warning(phase.name, attempt.n, source_run))
        return Adopted(verdict.result, attempt.n, source_run)

    def _decline(self, phase_name: str, n: int | None, source_run: str, why: str) -> None:
        self.warnings.append(declined_warning(phase_name, n, source_run, why))

    def _wait_out(self, phase_name: str, started_at: datetime, kind: str, until: datetime) -> None:
        self._record_phase(phase_name, "started", started_at, None, waiting_detail(until, kind))
        while True:
            remaining = (until - self._clock.now()).total_seconds()
            if remaining <= 0:
                break
            if self._stop.stop_requested():
                self._record_phase(phase_name, "started", started_at, None, INTERRUPTED_DETAIL)
                raise LimitWaitInterrupted(phase_name)
            self._sleeper.sleep(min(self._settings.poll_interval, remaining))
        self._record_phase(phase_name, "started", started_at, None, None)

    def _attempt(
        self,
        phase: AgentPhase,
        context: Mapping[str, Any],
        rendered: RenderedPrompt,
        feedback: Sequence[str],
        target: Target,
        role: RoleBundle,
        cwd: Path,
        started_at: datetime,
    ) -> tuple[int, Verdict]:
        self._check_cancelled()
        n, folder = self._attempts.open_attempt(self._settings.run_folder / self._settings.card_id, phase.name)
        brief = compose_brief(
            role,
            rendered,
            result_path=None if phase.result is None else folder / RESULT_NAME,
            result_model=phase.result,
            instructions=phase.instructions,
            notes=engine_notes(phase.notes),
        )
        prompt_path = self._attempts.write_prompt(replace(rendered, text=append_feedback(brief, feedback)), folder)
        declared = None if phase.limit is None else phase.limit.total_seconds()
        timeout = timeout_for(phase.name, self._settings.harness_timeouts, self._settings.harness_timeout, declared)
        dispatch = build_dispatch(
            target=target, role=role, cwd=cwd, prompt_path=prompt_path, attempt_dir=folder, timeout=timeout
        )
        stdout_path = folder / STDOUT_NAME
        self._record_attempt(
            phase.name,
            AttemptRecord(n, dispatch, "started", None, None, prompt_path, dispatch.result_path, stdout_path),
        )
        seat = Seat(story_id=self._settings.story_id, card_id=self._settings.card_id, phase=phase.name, attempt=n)
        with self._slots.holding(
            "agent",
            seat,
            ceiling=self._settings.agents_max,
            stop=self._stop,
            waiting=lambda detail: self._record_phase(phase.name, "started", started_at, None, detail),
        ):
            end = self._launcher.launch(dispatch, mode=self._settings.launcher_mode, stdout_path=stdout_path)
        if end.usage is not None:
            self._notices.record_notice(
                "step_cost",
                cost_payload("agent", end.usage),
                story_id=self._settings.story_id,
                card_id=self._settings.card_id,
                phase=phase.name,
                attempt=n,
            )
        verdict = self._attempts.classify(end, None if phase.result is None else dispatch.result_path, phase.result)
        if verdict.status == "ok":
            verdict = self._judge(phase, context, verdict)
        self._record_attempt(
            phase.name,
            AttemptRecord(
                n, dispatch, verdict.status, end.exit_code, end.duration, prompt_path, dispatch.result_path, stdout_path
            ),
        )
        if not end.timed_out:
            self._flag_near_limit(phase.name, n, end.duration, dispatch.timeout)
        return n, verdict

    def _flag_near_limit(self, phase_name: str, n: int, duration: float, timeout: float) -> None:
        text = near_limit_warning(phase_name, n, duration, timeout)
        if text is None:
            return
        self.warnings.append(text)
        self._notices.record_notice(
            "warning",
            {"code": "step_near_limit", "text": text, "duration": duration, "timeout": timeout},
            story_id=self._settings.story_id,
            card_id=self._settings.card_id,
            phase=phase_name,
            attempt=n,
        )

    def _judge(self, phase: AgentPhase, context: Mapping[str, Any], verdict: Verdict) -> Verdict:
        gates = self._gates.evaluate(phase, self._gate_values(context, phase.name, verdict.result), self.warnings)
        if gates.kind == "fail" and gates.detail is not None:
            return Verdict("gate_failed", detail=gates.detail["message"], result=verdict.result)
        if gates.kind == "broken" and gates.detail is not None:
            return Verdict(
                "gate_failed",
                detail=broken_gate_message(phase.name, gates.detail),
                fatal=True,
                result=verdict.result,
            )
        return verdict

    def _gate_values(self, context: Mapping[str, Any], phase_name: str, result: Any) -> dict[str, Any]:
        values = gate_values(context, phase_name, result)
        declared = note_path(context.get("card_details")) if phase_name == NOTE_PHASE else None
        worktree = context.get("worktree")
        if declared is not None and worktree is not None:
            values["note_file"] = self._note_file(Path(worktree), declared)
        return values

    def _note_file(self, worktree: Path, declared: str) -> dict[str, Any]:
        path = worktree / declared
        size = self._note_size(worktree, path)
        tracked = self._note_tracked(worktree, declared) if size else None
        return {"path": str(path), "size": size, "tracked": tracked}

    def _note_tracked(self, worktree: Path, declared: str) -> bool | None:
        try:
            self._git.run(["-C", str(worktree), "ls-files", "--error-unmatch", "--", declared])
        except GitError as error:
            return False if error.exit_code == 1 else None
        return True

    def _note_size(self, worktree: Path, path: Path) -> int | None:
        try:
            if not self._files.real_path(path).is_relative_to(self._files.real_path(worktree)):
                return None
            if not self._files.is_file(path):
                return None
            return len(self._files.read_bytes(path))
        except OSError:
            return None

    def _check_cancelled(self) -> None:
        if self._cancelled is not None and self._cancelled():
            raise WalkCancelled

    def _record_phase(
        self, name: str, status: PhaseStatus, started_at: datetime, ended_at: datetime | None, detail: str | None
    ) -> None:
        self._check_cancelled()
        self._journal.record_phase(
            self._settings.story_id,
            self._settings.card_id,
            PhaseRecord(name, "agent", status, started_at, ended_at, detail),
        )

    def _record_attempt(self, phase_name: str, attempt: AttemptRecord) -> None:
        self._check_cancelled()
        self._journal.record_attempt(self._settings.story_id, self._settings.card_id, phase_name, attempt)

    def _worktree(self, context: Mapping[str, Any], phase_name: str) -> Path:
        worktree = context.get("worktree")
        if worktree is None:
            raise EngineError(
                "cannot dispatch: the context has no worktree to run the harness in (the worktree phase runs before"
                " any agent phase that writes)",
                phase=phase_name,
            )
        return Path(worktree)
