"""Use case: pick a stopped, escalated or killed run back up from its checkpoints."""

import contextlib
import json
import os
from collections.abc import Callable, Sequence
from pathlib import Path
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, HERE, REPO, SANDBOX
from tests.fakes.scripted_agent import Garbles, Passes
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    TASK_PHASES,
    VERIFIED_PROFILE,
    CardSeed,
    RunSeed,
    Wired,
    a_repository,
    events,
    wired,
)
from tests.modules.runs.builders import a_checkpoint, a_milestone_run, a_story_run, a_subtask_run
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.contract import (
    ResumeRefused,
    ResumeResult,
    ResumeRun,
    RunCard,
    RunFlagRefused,
    RunMilestone,
    RunReported,
    RunResumed,
    RunSettled,
    SettleRun,
    StartRun,
)
from unlit.modules.runs.domain.models import Launcher, RunConfig

PREFIX = "t"
RUN_ID = "20260101T000000Z-00000000"
"""The id the first run of a fresh `wired` mints, for its card or its milestone, at `NOW`."""
M, S, C = (str(UUID(int=n)) for n in (2, 3, 4))
"""The ids the board gives `CARDS`, in order, under the default id source."""
MISSING = str(UUID(int=999))
"""A card id the board does not hold."""
CARDS = [CardSeed("M"), CardSeed("S", parent="M"), CardSeed("C", parent="S")]
BRANCH = "t/task-c-00000000"
WORKTREE = REPO / ".claude/worktrees" / BRANCH
INTEGRATE_WORKTREE = REPO / ".claude/worktrees/t-integrate"
NOWHERE = SANDBOX / "nowhere"
REPO_DIR = f"--repo-dir '{NOWHERE}' is not a directory (resolved to {NOWHERE})"
TIMEOUT = "'--harness-timeout'"
TASK_TEXT = "explore, spec, validate_spec, plan, validate_plan, implement, review"
TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
"""The digest of the built-in `task` workflow."""
FRESH = "start a fresh run with `unlit run --card`"
UNAVAILABLE = (
    "isolation bwrap is unavailable: bwrap --bind / / --dev-bind /dev /dev --proc /proc --unshare-pid --die-with-parent"
    " --new-session true exited 1 — pass --isolation none to run without it"
)
SHAPE_RULE = "a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
MISSHAPEN_MILESTONE = (
    f'card shape: milestone "M" ({M}) has 1 problem(s) — subtasks "Story 3 subtask 1" ({UUID(int=4)}) and'
    f' "Story 3 subtask 2" ({UUID(int=5)}) of story "Story 3" ({UUID(int=3)}) can run at the same time;'
    f" block one of them by the other so the story is one chain — {SHAPE_RULE}"
)
MISSHAPEN_STORY = (
    f'card shape: milestone "M" ({M}) has 1 problem(s) — story "Story 3" ({UUID(int=3)}) has no subtask — {SHAPE_RULE}'
)
REVIEW = ["review"]
"""The agent phases a resume of a run that escalated at `review` launches before it ends."""
TASK_DONE = {
    "run_id": RUN_ID,
    "card_id": C,
    "story_id": S,
    "branch": BRANCH,
    "base_branch": "main",
    "worktree": str(WORKTREE),
    "status": "done",
    "failed_phase": None,
    "detail": None,
    "skipped": [],
    "warnings": [],
    "resumed_from": "review",
    "discarded_attempts": [],
}
GARBLED = "is not valid JSON: Expecting value: line 1 column 1 (char 0)"
MILESTONE_DONE = {
    "done": True,
    "run_id": RUN_ID,
    "levels": [{"level": 0, "stories": [S]}],
    "completed": [C],
    "tips": [{"story": S, "tip": BRANCH}],
    "warnings": [],
    "integrated": {"branch": "t-integrate", "worktree": str(INTEGRATE_WORKTREE), "merged": [S], "resolved": []},
    "resumed": True,
}


def started(w: Wired, settle: SettleRun, target: RunCard | RunMilestone) -> Wired:
    settled = w.runs.settle(settle)
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        target, settled.root, settled.base_branch, commands=settled.settings.verify, launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    assert (w.ids, result.report["run_id"], result.report.get("failed_phase")) == (
        {"M": M, "S": S, "C": C}, RUN_ID, "review",
    ), result.report
    return w


