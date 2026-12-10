import contextlib
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from datetime import timedelta
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import DATA, HERE, NOW, REPO, fresh_sandbox
from tests.fakes.fake_command_runner import a_result
from tests.fakes.scripted_agent import Garbles, Play
from tests.modules.runs.application.wired import (
    TASK_PHASES,
    CardSeed,
    RunSeed,
    Wired,
    a_lease_row,
    a_repository,
    events,
    git,
    wired,
)
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, a_phase_run, a_story_run, a_subtask_run, an_attempt
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.comments import compose_canceled, compose_escalated
from unlit.modules.runs.application.logic.continuable_checkpoint import pending_phase
from unlit.modules.runs.application.logic.resumed_run import resumed_run
from unlit.modules.runs.application.services.card_run_service import DriverFactory
from unlit.modules.runs.contract import CancelRun, ControlRequested, PauseRun
from unlit.modules.runs.domain.claims import ClaimHolder, LeaseHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CheckpointMismatchError,
    ClaimedError,
    ClaimHeldError,
    InvalidWorkflowError,
    LeaseHeldError,
    NotResumableError,
    RunIsLiveError,
    SubtaskWalkError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, SubtaskRun
from unlit.modules.runs.domain.resume import RunCheckpoint

PREFIX = "t"
RUN_ID = "20260101T000000Z-00000000"
"""The id a run of `C` mints at `NOW`."""
M, S, C = (str(UUID(int=n)) for n in (2, 3, 4))
"""The ids the board gives `CARDS`, in order, under the default id source."""
OTHER, MISSING = str(UUID(int=998)), str(UUID(int=999))
"""Two card ids the board does not hold."""
STEM = "c-00000000"
BRANCH = f"{PREFIX}/task-{STEM}"
WORKTREE = REPO / ".claude/worktrees" / BRANCH
OTHER_RUN = "20251231T235900Z-0000beef"
BEAT = NOW - timedelta(seconds=5)
LIVE_PID, DEAD_PID = 41, 7
ALIVE = {LIVE_PID: True, DEAD_PID: False}
DEAD = LeaseHolder(run_id=RUN_ID, pid=DEAD_PID, host=HERE, heartbeat_at=NOW - timedelta(minutes=10))
LIVE = LeaseHolder(run_id=RUN_ID, pid=LIVE_PID, host=HERE, heartbeat_at=BEAT)
CLAIMED = ClaimHolder(key=card_claim(C), run_id=OTHER_RUN, pid=LIVE_PID, host=HERE, heartbeat_at=BEAT)
CLAIMED_TEXT = (
    f"card {C} is being driven by run {OTHER_RUN} (pid {LIVE_PID} on {HERE}, heartbeat 5s ago); wait for it, or"
    f" `unlit pause {OTHER_RUN}`"
)
LIVE_TEXT = (
    f"run {RUN_ID} is still running in pid {LIVE_PID} on {HERE} (heartbeat 5s ago); wait for it to exit, or"
    f" `unlit status {RUN_ID}`"
)
FRESH = "start a fresh run with `unlit run --card`"
RELAUNCH = f"unlit run --card {C} --branch-prefix {PREFIX} --base-branch main"
SUITE = "uv run pytest"
PASSED = a_result()
FAILED = a_result("1 failed", 1)
SUITE_FAILED = (
    "phase 'verify' gate 'verification_passed_gate' failed: blocked=verification, detail=verification failed:"
    f" {SUITE} — exit 1 — 1 failed"
)
"""The detail of a walk that escalates at `verify` because the suite answered `FAILED`."""
CHECKED = RunConfig(check=CheckConfig(commands=["checker"], max_fixes=3))
CLEAN_CHECK = a_result('{"findings": []}')
EDITS: dict[str, object] = {"remove": ["validate_plan"]}
FAST: dict[str, object] = {"name": "fast", "remove": ["validate_plan"]}
UNRESOLVED: dict[str, object] = {"remove": ["no_such_phase"]}
NO_STEP = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
FIRST_STOPS = ("explore", "mark_in_progress", "spec")
"""Where a stop asked as a resume at `explore` starts parks the walk."""
ORPHANED = a_phase_run("plan", "started", [an_attempt(1, "started")])
CARDS = [CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")]
HELD = ["lease_acquired"]
STARTED = ["run_upsert", "story_upsert", "subtask_upsert"]


def digest_of(w: Wired, config: RunConfig | None = None) -> str:
    """The digest the real `task` workflow has for a run of `config`."""
    cap = None if config is None or config.check is None else config.check.max_fixes
    edits = None if config is None else config.task_edits
    return w.app.ports.runs.steps.workflow_digests(cap, edits)["task"]


def stored(w: Wired) -> Run:
    run = w.run(RUN_ID)
    assert run is not None
    return run


def statuses(w: Wired) -> tuple[str, str, str]:
    """The stored run's, story's and subtask's statuses."""
    run = stored(w)
    [story] = run.stories
    [subtask] = story.subtasks
    return run.status, story.status, subtask.status


def rewritten(w: Wired, status: str, **config: Any) -> None:
    """The stored run and its subtask recorded `status`, its config updated with `config`."""
    run = stored(w)
    [story] = run.stories
    [subtask] = story.subtasks
    records = w.app.ports.runs.records
    with records.hold(RUN_ID, ()):
        records.record_run(run.model_copy(update={
            "status": status, "config": run.config.model_copy(update=config),
        }))
        records.record_subtask(S, subtask.model_copy(update={"status": status}))


def a_leftover(w: Wired) -> None:
    """The comment `k1` of an earlier life of the run, queued on `C` and never posted."""
    with w.app.ports.runs.records.hold(RUN_ID, ()):
        w.app.ports.runs.outbox.enqueue_comment(run_id=RUN_ID, card_id=C, key="k1", body="leftover", now=NOW)


def updated(w: Wired, status: str) -> None:
    """`C` set to `status` on the board, as a person does."""
    with contextlib.chdir(REPO):
        result = CliRunner().invoke(w.app.cli, ["update", C, "--status", status], obj=w.app)
    assert result.exit_code == 0, result.output


def pending(w: Wired) -> list[str]:
    return [comment.key for comment in w.app.ports.runs.outbox.pending_comments(RUN_ID, None)]


def a_walked(
    status: str,
    *,
    suite: Any = PASSED,
    plays: Mapping[str, Sequence[Play]] | None = None,
    commands: Sequence[str] = (SUITE,),
    repository: Any = None,
    ended: type[BaseException] | None = None,
    before: Callable[[Wired], None] = lambda w: None,
    **given: Any,
) -> Wired:
    """`C` driven by a real card run of `commands` and `given` whose suite answers `suite` and whose agent plays
    `plays`, which raises `ended` when that is given; the run and its subtask then recorded `status`, and nothing
    launched or run so far. The agent's next plays all pass."""
    w = wired(
        cards=CARDS, plays=plays, commands=[(["pytest"], suite), (["checker"], CLEAN_CHECK)],
        directories=[str(WORKTREE)], alive=ALIVE, repository=repository,
    )
    w.app.ports.runs.records.locate(REPO)
    before(w)
    run = {"root": REPO, "branch_prefix": PREFIX, "base_branch": "main", "commands": list(commands), **given}
    if ended is None:
        w.card_runs().run(C, **run)
    else:
        with pytest.raises(ended):
            w.card_runs().run(C, **run)
    rewritten(w, status)
    w.agent.plays = {}
    w.agent.launches.clear()
    w.fakes.launcher.calls.clear()
    w.fakes.commands.calls.clear()
    return w


def killed_at_verify(status: str = "stopped", suite: Any = PASSED, **given: Any) -> Wired:
    """A card run killed while its suite ran: the newest checkpoint is the `verify` turn, with no attempt left open."""
    return a_walked(status, suite=[KeyboardInterrupt(), suite], ended=KeyboardInterrupt, **given)


def failing_at_verify() -> Wired:
    """`killed_at_verify`, its suite failing from now on."""
    return killed_at_verify(suite=FAILED)


def killed_at_explore(status: str = "stopped", **given: Any) -> Wired:
    """A card run killed while its first agent ran: the newest checkpoint is the `explore` turn, its attempt open."""
    return a_walked(
        status, ended=KeyboardInterrupt, before=lambda w: w.fakes.launcher.answers.append(KeyboardInterrupt()), **given,
    )


def escalated_at_review(status: str = "escalated", **given: Any) -> Wired:
    """A card run whose review never answered JSON: a `review` turn, then the checkpoint of the escalation, no turn."""
    return a_walked(status, plays={"review": [Garbles("not json")]}, **given)


def turned(phase: str | None, reason: str = "turn", seq: int = 3, digest: str = "task-digest", suite: Any = None) -> RunCheckpoint:
    """A checkpoint of `C` for a resume that is refused before it walks: `phase` is its turn in flight, and `suite`,
    when given, the subtask's context it keeps."""
    saved = a_checkpoint(C, seq, reason, phase=phase, digest=digest, run_id=RUN_ID)
    if suite is None:
        return saved
    return replace(saved, agent={**saved.agent, "context_pool": {"items": [{"id": "subtask", "content": suite}]}})


THE_REVIEW_ESCALATED = (
    lambda digest: turned("review", seq=4, digest=digest), lambda digest: turned(None, "escalated", 5, digest),
)
"""A `review` turn, then the checkpoint of the escalation that ended the walk, with no turn."""
NO_GATE = {"commands": [], "allow_no_verification": False}
THE_UNGATED_REVIEW_ESCALATED = (
    lambda digest: turned("review", seq=4, digest=digest, suite=NO_GATE),
    lambda digest: turned(None, "escalated", 5, digest),
)
"""`THE_REVIEW_ESCALATED` of a walk that keeps neither a suite nor the opt-out."""


def a_task_run(
    subtasks: Sequence[SubtaskRun] | None = None, *, status: str = "stopped", config: RunConfig | None = None,
    story: str = S,
) -> Run:
    rows = [a_row(status)] if subtasks is None else list(subtasks)
    return a_milestone_run(RUN_ID, status=status, workflow="task").model_copy(update={
        "repo_dir": REPO, "branch_prefix": PREFIX, "started_at": NOW, "config": config or RunConfig(),
        "stories": [a_story_run(story, rows)],
    })


def a_row(status: str = "stopped", card: str = C, **fields: Any) -> SubtaskRun:
    return a_subtask_run(card, status).model_copy(update={"branch": f"{PREFIX}/task-{card}", **fields})


def a_recorded(
    run: Run, checkpoints: Sequence[Callable[[str], RunCheckpoint]] = (), status: str | None = None,
) -> Wired:
    """`run` in the store and nothing walked, `C` on the board at `status`, with each of `checkpoints` made from the
    digest of `run`'s workflow."""
    digest = ""
    if checkpoints:
        digest = digest_of(wired(), run.config)
        fresh_sandbox()
    w = wired(
        cards=[*CARDS[:2], replace(CARDS[2], status=status)], recorded=[RunSeed(run)], alive=ALIVE,
        checkpoints=[make(digest) for make in checkpoints],
    )
    w.app.ports.runs.records.locate(REPO)
    return w


def resume(
    w: Wired, run: Run | None = None, commands: Sequence[str] = (), drivers: DriverFactory | None = None,
) -> dict[str, Any]:
    return w.task_resumes(drivers).resume(stored(w) if run is None else run, root=REPO, commands=commands)


def asking(w: Wired, command: str) -> DriverFactory:
    """The real drivers, made once `command` (`pause` or `cancel`) was asked of the held run through the real
    controller: the resumed walk is stopped as it starts."""

    def drivers(run: Run) -> Any:
        answer = w.runs.cancel(CancelRun(RUN_ID, REPO)) if command == "cancel" else w.runs.pause(PauseRun(RUN_ID, REPO))
        assert isinstance(answer, ControlRequested), answer
        return w.drivers(run)

    return drivers


def parked_before(payload: Mapping[str, Any]) -> str:
    """The phase the stopped walk parked before, checked to be one of `FIRST_STOPS`."""
    phase = payload["detail"].removeprefix("stopped before ")
    assert phase in FIRST_STOPS, payload["detail"]
    return phase


def lease_token(w: Wired) -> str:
    with w.app.run_store.connect() as connection:
        return connection.execute("SELECT token FROM run_leases WHERE run_id = ?", (RUN_ID,)).fetchone()["token"]


def a_claim_row(w: Wired, holder: ClaimHolder) -> None:
    """The live lease of `holder`'s run and its claim of `holder.key`, written straight into the store."""
    a_lease_row(w, LeaseHolder(
        run_id=holder.run_id, pid=holder.pid, host=holder.host, heartbeat_at=holder.heartbeat_at,
    ))
    with w.app.run_store.connect() as connection:
        connection.execute(
            "INSERT INTO run_claims (project_id, key, run_id, token, claimed_at)"
            " SELECT project_id, ?, run_id, token, acquired_at FROM run_leases WHERE run_id = ?",
            (holder.key, holder.run_id),
        )
        connection.commit()


def released(w: Wired) -> bool:
    """Whether the run's lease and the card's claim are free: a new hold of both is taken."""
    try:
        with w.app.ports.runs.records.hold(RUN_ID, (card_claim(C),)):
            return True
    except (LeaseHeldError, ClaimHeldError):
        return False


def kinds(w: Wired, after: int = 0) -> list[str]:
    """The kinds of the store's events from the `after`th on, each one `RUN_ID`'s."""
    found = events(w)[after:]
    assert {run for run, _kind in found} <= {RUN_ID}, found
    return [kind for _run, kind in found]


def launched(w: Wired) -> list[str]:
    return [launch.phase for launch in w.agent.launches]


def suites(w: Wired) -> list[str]:
    """The verification and checker commands run, in order."""
    return [" ".join(call[0]) for call in w.fakes.commands.calls]


def done_comment(resumed_at: str) -> str:
    """The done comment of a card run resumed at `resumed_at`, read off the walk's real documents and commits."""
    plan_hash = git(REPO, "log", "-1", "--format=%(trailers:key=Plan-Hash,valueonly)", BRANCH).strip()
    return "\n".join([
        f"unlit · done · run {RUN_ID}",
        f"(resumed at {resumed_at})",
        f"branch: {BRANCH}",
        "commits: 2",
        f"Plan-Hash: {plan_hash}",
        f"spec: docs/superpowers/specs/{STEM}.md",
        f"plan: docs/superpowers/plans/{STEM}.md",
        f"verified: `{SUITE}`",
        "review findings fixed: 0",
        f"unlit-key: {RUN_ID}/{C}/done",
    ])


def cancel_comment(before_phase: str, relaunch: str = RELAUNCH) -> str:
    return compose_canceled(
        run_id=RUN_ID, card_id=C, before_phase=before_phase, branch=BRANCH, relaunch=relaunch,
    ).body


def refused(w: Wired, error: type[Exception], run: Run | None = None, commands: Sequence[str] = ()) -> Exception:
    """The `error` a resume of `run` (the stored one when none is given) raises."""
    with pytest.raises(error) as caught:
        resume(w, run, commands)
    return caught.value


def untouched(w: Wired, before: Run | None, after: int) -> tuple[bool, list[str], list[str], list[str], bool]:
    """What a refused resume left: whether the stored run is still `before`, the store's events from the `after`th on,
    the agent launches, `C`'s comments, and whether the run and the card are free."""
    return w.run(RUN_ID) == before, kinds(w, after), launched(w), w.posts()["C"], released(w)


def test_a_resume_holds_flushes_marks_records_and_drives_from_the_checkpoint():
    w = killed_at_explore()
    a_leftover(w)
    before = len(events(w))
    posted_at_the_drive: list[str] = []

    def drivers(run: Run) -> Any:
        posted_at_the_drive.extend(w.posts()["C"])
        return w.drivers(run)

    payload = resume(w, drivers=drivers)

    seen = kinds(w, before)
    opening = [*HELD, "attempt_upsert", *STARTED]
    walked = seen[len(opening):-len(STARTED)]
    assert (
        seen[:len(opening)], set(walked), seen[-len(STARTED):], launched(w), suites(w), payload["resumed_from"],
        posted_at_the_drive, w.posts()["C"], pending(w), released(w),
    ) == (
        opening, {"phase_upsert", "attempt_upsert", "subtask_upsert"}, STARTED, list(TASK_PHASES), [SUITE], "explore",
        ["leftover"], ["leftover", done_comment("explore")], [], True,
    )


def lost_its_branch(w: Wired) -> None:
    """The worktree and the branch of `C` removed, so a resume declines the checkpoint and walks from the first phase,
    under the suite and the opt-out it is handed and not the ones the checkpoint keeps."""
    git(REPO, "worktree", "remove", "--force", str(WORKTREE))
    git(REPO, "branch", "-D", BRANCH)


@pytest.mark.parametrize("given, commands, ran, verified", [
    pytest.param(killed_at_verify, (), [SUITE], [f"verified: `{SUITE}`"], id="recorded-suite"),
    pytest.param(killed_at_verify, ("make test",), [SUITE], [f"verified: `{SUITE}`"], id="passed-verify-differs"),
    pytest.param(lambda: killed_at_explore(commands=(), allow_no_verification=True), (), [], [], id="opted-out"),
])
def test_the_walk_gets_the_recorded_suite_and_the_run_s_opt_out(given, commands, ran, verified):
    w = given()
    lost_its_branch(w)

    payload = resume(w, commands=commands)

    config = stored(w).config
    said = [line for line in w.posts()["C"][-1].splitlines() if line.startswith("verified")]
    assert (
        payload["status"], payload["resumed_from"], suites(w), config.verify, config.allow_no_verification, said,
    ) == ("done", None, ran, ran, not ran, verified)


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


def not_posted(comment: str, attempt: int) -> str:
    return (
        f"board comment {comment} on card {C} not posted (attempt {attempt} of 3), will retry: [Errno 21] Is a"
        f" directory: '{board_lock()}'"
    )


def flush_failed() -> list[str]:
    return [not_posted("k1", 1)]


def drive_and_posting_failed() -> list[str]:
    return [
        f"best-effort phase 'mark_done' failed: BoardLockError: [Errno 21] Is a directory: '{board_lock()}'",
        not_posted("k1", 2), not_posted(f"{RUN_ID}/{C}/done", 1),
    ]


KEPT = f"verification: kept from checkpoint: ['{SUITE}']"


@pytest.mark.parametrize("locked, commands, warnings", [
    pytest.param(True, ("make test",), lambda: [*flush_failed(), KEPT, *drive_and_posting_failed()], id="all-three"),
    pytest.param(True, (), lambda: [*flush_failed(), *drive_and_posting_failed()], id="flush-fails"),
    pytest.param(False, (SUITE,), lambda: [], id="same-verify"),
    pytest.param(False, (), lambda: [], id="no-verify"),
])
def test_the_payload_s_warnings_are_the_flush_s_then_the_kept_suite_s_then_the_drive_s(locked, commands, warnings):
    w = killed_at_verify()
    a_leftover(w)
    if locked:
        board_lock_refused(w)

    payload = resume(w, commands=commands)

    assert (payload["warnings"], payload["status"], suites(w)) == (warnings(), "done", [SUITE])


def test_a_refused_resume_with_a_differing_verify_answers_no_payload():
    w = a_recorded(a_task_run(), [lambda digest: turned("implement", digest="old-digest", suite={"commands": [SUITE]})])
    before, seen = stored(w), len(events(w))

    refused(w, CheckpointMismatchError, commands=("make test",))

    assert untouched(w, before, seen) == (True, HELD, [], [], True)


def a_parked_run() -> Wired:
    """A card run killed at its first agent and paused as its resume started: the newest checkpoint is `parked`, its
    next turn the phase the pause stopped before."""
    w = killed_at_explore()
    payload = resume(w, drivers=asking(w, "pause"))
    checkpoint = w.app.ports.runs.records.run_checkpoint(RUN_ID, C)
    assert checkpoint is not None
    assert (payload["status"], checkpoint.reason, next_phase(w)) == ("stopped", "parked", parked_before(payload))
    return w


def next_phase(w: Wired) -> str | None:
    """The phase of the turn the card's newest checkpoint holds."""
    checkpoint = w.app.ports.runs.records.run_checkpoint(RUN_ID, C)
    assert checkpoint is not None
    return pending_phase(checkpoint.agent)


@pytest.mark.parametrize("given, control, ended, resumed_from", [
    pytest.param(killed_at_verify, None, ("done", "done", "done"), "verify", id="done"),
    pytest.param(failing_at_verify, None, ("escalated", "escalated", "escalated"), "verify", id="escalated"),
    pytest.param(killed_at_explore, "pause", ("stopped", "stopped", "stopped"), "explore", id="paused"),
    pytest.param(killed_at_explore, "cancel", ("canceled", "stopped", "stopped"), "explore", id="canceled"),
    pytest.param(a_parked_run, None, ("done", "done", "done"), None, id="parked-checkpoint-to-done"),
])
def test_the_run_ends_as_the_walk_and_the_stop_say(given, control, ended, resumed_from):
    w = given()
    phase = next_phase(w)
    drivers = None if control is None else asking(w, control)

    payload = resume(w, drivers=drivers)

    assert (statuses(w), payload["status"], payload["resumed_from"]) == (ended, ended[0], resumed_from or phase)


@pytest.mark.parametrize("checkpoints, error, message", [
    pytest.param(
        [], NotResumableError,
        lambda now: f"card {C} in run {RUN_ID!r} has no checkpoint to resume from: the run died before its first turn, or"
                    f" it predates checkpoints; {FRESH}",
        id="no-checkpoint",
    ),
    pytest.param(
        [lambda digest: turned(None, "done", digest=digest)], NotResumableError,
        lambda now: f"the newest checkpoint of card {C} in run {RUN_ID!r} is 'done', so there is no turn to continue --"
                    f" only the final status write was lost; {FRESH} if the card still needs work",
        id="done",
    ),
    pytest.param(
        [lambda digest: turned("implement", digest="old-digest")], CheckpointMismatchError,
        lambda now: f"workflow changed since checkpoint: checkpoint #3 of card {C} in run {RUN_ID!r} was saved under"
                    f" digest old-digest, but workflow 'task' now has digest {now}; {FRESH}",
        id="changed-digest",
    ),
    pytest.param(
        [lambda digest: turned(None, "escalated", digest=digest)], NotResumableError,
        lambda now: f"the newest checkpoint of card {C} in run {RUN_ID!r} is 'escalated' with no turn left to run: a"
                    f" phase escalated and ended the walk; {FRESH}",
        id="escalated-no-turn",
    ),
])
def test_a_refused_checkpoint_writes_nothing_under_the_released_hold(checkpoints, error, message):
    w = a_recorded(a_task_run([a_row(phases=[ORPHANED])]), checkpoints)
    a_leftover(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, error)

    assert (str(caught), untouched(w, before, seen), pending(w)) == (
        message(digest_of(w)), (True, HELD, [], [], True), ["k1"],
    )


def nothing(w: Wired) -> None:
    return None


NOTHING_IN_FLIGHT = f"run {RUN_ID!r} has no subtask recorded 'started' or 'stopped', so there is no work in flight to pick up"


@pytest.mark.parametrize("run, arrange, error, message", [
    pytest.param(
        a_task_run([a_row("done")]), nothing, NotResumableError,
        f"{NOTHING_IN_FLIGHT} (found: {C}=done); `unlit status {RUN_ID}` shows the run as it stands",
        id="nothing-in-flight-done",
    ),
    pytest.param(
        a_task_run([a_row("escalated")]), nothing, NotResumableError,
        f"{NOTHING_IN_FLIGHT} (found: {C}=escalated); `unlit status {RUN_ID}` shows the run as it stands; it has no"
        " verification suite, and a resume cannot add one to the walk it continues: start it again with"
        f" `{RELAUNCH} --verify <command>`",
        id="nothing-in-flight-escalated",
    ),
    pytest.param(
        a_task_run([a_row(), a_row("started", OTHER)]), nothing, NotResumableError,
        f"run {RUN_ID!r} has 2 subtasks recorded 'started' or 'stopped' ({C}, {OTHER}), and `resume` drives one subtask"
        f" the way `run --card` does; `unlit status {RUN_ID}` shows all of them",
        id="two-in-flight",
    ),
    pytest.param(a_task_run([a_row(card=MISSING)]), nothing, BoardError,
                 f"no card, issue, or document with id {MISSING}", id="card-gone"),
    pytest.param(a_task_run(story=MISSING), nothing, BoardError, f"no card, issue, or document with id {MISSING}",
                 id="parent-gone"),
    pytest.param(a_task_run(), lambda w: a_claim_row(w, CLAIMED), ClaimedError, CLAIMED_TEXT, id="claimed"),
])
def test_a_refusal_before_the_hold_holds_and_writes_nothing(run, arrange, error, message):
    w = a_recorded(run, [lambda digest: turned("implement", digest=digest)])
    arrange(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, error)

    assert (str(caught), w.run(RUN_ID) == before, kinds(w, seen), launched(w), w.posts()["C"]) == (
        message, True, [], [], [],
    )


def a_live_lease(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    a_lease_row(w, LIVE)


def a_claim_taken_at_the_hold(w: Wired, monkeypatch: pytest.MonkeyPatch) -> None:
    """The other run's claim lands once the resume has looked for one: as its hold asks for a lease token."""
    mint = w.fakes.ids.new

    def new() -> UUID:
        monkeypatch.undo()
        a_claim_row(w, CLAIMED)
        return mint()

    monkeypatch.setattr(w.fakes.ids, "new", new)


@pytest.mark.parametrize("arrange, error, cause, message", [
    pytest.param(a_live_lease, RunIsLiveError, LeaseHeldError, LIVE_TEXT, id="lease"),
    pytest.param(a_claim_taken_at_the_hold, ClaimedError, ClaimHeldError, CLAIMED_TEXT, id="claim"),
])
def test_a_live_holder_or_claim_met_on_entry_is_refused_with_nothing_written(arrange, error, cause, message, monkeypatch):
    w = a_recorded(a_task_run(), [lambda digest: turned("implement", digest=digest)])
    before, seen = stored(w), len(events(w))
    arrange(w, monkeypatch)

    caught = refused(w, error, before)

    assert (str(caught), type(caught.__cause__), w.run(RUN_ID) == before, kinds(w, seen), launched(w)) == (
        message, cause, True, ["claim_conflict"], [],
    )


def test_a_displaced_dead_holder_is_reported_under_took_over():
    w = killed_at_verify()
    a_lease_row(w, DEAD)

    payload = resume(w)

    assert (list(payload)[-1], payload["took_over"]) == (
        "took_over", {"pid": DEAD_PID, "host": HERE, "heartbeat_at": DEAD.heartbeat_at.isoformat()},
    )


def test_an_orphan_attempt_is_discarded_and_reported():
    w = killed_at_explore()
    [orphan] = stored(w).stories[0].subtasks[0].phases[-1].attempts
    before = len(events(w))

    payload = resume(w)

    explored = next(phase for phase in stored(w).stories[0].subtasks[0].phases if phase.name == "explore")
    assert (
        orphan.status, payload["discarded_attempts"], explored.attempts[0],
        [attempt.status for attempt in explored.attempts], kinds(w, before)[:3],
    ) == (
        "started", [{"phase": "explore", "n": 1}], orphan.model_copy(update={"status": "harness_error"}),
        ["harness_error", "ok"], [*HELD, "attempt_upsert", "run_upsert"],
    )


def overridden(run: Run) -> Run:
    return resumed_run(
        run, commands=(), allow_no_verification=False, launcher="direct", isolation_warning=None,
        harness_override=(120.0, {"plan": 300.0}),
    )


@pytest.mark.parametrize("config, change, timeouts, default, per_phase", [
    pytest.param({"harness_timeout": 600.0, "harness_timeouts": {"review": 900.0}}, lambda run: run,
                 (600.0, {"review": 900.0}), 600.0, {"review": 900.0}, id="recorded-timeouts"),
    pytest.param({}, lambda run: run, (None, {}), 1800.0, {}, id="no-timeout"),
    pytest.param({"harness_timeout": 600.0}, overridden, (120.0, {"plan": 300.0}), 120.0, {"plan": 300.0}, id="overridden"),
])
def test_the_driver_is_built_from_the_started_record(config, change, timeouts, default, per_phase):
    w = killed_at_explore()
    rewritten(w, "stopped", **config)
    built: list[tuple[Run, bool]] = []

    def drivers(run: Run) -> Any:
        built.append((run, run.model_copy(update={"stories": []}) == stored(w).model_copy(update={"stories": []})))
        return w.drivers(run)

    resume(w, change(stored(w)), drivers=drivers)

    [(run, as_stored)] = built
    given = {launch.phase: call[3] for launch, call in zip(w.agent.launches, w.fakes.launcher.calls, strict=True)}
    assert (run.status, as_stored, (run.config.harness_timeout, run.config.harness_timeouts), given) == (
        "started", True, timeouts, {phase: per_phase.get(phase, default) for phase in TASK_PHASES},
    )


def an_unreadable_conventions_file() -> Path:
    """A repository whose `CLAUDE.md` is not UTF-8, which every walk of the `task` workflow refuses at `explore`."""
    repository = a_repository()
    (repository / "CLAUDE.md").write_bytes(b"\xff")
    git(repository, "add", "--all")
    git(repository, "commit", "-q", "-m", "conventions")
    return repository


def test_a_drive_that_raises_releases_the_hold_and_leaves_the_started_rows():
    w = a_walked("stopped", ended=SubtaskWalkError, repository=an_unreadable_conventions_file())
    before = len(events(w))

    caught = refused(w, SubtaskWalkError)

    seen = kinds(w, before)
    assert (
        "CLAUDE.md exists but cannot be read" in str(caught), seen[:4], set(seen[4:]) <= {"phase_upsert"}, statuses(w),
        released(w), w.posts()["C"], launched(w),
    ) == (True, [*HELD, *STARTED], True, ("started", "started", "started"), True, [], [])


def escalation_comment(token: str) -> str:
    return compose_escalated(
        run_id=RUN_ID, card_id=C, token=token, failed_phase="verify", detail=SUITE_FAILED, reason=None,
    ).body


@pytest.mark.parametrize("given, control, comments", [
    pytest.param(killed_at_verify, None, lambda payload, token: [done_comment("verify")], id="done"),
    pytest.param(failing_at_verify, None, lambda payload, token: [escalation_comment(token)], id="escalated"),
    pytest.param(killed_at_explore, "cancel", lambda payload, token: [cancel_comment(parked_before(payload))],
                 id="canceled"),
    pytest.param(killed_at_explore, "pause", lambda payload, token: [], id="paused"),
])
def test_the_outcome_comment_is_posted_after_the_walk(given, control, comments):
    w = given()
    tokens: list[str] = []
    made = w.drivers if control is None else asking(w, control)

    def drivers(run: Run) -> Any:
        tokens.append(lease_token(w))
        return made(run)

    payload = resume(w, drivers=drivers)

    [token] = tokens
    assert (w.posts()["C"], pending(w)) == (comments(payload, token), [])


@pytest.mark.parametrize("status, message", [
    pytest.param("canceled", f"run {RUN_ID} was canceled; start new work with `unlit run --card`", id="reset"),
    pytest.param("done", f"run {RUN_ID} finished; start new work with `unlit run --card`", id="finished"),
])
def test_a_run_that_ended_before_the_hold_was_taken_is_refused_with_nothing_written(status, message):
    w = a_recorded(a_task_run(status=status), [lambda digest: turned("implement", digest=digest)])
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, a_task_run())

    assert (str(caught), untouched(w, before, seen)) == (message, (True, HELD, [], [], True))


@pytest.mark.parametrize("given, resumed_from, agents", [
    pytest.param(escalated_at_review, "review", ["review"], id="an escalation ended the walk"),
    pytest.param(lambda: killed_at_verify("escalated"), "verify", [], id="the turn is still the newest"),
])
def test_an_escalated_card_is_continued_from_its_newest_turn(given, resumed_from, agents):
    w = given()

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), payload["status"], statuses(w)) == (
        resumed_from, agents, "done", ("done", "done", "done"),
    )


