import contextlib
import os
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, REPO, fresh_sandbox
from tests.fakes.scripted_agent import Acts, Answers, Play, ScriptedAgent
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    CardSeed,
    Wired,
    a_lease_row,
    events,
    git,
    wired,
)
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    ClaimedError,
    ClaimHeldError,
    LeaseHeldError,
    ParentlessCardError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import CheckConfig, RunConfig
from unlit.modules.runs.domain.preflight import CardPreflight

PREFIX = "m3"
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
MILESTONE = "Milestone 3: orchestration"
STORY = "Story 1"
SUBTASK = "Story 1 subtask 1"
BOARD = (CardSeed(MILESTONE), CardSeed(STORY, parent=MILESTONE), CardSeed(SUBTASK, parent=STORY))
OTHER_RUN = "20260930T075900Z-0000beef"
TOKEN = SPREAD_UUIDS[5].hex
"""The token of the run's lease: the id the id source mints for the run's hold."""
PID = 4242
BEAT = NOW - timedelta(seconds=12.9)
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
FAST = {"name": "fast", "remove": ["validate_plan"]}
UNRESOLVED = {"name": "task", "remove": ["no_such_phase"]}
REVIEW_BLOCKED: dict[str, Sequence[Play]] = {"review": [Answers({"unresolved_blockers": ["b1"]})]}
REVIEW_DETAIL = (
    "phase 'review' gate 'review_blockers_gate' failed: blocked=review, detail=review left 1 unresolved blocker(s): b1"
)
FLOW_REFUSED = (
    "the run's recorded flow no longer resolves: remove[0]: names no built-in step; they are: explore, spec,"
    " validate_spec, plan, validate_plan, implement, review"
)
FIRST_STOPS = ("worktree", "explore")
"""Where a stop asked before the drive parks the walk: before its first step, or before its first agent phase."""
STARTED_EVENTS = ["lease_acquired", "run_upsert", "story_upsert", "subtask_upsert"]
OUTCOME_EVENTS = ["run_upsert", "story_upsert", "subtask_upsert"]


def a_board(
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Sequence[tuple[Sequence[str], object]] = (),
    passing: Sequence[Sequence[str]] = (),
    alive: Mapping[int, bool] | None = None,
) -> Wired:
    """`MILESTONE`, `STORY` and its one subtask `SUBTASK` on a real board in `REPO`, the clock at `NOW`, each card with
    its own short id; the agent plays `plays`, the command runner answers `commands`, then passes `["true"]` and
    `passing`, and holds the card's worktree as a directory; `REPO` is located."""
    w = wired(cards=BOARD, plays=plays, commands=commands, now=NOW, uuids=SPREAD_UUIDS, alive=alive)
    w.fakes.commands.passing.extend(list(each) for each in passing)
    w.fakes.commands.directories.add(str(worktree_of(w)))
    w.app.ports.runs.records.locate(REPO)
    return w


def run_id(w: Wired) -> str:
    return mint_run_id(w.ids[SUBTASK], NOW)


def branch_of(w: Wired) -> str:
    return task_branch(PREFIX, w.app.ports.runs.board.show(w.ids[SUBTASK], repo_dir=REPO))


def worktree_of(w: Wired) -> Path:
    return worktree_for(REPO, branch_of(w))


