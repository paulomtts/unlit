import json
import os
from collections.abc import Callable, Iterator, Mapping, Sequence
from contextlib import AbstractContextManager, contextmanager
from datetime import UTC, datetime
from functools import partial
from pathlib import Path

import pytest

from tests.fakes.edges import HERE, REPO, SANDBOX, fresh_sandbox
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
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
    marked,
    moved,
    origin_probe,
    wired,
)
from unlit.modules.runs.application.logic.card_status import is_finished
from unlit.modules.runs.application.logic.claim_keys import branch_claim, card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import Census, SubtaskPlan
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
from unlit.modules.runs.domain.models import CheckConfig, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.published import CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
RESUME_RUN_ID = "20260924T120000Z-00000002"
"""A run id that ends in the short id of the milestone of `a_board`."""
NO_CARD = str(SPREAD_UUIDS[-1])
"""The id of no card."""
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
CHECK = CheckConfig(commands=["uv run pytest -q"], max_fixes=3, protected=["tests/x.py"])
OTHER = CheckConfig(commands=["uv run ruff check"])
EDITS = {"name": "task", "remove": ["validate_plan"]}
OTHER_EDITS = {"name": "task", "remove": ["review"]}
ELSEWHERE = "Milestone 4: elsewhere"
INTEGRATE = f"{PREFIX}-integrate"
TRACE = SANDBOX / "git-trace.json"
REFRESH = [["-C", str(REPO), "remote"], ["-C", str(REPO), "worktree", "prune"]]
"""The `git` commands of one refresh of `REPO`, which has no `origin`."""
STORE_READS = 1
"""How often the real store reads the clock to judge the leases of one claim check."""
UNCHAINED_STORY_2 = (
    'subtasks "Story 2 subtask 1" (<Story 2 subtask 1>) and "Story 2 subtask 2" (<Story 2 subtask 2>) of story'
    ' "Story 2" (<Story 2>) can run at the same time; block one of them by the other so the story is one chain'
)
DEEP_STORY_2 = (
    'card "Story 2 deep card" (<Story 2 deep card>) sits under subtask "Story 2 subtask 1" (<Story 2 subtask 1>)'
)


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def story(
    n: int, *, subtasks: int = 1, chained: bool = True, status: str | None = None, first_status: str | None = None,
    blocked_by: Sequence[str] = (), milestone: str = MILESTONE_TITLE,
) -> list[CardSeed]:
    """The seeds of `Story <n>` of `status` under `milestone`, blocked by the cards `blocked_by` names, with its subtasks
    `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status` when that
    is given, every other one `done` when `status` is finished."""
    seeds = [CardSeed(f"Story {n}", parent=milestone, blocked_by=blocked_by, status=status)]
    rest = "done" if is_finished(status) else None
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
        seeds.append(CardSeed(
            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before,
            status=first_status if k == 1 and first_status is not None else rest,
        ))
    return seeds