def an_escalated_card() -> Wired:
    w = wired(
        cards=CARDS, repository=a_repository(profile=VERIFIED_PROFILE), plays={"review": [Garbles("not json")]},
        directories=[str(WORKTREE)], alive={4242: True},
    )
    return started(
        w, SettleRun(REPO, card=C, branch_prefix=PREFIX, base_branch="main", isolation="none"), RunCard(C, PREFIX),
    )


def a_resumable_card() -> Wired:
    w = an_escalated_card()
    w.agent.plays = {}
    return w


def a_resumable_milestone() -> Wired:
    w = wired(
        cards=CARDS, repository=a_repository(profile=VERIFIED_PROFILE), plays={"review": [Garbles("not json")]},
        directories=[str(WORKTREE), str(INTEGRATE_WORKTREE)], alive={4242: True},
    )
    started(
        w, SettleRun(REPO, milestone=M, branch_prefix=PREFIX, base_branch="main", isolation="none"),
        RunMilestone(M, PREFIX),
    )
    w.agent.plays = {}
    return w


def a_recorded_task_run(status: str = "escalated", launcher: Launcher = "direct", card: str = C) -> RunSeed:
    return RunSeed(a_milestone_run(RUN_ID, status=status, workflow="task").model_copy(update={
        "repo_dir": REPO,
        "branch_prefix": PREFIX,
        "config": RunConfig(launcher=launcher),
        "stories": [a_story_run(S, [a_subtask_run(card, "stopped")])],
    }))


def a_task_run(status: str = "escalated", launcher: Launcher = "direct", card: str = C, **given) -> Wired:
    w = wired(cards=CARDS, recorded=[a_recorded_task_run(status, launcher, card)], **given)
    assert w.ids == {"M": M, "S": S, "C": C}
    return w


def held_by(run_id: str, claims: Sequence[str]) -> Callable[[], Wired]:
    def held() -> Wired:
        w = a_task_run()
        records = w.app.ports.runs.records
        records.locate(REPO)
        with records.hold(run_id, claims) as token:
            records.hand_off(token)
        w.fakes.clock.advance(5)
        return w
    return held


def a_canceled_task_run() -> Wired:
    return a_task_run("canceled")


def a_mismatched_checkpoint() -> Wired:
    return a_task_run(checkpoints=[a_checkpoint(C, 3, "turn", phase="implement", digest="old-digest", run_id=RUN_ID)])


def an_unprobed_bwrap_run() -> Wired:
    return a_task_run(launcher="bwrap", probes={"bwrap": 1})


def a_run_of_a_card_the_board_lacks() -> Wired:
    return a_task_run(card=MISSING)


