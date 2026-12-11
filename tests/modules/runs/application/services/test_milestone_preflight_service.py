import json
import os
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.edges import HERE, REPO, SANDBOX
from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    added,
    blocked_into_a_cycle,
    events,
    git,
    wired,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.services.milestone_preflight_service import MilestonePreflightService
from unlit.modules.runs.application.services.milestone_resume_service import MilestoneResumeService
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    MilestoneNotFoundError,
    NotResumableError,
    RepositoryBusyError,
    StoryBlockedError,
    UnknownRunError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
RESUME_RUN_ID = "20260924T120000Z-00000384"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
REFRESHED = [("refresh_repository", ROOT)]
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
OTHER = CheckConfig(commands=["uv run ruff check"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
OTHER_EDITS = {"name": "task", "remove": ["review"]}
INTEGRATE = f"{PREFIX}-integrate"
TRACE = SANDBOX / "git-trace.json"
REFRESH = [["-C", str(REPO), "remote"], ["-C", str(REPO), "worktree", "prune"]]
"""The `git` commands of one refresh of `REPO`, which has no `origin`."""
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""
UNCHAINED_STORY_2 = (
    'subtask "Story 2 subtask 2" (<Story 2 subtask 2>) of story "Story 2" (<Story 2>) is not blocked by'
    ' "Story 2 subtask 1" (<Story 2 subtask 1>), the subtask before it'
)
DEEP_STORY_2 = (
    'card "Story 2 deep card" (<Story 2 deep card>) sits under subtask "Story 2 subtask 1" (<Story 2 subtask 1>)'
)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> MilestonePreflightService:
        return MilestonePreflightService(
            self.records,
            self.board,
            self.clock,
            MilestoneResumeService(self.records),
            RepositoryUpkeepService(self.steps),
            StoryCensusService(self.steps),
        )

    def fresh(self, milestone: str | None = MILESTONE, **overrides: object) -> MilestonePreflight:
        given: dict[str, object] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
        given.update(overrides)
        return self.service().preflight(milestone, **given)

    def resume(self, milestone: str | None = None, **overrides: object) -> MilestonePreflight:
        return self.service().preflight(milestone, root=ROOT, resume_run_id=RESUME_RUN_ID, **overrides)

    def behind(self) -> tuple[list[tuple], list[tuple], int]:
        return self.steps.journal, self.records.journal, self.clock.reads


def a_rig() -> Rig:
    return Rig(FakeRunsBoard(), FakeRunRecords(settled=True), FakeWorkflowSteps(), FakeClock(NOW))


def a_seeded_rig() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, seed_milestone(rig.board.board), 1, subtasks=2)
    return rig


def a_recorded_run(*, base_branch: str = "main", status: str = "escalated", milestone_id: str | None = MILESTONE,
                   **config: object) -> Run:
    return Run(
        id=RESUME_RUN_ID,
        workflow="milestone",
        repo_dir=ROOT,
        base_branch=base_branch,
        branch_prefix=PREFIX,
        status=status,
        config=RunConfig(max_concurrent_stories=3, **config),
        milestone_id=milestone_id,
    )


def recorded(rig: Rig, run: Run) -> Run:
    rig.records.runs[run.id] = run
    return run


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def two_milestone_threes(rig: Rig) -> None:
    seed_milestone(rig.board.board, 901, "Milestone 3: integration")


def a_sibling_cycle(rig: Rig) -> None:
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])


def story(
    n: int, *, subtasks: int = 1, chained: bool = True, first_status: str | None = None, blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    """The seeds of `Story <n>` under `MILESTONE_TITLE`, blocked by the cards `blocked_by` names, with its subtasks
    `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status`."""
    seeds = [CardSeed(f"Story {n}", parent=MILESTONE_TITLE, blocked_by=blocked_by)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
        seeds.append(CardSeed(
            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before, status=first_status if k == 1 else None,
        ))
    return seeds


def a_deep_story(n: int) -> list[CardSeed]:
    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program over `REPO` at `NOW` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short
    id, then the card `cycle[0]` blocked by the card `cycle[1]` too; `REPO` is located."""
    w = wired(
        cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], now=NOW, uuids=SPREAD_UUIDS,
    )
    if cycle is not None:
        blocked_into_a_cycle(w, *cycle)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_chained_milestone() -> Wired:
    return a_board(story(1, subtasks=2))


def an_escalated_run(w: Wired, **config: object) -> Run:
    """The milestone run `RESUME_RUN_ID` of `w`'s milestone, three stories at once and its config updated with `config`,
    as the store holds it once recorded `escalated`."""
    records = w.app.ports.runs.records
    run = Run(
        id=RESUME_RUN_ID, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", config=RunConfig(max_concurrent_stories=3, **config), milestone_id=w.ids[MILESTONE_TITLE],
    )
    with records.hold(run.id, ()):
        records.record_run(run)
    return w.run(run.id)


def held(w: Wired, *claims: str) -> None:
    """`OTHER_RUN` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)


def fresh(w: Wired, **overrides: object) -> MilestonePreflight:
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 1}
    given.update(overrides)
    return w.milestone_preflights().preflight(w.ids[MILESTONE_TITLE], **given)