def given(**overrides: Any) -> dict[str, Any]:
    return {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": ["true"], **overrides}


def run_card(w: Wired, title: str = SUBTASK, **overrides: Any) -> dict[str, Any]:
    return w.card_runs().run(w.ids[title], **given(**overrides))


def preflight(w: Wired, **overrides: Any) -> CardPreflight:
    return w.card_preflights().preflight(w.ids[SUBTASK], **given(**overrides))


def controlled(w: Wired, command: str, **overrides: Any) -> dict[str, Any]:
    """The card run split at `recorded`: `command` (`pause` or `cancel`) asked through the real controller once the run
    is held, then the engine."""
    asked = given(**overrides)
    service = w.card_runs()
    pre = w.card_preflights().preflight(w.ids[SUBTASK], **asked)
    with service.recorded(pre) as token:
        control = CancelRun(pre.run_id, REPO) if command == "cancel" else PauseRun(pre.run_id, REPO)
        answer = w.runs.cancel(control) if command == "cancel" else w.runs.pause(control)
        assert isinstance(answer, ControlRequested), answer
        return service.engine(
            pre, token, commands=asked["commands"], allow_no_verification=asked.get("allow_no_verification", False),
        )


def parked_before(answer: dict[str, Any]) -> str:
    """The phase a stopped walk parked before, checked to be one of `FIRST_STOPS`."""
    phase = answer["detail"].removeprefix("stopped before ")
    assert phase in FIRST_STOPS, answer["detail"]
    return phase


def rows(w: Wired) -> tuple[str, str, str]:
    """The stored run's, story's and subtask's statuses."""
    run = w.run(run_id(w))
    assert run is not None
    story = run.stories[0]
    return run.status, story.status, story.subtasks[0].status


def kinds(w: Wired) -> list[str]:
    return [kind for _run, kind in events(w)]


def released(w: Wired) -> bool:
    """Whether the run's lease and the card's claim are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(run_id(w), (card_claim(w.ids[SUBTASK]),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def lease_token(w: Wired) -> str:
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (run_id(w),)).fetchone()["token"]


def claimed(w: Wired) -> None:
    """`OTHER_RUN` holds a live lease that claims the card, handed off so it stays held."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, (card_claim(w.ids[SUBTASK]),)) as token:
        records.hand_off(token)


def nothing(w: Wired) -> None:
    return None


class CancelsDuringReview(ScriptedAgent):
    """The scripted agent, asking a cancel of the run through the real controller while its `review` launch runs: after
    the walk's last stop check, so the cancel reaches the run and never parks the walk."""

    def __init__(self, w: Wired, plays: Mapping[str, Sequence[Play]]) -> None:
        super().__init__(plays)
        self.w = w

    def play(self, argv: list[str], cwd: Path, stdout_path: Path) -> Any:
        outcome = super().play(argv, cwd, stdout_path)
        if self.launches[-1].phase == "review":
            answer = self.w.runs.cancel(CancelRun(run_id(self.w), REPO))
            assert isinstance(answer, ControlRequested), answer
        return outcome


def canceled_during_review(w: Wired) -> None:
    """The review answers a blocker, and a cancel is asked while it runs."""
    w.fakes.launcher.agent = CancelsDuringReview(w, REVIEW_BLOCKED)


def board_lock() -> Path:
    [lock] = DATA.rglob("*.board.lock")
    return lock


def board_lock_refused(w: Wired) -> None:
    """The board's lock file replaced by a folder, so every take of the board's write lock is refused."""
    with w.app.ports.runs.board.write_lock(REPO):
        pass
    lock = board_lock()
    lock.unlink()
    lock.mkdir()


def lock_refusal() -> str:
    return f"[Errno 21] Is a directory: '{board_lock()}'"


def best_effort(phase: str) -> str:
    return f"best-effort phase '{phase}' failed: BoardLockError: {lock_refusal()}"


def not_posted(w: Wired, event: str) -> str:
    card = w.ids[SUBTASK]
    return (
        f"board comment {run_id(w)}/{card}/{event} on card {card} not posted (attempt 1 of 3), will retry:"
        f" {lock_refusal()}"
    )


def payload(
    w: Wired, status: str, *, failed_phase: str | None = None, detail: str | None = None, warnings: Sequence[str] = (),
) -> dict[str, Any]:
    return {
        "run_id": run_id(w),
        "card_id": w.ids[SUBTASK],
        "story_id": w.ids[STORY],
        "branch": branch_of(w),
        "base_branch": "main",
        "worktree": str(worktree_of(w)),
        "status": status,
        "failed_phase": failed_phase,
        "detail": detail,
        "skipped": [],
        "warnings": list(warnings),
    }


def done_comment(w: Wired) -> str:
    """The done comment of a passing walk with the suite `true`, read off the walk's real documents and commits."""
    branch = branch_of(w)
    slug = branch.removeprefix(f"{PREFIX}/task-")
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", branch).strip()
    return "\n".join([
        f"unlit · done · run {run_id(w)}",
        f"branch: {branch}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{slug}.md",
        f"plan: docs/superpowers/plans/{slug}.md",
        "verified: `true`",
        "review findings fixed: 0",
        f"unlit-key: {run_id(w)}/{w.ids[SUBTASK]}/done",
    ])


def escalation_comment(w: Wired, phase: str, detail: str, reason: str | None) -> str:
    return compose_escalated(
        run_id=run_id(w), card_id=w.ids[SUBTASK], token=TOKEN, failed_phase=phase, detail=detail, reason=reason,
    ).body


def relaunch(w: Wired, flow: str | None = None) -> str:
    command = f"unlit run --card {w.ids[SUBTASK]} --branch-prefix {PREFIX} --base-branch main"
    return command if flow is None else f"{command} --workflow {flow}"


def cancel_comment(w: Wired, before_phase: str, flow: str | None = None) -> str:
    return compose_canceled(
        run_id=run_id(w), card_id=w.ids[SUBTASK], before_phase=before_phase, branch=branch_of(w),
        relaunch=relaunch(w, flow),
    ).body


Expected = tuple[dict[str, Any], tuple[str, ...], list[str]]


def ends_done(w: Wired, answer: dict[str, Any]) -> Expected:
    return payload(w, "done"), ("done", "done", "done"), [done_comment(w)]


def ends_escalated(w: Wired, answer: dict[str, Any]) -> Expected:
    return (
        payload(w, "escalated", failed_phase="review", detail=REVIEW_DETAIL),
        ("escalated", "escalated", "escalated"),
        [escalation_comment(w, "review", REVIEW_DETAIL, "b1")],
    )


def ends_canceled(w: Wired, answer: dict[str, Any]) -> Expected:
    before = parked_before(answer)
    return (
        payload(w, "canceled", detail=f"stopped before {before}"),
        ("canceled", "stopped", "stopped"),
        [cancel_comment(w, before)],
    )


def ends_paused(w: Wired, answer: dict[str, Any]) -> Expected:
    return payload(w, "stopped", detail=f"stopped before {parked_before(answer)}"), ("stopped", "stopped", "stopped"), []


def ends_canceled_at_an_escalation(w: Wired, answer: dict[str, Any]) -> Expected:
    return (
        payload(w, "canceled", failed_phase="review", detail=REVIEW_DETAIL),
        ("canceled", "escalated", "escalated"),
        [escalation_comment(w, "review", REVIEW_DETAIL, "b1")],
    )


def ends_done_unposted(w: Wired, answer: dict[str, Any]) -> Expected:
    warnings = [best_effort("mark_in_progress"), best_effort("mark_done"), not_posted(w, "done")]
    return payload(w, "done", warnings=warnings), ("done", "done", "done"), []


@pytest.mark.parametrize("plays, setup, control, expect", [
    pytest.param(None, nothing, None, ends_done, id="done"),
    pytest.param(REVIEW_BLOCKED, nothing, None, ends_escalated, id="escalated"),
    pytest.param(None, nothing, "cancel", ends_canceled, id="canceled"),
    pytest.param(None, nothing, "pause", ends_paused, id="paused"),
    pytest.param(None, canceled_during_review, None, ends_canceled_at_an_escalation, id="cancel-meets-escalation"),
    pytest.param(None, board_lock_refused, None, ends_done_unposted, id="board-refuses-comment"),
])
def test_a_card_run_ends(plays, setup, control, expect):
    w = a_board(plays)
    setup(w)

    answer = run_card(w) if control is None else controlled(w, control)

    expected_payload, expected_rows, expected_posts = expect(w, answer)
    assert (list(answer.items()), rows(w), w.posts()[SUBTASK]) == (
        list(expected_payload.items()), expected_rows, expected_posts,
    )


def test_a_done_run_is_held_recorded_driven_and_released_in_order():
    w = a_board()

    run_card(w)

    seen = kinds(w)
    walked = seen[len(STARTED_EVENTS):-len(OUTCOME_EVENTS)]
    assert (
        {run for run, _kind in events(w)}, seen[:len(STARTED_EVENTS)], "phase_upsert" in walked,
        set(walked) <= {"phase_upsert", "attempt_upsert", "subtask_upsert"}, seen[-len(OUTCOME_EVENTS):],
        released(w), w.posts()[SUBTASK],
    ) == ({run_id(w)}, STARTED_EVENTS, True, True, OUTCOME_EVENTS, True, [done_comment(w)])


def test_the_drive_gets_the_card_the_started_row_and_the_stop_the_controls_reached():
    w = a_board()

    answer = controlled(w, "pause", commands=[], allow_no_verification=True)

    run = w.run(run_id(w))
    assert run is not None
    story = run.stories[0]
    subtask = story.subtasks[0]
    walked = [phase.name for phase in subtask.phases]
    assert (
        answer["status"], walked == ([] if parked_before(answer) == "worktree" else ["worktree"]),
        story.card_id, subtask.card_id, subtask.branch, subtask.worktree_path, w.agent.launches,
    ) == ("stopped", True, w.ids[STORY], w.ids[SUBTASK], branch_of(w), worktree_of(w), [])


def timeouts(w: Wired) -> dict[str, float]:
    """Each agent phase the walk launched, with the timeout its launch was given."""
    return {launch.phase: call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)}


