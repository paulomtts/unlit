import asyncio
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from contextvars import copy_context
from functools import partial
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.bases_payload import bases_payload, with_bases
from unlit.modules.runs.application.logic.built_tree import missed_marks, reopened_stories
from unlit.modules.runs.application.logic.carried_levels import carried_levels
from unlit.modules.runs.application.logic.carried_outcomes import carried_outcomes
from unlit.modules.runs.application.logic.check_cap import check_cap
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_run_end
from unlit.modules.runs.application.logic.controlled_payload import controlled_payload
from unlit.modules.runs.application.logic.done_payload import done_payload
from unlit.modules.runs.application.logic.escalated_payload import escalated_payload
from unlit.modules.runs.application.logic.integrate_escalated_payload import integrate_escalated_payload
from unlit.modules.runs.application.logic.integrated_payload import integrated_payload
from unlit.modules.runs.application.logic.left_started import left_started
from unlit.modules.runs.application.logic.merged_base import resolver_card_id
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.application.logic.open_cards import open_cards
from unlit.modules.runs.application.logic.relaunch_command import flow_name, relaunch_command, with_run_flags
from unlit.modules.runs.application.logic.resumable_run import resumable_run
from unlit.modules.runs.application.logic.resume_refusals import unresolved_workflow
from unlit.modules.runs.application.logic.resume_report import with_resume
from unlit.modules.runs.application.logic.run_total import run_total
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.integration_service import IntegrationService
from unlit.modules.runs.application.services.mark_repair_service import MarkRepairService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.plan_watch_service import PlanWatchService
from unlit.modules.runs.application.services.replan_service import ReplanService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.run_comment_service import RunCommentService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.integration import CHECK_CARD_ID, IntegrateEscalation
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight, PlanRefused, RecordedMilestoneRun
from unlit.modules.runs.domain.resume import CARD_WORKFLOW, RunCheckpoint
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

SuperviseFactory = Callable[[Run, RunCommentService], SuperviseService]
"""Builds the lanes' supervisor bound to the run `run`: its lanes write through the run's records, post their comments
through the poster given, and drive with a driver whose agents run with `run.config`'s launcher, harness timeouts and
limit wait."""

PosterFactory = Callable[[str, str], RunCommentService]
"""Builds the comment poster of the run `run_id` holding the lease `token`, from `(run_id, token)`."""

IntegrationFactory = Callable[[Run], IntegrationService]
"""Builds the integration bound to the run `run`: its resolver's agents run with `run.config`'s launcher and harness
timeouts."""

_WORKFLOWS = (CARD_WORKFLOW, "integrate")

_Rows = dict[str, tuple[StoryRun, dict[str, SubtaskRun]]]

REPAIR_WORKFLOW = "repair"
"""The workflow the repair walk of the integrated branch's check is saved under."""


