import json
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Any
from uuid import UUID

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.modules.runs.application.services.board_seeds import MILESTONE_TITLE, PREFIX, shape_refusal
from tests.modules.runs.application.wired import (
    SPREAD_UUIDS,
    CardSeed,
    Wired,
    a_tip,
    added,
    ancestry,
    blocked_into_a_cycle,
    git,
    origin_probe,
    under_id,
    wired,
)
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.published import CardNode

SPRINT = board_prefix_of("sprint9")
DERIVED = board_prefix_of(None)
TRACE = SANDBOX / "git-trace.json"
OTHER_RUN = "20260930T075900Z-0000beef"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
LIVE_READ = 1
"""How often the real store reads the clock to list the live milestone runs, read once when the board holds a milestone
that is finished but not landed."""
NO_SUBTASK_4 = 'story "Story 4" (<Story 4>) has no subtask'
DEEP_4 = (
    'card "Story 4 deep card" (<Story 4 deep card>) sits under subtask "Story 4 subtask 1" (<Story 4 subtask 1>)'
)
UNCHAINED_5 = (
    'subtasks "Story 5 subtask 1" (<Story 5 subtask 1>) and "Story 5 subtask 2" (<Story 5 subtask 2>) of story'
    ' "Story 5" (<Story 5>) can run at the same time; block one of them by the other so the story is one chain'
)


def story(
    n: int, *, subtasks: int = 1, chained: bool = True, status: str | None = None, first_status: str | None = None,
    blocked_by: Sequence[str] = (),
) -> list[CardSeed]:
    """The seeds of `Story <n>` of `status` under `MILESTONE_TITLE`, blocked by the cards `blocked_by` names, with its
    subtasks `Story <n> subtask <k>`, each blocked by the one before it when `chained`, the first one of `first_status`
    when that is given, every other one of `status`."""
    seeds = [CardSeed(f"Story {n}", parent=MILESTONE_TITLE, blocked_by=blocked_by, status=status)]
    for k in range(1, subtasks + 1):
        before = [f"Story {n} subtask {k - 1}"] if chained and k > 1 else []
        seeds.append(CardSeed(
            f"Story {n} subtask {k}", parent=f"Story {n}", blocked_by=before,
            status=first_status if k == 1 and first_status is not None else status,
        ))
    return seeds


