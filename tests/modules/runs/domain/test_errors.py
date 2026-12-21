from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BaseFailed,
    BoardError,
    BoardLockError,
    BoardLogExistsError,
    CardShapeError,
    CardStatusError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    ControlRefusedError,
    DependencyCycleError,
    DetachRefusedError,
    InvalidProfileError,
    InvalidWorkflowError,
    IsolationUnavailableError,
    LeaseHeldError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    NotResettableError,
    NotResumableError,
    ParentlessCardError,
    RecordsRefusedError,
    RepositoryBusyError,
    ResetOfLiveRunError,
    RunFlagError,
    RunIsLiveError,
    StoryBlockedError,
    StoryNotFoundError,
    SubtaskWalkError,
    UnfinishedMergeError,
    UnknownRunError,
    UnreadableProfileError,
    WorkflowStepError,
)


@pytest.mark.parametrize("blockers, message, ids", [
    pytest.param([("b1", "B")], 'story "S" (s1) is blocked by "B" (b1) — run them first, or run the milestone', ("b1",),
                 id="one blocker"),
    pytest.param([("b1", "B"), ("c1", "C")],
                 'story "S" (s1) is blocked by "B" (b1), "C" (c1) — run them first, or run the milestone', ("b1", "c1"),
                 id="two blockers in order"),
])
def test_a_blocked_story_names_each_blocker_and_keeps_their_ids(blockers, message, ids):
    error = StoryBlockedError("s1", "S", blockers)
    assert str(error) == message
    assert error.blockers == ids
    assert error.story_id == "s1"
    assert isinstance(error, ValueError)


def test_a_blocked_story_ends_its_message_with_the_advice_given():
    assert str(StoryBlockedError("s1", "S", [("b1", "B")], advice="set it done")) == (
        'story "S" (s1) is blocked by "B" (b1) — set it done'
    )


def test_a_story_not_found_is_a_value_error_with_its_message():
    error = StoryNotFoundError("no story x")
    assert str(error) == "no story x"
    assert isinstance(error, ValueError)


@pytest.mark.parametrize("error", [
    pytest.param(MilestoneNotFoundError, id="a milestone that cannot be found is a value error"),
    pytest.param(CensusOrderError, id="siblings that cannot be ordered are a value error"),
])
def test_a_census_refusal_is_a_value_error(error):
    assert issubclass(error, ValueError)


def test_a_dependency_cycle_error_is_a_value_error():
    assert issubclass(DependencyCycleError, ValueError)


def test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message():
    error = MilestoneBlockersError("milestone m3 is blocked by 2 milestones that are not landed (m1, m2)")

    assert (str(error), isinstance(error, ValueError)) == (
        "milestone m3 is blocked by 2 milestones that are not landed (m1, m2)", True,
    )


def test_a_card_shape_refusal_is_a_value_error_carrying_its_message():
    error = CardShapeError(
        'card shape: milestone "M" (m1) has 1 problem(s) — story "S" (s1) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again"
    )

    assert (str(error), isinstance(error, ValueError)) == (
        'card shape: milestone "M" (m1) has 1 problem(s) — story "S" (s1) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        True,
    )


NO_DEFAULT = (
    "no --base-branch given and /w/repo has no default branch to derive (no origin/HEAD, no commits on the checked-out"
    " branch, no `master`); pass --base-branch. Existing branches: "
)


@pytest.mark.parametrize("error_type", [
    pytest.param("CardNotFoundError", id="with the board's kind"),
    pytest.param(None, id="without a kind"),
])
def test_a_board_error_carries_the_board_s_message_and_kind(error_type):
    error = BoardError("no card with id nope", error_type=error_type)
    assert (str(error), error.message, error.error_type, isinstance(error, RuntimeError)) == (
        "no card with id nope", "no card with id nope", error_type, True)


def test_a_board_lock_error_carries_its_kind_and_is_not_a_board_error():
    error = BoardLockError("the board lock is busy", kind="LockTimeoutError")
    assert (str(error), error.message, error.kind, isinstance(error, BoardError), isinstance(error, RuntimeError)) == (
        "the board lock is busy", "the board lock is busy", "LockTimeoutError", False, True)


def test_a_records_refusal_names_its_kind_before_its_message():
    error = RecordsRefusedError("StoreBusyError", "the store stayed busy")
    assert (str(error), error.kind, error.message, isinstance(error, RuntimeError)) == (
        "StoreBusyError: the store stayed busy", "StoreBusyError", "the store stayed busy", True)