def resumed(w: Wired, **overrides: object) -> MilestonePreflight:
    return w.milestone_preflights().preflight(None, root=REPO, resume_run_id=RESUME_RUN_ID, **overrides)


@contextmanager
def traced() -> Iterator[list[list[str]]]:
    """A list that holds, once the block has ended, the arguments of each `git` the program started in it, in
    order; a `git` that another `git` started is left out."""
    started: list[list[str]] = []
    TRACE.unlink(missing_ok=True)
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("GIT_TRACE2_EVENT", str(TRACE))
        patch.delenv("GIT_TRACE2_PARENT_SID", raising=False)
        yield started
    lines = TRACE.read_text(encoding="utf-8").splitlines() if TRACE.exists() else []
    starts = [entry for entry in map(json.loads, lines) if entry["event"] == "start"]
    started.extend(entry["argv"][1:] for entry in starts if "/" not in entry["sid"])


def trail(w: Wired) -> tuple[object, ...]:
    """What a preflight could have left: the store's events and its run `RESUME_RUN_ID`, each card's status and
    comments, the repository's refs, the agents launched and the commands run."""
    return (
        events(w), w.run(RESUME_RUN_ID), w.statuses(), w.posts(), git(REPO, "for-each-ref"), list(w.agent.launches),
        list(w.fakes.commands.calls),
    )


def refreshed(w: Wired) -> MilestonePreflight:
    """What a fresh preflight answers, having left the trail as it was, run the `git` commands of one refresh and no
    other, and read the clock once beside the store's own reads."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        pre = fresh(w)
    assert (started, w.fakes.clock.reads - reads, trail(w)) == (REFRESH, STORE_READS + 1, before)
    return pre


def refused(
    w: Wired, error: type[BaseException], act: Callable[[Wired], MilestonePreflight] = fresh, *, reads: int = 0,
) -> BaseException:
    """The `error` that `act` raises, having left the trail as it was, run no `git` and read the clock `reads` times."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        with pytest.raises(error) as caught:
            act(w)
    assert (started, w.fakes.clock.reads - read, trail(w)) == ([], reads, before)
    return caught.value


def named(text: str, ids: Mapping[str, str]) -> str:
    """`text` with every `<title>` of `ids` replaced by that card's id."""
    for title, card_id in ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text


def test_a_fresh_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    w = a_chained_milestone()
    milestone = w.ids[MILESTONE_TITLE]

    pre = refreshed(w)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.run_id, pre.run_record,
        (pre.base_branch, pre.branch_prefix, pre.max_concurrent), pre.keys,
    ) == (
        REPO, None, milestone, mint_run_id(milestone, NOW),
        Run(
            id=mint_run_id(milestone, NOW), workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
            status="started", started_at=NOW, config=RunConfig(max_concurrent_stories=1), milestone_id=milestone,
        ),
        ("main", PREFIX, 1),
        [
            f"card:{milestone}", f"card:{w.ids['Story 1 subtask 1']}", f"card:{w.ids['Story 1 subtask 2']}",
            f"branch:{INTEGRATE}",
        ],
    )


def test_a_fresh_run_records_the_suite_and_the_opt_out():
    w = a_chained_milestone()

    pre = fresh(w, commands=("x",), allow_no_verification=True)
    default = fresh(w)

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_the_launcher_and_its_warning():
    w = a_chained_milestone()

    fallback = fresh(w, launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = fresh(w, launcher="bwrap")
    default = fresh(w)

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1),
    )