def a_deep_story(n: int, *, blocked_by: Sequence[str] = ()) -> list[CardSeed]:
    """The seeds of `Story <n>`, blocked by the cards `blocked_by` names, with one subtask and a card
    `Story <n> deep card` under that subtask."""
    return [*story(n, blocked_by=blocked_by), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_chain() -> list[CardSeed]:
    """The seeds of three open stories of two subtasks, each story blocked by the one before it."""
    return [
        *story(1, subtasks=2), *story(2, subtasks=2, blocked_by=["Story 1"]),
        *story(3, subtasks=2, blocked_by=["Story 2"]),
    ]


def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program over `REPO` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short id, then
    the card `cycle[0]` blocked by the card `cycle[1]` too."""
    return milestones([CardSeed(MILESTONE_TITLE)], *stories, cycle=cycle)


def a_milestone(name: int | str, *, blocked_by: Sequence[str] = (), status: str | None = None) -> list[CardSeed]:
    """The seeds of `Milestone <name>`, blocked by the cards `blocked_by` names, with `Story <name>` and its one subtask;
    with a `status` the milestone has it and the cards under it are `done`."""
    under = None if status is None else "done"
    return [
        CardSeed(f"Milestone {name}", blocked_by=blocked_by, status=status),
        CardSeed(f"Story {name}", parent=f"Milestone {name}", status=under),
        CardSeed(f"Story {name} subtask 1", parent=f"Story {name}", status=under),
    ]


def milestones(*seeded: list[CardSeed], cycle: tuple[str, str] | None = None, uuids: Sequence[UUID] = SPREAD_UUIDS) -> Wired:
    """The program over `REPO` with the cards of `seeded` on its board, in order, their ids from `uuids`, then the card
    `cycle[0]` blocked by the card `cycle[1]` too."""
    w = wired(cards=[seed for seeds in seeded for seed in seeds], uuids=uuids)
    if cycle is not None:
        blocked_into_a_cycle(w, *cycle)
    return w


def tip_of(w: Wired, title: str) -> str:
    """The branch of the subtask `title` under `PREFIX`."""
    return subtask_branch(PREFIX, SubtaskPlan(w.ids[title], title, w.statuses()[title]))


def merged_base_of(w: Wired, title: str) -> str:
    """The branch the merged base of the story `title` lives on under `PREFIX`."""
    return f"{PREFIX}/base-{w.ids[title][:8]}"


def subtask_row(w: Wired, title: str, base: str) -> dict[str, str]:
    """The row a preview gives the open subtask `title` on `base`."""
    return {"id": w.ids[title], "title": title, "status": "todo", "branch": tip_of(w, title), "base": base}


def named(text: str, w: Wired) -> str:
    """`text` with every `<title>` replaced by the id of the card `title`."""
    for title, card_id in w.ids.items():
        text = text.replace(f"<{title}>", card_id)
    return text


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


def stored() -> list[str]:
    """Every row of every database file under `DATA`, as the SQL that inserts it: the cards and comments of the board,
    and the runs, events and leases of the run store. A database with empty tables has none."""
    rows: list[str] = []
    for path in sorted(DATA.rglob("*.db")):
        with closing(sqlite3.connect(path)) as connection:
            rows.extend(line for line in connection.iterdump() if line.startswith("INSERT"))
    return rows


def trail(w: Wired) -> tuple[object, ...]:
    """What a preview could have left: every row of `stored()`, the repository's refs (`None` when `REPO` is no git
    repository), the agents launched and the commands run."""
    refs = git(REPO, "for-each-ref") if (REPO / ".git").exists() else None
    return stored(), refs, list(w.agent.launches), list(w.fakes.commands.calls)


@contextmanager
def leaving_nothing(
    w: Wired, *, looked_up: Sequence[str] = (), checked: Sequence[str] = (), clock_reads: int = 0,
) -> Iterator[None]:
    """The block must leave `w`'s trail as it was, read the clock `clock_reads` times, and run no `git` but one lookup
    of each branch of `looked_up`, in order, then, when `checked` names any, one probe of `origin/main` and one
    ancestry check against `main` of each branch of `checked`, in order."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        yield
    probed = [origin_probe()] if checked else []
    expected = [*(lookup(branch) for branch in looked_up), *probed, *(ancestry(branch) for branch in checked)]
    assert (started, w.fakes.clock.reads - reads) == (expected, clock_reads)
    assert trail(w) == before


def milestone_preview(w: Wired, milestone: str = f"<{MILESTONE_TITLE}>", **overrides: Any) -> dict[str, Any]:
    """The preview of the milestone `named(milestone, w)` names, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 4}
    given.update(overrides)
    return w.dry_runs().milestone(named(milestone, w), **given)


def a_story_preview(w: Wired, story: str = "<Story S: cols>", **overrides: Any) -> dict[str, Any]:
    """The preview of the story `named(story, w)` names, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return w.dry_runs().story(named(story, w), **given)