@pytest.mark.parametrize("requested, branches, message", [
    pytest.param("master", ["develop", "main"],
                 "--base-branch 'master' is not a branch of /w/repo; existing branches: develop, main",
                 id="requested-with-branches"),
    pytest.param("master", [], "--base-branch 'master' is not a branch of /w/repo; existing branches: none",
                 id="requested-no-branches"),
    pytest.param(None, ["develop"], NO_DEFAULT + "develop", id="derived-with-branches"),
    pytest.param(None, [], NO_DEFAULT + "none", id="derived-no-branches"),
])
def test_a_base_branch_refusal_names_the_repository_and_the_branches(requested, branches, message):
    error = BaseBranchError(Path("/w/repo"), requested, branches)
    assert (
        str(error), error.repo, error.requested, error.branches, type(error).__name__,
        isinstance(error, RuntimeError), isinstance(error, ValueError),
    ) == (message, Path("/w/repo"), requested, tuple(branches), "BaseBranchError", True, False)


@pytest.mark.parametrize("refusal, name", [
    pytest.param(NotResumableError, "NotResumableError", id="not-resumable"),
    pytest.param(CheckpointMismatchError, "CheckpointMismatchError", id="checkpoint-mismatch"),
])
def test_a_resume_refusal_carries_its_message_and_is_a_runtime_error(refusal, name):
    error = refusal("why")
    assert (str(error), isinstance(error, RuntimeError), isinstance(error, ValueError), type(error).__name__) == (
        "why", True, False, name,
    )


def test_the_resume_refusals_are_distinct_types():
    refusals = (NotResumableError, CheckpointMismatchError, BaseBranchError)
    assert [issubclass(one, other) for one in refusals for other in refusals if one is not other] == [False] * 6


PROFILE_FILE = Path("/w/repo/unlit.toml")


@pytest.mark.parametrize("problems, message", [
    pytest.param([("run.max_concurrent", "must be 1 or more")],
                 "/w/repo/unlit.toml is not a valid profile: run.max_concurrent: must be 1 or more", id="one-problem"),
    pytest.param([("run.max_concurrent", "must be 1 or more"), ("docs.specs", "must be a non-empty relative path")],
                 "/w/repo/unlit.toml is not a valid profile: run.max_concurrent: must be 1 or more;"
                 " docs.specs: must be a non-empty relative path",
                 id="two-problems-in-order"),
])
def test_an_invalid_profile_lists_every_problem_in_order(problems, message):
    error = InvalidProfileError(PROFILE_FILE, problems)
    assert (
        str(error), error.path, error.problems, type(error).__name__,
        isinstance(error, RuntimeError), isinstance(error, ValueError),
    ) == (message, PROFILE_FILE, tuple(problems), "InvalidProfileError", True, False)


@pytest.mark.parametrize("problems, message", [
    pytest.param([("steps[0]", "names no step"), ("", "phase 'x': bad")], "steps[0]: names no step; phase 'x': bad",
                 id="a-keyed-problem-then-a-whole-workflow-problem"),
    pytest.param([("step.audit.after", "names no step 'nope'")], "step.audit.after: names no step 'nope'",
                 id="one-keyed-problem"),
])
def test_an_invalid_workflow_lists_each_problem_and_a_whole_workflow_problem_alone(problems, message):
    error = InvalidWorkflowError(problems)

    assert (str(error), error.problems, isinstance(error, RuntimeError), isinstance(error, ValueError)) == (
        message, tuple(problems), True, False,
    )


def test_an_unreadable_profile_names_its_reason():
    error = UnreadableProfileError(PROFILE_FILE, "Expected '=' after a key (line 1, column 5)")
    assert (
        str(error), error.path, error.reason, type(error).__name__,
        isinstance(error, RuntimeError), isinstance(error, ValueError),
    ) == (
        "/w/repo/unlit.toml cannot be read: Expected '=' after a key (line 1, column 5)",
        PROFILE_FILE, "Expected '=' after a key (line 1, column 5)", "UnreadableProfileError", True, False,
    )


@pytest.mark.parametrize("error, detail, stopped", [
    pytest.param(BaseFailed("why"), "why", False, id="a real failure by default"),
    pytest.param(BaseFailed("parked", stopped=True), "parked", True, id="a stopped base"),
])
def test_a_failed_base_keeps_its_detail_and_whether_it_was_stopped(error, detail, stopped):
    assert (str(error), error.detail, error.stopped, isinstance(error, Exception), isinstance(error, RuntimeError)) == (
        detail, detail, stopped, True, False,
    )