def every_phase(seconds: float, **per_phase: float) -> dict[str, float]:
    return {phase: per_phase.get(phase, seconds) for phase in TASK_PHASES}


CHECKED = ["uv", "run", "pytest", "-q"]
DONE = ("done", None)
CHECKED_BLANK = ("escalated", "check")
"""The checker's command answers an empty stdout, which the real `check` step refuses: it ran, under the run's checker."""


@pytest.mark.parametrize("overrides, config, launched, ran, ended", [
    pytest.param({"launcher": "direct", "isolation_warning": FALLBACK_WARNING},
                 RunConfig(max_limit_wait_hours=0.0, verify=["true"], launcher="direct", isolation_warning=FALLBACK_WARNING),
                 every_phase(1800.0), [["true"]], DONE, id="launcher-and-warning"),
    pytest.param({}, RunConfig(max_limit_wait_hours=0.0, verify=["true"]), every_phase(1800.0), [["true"]], DONE, id="no-timeout"),
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}},
                 RunConfig(max_limit_wait_hours=0.0, verify=["true"], harness_timeout=600.0, harness_timeouts={"review": 900.0}),
                 every_phase(600.0, review=900.0), [["true"]], DONE, id="default-and-per-phase"),
    pytest.param({"harness_timeouts": {"implement": 1200.0}},
                 RunConfig(max_limit_wait_hours=0.0, verify=["true"], harness_timeouts={"implement": 1200.0}),
                 every_phase(1800.0, implement=1200.0), [["true"]], DONE, id="per-phase-alone"),
    pytest.param({"max_limit_wait_hours": 6.0}, RunConfig(verify=["true"], max_limit_wait_hours=6.0),
                 every_phase(1800.0), [["true"]], DONE, id="max-limit-wait"),
    pytest.param({"checks": CHECK}, RunConfig(max_limit_wait_hours=0.0, verify=["true"], check=CHECK), every_phase(1800.0),
                 [CHECKED], CHECKED_BLANK, id="checker"),
    pytest.param({"task_edits": EDITS}, RunConfig(max_limit_wait_hours=0.0, verify=["true"], task_edits=EDITS),
                 {phase: 1800.0 for phase in TASK_PHASES if phase != "validate_plan"}, [["true"]], DONE,
                 id="task-edits"),
])
def test_the_driver_is_built_once_from_the_recorded_started_run(overrides, config, launched, ran, ended):
    w = a_board(passing=[CHECKED])

    answer = run_card(w, **overrides)

    run = w.run(run_id(w))
    assert run is not None
    assert (
        (answer["status"], answer["failed_phase"]), run.config, run.started_at, timeouts(w),
        [call[0] for call in w.fakes.commands.calls],
    ) == (ended, config, NOW, launched, ran)