def board_preview(w: Wired, **overrides: Any) -> dict[str, Any]:
    """The preview of the whole board, its arguments updated with `overrides`."""
    given: dict[str, Any] = {"root": REPO, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
    given.update(overrides)
    return w.dry_runs().board(**given)


def failed_lookup(w: Wired, branch: str) -> str:
    """Make `REPO` no git repository any more; the text of the `WorkflowStepError` that looking `branch` up in it
    raises."""
    (REPO / ".git").rename(SANDBOX / "git-aside")
    with pytest.raises(WorkflowStepError, match="not a git repository") as caught:
        w.app.ports.runs.steps.ref_exists(REPO, f"refs/heads/{branch}")
    return str(caught.value)


def rows_of(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Each story row of `answer` by its story's title."""
    return {row["title"]: row for level in answer["levels"] for row in level["stories"]}


def titles_by_level(answer: dict[str, Any]) -> list[list[str]]:
    return [[row["title"] for row in level["stories"]] for level in answer["levels"]]


def test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip():
    w = a_board(a_chain())
    tips = {title: tip_of(w, title) for title in w.ids if "subtask" in title}

    with leaving_nothing(w):
        answer = milestone_preview(w)

    assert (list(answer), [level["concurrent"] for level in answer["levels"]], answer["already_done"]) == (
        ["max_concurrent", "levels", "already_done", "integrate"], [1, 1, 1], [],
    )
    assert [level["stories"] for level in answer["levels"]] == [
        [{"story": w.ids["Story 1"], "title": "Story 1", "root": "main", "subtasks": [
            subtask_row(w, "Story 1 subtask 1", "main"),
            subtask_row(w, "Story 1 subtask 2", tips["Story 1 subtask 1"]),
        ]}],
        [{"story": w.ids["Story 2"], "title": "Story 2", "root": tips["Story 1 subtask 2"], "subtasks": [
            subtask_row(w, "Story 2 subtask 1", tips["Story 1 subtask 2"]),
            subtask_row(w, "Story 2 subtask 2", tips["Story 2 subtask 1"]),
        ]}],
        [{"story": w.ids["Story 3"], "title": "Story 3", "root": tips["Story 2 subtask 2"], "subtasks": [
            subtask_row(w, "Story 3 subtask 1", tips["Story 2 subtask 2"]),
            subtask_row(w, "Story 3 subtask 2", tips["Story 3 subtask 1"]),
        ]}],
    ]


def test_done_work_is_already_done_and_still_anchors_the_stack():
    w = a_board(
        story(1, subtasks=2, status="done"), story(2, subtasks=2, first_status="done", blocked_by=["Story 1"]),
        story(3, subtasks=2, blocked_by=["Story 2"]),
    )

    with leaving_nothing(w):
        answer = milestone_preview(w)

    rows = rows_of(answer)
    assert (answer["already_done"], titles_by_level(answer), rows["Story 2"]["root"], rows["Story 2"]["subtasks"],
            rows["Story 3"]["root"]) == (
        [
            {"kind": "story", "id": w.ids["Story 1"], "title": "Story 1"},
            {"kind": "subtask", "id": w.ids["Story 2 subtask 1"], "title": "Story 2 subtask 1", "story": w.ids["Story 2"]},
        ],
        [["Story 2"], ["Story 3"]],
        tip_of(w, "Story 1 subtask 2"),
        [subtask_row(w, "Story 2 subtask 2", tip_of(w, "Story 2 subtask 1"))],
        tip_of(w, "Story 2 subtask 2"),
    )


def test_a_milestone_preview_shows_the_integrate_plan_over_every_story():
    w = a_board(
        story(1, subtasks=2, status="done"), story(2, subtasks=2, blocked_by=["Story 1"]),
        story(3, subtasks=2, blocked_by=["Story 2"]),
    )

    with leaving_nothing(w):
        answer = milestone_preview(w)

    assert answer["integrate"] == {
        "branch": "m3-integrate",
        "worktree": str(worktree_for(REPO, "m3-integrate")),
        "order": [
            {"story": w.ids[f"Story {n}"], "tip": tip_of(w, f"Story {n} subtask 2")} for n in (1, 2, 3)
        ],
    }


def test_a_title_piece_names_the_same_milestone_as_its_id():
    w = a_board(a_chain())

    assert milestone_preview(w, "orchestration") == milestone_preview(w)


@pytest.mark.parametrize("bound", [4, 3])
def test_a_milestone_preview_echoes_its_bound(bound):
    w = a_board(a_chain())

    answer = milestone_preview(w, max_concurrent=bound)

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (bound, [1, 1, 1])


def test_a_story_blocked_by_two_stories_previews_on_a_merged_base():
    w = a_board(story(1), story(2), story(3, subtasks=2, blocked_by=["Story 1", "Story 2"]))
    base = merged_base_of(w, "Story 3")

    with leaving_nothing(w):
        answer = milestone_preview(w)

    rows = rows_of(answer)
    assert (
        rows["Story 3"]["merged_from"], rows["Story 3"]["root"], rows["Story 3"]["subtasks"][0]["base"],
        "merged_from" in rows["Story 1"], "merged_from" in rows["Story 2"],
    ) == ([w.ids["Story 1"], w.ids["Story 2"]], base, base, False, False)


def a_chained_milestone() -> Wired:
    return a_board(a_chain())


def a_sibling_cycle() -> Wired:
    return a_board(a_chain(), story(4), story(5, blocked_by=["Story 4"]), cycle=("Story 4", "Story 5"))


def no_board() -> Wired:
    """The program over `REPO` with no board made, so that any read of the board is a `BoardError`."""
    return wired()


@pytest.mark.parametrize("given, needle, overrides, error, text", [
    pytest.param(a_chained_milestone, "Milestone 404", {}, MilestoneNotFoundError,
                 'no milestone card matching "Milestone 404"', id="unknown-milestone"),
    pytest.param(a_sibling_cycle, f"<{MILESTONE_TITLE}>", {}, CensusOrderError,
                 "cyclic blocked_by among siblings: <Story 4>, <Story 5>", id="sibling-cycle"),
    pytest.param(no_board, MILESTONE_TITLE, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0",
                 id="bound-zero"),
    pytest.param(no_board, MILESTONE_TITLE, {"root": Path("repo")}, ValueError,
                 "preflight needs an absolute root, got PosixPath('repo')", id="relative-root"),
    pytest.param(no_board, MILESTONE_TITLE, {}, BoardError, NO_BOARD, id="board-down"),
])
def test_a_milestone_preview_refusal_reads_and_writes_nothing(given, needle, overrides, error, text):
    w = given()

    with leaving_nothing(w), pytest.raises(error, match=re.escape(named(text, w))):
        milestone_preview(w, needle, **overrides)


def test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing():
    w = a_board(a_chain(), story(4, subtasks=0))

    with leaving_nothing(w), pytest.raises(CardShapeError) as caught:
        milestone_preview(w)

    assert str(caught.value) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, NO_SUBTASK_4), w)