def test_an_unfinished_merge_keeps_its_worktree_and_message():
    error = UnfinishedMergeError("/w/wt", "a merge is already in progress in /w/wt")
    assert (error.worktree, str(error), isinstance(error, RuntimeError)) == (
        "/w/wt", "a merge is already in progress in /w/wt", True,
    )


@pytest.mark.parametrize("refusal", [
    pytest.param(WorkflowStepError, id="a workflow step failed"),
    pytest.param(SubtaskWalkError, id="a walk was refused"),
])
def test_a_workflow_failure_carries_the_workflow_s_message(refusal):
    error = refusal("git exited 128")
    assert (str(error), error.args, isinstance(error, RuntimeError)) == ("git exited 128", ("git exited 128",), True)


def test_an_unknown_run_names_the_run_the_repository_and_unlit_runs():
    error = UnknownRunError("no-such-run", Path("/w/repo"))

    assert (str(error), error.run_id, error.root, isinstance(error, RuntimeError), isinstance(error, ValueError)) == (
        "run 'no-such-run' is not in the projection for /w/repo (`unlit runs` lists the ones that are)",
        "no-such-run", Path("/w/repo"), True, False,
    )


def test_a_busy_repository_is_a_workflow_step_error_keeping_its_repo():
    error = RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder")

    assert (str(error), error.repo, isinstance(error, WorkflowStepError), isinstance(error, RuntimeError)) == (
        "the git lock of /w/repo is held by another holder", "/w/repo", True, True,
    )


@pytest.mark.parametrize("failure, name", [
    pytest.param(WorkflowStepError, "WorkflowStepError", id="a failed workflow step keeps the workflow's message"),
    pytest.param(CardStatusError, "CardStatusError", id="a failed status write keeps the board's message"),
])
def test_a_step_failure_carries_its_message_and_is_a_runtime_error(failure, name):
    error = failure("why")

    assert (str(error), isinstance(error, RuntimeError), isinstance(error, ValueError), type(error).__name__) == (
        "why", True, False, name,
    )


CLAIM_READ_AT = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)


@pytest.mark.parametrize("key, message", [
    pytest.param("card:c1",
                 "card c1 is being driven by run r2 (pid 4242 on box, heartbeat 12s ago); wait for it, or `unlit pause r2`",
                 id="a card key reads as a card"),
    pytest.param("branch:m3-integrate",
                 "branch m3-integrate is being driven by run r2 (pid 4242 on box, heartbeat 12s ago); wait for it, or"
                 " `unlit pause r2`",
                 id="a branch key reads as a branch"),
    pytest.param("lease",
                 "lease  is being driven by run r2 (pid 4242 on box, heartbeat 12s ago); wait for it, or `unlit pause r2`",
                 id="a key with no colon reads with an empty name"),
])
def test_a_claimed_key_names_its_holder_its_heartbeat_age_and_unlit_pause(key, message):
    holder = ClaimHolder(key=key, run_id="r2", pid=4242, host="box", heartbeat_at=CLAIM_READ_AT - timedelta(seconds=12.9))

    error = ClaimedError(holder, CLAIM_READ_AT)

    assert (str(error), error.key, error.run_id, isinstance(error, RuntimeError)) == (message, key, "r2", True)


def test_a_board_error_keeps_the_boards_message_and_kind():
    error = BoardError("no card with id x", error_type="CardNotFoundError")
    bare = BoardError("the board is down")

    assert (str(error), error.message, error.error_type, bare.error_type, isinstance(error, RuntimeError)) == (
        "no card with id x", "no card with id x", "CardNotFoundError", None, True,
    )


def test_a_parentless_card_refusal_is_a_runtime_error_carrying_its_message():
    error = ParentlessCardError("card c1 ('Loose') has no parent card")

    assert (str(error), isinstance(error, RuntimeError), isinstance(error, ValueError), type(error).__name__) == (
        "card c1 ('Loose') has no parent card", True, False, "ParentlessCardError",
    )


LIVE_BEAT = CLAIM_READ_AT - timedelta(seconds=12.9)


def test_a_run_still_live_names_its_holder_its_heartbeat_age_and_unlit_status():
    holder = LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT)

    error = RunIsLiveError(holder, CLAIM_READ_AT)

    assert (str(error), error.run_id, isinstance(error, RuntimeError)) == (
        "run r2 is still running in pid 4242 on box (heartbeat 12s ago); wait for it to exit, or `unlit status r2`",
        "r2",
        True,
    )