@pytest.mark.parametrize("given, when, then, launched", [
    pytest.param(a_resumable_card, ResumeRun(RUN_ID, REPO), RunResumed(TASK_DONE), REVIEW, id="task-done"),
    pytest.param(a_resumable_milestone, ResumeRun(RUN_ID, REPO), RunResumed(MILESTONE_DONE), REVIEW, id="milestone"),
    pytest.param(
        an_escalated_card, ResumeRun(RUN_ID, REPO),
        RunResumed({
            **TASK_DONE, "status": "escalated", "failed_phase": "review",
            "detail": f"{DATA}/unlit/runs/{RUN_ID}/{C}/review.2/result.json {GARBLED}",
        }),
        REVIEW, id="escalated",
    ),
    pytest.param(a_task_run, ResumeRun(RUN_ID, NOWHERE), ResumeRefused("RepoDirError", REPO_DIR), [], id="repo-dir"),
    pytest.param(
        a_task_run, ResumeRun("r-missing", REPO),
        ResumeRefused(
            "UnknownRunError", f"run 'r-missing' is not in the projection for {REPO} (`unlit runs` lists the ones that are)",
        ),
        [], id="unknown-run",
    ),
    pytest.param(
        a_canceled_task_run, ResumeRun(RUN_ID, REPO),
        ResumeRefused("NotResumableError", f"run {RUN_ID} was canceled; start new work with `unlit run --card`"),
        [], id="canceled",
    ),
    pytest.param(
        held_by(RUN_ID, ()), ResumeRun(RUN_ID, REPO),
        ResumeRefused(
            "RunIsLiveError",
            f"run {RUN_ID} is still running in pid {os.getpid()} on {HERE} (heartbeat 5s ago); wait for it to exit, or"
            f" `unlit status {RUN_ID}`",
        ),
        [], id="live",
    ),
    pytest.param(
        held_by("other-run", (card_claim(C),)), ResumeRun(RUN_ID, REPO),
        ResumeRefused(
            "ClaimedError",
            f"card {C} is being driven by run other-run (pid {os.getpid()} on {HERE}, heartbeat 5s ago); wait for it, or"
            " `unlit pause other-run`",
        ),
        [], id="claimed",
    ),
    pytest.param(
        a_mismatched_checkpoint, ResumeRun(RUN_ID, REPO),
        ResumeRefused(
            "CheckpointMismatchError",
            f"workflow changed since checkpoint: checkpoint #3 of card {C} in run {RUN_ID!r} was saved under digest"
            f" old-digest, but workflow 'task' now has digest {TASK_DIGEST}; {FRESH}",
        ),
        [], id="checkpoint-mismatch",
    ),
    pytest.param(
        an_unprobed_bwrap_run, ResumeRun(RUN_ID, REPO),
        ResumeRefused("IsolationUnavailableError", UNAVAILABLE),
        [], id="isolation-unavailable",
    ),
    pytest.param(
        a_run_of_a_card_the_board_lacks, ResumeRun(RUN_ID, REPO),
        ResumeRefused("BoardError", f"no card, issue, or document with id {MISSING}"), [], id="board-error",
    ),
    pytest.param(
        a_task_run, ResumeRun(RUN_ID, REPO, harness_timeouts=("59",)),
        RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"),
        [], id="flag-refused-timeout",
    ),
    pytest.param(
        a_task_run, ResumeRun(RUN_ID, REPO, verify_from_env=True, verify_json='["SECRET", 1]'),
        RunFlagRefused("--verify-from-env", "UNLIT_VERIFY_JSON is not a JSON list of strings"),
        [], id="flag-refused-from-env",
    ),
    pytest.param(
        a_task_run, ResumeRun(RUN_ID, REPO, harness_timeouts=("resolve=600",)),
        RunFlagRefused(TIMEOUT, f"run {RUN_ID} cannot dispatch phase 'resolve'; its agent phases are: {TASK_TEXT}"),
        [], id="undispatchable-phase",
    ),
    pytest.param(
        a_resumable_card, ResumeRun(RUN_ID, REPO, verify_from_env=True, verify_json='["uv run pytest"]'),
        RunResumed({**TASK_DONE, "warnings": [
            "verification: kept from checkpoint: ['true']", "verification: replaced in run record: ['true']",
        ]}),
        REVIEW, id="from-env-suite",
    ),
])
def test_resume(given: Callable[[], Wired], when: ResumeRun, then: ResumeResult, launched: list[str]):
    w = given()
    before = len(w.agent.launches)

    answer = w.runs.resume(when)

    assert (answer, [launch.phase for launch in w.agent.launches[before:]]) == (then, launched)


def test_a_resume_locates_the_folder_as_given():
    w = a_canceled_task_run()

    with contextlib.chdir(REPO.parent):
        answer = w.runs.resume(ResumeRun(RUN_ID, Path(REPO.name)))

    assert answer == ResumeRefused("NotResumableError", f"run {RUN_ID} was canceled; start new work with `unlit run --card`")


def test_a_flag_refusal_locates_nothing():
    w = wired()

    answer = w.runs.resume(ResumeRun(RUN_ID, NOWHERE, harness_timeouts=("59",)))

    assert (answer, w.agent.launches) == (
        RunFlagRefused(TIMEOUT, "'59': seconds must be from 60 to 86400 inclusive"), [],
    )


def test_a_suite_from_the_environment_reaches_the_resumed_run():
    w = a_resumable_card()

    w.runs.resume(ResumeRun(RUN_ID, REPO, verify_from_env=True, verify_json='["uv run pytest"]'))

    run = w.run(RUN_ID)
    assert (run.config.verify if run else None) == ["uv run pytest"]