def a_deep_story(n: int, *, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of `Story <n>`, blocked by the cards `blocked_by` names, with one subtask and a card `Story <n> deep card`
    under that subtask."""
    return [*story(n, blocked_by=blocked_by), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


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


def a_sibling_cycle() -> Wired:
    return a_board(story(1, subtasks=2), story(2), story(3, blocked_by=["Story 2"]), cycle=("Story 2", "Story 3"))


def branch_of(w: Wired, title: str) -> str:
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def recorded(w: Wired, run: Run) -> Run:
    """`run` as `w`'s store holds it once recorded."""
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
    return w.run(run.id)


def a_run(w: Wired, **config: object) -> Run:
    """The `escalated` milestone run `RESUME_RUN_ID` of `w`'s milestone, three stories at once and its config updated
    with `config`, not recorded."""
    return Run(
        id=RESUME_RUN_ID, workflow="milestone", repo_dir=REPO, base_branch="main", branch_prefix=PREFIX,
        status="escalated", config=RunConfig(max_concurrent_stories=3, **config), milestone_id=w.ids[MILESTONE_TITLE],
    )


def an_escalated_run(w: Wired, **config: object) -> Run:
    """`a_run(w, **config)` as the store holds it once recorded."""
    return recorded(w, a_run(w, **config))


def a_milestone_with_a_run(**changes: object) -> Wired:
    """`a_chained_milestone()` with `a_run` recorded, its fields updated with `changes`."""
    w = a_chained_milestone()
    recorded(w, a_run(w).model_copy(update=changes))
    return w


def held(w: Wired, *claims: str, run_id: str = OTHER_RUN) -> None:
    """The run `run_id` holds `claims` under a live lease of this process."""
    records = w.app.ports.runs.records
    with records.hold(run_id, claims) as token:
        records.hand_off(token)


def holder_of(w: Wired, claim: str) -> str | None:
    """The run whose live lease holds `claim`, or `None`."""
    holder = w.app.ports.runs.records.live_claim([claim], excluding=None)
    return None if holder is None else holder.run_id


def fresh(w: Wired, **overrides: object) -> MilestonePreflight:
    """What a fresh preflight of `w`'s milestone answers, its arguments updated with `overrides`."""
    given: dict[str, object] = {
        "milestone": w.ids.get(MILESTONE_TITLE, MILESTONE_TITLE), "root": REPO, "base_branch": "main",
        "branch_prefix": PREFIX, "max_concurrent": 1,
    }
    given.update(overrides)
    return w.milestone_preflights().preflight(**given)


def resumed(w: Wired, **overrides: object) -> MilestonePreflight:
    """What the preflight that resumes `RESUME_RUN_ID` answers, its arguments updated with `overrides`."""
    given: dict[str, object] = {"milestone": None, "root": REPO, "resume_run_id": RESUME_RUN_ID}
    given.update(overrides)
    return w.milestone_preflights().preflight(**given)


def lookup(branch: str) -> list[str]:
    """The arguments of the `git` that looks the local branch `branch` up."""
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
    """What a preflight could have left: the store's events and its run `RESUME_RUN_ID`, each card's status and
    comments, the repository's refs, the agents launched and the commands run."""
    return (
        events(w), w.run(RESUME_RUN_ID), w.statuses(), w.posts(), git(REPO, "for-each-ref"), list(w.agent.launches),
        list(w.fakes.commands.calls),
    )


def accepted(
    w: Wired, act: Callable[[Wired], MilestonePreflight] = resumed, *, ran: Sequence[list[str]] = (), reads: int = 0,
) -> MilestonePreflight:
    """What `act` answers, having left the trail as it was, run exactly the `git` commands `ran` and read the clock
    `reads` times beside the store's own reads."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        pre = act(w)
    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), STORE_READS + reads, before)
    return pre


def refreshed(w: Wired) -> MilestonePreflight:
    """What a fresh preflight answers, `accepted` with the `git` commands of one refresh and one clock read."""
    return accepted(w, fresh, ran=REFRESH, reads=1)


def refused(
    w: Wired, error: type[BaseException], act: Callable[[Wired], MilestonePreflight] = fresh, *,
    ran: Sequence[list[str]] = (), reads: int = 0,
) -> BaseException:
    """The `error` that `act` raises, having left the trail as it was, run exactly the `git` commands `ran` and read the
    clock `reads` times."""
    before, read = trail(w), w.fakes.clock.reads
    with traced() as started:
        with pytest.raises(error) as caught:
            act(w)
    assert (started, w.fakes.clock.reads - read, trail(w)) == (list(ran), reads, before)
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
            status="started", started_at=NOW, config=RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1), milestone_id=milestone,
        ),
        ("main", PREFIX, 1),
        [
            f"card:{milestone}", f"card:{w.ids['Story 1']}", f"card:{w.ids['Story 1 subtask 1']}",
            f"card:{w.ids['Story 1 subtask 2']}",
            f"branch:{INTEGRATE}",
        ],
    )


def test_a_fresh_run_records_the_suite_and_the_opt_out():
    w = a_chained_milestone()

    pre = fresh(w, commands=("x",), allow_no_verification=True)
    default = fresh(w)

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, verify=["x"], allow_no_verification=True),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1),
    )


def test_a_fresh_run_records_the_launcher_and_its_warning():
    w = a_chained_milestone()

    fallback = fresh(w, launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = fresh(w, launcher="bwrap")
    default = fresh(w)

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1, launcher="bwrap"),
        RunConfig(max_limit_wait_hours=0.0, max_concurrent_stories=1),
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


def test_a_resume_with_a_new_bound_plans_with_it():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, max_limit_wait_hours=0.0)

    pre = accepted(w, partial(resumed, resumed_max_concurrent=4, resumed_max_limit_wait_hours=8.0))

    assert (
        pre.max_concurrent, pre.run_record.config.max_concurrent_stories, pre.run_record.config.max_limit_wait_hours,
        pre.resumed, (loaded.config.max_concurrent_stories, loaded.config.max_limit_wait_hours),
    ) == (4, 4, 8.0, loaded, (3, 0.0))


def test_a_resumed_story_run_takes_a_new_limit_wait():
    w = a_board(story(1))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = resumed(w, resumed_max_limit_wait_hours=8.0)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, story_id=w.ids["Story 1"], max_limit_wait_hours=8.0), 3,
    )


def test_a_resume_with_a_harness_override_and_a_new_bound_records_both():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, harness_timeout=600.0)

    pre = resumed(w, harness_override=(None, {"implement": 1200.0}), resumed_max_concurrent=5)

    config = pre.run_record.config
    assert (config.harness_timeout, config.harness_timeouts, config.max_concurrent_stories, pre.max_concurrent,
            pre.resumed) == (None, {"implement": 1200.0}, 5, 5, loaded)


def test_a_fresh_run_ignores_a_resume_s_bounds():
    pre = fresh(a_chained_milestone(), max_concurrent=2, resumed_max_concurrent=4, resumed_max_limit_wait_hours=8.0)

    assert (pre.max_concurrent, pre.run_record.config.max_concurrent_stories,
            pre.run_record.config.max_limit_wait_hours) == (2, 2, 0.0)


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
    pytest.param("card:<Story 1>", id="a live claim on a story card"),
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


@pytest.mark.parametrize("act, story_run", [
    pytest.param(fresh, None, id="a fresh run"),
    pytest.param(resumed, False, id="a resumed milestone run"),
    pytest.param(resumed, True, id="a resumed story run"),
])
def test_a_story_blocked_by_an_open_story_of_another_milestone_is_refused_before_git(act, story_run):
    w = a_board(story(1), [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE)], story(2, blocked_by=["Story 5"]))
    if story_run is not None:
        an_escalated_run(w, story_id=w.ids["Story 2"] if story_run else None)

    error = refused(w, StoryBlockedError, act)

    assert (error.story_id, error.blockers, str(error)) == (
        w.ids["Story 2"], (w.ids["Story 5"],),
        f'story "Story 2" ({w.ids["Story 2"]}) is blocked by "Story 5" ({w.ids["Story 5"]})'
        " — they are in another milestone; run them first",
    )


def test_a_story_blocked_by_a_done_story_of_another_milestone_runs():
    w = a_board(story(1), [CardSeed(ELSEWHERE), *story(5, status="done", milestone=ELSEWHERE)], story(2, blocked_by=["Story 5"]))

    pre = refreshed(w)

    assert wave_ids(pre.levels) == [[w.ids["Story 1"], w.ids["Story 2"]]]


def test_a_live_claim_on_a_done_subtask_does_not_refuse_a_fresh_run():
    w = a_board(story(1, subtasks=2, first_status="done"))
    done = card_claim(w.ids["Story 1 subtask 1"])
    held(w, done)

    pre = refreshed(w)

    assert (pre.keys, w.app.ports.runs.records.live_claim([done], excluding=None).run_id) == (
        [*(card_claim(w.ids[title]) for title in (MILESTONE_TITLE, "Story 1", "Story 1 subtask 2")), branch_claim(INTEGRATE)],
        OTHER_RUN,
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
    w = a_board(story(1, subtasks=2), story(2, subtasks=2, chained=False, status="canceled"))

    pre = refreshed(w)

    assert (w.statuses()["Story 2"], pre.run_id, [each.id for each in pre.plan.stories]) == (
        "canceled", mint_run_id(w.ids[MILESTONE_TITLE], NOW), [w.ids["Story 1"]],
    )


@pytest.mark.parametrize("make, act, error, match", [
    pytest.param(a_chained_milestone, partial(fresh, milestone="Milestone 9"), MilestoneNotFoundError,
                 "no milestone card matching", id="an unknown milestone"),
    pytest.param(lambda: a_board([CardSeed("Milestone 3: integration")]), partial(fresh, milestone="Milestone 3"),
                 MilestoneNotFoundError, "ambiguous milestone", id="an ambiguous needle"),
    pytest.param(a_sibling_cycle, fresh, CensusOrderError, "could not be ordered", id="a sibling cycle"),
    pytest.param(lambda: wired(now=NOW), fresh, BoardError, NO_BOARD, id="the board down"),
    pytest.param(a_chained_milestone, resumed, UnknownRunError, "is not in the projection",
                 id="a resume of an unknown run"),
    pytest.param(lambda: a_milestone_with_a_run(status="done"), resumed, NotResumableError, "finished",
                 id="a resume of a finished run"),
    pytest.param(lambda: a_milestone_with_a_run(milestone_id=NO_CARD), resumed, NotResumableError,
                 "no root card on the board has that id", id="a resume whose milestone left the board"),
])
def test_a_refusal_leaves_nothing_behind(make, act, error, match):
    assert match in str(refused(make(), error, act))


@pytest.mark.parametrize("overrides, match", [
    pytest.param({"milestone": None}, "needs milestone", id="no milestone"),
    pytest.param({"base_branch": None}, "needs base_branch", id="no base branch"),
    pytest.param({"branch_prefix": None}, "needs branch_prefix", id="no branch prefix"),
    pytest.param({"milestone": None, "base_branch": None}, "needs milestone, base_branch", id="two missing, both named"),
    pytest.param({"root": Path("repo")}, "needs an absolute root", id="a relative root"),
])
def test_a_fresh_run_missing_an_input_or_with_a_relative_root_is_refused_before_anything(overrides, match):
    w = wired(now=NOW)

    error = refused(w, ValueError, partial(fresh, **overrides))

    assert (match in str(error), str(refused(w, BoardError))) == (True, NO_BOARD)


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
    w = a_chained_milestone()

    with failing(w):
        with pytest.raises(error) as refresh:
            w.app.ports.runs.steps.refresh_repository(REPO)
        raised = refused(w, error, ran=ran, reads=STORE_READS)

    assert (str(raised), text in str(raised)) == (str(refresh.value), True)


def test_a_resume_refreshes_no_git_and_takes_its_base_prefix_and_bound_from_the_record():
    w = a_chained_milestone()
    loaded = an_escalated_run(w)

    pre = accepted(w)

    assert (
        pre.run_id, pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.resumed, pre.run_record.status,
        pre.run_record.milestone_id,
    ) == (RESUME_RUN_ID, "main", PREFIX, 3, loaded, "started", w.ids[MILESTONE_TITLE])


def test_a_resume_keeps_its_recorded_stacked_base_and_ignores_the_passed_inputs():
    w = a_milestone_with_a_run(base_branch="pstack-integrate")

    pre = resumed(w, milestone="Milestone 9", base_branch="main", branch_prefix="zz", max_concurrent=9)

    assert (pre.base_branch, pre.branch_prefix, pre.max_concurrent, pre.milestone_card.id) == (
        "pstack-integrate", PREFIX, 3, w.ids[MILESTONE_TITLE],
    )


def test_a_resume_writes_the_passed_suite_into_the_record():
    w = a_chained_milestone()
    an_escalated_run(w, verify=["old"])

    pre = resumed(w, commands=("new",), allow_no_verification=True)

    assert (pre.run_record.config, pre.max_concurrent) == (
        RunConfig(max_concurrent_stories=3, verify=["new"], allow_no_verification=True), 3,
    )


def test_a_resume_applies_a_passed_launcher_and_keeps_the_record_otherwise():
    w = a_chained_milestone()
    an_escalated_run(w, launcher="direct", isolation_warning=FALLBACK_WARNING)

    kept = resumed(w)
    replaced = resumed(w, launcher="unshare", isolation_warning=None)

    assert ((kept.run_record.config.launcher, kept.run_record.config.isolation_warning), replaced.run_record.config) == (
        ("direct", FALLBACK_WARNING), RunConfig(max_concurrent_stories=3, launcher="unshare"),
    )


def test_a_resume_with_a_harness_override_replaces_both_timeouts_and_leaves_the_loaded_run_unchanged():
    w = a_chained_milestone()
    loaded = an_escalated_run(w, harness_timeout=600.0, harness_timeouts={"review": 900.0})

    pre = accepted(w, partial(resumed, harness_override=(None, {"implement": 1200.0})))

    assert (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts, pre.resumed) == (
        None, {"implement": 1200.0}, loaded,
    )


def test_a_resume_stamps_the_milestone_on_a_run_recorded_without_one():
    w = a_milestone_with_a_run(milestone_id=None)

    pre = resumed(w)

    assert (pre.run_record.milestone_id, pre.resumed.milestone_id) == (w.ids[MILESTONE_TITLE], None)


def test_a_resume_is_not_refused_by_its_own_claims():
    w = a_chained_milestone()
    an_escalated_run(w)
    claim = card_claim(w.ids["Story 1 subtask 1"])
    held(w, claim, run_id=RESUME_RUN_ID)

    pre = accepted(w)

    assert (pre.run_id, claim in pre.keys, holder_of(w, claim)) == (RESUME_RUN_ID, True, RESUME_RUN_ID)


def test_a_resume_is_refused_by_another_live_runs_claim():
    w = a_chained_milestone()
    an_escalated_run(w)
    claim = card_claim(w.ids["Story 1 subtask 1"])
    held(w, claim)

    error = refused(w, ClaimedError, resumed, reads=STORE_READS + 1)

    assert (error.key, error.run_id) == (claim, OTHER_RUN)


def test_a_resumed_run_without_a_story_keeps_the_whole_milestone_plan():
    w = a_board(story(1), story(2))
    an_escalated_run(w)

    pre = accepted(w)

    assert (edges(pre.plan), pre.keys, pre.run_record.config.story_id) == (
        [(w.ids["Story 1"], []), (w.ids["Story 2"], [])],
        [
            *(card_claim(w.ids[title]) for title in (MILESTONE_TITLE, "Story 1", "Story 2", "Story 1 subtask 1")),
            card_claim(w.ids["Story 2 subtask 1"]),
            branch_claim(INTEGRATE),
        ],
        None,
    )


def test_a_resumed_story_run_cuts_its_plan_to_the_recorded_story():
    w = a_board(story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=["Story 1"]), story(3))
    blocker, selected, s1, s2 = (
        w.ids[title] for title in ("Story 1", "Story 2", "Story 2 subtask 1", "Story 2 subtask 2")
    )
    first, last = branch_of(w, "Story 2 subtask 1"), branch_of(w, "Story 2 subtask 2")
    tip = a_tip(branch_of(w, "Story 1 subtask 2"))
    loaded = an_escalated_run(w, story_id=selected)

    pre = accepted(w, ran=[lookup(tip), origin_probe(), ancestry(tip)])

    assert (
        edges(pre.plan), wave_ids(pre.levels), pre.levels[0][0].bases, pre.tips, pre.keys, pre.run_id, pre.resumed,
        pre.run_record.config.story_id, (pre.run_record.status, pre.run_record.milestone_id),
    ) == (
        [(blocker, []), (selected, [blocker])],
        [[selected]],
        {s1: tip, s2: first},
        [{"story": selected, "tip": last}],
        [*(card_claim(each) for each in (selected, s1, s2)), branch_claim(first), branch_claim(last)],
        RESUME_RUN_ID,
        loaded,
        selected,
        ("started", w.ids[MILESTONE_TITLE]),
    )


def test_a_resumed_story_run_writes_the_passed_suite_and_keeps_its_story():
    w = a_board(story(1))
    an_escalated_run(w, story_id=w.ids["Story 1"], verify=["old"])

    pre = resumed(w, commands=["new"], allow_no_verification=False)

    assert pre.run_record.config == RunConfig(max_concurrent_stories=3, story_id=w.ids["Story 1"], verify=["new"])


def test_a_resumed_story_run_roots_on_the_base_when_its_blockers_tip_is_gone():
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    pre = accepted(w, ran=[lookup(branch_of(w, "Story 1 subtask 1"))])

    assert (edges(pre.plan), pre.levels[0][0].bases) == (
        [(w.ids["Story 2"], [])], {w.ids["Story 2 subtask 1"]: "main"},
    )


@pytest.mark.parametrize("story_of", [
    pytest.param(lambda w: NO_CARD, id="deleted"),
    pytest.param(lambda w: w.ids["Story 5"], id="reparented"),
])
def test_a_resumed_story_run_whose_story_left_the_milestone_is_not_resumable(story_of):
    w = a_board(story(1, subtasks=2), [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE)])
    gone = story_of(w)
    an_escalated_run(w, story_id=gone)

    error = refused(w, NotResumableError, resumed)

    assert str(error) == (
        f"run {RESUME_RUN_ID!r} runs story {gone}, and milestone {w.ids[MILESTONE_TITLE]} has no story card with that id"
    )


def test_a_resumed_story_run_whose_blocker_was_reopened_is_refused_before_git():
    w = a_board(story(1, status="in_progress"), story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, StoryBlockedError, resumed)

    assert (error.story_id, error.blockers) == (w.ids["Story 2"], (w.ids["Story 1"],))


def test_a_resumed_story_run_whose_story_was_canceled_plans_nothing_and_claims_only_its_story_card():
    w = a_board(story(1, status="canceled"), story(2))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w)

    assert (pre.plan, pre.levels, pre.tips, pre.keys) == (
        Census(MILESTONE_TITLE, []), [], [], [card_claim(w.ids["Story 1"])],
    )


def test_a_resumed_story_run_judges_only_its_story():
    w = a_board(story(1), story(2, subtasks=2, chained=False))
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w)

    assert (edges(pre.plan), pre.keys) == (
        [(w.ids["Story 1"], [])],
        [
            *(card_claim(w.ids[title]) for title in ("Story 1", "Story 1 subtask 1")),
            branch_claim(branch_of(w, "Story 1 subtask 1")),
        ],
    )


def test_a_resumed_story_run_is_refused_for_its_own_story_alone():
    w = a_board(story(1, subtasks=0), story(2, subtasks=2, chained=False))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, UNCHAINED_STORY_2), w.ids)


def test_a_resumed_story_run_is_refused_for_its_shape_before_an_open_blocker():
    w = a_board(story(1, status="in_progress"), a_deep_story(2, blocked_by=["Story 1"]))
    an_escalated_run(w, story_id=w.ids["Story 2"])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_STORY_2), w.ids)


@pytest.mark.parametrize("of_a_story, override, timeouts", [
    pytest.param(False, None, (600.0, {"review": 900.0}), id="milestone-kept"),
    pytest.param(False, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="milestone-replaced"),
    pytest.param(True, None, (600.0, {"review": 900.0}), id="story-kept"),
    pytest.param(True, (None, {"implement": 1200.0}), (None, {"implement": 1200.0}), id="story-replaced"),
])
def test_a_resume_keeps_or_replaces_the_recorded_harness_timeouts(of_a_story, override, timeouts):
    w = a_board(story(1))
    story_id = w.ids["Story 1"] if of_a_story else None
    an_escalated_run(w, story_id=story_id, harness_timeout=600.0, harness_timeouts={"review": 900.0})

    pre = resumed(w, harness_override=override)

    assert (
        pre.run_record.config.story_id, pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts,
    ) == (story_id, *timeouts)


def subtask_row(w: Wired, title: str, base: str, *, status: str = "done", branch: str | None = None) -> SubtaskRun:
    """The row of the subtask `title` of `status`, stacked on `base`, on `branch` or else the branch it derives."""
    return SubtaskRun(
        card_id=w.ids[title], branch=branch_of(w, title) if branch is None else branch, base_branch=base, status=status,
    )


def story_row(w: Wired, title: str, *subtasks: SubtaskRun, status: str = "started", level: int = 0) -> StoryRun:
    """The row of the story `title` of `status` at `level`, holding `subtasks`."""
    return StoryRun(card_id=w.ids[title], title=title, level=level, status=status, subtasks=list(subtasks))


def with_rows(w: Wired, *stories: StoryRun, **config: object) -> Run:
    """`a_run(w, **config)` recorded with `stories` and their subtask rows, as `w`'s store holds it."""
    run = a_run(w, **config)
    records = w.app.ports.runs.records
    with records.hold(run.id, ()):
        records.record_run(run)
        for each in stories:
            records.record_story(each.model_copy(update={"subtasks": []}))
            for row in each.subtasks:
                records.record_subtask(each.card_id, row)
    return w.run(run.id)


def renamed(w: Wired, title: str) -> str:
    """The branch the subtask `title` derived under the title it had before a rename."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], f"Old name of {title}", "done"))


def census_of(pre: MilestonePreflight) -> dict[str, tuple[str, str | None]]:
    """Each subtask of `pre`'s census with its status and its branch."""
    return {subtask.id: (subtask.status, subtask.branch) for each in pre.plan.stories for subtask in each.subtasks}


def geometry(pre: MilestonePreflight) -> tuple[object, ...]:
    """What `pre` plans: the story edges, the levels, each planned story's bases and tip, the tips and the keys."""
    return (
        edges(pre.plan), wave_ids(pre.levels), [(each.bases, each.tip) for level in pre.levels for each in level],
        pre.tips, pre.keys,
    )


def a_dropped_built_card(status: str = "canceled") -> Wired:
    """`Story 1` with three chained subtasks, the first `done`; a run whose rows record the first two `done`, each on
    the branch it derives and stacked on the one before; then the second set to `status` on the board."""
    w = a_board(story(1, subtasks=3, first_status="done"))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Story 1 subtask 2", branch_of(w, "Story 1 subtask 1")),
    ))
    marked(w, "Story 1 subtask 2", status)
    return w