def test_a_fresh_run_records_its_harness_timeouts_and_ignores_an_override():
    pre = fresh(
        a_chained_milestone(), harness_timeout=600.0, harness_timeouts={"review": 900.0},
        harness_override=(1.0, {"plan": 2.0}),
    )

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts) == (600.0, {"review": 900.0})


def test_a_fresh_run_records_its_limit_wait():
    assert fresh(a_chained_milestone(), max_limit_wait_hours=6.0).run_record.config.max_limit_wait_hours == 6.0


def test_a_resume_keeps_the_recorded_limit_wait():
    w = a_chained_milestone()
    an_escalated_run(w, max_limit_wait_hours=2.0)

    pre = resumed(w, max_limit_wait_hours=6.0)

    assert pre.run_record.config.max_limit_wait_hours == 2.0


def test_a_fresh_run_records_its_checker():
    w = a_chained_milestone()

    pre = fresh(w, checks=CHECK)
    default = fresh(w)

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_resume_keeps_the_recorded_checker():
    w = a_chained_milestone()
    an_escalated_run(w, check=CHECK)

    given = resumed(w, checks=OTHER)
    omitted = resumed(w)

    assert (given.run_record.config.check, omitted.run_record.config.check) == (CHECK, CHECK)


def test_a_resume_of_a_run_without_a_checker_stays_without_one():
    w = a_chained_milestone()
    an_escalated_run(w)

    pre = resumed(w, checks=CHECK)

    assert pre.run_record.config.check is None
    assert "check" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_fresh_run_records_its_task_edits():
    w = a_chained_milestone()

    pre = fresh(w, task_edits=EDITS)
    default = fresh(w)

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_keeps_the_recorded_task_edits():
    w = a_chained_milestone()
    an_escalated_run(w, task_edits=EDITS)

    given = resumed(w, task_edits=OTHER_EDITS)
    omitted = resumed(w)

    assert (given.run_record.config.task_edits, omitted.run_record.config.task_edits) == (EDITS, EDITS)


def test_a_resume_of_a_run_without_task_edits_stays_without_them():
    w = a_chained_milestone()
    an_escalated_run(w)

    pre = resumed(w, task_edits=EDITS)

    assert pre.run_record.config.task_edits is None
    assert "task_edits" not in pre.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_a_resume_with_a_launcher_and_a_harness_override_keeps_the_recorded_checker():
    w = a_chained_milestone()
    an_escalated_run(w, check=CHECK)

    pre = resumed(
        w, checks=OTHER, launcher="bwrap", isolation_warning=FALLBACK_WARNING, commands=["uv run pytest -q"],
        harness_override=(None, {"implement": 1200.0}),
    )

    assert (pre.run_record.config.check, pre.run_record.config.launcher, pre.run_record.config.harness_timeouts) == (
        CHECK, "bwrap", {"implement": 1200.0},
    )


def test_a_fresh_run_of_an_empty_milestone_plans_nothing_and_claims_the_milestone_and_its_integration_branch():
    w = a_board()
    milestone = w.ids[MILESTONE_TITLE]

    pre = refreshed(w)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.milestone_id) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{milestone}", f"branch:{INTEGRATE}"], milestone,
    )


@pytest.mark.parametrize("claim", [
    pytest.param(f"card:<{MILESTONE_TITLE}>", id="a live claim on the milestone card"),
    pytest.param("card:<Story 1 subtask 2>", id="a live claim on a remaining subtask"),
    pytest.param(f"branch:{INTEGRATE}", id="a live claim on the integration branch"),
])
def test_a_live_claim_refuses_before_git_naming_its_holder(claim):
    w = a_chained_milestone()
    key = named(claim, w.ids)
    held(w, key)
    w.fakes.clock.advance(12.9)

    error = refused(w, ClaimedError, reads=STORE_READS + 1)

    assert (error.key, error.run_id, str(error)) == (
        key, OTHER_RUN,
        f"{key.replace(':', ' ', 1)} is being driven by run {OTHER_RUN} (pid {os.getpid()} on {HERE}, heartbeat 12s ago);"
        f" wait for it, or `unlit pause {OTHER_RUN}`",
    )