def test_a_milestone_preview_names_every_misshapen_story_in_one_refusal():
    w = a_board(a_chain(), a_deep_story(4), story(5, subtasks=2, chained=False))

    with pytest.raises(CardShapeError) as caught:
        milestone_preview(w)

    assert str(caught.value) == named(
        shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_4, UNCHAINED_5), w,
    )


def a_story_cycle_beside_a_misshapen_story() -> Wired:
    return a_board(
        a_chain(), story(4, subtasks=2, chained=False), story(5), story(6, blocked_by=["Story 5"]),
        cycle=("Story 5", "Story 6"),
    )


def a_misshapen_story_whose_subtasks_cycle() -> Wired:
    return a_board(
        a_chain(), a_deep_story(4),
        [
            CardSeed("Story 4 subtask 2", parent="Story 4"),
            CardSeed("Story 4 subtask 3", parent="Story 4", blocked_by=["Story 4 subtask 2"]),
        ],
        cycle=("Story 4 subtask 2", "Story 4 subtask 3"),
    )


@pytest.mark.parametrize("given, stuck", [
    pytest.param(a_story_cycle_beside_a_misshapen_story, "<Story 5>, <Story 6>",
                 id="a story cycle beside a misshapen story"),
    pytest.param(a_misshapen_story_whose_subtasks_cycle, "<Story 4 subtask 2>, <Story 4 subtask 3>",
                 id="a misshapen story whose own subtasks cycle"),
])
def test_a_cycle_wins_over_a_misshapen_story(given, stuck):
    w = given()
    text = named(f"cyclic blocked_by among siblings: {stuck}", w)

    with leaving_nothing(w), pytest.raises(CensusOrderError, match=re.escape(text)):
        milestone_preview(w)


