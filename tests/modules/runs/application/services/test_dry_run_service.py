import json
import re
import sqlite3
from collections.abc import Iterator, Sequence
from contextlib import closing, contextmanager
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.edges import DATA, REPO, SANDBOX
from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.application.wired import SPREAD_UUIDS, CardSeed, Wired, blocked_into_a_cycle, git, wired
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.census import SubtaskPlan
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CardShapeError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.published import CardNode

S1, S2, S3 = a_plan_id(1), a_plan_id(2), a_plan_id(3)
M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
NOTHING_WRITTEN = ([], [], 0)
SPRINT = board_prefix_of("sprint9")
DERIVED = board_prefix_of(None)
TRACE = SANDBOX / "git-trace.json"
NO_BOARD = f"no registered project at or above {REPO}; run `unlit init` there"
NO_SUBTASK_4 = 'story "Story 4" (<Story 4>) has no subtask'
DEEP_4 = (
    'card "Story 4 deep card" (<Story 4 deep card>) sits under subtask "Story 4 subtask 1" (<Story 4 subtask 1>)'
)
UNCHAINED_5 = (
    'subtask "Story 5 subtask 2" (<Story 5 subtask 2>) of story "Story 5" (<Story 5>) is not blocked by'
    ' "Story 5 subtask 1" (<Story 5 subtask 1>), the subtask before it'
)


def journal_names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


def behind(rig: Rig) -> tuple[list, list[str], int]:
    return rig.board.board.writes, [name for name in journal_names(rig) if name != "ref_exists"], rig.clock.reads


def lookups(rig: Rig) -> list[tuple]:
    return [entry[1:] for entry in rig.journal if entry[0] == "ref_exists"]


def story_preview(rig: Rig, story: str = S2, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return rig.dry_runs().story(story, **given)


def board_preview(rig: Rig, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
    given.update(overrides)
    return rig.dry_runs().board(**given)


def seed_story_board(board: FakeBoardPort) -> None:
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11))
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2)
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status="done")
    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), blocked_by=[a_plan_id(21)])
    board.add_card("s3: cols three", parent_id=S2, card_id=a_plan_id(23), blocked_by=[a_plan_id(22)])


def a_story_rig() -> Rig:
    rig = a_bare_rig()
    seed_story_board(rig.board.board)
    return rig


def a_story_behind(rig: Rig, blocker_status: str) -> str:
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status=blocker_status)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done" if blocker_status == "done" else "todo")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, blocked_by=[S1])
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21))
    return branch_of(board, a_plan_id(11))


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


def a_deep_story(n: int) -> list[CardSeed]:
    """The seeds of `Story <n>` with one subtask and a card `Story <n> deep card` under that subtask."""
    return [*story(n), CardSeed(f"Story {n} deep card", parent=f"Story {n} subtask 1")]


def a_chain() -> list[CardSeed]:
    """The seeds of three open stories of two subtasks, each story blocked by the one before it."""
    return [
        *story(1, subtasks=2), *story(2, subtasks=2, blocked_by=["Story 1"]),
        *story(3, subtasks=2, blocked_by=["Story 2"]),
    ]


def a_board(*stories: list[CardSeed], cycle: tuple[str, str] | None = None) -> Wired:
    """The program over `REPO` with `MILESTONE_TITLE` and `stories` on its board, every card with its own short id, then
    the card `cycle[0]` blocked by the card `cycle[1]` too."""
    w = wired(cards=[CardSeed(MILESTONE_TITLE), *(seed for seeds in stories for seed in seeds)], uuids=SPREAD_UUIDS)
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
    """What a preview could have left: every row of `stored()`, the repository's refs, the agents launched and the
    commands run."""
    return stored(), git(REPO, "for-each-ref"), list(w.agent.launches), list(w.fakes.commands.calls)


@contextmanager
def leaving_nothing(w: Wired, *, looked_up: Sequence[str] = ()) -> Iterator[None]:
    """The block must leave `w`'s trail as it was, read no clock, and run no `git` but one lookup of each branch of
    `looked_up`, in order."""
    before, reads = trail(w), w.fakes.clock.reads
    with traced() as started:
        yield
    assert (started, w.fakes.clock.reads - reads) == ([lookup(branch) for branch in looked_up], 0)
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