def test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run():
    w = a_board(story(1, subtasks=2, first_status="done"))
    done = card_claim(w.ids["Story 1 subtask 1"])
    held(w, done)

    pre = refreshed(w)

    assert (pre.keys, w.app.ports.runs.records.live_claim([done], excluding=None).run_id) == (
        [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1 subtask 2"]), branch_claim(INTEGRATE)], OTHER_RUN,
    )


def test_a_misshapen_milestone_is_refused_leaving_nothing_behind():
    w = a_board(story(1, subtasks=2), story(2, subtasks=2, chained=False))
    held(w, card_claim(w.ids[MILESTONE_TITLE]))

    error = refused(w, CardShapeError)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, UNCHAINED_STORY_2), w.ids)


def test_a_sibling_cycle_is_refused_before_a_misshapen_story():
    w = a_board(
        story(1, subtasks=2), story(2), story(3, blocked_by=["Story 2"]), story(4, subtasks=2, chained=False),
        cycle=("Story 2", "Story 3"),
    )

    assert "could not be ordered" in str(refused(w, CensusOrderError))


def test_a_resumed_milestone_run_is_refused_when_its_milestone_became_misshapen():
    w = a_chained_milestone()
    loaded = an_escalated_run(w)
    before = resumed(w)
    ids = {**w.ids, **added(w, a_deep_story(2))}

    error = refused(w, CardShapeError, resumed)

    assert (before.resumed, str(error), w.run(RESUME_RUN_ID).status) == (
        loaded, named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_STORY_2), ids), "escalated",
    )


def test_an_out_of_play_misshapen_story_is_not_judged():
    rig = a_seeded_rig()
    story, _chain = seed_story(rig.board.board, MILESTONE, 2, status="canceled")
    rig.board.board.add_card("Story 2 subtask 2", parent_id=story, card_id=a_plan_id(22))

    pre = rig.fresh()

    assert (pre.run_id, rig.behind()) == (mint_run_id(MILESTONE, NOW), (REFRESHED, [], 1))


@pytest.mark.parametrize("arrange, act, error, match", [
    pytest.param(lambda rig: None, lambda rig: rig.fresh("Milestone 9"), MilestoneNotFoundError,
                 "no milestone card matching", id="an unknown milestone"),
    pytest.param(two_milestone_threes, lambda rig: rig.fresh("Milestone 3"), MilestoneNotFoundError,
                 "ambiguous milestone", id="an ambiguous needle"),
    pytest.param(a_sibling_cycle, lambda rig: rig.fresh(), CensusOrderError, "could not be ordered",
                 id="a sibling cycle"),
    pytest.param(lambda rig: setattr(rig.board, "down", True), lambda rig: rig.fresh(), BoardError, "the board is down",
                 id="the board down"),
    pytest.param(lambda rig: None, lambda rig: rig.resume(), UnknownRunError, "is not in the projection",
                 id="a resume of an unknown run"),
    pytest.param(lambda rig: recorded(rig, a_recorded_run(status="done")), lambda rig: rig.resume(), NotResumableError,
                 "finished", id="a resume of a finished run"),
    pytest.param(lambda rig: recorded(rig, a_recorded_run(milestone_id=a_plan_id(902))), lambda rig: rig.resume(),
                 NotResumableError, "no root card on the board has that id", id="a resume whose milestone left the board"),
])
def test_a_refusal_leaves_nothing_behind(arrange, act, error, match):
    rig = a_seeded_rig()
    arrange(rig)

    with pytest.raises(error, match=match):
        act(rig)

    assert rig.behind() == ([], [], 0)


@pytest.mark.parametrize("milestone, overrides, match", [
    pytest.param(None, {}, "needs milestone", id="no milestone"),
    pytest.param(MILESTONE, {"base_branch": None}, "needs base_branch", id="no base branch"),
    pytest.param(MILESTONE, {"branch_prefix": None}, "needs branch_prefix", id="no branch prefix"),
    pytest.param(None, {"base_branch": None}, "needs milestone, base_branch", id="two missing, both named"),
    pytest.param(MILESTONE, {"root": Path("repo")}, "needs an absolute root", id="a relative root"),
])
def test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything(milestone, overrides, match):
    rig = a_seeded_rig()

    with pytest.raises(ValueError, match=match):
        rig.fresh(milestone, **overrides)

    assert (rig.behind(), rig.board.board.calls) == (([], [], 0), [])