def probes(branch: str) -> list[list[str]]:
    """The arguments of the two `git` that look the branch `branch` up, on `origin` and then locally."""
    return [["-C", str(REPO), "rev-parse", "--verify", "--quiet", f"refs/remotes/origin/{branch}"], lookup(branch)]


def holds(before: str, branch: str) -> list[str]:
    """The arguments of the `git` that asks whether the local branch `before` is an ancestor of the local branch `branch`."""
    return ["-C", str(REPO), "merge-base", "--is-ancestor", f"refs/heads/{before}", f"refs/heads/{branch}"]


def cut(name: str, base: str) -> str:
    """The branch `name`, cut in `REPO` from `base` with one empty commit `tip <name>`, `REPO` left on `main`."""
    git(REPO, "checkout", "-q", "-b", name, base)
    git(REPO, "commit", "-q", "--allow-empty", "-m", f"tip {name}")
    git(REPO, "checkout", "-q", "main")
    return name


def missing(card_id: str, branch: str) -> str:
    """The refusal text of the done card `card_id`, which the run did not build, whose branch `branch` does not exist."""
    return (
        f"card {card_id} is done, this run did not build it, and its branch {branch} does not exist; "
        "cancel the card to leave it out of the stack"
    )


def unheld(card_id: str, branch: str, before: str) -> str:
    """The refusal text of the done card `card_id`, which the run did not build, whose branch `branch` does not hold
    `before`, the branch of the card before it."""
    return (
        f"branch {branch} of done card {card_id}, which this run did not build, does not hold {before}, "
        f"the branch of the card before it; merge {before} into {branch}, or cancel card {card_id}"
    )


