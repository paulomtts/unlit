import asyncio
from collections.abc import Callable, Iterator, Sequence
from contextlib import ExitStack, contextmanager
from typing import Any

from unlit.kernel.logic.canceled import CANCELED
from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.bases_payload import bases_payload, with_bases
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_run_end
from unlit.modules.runs.application.logic.controlled_payload import controlled_payload
from unlit.modules.runs.application.logic.done_payload import done_payload
from unlit.modules.runs.application.logic.escalated_payload import escalated_payload
from unlit.modules.runs.application.logic.milestone_card_ids import milestone_card_ids
from unlit.modules.runs.application.logic.supervisor_plan import supervisor_plan
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.application.services.plan_record_service import PlanRecordService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.supervise_service import SuperviseService
from unlit.modules.runs.domain.errors import ClaimedError, ClaimHeldError, LeaseHeldError, RunIsLiveError
from unlit.modules.runs.domain.lane import LaneOutcome
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.preflight import MilestonePreflight, RecordedMilestoneRun

SuperviseFactory = Callable[[Run], SuperviseService]
"""Builds the lanes' supervisor bound to the run `run`: its lanes write through the run's records and drive with a
driver whose agents run with `run.config`'s launcher, harness timeouts and limit wait."""


class MilestoneEngineService:
    """Stages 2 and 3 of a fresh milestone run that runs one story: the recorded stage under the run's lease, then the
    engine that drives the run's lanes to its report. Writes through `RunRecords` and the services it is given, with
    time from `Clock`; `task_digest` is the current digest of the `task` workflow. Construction does nothing."""

    def __init__(
        self,
        records: RunRecords,
        plans: PlanRecordService,
        upkeep: RepositoryUpkeepService,
        comments: CommentOutboxService,
        supervisors: SuperviseFactory,
        clock: Clock,
        task_digest: str,
    ) -> None:
        self._records = records
        self._plans = plans
        self._upkeep = upkeep
        self._comments = comments
        self._supervisors = supervisors
        self._clock = clock
        self._task_digest = task_digest

    @contextmanager
    def recorded(self, pre: MilestonePreflight) -> Iterator[RecordedMilestoneRun]:
        """Hold the run's lease with `pre.keys`, record the run and its plan, and yield the recorded run.

        A resumed `pre` raises `ValueError` on entry, nothing held or written. A lease another live process holds is
        `RunIsLiveError` and a key another run took since the preflight is `ClaimedError`, each raised on entry from
        the records' refusal, nothing written. Under the hold, `pre.run_record` is recorded, then every planned story
        and its remaining subtasks `pending`; the yielded value carries the lease token, those rows and no checkpoints.
        On every exit, an exception or a `BaseException` raised in the block included, the hold is released and the
        exception propagates unchanged; the recorded rows stay.
        """
        if pre.resumed is not None:
            raise ValueError(f"run {pre.run_id} is a resume: the recorded stage of a resume is not built")
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.keys))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            self._records.record_run(pre.run_record)
            rows = self._plans.record_plan(pre.levels, root=pre.root, branch_prefix=pre.branch_prefix)
            yield RecordedMilestoneRun(run_id=pre.run_id, token=token, rows=rows, checkpoints=None)

    async def run(
        self,
        pre: MilestonePreflight,
        recorded: RecordedMilestoneRun,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        slots: asyncio.Semaphore | None = None,
    ) -> dict[str, Any]:
        """Drive the story run `pre`, recorded as `recorded` and called inside `recorded`'s block, to its report.

        A `pre` whose run row names no story raises `ValueError` before anything is flushed or written. Then, in order:
        the milestone's pending comments are posted (a board refusal is a warning and the run goes on); the stale
        stories are re-rolled; the supervisor is built once from `pre.run_record` and every lane runs under live
        control, a pause or cancel reaching every lane through one stop, with `commands` as a tuple and the slots
        `slots` when given. The run row then ends with only its status changed, the first match winning: `canceled`
        on a cancel (one cancel comment on each subtask a lane parked, naming its recorded branch and
        `unlit run --milestone <milestone id>`), `escalated` when a lane escalated (`control: pause` added on a
        pause), `stopped` on a pause, else `done`. One run-end comment is then posted on the milestone. A comment the
        board refuses is one more warning.

        The report is `controlled_payload`'s on a cancel or pause, `escalated_payload`'s on an escalation, else
        `done_payload`'s, with `bases` when a lane built a merged base. Its `warnings` is one list: the start flush's,
        the re-roll's, the lanes' in wave order, then the comments'. An exception of the supervisor, the lanes, a
        record or a flush that is not a board refusal propagates unchanged; one raised by the supervisor or the lanes
        leaves no final run row and posts no comment.
        """
        if pre.run_record.config.story_id is None:
            raise ValueError(f"run {pre.run_id} is a milestone run: its Integrate is not built")
        warnings = self._comments.flush(pre.root, card_ids=milestone_card_ids(pre.milestone_card.id, pre.plan.stories))
        warnings.extend(self._upkeep.reroll_stale_stories(pre.plan.stories, pre.root))
        stop = StopSignal()
        supervise = self._supervisors(pre.run_record)
        plan = supervisor_plan(
            pre.plan.stories, pre.levels, recorded.rows, branch_prefix=pre.branch_prefix,
            base_branch=pre.base_branch, checkpoints=recorded.checkpoints,
        )
        outcomes = await self._records.controlled_async(
            supervise.supervise(
                plan, repo_dir=pre.root, commands=tuple(commands), allow_no_verification=allow_no_verification,
                task_digest=self._task_digest, max_concurrent=pre.max_concurrent, stop=stop, slots=slots,
            ),
            token=recorded.token,
            stop=stop,
        )
        completed: list[str] = []
        for outcome in outcomes:
            completed.extend(outcome.completed)
            warnings.extend(outcome.warnings)
        built = bases_payload(outcomes)
        total = sum(len(story.subtasks) for story in pre.plan.stories)
        if stop.requested == "cancel":
            self._records.record_run(pre.run_record.model_copy(update={"status": CANCELED}))
            payload = with_bases(controlled_payload(pre.run_id, "cancel", outcomes, warnings), built)
            self._comment_cancels(pre, recorded, outcomes, payload)
            return self._run_end(pre, recorded, payload, total)
        if any(outcome.kind == "escalated" for outcome in outcomes):
            self._records.record_run(pre.run_record.model_copy(update={"status": "escalated"}))
            primary = next((outcome.story for outcome in outcomes if outcome.primary), None)
            payload = escalated_payload(pre.run_id, primary, outcomes, warnings)
            if stop.requested == "pause":
                payload["control"] = "pause"
            return self._run_end(pre, recorded, with_bases(payload, built), total)
        if stop.requested == "pause":
            self._records.record_run(pre.run_record.model_copy(update={"status": "stopped"}))
            payload = with_bases(controlled_payload(pre.run_id, "pause", outcomes, warnings), built)
            return self._run_end(pre, recorded, payload, total)
        self._records.record_run(pre.run_record.model_copy(update={"status": "done"}))
        payload = with_bases(done_payload(pre.run_id, pre.levels, completed, pre.tips, warnings), built)
        return self._run_end(pre, recorded, payload, total)

    def _comment_cancels(
        self,
        pre: MilestonePreflight,
        recorded: RecordedMilestoneRun,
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
                branch=recorded.rows[outcome.story][1][outcome.subtask].branch,
                relaunch=f"unlit run --milestone {pre.milestone_card.id}",
            )
            self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
            payload["warnings"].extend(self._comments.flush(pre.root, card_ids=[comment.card_id]))

    def _run_end(
        self, pre: MilestonePreflight, recorded: RecordedMilestoneRun, payload: dict[str, Any], total: int,
    ) -> dict[str, Any]:
        comment = compose_run_end(
            run_id=pre.run_id, milestone_id=pre.milestone_card.id, token=recorded.token,
            payload={**payload, "total": total},
        )
        self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
        payload["warnings"].extend(self._comments.flush(pre.root, card_ids=[pre.milestone_card.id]))
        return payload