@pytest.mark.parametrize("cards, story_run, then", [
    pytest.param(
        [CardSeed("M"), CardSeed("Story 3", parent="M"), CardSeed("Story 3 subtask 1", parent="Story 3"),
         CardSeed("Story 3 subtask 2", parent="Story 3")],
        None, ResumeRefused("CardShapeError", MISSHAPEN_MILESTONE),
        id="a resumed run of a misshapen milestone records nothing and launches nothing",
    ),
    pytest.param(
        [CardSeed("M"), CardSeed("Story 3", parent="M")], str(UUID(int=3)), ResumeRefused("CardShapeError", MISSHAPEN_STORY),
        id="a resumed run of a misshapen story records nothing and launches nothing",
    ),
])
def test_a_misshapen_resume_records_nothing_and_launches_nothing(cards, story_run, then):
    seed = a_milestone_run(RUN_ID, milestone_id=M).model_copy(
        update={"repo_dir": REPO, "branch_prefix": PREFIX, "config": RunConfig(story_id=story_run)},
    )
    w = wired(cards=cards, recorded=[RunSeed(seed)])
    before = w.run(RUN_ID)

    answer = w.runs.resume(ResumeRun(RUN_ID, REPO))

    stored = w.run(RUN_ID)
    assert (answer, w.agent.launches, sorted({len(bodies) for bodies in w.posts().values()}), stored and stored.status,
            stored) == (then, [], [0], "escalated", before)


def a_milestone_run_of_three() -> Wired:
    w = wired(
        cards=CARDS, repository=a_repository(profile=VERIFIED_PROFILE), plays={"review": [Garbles("not json")]},
        directories=[str(WORKTREE), str(INTEGRATE_WORKTREE)],
    )
    started(
        w, SettleRun(REPO, milestone=M, branch_prefix=PREFIX, base_branch="main", isolation="none"),
        RunMilestone(M, PREFIX, max_concurrent=3),
    )
    w.agent.plays = {}
    return w


def bounds(w: Wired) -> tuple[int, float] | None:
    run = w.run(RUN_ID)
    return None if run is None else (run.config.max_concurrent_stories, run.config.max_limit_wait_hours)


@pytest.mark.parametrize("given, when, kept", [
    pytest.param(
        a_milestone_run_of_three, ResumeRun(RUN_ID, REPO, max_concurrent=4), (RunResumed, (4, 0.0)),
        id="max-concurrent 4 on a milestone run recorded with 3",
    ),
    pytest.param(
        a_milestone_run_of_three, ResumeRun(RUN_ID, REPO, max_limit_wait_hours=8.0), (RunResumed, (3, 8.0)),
        id="max-limit-wait 8 on a milestone run",
    ),
    pytest.param(
        a_resumable_card, ResumeRun(RUN_ID, REPO, max_limit_wait_hours=8.0),
        (RunResumed, (RunConfig().max_concurrent_stories, 8.0)),
        id="max-limit-wait 8 on a card run",
    ),
])
def test_a_resume_records_the_bounds_it_is_given(
    given: Callable[[], Wired], when: ResumeRun, kept: tuple[type, tuple[int, float]],
):
    w = given()

    answer = w.runs.resume(when)

    assert (type(answer), bounds(w)) == kept


def test_a_later_resume_with_neither_bound_keeps_both():
    w = a_milestone_run_of_three()
    w.agent.plays = {"review": [Garbles("not json")]}
    first = w.runs.resume(ResumeRun(RUN_ID, REPO, max_concurrent=4, max_limit_wait_hours=8.0))
    w.agent.plays = {}

    second = w.runs.resume(ResumeRun(RUN_ID, REPO))

    stored = w.run(RUN_ID)
    assert (type(first), type(second), stored and stored.status, bounds(w)) == (
        RunResumed, RunResumed, "done", (4, 8.0),
    )


@pytest.mark.parametrize("when, then", [
    pytest.param(
        ResumeRun(RUN_ID, NOWHERE, max_concurrent=0),
        RunFlagRefused("'--max-concurrent'", "--max-concurrent must be at least 1, got 0"),
        id="zero stories is refused with nothing located",
    ),
    pytest.param(
        ResumeRun(RUN_ID, NOWHERE, max_limit_wait_hours=-1.0),
        RunFlagRefused("'--max-limit-wait'", "--max-limit-wait must be 0 or more, got -1.0"),
        id="a negative limit wait is refused with nothing located",
    ),
])
def test_a_bound_out_of_range_is_refused_with_nothing_located(when: ResumeRun, then: RunFlagRefused):
    w = wired()

    answer = w.runs.resume(when)

    assert (answer, w.agent.launches) == (then, [])


def a_recorded_story_run() -> Wired:
    seed = a_milestone_run(RUN_ID, milestone_id=M).model_copy(
        update={"repo_dir": REPO, "branch_prefix": PREFIX, "config": RunConfig(story_id=S)},
    )
    return wired(cards=CARDS, recorded=[RunSeed(seed)])