def a_second_card_done_by_hand(subtasks: int = 3) -> Wired:
    """`Story 1` with `subtasks` chained subtasks, the first two `done`, the rest `todo`; a run whose rows record only
    the first `done`, on the branch it derives, stacked on `main`."""
    w = a_board(story(1, subtasks=subtasks, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    return w


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_a_card_the_run_built_and_a_person_canceled_stays_a_link_on_resume(status):
    w = a_dropped_built_card(status)
    s1, s2, s3 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 2, 3))

    pre = accepted(w)

    assert (census_of(pre)[s2], pre.levels[0][0].bases, edges(pre.plan), wave_ids(pre.levels)) == (
        ("done", branch_of(w, "Story 1 subtask 2")),
        {s1: "main", s2: branch_of(w, "Story 1 subtask 1"), s3: branch_of(w, "Story 1 subtask 2")},
        [(w.ids["Story 1"], [])],
        [[w.ids["Story 1"]]],
    )


@pytest.mark.parametrize("on_origin", [
    pytest.param(True, id="a branch on origin alone"), pytest.param(False, id="no branch"),
])
def test_a_canceled_built_card_nothing_stands_after_leaves_the_stack_only_when_its_branch_is_gone(on_origin):
    w = a_dropped_built_card()
    s1, s2 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]
    b2 = branch_of(w, "Story 1 subtask 2")
    marked(w, "Story 1 subtask 3", "canceled")
    if on_origin:
        git(REPO, "update-ref", f"refs/remotes/origin/{b2}", "main")

    pre = accepted(w, ran=[lookup(b2), probes(b2)[0]])

    assert (list(census_of(pre)), pre.warnings) == (([s1, s2], ()) if on_origin else (
        [s1], (
            f"card {s2} is out of its story's stack: it is canceled, and its branch {b2} does not exist; "
            "a card built on it may still hold its work",
        ),
    ))


