from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_outbox_records import FakeOutboxRecords
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_subtask_driver import FakeSubtaskDriver, ScriptedDrive
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_story,
)
from tests.modules.runs.application.services.story_rig import card_run_service, fitting_branches
from tests.modules.runs.builders import a_plan_id
from unlit.kernel.stop import Command, StopSignal
from unlit.modules.runs.application.logic.comments import (
    agent_reason,
    compose_canceled,
    compose_done,
    compose_escalated,
)
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.application.services.card_run_service import CardRunService
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.comment import Comment
from unlit.modules.runs.domain.errors import (
    BoardLockError,
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    ParentlessCardError,
    RunIsLiveError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.steps import SubtaskDrive

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
STORY = a_plan_id(1)
SUBTASK = a_plan_id(11)
RUN_ID = mint_run_id(SUBTASK, NOW)
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = "lease-token"
CLAIM = f"card:{SUBTASK}"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
FAST = {"name": "fast", "remove": ["validate_plan"]}
BEAT = NOW - timedelta(seconds=12.9)

DONE_RESULTS = {"spec": {"path": "docs/specs/card.md"}}
DONE = SubtaskDrive("done", results=DONE_RESULTS, warnings=("w1",), skipped=("plan",))
ESCALATED = SubtaskDrive(
    "escalated", failed_phase="review", detail="two blockers left", results={"review": {"unresolved_blockers": ["b1"]}},
)
STOPPED = SubtaskDrive("stopped", before_phase="review")
LOCK_BUSY = BoardLockError("the board lock is busy", kind="LockTimeoutError")
REFUSED = (
    f"board comment {RUN_ID}/{SUBTASK}/done on card {SUBTASK} not posted (attempt 1 of 3), will retry:"
    " the board lock is busy"
)
LIVE_LEASE = LeaseHolder(run_id=RUN_ID, pid=4242, host="box", heartbeat_at=BEAT)
CLAIM_AFTER = ClaimHolder(key=CLAIM, run_id=OTHER_RUN, pid=4242, host="box", heartbeat_at=BEAT)


def stopped_when_requested(stop: StopSignal) -> SubtaskDrive:
    return STOPPED if stop.requested else SubtaskDrive("done")


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    driver: FakeSubtaskDriver
    outbox: FakeOutboxRecords
    clock: FakeClock
    built: list[Run] = field(default_factory=list)

    def drivers(self, run: Run) -> FakeSubtaskDriver:
        self.built.append(run)
        self.records.journal.append(("drivers", run.id))
        return self.driver

    def service(self) -> CardRunService:
        return card_run_service(self.records, self.board, self.drivers, self.outbox, self.clock)

    def run(self, card_id: str = SUBTASK, **overrides: object) -> dict[str, Any]:
        given: dict[str, object] = {"root": ROOT, "branch_prefix": PREFIX, "base_branch": "main"}
        given.update(overrides)
        return self.service().run(card_id, **given)

    def branch(self) -> str:
        return branch_of(self.board.board, SUBTASK)

    def names(self) -> list[str]:
        return [entry[0] for entry in self.records.journal]

    def drive_entry(self) -> tuple:
        return next(entry for entry in self.records.journal if entry[0] == "drive")

    def outcome(self) -> tuple[str, ...]:
        after = self.records.journal[self.records.journal.index(("closed", TOKEN)) + 1:]
        return tuple(entry[-1].status for entry in after if entry[0].startswith("record_"))

    def posts(self) -> list[tuple]:
        return [write for write in self.board.board.writes if write[0] == "comment_add"]


def a_rig(
    drive: ScriptedDrive = DONE,
    *,
    controls: tuple[Command, ...] = (),
    refusal: LeaseHolder | ClaimHolder | None = None,
) -> Rig:
    journal: list[tuple] = []
    board = FakeRunsBoard()
    seed_story(board.board, seed_milestone(board.board), 1)
    records = FakeRunRecords(journal, controls=controls, refusal=refusal, settled=True)
    return Rig(
        board,
        records,
        FakeSubtaskDriver({SUBTASK: drive}, journal),
        FakeOutboxRecords(witness=lambda: len(journal), records=records),
        FakeClock(NOW),
    )


def started_run(config: RunConfig | None = None) -> Run:
    return Run(
        id=RUN_ID, workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix=PREFIX, status="started",
        started_at=NOW, config=config or RunConfig(),
    )


def started_story(branch: str) -> StoryRun:
    return StoryRun(card_id=STORY, title="Story 1", level=0, status="started", tip_branch=branch)


def started_subtask(branch: str) -> SubtaskRun:
    return SubtaskRun(
        card_id=SUBTASK, branch=branch, base_branch="main", status="started", worktree_path=worktree_for(ROOT, branch),
    )


def a_payload(branch: str, status: str, answer: SubtaskDrive, warnings: list[str]) -> dict[str, Any]:
    return {
        "run_id": RUN_ID,
        "card_id": SUBTASK,
        "story_id": STORY,
        "branch": branch,
        "base_branch": "main",
        "worktree": str(worktree_for(ROOT, branch)),
        "status": status,
        "failed_phase": answer.failed_phase,
        "detail": answer.detail,
        "skipped": list(answer.skipped),
        "warnings": warnings,
    }


def done_comment(branch: str) -> Comment:
    return compose_done(run_id=RUN_ID, card_id=SUBTASK, results=DONE_RESULTS, branch=branch, resumed_at=None)


def escalation_comment(branch: str) -> Comment:
    return compose_escalated(
        run_id=RUN_ID, card_id=SUBTASK, token=TOKEN, failed_phase="review", detail="two blockers left",
        reason=agent_reason(ESCALATED.results, "review"),
    )


def cancel_comment(branch: str) -> Comment:
    return compose_canceled(
        run_id=RUN_ID, card_id=SUBTASK, before_phase="review", branch=branch,
        relaunch=f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main",
    )


def post(comment: Comment) -> tuple:
    return ("comment_add", comment.card_id, comment.body, "unlit")


@pytest.mark.parametrize("drive, controls, lock_error, answer, status, rows, comments, warnings", [
    pytest.param(DONE, (), None, DONE, "done", ("done", "done", "done"), (done_comment,), ["w1"], id="done"),
    pytest.param(ESCALATED, (), None, ESCALATED, "escalated", ("escalated", "escalated", "escalated"),
                 (escalation_comment,), [], id="escalated"),
    pytest.param(stopped_when_requested, ("cancel",), None, STOPPED, "canceled", ("canceled", "stopped", "stopped"),
                 (cancel_comment,), [], id="canceled"),
    pytest.param(stopped_when_requested, ("pause",), None, STOPPED, "stopped", ("stopped", "stopped", "stopped"),
                 (), [], id="paused"),
    pytest.param(ESCALATED, ("cancel",), None, ESCALATED, "canceled", ("canceled", "escalated", "escalated"),
                 (escalation_comment,), [], id="cancel-meets-escalation"),
    pytest.param(DONE, ("cancel",), None, DONE, "canceled", ("canceled", "done", "done"), (done_comment,), ["w1"],
                 id="late-cancel-after-done"),
    pytest.param(DONE, (), LOCK_BUSY, DONE, "done", ("done", "done", "done"), (), ["w1", REFUSED],
                 id="board-refuses-comment"),
])
def test_a_card_run_ends(drive, controls, lock_error, answer, status, rows, comments, warnings):
    rig = a_rig(drive, controls=controls)
    rig.board.lock_error = lock_error

    payload = rig.run()

    branch = rig.branch()
    assert (list(payload.items()), rig.outcome(), rig.posts()) == (
        list(a_payload(branch, status, answer, warnings).items()),
        rows,
        [post(compose(branch)) for compose in comments],
    )


def test_a_done_run_is_held_recorded_driven_and_released_in_order():
    rig = a_rig()

    rig.run()

    branch = rig.branch()
    journal = rig.records.journal
    stop = journal[6][7]
    assert (journal, type(stop)) == (
        [
            ("hold", RUN_ID, (CLAIM,)),
            ("record_run", started_run()),
            ("record_story", started_story(branch)),
            ("record_subtask", STORY, started_subtask(branch)),
            ("drivers", RUN_ID),
            ("controlled", TOKEN),
            ("drive", SUBTASK, STORY, started_subtask(branch), ROOT, (), False, stop, None),
            ("closed", TOKEN),
            ("record_run", started_run().model_copy(update={"status": "done"})),
            ("record_story", started_story(branch).model_copy(update={"status": "done"})),
            ("record_subtask", STORY, started_subtask(branch).model_copy(update={"status": "done"})),
            ("release", TOKEN),
        ],
        StopSignal,
    )
    assert [(name, witnessed) for name, _key, witnessed in rig.outbox.calls] == [
        ("enqueue_comment", 11), ("pending_comments", 11), ("mark_comment_posted", 11),
    ]


def test_the_drive_gets_the_card_the_started_row_and_the_stop_the_controls_reached():
    rig = a_rig(controls=("pause",))

    rig.run(commands=("pytest",), allow_no_verification=True)

    entry = rig.drive_entry()
    assert (entry[:7], entry[8], type(entry[7]), entry[7].requested) == (
        ("drive", SUBTASK, STORY, started_subtask(rig.branch()), ROOT, ("pytest",), True), None, StopSignal, "pause",
    )


@pytest.mark.parametrize("overrides, config", [
    pytest.param({"launcher": "bwrap", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(launcher="bwrap", isolation_warning=FALLBACK_WARNING), id="launcher-and-warning"),
    pytest.param({}, RunConfig(), id="no-timeout"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(harness_timeout=600.0, harness_timeouts={"review": 900.0}), id="default-and-per-phase"),
    pytest.param({"harness_timeouts": {"implement": 1200.0}}, RunConfig(harness_timeouts={"implement": 1200.0}),
                 id="per-phase-alone"),
    pytest.param({"max_limit_wait_hours": 6.0}, RunConfig(max_limit_wait_hours=6.0), id="max-limit-wait"),
    pytest.param({"checks": CHECK}, RunConfig(check=CHECK), id="checker"),
    pytest.param({"task_edits": EDITS}, RunConfig(task_edits=EDITS), id="task-edits"),
])
def test_the_driver_is_built_once_from_the_recorded_started_run(overrides, config):
    rig = a_rig()

    rig.run(**overrides)

    assert (rig.built, rig.names()[:6]) == (
        [started_run(config)], ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled"],
    )


@pytest.mark.parametrize("refusal, error, cause, message", [
    pytest.param(LIVE_LEASE, RunIsLiveError, LeaseHeldError,
                 f"run {RUN_ID} is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or"
                 f" `unlit status {RUN_ID}`",
                 id="lease-held"),
    pytest.param(CLAIM_AFTER, ClaimedError, ClaimHeldError,
                 f"card {SUBTASK} is being driven by run {OTHER_RUN} (pid 4242 on box, heartbeat 12s ago); wait for"
                 f" it, or `unlit pause {OTHER_RUN}`",
                 id="claim-taken-after-preflight"),
])
def test_a_refused_hold_is_translated_with_nothing_written(refusal, error, cause, message):
    rig = a_rig(refusal=refusal)

    with pytest.raises(error) as raised:
        rig.run()

    assert (
        str(raised.value), type(raised.value.__cause__), raised.value.__cause__.holder,
        rig.records.journal, rig.built, rig.outbox.calls, rig.posts(),
    ) == (message, cause, refusal, [("hold", RUN_ID, (CLAIM,))], [], [], [])


@pytest.mark.parametrize("raised", [
    pytest.param(RuntimeError("the walk crashed"), id="runtime-error"),
    pytest.param(KeyboardInterrupt(), id="keyboard-interrupt"),
])
def test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome(raised):
    rig = a_rig(raised)

    with pytest.raises(type(raised)) as caught:
        rig.run()

    assert (caught.value, rig.names(), rig.outbox.calls, rig.posts()) == (
        raised,
        ["hold", "record_run", "record_story", "record_subtask", "drivers", "controlled", "drive", "release"],
        [],
        [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(LeaseHeldError(LIVE_LEASE), id="a-held-lease-from-the-drive"),
    pytest.param(ClaimHeldError(CLAIM_AFTER), id="a-held-claim-from-the-drive"),
])
def test_an_error_inside_the_hold_is_never_translated(raised):
    rig = a_rig(raised)

    with pytest.raises(type(raised)) as caught:
        rig.run()

    assert (caught.value, type(caught.value), caught.value.__cause__, rig.names()[-1]) == (
        raised, type(raised), None, "release",
    )


def test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list():
    rig = a_rig()

    rig.run(commands=["pytest", "ruff check"])

    assert (rig.drive_entry()[5], rig.built[0].config.verify) == (("pytest", "ruff check"), ["pytest", "ruff check"])


def test_the_warnings_are_a_new_list_the_drive_s_first():
    drive = SubtaskDrive("done", warnings=("w1", "w2"))
    rig = a_rig(drive)
    rig.board.lock_error = LOCK_BUSY

    payload = rig.run()

    assert (payload["warnings"], type(payload["warnings"]), drive.warnings) == (["w1", "w2", REFUSED], list, ("w1", "w2"))


def test_a_preflight_refusal_holds_nothing():
    rig = a_rig()

    with pytest.raises(ParentlessCardError):
        rig.run(MILESTONE)

    assert (rig.records.journal, rig.built, rig.outbox.calls) == ([], [], [])


def test_a_flush_failure_other_than_a_board_refusal_propagates_after_the_outcome_rows_and_the_release():
    rig = a_rig()
    lost = RuntimeError("the lease was lost")
    rig.outbox.errors["mark_comment_posted"] = [lost]

    with pytest.raises(RuntimeError) as caught:
        rig.run()

    assert (caught.value, rig.outcome(), rig.names()[-1], len(rig.posts())) == (
        lost, ("done", "done", "done"), "release", 1,
    )


def a_preflight(rig: Rig, **overrides: Any) -> CardPreflight:
    return CardPreflightService(rig.records, rig.board, rig.clock, fitting_branches()).preflight(
        SUBTASK, root=ROOT, branch_prefix=PREFIX, base_branch="main", **overrides,
    )


def test_recorded_holds_then_records_started_and_yields_the_token():
    rig = a_rig()
    pre = a_preflight(rig)

    with rig.service().recorded(pre) as token:
        inside = list(rig.records.journal)

    branch = rig.branch()
    assert (token, inside, rig.records.journal[len(inside):], rig.built) == (
        TOKEN,
        [
            ("hold", RUN_ID, (CLAIM,)),
            ("record_run", started_run()),
            ("record_story", started_story(branch)),
            ("record_subtask", STORY, started_subtask(branch)),
        ],
        [("release", TOKEN)],
        [],
    )


def test_engine_inside_recorded_answers_what_run_answers():
    through_run, split = a_rig(), a_rig()

    answer = through_run.run(commands=("pytest",), allow_no_verification=True)
    service = split.service()
    pre = a_preflight(split, commands=("pytest",), allow_no_verification=True)
    with service.recorded(pre) as token:
        payload = service.engine(pre, token, commands=("pytest",), allow_no_verification=True)

    run_journal, split_journal = through_run.records.journal, split.records.journal
    assert (payload, len(split_journal), split.outcome(), split.posts()) == (
        answer, len(run_journal), through_run.outcome(), through_run.posts(),
    )
    assert [entry for entry in split_journal if entry[0] != "drive"] == [
        entry for entry in run_journal if entry[0] != "drive"
    ]


@pytest.mark.parametrize("task_edits, relaunch", [
    pytest.param(FAST, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main --workflow fast",
                 id="a-named-flow"),
    pytest.param(EDITS, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main", id="the-flow-task"),
    pytest.param(None, f"unlit run --card {SUBTASK} --branch-prefix {PREFIX} --base-branch main", id="no-flow"),
])
def test_a_canceled_card_run_relaunches_its_own_flow(task_edits, relaunch):
    rig = a_rig(stopped_when_requested, controls=("cancel",))

    rig.run(task_edits=task_edits)

    assert rig.posts() == [post(compose_canceled(
        run_id=RUN_ID, card_id=SUBTASK, before_phase="review", branch=rig.branch(), relaunch=relaunch,
    ))]
