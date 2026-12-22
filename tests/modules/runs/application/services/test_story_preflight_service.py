import json
from collections.abc import Callable, Iterator, Sequence
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from pathlib import Path

import pytest

from tests.fakes.edges import REPO, SANDBOX
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    ancestry,
    blocked_into_a_cycle,
    events,
    git,
    origin_probe,
    wired,
)
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim, story_claims
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, story_root, subtask_branch
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.census import Census, SubtaskPlan
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    RepositoryBusyError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
PREFIX = "m3"
MILESTONE = "Milestone 3: orchestration"
ELSEWHERE = "Milestone 4: later"
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
TRACE = SANDBOX / "git-trace.json"
REFRESH = [["-C", str(REPO), "remote"], ["-C", str(REPO), "worktree", "prune"]]
"""The `git` commands of one refresh of `REPO`, which has no `origin`."""
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""


def story(
    n: int, *, subtasks: int = 1, status: str | None = None, subtask_status: str | None = None,
    blocked_by: Sequence[int] = (), title: str | None = None, milestone: str = MILESTONE,
) -> list[CardSeed]:
    """The seeds of `Story <n>`, or of `title`, under `milestone`, blocked by the stories numbered in `blocked_by`, with
    its subtasks `Story <n> subtask <k>` chained in order, each of `subtask_status`, which is `done` when none is given
    and `status` is finished."""
    top = f"Story {n}" if title is None else title
    under = "done" if subtask_status is None and is_finished(status) else subtask_status
    seeds = [CardSeed(top, parent=milestone, blocked_by=[f"Story {each}" for each in blocked_by], status=status)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if k > 1 else []
        seeds.append(CardSeed(f"Story {n} subtask {k}", parent=top, blocked_by=before, status=under))
    return seeds


def a_board(*stories: list[CardSeed], edges: Sequence[tuple[str, str]] = ()) -> Wired:
    """The program over `REPO` at `NOW` with `MILESTONE` and `stories` on its board in the order given, every card with
    its own short id, then each `(title, blocker)` of `edges` added; `REPO` is located."""
    w = wired(
        cards=[CardSeed(MILESTONE), *(seed for seeds in stories for seed in seeds)], now=NOW, uuids=SPREAD_UUIDS,
    )
    for title, blocker in edges:
        blocked_into_a_cycle(w, title, blocker)
    w.app.ports.runs.records.locate(REPO)
    return w


def a_chained_story() -> Wired:
    return a_board(story(1, subtasks=2))


def card(w: Wired, n: int) -> str:
    return w.ids[f"Story {n}"]


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def branched(w: Wired, title: str) -> str:
    """The branch of the subtask `title`, cut in `REPO` from `main` with one commit `main` does not hold."""
    return a_tip(branch_of(w, title))


def held(w: Wired, *claims: str) -> None:
    """`OTHER_RUN` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(OTHER_RUN, claims) as token:
        records.hand_off(token)


def without_git() -> None:
    """`REPO` is no git repository any more, so a ref looked up in it fails."""
    (REPO / ".git").rename(SANDBOX / "git-aside")


def lookup(branch: str) -> list[str]:
    return ["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}"]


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
    """What a preflight could have left: the store's events, each card's status and comments, the repository's refs,
    the agents launched and the commands run."""
    return (
        events(w), w.statuses(), w.posts(), git(REPO, "for-each-ref") if (REPO / ".git").exists() else None,
        list(w.agent.launches), list(w.fakes.commands.calls),
    )


def preflight(w: Wired, needle: str, **overrides: object) -> MilestonePreflight:
    given: dict[str, object] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return w.preflights().preflight(needle, **given)


def preflighted(w: Wired, needle: str) -> tuple[MilestonePreflight, list[list[str]]]:
    """What the preflight of `needle` answers and the `git` commands it ran, having left the trail as it was and read
    the clock once beside the store's own reads."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        pre = preflight(w, needle)
    assert (w.fakes.clock.reads, trail(w)) == (reads + STORE_READS + 1, before)
    return pre, started


def refused(
    w: Wired, error: type[BaseException], needle: str, *, ran: Sequence[list[str]] = (), reads: int = 0,
    **overrides: object,
) -> BaseException:
    """The `error` the preflight of `needle` raises, having left the trail as it was, run exactly the `git` commands
    `ran` and read the clock `reads` times."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        with pytest.raises(error) as caught:
            preflight(w, needle, **overrides)
    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), reads, before)
    return caught.value


def named(text: str, w: Wired) -> str:
    """`text` with every `<title>` replaced by the id of the card `title`."""
    for title, card_id in w.ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(each.id, each.blocked_by) for each in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def root_of(pre: MilestonePreflight, story_id: str) -> RootPlan:
    by_id = {each.id: each for each in pre.plan.stories}
    return story_root(by_id[story_id], by_id, PREFIX, "main")


def census_of(w: Wired, n: int) -> Census:
    """The story census of `Story <n>`, cut from the board as it is now."""
    ports = w.app.ports.runs
    return StoryCensusService(ports.steps).story_census(
        ports.board.tree(w.ids[MILESTONE], repo_dir=REPO), ports.board.tree(card(w, n), repo_dir=REPO),
        ports.board.roots(repo_dir=REPO), root=REPO, branch_prefix=PREFIX,
    )


def test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run():
    w = a_chained_story()
    selected, milestone = card(w, 1), w.ids[MILESTONE]

    pre = preflight(w, selected)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.plan.milestone_title, pre.plan.stories[-1].id, pre.run_id,
        pre.run_record, (pre.base_branch, pre.branch_prefix, pre.max_concurrent),
    ) == (
        REPO, None, milestone, MILESTONE, selected, mint_run_id(selected, NOW),
        Run(
            id=mint_run_id(selected, NOW), workflow=MILESTONE_WORKFLOW, repo_dir=REPO, base_branch="main",
            branch_prefix=PREFIX, status="started", started_at=NOW,
            config=RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected), milestone_id=milestone,
        ),
        ("main", PREFIX, 1),
    )


@pytest.mark.parametrize("needle", [
    pytest.param("cols", id="a piece of the title"),
    pytest.param("  COLS  ", id="a piece in another case with spaces around it"),
    pytest.param("story 1: COLS", id="the whole title in another case"),
])
def test_a_story_selected_by_its_title_is_the_same_story(needle):
    w = a_board(story(1, subtasks=2, title="Story 1: cols"), story(2))
    selected = w.ids["Story 1: cols"]

    pre = preflight(w, needle)

    assert (pre.run_record.config.story_id, pre.plan.stories[-1].id, pre.run_id) == (
        selected, selected, mint_run_id(selected, NOW),
    )


@pytest.mark.parametrize("needle, match", [
    pytest.param("Story", "ambiguous story", id="an ambiguous needle"),
    pytest.param(f"<{MILESTONE}>", "is a milestone, not a story", id="a milestone id"),
    pytest.param("<Story 1 subtask 1>", "is a subtask, not a story", id="a subtask id"),
    pytest.param("Story 9", "no story card matching", id="no story at all"),
])
def test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind(needle, match):
    w = a_board(story(1, subtasks=2), story(2))

    assert match in str(refused(w, StoryNotFoundError, named(needle, w)))


def test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind():
    w = a_board(story(1, subtasks=2), story(2), story(3, blocked_by=[2]), edges=[("Story 2", "Story 3")])

    assert "could not be ordered" in str(refused(w, CensusOrderError, card(w, 1)))


def test_a_story_run_records_the_suite_and_the_opt_out():
    w = a_chained_story()
    selected = card(w, 1)

    pre = preflight(w, selected, commands=("x",), allow_no_verification=True)
    default = preflight(w, selected)

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected, verify=["x"], allow_no_verification=True),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected),
    )


def test_a_story_run_records_the_launcher_and_its_warning():
    w = a_chained_story()
    selected = card(w, 1)

    fallback = preflight(w, selected, launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = preflight(w, selected, launcher="bwrap")
    default = preflight(w, selected)

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(
            max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected, launcher="direct",
            isolation_warning=FALLBACK_WARNING,
        ),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected, launcher="bwrap"),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, story_id=selected),
    )


def test_a_story_run_records_its_harness_timeouts():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), harness_timeout=600.0, harness_timeouts={"review": 900.0})
    default = preflight(w, card(w, 1))

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((600.0, {"review": 900.0}), (None, {}))


def test_a_story_run_records_its_limit_wait():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), max_limit_wait_hours=6.0)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.max_limit_wait_hours, default.run_record.config.max_limit_wait_hours) == (6.0, 0.0)


def test_a_story_run_records_its_checker():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), checks=CHECK)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.check, default.run_record.config.check) == (CHECK, None)


def test_a_story_run_records_its_task_edits():
    w = a_chained_story()

    pre = preflight(w, card(w, 1), task_edits=EDITS)
    default = preflight(w, card(w, 1))

    assert (pre.run_record.config.task_edits, default.run_record.config.task_edits) == (EDITS, None)
    assert "task_edits" not in default.run_record.model_dump(mode="json", exclude={"stories"})["config"]


def test_the_plan_levels_and_tips_are_cut_to_the_selected_story():
    w = a_board(story(1), story(2, subtasks=2), story(3))
    selected, s1, s2 = (w.ids[title] for title in ("Story 2", "Story 2 subtask 1", "Story 2 subtask 2"))

    pre = preflight(w, selected)

    assert (
        edges(pre.plan), wave_ids(pre.levels), [each.id for each in remaining_subtasks(pre.levels[0][0].story)],
        pre.tips,
    ) == (
        [(selected, [])], [[selected]], [s1, s2], [{"story": selected, "tip": branch_of(w, "Story 2 subtask 2")}],
    )


def test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch():
    w = a_chained_story()

    pre = preflight(w, card(w, 1))

    bases = pre.levels[0][0].bases
    assert (root_of(pre, card(w, 1)), bases[w.ids["Story 1 subtask 1"]], bases[w.ids["Story 1 subtask 2"]]) == (
        RootPlan("base", "main", ()), "main", branch_of(w, "Story 1 subtask 1"),
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("merged", "merged", id="merged/merged"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards(status, subtask_status):
    w = a_board(story(1, subtasks=2, status=status, subtask_status=subtask_status))
    selected = card(w, 1)
    seeded = w.statuses()

    pre, started = preflighted(w, selected)

    assert (seeded["Story 1"], seeded["Story 1 subtask 2"]) == (status, subtask_status)
    assert (pre.levels, [each.id for each in pre.plan.stories], pre.keys, started) == (
        [], [selected], [card_claim(selected)], REFRESH,
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_plans_nothing_and_still_records_its_story(status):
    w = a_board(story(1, status=status), story(2))
    selected = card(w, 1)

    pre, started = preflighted(w, selected)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.config.story_id, started) == (
        Census(MILESTONE, []), [], [], [card_claim(selected)], selected, REFRESH,
    )


def test_the_keys_are_the_story_claims_and_never_the_integration_branch():
    w = a_chained_story()
    subtasks = ("Story 1 subtask 1", "Story 1 subtask 2")

    pre = preflight(w, card(w, 1))

    assert (
        pre.keys, pre.keys == story_claims(pre.plan.stories[-1], PREFIX), f"branch:{PREFIX}-integrate" in pre.keys,
    ) == (
        [
            f"card:{card(w, 1)}", *(f"card:{w.ids[title]}" for title in subtasks),
            *(f"branch:{branch_of(w, title)}" for title in subtasks),
        ],
        True,
        False,
    )


@pytest.mark.parametrize("key_of", [
    pytest.param(lambda w: card_claim(card(w, 1)), id="the story card"),
    pytest.param(lambda w: card_claim(w.ids["Story 1 subtask 2"]), id="a subtask card"),
    pytest.param(lambda w: branch_claim(branch_of(w, "Story 1 subtask 1")), id="a subtask branch"),
])
def test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder(key_of):
    w = a_chained_story()
    key = key_of(w)
    held(w, key)

    error = refused(w, ClaimedError, card(w, 1), reads=STORE_READS + 1)

    assert (error.key, error.run_id) == (key, OTHER_RUN)


def test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story():
    w = a_board(story(1, subtasks=2), story(2))
    held(w, card_claim(card(w, 2)), card_claim(w.ids["Story 2 subtask 1"]), branch_claim(f"{PREFIX}-integrate"))

    pre, started = preflighted(w, card(w, 1))

    assert (pre.run_id, started) == (mint_run_id(card(w, 1), NOW), REFRESH)
    refused(w, ClaimedError, card(w, 2), reads=STORE_READS + 1)


def test_a_live_claim_on_the_milestone_card_alone_does_not_refuse_the_story():
    w = a_board(story(1, subtasks=2), story(2))
    held(w, card_claim(w.ids[MILESTONE]))

    pre, started = preflighted(w, card(w, 1))

    assert (card_claim(w.ids[MILESTONE]) in pre.keys, pre.run_id, started) == (False, mint_run_id(card(w, 1), NOW), REFRESH)


def test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    w = a_chained_story()

    pre, started = preflighted(w, card(w, 1))

    assert (pre.run_record.started_at, pre.run_record.status, started) == (NOW, "started", REFRESH)


@contextmanager
def a_missing_origin(w: Wired) -> Iterator[None]:
    """`REPO`'s remote `origin` is a repository that is not there."""
    git(w.repository, "remote", "add", "origin", str(SANDBOX / "missing.git"))
    yield


def another_lock_of_this_thread(w: Wired) -> AbstractContextManager[None]:
    """This thread holds another lock of `REPO`, so its git lock is refused at once."""
    return w.app.ports.harness.project_locks.hold(w.repository, "other", None)


@pytest.mark.parametrize("failing, error, text, ran", [
    pytest.param(a_missing_origin, WorkflowStepError, "missing.git", [REFRESH[0], ["-C", str(REPO), "fetch", "origin"]],
                 id="a git failure"),
    pytest.param(another_lock_of_this_thread, RepositoryBusyError, "this thread already holds", [], id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(
    failing: Callable[[Wired], AbstractContextManager[None]], error, text, ran,
):
    w = a_chained_story()

    with failing(w):
        with pytest.raises(error) as refresh:
            w.app.ports.runs.steps.refresh_repository(REPO)
        raised = refused(w, error, card(w, 1), ran=ran, reads=STORE_READS)

    assert (str(raised), text in str(raised)) == (str(refresh.value), True)


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    w = wired(now=NOW)

    assert str(refused(w, BoardError, "Story 1")) == NO_BOARD


def test_a_relative_root_is_refused_before_the_board_is_asked():
    w = wired(now=NOW)

    error = refused(w, ValueError, "Story 1", root=Path("repo"))

    assert (str(error), str(refused(w, BoardError, "Story 1"))) == (
        f"preflight needs an absolute root, got {Path('repo')!r}", NO_BOARD,
    )


def test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked():
    w = a_board(story(1, subtasks=2, status="done"), story(2, blocked_by=[1]), story(3, status="done"))
    blocker, selected = card(w, 1), card(w, 2)
    tip = branched(w, "Story 1 subtask 2")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(blocker, []), (selected, [blocker])], RootPlan("tip", tip, (blocker,)), [lookup(tip), *REFRESH, origin_probe(), ancestry(tip)],
    )


def test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base():
    w = a_board(
        story(1, status="done"), story(2, status="done"), story(3, blocked_by=[1, 2]), edges=[("Story 1", "Story 2")],
    )
    later, earlier, selected = card(w, 1), card(w, 2), card(w, 3)
    tip_later, tip_earlier = branched(w, "Story 1 subtask 1"), branched(w, "Story 2 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(earlier, []), (later, []), (selected, [earlier, later])],
        RootPlan("merged", base_branch_name(PREFIX, pre.plan.stories[-1]), (earlier, later)),
        [lookup(tip_earlier), lookup(tip_later), *REFRESH, origin_probe(), ancestry(tip_earlier), ancestry(tip_later)],
    )


def test_a_done_blocker_whose_tip_is_absent_is_dropped():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), [lookup(branch_of(w, "Story 1 subtask 1")), *REFRESH],
    )