def test_a_built_card_renamed_since_keeps_its_recorded_branch_on_resume():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2, status="done"))
    old1, old2 = renamed(w, "Story 1 subtask 1"), renamed(w, "Story 2 subtask 1")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main", branch=old1)),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main", branch=old2), status="done"),
    )

    pre = accepted(w)

    census = census_of(pre)
    assert (
        census[w.ids["Story 1 subtask 1"]], census[w.ids["Story 2 subtask 1"]],
        pre.levels[0][0].bases[w.ids["Story 1 subtask 2"]], pre.tips, old1 == branch_of(w, "Story 1 subtask 1"),
    ) == (
        ("done", old1), ("done", old2), old1,
        [{"story": w.ids["Story 1"], "tip": branch_of(w, "Story 1 subtask 2")}, {"story": w.ids["Story 2"], "tip": old2}],
        False,
    )


@pytest.mark.parametrize("story_status, linked", [
    pytest.param(None, ("Story 1 subtask 1",), id="no story row"),
    pytest.param("pending", (), id="a pending story row"),
    pytest.param("started", (), id="a started story row"),
    pytest.param("done", (), id="a done story row"),
])
def test_a_card_under_a_done_story_is_planned_whatever_the_storys_row_says(story_status, linked):
    w = a_board(story(1, status="done"), story(2, blocked_by=["Story 1"]))
    rows = [] if story_status is None else [
        story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status=story_status),
    ]
    with_rows(w, *rows)
    new = added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])["Story 1 subtask 2"]
    tip = subtask_branch(PREFIX, SubtaskPlan(new, "Story 1 subtask 2", "todo"))
    ran = [argv for title in linked for argv in probes(a_tip(branch_of(w, title)))]

    pre = accepted(w, ran=ran)

    assert (
        pre.plan.stories[0].status, wave_ids(pre.levels), pre.levels[0][0].bases, pre.levels[1][0].bases,
        card_claim(new) in pre.keys,
    ) == (
        "in_progress",
        [[w.ids["Story 1"]], [w.ids["Story 2"]]],
        {w.ids["Story 1 subtask 1"]: "main", new: branch_of(w, "Story 1 subtask 1")},
        {w.ids["Story 2 subtask 1"]: tip},
        True,
    )


@pytest.mark.parametrize("make, act, kept", [
    pytest.param(a_chained_milestone, refreshed, (), id="a fresh run"),
    pytest.param(a_dropped_built_card, accepted, ("Story 1 subtask 2",), id="a resume whose built card was canceled"),
])
def test_the_milestone_card_is_the_tree_as_the_board_gave_it(make, act, kept):
    w = make()

    pre = act(w)

    tree = w.app.ports.runs.board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO)
    shown = {card.id: card.status for each in pre.milestone_card.children for card in each.children}
    census = census_of(pre)
    assert (pre.milestone_card, [(shown[w.ids[title]], census[w.ids[title]][0]) for title in kept]) == (
        tree, [("canceled", "done") for _ in kept],
    )


def test_a_built_card_whose_done_mark_was_missed_is_not_planned_again():
    w = a_board(story(1, subtasks=2, first_status="in_progress"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    s1, s2 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]

    pre = accepted(w)

    assert (census_of(pre)[s1], pre.levels[0][0].bases, pre.keys) == (
        ("done", branch_of(w, "Story 1 subtask 1")),
        {s1: "main", s2: branch_of(w, "Story 1 subtask 1")},
        [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1"]), card_claim(s2), branch_claim(INTEGRATE)],
    )


def test_a_run_whose_board_nobody_edited_plans_as_before():
    w = a_board(
        story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
    )
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 2")), level=1),
    )
    done = ("Story 1 subtask 1", "Story 2 subtask 1")

    pre = accepted(w)
    base = refreshed(w)

    assert (geometry(pre), [census_of(pre)[w.ids[title]][1] for title in done]) == (
        geometry(base), [branch_of(w, title) for title in done],
    )


def test_a_resumed_story_run_reads_the_board_as_it_is():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")), story_id=w.ids["Story 1"])
    marked(w, "Story 1 subtask 1", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == (
        [w.ids["Story 1 subtask 2"]], {w.ids["Story 1 subtask 2"]: "main"},
    )


def test_a_built_card_whose_row_is_not_done_leaves_the_stack_when_canceled():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Story 1 subtask 2", branch_of(w, "Story 1 subtask 1"), status="failed"),
    ))
    marked(w, "Story 1 subtask 2", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels) == ([w.ids["Story 1 subtask 1"]], [])


def test_a_built_card_a_person_put_back_to_todo_is_planned_again_on_its_recorded_branch():
    w = a_board(story(1, subtasks=2, first_status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    marked(w, "Story 1 subtask 1", "todo")
    s1 = w.ids["Story 1 subtask 1"]

    pre = accepted(w)

    assert (census_of(pre)[s1], card_claim(s1) in pre.keys) == (("todo", branch_of(w, "Story 1 subtask 1")), True)


def test_an_open_card_under_a_merged_story_is_not_planned_on_resume():
    w = a_board(story(1, status="merged"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status="done"))
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])

    pre = accepted(w)

    assert (pre.plan.stories[0].status, pre.levels, pre.keys) == (
        "merged", [], [card_claim(w.ids[MILESTONE_TITLE]), card_claim(w.ids["Story 1"]), branch_claim(INTEGRATE)],
    )


OPEN_BEFORE_BUILT = (
    "built work: card <Story 1 new> is open and stands before card <Story 1 subtask 1>, which this run already built;"
    " set it done again, or move it after the built cards"
)