def a_live_lease_on_the_run(w: Wired) -> Callable[[], object]:
    with w.app.ports.runs.records.hold(OTHER_RUN, ()):
        pass
    a_lease_row(w, LeaseHolder(run_id=run_id(w), pid=PID, host="box", heartbeat_at=BEAT))
    return lambda: run_card(w)


def a_claim_taken_after_the_preflight(w: Wired) -> Callable[[], object]:
    pre = preflight(w)
    service = w.card_runs()
    claimed(w)
    w.fakes.clock.advance(12.9)

    def enter() -> None:
        with service.recorded(pre):
            pass

    return enter


@pytest.mark.parametrize("arrange, error, cause, message, holder", [
    pytest.param(
        a_live_lease_on_the_run, RunIsLiveError, LeaseHeldError,
        lambda w: f"run {run_id(w)} is still running in pid {PID} on box (heartbeat 12s ago); wait for it to exit, or"
                  f" `unlit status {run_id(w)}`",
        lambda w: LeaseHolder(run_id=run_id(w), pid=PID, host="box", heartbeat_at=BEAT),
        id="lease-held",
    ),
    pytest.param(
        a_claim_taken_after_the_preflight, ClaimedError, ClaimHeldError,
        lambda w: f"card {w.ids[SUBTASK]} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat"
                  f" 12s ago); wait for it, or `unlit pause {OTHER_RUN}`",
        lambda w: ClaimHolder(
            key=card_claim(w.ids[SUBTASK]), run_id=OTHER_RUN, pid=os.getpid(), host=HERE, heartbeat_at=NOW,
        ),
        id="claim-taken-after-preflight",
    ),
])
def test_a_refused_hold_is_translated_with_nothing_written(arrange, error, cause, message, holder):
    w = a_board(alive={PID: True})
    act = arrange(w)
    before, posts = events(w), w.posts()

    with pytest.raises(error) as raised:
        act()

    assert (
        str(raised.value), type(raised.value.__cause__), raised.value.__cause__.holder,
        events(w)[len(before):], w.posts() == posts, w.run(run_id(w)), w.agent.launches,
    ) == (message(w), cause, holder(w), [(run_id(w), "claim_conflict")], True, None, [])