def test_a_merged_blocker_is_dropped_without_a_lookup():
    w = a_board(story(1, status="merged"), story(2, blocked_by=[1]))
    selected = card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


def test_only_kept_blockers_count_toward_a_merged_base():
    w = a_board(story(1, status="done"), story(2, status="done"), story(3, blocked_by=[1, 2]))
    kept, selected = card(w, 1), card(w, 3)
    tip, gone = branched(w, "Story 1 subtask 1"), branch_of(w, "Story 2 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(kept, []), (selected, [kept])], RootPlan("tip", tip, (kept,)),
        [lookup(tip), lookup(gone), *REFRESH, origin_probe(), ancestry(tip)],
    )


def an_origin() -> Path:
    """A real bare `origin` of `REPO` under the sandbox, cloned from `REPO` as it is now and added as its remote, with
    nothing fetched."""
    origin = SANDBOX / "origin.git"
    git(SANDBOX, "clone", "-q", "--bare", str(REPO), str(origin))
    git(REPO, "remote", "add", "origin", str(origin))
    return origin


def merged_on_origin_only(tip: str) -> None:
    """`tip` merged into `origin`'s `main` alone: `REPO`'s `main` and its `origin/main`, if any, are left as they
    were."""
    git(REPO, "checkout", "-q", "--detach", "main")
    git(REPO, "merge", "-q", "--no-ff", "-m", f"merge {tip}", tip)
    merge = git(REPO, "rev-parse", "HEAD").strip()
    git(REPO, "checkout", "-q", "main")
    git(REPO, "push", "-q", "origin", f"{merge}:refs/heads/main")
    git(REPO, "update-ref", "-d", "refs/remotes/origin/main")