def an_open_card_before_a_built_one() -> Wired:
    """`Story 1` with the chain `Story 1 new` (todo), `Story 1 subtask 1` (done), `Story 1 subtask 2` (todo); a run
    whose rows record `Story 1 subtask 1` `done` on its branch, stacked on `main`."""
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 new", parent="Story 1"),
        CardSeed("Story 1 subtask 1", parent="Story 1", blocked_by=["Story 1 new"], status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"]),
    ])
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")))
    return w


def test_an_open_card_put_before_a_built_one_refuses_the_resume():
    w = an_open_card_before_a_built_one()

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_a_built_card_moved_to_another_milestone_refuses_the_resume():
    w = a_board(
        story(1, subtasks=2, first_status="done"),
        [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE), CardSeed("Moved card", parent="Story 5", status="done")],
    )
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Moved card", "main"),
        subtask_row(w, "Story 1 subtask 1", branch_of(w, "Moved card")),
    ))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Moved card>, which this run built under story <Story 1>, is now under another milestone;"
        " move it back, or cancel it: its work stays all the same, because card <Story 1 subtask 1> stands on it",
        w.ids,
    )


def test_a_built_card_canceled_under_another_milestone_leaves_the_plan():
    w = a_board(
        story(1, subtasks=2, first_status="done"),
        [CardSeed(ELSEWHERE), *story(5, milestone=ELSEWHERE), CardSeed("Moved card", parent="Story 5", status="canceled")],
    )
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"),
        subtask_row(w, "Moved card", branch_of(w, "Story 1 subtask 1")),
    ))

    pre = accepted(w)

    assert list(census_of(pre)) == [w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]]


def test_the_refusal_comes_before_the_claim_check():
    w = an_open_card_before_a_built_one()
    held(w, card_claim(w.ids["Story 1 subtask 2"]))

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_a_card_another_run_built_on_main_refuses_the_resume():
    w = a_second_card_done_by_hand()
    b1, b2 = a_tip(branch_of(w, "Story 1 subtask 1")), a_tip(branch_of(w, "Story 1 subtask 2"))

    error = refused(w, CardShapeError, resumed, ran=[*probes(b2), *probes(b1), holds(b1, b2)])

    assert str(error) == "stack: " + unheld(w.ids["Story 1 subtask 2"], b2, b1)


def test_two_cards_built_elsewhere_are_both_checked():
    w = a_board(story(1, subtasks=5, first_status="done"))
    for k in (2, 3, 4):
        marked(w, f"Story 1 subtask {k}", "done")
    b1, b2, b3, b4 = (branch_of(w, f"Story 1 subtask {k}") for k in (1, 2, 3, 4))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
    ))
    a_tip(b1)
    cut(b2, b1)
    cut(b3, "main")
    cut(b4, b3)

    error = refused(w, CardShapeError, resumed, ran=[
        *probes(b3), *probes(b2), holds(b2, b3), *probes(b4), *probes(b3), holds(b3, b4),
    ])

    assert str(error) == "stack: " + unheld(w.ids["Story 1 subtask 3"], b3, b2)


def test_a_card_built_under_another_prefix_refuses_the_resume_naming_the_missing_branch():
    w = a_second_card_done_by_hand()
    s2 = w.ids["Story 1 subtask 2"]
    b2 = branch_of(w, "Story 1 subtask 2")
    a_tip(subtask_branch("elsewhere", SubtaskPlan(s2, "Story 1 subtask 2", "done")))

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(s2, b2)


def test_a_last_card_set_done_by_hand_refuses_the_resume():
    w = a_second_card_done_by_hand(subtasks=2)
    b2 = branch_of(w, "Story 1 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 2"], b2)


def test_a_card_finished_by_hand_on_its_branch_over_the_card_before_is_a_link():
    w = a_second_card_done_by_hand()
    s2, s3 = w.ids["Story 1 subtask 2"], w.ids["Story 1 subtask 3"]
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    b2 = cut(branch_of(w, "Story 1 subtask 2"), b1)

    pre = accepted(w, ran=[*probes(b2), *probes(b1), holds(b1, b2)])

    assert (census_of(pre)[s2][0], pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == ("done", b2, True)


def test_failing_links_of_two_stories_are_named_in_one_refusal_in_census_order():
    w = a_board(
        story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
    )
    marked(w, "Story 1 subtask 2", "done")
    marked(w, "Story 2 subtask 2", "done")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main"), level=1),
    )
    first, second = branch_of(w, "Story 1 subtask 2"), branch_of(w, "Story 2 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=[*probes(first), *probes(second)])

    assert str(error) == (
        "stack: " + missing(w.ids["Story 1 subtask 2"], first) + "; " + missing(w.ids["Story 2 subtask 2"], second)
    )


def test_a_built_work_refusal_wins_and_asks_no_git():
    w = an_open_card_before_a_built_one()
    added(w, [CardSeed("Story 2", parent=MILESTONE_TITLE), CardSeed("Story 2 subtask 1", parent="Story 2", status="done")])

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_the_stack_refusal_comes_before_the_claim_check():
    w = a_second_card_done_by_hand()
    held(w, card_claim(w.ids["Story 1 subtask 3"]))
    b2 = branch_of(w, "Story 1 subtask 2")

    error = refused(w, CardShapeError, resumed, ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 2"], b2)


def test_a_deleted_branch_before_a_finished_card_does_not_refuse():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w)
    s1, s3 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 3"]
    b1 = branch_of(w, "Story 1 subtask 1")
    b2 = a_tip(branch_of(w, "Story 1 subtask 2"))

    pre = accepted(w, ran=[*probes(b1), *probes(b2), *probes(b1)])

    assert (census_of(pre)[s1], pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (("done", None), b2, True)


@pytest.mark.parametrize("status", ["done", "merged"])
def test_a_landed_story_with_no_branches_is_left_to_integrate(status):
    w = a_board(story(1, subtasks=2, status=status), story(2))
    with_rows(w, story_row(w, "Story 2"))
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")

    pre = accepted(w, ran=[*probes(b1), *probes(b2)])

    assert (pre.plan.stories[0].status, wave_ids(pre.levels), pre.tips[0]) == (
        status, [[w.ids["Story 2"]]], {"story": w.ids["Story 1"], "tip": b2},
    )


def test_no_git_is_asked_when_every_finished_card_was_built_by_this_run():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")
    b1, b2 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 2")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1)),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", "main"), status="done"),
    )

    pre = accepted(w, ran=())

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == b2


def test_a_fresh_run_asks_no_such_git():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, status="done"))
    marked(w, "Story 1 subtask 2", "done")

    pre = refreshed(w)

    assert pre.levels[0][0].bases[w.ids["Story 1 subtask 3"]] == branch_of(w, "Story 1 subtask 2")


def test_a_run_recorded_with_a_card_built_around_a_canceled_one_resumes():
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="done"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 1", "Story 1 subtask 2"], status="done"),
        CardSeed("Story 1 subtask 4", parent="Story 1", blocked_by=["Story 1 subtask 3"]),
    ])
    s1, s3, s4 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 3, 4))
    b1, b3 = branch_of(w, "Story 1 subtask 1"), branch_of(w, "Story 1 subtask 3")
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
        subtask_row(w, "Story 1 subtask 3", b1),
    ))
    marked(w, "Story 1 subtask 2", "canceled")

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == ([s1, s3, s4], {s1: "main", s3: b1, s4: b3})