@pytest.mark.parametrize("commands, overrides, raised, message", [
    pytest.param((), {"task_edits": UNRESOLVED}, SubtaskWalkError, FLOW_REFUSED, id="runtime-error"),
    pytest.param(((["true"], KeyboardInterrupt()),), {}, KeyboardInterrupt, "", id="keyboard-interrupt"),
])
def test_a_drive_that_raises_releases_the_hold_and_writes_no_outcome(commands, overrides, raised, message):
    w = a_board(commands=commands)

    with pytest.raises(raised) as caught:
        run_card(w, **overrides)

    assert (str(caught.value), rows(w)[:2], released(w), w.posts()[SUBTASK]) == (
        message, ("started", "started"), True, [],
    )


@pytest.mark.parametrize("raised", [
    pytest.param(LeaseHeldError(LeaseHolder(run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=BEAT)),
                 id="a-held-lease-from-the-drive"),
    pytest.param(ClaimHeldError(ClaimHolder(key="card:x", run_id=OTHER_RUN, pid=PID, host="box", heartbeat_at=BEAT)),
                 id="a-held-claim-from-the-drive"),
])
def test_an_error_inside_the_hold_is_never_translated(raised):
    w = a_board()
    pre = preflight(w)

    with pytest.raises(type(raised)) as caught:
        with w.card_runs().recorded(pre):
            raise raised

    assert (caught.value, type(caught.value), caught.value.__cause__, released(w), rows(w)) == (
        raised, type(raised), None, True, ("started", "started", "started"),
    )


def test_commands_given_as_a_list_reach_the_driver_as_a_tuple_and_the_run_row_as_a_list():
    w = a_board(passing=[["pytest"], ["ruff", "check"]])

    answer = run_card(w, commands=["pytest", "ruff check"])

    run = w.run(run_id(w))
    assert run is not None
    explore = w.agent.launches[0].brief.read_text(encoding="utf-8")
    assert (
        answer["status"], [call[0] for call in w.fakes.commands.calls], run.config.verify,
        '## verification\n[\n  "pytest",\n  "ruff check"\n]' in explore,
    ) == ("done", [["pytest"], ["ruff", "check"]], ["pytest", "ruff check"], True)