VERIFIABLE = RunConfig(verify=[SUITE])


def test_an_escalated_card_with_no_turn_saved_is_refused_with_nothing_written():
    w = a_recorded(
        a_task_run(status="escalated", config=VERIFIABLE), [lambda digest: turned(None, "escalated", digest=digest)],
    )
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert ("no turn left to run" in str(caught), untouched(w, before, seen)) == (True, (True, HELD, [], [], True))


@pytest.mark.parametrize("status", ["done", "merged", "canceled", "archived"])
def test_an_escalated_card_finished_or_dropped_since_is_not_run_again(status):
    w = a_recorded(a_task_run(status="escalated", config=VERIFIABLE), THE_REVIEW_ESCALATED, status)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"run {RUN_ID} escalated, but card {C} is {status} since, so there is nothing left to continue",
        (True, [], [], [], True),
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_card_a_person_has_closed_is_not_resumed(recorded, status):
    run = a_task_run(status=recorded, config=VERIFIABLE)
    w = a_recorded(run, [lambda digest: turned("implement", digest=digest)], status)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"run {RUN_ID} {recorded}, but card {C} is {status} since, so there is nothing left to continue",
        (True, [], [], [], True),
    )


@pytest.mark.parametrize("recorded", ["started", "stopped"])
def test_an_in_flight_card_that_is_done_is_still_resumed_to_finish_its_records(recorded):
    w = killed_at_verify(recorded)
    updated(w, "done")

    resume(w)

    assert (suites(w), statuses(w), w.statuses()["C"]) == ([SUITE], ("done", "done", "done"), "done")