def two_stories() -> Wired:
    """The program with `Story A: rows`, open, and `Story S: cols`, the first of its three chained subtasks done."""
    return a_board([
        CardSeed("Story A: rows", parent=MILESTONE_TITLE),
        CardSeed("a1: rows", parent="Story A: rows"),
        CardSeed("Story S: cols", parent=MILESTONE_TITLE),
        CardSeed("s1: cols one", parent="Story S: cols", status="done"),
        CardSeed("s2: cols two", parent="Story S: cols", blocked_by=["s1: cols one"]),
        CardSeed("s3: cols three", parent="Story S: cols", blocked_by=["s2: cols two"]),
    ])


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
        git(REPO, "branch", tip, "main")
    root = tip if rooted_on_tip else "main"

    with leaving_nothing(w, looked_up=[tip] if looked_up else []):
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
        git(REPO, "branch", tip, "main")
    base = merged_base_of(w, "Story S: cols")

    with leaving_nothing(w, looked_up=tips):
        answer = a_story_preview(w)

    (level,) = answer["levels"]
    (row,) = level["stories"]
    assert (row["title"], row["root"], row["merged_from"], row["subtasks"][0]["base"], answer["already_done"]) == (
        "Story S: cols", base, [w.ids["Story A: rows"], w.ids["Story B: cells"]], base, [],
    )


@pytest.mark.parametrize("story_status, subtask_status, already_done", [
    pytest.param("todo", "done", [{"kind": "story", "id": S2, "title": "Story S: cols"}], id="todo-done"),
    pytest.param("done", "done", [{"kind": "story", "id": S2, "title": "Story S: cols"}], id="done-done"),
    pytest.param("canceled", "todo", [], id="canceled-todo"),
])
def test_a_story_with_nothing_to_run_previews_no_level(story_status, subtask_status, already_done):
    rig = a_bare_rig()
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, status=story_status)
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status=subtask_status)
    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), status=subtask_status, blocked_by=[a_plan_id(21)])

    answer = story_preview(rig)

    assert (answer, behind(rig)) == (
        {"max_concurrent": 1, "levels": [], "already_done": already_done, "integrate": None}, NOTHING_WRITTEN,
    )


def test_a_story_preview_refuses_an_open_blocker_before_any_lookup():
    rig = a_story_rig()
    rig.board.board.add_card("Story T: cells", parent_id=MILESTONE, card_id=S3, blocked_by=[S1])
    rig.board.board.add_card("t1: cells", parent_id=S3, card_id=a_plan_id(31))

    with pytest.raises(StoryBlockedError) as caught:
        story_preview(rig, S3)

    assert (caught.value.story_id, caught.value.blockers, rig.journal, behind(rig)) == (
        S3, (S1,), [], NOTHING_WRITTEN,
    )


@pytest.mark.parametrize("needle", [
    pytest.param("no such story", id="none"),
    pytest.param("Story", id="several"),
    pytest.param(MILESTONE, id="milestone"),
    pytest.param("orchestration", id="milestone title"),
    pytest.param(a_plan_id(21), id="subtask"),
])
def test_a_story_preview_refuses_a_needle_that_is_not_one_story(needle):
    rig = a_story_rig()

    with pytest.raises(StoryNotFoundError):
        story_preview(rig, needle)

    assert (rig.board.board.calls, rig.journal, behind(rig)) == ([("roots", False)], [], NOTHING_WRITTEN)


def test_a_story_preview_refuses_a_relative_root_before_reading_the_board():
    rig = a_story_rig()

    with pytest.raises(ValueError, match=re.escape("preflight needs an absolute root, got PosixPath('repo')")):
        story_preview(rig, root=Path("repo"))

    assert (rig.board.board.calls, rig.journal, behind(rig)) == ([], [], NOTHING_WRITTEN)


def test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone():
    rig = a_story_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 5, blocked_by=[a_plan_id(6)])
    seed_story(board, MILESTONE, 6, blocked_by=[a_plan_id(5)])

    with pytest.raises(CensusOrderError, match=re.escape(f"{a_plan_id(5)}, {a_plan_id(6)}")):
        story_preview(rig)

    assert (rig.journal, behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_story_preview_refuses_a_misshapen_story_before_any_lookup():
    rig = a_bare_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story = seed_misshapen_story(board, MILESTONE, 2, "deep card", blocked_by=[blocker])
    rig.steps.refs[f"refs/heads/{branch_of(board, b1)}"] = True

    with pytest.raises(CardShapeError) as caught:
        story_preview(rig, story)

    assert (str(caught.value), rig.journal, behind(rig)) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(2, "deep card")), [], NOTHING_WRITTEN,
    )