def test_the_warnings_are_a_new_list_the_drive_s_first():
    w = a_board()
    board_lock_refused(w)

    answer = run_card(w)

    assert (answer["warnings"], type(answer["warnings"])) == (
        [best_effort("mark_in_progress"), best_effort("mark_done"), not_posted(w, "done")], list,
    )


def test_a_preflight_refusal_holds_nothing():
    w = a_board()

    with pytest.raises(ParentlessCardError):
        run_card(w, MILESTONE)

    assert (events(w), w.agent.launches, w.posts()) == ([], [], {MILESTONE: [], STORY: [], SUBTASK: []})


def test_recorded_holds_then_records_started_and_yields_the_token():
    w = a_board()
    pre = preflight(w)

    with w.card_runs().recorded(pre) as token:
        inside = kinds(w)
        leased = lease_token(w)
        run = w.run(run_id(w))

    assert run is not None
    story = run.stories[0]
    subtask = story.subtasks[0]
    assert (
        token, leased, inside, kinds(w)[len(inside):], released(w), w.agent.launches,
        (run.status, run.started_at, run.config, run.branch_prefix, run.base_branch, run.repo_dir),
        (story.card_id, story.status, story.tip_branch),
        (subtask.card_id, subtask.branch, subtask.base_branch, subtask.status, subtask.worktree_path),
    ) == (
        TOKEN, TOKEN, STARTED_EVENTS, [], True, [],
        ("started", NOW, RunConfig(max_limit_wait_hours=0.0, verify=["true"]), PREFIX, "main", REPO),
        (w.ids[STORY], "started", branch_of(w)),
        (w.ids[SUBTASK], branch_of(w), "main", "started", worktree_of(w)),
    )


def outcome(w: Wired) -> tuple[list[str], tuple[str, str, str], list[str]]:
    return kinds(w), rows(w), w.posts()[SUBTASK]


def test_engine_inside_recorded_answers_what_run_answers():
    through_run = a_board()
    answer = run_card(through_run, commands=[], allow_no_verification=True)
    seen = outcome(through_run)
    fresh_sandbox()
    split = a_board()
    service = split.card_runs()
    pre = preflight(split, commands=[], allow_no_verification=True)

    with service.recorded(pre) as token:
        payload_ = service.engine(pre, token, commands=[], allow_no_verification=True)

    assert (answer["status"], payload_, outcome(split)) == ("done", answer, seen)


@pytest.mark.parametrize("task_edits, flow", [
    pytest.param(FAST, "fast", id="a-named-flow"),
    pytest.param(EDITS, None, id="the-flow-task"),
    pytest.param(None, None, id="no-flow"),
])
def test_a_canceled_card_run_relaunches_its_own_flow(task_edits, flow):
    w = a_board()

    answer = controlled(w, "cancel", task_edits=task_edits)

    assert w.posts()[SUBTASK] == [cancel_comment(w, parked_before(answer), flow)]


NOTE = "notes/e2.md"
NOTE_TEXT = "The findings of this card.\n"
NOTE_CARD = f"The findings go to a note, not to code.\nOutput: note {NOTE}\n"
ZERO_COMMITS = Answers({"commit_count": 0, "tagged_count": 0, "porcelain": ""})
NOTE_WARNING = f"phase 'review' gate 'review_gate' warned: note card: no commit, note at {NOTE}"
NOTE_MISSING = (
    "phase 'review' gate 'review_gate' failed: blocked=implement,"
    f" detail=the card declares a note at {NOTE}, but it is missing or empty"
)


def no_commits(w: Wired) -> str:
    return (
        "phase 'review' gate 'review_gate' failed: blocked=implement,"
        f" detail=branch {branch_of(w)} has no commits on top of main — implementation produced nothing to ship."
    )