def test_a_started_card_whose_walk_ended_escalated_is_continued_from_its_newest_turn():
    w = escalated_at_review("started")

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), statuses(w)) == ("review", ["review"], ("done", "done", "done"))


def test_an_escalated_card_whose_walk_has_no_suite_is_refused_with_the_relaunch():
    w = a_recorded(a_task_run(status="escalated", config=VERIFIABLE), THE_UNGATED_REVIEW_ESCALATED)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, commands=(SUITE,))

    assert (f"`{RELAUNCH} --verify <command>`" in str(caught), untouched(w, before, seen)) == (
        True, (True, HELD, [], [], True),
    )


def test_an_escalated_card_run_with_the_opt_out_is_continued():
    w = escalated_at_review(commands=(), allow_no_verification=True)

    payload = resume(w)

    assert (payload["resumed_from"], launched(w), statuses(w)) == ("review", ["review"], ("done", "done", "done"))


def test_a_checked_card_run_resumes_from_a_checkpoint_of_its_cap():
    w = killed_at_verify(checks=CHECKED.check)

    payload = resume(w)

    assert (stored(w).config.check, payload["resumed_from"], statuses(w)) == (
        CHECKED.check, "verify", ("done", "done", "done"),
    )


def test_a_checked_card_run_refuses_a_checkpoint_saved_with_no_checker():
    saved = digest_of(wired())
    fresh_sandbox()
    w = a_recorded(a_task_run(config=CHECKED), [lambda digest: turned("implement", digest=saved)])
    before, seen = stored(w), len(events(w))

    caught = refused(w, CheckpointMismatchError)

    assert (str(caught), untouched(w, before, seen)) == (
        f"workflow changed since checkpoint: checkpoint #3 of card {C} in run {RUN_ID!r} was saved under digest {saved},"
        f" but workflow 'task' now has digest {digest_of(w, CHECKED)}; {FRESH}",
        (True, HELD, [], [], True),
    )