@pytest.mark.parametrize("given, drives", [
    pytest.param(a_task_run, "one card", id="a concurrency on a card run"),
    pytest.param(a_recorded_story_run, "one story", id="a concurrency on a story run"),
])
def test_a_concurrency_for_one_card_or_story_is_refused_with_nothing_held(given: Callable[[], Wired], drives: str):
    w = given()
    before, written = w.run(RUN_ID), events(w)

    answer = w.runs.resume(ResumeRun(RUN_ID, REPO, max_concurrent=4))

    records = w.app.ports.runs.records
    records.locate(REPO)
    assert (answer, w.agent.launches, records.live_lease(RUN_ID), w.run(RUN_ID), events(w)) == (
        RunFlagRefused("'--max-concurrent'", f"applies only to a milestone run; run {RUN_ID} drives {drives}"), [],
        None, before, written,
    )


STUCK_CARDS = [
    CardSeed("M"), CardSeed("A", parent="M"), CardSeed("A subtask 1", parent="A"), CardSeed("B", parent="M"),
    CardSeed("B subtask 1", parent="B"), CardSeed("C", parent="M", blocked_by=["A"]),
    CardSeed("C subtask 1", parent="C"),
]
"""A milestone `M` with the stories `A`, `B` and `C`, in that order, each of one subtask, `C` blocked by `A`."""
STUCK_M, STUCK_A, STUCK_B, STUCK_C = (str(SPREAD_UUIDS[n]) for n in (1, 2, 4, 6))
"""The ids `SPREAD_UUIDS` gives `M` and its stories in `STUCK_CARDS`; every card has its own short id, so no card
finds another card's plan by it."""
STUCK_RUN = "20260101T000000Z-00000002"
"""The id of the run of `STUCK_M` at `NOW`."""
STUCK_LANES = {
    REPO / ".claude/worktrees/t/task-a-subtask-1-00000004": "A",
    REPO / ".claude/worktrees/t/task-b-subtask-1-00000006": "B",
    REPO / ".claude/worktrees/t/task-c-subtask-1-00000008": "C",
    INTEGRATE_WORKTREE: "integrate",
}
"""Each worktree a run of `STUCK_M` cuts, with the story whose lane runs in it, or `integrate`."""


def a_stuck_story_run() -> Wired:
    """The run of `STUCK_M`, settled and started as `started` does, ended `escalated` at the first `implement`, story
    `A`'s, which garbled its result while every later launch passed; the agent's plays are then cleared, so every
    launch after it passes."""
    w = wired(
        cards=STUCK_CARDS, repository=a_repository(profile=VERIFIED_PROFILE),
        plays={"implement": [Garbles("not json"), Passes()]}, directories=[str(path) for path in STUCK_LANES],
        uuids=SPREAD_UUIDS,
    )
    settled = w.runs.settle(
        SettleRun(REPO, milestone=STUCK_M, branch_prefix=PREFIX, base_branch="main", isolation="none")
    )
    assert isinstance(settled, RunSettled), settled
    result = w.runs.run(StartRun(
        RunMilestone(STUCK_M, PREFIX), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))
    assert isinstance(result, RunReported), result
    assert (result.report["run_id"], result.report.get("story"), result.report.get("failed_phase")) == (
        STUCK_RUN, STUCK_A, "implement",
    ), result.report
    w.agent.plays = {}
    return w


def test_a_resume_finishes_the_stuck_story_and_its_dependents():
    w = a_stuck_story_run()
    before = len(w.agent.launches)

    answer = w.runs.resume(ResumeRun(STUCK_RUN, REPO))

    run = w.run(STUCK_RUN)
    report = answer.data if isinstance(answer, RunResumed) else {}
    statuses = w.statuses()
    lanes = [(STUCK_LANES.get(launch.cwd, str(launch.cwd)), launch.phase) for launch in w.agent.launches[before:]]
    assert (
        type(answer), report.get("done"), report.get("resumed"), report.get("integrated", {}).get("merged"),
        run and run.status, run and {story.card_id: story.status for story in run.stories},
        {title: statuses[title] for title in ("A", "B", "C")}, [lane for lane in lanes if lane[0] != "integrate"],
    ) == (
        RunResumed, True, True, [STUCK_A, STUCK_B, STUCK_C],
        "done", {STUCK_A: "done", STUCK_B: "done", STUCK_C: "done", "integrate": "done"},
        {"A": "done", "B": "done", "C": "done"},
        [("A", "implement"), ("A", "review"), *(("C", phase) for phase in TASK_PHASES)],
    )