@pytest.mark.parametrize("error, holder, message", [
    pytest.param(LeaseHeldError, LeaseHolder(run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT),
                 "the lease of run r2 is held by pid 4242 on box", id="a held lease"),
    pytest.param(ClaimHeldError, ClaimHolder(key="card:c1", run_id="r2", pid=4242, host="box", heartbeat_at=LIVE_BEAT),
                 "card:c1 is held by the live lease of run r2", id="a held claim"),
])
def test_a_held_lease_or_claim_keeps_its_holder(error, holder, message):
    raised = error(holder)

    assert (raised.holder, str(raised), isinstance(raised, RuntimeError)) == (holder, message, True)


def test_an_existing_board_log_is_a_value_error_naming_the_log():
    log = Path("/data/boards/20260930T080030Z-abc.log")

    error = BoardLogExistsError(log)

    assert (str(error), error.log, isinstance(error, ValueError)) == (
        "board log /data/boards/20260930T080030Z-abc.log already exists: another board run on this repository was"
        " detached in the same second; run the command again",
        log,
        True,
    )


def test_a_refused_detach_keeps_its_kind_and_message():
    error = DetachRefusedError("PermissionError", "[Errno 13] Permission denied")

    assert (str(error), error.kind, error.message, isinstance(error, RuntimeError), isinstance(error, ValueError)) == (
        "PermissionError: [Errno 13] Permission denied", "PermissionError", "[Errno 13] Permission denied", True, False,
    )


def test_a_control_refusal_keeps_its_kind_and_reads_as_its_message():
    error = ControlRefusedError("NotRunningError", "run r1 is stopped")
    assert (error.kind, error.message, str(error), isinstance(error, RuntimeError)) == (
        "NotRunningError", "run r1 is stopped", "run r1 is stopped", True
    )


def test_a_finished_run_is_not_resettable_and_points_at_unlit_run():
    error = NotResettableError("r1")

    assert (str(error), error.run_id, isinstance(error, RuntimeError)) == (
        "run r1 finished (done), so there is nothing to close; start new work with `unlit run`", "r1", True,
    )


@pytest.mark.parametrize("holder, message", [
    pytest.param(
        LeaseHolder(run_id="r1", pid=41, host="h", heartbeat_at=CLAIM_READ_AT - timedelta(seconds=5)),
        "run r1 is still running in pid 41 on h (heartbeat 5s ago); `unlit cancel r1` stops it, and `unlit reset` is for"
        " a run nobody is driving",
        id="this-host",
    ),
    pytest.param(
        LeaseHolder(run_id="r1", pid=0, host="other.invalid", heartbeat_at=CLAIM_READ_AT - timedelta(seconds=5)),
        "run r1 is still running in pid 0 on other.invalid (heartbeat 5s ago); `unlit cancel r1` stops it, and"
        " `unlit reset` is for a run nobody is driving",
        id="another-host",
    ),
    pytest.param(
        LeaseHolder(run_id="r1", pid=41, host="h", heartbeat_at=CLAIM_READ_AT - timedelta(seconds=5.9)),
        "run r1 is still running in pid 41 on h (heartbeat 5s ago); `unlit cancel r1` stops it, and `unlit reset` is for"
        " a run nobody is driving",
        id="age-truncates",
    ),
])
def test_a_reset_of_a_live_run_names_its_holder_its_heartbeat_age_and_unlit_cancel(holder, message):
    error = ResetOfLiveRunError(holder, CLAIM_READ_AT)
    shown = str(error)

    assert (shown, error.run_id, isinstance(error, RuntimeError), "unlit resume" in shown, "unlit status" in shown) == (
        message, "r1", True, False, False,
    )


def test_an_unavailable_isolation_names_the_probe_and_the_way_out():
    error = IsolationUnavailableError("bwrap", "bwrap --ro-bind / / true: exit 1")

    assert (str(error), error.mode, error.detail, isinstance(error, ValueError)) == (
        "isolation bwrap is unavailable: bwrap --ro-bind / / true: exit 1 — pass --isolation none to run without it",
        "bwrap",
        "bwrap --ro-bind / / true: exit 1",
        True,
    )


def test_a_run_flag_error_keeps_its_option_and_message():
    error = RunFlagError("'--harness-timeout'", "'59': seconds must be from 60 to 86400 inclusive")

    assert (error.option, error.message, str(error), isinstance(error, ValueError)) == (
        "'--harness-timeout'", "'59': seconds must be from 60 to 86400 inclusive",
        "'59': seconds must be from 60 to 86400 inclusive", True,
    )