@pytest.mark.parametrize("check", [pytest.param(CHECKED.check, id="checked"), pytest.param(None, id="no-checker")])
@pytest.mark.parametrize("unedited, continued", [
    pytest.param(False, True, id="under-its-own-workflow-s-digest"),
    pytest.param(True, False, id="under-the-unedited-digest"),
])
def test_a_task_resume_judges_by_the_runs_own_workflow(check, unedited, continued):
    w = killed_at_verify(checks=check, task_edits=None if unedited else EDITS)
    rewritten(w, "stopped", task_edits=EDITS)
    own, plain = digest_of(w, RunConfig(check=check, task_edits=EDITS)), digest_of(w, RunConfig(check=check))

    if continued:
        answer = resume(w)["status"]
    else:
        answer = str(refused(w, CheckpointMismatchError))

    assert (own != plain, answer == "done", f"saved under digest {plain}, but" in answer, suites(w)) == (
        True, continued, not continued, [SUITE] if continued else [],
    )


def test_recorded_edits_that_no_longer_resolve_refuse_the_resume():
    run = a_task_run([a_row(phases=[ORPHANED])], config=RunConfig(task_edits=UNRESOLVED))
    w = a_recorded(run)
    a_leftover(w)
    before, seen = stored(w), len(events(w))

    caught = refused(w, CheckpointMismatchError)

    assert str(caught) == (
        f"the workflow run {RUN_ID!r} recorded no longer resolves (remove[0]: {NO_STEP}); start new work with unlit run"
        " --card"
    )
    assert isinstance(caught.__cause__, InvalidWorkflowError)
    assert (caught.__cause__.problems, untouched(w, before, seen), pending(w)) == (
        (("remove[0]", NO_STEP),), (True, HELD, [], [], True), ["k1"],
    )


@pytest.mark.parametrize("task_edits, relaunch", [
    pytest.param(FAST, f"{RELAUNCH} --workflow fast", id="a-named-flow"),
    pytest.param(None, RELAUNCH, id="no-flow"),
])
def test_a_canceled_resume_relaunches_its_own_flow(task_edits, relaunch):
    w = killed_at_explore(task_edits=task_edits)

    payload = resume(w, drivers=asking(w, "cancel"))

    assert w.posts()["C"] == [cancel_comment(parked_before(payload), relaunch)]


def test_an_escalated_card_of_a_named_flow_with_no_suite_is_refused_with_its_own_flow():
    config = RunConfig(verify=[SUITE], task_edits=FAST)
    w = a_recorded(a_task_run(status="escalated", config=config), THE_UNGATED_REVIEW_ESCALATED)
    before, seen = stored(w), len(events(w))

    caught = refused(w, NotResumableError, commands=(SUITE,))

    assert (f"`{RELAUNCH} --workflow fast --verify <command>`" in str(caught), untouched(w, before, seen)) == (
        True, (True, HELD, [], [], True),
    )