@pytest.mark.parametrize("failure", [
    pytest.param(WorkflowStepError("fatal: unable to access 'https://example.invalid/repo.git/'"), id="a git failure"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"), id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(failure):
    rig = a_seeded_rig()
    rig.steps.refreshed = failure

    with pytest.raises(type(failure)) as raised:
        rig.fresh()

    assert (raised.value is failure, rig.behind()) == (True, (REFRESHED, [], 0))


def test_a_resume_refreshes_no_git_and_takes_its_base_prefix_and_bound_from_the_record():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())

    pre = rig.resume()

    assert (
        pre.run_id, pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.resumed is loaded,
        pre.run_record.status, pre.run_record.milestone_id, rig.behind(),
    ) == (RESUME_RUN_ID, "main", PREFIX, 3, True, "started", MILESTONE, ([], [], 0))


def test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(base_branch="pstack-integrate"))

    pre = rig.resume("Milestone 9", base_branch="main", branch_prefix="zz", max_concurrent=9)

    assert (pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.milestone_card.id) == (
        "pstack-integrate", PREFIX, 3, MILESTONE,
    )


def test_a_resume_writes_the_passed_suite_into_the_record():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(verify=["old"]))

    pre = rig.resume(commands=("new",), allow_no_verification=True)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, verify=["new"], allow_no_verification=True), 3,
    )


def test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(launcher="direct", isolation_warning=FALLBACK_WARNING))

    kept = rig.resume()
    replaced = rig.resume(launcher="unshare", isolation_warning=None)

    assert ((kept.run_record.config.launcher, kept.run_record.config.isolation_warning), replaced.run_record.config) == (
        ("direct", FALLBACK_WARNING), RunConfig(max_concurrent_stories=3, launcher="unshare"),
    )


def test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run(harness_timeout=600.0, harness_timeouts={"review": 900.0}))
    before = loaded.model_copy(deep=True)

    pre = rig.resume(harness_override=(None, {"implement": 1200.0}))

    assert (
        pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts, pre.resumed is loaded,
        loaded == before,
    ) == (None, {"implement": 1200.0}, True, True)


def test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run(milestone_id=None))

    pre = rig.resume()

    assert (pre.run_record.milestone_id, pre.resumed.milestone_id) == (MILESTONE, None)


def test_a_resume_is_not_refused_by_its_own_claims():
    rig = a_seeded_rig()
    recorded(rig, a_recorded_run())
    rig.records.claims = (a_holder(f"card:{a_plan_id(11)}", run_id=RESUME_RUN_ID),)

    assert rig.resume().run_id == RESUME_RUN_ID


def test_a_resume_is_refused_by_another_live_runs_claim():
    rig = a_seeded_rig()
    loaded = recorded(rig, a_recorded_run())
    rig.records.claims = (a_holder(f"card:{a_plan_id(11)}"),)

    with pytest.raises(ClaimedError) as raised:
        rig.resume()

    assert (raised.value.key, raised.value.run_id, rig.behind(), rig.records.runs[RESUME_RUN_ID] is loaded) == (
        f"card:{a_plan_id(11)}", OTHER_RUN, ([], [], 1), True,
    )


def test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan():
    rig = a_rig()
    seed_milestone(rig.board.board)
    seed_story(rig.board.board, MILESTONE, 1)
    seed_story(rig.board.board, MILESTONE, 2)
    recorded(rig, a_recorded_run())

    pre = rig.resume()

    assert (edges(pre.plan), pre.keys, pre.run_record.config.story_id, rig.steps.journal) == (
        [(a_plan_id(1), []), (a_plan_id(2), [])],
        [f"card:{MILESTONE}", f"card:{a_plan_id(11)}", f"card:{a_plan_id(21)}", f"branch:{PREFIX}-integrate"],
        None,
        [],
    )


def test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, (_b1, b2) = seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    story, (s1, s2) = seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[blocker])
    seed_story(board, MILESTONE, 3)
    tip = branch_of(board, b2)
    rig.steps.refs[f"refs/heads/{tip}"] = True
    loaded = recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (
        edges(pre.plan), wave_ids(pre.levels), pre.levels[0][0].bases[s1], pre.tips, pre.keys, pre.run_id,
        pre.resumed is loaded, pre.run_record.config.story_id, (pre.run_record.status, pre.run_record.milestone_id),
        rig.behind(),
    ) == (
        [(blocker, []), (story, [blocker])],
        [[story]],
        tip,
        [{"story": story, "tip": branch_of(board, s2)}],
        [
            f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"card:{s2}",
            f"branch:{branch_of(board, s1)}", f"branch:{branch_of(board, s2)}",
        ],
        RESUME_RUN_ID,
        True,
        story,
        ("started", MILESTONE),
        ([lookup(tip)], [], 0),
    )