def described(w: Wired, text: str) -> None:
    """The subtask's description set to `text` through the real command line, as a person sets it."""
    with contextlib.chdir(w.repository):
        result = CliRunner().invoke(w.app.cli, ["update", w.ids[SUBTASK], "--description", text], obj=w.app)
    assert result.exit_code == 0, result.output


def wrote_the_note(w: Wired) -> None:
    """In the card's worktree: `notes/` ignored by `.gitignore`, and the note written there."""
    worktree = worktree_of(w)
    with (worktree / ".gitignore").open("a", encoding="utf-8") as ignore:
        ignore.write("notes/\n")
    (worktree / "notes").mkdir()
    (worktree / NOTE).write_text(NOTE_TEXT, encoding="utf-8")


def a_note_card(*, declared: bool = True, writes: bool = True) -> Wired:
    """The board of `a_board`; with `declared` the subtask declares `NOTE`; with `writes` its `implement` writes the
    ignored note before committing; its `review` answers zero commits and a clean tree."""
    w = a_board()
    if declared:
        described(w, NOTE_CARD)
    if writes:
        w.agent.plays["implement"] = [Acts(lambda: wrote_the_note(w))]
    w.agent.plays["review"] = [ZERO_COMMITS]
    return w


def note_done_comment(w: Wired) -> str:
    lines = done_comment(w).split("\n")
    lines[lines.index("commits: 2")] = f"commits: 0\nnote: {worktree_of(w) / NOTE}"
    return "\n".join(lines)


def ends_done_with_the_note_warning(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "done", warnings=[NOTE_WARNING]), ("done", "done", "done")


def ends_escalated_without_the_note(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "escalated", failed_phase="review", detail=NOTE_MISSING), ("escalated", "escalated", "escalated")


def ends_escalated_with_no_commits(w: Wired) -> tuple[dict[str, Any], tuple[str, ...]]:
    return payload(w, "escalated", failed_phase="review", detail=no_commits(w)), ("escalated", "escalated", "escalated")


@pytest.mark.parametrize("declared, writes, expect", [
    pytest.param(True, True, ends_done_with_the_note_warning,
                 id="a_note_card_with_its_note_and_no_commit_ends_done_with_a_warning"),
    pytest.param(True, False, ends_escalated_without_the_note, id="a_note_card_without_its_note_escalates_at_review"),
    pytest.param(False, False, ends_escalated_with_no_commits, id="a_plain_card_with_no_commit_still_escalates_at_review"),
])
def test_a_card_run_judges_the_declared_note(declared, writes, expect):
    w = a_note_card(declared=declared, writes=writes)

    answer = run_card(w)

    expected_payload, expected_rows = expect(w)
    assert (list(answer.items()), rows(w)) == (list(expected_payload.items()), expected_rows)


def tracked_note(path: str) -> str:
    return (
        "phase 'review' gate 'review_gate' failed: blocked=implement,"
        f" detail=the card declares a note at {path}, but git tracks it: a note must be the card's own output"
    )


@pytest.mark.parametrize("declared, detail", [
    pytest.param(".gitignore", lambda w: tracked_note(".gitignore"), id="a_file_git_tracks_is_no_note"),
    pytest.param(".git", no_commits, id="the_git_file_of_a_linked_worktree_is_no_note"),
])
def test_a_note_card_cannot_name_a_file_it_did_not_produce(declared, detail):
    w = a_note_card(writes=False)
    described(w, f"The findings go to a note.\nOutput: note {declared}\n")

    answer = run_card(w)

    assert (list(answer.items()), rows(w)) == (
        list(payload(w, "escalated", failed_phase="review", detail=detail(w)).items()),
        ("escalated", "escalated", "escalated"),
    )


def test_the_done_comment_of_a_note_card_names_the_note():
    w = a_note_card()

    run_card(w)

    assert w.posts()[SUBTASK] == [note_done_comment(w)]


def test_an_ignored_note_is_still_in_the_worktree_after_the_card_is_done():
    w = a_note_card()

    run_card(w)

    worktree = worktree_of(w)
    assert (
        (worktree / NOTE).read_text(encoding="utf-8"),
        "!! notes/" in git(worktree, "status", "--porcelain", "--ignored").splitlines(),
    ) == (NOTE_TEXT, True)