def test_a_blocker_merged_on_origin_before_the_refresh_fetches_it_is_dropped():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)
    an_origin()
    merged_on_origin_only(branched(w, "Story 1 subtask 1"))

    pre = preflight(w, selected)

    assert (edges(pre.plan), root_of(pre, selected)) == ([(selected, [])], RootPlan("base", "main", ()))


def test_a_blocker_merged_into_the_local_base_only_is_kept_once_the_refresh_fetches_origin():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    blocker, selected = card(w, 1), card(w, 2)
    an_origin()
    tip = branched(w, "Story 1 subtask 1")
    git(REPO, "merge", "-q", "--no-ff", "-m", f"merge {tip}", tip)

    pre = preflight(w, selected)

    assert (edges(pre.plan), root_of(pre, selected)) == (
        [(blocker, []), (selected, [blocker])], RootPlan("tip", tip, (blocker,)),
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_blocker_is_ignored_without_a_lookup(status):
    w = a_board(story(1, status=status, subtask_status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


@pytest.mark.parametrize("status", [
    pytest.param("todo", id="todo"),
    pytest.param("in_progress", id="started"),
])
def test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind(status):
    w = a_board(story(1, status=status), story(2, blocked_by=[1]))
    blocker, selected, subtask = card(w, 1), card(w, 2), "Story 2 subtask 1"
    held(
        w, *(card_claim(each) for each in (w.ids[MILESTONE], selected, w.ids[subtask])),
        branch_claim(branch_of(w, subtask)),
    )

    error = refused(w, StoryBlockedError, selected)

    assert (error.story_id, error.blockers, str(error)) == (
        selected,
        (blocker,),
        f'story "Story 2" ({selected}) is blocked by "Story 1" ({blocker}) — run them first, or run the milestone',
    )


def test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named():
    w = a_board(story(1), story(2, blocked_by=[1]), story(3, blocked_by=[2]))
    derived = w.statuses()["Story 2"]

    error = refused(w, StoryBlockedError, card(w, 3))

    assert (derived, error.blockers) == ("blocked", (card(w, 2),))


def test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked():
    w = a_board(
        story(1), story(2, status="done"), story(3), story(4, blocked_by=[1, 2, 3]), edges=[("Story 1", "Story 3")],
    )
    later, earlier = card(w, 1), card(w, 3)

    error = refused(w, StoryBlockedError, card(w, 4))

    assert (error.blockers, f'"Story 3" ({earlier}), "Story 1" ({later})' in str(error)) == ((earlier, later), True)


def test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup():
    w = a_board([CardSeed(ELSEWHERE)], story(5, status="done", milestone=ELSEWHERE), story(1, blocked_by=[5]))
    selected = card(w, 1)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


def test_an_open_blocker_outside_the_milestone_refuses_before_any_lookup_or_claim_leaving_nothing_behind():
    w = a_board(
        [CardSeed(ELSEWHERE)], story(5, milestone=ELSEWHERE), story(2, status="done"), story(1, blocked_by=[2, 5]),
    )
    blocker, selected = card(w, 5), card(w, 1)
    branched(w, "Story 2 subtask 1")

    error = refused(w, StoryBlockedError, selected, ran=[])

    assert (error.story_id, error.blockers, str(error)) == (
        selected,
        (blocker,),
        f'story "Story 1" ({selected}) is blocked by "Story 5" ({blocker}) — they are in another milestone; run them first',
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_story_with_nothing_to_run_is_not_refused_for_an_open_blocker(status, subtask_status):
    w = a_board(story(1), story(2, status=status, subtask_status=subtask_status, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (pre.levels, edges(pre.plan), started) == ([], [(selected, [])], REFRESH)


def test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup():
    w = a_board(story(1, subtasks=0, status="done"), story(2, blocked_by=[1]))
    selected = card(w, 2)

    pre, started = preflighted(w, selected)

    assert (edges(pre.plan), root_of(pre, selected), started) == (
        [(selected, [])], RootPlan("base", "main", ()), REFRESH,
    )


def test_a_failed_tip_lookup_propagates_leaving_nothing_behind():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]))
    tip = branch_of(w, "Story 1 subtask 1")
    held(w, card_claim(w.ids[MILESTONE]))
    without_git()
    with pytest.raises(WorkflowStepError) as failure:
        w.app.ports.runs.steps.ref_exists(REPO, f"refs/heads/{tip}")

    error = refused(w, WorkflowStepError, card(w, 2), ran=[lookup(tip)])

    assert (str(error), "not a git repository" in str(error)) == (str(failure.value), True)


def test_only_direct_blockers_are_judged():
    w = a_board(story(1), story(2, status="done", blocked_by=[1]), story(3, blocked_by=[2]))
    blocker, selected = card(w, 2), card(w, 3)
    tip = branched(w, "Story 2 subtask 1")

    pre = preflight(w, selected)

    assert (edges(pre.plan), root_of(pre, selected)) == (
        [(blocker, []), (selected, [blocker])], RootPlan("tip", tip, (blocker,)),
    )


def test_the_plan_is_the_story_census_on_a_done_blockers_tip():
    w = a_board(story(1, status="done"), story(2, blocked_by=[1]), story(3))
    blocker, selected = card(w, 1), card(w, 2)
    branched(w, "Story 1 subtask 1")

    pre = preflight(w, selected)
    census = census_of(w, 2)

    assert (pre.plan == census, edges(census)) == (True, [(blocker, []), (selected, [blocker])])


def test_the_plan_of_an_out_of_play_story_is_its_story_census():
    w = a_board(story(1, status="canceled"), story(2))

    pre = preflight(w, card(w, 1))
    census = census_of(w, 1)

    assert (pre.plan == census, census) == (True, Census(MILESTONE, []))


def test_a_misshapen_story_is_refused_leaving_nothing_behind():
    w = a_board(story(1), [CardSeed("Story 1 deep card", parent="Story 1 subtask 1")])
    held(w, card_claim(w.ids[MILESTONE]))

    error = refused(w, CardShapeError, card(w, 1))

    assert str(error) == named(
        f'card shape: milestone "{MILESTONE}" (<{MILESTONE}>) has 1 problem(s) — card "Story 1 deep card"'
        ' (<Story 1 deep card>) sits under subtask "Story 1 subtask 1" (<Story 1 subtask 1>) — a run drives the subtasks'
        " of a story, in the one order their blocked_by edges give; fix the board and run again",
        w,
    )


def test_a_cycle_is_refused_before_a_misshapen_story():
    w = a_board(story(1, subtasks=0), story(2), story(3, blocked_by=[2]), edges=[("Story 2", "Story 3")])

    assert "could not be ordered" in str(refused(w, CensusOrderError, card(w, 1)))


def test_a_misshapen_sibling_does_not_refuse_a_story_run():
    w = a_chained_story()
    expected = preflight(w, card(w, 1))
    sibling = added(w, story(2, subtasks=0))["Story 2"]

    pre = preflight(w, card(w, 1))

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record) == (
        expected.plan, expected.levels, expected.tips, expected.keys, expected.run_record,
    )
    assert "has no subtask" in str(refused(w, CardShapeError, sibling))
