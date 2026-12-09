from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import Any

from unlit.kernel.stop import StopSignal
from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.card_outcome_comment import card_outcome_comment
from unlit.modules.runs.application.logic.card_run_status import card_run_status
from unlit.modules.runs.application.logic.relaunch_command import flow_name
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.subtask_driver import SubtaskDriver
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.comment_outbox_service import CommentOutboxService
from unlit.modules.runs.domain.errors import ClaimedError, ClaimHeldError, LeaseHeldError, RunIsLiveError
from unlit.modules.runs.domain.models import CheckConfig, Launcher, Run
from unlit.modules.runs.domain.preflight import CardPreflight

DriverFactory = Callable[[Run], SubtaskDriver]
"""Builds the driver bound to the run `run`: its records and its walk, its agents run with `run.config`'s launcher,
harness timeouts and limit wait."""


class CardRunService:
    """One run of one card: its preflight, its recorded and leased stage, the drive of the card under live control, the
    outcome rows, at most one comment on the card, and the payload."""

    def __init__(
        self,
        preflight: CardPreflightService,
        records: RunRecords,
        drivers: DriverFactory,
        comments: CommentOutboxService,
        clock: Clock,
    ) -> None:
        self._preflight = preflight
        self._records = records
        self._drivers = drivers
        self._comments = comments
        self._clock = clock

    def run(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
        max_limit_wait_hours: float = 0.0,
        checks: CheckConfig | None = None,
        task_edits: Mapping[str, object] | None = None,
    ) -> dict[str, Any]:
        """Run the card `card_id` of the repository at `root` once, and answer its payload.

        The preflight's refusals propagate unchanged, nothing held or written. The run's lease is then held with its
        claims: a lease another live process holds is `RunIsLiveError`, a claim another run took since the preflight is
        `ClaimedError`, each raised from the records' refusal with nothing written. Under the hold the run, story and
        subtask rows are written `started`, the driver is built from the `started` run row, and the card is driven once
        under live control, a pause or cancel reaching the drive through its one stop. The run row then ends
        `canceled` on a cancel, else with the walk's status; the story and subtask rows end with the walk's status. The
        card's outcome comment, when there is one, is queued and posted while the hold is held; a board refusal is one
        more warning and changes nothing else. Any exception raised under the hold propagates unchanged after the hold
        is released, and one from the drive leaves the `started` rows, no outcome row and no comment.

        The payload's keys, in order: `run_id`, `card_id`, `story_id`, `branch`, `base_branch`, `worktree` (text),
        `status` (the run row's), `failed_phase`, `detail`, `skipped` (a list), `warnings` (a new list: the drive's,
        then the posting's).
        """
        pre = self._preflight.preflight(
            card_id,
            root=root,
            branch_prefix=branch_prefix,
            base_branch=base_branch,
            commands=commands,
            allow_no_verification=allow_no_verification,
            launcher=launcher,
            isolation_warning=isolation_warning,
            harness_timeout=harness_timeout,
            harness_timeouts=harness_timeouts,
            max_limit_wait_hours=max_limit_wait_hours,
            checks=checks,
            task_edits=task_edits,
        )
        with self.recorded(pre) as token:
            return self.engine(pre, token, commands=commands, allow_no_verification=allow_no_verification)

    @contextmanager
    def recorded(self, pre: CardPreflight) -> Iterator[str]:
        """Hold the run's lease with `pre.claims`, record the run, story and subtask rows `started`, and yield the
        lease's token.

        A lease another live process holds is `RunIsLiveError`, a claim another run took since the preflight is
        `ClaimedError`, each raised on entry from the records' refusal and chained from it, with nothing written. On
        every exit the hold exits as `RunRecords.hold` says, and an exception raised in the block propagates unchanged;
        the `started` rows stay.
        """
        with ExitStack() as stack:
            try:
                token = stack.enter_context(self._records.hold(pre.run_id, pre.claims))
            except LeaseHeldError as error:
                raise RunIsLiveError(error.holder, self._clock.now()) from error
            except ClaimHeldError as error:
                raise ClaimedError(error.holder, self._clock.now()) from error
            self._records.record_run(pre.run_record)
            self._records.record_story(pre.story)
            self._records.record_subtask(pre.story.card_id, pre.subtask)
            yield token

    def engine(
        self,
        pre: CardPreflight,
        token: str,
        *,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
    ) -> dict[str, Any]:
        """Drive the card of `pre` once under live control and answer the run's payload, called inside `recorded`'s
        block with its token `token`.

        The driver is built from `pre.run_record`, and the card is driven once with `commands` as a tuple, a pause or
        cancel reaching the drive through its one stop. The run row then ends `canceled` on a cancel, else with the
        walk's status; the story and subtask rows end with the walk's status. The card's outcome comment, when there is
        one, is queued and posted; a board refusal is one more warning and changes nothing else. An exception of the
        drive propagates unchanged with no outcome row and no comment. The payload is the one `run` describes.
        """
        driver = self._drivers(pre.run_record)
        stop = StopSignal()
        drive = self._records.controlled(
            lambda: driver.drive(
                card=pre.card,
                parent=pre.parent,
                subtask=pre.subtask,
                repo_dir=pre.root,
                commands=tuple(commands),
                allow_no_verification=allow_no_verification,
                stop=stop,
                resume_from=None,
            ),
            token=token,
            stop=stop,
        )
        status = card_run_status(drive.status, stop)
        self._records.record_run(pre.run_record.model_copy(update={"status": status}))
        self._records.record_story(pre.story.model_copy(update={"status": drive.status}))
        self._records.record_subtask(pre.story.card_id, pre.subtask.model_copy(update={"status": drive.status}))
        warnings = list(drive.warnings)
        comment = card_outcome_comment(
            run_id=pre.run_id, card=pre.card, drive=drive, stop=stop, branch=pre.branch, token=token,
            branch_prefix=pre.run_record.branch_prefix, base_branch=pre.base_branch,
            gated=bool(commands) or allow_no_verification, workflow=flow_name(pre.run_record.config.task_edits),
        )
        if comment is not None:
            self._comments.enqueue(comment, run_id=pre.run_id, now=self._clock.now())
            warnings.extend(self._comments.flush(pre.root, card_ids=[pre.card.id]))
        return {
            "run_id": pre.run_id,
            "card_id": pre.card.id,
            "story_id": pre.parent.id,
            "branch": pre.branch,
            "base_branch": pre.base_branch,
            "worktree": str(pre.worktree),
            "status": status,
            "failed_phase": drive.failed_phase,
            "detail": drive.detail,
            "skipped": list(drive.skipped),
            "warnings": warnings,
        }