def test_a_story_preview_ignores_a_misshapen_sibling():
    expected = story_preview(a_story_rig())
    rig = a_story_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 5, "no subtask")

    assert story_preview(rig) == expected


def test_a_story_preview_lets_a_failed_lookup_propagate():
    rig = a_bare_rig()
    tip = a_story_behind(rig, "done")
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.steps.refs[f"refs/heads/{tip}"] = failure

    with pytest.raises(WorkflowStepError) as caught:
        story_preview(rig)

    assert (caught.value is failure, lookups(rig), behind(rig)) == (
        True, [(ROOT, f"refs/heads/{tip}")], NOTHING_WRITTEN,
    )


def stem_of(n: int, title: str | None = None) -> str:
    return DERIVED(CardNode(id=a_plan_id(n), title=f"Milestone {n}" if title is None else title, status="todo"))


def expected_entry(
    rig: Rig, n: int, prefix: str, base: str, max_concurrent: int = 4,
) -> dict[str, Any]:
    tree = rig.board.tree(a_plan_id(n), repo_dir=ROOT)
    return {
        "milestone_id": a_plan_id(n),
        "title": f"Milestone {n}",
        "branch_prefix": prefix,
        "base_branch": base,
        "plan": dry_run_payload(
            flatten_milestone(tree).stories, repo_dir=ROOT, branch_prefix=prefix, base_branch=base,
            max_concurrent=max_concurrent,
        ),
    }


def keys_anywhere(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for each in value.values() for key in keys_anywhere(each)}
    if isinstance(value, list):
        return {key for each in value for key in keys_anywhere(each)}
    return set()


def test_a_board_preview_shows_every_open_milestone_by_level():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig)

    assert answer == {
        "board": True,
        "max_concurrent": 4,
        "levels": [
            {"level": 0, "milestones": [expected_entry(rig, 901, stem_of(901), "main")]},
            {"level": 1, "milestones": [expected_entry(rig, 902, stem_of(902), f"{stem_of(901)}-integrate")]},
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
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(902,))
    done_branch = f"sprint9-{stem_of(901)}-integrate"
    rig.steps.refs[f"refs/heads/{done_branch}"] = False
    second = f"sprint9-{stem_of(902)}"

    answer = board_preview(rig, branch_prefix_of=SPRINT, max_concurrent=2)

    assert answer == {
        "board": True,
        "max_concurrent": 2,
        "levels": [
            {"level": 0, "milestones": [expected_entry(rig, 902, second, "main", 2)]},
            {"level": 1, "milestones": [
                expected_entry(rig, 903, f"sprint9-{stem_of(903)}", f"{second}-integrate", 2),
            ]},
        ],
    }
    assert (lookups(rig), behind(rig)) == ([(ROOT, f"refs/heads/{done_branch}")], NOTHING_WRITTEN)


def test_an_empty_board_previews_no_levels():
    rig = a_bare_rig()

    assert (board_preview(rig), lookups(rig), behind(rig)) == (
        {"board": True, "max_concurrent": 4, "levels": []}, [], NOTHING_WRITTEN,
    )


def test_independent_milestones_preview_on_the_base_branch():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)

    answer = board_preview(rig)

    assert (
        [[entry["base_branch"] for entry in level["milestones"]] for level in answer["levels"]], lookups(rig),
    ) == ([["main", "main"]], [])


@pytest.mark.parametrize("prefix_of, blocker_prefix", [
    pytest.param(DERIVED, stem_of(901), id="derived-prefix"),
    pytest.param(SPRINT, f"sprint9-{stem_of(901)}", id="given-prefix"),
])
def test_a_milestone_previews_on_its_open_blockers_integrate_branch(prefix_of, blocker_prefix):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig, branch_prefix_of=prefix_of)

    (entry,) = answer["levels"][1]["milestones"]
    (row,) = entry["plan"]["levels"][0]["stories"]
    assert (entry["base_branch"], row["root"], row["subtasks"][0]["base"], lookups(rig)) == (
        f"{blocker_prefix}-integrate", f"{blocker_prefix}-integrate", f"{blocker_prefix}-integrate", [],
    )