def test_a_run_recorded_with_a_card_built_around_two_canceled_ones_resumes():
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="canceled"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"], status="canceled"),
        CardSeed("Story 1 subtask 4", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="done"),
        CardSeed("Story 1 subtask 5", parent="Story 1", blocked_by=["Story 1 subtask 4"]),
    ])
    s1, s4, s5 = (w.ids[f"Story 1 subtask {k}"] for k in (1, 4, 5))
    b1, b2, b4 = (branch_of(w, f"Story 1 subtask {k}") for k in (1, 2, 4))
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
        subtask_row(w, "Story 1 subtask 3", b2), subtask_row(w, "Story 1 subtask 4", b1),
    ))

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == ([s1, s4, s5], {s1: "main", s4: b1, s5: b4})


@pytest.mark.parametrize("blocked_by", [
    pytest.param(["Story 1 subtask 1"], id="chained to the card below"),
    pytest.param(["Story 1 subtask 1", "Story 1 subtask 2"], id="chained to both"),
])
def test_a_started_card_stacked_around_a_canceled_one_keeps_its_base_on_resume(blocked_by):
    w = a_board([
        CardSeed("Story 1", parent=MILESTONE_TITLE),
        CardSeed("Story 1 subtask 1", parent="Story 1", status="done"),
        CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"], status="canceled"),
        CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=blocked_by),
    ])
    s1, s3 = w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 3"]
    b1 = branch_of(w, "Story 1 subtask 1")
    with_rows(w, story_row(
        w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", b1),
        subtask_row(w, "Story 1 subtask 3", b1, status="escalated"),
    ))

    pre = accepted(w)

    assert (list(census_of(pre)), pre.levels[0][0].bases) == ([s1, s3], {s1: "main", s3: b1})


def test_a_built_card_after_a_card_an_earlier_run_finished_and_a_person_renamed_resumes():
    w = a_board(story(1, subtasks=3, first_status="done"))
    marked(w, "Story 1 subtask 2", "done")
    old1 = a_tip(renamed(w, "Story 1 subtask 1"))
    b2 = branch_of(w, "Story 1 subtask 2")
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 2", old1)))
    s3 = w.ids["Story 1 subtask 3"]

    pre = accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (pre.levels[0][0].bases[s3], card_claim(s3) in pre.keys) == (b2, True)


KNOWN = "on the board since the run started: "


def start_of(w: Wired) -> CardNode:
    return w.app.ports.runs.board.tree(w.ids[MILESTONE_TITLE], repo_dir=REPO)


def stands_before(open_id: str, finished_id: str) -> str:
    return (
        f"card {open_id} is open and stands before card {finished_id}, which is already finished; "
        "move it after the finished cards"
    )


def a_card_done_by_hand_beside_a_run() -> Wired:
    """`Story 1` with its first of two subtasks `done` on no branch, `Story 2`; a run whose rows hold `Story 2` alone."""
    w = a_board(story(1, subtasks=2, first_status="done"), story(2))
    with_rows(w, story_row(w, "Story 2"))
    return w


def a_done_story_with_an_open_card() -> Wired:
    """`Story 1` `done` with its second of two subtasks `todo`, `Story 2`; a run whose rows hold `Story 2` alone."""
    w = a_board(story(1, subtasks=2, status="done"), story(2))
    marked(w, "Story 1 subtask 2", "todo")
    a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w, story_row(w, "Story 2"))
    return w