def two_stories(*others: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program with `Story A: rows`, open, and `Story S: cols`, the first of its three chained subtasks done, then
    the stories `others`, then the card `cycle[0]` blocked by the card `cycle[1]` too."""
    return a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE),
        CardSeed("a1: rows", parent="Story A: rows"),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE),
        CardSeed("s1: cols one", parent="Story S: cols", status="done"),
        CardSeed("s2: cols two", parent="Story S: cols", blocked_by=["s1: cols one"]),
        CardSeed("s3: cols three", parent="Story S: cols", blocked_by=["s2: cols two"]),
    ], *others, cycle=cycle)


def test_a_story_preview_shows_only_that_story_with_no_integrate():
    w = two_stories()
    selected = w.ids["Story S: cols"]

    with leaving_nothing(w):
        answer = a_story_preview(w)

    assert list(answer) == ["max_concurrent", "levels", "already_done", "integrate"]
    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": selected,
            "title": "Story S: cols",
            "root": "main",
            "subtasks": [
                subtask_row(w, "s2: cols two", tip_of(w, "s1: cols one")),
                subtask_row(w, "s3: cols three", tip_of(w, "s2: cols two")),
            ],
        }]}],
        "already_done": [{"kind": "subtask", "id": w.ids["s1: cols one"], "title": "s1: cols one", "story": selected}],
        "integrate": None,
    }


def a_blocked_story(blocker_status: str) -> Wired:
    """The program with the open `Story S: cols` blocked by `Story A: rows` of `blocker_status`, whose one subtask
    `a1: rows` is done when the story is and open otherwise."""
    return a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE, status=blocker_status),
        CardSeed("a1: rows", parent="Story A: rows", status="done" if blocker_status == "done" else None),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, blocked_by=["Story A: rows"]),
        CardSeed("s1: cols one", parent="Story S: cols"),
    ])


@pytest.mark.parametrize("blocker_status, tip_exists, rooted_on_tip, looked_up", [
    pytest.param("done", True, True, True, id="done-tip-local"),
    pytest.param("done", False, False, True, id="done-tip-gone"),
    pytest.param("canceled", True, False, False, id="canceled-blocker"),
])
def test_a_story_preview_roots_the_story_where_the_real_run_would(blocker_status, tip_exists, rooted_on_tip, looked_up):
    w = a_blocked_story(blocker_status)
    tip = tip_of(w, "a1: rows")
    if tip_exists:
        a_tip(tip)
    root = tip if rooted_on_tip else "main"
    checked = [tip] if looked_up and tip_exists else []

    with leaving_nothing(w, looked_up=[tip] if looked_up else [], checked=checked):
        answer = a_story_preview(w)

    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": w.ids["Story S: cols"],
            "title": "Story S: cols",
            "root": root,
            "subtasks": [subtask_row(w, "s1: cols one", root)],
        }]}],
        "already_done": [],
        "integrate": None,
    }


def test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers():
    w = a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE, status="done"),
        CardSeed("a1: rows", parent="Story A: rows", status="done"),
        CardSeed("Story B: cells", parent=MILESTONE_TITLE, status="done"),
        CardSeed("b1: cells", parent="Story B: cells", status="done"),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, blocked_by=["Story B: cells", "Story A: rows"]),
        CardSeed("s1: cols one", parent="Story S: cols"),
    ])
    tips = [tip_of(w, "a1: rows"), tip_of(w, "b1: cells")]
    for tip in tips:
        a_tip(tip)
    base = merged_base_of(w, "Story S: cols")

    with leaving_nothing(w, looked_up=tips, checked=tips):
        answer = a_story_preview(w)

    (level,) = answer["levels"]
    (row,) = level["stories"]
    assert (row["title"], row["root"], row["merged_from"], row["subtasks"][0]["base"], answer["already_done"]) == (
        "Story S: cols", base, [w.ids["Story A: rows"], w.ids["Story B: cells"]], base, [],
    )


@pytest.mark.parametrize("story_status, subtask_status, already_done", [
    pytest.param("todo", "done", True, id="todo-done"),
    pytest.param("done", "done", True, id="done-done"),
    pytest.param("canceled", "todo", False, id="canceled-todo"),
])
def test_a_story_with_nothing_to_run_previews_no_level(story_status, subtask_status, already_done):
    w = a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE, status=story_status),
        CardSeed("s1: cols one", parent="Story S: cols", status=subtask_status),
        CardSeed("s2: cols two", parent="Story S: cols", status=subtask_status, blocked_by=["s1: cols one"]),
    ])
    entry = {"kind": "story", "id": w.ids["Story S: cols"], "title": "Story S: cols"}

    with leaving_nothing(w):
        answer = a_story_preview(w)

    assert answer == {
        "max_concurrent": 1, "levels": [], "already_done": [entry] if already_done else [], "integrate": None,
    }


@pytest.mark.parametrize("preview", [
    pytest.param(lambda w: milestone_preview(w, "<Milestone 2>"), id="a milestone preview"),
    pytest.param(lambda w: a_story_preview(w, "<Story 2>"), id="a story preview"),
    pytest.param(board_preview, id="a board preview"),
])
def test_a_preview_refuses_an_open_blocker_in_another_milestone(preview):
    w = milestones(a_milestone(1), [
        CardSeed("Milestone 2"), CardSeed("Story D", parent="Milestone 2", status="done"),
        CardSeed("Story D subtask 1", parent="Story D", status="done"),
        CardSeed("Story 2", parent="Milestone 2", blocked_by=["Story D", "Story 1"]),
        CardSeed("Story 2 subtask 1", parent="Story 2"),
    ])
    a_tip(tip_of(w, "Story D subtask 1"))

    with leaving_nothing(w), pytest.raises(StoryBlockedError) as caught:
        preview(w)

    assert (caught.value.story_id, caught.value.blockers) == (w.ids["Story 2"], (w.ids["Story 1"],))


def test_a_story_preview_refuses_an_open_blocker_before_any_lookup():
    w = two_stories([
        CardSeed("Story T: cells", parent=MILESTONE_TITLE, blocked_by=["Story A: rows"]),
        CardSeed("t1: cells", parent="Story T: cells"),
    ])

    with leaving_nothing(w), pytest.raises(StoryBlockedError) as caught:
        a_story_preview(w, "<Story T: cells>")

    assert (caught.value.story_id, caught.value.blockers) == (w.ids["Story T: cells"], (w.ids["Story A: rows"],))


@pytest.mark.parametrize("needle, text", [
    pytest.param("no such story", 'no story card matching "no such story"', id="none"),
    pytest.param("Story", 'ambiguous story "Story"', id="several"),
    pytest.param(f"<{MILESTONE_TITLE}>", f'card "<{MILESTONE_TITLE}>" is a milestone, not a story', id="milestone"),
    pytest.param("orchestration", 'no story card matching "orchestration"', id="milestone title"),
    pytest.param("<s1: cols one>", 'card "<s1: cols one>" is a subtask, not a story', id="subtask"),
])
def test_a_story_preview_refuses_a_needle_that_is_not_one_story(needle, text):
    w = two_stories()

    with leaving_nothing(w), pytest.raises(StoryNotFoundError, match=re.escape(named(text, w))):
        a_story_preview(w, needle)


def test_a_story_preview_refuses_a_relative_root_before_reading_the_board():
    w = no_board()

    with leaving_nothing(w), pytest.raises(
        ValueError, match=re.escape("preflight needs an absolute root, got PosixPath('repo')"),
    ):
        a_story_preview(w, "Story S: cols", root=Path("repo"))


def test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone():
    w = two_stories(story(5), story(6, blocked_by=["Story 5"]), cycle=("Story 5", "Story 6"))
    text = named("cyclic blocked_by among siblings: <Story 5>, <Story 6>", w)

    with leaving_nothing(w), pytest.raises(CensusOrderError, match=re.escape(text)):
        a_story_preview(w)


def test_a_story_preview_refuses_a_misshapen_story_before_any_lookup():
    w = a_board(story(1, status="done"), a_deep_story(4, blocked_by=["Story 1"]))
    git(REPO, "branch", tip_of(w, "Story 1 subtask 1"), "main")

    with leaving_nothing(w), pytest.raises(CardShapeError) as caught:
        a_story_preview(w, "<Story 4>")

    assert str(caught.value) == named(shape_refusal(f"<{MILESTONE_TITLE}>", MILESTONE_TITLE, DEEP_4), w)


def test_a_story_preview_ignores_a_misshapen_sibling():
    w = two_stories()
    expected = a_story_preview(w)
    added(w, story(4, subtasks=0))

    assert a_story_preview(w) == expected
    with pytest.raises(CardShapeError):
        milestone_preview(w)


def test_a_story_preview_lets_a_failed_lookup_propagate():
    w = a_blocked_story("done")
    tip = tip_of(w, "a1: rows")
    text = failed_lookup(w, tip)

    with leaving_nothing(w, looked_up=[tip]), pytest.raises(WorkflowStepError) as caught:
        a_story_preview(w)

    assert str(caught.value) == text


def stem_of(w: Wired, n: int) -> str:
    """The branch prefix a board run derives for `Milestone <n>` when none is given."""
    title = f"Milestone {n}"
    return DERIVED(CardNode(id=w.ids[title], title=title, status="todo"))


def milestone_entry(w: Wired, n: int, prefix: str, base: str, max_concurrent: int = 4) -> dict[str, Any]:
    """The entry a board preview gives `Milestone <n>` under `prefix` on `base`."""
    title = f"Milestone {n}"
    tree = w.app.ports.runs.board.tree(w.ids[title], repo_dir=REPO)
    return {
        "milestone_id": w.ids[title],
        "title": title,
        "branch_prefix": prefix,
        "base_branch": base,
        "plan": dry_run_payload(
            flatten_milestone(tree).stories, repo_dir=REPO, branch_prefix=prefix, base_branch=base,
            max_concurrent=max_concurrent,
        ),
    }


def milestone_ids(answer: dict[str, Any]) -> list[list[str]]:
    """The ids of the milestones of each level of `answer`."""
    return [[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]]


def keys_anywhere(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for each in value.values() for key in keys_anywhere(each)}
    if isinstance(value, list):
        return {key for each in value for key in keys_anywhere(each)}
    return set()


def test_a_board_preview_shows_every_open_milestone_by_level():
    w = milestones(a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]))

    with leaving_nothing(w):
        answer = board_preview(w)

    assert answer == {
        "board": True,
        "max_concurrent": 4,
        "levels": [
            {"level": 0, "milestones": [milestone_entry(w, 1, stem_of(w, 1), "main")]},
            {"level": 1, "milestones": [milestone_entry(w, 2, stem_of(w, 2), f"{stem_of(w, 1)}-integrate")]},
        ],
    }
    assert (
        list(answer), [list(level) for level in answer["levels"]],
        [list(entry) for level in answer["levels"] for entry in level["milestones"]],
        {"ok", "run_id"} & keys_anywhere(answer),
    ) == (
        ["board", "max_concurrent", "levels"], [["level", "milestones"]] * 2,
        [["milestone_id", "title", "branch_prefix", "base_branch", "plan"]] * 2,
        set(),
    )


def test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones():
    w = milestones(
        a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]),
        a_milestone(3, blocked_by=["Milestone 2"]),
    )
    second = f"sprint9-{stem_of(w, 2)}"

    with leaving_nothing(w, looked_up=[f"sprint9-{stem_of(w, 1)}-integrate"], clock_reads=LIVE_READ):
        answer = board_preview(w, branch_prefix_of=SPRINT, max_concurrent=2)

    assert answer == {
        "board": True,
        "max_concurrent": 2,
        "levels": [
            {"level": 0, "milestones": [milestone_entry(w, 2, second, "main", 2)]},
            {"level": 1, "milestones": [
                milestone_entry(w, 3, f"sprint9-{stem_of(w, 3)}", f"{second}-integrate", 2),
            ]},
        ],
    }


def test_an_empty_board_previews_no_levels():
    w = wired(initialized=True)

    with leaving_nothing(w):
        answer = board_preview(w)

    assert answer == {"board": True, "max_concurrent": 4, "levels": []}


def test_independent_milestones_preview_on_the_base_branch():
    w = milestones(a_milestone(1), a_milestone(2))

    with leaving_nothing(w):
        answer = board_preview(w)

    assert [[entry["base_branch"] for entry in level["milestones"]] for level in answer["levels"]] == [["main", "main"]]


@pytest.mark.parametrize("prefix_of, given_prefix", [
    pytest.param(DERIVED, "", id="derived-prefix"),
    pytest.param(SPRINT, "sprint9-", id="given-prefix"),
])
def test_a_milestone_previews_on_its_open_blockers_integrate_branch(prefix_of, given_prefix):
    w = milestones(a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]))
    base = f"{given_prefix}{stem_of(w, 1)}-integrate"

    with leaving_nothing(w):
        answer = board_preview(w, branch_prefix_of=prefix_of)

    (entry,) = answer["levels"][1]["milestones"]
    (row,) = entry["plan"]["levels"][0]["stories"]
    assert (entry["base_branch"], row["root"], row["subtasks"][0]["base"]) == (base, base, base)


@pytest.mark.parametrize("present", [
    pytest.param(True, id="branch-kept"),
    pytest.param(False, id="branch-gone"),
])
def test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally(present):
    w = milestones(a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]))
    branch = f"{stem_of(w, 1)}-integrate"
    if present:
        git(REPO, "branch", branch, "main")

    with leaving_nothing(w, looked_up=[branch], clock_reads=LIVE_READ):
        answer = board_preview(w)

    assert answer["levels"][0]["milestones"][0]["base_branch"] == (branch if present else "main")


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_landed_blocker_is_never_looked_up(status):
    w = milestones(a_milestone(1, status=status), a_milestone(2, blocked_by=["Milestone 1"]))
    git(REPO, "branch", f"{stem_of(w, 1)}-integrate", "main")

    with leaving_nothing(w):
        answer = board_preview(w)

    assert (milestone_ids(answer), answer["levels"][0]["milestones"][0]["base_branch"]) == (
        [[w.ids["Milestone 2"]]], "main",
    )


def test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base():
    w = milestones(
        a_milestone(1), a_milestone(2, status="merged"),
        a_milestone(3, blocked_by=["Milestone 1", "Milestone 2", "Story 1"]),
    )

    with leaving_nothing(w):
        answer = board_preview(w)

    bases = {entry["title"]: entry["base_branch"] for level in answer["levels"] for entry in level["milestones"]}
    assert bases == {"Milestone 1": "main", "Milestone 3": f"{stem_of(w, 1)}-integrate"}


def a_milestone_cycle() -> Wired:
    return milestones(
        a_milestone(1), a_milestone(2, blocked_by=["Milestone 1"]), cycle=("Milestone 1", "Milestone 2"),
    )


def a_non_uuid_milestone() -> Wired:
    return under_id(milestones(a_milestone(1)), "Milestone 1", "not-a-uuid")


def a_shared_derived_prefix() -> Wired:
    return milestones(a_milestone("twin"), a_milestone("Twin"), uuids=())


def two_open_blockers() -> Wired:
    return milestones(a_milestone(1), a_milestone(2), a_milestone(3, blocked_by=["Milestone 1", "Milestone 2"]))


def a_blocker_sharing_a_prefix() -> Wired:
    return milestones(a_milestone("twin", status="done"), a_milestone("Twin", blocked_by=["Milestone twin"]), uuids=())


def a_misshapen_milestone() -> Wired:
    return milestones(a_milestone(5), [CardSeed("Story 5 subtask 2", parent="Story 5")])


@pytest.mark.parametrize("given, overrides, error, text, reads", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError,
                 "dependency cycle among milestones #<Milestone 1>, #<Milestone 2>", 0, id="milestone-cycle"),
    pytest.param(a_non_uuid_milestone, {}, ValueError, "not a card id: 'not-a-uuid'", 0, id="non-uuid-milestone"),
    pytest.param(a_shared_derived_prefix, {}, ValueError,
                 "milestones <Milestone twin> and <Milestone Twin> share the branch prefix 'milestone-twin-00000000'", 0,
                 id="shared-derived-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", 0, id="two-open-blockers"),
    pytest.param(a_blocker_sharing_a_prefix, {}, ValueError,
                 "milestones <Milestone Twin> and <Milestone twin> share the branch prefix 'milestone-twin-00000000'",
                 LIVE_READ, id="blocker-shares-a-prefix"),
    pytest.param(no_board, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0", 0,
                 id="bound-zero"),
    pytest.param(no_board, {"base_branch": ""}, ValueError, "a board run needs a base branch", 0, id="blank-base"),
    pytest.param(a_misshapen_milestone, {}, CardShapeError,
                 shape_refusal("<Milestone 5>", "Milestone 5", UNCHAINED_5), 0, id="misshapen-milestone"),
])
def test_a_board_preview_refusal_writes_nothing(given, overrides, error, text, reads):
    w = given()

    with leaving_nothing(w, clock_reads=reads), pytest.raises(error, match=re.escape(named(text, w))):
        board_preview(w, **overrides)


def test_a_board_preview_lets_a_failed_lookup_propagate():
    w = milestones(a_milestone(1, status="done"), a_milestone(2, blocked_by=["Milestone 1"]))
    branch = f"{stem_of(w, 1)}-integrate"
    text = failed_lookup(w, branch)

    with leaving_nothing(w, looked_up=[branch], clock_reads=LIVE_READ), pytest.raises(WorkflowStepError) as caught:
        board_preview(w)

    assert str(caught.value) == text


def test_a_board_preview_checks_no_claim():
    w = milestones(a_milestone(1))
    records = w.app.ports.runs.records
    records.locate(REPO)
    with records.hold(OTHER_RUN, [card_claim(w.ids["Milestone 1"])]) as token:
        records.hand_off(token)

    with leaving_nothing(w):
        answer = board_preview(w)

    assert milestone_ids(answer) == [[w.ids["Milestone 1"]]]
    with pytest.raises(ClaimedError):
        w.board_preflights().preflight(root=REPO, base_branch="main", branch_prefix_of=DERIVED)