class MilestoneEngineService:
    """Stages 2 and 3 of a milestone run: the recorded stage under the run's lease, then the engine that drives the
    run's lanes and, at the clean end of a milestone run, its Integrate, to the run's report. Writes through
    `RunRecords` and the services it is given, with time from `Clock`; `posters` builds each run's comment poster.
    `workflow_digests` answers, for a cap (`None` for a run with no checker) and a run's task edits (`None` for a run
    with no declaration), each workflow's digest by name, and raises `InvalidWorkflowError` for edits the workflow
    refuses. Construction asks it once, with `(None, None)`, and that answer must name `task` and `integrate`: the
    first missing raises `ValueError` naming it. `replans`, when given, plans a milestone run again between rounds of
    its lanes (see `run`). Construction does nothing else."""

    def __init__(
        self,
        records: RunRecords,
        plans: PlanRecordService,
        upkeep: RepositoryUpkeepService,
        marks: MarkRepairService,
        resume: MilestoneResumeService,
        comments: CommentOutboxService,
        posters: PosterFactory,
        supervisors: SuperviseFactory,
        integrations: IntegrationFactory,
        clock: Clock,
        workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]],
        replans: ReplanService | None = None,
    ) -> None:
        unchecked = workflow_digests(None, None)
        for workflow in _WORKFLOWS:
            if workflow not in unchecked:
                raise ValueError(f"no digest given for workflow {workflow!r}")
        self._records = records
        self._plans = plans
        self._upkeep = upkeep
        self._marks = marks
        self._resume = resume
        self._comments = comments
        self._posters = posters
        self._supervisors = supervisors
        self._integrations = integrations
        self._clock = clock
        self._workflow_digests = workflow_digests
        self._replans = replans

    @contextmanager
    def recorded(self, pre: MilestonePreflight) -> Iterator[RecordedMilestoneRun]:
        """Hold the run's lease with `pre.keys`, record the run and its plan, and yield the recorded run.

        On a resume (`pre.resumed` set), the checkpoints of every open card of the plan are read first, against
        `workflow_digests` for the cap (`check_cap`) and the task edits of `pre.run_record`: edits the workflow refuses
        raise `CheckpointMismatchError` naming the run, the workflow's problems and the command that starts new work
        (`relaunch_command`), chained from the refusal; a checkpoint saved under another digest of `task`, or of
        `integrate` for a resolver `base-<story>`, raises `CheckpointMismatchError` (the first in card order); each
        with nothing held, refreshed or written. A milestone run (its row names no story) with a checker then reads, the
        same way, the resume point of the card `check` under `repair`, the repair walk of the integrated branch's
        check, against the `repair` digest of the same answer; a run with no checker, one whose row of the card `check` is
        `canceled` and a story run read none. Then
        the hold is taken: a lease another live process holds is
        `RunIsLiveError` and a key another run took since the preflight is `ClaimedError`, each raised on entry from
        the records' refusal and chained from it, before git and with nothing written.

        Under the hold, on a resume: the lease the hold displaced is read, the run is read again and one that no longer
        resumes (`resumable_run`, a run canceled or finished meanwhile) is refused with nothing refreshed or written (a
        run the records no longer answer is not), git is refreshed (a failed refresh
        propagates with nothing recorded), `pre.run_record` is recorded, then, on a milestone run, every subtask the board shows
        `in_progress` and the plan shows `done` is marked `done` through `marks`, each mark a warning, and every story the
        board shows `done` and the plan shows `in_progress` is written `in_progress` on the board (a board refusal of
        either is a warning), then the plan is recorded, then every orphan attempt of the resumed run is recorded
        `harness_error` and every open row of it `started` again. On a fresh run git is not
        refreshed: `pre.run_record` is recorded, then every planned story and its remaining subtasks `pending`. The
        yielded value carries the lease token, the plan rows, the checkpoints read (`None` on a fresh run), the
        displaced lease (`None` on a fresh run, or when the lease was free), the repair walk's resume point and, on a
        resumed milestone run, the warnings of `pre` and its `rebuilt` texts, then those of the marks, then of the
        story write (empty on a fresh run and on a story run). On
        every exit, an exception or a `BaseException` raised in the block included, the hold is released and the
        exception propagates unchanged; the recorded rows stay.
        """
        resumed = pre.resumed
        checkpoints: dict[str, RunCheckpoint] | None = None
        repair_from: RunCheckpoint | None = None
        reopened: set[str] = set()
        if resumed is not None:
            cards = open_cards(pre.plan.stories, branch_prefix=pre.branch_prefix, base_branch=pre.base_branch)
            digests = _run_digests(self._workflow_digests, pre.run_record)
            relaunch = relaunch_command(pre.run_record)
            checkpoints = self._resume.resume_checkpoints(pre.run_id, cards, digests, relaunch)
            closed = any(row.card_id == CHECK_CARD_ID and row.status == "canceled" for story in resumed.stories for row in story.subtasks)
            if check_cap(pre.run_record.config) is not None and pre.run_record.config.story_id is None and not closed:
                repair_from = self._resume.resume_point(
                    pre.run_id, CHECK_CARD_ID, REPAIR_WORKFLOW, digests[REPAIR_WORKFLOW], relaunch,
                )
            reopened = {card.card_id for card in cards}
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.keys))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            took_over = None
            if resumed is not None:
                took_over = self._records.took_over(token)
                current = self._records.load_run(pre.run_id)
                if current is not None:
                    resumable_run(current, pre.run_id, pre.root)
                self._upkeep.refresh_git(pre.root)
            self._records.record_run(pre.run_record)
            warnings: tuple[str, ...] = ()
            if resumed is not None and pre.run_record.config.story_id is None:
                caught_up = [*pre.warnings, *pre.rebuilt.values()]
                self._board_caught_up(pre, caught_up)
                warnings = tuple(caught_up)
            rows = self._plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)
            if resumed is not None:
                self._resume.reopen_rows(resumed, reopened)
            yield RecordedMilestoneRun(
                run_id=pre.run_id, token=token, rows=rows, checkpoints=checkpoints, took_over=took_over,
                repair_from=repair_from, warnings=warnings,
            )

    def _board_caught_up(self, pre: MilestonePreflight, warnings: list[str]) -> None:
        """Write the marks and the open stories the board missed, adding to `warnings` those of each story as its writes
        return, so an error at a later story loses none. A text `warnings` holds already is not added again."""
        for story_id, cards in missed_marks(pre.milestone_card, pre.plan):
            _add_new(warnings, self._marks.repair(story_id, cards, pre.root, run_id=pre.run_id))
        _add_new(warnings, self._upkeep.reopen_stories(reopened_stories(pre.milestone_card, pre.plan), pre.root))

    async def run(
        self,
        pre: MilestonePreflight,
        recorded: RecordedMilestoneRun,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
        """Drive the milestone run `pre`, recorded as `recorded` and called inside `recorded`'s block, to its report.

        In order: the pending comments are posted in one flush (a board refusal is a warning and the run goes on) of
        the milestone card, the plan's stories and their subtasks, and on a resume the cards of the recorded run's
        story and subtask rows but `integrate` and `bases`; the stale stories are re-rolled; one comment poster is
        bound to the run and the lease token; the supervisor is built once from `pre.run_record` and that poster, and
        every lane runs under live control, a pause or cancel reaching every lane through one stop, with `commands` as
        a tuple, the `task` digest for the cap (`check_cap`) and the task edits of `pre.run_record`, and the slots
        `slots` when given; edits the workflow refuses raise `CheckpointMismatchError` as in `recorded`, before any
        lane is driven.

        Without `replans`, or for a story run, the lanes are supervised once and handed no watch. With `replans`, a
        milestone run's lanes are supervised in rounds, all inside one control window, by the one supervisor, under the
        one stop, poster and lease token: one watch is made from `pre` before the first round and handed to every
        round's lanes, and the milestone node of `pre` is the accepted node of every replan of a fresh run (none on a
        resume). Each round supervises the levels of the preflight in force with its rows and carries the outcomes of
        the rounds before it (`carried_outcomes`). On a resume every round's plan is `resuming`, with the recorded
        checkpoints less every card any pick of the watch took and less the resolver card `base-<story>` of every merged
        base an outcome carries, so a checkpoint is continued at most once; on a fresh run no round's plan is
        `resuming`. After a round the loop ends when a pause or a cancel was requested or an outcome escalated;
        otherwise `replans.replan` reads the board again with `commands` and `allow_no_verification`, and the loop ends
        when it answers the preflight in force, `None` or `PlanRefused`, and then nothing more is written for that
        replan. A new preflight is prepared inside the replan, by the preparation the engine hands it, on one worker
        thread under the board's write lock, in this order: the marks the board missed written and the stories that
        gained an open card written `in_progress`, as `recorded` writes them on a resume; its plan recorded (story and
        subtask rows only); its stale stories re-rolled; and each text of its `warnings` the run has not met before
        recorded as one `warning` notice `{"code": "board_fault_known", "text": <text>}` with no story id and no card
        id, so each text is one notice and one warning per run however many replans meet it; then each text of its
        `rebuilt` whose card the run has not told of, a resume's `pre` included, as one `warning` notice
        `{"code": "card_built_again", "text": <text>}` at the card, one notice and one warning a card. A `BoardLockError`,
        `BoardError`, `RecordsRefusedError` or `WorkflowStepError` of taking the lock or of any of these steps is a
        refused read the replan waits for, and the plan it then prepares and answers is the newest the board gives; a
        step made again writes what it wrote before and answers no new warning, and the warnings of the steps a refused
        attempt finished stay. Then it is in force for the next round. The rows in force are then the earlier rows
        with the rows of the answered plan's preparation over them: a story the new plan records has its new story row
        and the earlier subtask rows with the new ones over them, subtask by subtask; a story it does not record keeps
        its rows. The merge is in memory only. No lease is taken or released between rounds; the run row is written
        `started` once, by `recorded`, and its end once, after the loop.
        Everything below reads the last preflight and rows; Integrate runs once, after the loop, over the last plan's
        stories, unless the loop ended on a `PlanRefused`, which ends the run with no Integrate.

        The run row then ends with only its status changed, the first match winning: `canceled` on a cancel (one cancel
        comment on each subtask a lane parked, naming its recorded branch and `unlit run --milestone <milestone id>`, or
        `unlit run --story <story id>` for a story run), `escalated` when a lane escalated (`control: pause` added on a
        pause), `stopped` on a pause, then `escalated` when a replan answered `PlanRefused`, with no integration built
        and no Integrate. A replan that answers `None` because a stop was asked while it waited ends the run on that
        stop, and a pause or a cancel the control window applies after the work returned is on the stop when these
        ends are looked at, so it wins over a `PlanRefused`. Otherwise, when a lane outcome completed a card, the end
        pass runs: for each outcome that completed one, in order, `marks.finish` writes `done` on its completed cards
        the board shows `in_progress`, an `Exception` being the warning `could not repair the marks of story <story
        id>: <type name>: <message>` and the next story still tried; then one `comments.flush_when_writable` of this run's
        comments over the completed cards and no milestone or story card, an `Exception` being the warning `could not post the queued
        comments of the finished cards: <type name>: <message>`. Neither fails the run; a `BaseException` that is not
        an `Exception` propagates, with no final run row and no run-end comment. Then a story run (its row names a
        story) ends `done` with no Integrate. A milestone run builds its integration once from `pre.run_record` and
        integrates every story
        of the plan, given the run row's checker (`pre.run_record.config.check`, `None` for a run with no checker) and
        `recorded.repair_from`, even when no lane had anything to drive, on a worker thread: an Integrate escalation
        ends the run `escalated`, a success `done`. For a milestone run with `replans`, at every end that writes the run
        row's end, each story row of the board the store still shows `started` is written first, `done` or `stopped`
        (`left_started`), the rows `integrate` and `bases` left as they are. One run-end comment is then posted on the
        milestone, its total the number of distinct subtasks of the last plan's stories and of the completed cards
        (`run_total`). Every comment goes through the poster; a comment the board refuses is one more warning.

        Every board and git call made here (the start flush, the re-roll, the end pass, Integrate and the comments at
        the end) runs on a worker thread, so runs sharing the loop keep being served; a cancellation waits for the one
        in flight.

        The report is `controlled_payload`'s on a cancel or pause, `escalated_payload`'s on a lane escalation,
        `integrate_escalated_payload`'s on an Integrate escalation, on a refused board `integrate_escalated_payload`'s
        with phase `replan`, story `None`, no files and the refusal's text as `detail`, `completed` added just before
        `warnings` and no `failed_phase`, else `done_payload`'s over the levels carried over
        every round (`carried_levels`), so a story finished in a round before a replan is still listed, with
        `integrated` as its last key on a milestone run; `bases` is added when a lane built a merged base. On a resume
        every report carries `resumed: true`, and `took_over` (the displaced lease's pid, host and heartbeat) when the
        hold displaced a lease; both precede `bases`, and the run-end comment is composed after them. Its `warnings` is
        one list: the recorded stage's, the start flush's, the re-roll's, then for each replan in order the warnings of
        its marks and story writes the list does not hold yet, of its re-roll and its new fault texts,
        then the lanes' in wave order, then the end pass's (a text the list holds already not added again), then
        Integrate's, then the engine's comments'.
        An exception of the supervisor, the lanes, a replan, a watch, a
        replan's mark, story write, re-roll, plan record or notice other than the four refusals the replan waits for,
        the integration factory or Integrate propagates unchanged, with no final run row and no run-end comment; one
        of a record or of the start flush that is not a board refusal propagates unchanged. A cancellation that
        arrives while Integrate's thread runs aborts the run's stop, killing the resolver's agent, and is held until
        the thread returns, then propagates, its result dropped, no final row written and no cancel or run-end comment
        posted.
        """
        cards = milestone_card_ids(pre.milestone_card.id, pre.plan.stories, pre.resumed)
        warnings = list(recorded.warnings)
        warnings.extend(await _to_completion(partial(self._comments.flush, pre.root, card_ids=cards)))
        warnings.extend(await _to_completion(partial(self._upkeep.reroll_stale_stories, pre.plan.stories, pre.root)))
        poster = self._posters(pre.run_id, recorded.token)
        stop = StopSignal()
        supervise = self._supervisors(pre.run_record, poster)
        task_digest = _run_digests(self._workflow_digests, pre.run_record)[CARD_WORKFLOW]
        outcomes, pre, rows, rounds, levels, refused = await self._records.controlled_async(
            self._supervised(
                pre, recorded.rows, recorded.checkpoints, supervise, stop, poster, commands=tuple(commands),
                allow_no_verification=allow_no_verification, task_digest=task_digest, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
        warnings.extend(rounds)
        completed: list[str] = []
        for outcome in outcomes:
            completed.extend(outcome.completed)
            warnings.extend(outcome.warnings)
        built = bases_payload(outcomes)
        total = run_total(pre.plan.stories, completed)
        if stop.requested == "cancel":
            self._ended(pre, rows, outcomes, CANCELED)
            payload = _report(pre, recorded, controlled_payload(pre.run_id, "cancel", outcomes, warnings), built)
            await _to_completion(partial(_comment_cancels, pre, poster, rows, outcomes, payload))
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if any(outcome.kind == "escalated" for outcome in outcomes):
            self._ended(pre, rows, outcomes, "escalated")
            primary = next((outcome.story for outcome in outcomes if outcome.primary), None)
            payload = escalated_payload(pre.run_id, primary, outcomes, warnings)
            if stop.requested == "pause":
                payload["control"] = "pause"
            return await _to_completion(partial(
                _run_end, pre, poster, recorded, _report(pre, recorded, payload, built), total,
            ))
        if stop.requested == "pause":
            self._ended(pre, rows, outcomes, "stopped")
            payload = _report(pre, recorded, controlled_payload(pre.run_id, "pause", outcomes, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if refused is not None:
            self._ended(pre, rows, outcomes, "escalated")
            payload = _report(pre, recorded, _refused_payload(pre.run_id, refused, completed, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        if completed:
            _add_new(warnings, await _to_completion(partial(self._end_pass, pre, outcomes)))
        if pre.run_record.config.story_id is not None:
            self._ended(pre, rows, outcomes, "done")
            payload = _report(pre, recorded, done_payload(pre.run_id, levels, completed, pre.tips, warnings), built)
            return await _to_completion(partial(_run_end, pre, poster, recorded, payload, total))
        integration = self._integrations(pre.run_record)
        result = await _to_completion(partial(
            integration.integrate, pre.plan.stories, repo_dir=pre.root, base_branch=pre.base_branch,
            branch_prefix=pre.branch_prefix, commands=tuple(commands), allow_no_verification=allow_no_verification,
            stop=stop, checks=pre.run_record.config.check, repair_from=recorded.repair_from,
            warnings=warnings,
        ), stop)
        if isinstance(result, IntegrateEscalation):
            self._ended(pre, rows, outcomes, "escalated")
            payload = integrate_escalated_payload(pre.run_id, result, warnings)
        else:
            self._ended(pre, rows, outcomes, "done")
            payload = {
                **done_payload(pre.run_id, levels, completed, pre.tips, warnings),
                "integrated": integrated_payload(result),
            }
        return await _to_completion(partial(
            _run_end, pre, poster, recorded, _report(pre, recorded, payload, built), total,
        ))

    def _end_pass(self, pre: MilestonePreflight, outcomes: Sequence[LaneOutcome]) -> list[str]:
        """The warnings of `marks.finish` over the cards each outcome of `outcomes` completed, story by story, then of
        one `comments.flush_when_writable` of this run's comments over all of them; an `Exception` of one story or of the flush is one
        warning."""
        warnings: list[str] = []
        for outcome in outcomes:
            if outcome.story is None or not outcome.completed:
                continue
            try:
                warnings.extend(self._marks.finish(outcome.story, outcome.completed, pre.root, run_id=pre.run_id))
            except Exception as error:
                warnings.append(f"could not repair the marks of story {outcome.story}: {type(error).__name__}: {error}")
        built = [card for outcome in outcomes for card in outcome.completed]
        try:
            warnings.extend(self._comments.flush_when_writable(pre.root, run_id=pre.run_id, card_ids=built))
        except Exception as error:
            warnings.append(
                f"could not post the queued comments of the finished cards: {type(error).__name__}: {error}"
            )
        return warnings

    def _ended(self, pre: MilestonePreflight, rows: _Rows, outcomes: Sequence[LaneOutcome], status: str) -> None:
        """Write the run row of `pre` with only its status changed to `status`. For a milestone run of an engine with
        `replans`, the run is loaded first and each story row `left_started` names, over `outcomes` and the stories of
        `pre`'s plan, is written with the status it gives, in its order: the row of
        `rows` when it holds the story, else the stored row's card id, title, level and tip branch. A run the store
        does not hold has no story row written. An exception of the load or of a write propagates unchanged, and the
        rows after it, the run row among them, are not written."""
        if self._replans is not None and pre.run_record.config.story_id is None:
            loaded = self._records.load_run(pre.run_id)
            if loaded is not None:
                for story_id, closed in left_started(loaded, outcomes, pre.plan.stories):
                    self._records.record_story(_in_force(rows, loaded, story_id).model_copy(update={"status": closed}))
        self._records.record_run(pre.run_record.model_copy(update={"status": status}))

    async def _supervised(
        self,
        pre: MilestonePreflight,
        rows: _Rows,
        recorded_checkpoints: dict[str, RunCheckpoint] | None,
        supervise: SuperviseService,
        stop: StopSignal,
        poster: RunCommentService,
        *,
        commands: tuple[str, ...],
        allow_no_verification: bool,
        task_digest: str,
        slots: asyncio.Semaphore | None,
    ) -> tuple[
        list[LaneOutcome], MilestonePreflight, _Rows, list[str], Sequence[Sequence[PlannedStory]], PlanRefused | None,
    ]:
        replans = self._replans if pre.run_record.config.story_id is None else None
        watch = None if replans is None else replans.watch(pre)
        watched = {} if watch is None else {"watch": watch}
        accepted = pre.milestone_card if pre.resumed is None else None
        outcomes: list[LaneOutcome] = []
        warnings: list[str] = []
        known: set[str] = set() if pre.resumed is None else set(pre.warnings)
        told: set[str] = set() if pre.resumed is None else set(pre.rebuilt)
        prepared: list[_Rows] = []

        def prepare(new: MilestonePreflight) -> None:
            self._board_caught_up(new, warnings)
            prepared[:] = [self._plans.record_plan(new.levels, root=new.root, branch_prefix=new.branch_prefix)]
            warnings.extend(self._upkeep.reroll_stale_stories(new.plan.stories, new.root))
            faults = [text for text in dict.fromkeys(new.warnings) if text not in known]
            _tell_known(self._records, faults)
            known.update(faults)
            warnings.extend(faults)
            for card_id, text in new.rebuilt.items():
                if card_id not in told:
                    self._records.record_notice("warning", {"code": "card_built_again", "text": text}, card_id=card_id)
                    told.add(card_id)
                    warnings.append(text)

        carried: Sequence[Sequence[PlannedStory]] = pre.levels
        while True:
            plan = supervisor_plan(
                pre.plan.stories, pre.levels, rows, branch_prefix=pre.branch_prefix,
                base_branch=pre.base_branch, checkpoints=_unspent(recorded_checkpoints, watch, outcomes),
            )
            latest = await supervise.supervise(
                plan, repo_dir=pre.root, commands=commands, allow_no_verification=allow_no_verification,
                task_digest=task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots, **watched,
            )
            outcomes = carried_outcomes(outcomes, latest, pre.plan.stories)
            if replans is None or watch is None or stop.requested is not None:
                return outcomes, pre, rows, warnings, carried, None
            if any(outcome.kind == "escalated" for outcome in outcomes):
                return outcomes, pre, rows, warnings, carried, None
            new = await replans.replan(
                pre, watch, stop, poster, accepted=accepted, prepare=prepare, waited=_to_completion,
                commands=commands, allow_no_verification=allow_no_verification,
            )
            if isinstance(new, PlanRefused):
                return outcomes, pre, rows, warnings, carried, new
            if not isinstance(new, MilestonePreflight) or new is pre:
                return outcomes, pre, rows, warnings, carried, None
            rows = _rows_over(rows, prepared[-1])
            carried = carried_levels(carried, new.levels)
            pre = new


def _run_digests(
    workflow_digests: Callable[[int | None, Mapping[str, object] | None], Mapping[str, str]], run: Run,
) -> Mapping[str, str]:
    try:
        return workflow_digests(check_cap(run.config), run.config.task_edits)
    except InvalidWorkflowError as error:
        raise unresolved_workflow(run, error) from error


def _in_force(rows: _Rows, run: Run, story_id: str) -> StoryRun:
    """The story row of `story_id` in `rows` when `rows` holds it, else a row with the card id, title, level and tip
    branch of `run`'s row of `story_id`, which `run` must hold."""
    if story_id in rows:
        return rows[story_id][0]
    row = next(story for story in run.stories if story.card_id == story_id)
    return StoryRun(card_id=row.card_id, title=row.title, level=row.level, tip_branch=row.tip_branch)


def _refused_payload(
    run_id: str, refused: PlanRefused, completed: list[str], warnings: list[str],
) -> dict[str, Any]:
    escalation = IntegrateEscalation(None, (), refused.detail, phase="replan")
    payload = integrate_escalated_payload(run_id, escalation, warnings)
    del payload["warnings"]
    payload["completed"] = completed
    payload["warnings"] = warnings
    return payload


def _rows_over(earlier: _Rows, new: _Rows) -> _Rows:
    merged = dict(earlier)
    for story_id, (story_row, subtasks) in new.items():
        kept = earlier[story_id][1] if story_id in earlier else {}
        merged[story_id] = (story_row, {**kept, **subtasks})
    return merged


def _unspent(
    recorded: Mapping[str, RunCheckpoint] | None, watch: PlanWatchService | None, outcomes: Sequence[LaneOutcome],
) -> dict[str, RunCheckpoint] | None:
    """The checkpoints of `recorded` whose card no pick of `watch` took and that resolve no base an outcome of
    `outcomes` carries; `None` for `None`. A new dict; `recorded` is not changed."""
    if recorded is None:
        return None
    spent = set() if watch is None else set(watch.taken)
    spent.update(
        resolver_card_id(outcome.story)
        for outcome in outcomes
        if outcome.base is not None and outcome.story is not None
    )
    return {card: checkpoint for card, checkpoint in recorded.items() if card not in spent}


def _add_new(warnings: list[str], texts: Sequence[str]) -> None:
    warnings.extend(text for text in dict.fromkeys(texts) if text not in warnings)


def _tell_known(records: RunRecords, faults: Sequence[str]) -> None:
    for text in faults:
        records.record_notice("warning", {"code": "board_fault_known", "text": text})


def _comment_cancels(
    pre: MilestonePreflight,
    poster: RunCommentService,
    rows: _Rows,
    outcomes: Sequence[LaneOutcome],
    payload: dict[str, Any],
) -> None:
    for outcome in outcomes:
        if outcome.kind != "stopped" or outcome.subtask is None or outcome.story is None:
            continue
        comment = compose_canceled(
            run_id=pre.run_id,
            card_id=outcome.subtask,
            before_phase=outcome.before_phase,
            branch=rows[outcome.story][1][outcome.subtask].branch,
            relaunch=with_run_flags(
                f"{relaunch_command(pre.run_record)} {pre.run_record.config.story_id or pre.milestone_card.id}",
                pre.branch_prefix, pre.base_branch, flow_name(pre.run_record.config.task_edits),
            ),
        )
        payload["warnings"].extend(poster.post(comment, pre.root))


def _report(
    pre: MilestonePreflight, recorded: RecordedMilestoneRun, payload: dict[str, Any], built: list[dict[str, Any]],
) -> dict[str, Any]:
    resumed = with_resume(payload, resumed=pre.resumed is not None, took_over=recorded.took_over)
    return with_bases(resumed, built)


def _run_end(
    pre: MilestonePreflight,
    poster: RunCommentService,
    recorded: RecordedMilestoneRun,
    payload: dict[str, Any],
    total: int,
) -> dict[str, Any]:
    comment = compose_run_end(
        run_id=pre.run_id, milestone_id=pre.milestone_card.id, token=recorded.token,
        payload={**payload, "total": total}, story_id=pre.run_record.config.story_id,
        branch_prefix=pre.branch_prefix, base_branch=pre.base_branch,
        workflow=flow_name(pre.run_record.config.task_edits),
    )
    payload["warnings"].extend(poster.post(comment, pre.root))
    return payload


async def _to_completion[T](work: Callable[[], T], stop: StopSignal | None = None) -> T:
    future = asyncio.get_running_loop().run_in_executor(None, copy_context().run, work)
    try:
        return await asyncio.shield(future)
    except asyncio.CancelledError:
        if stop is not None:
            stop.abort()
        while not future.done():
            try:
                await asyncio.wait({future})
            except asyncio.CancelledError:
                continue
        if not future.cancelled():
            future.exception()
        raise