def test_a_broken_link_of_a_story_nobody_touched_is_a_warning_with_the_tree_of_the_start():
    w = a_card_done_by_hand_beside_a_run()
    start = start_of(w)
    added(w, [CardSeed("Story 2 subtask 2", parent="Story 2", blocked_by=["Story 2 subtask 1"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (wave_ids(pre.levels), card_claim(w.ids["Story 1 subtask 2"]) in pre.keys, pre.warnings) == (
        [[w.ids["Story 1"], w.ids["Story 2"]]], True, (KNOWN + missing(w.ids["Story 1 subtask 1"], b1),),
    )


def test_the_same_link_refuses_once_a_card_is_added_to_its_story():
    w = a_card_done_by_hand_beside_a_run()
    start = start_of(w)
    added(w, [CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_a_new_card_behind_a_missing_branch_is_refused_though_the_fault_is_old():
    w = a_board(story(1, first_status="done"))
    with_rows(w, story_row(w, "Story 1"))
    start = start_of(w)
    added(w, [CardSeed("Story 1 subtask 2", parent="Story 1", blocked_by=["Story 1 subtask 1"])])
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_an_open_card_before_a_finished_one_from_the_start_is_a_warning():
    w = a_board(story(1, subtasks=2))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(w)

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=probes(branch_of(w, "Story 1 subtask 2")))

    assert pre.warnings == (KNOWN + stands_before(w.ids["Story 1 subtask 1"], w.ids["Story 1 subtask 2"]),)


def test_built_work_that_moved_is_refused_whatever_the_start_held():
    w = an_open_card_before_a_built_one()

    error = refused(w, CardShapeError, partial(resumed, accepted=start_of(w)))

    assert str(error) == named(OPEN_BEFORE_BUILT, w.ids)


def test_without_the_tree_of_the_start_every_story_is_judged_in_full():
    broken = a_card_done_by_hand_beside_a_run()
    b1 = branch_of(broken, "Story 1 subtask 1")
    text, expected = str(refused(broken, CardShapeError, resumed, ran=probes(b1))), missing(broken.ids["Story 1 subtask 1"], b1)
    fresh_sandbox()
    w = a_done_story_with_an_open_card()

    pre = accepted(w, ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (text, pre.plan.stories[0].status, wave_ids(pre.levels), card_claim(w.ids["Story 1 subtask 2"]) in pre.keys) == (
        "stack: " + expected, "in_progress", [[w.ids["Story 1"], w.ids["Story 2"]]], True,
    )


def test_a_fresh_run_and_a_story_resume_read_no_such_tree():
    cycle = start_of(a_sibling_cycle())
    fresh_sandbox()
    w = a_chained_milestone()
    started = accepted(w, partial(fresh, accepted=cycle), ran=REFRESH, reads=1)
    an_escalated_run(w, story_id=w.ids["Story 1"])

    pre = accepted(w, partial(resumed, accepted=cycle))

    assert (started.warnings, pre.warnings, wave_ids(pre.levels)) == ((), (), [[w.ids["Story 1"]]])


def test_a_cycle_in_the_tree_of_the_start_refuses_a_resumed_milestone_run_before_git():
    cycle = start_of(a_sibling_cycle())
    fresh_sandbox()
    w = a_chained_milestone()
    an_escalated_run(w)

    assert "could not be ordered" in str(refused(w, CensusOrderError, partial(resumed, accepted=cycle)))


def test_a_touched_story_refuses_before_an_untouched_one_is_looked_up():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]))
    with_rows(w)
    start = start_of(w)
    added(w, [CardSeed("Story 2 subtask 3", parent="Story 2", blocked_by=["Story 2 subtask 2"])])
    b2 = branch_of(w, "Story 2 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b2))

    assert str(error) == "stack: " + missing(w.ids["Story 2 subtask 1"], b2)


def test_warnings_hold_every_lookup_text_then_every_before_finished_text_in_census_order():
    w = a_board(story(1, subtasks=3, first_status="done"), story(2, subtasks=3, first_status="done", blocked_by=["Story 1"]))
    marked(w, "Story 1 subtask 3", "done")
    marked(w, "Story 2 subtask 3", "done")
    with_rows(w)
    titles = {(n, k): f"Story {n} subtask {k}" for n in (1, 2) for k in (1, 2, 3)}
    card = {key: w.ids[title] for key, title in titles.items()}
    branch = {key: branch_of(w, title) for key, title in titles.items()}
    ran = [argv for key in ((1, 1), (1, 3), (2, 1), (2, 3)) for argv in probes(branch[key])]

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=ran)

    assert pre.warnings == tuple(KNOWN + text for text in (
        missing(card[1, 1], branch[1, 1]), missing(card[2, 1], branch[2, 1]),
        stands_before(card[1, 2], card[1, 3]), stands_before(card[2, 2], card[2, 3]),
    ))


def test_a_card_moved_to_another_story_touches_the_story_it_left():
    w = a_board([*story(1, subtasks=2, first_status="done"), CardSeed("Loose card", parent="Story 1")], story(2, subtasks=0))
    with_rows(w)
    start = start_of(w)
    moved(w, "Loose card", "Story 2")
    b1 = branch_of(w, "Story 1 subtask 1")

    error = refused(w, CardShapeError, partial(resumed, accepted=start), ran=probes(b1))

    assert str(error) == "stack: " + missing(w.ids["Story 1 subtask 1"], b1)


def test_a_story_canceled_since_the_start_is_judged_in_neither_set():
    w = a_board(story(1), story(2, first_status="done"))
    with_rows(w)
    start = start_of(w)
    marked(w, "Story 2", "canceled")

    pre = accepted(w, partial(resumed, accepted=start))

    assert ([each.id for each in pre.plan.stories], wave_ids(pre.levels), pre.warnings) == (
        [w.ids["Story 1"]], [[w.ids["Story 1"]]], (),
    )


def test_a_done_story_with_an_open_card_from_the_start_stays_closed():
    w = a_done_story_with_an_open_card()

    pre = accepted(w, partial(resumed, accepted=start_of(w)), ran=probes(branch_of(w, "Story 1 subtask 1")))

    assert (pre.plan.stories[0].status, wave_ids(pre.levels), pre.warnings) == ("done", [[w.ids["Story 2"]]], ())


def test_a_story_that_was_open_at_the_start_and_is_done_now_with_an_open_card_is_planned():
    w = a_board(story(1, subtasks=2, first_status="done"))
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w, story_row(w, "Story 1"))
    start = start_of(w)
    marked(w, "Story 1", "done")
    today = resumed(w)

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (geometry(pre), census_of(pre), pre.plan.stories[0].status, pre.warnings) == (
        geometry(today), census_of(today), "in_progress", (),
    )


def test_a_done_story_that_gained_a_card_is_opened_and_its_old_open_card_is_planned_too():
    w = a_board(story(1, subtasks=2, status="done"))
    marked(w, "Story 1 subtask 2", "todo")
    b1 = a_tip(branch_of(w, "Story 1 subtask 1"))
    with_rows(w)
    start = start_of(w)
    s3 = added(w, [CardSeed("Story 1 subtask 3", parent="Story 1", blocked_by=["Story 1 subtask 2"])])["Story 1 subtask 3"]

    pre = accepted(w, partial(resumed, accepted=start), ran=probes(b1))

    assert (wave_ids(pre.levels), [card_claim(each) in pre.keys for each in (w.ids["Story 1 subtask 2"], s3)]) == (
        [[w.ids["Story 1"]]], [True, True],
    )


def test_a_built_card_set_back_to_todo_opens_its_done_story_again():
    w = a_board(story(1, status="done"))
    with_rows(w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), status="done"))
    start = start_of(w)
    marked(w, "Story 1 subtask 1", "todo")

    pre = accepted(w, partial(resumed, accepted=start))

    assert (wave_ids(pre.levels), census_of(pre)[w.ids["Story 1 subtask 1"]]) == (
        [[w.ids["Story 1"]]], ("todo", branch_of(w, "Story 1 subtask 1")),
    )


def foreign_cut(card: str, branch: str, recorded: str, planned: str) -> str:
    return (
        f"card {card}, which this run already built on branch {branch}, is open again; its branch was cut from {recorded}"
        f" and the board now puts it on {planned}, which does not hold {recorded}; set it done again to keep its work and"
        " add a new card after it for the change, or put the cards and blockers before it back as they were"
    )


def built_on_story_1(*, story_run: bool = False) -> Wired:
    """`Story 1` with `Story 1 subtask 1` done, `Story 2` unblocked with `Story 2 subtask 1` open, and a run, of `Story 2`
    when `story_run`, whose rows record both done, `Story 2 subtask 1` on the branch of `Story 1 subtask 1`
    and with a branch of its own."""
    w = a_board(story(1, first_status="done"), story(2))
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 1"))),
        **({"story_id": w.ids["Story 2"]} if story_run else {}),
    )
    git(REPO, "branch", branch_of(w, "Story 2 subtask 1"), "main")
    return w


def test_a_built_card_built_again_on_a_base_that_does_not_hold_its_branch_s_refuses_the_resume():
    w = built_on_story_1()
    held(w, card_claim(w.ids["Story 2 subtask 1"]))

    error = refused(w, CardShapeError, resumed, ran=[lookup(branch_of(w, "Story 2 subtask 1"))])

    assert str(error) == "built work: " + foreign_cut(
        w.ids["Story 2 subtask 1"], branch_of(w, "Story 2 subtask 1"), branch_of(w, "Story 1 subtask 1"), "main",
    )


def test_built_work_texts_come_alone():
    w = a_board(story(1, subtasks=2, first_status="done"), story(2))
    marked(w, "Story 1 subtask 2", "done")
    with_rows(
        w, story_row(w, "Story 1", subtask_row(w, "Story 1 subtask 1", "main"), subtask_row(w, "Story 1 subtask 2", "main")),
        story_row(w, "Story 2", subtask_row(w, "Story 2 subtask 1", branch_of(w, "Story 1 subtask 2"))),
    )

    error = refused(w, CardShapeError, resumed)

    assert str(error) == named(
        "built work: card <Story 1 subtask 2> and card <Story 1 subtask 1>, which the board now puts before it, were built"
        " side by side: neither holds the other's work; cancel card <Story 1 subtask 1>, which leaves its work out, and"
        " add it again after card <Story 1 subtask 2>",
        w.ids,
    )


def test_a_fresh_run_and_a_resumed_story_run_make_no_such_check():
    started = refreshed(built_on_story_1())
    fresh_sandbox()
    w = built_on_story_1(story_run=True)

    pre = accepted(w)

    assert [census_of(each)[w.ids["Story 2 subtask 1"]][0] for each in (started, pre)] == ["todo", "todo"]