def test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story():
    rig = a_rig()
    seed_milestone(rig.board.board)
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1)
    recorded(rig, a_recorded_run(story_id=story, verify=["old"]))

    pre = rig.resume(commands=["new"], allow_no_verification=False)

    assert pre.run_record.config == RunConfig(max_concurrent_stories=3, story_id=story, verify=["new"])


def test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, (s1,) = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    rig.steps.refs[f"refs/heads/{branch_of(board, b1)}"] = False
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (edges(pre.plan), pre.levels[0][0].bases[s1]) == ([(story, [])], "main")


@pytest.mark.parametrize("story", [
    pytest.param(a_plan_id(0xDEAD), id="deleted"),
    pytest.param(a_plan_id(5), id="reparented"),
])
def test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable(story):
    rig = a_seeded_rig()
    seed_story(rig.board.board, seed_milestone(rig.board.board, 901, "Milestone 4: elsewhere"), 5)
    loaded = recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(NotResumableError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        f"run {RESUME_RUN_ID!r} runs story {story}, and milestone {MILESTONE} has no story card with that id",
        ([], [], 0),
        "escalated",
    )


def test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git():
    rig = a_rig()
    seed_milestone(rig.board.board)
    blocker, _chain = seed_story(rig.board.board, MILESTONE, 1, status="started")
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 2, blocked_by=[blocker])
    recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(StoryBlockedError) as raised:
        rig.resume()

    assert (raised.value.story_id, raised.value.blockers, rig.behind()) == (story, (blocker,), ([], [], 0))


def test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_cards():
    rig = a_rig()
    seed_milestone(rig.board.board)
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1, status="canceled")
    seed_story(rig.board.board, MILESTONE, 2)
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (pre.plan, pre.levels, pre.tips, pre.keys, rig.behind()) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{MILESTONE}", f"card:{story}"], ([], [], 0),
    )


def test_a_resumed_story_run_judges_only_its_story():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    story, (s1,) = seed_story(board, MILESTONE, 1)
    seed_misshapen_story(board, MILESTONE, 2, "unchained")
    recorded(rig, a_recorded_run(story_id=story))

    pre = rig.resume()

    assert (edges(pre.plan), pre.keys, rig.behind()) == (
        [(story, [])],
        [f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"branch:{branch_of(board, s1)}"],
        ([], [], 0),
    )


def test_a_resumed_story_run_is_refused_for_its_own_story_alone():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    seed_misshapen_story(board, MILESTONE, 1, "no subtask")
    story = seed_misshapen_story(board, MILESTONE, 2, "unchained")
    loaded = recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind(), loaded.status) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "unchained")), ([], [], 0), "escalated",
    )


def test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker():
    rig = a_rig()
    board = rig.board.board
    seed_milestone(board)
    blocker, _chain = seed_story(board, MILESTONE, 1, status="started")
    story = seed_misshapen_story(board, MILESTONE, 2, "deep card", blocked_by=[blocker])
    recorded(rig, a_recorded_run(story_id=story))

    with pytest.raises(CardShapeError) as raised:
        rig.resume()

    assert (str(raised.value), rig.behind()) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), ([], [], 0),
    )


@pytest.mark.parametrize("story, override, timeouts", [
    pytest.param(False, None, (600.0, {"review": 900.0}), id="milestone-kept"),
    pytest.param(False, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="milestone-replaced"),
    pytest.param(True, None, (600.0, {"review": 900.0}), id="story-kept"),
    pytest.param(True, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="story-replaced"),
])
def test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts(story, override, timeouts):
    rig = a_rig()
    seed_milestone(rig.board.board)
    story_id, _subtasks = seed_story(rig.board.board, MILESTONE, 1)
    recorded(rig, a_recorded_run(story_id=story_id if story else None, harness_timeout=600.0,
                                 harness_timeouts={"review": 900.0}))

    pre = rig.resume(harness_override=override)

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts) == timeouts