@pytest.mark.parametrize("present, base", [
    pytest.param(True, f"{stem_of(901)}-integrate", id="branch-kept"),
    pytest.param(False, "main", id="branch-gone"),
])
def test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally(present, base):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    rig.steps.refs[f"refs/heads/{stem_of(901)}-integrate"] = present

    answer = board_preview(rig)

    assert (answer["levels"][0]["milestones"][0]["base_branch"], lookups(rig)) == (
        base, [(ROOT, f"refs/heads/{stem_of(901)}-integrate")],
    )


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_landed_blocker_is_never_looked_up(status):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status=status)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig)

    assert ([[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]],
            answer["levels"][0]["milestones"][0]["base_branch"], lookups(rig)) == ([[M2]], "main", [])


def test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, status="merged")
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902, 99))

    answer = board_preview(rig)

    entries = {entry["milestone_id"]: entry for level in answer["levels"] for entry in level["milestones"]}
    assert (set(entries), entries[M1]["base_branch"], entries[M3]["base_branch"], lookups(rig)) == (
        {M1, M3}, "main", f"{stem_of(901)}-integrate", [],
    )


def seed_milestone_card(rig: Rig, card_id: str, title: str, story: int, **fields: Any) -> None:
    status = fields.get("status", "todo")
    rig.board.board.add_card(title, card_id=card_id, **fields)
    seed_story(rig.board.board, card_id, story, status="done" if status == "done" else "todo")


TWIN = "00000385-0000-4000-8000-000000000001"


def a_milestone_cycle(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51, blocked_by=(902,))
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))


def a_non_uuid_milestone(rig: Rig) -> None:
    seed_milestone_card(rig, "not-a-uuid", "Milestone x", 51)


def a_shared_derived_prefix(rig: Rig) -> None:
    seed_milestone_card(rig, M1, "Milestone twin", 51)
    seed_milestone_card(rig, TWIN, "Milestone twin", 52)


def two_open_blockers(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902))


def a_blocker_sharing_a_prefix(rig: Rig) -> None:
    seed_milestone_card(rig, M1, "Milestone twin", 51, status="done")
    seed_milestone_card(rig, TWIN, "Milestone twin", 52, blocked_by=[M1])


def one_milestone(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51)


def a_misshapen_milestone(rig: Rig) -> None:
    seed_misshapen_board_milestone(rig.board.board, 901, 51, "unchained")


@pytest.mark.parametrize("seed, overrides, error, match", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError, "dependency cycle among milestones", id="milestone-cycle"),
    pytest.param(a_non_uuid_milestone, {}, ValueError, "not a card id: 'not-a-uuid'", id="non-uuid-milestone"),
    pytest.param(a_shared_derived_prefix, {}, ValueError, "share the branch prefix", id="shared-derived-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two-open-blockers"),
    pytest.param(a_blocker_sharing_a_prefix, {}, ValueError, "share the branch prefix", id="blocker-shares-a-prefix"),
    pytest.param(one_milestone, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0",
                 id="bound-zero"),
    pytest.param(one_milestone, {"base_branch": ""}, ValueError, "a board run needs a base branch", id="blank-base"),
    pytest.param(a_misshapen_milestone, {}, CardShapeError,
                 shape_refusal(M1, "Milestone 901", shape_problem(51, "unchained")), id="misshapen-milestone"),
])
def test_a_board_preview_refusal_writes_nothing(seed, overrides, error, match):
    rig = a_bare_rig()
    seed(rig)

    with pytest.raises(error, match=re.escape(match)):
        board_preview(rig, **overrides)

    assert (rig.journal, behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_board_preview_lets_a_failed_lookup_propagate():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.steps.refs[f"refs/heads/{stem_of(901)}-integrate"] = failure

    with pytest.raises(WorkflowStepError) as caught:
        board_preview(rig)

    assert (caught.value is failure, lookups(rig), behind(rig)) == (
        True, [(ROOT, f"refs/heads/{stem_of(901)}-integrate")], NOTHING_WRITTEN,
    )


def test_a_board_preview_checks_no_claim():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    rig.records.claims = (
        ClaimHolder(key=f"card:{M1}", run_id="20260930T075900Z-0000beef", pid=4242, host="box",
                    heartbeat_at=NOW - timedelta(seconds=12)),
    )

    answer = board_preview(rig)

    assert ([[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]], behind(rig)) == (
        [[M1]], NOTHING_WRITTEN,
    )