LOG = DATA / "unlit/runs" / RUN_ID / "run.log"
REPORT = LOG.with_name("report.json")
DETACHED = {"run_id": RUN_ID, "pid": 4242, "log": str(LOG), "detached": True}


def recorded_status(w: Wired) -> str | None:
    run = w.run(RUN_ID)
    return run.status if run else None


@pytest.mark.parametrize("given, then", [
    pytest.param(a_resumable_card, TASK_DONE, id="card"),
    pytest.param(a_resumable_milestone, MILESTONE_DONE, id="milestone"),
])
def test_a_detached_resume_is_leased_here_and_driven_by_its_child(given, then):
    w = given()
    LOG.write_text("the first life\n", encoding="utf-8")
    REPORT.write_text("the first life's end", encoding="utf-8")
    before = len(w.agent.launches)

    answer = w.runs.resume(ResumeRun(RUN_ID, REPO, detach=True))

    holder = w.app.ports.runs.records.live_lease(RUN_ID)
    assert (answer, holder.pid if holder else None, recorded_status(w), len(w.agent.launches), w.fakes.detacher.signals,
            REPORT.exists()) == (RunResumed(DETACHED), 4242, "started", before, ["go"], False)

    [(body, log)] = w.fakes.detacher.spawns
    body()

    assert (log, log.read_text(encoding="utf-8"), json.loads(REPORT.read_text(encoding="utf-8"))) == (
        LOG, "the first life\n", {"ok": True, "data": then},
    )
    assert ([launch.phase for launch in w.agent.launches[before:]], recorded_status(w),
            w.app.ports.runs.records.live_lease(RUN_ID)) == (REVIEW, "done", None)


@pytest.mark.parametrize("given, flags, recorded", [
    pytest.param(a_resumable_card, {}, {"verify": ["uv run pytest"], "harness_timeout": 900.0}, id="card"),
    pytest.param(
        a_resumable_milestone, {"max_concurrent": 3, "max_limit_wait_hours": 2.0},
        {"verify": ["uv run pytest"], "harness_timeout": 900.0, "max_concurrent_stories": 3, "max_limit_wait_hours": 2.0},
        id="milestone",
    ),
])
def test_the_flags_of_a_detached_resume_are_recorded_and_its_answer_warns_as_in_the_foreground(given, flags, recorded):
    w = given()

    answer = w.runs.resume(ResumeRun(
        RUN_ID, REPO, verify=("uv run pytest",), harness_timeouts=("900",), detach=True, **flags,
    ))

    run = w.run(RUN_ID)
    assert run is not None
    assert (answer, {name: getattr(run.config, name) for name in recorded}) == (
        RunResumed({**DETACHED, "warnings": ["verification: replaced in run record: ['true']"]}), recorded,
    )


@pytest.mark.parametrize("given, kind", [
    pytest.param(a_canceled_task_run, "NotResumableError", id="canceled"),
    pytest.param(held_by(RUN_ID, ()), "RunIsLiveError", id="live"),
    pytest.param(held_by("other-run", (card_claim(C),)), "ClaimedError", id="claimed"),
    pytest.param(a_mismatched_checkpoint, "CheckpointMismatchError", id="checkpoint-mismatch"),
    pytest.param(a_run_of_a_card_the_board_lacks, "BoardError", id="board-error"),
])
def test_a_refused_detached_resume_starts_no_child(given, kind):
    w = given()

    answer = w.runs.resume(ResumeRun(RUN_ID, REPO, detach=True))

    assert isinstance(answer, ResumeRefused)
    assert (answer.kind, w.fakes.detacher.spawns, LOG.exists()) == (kind, [], False)


@pytest.mark.parametrize("given", [a_resumable_card, a_resumable_milestone])
def test_a_child_that_cannot_be_started_is_refused_and_the_run_can_be_resumed_again(given):
    w = given()
    w.fakes.detacher.refusal = BlockingIOError(11, "Resource temporarily unavailable")

    refused = w.runs.resume(ResumeRun(RUN_ID, REPO, detach=True))
    again = w.runs.resume(ResumeRun(RUN_ID, REPO))

    assert refused == ResumeRefused("BlockingIOError", "[Errno 11] Resource temporarily unavailable")
    assert (isinstance(again, RunResumed), recorded_status(w)) == (True, "done")
