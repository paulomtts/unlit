import re
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    SHAPES,
    branch_of,
    seed_board_milestone,
    seed_misshapen_board_milestone,
    seed_misshapen_story,
    seed_story,
    shape_problem,
    shape_refusal,
)
from tests.modules.runs.application.services.story_rig import NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.worktree_path import worktree_for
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


def journal_names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


def behind(rig: Rig) -> tuple[list, list[str], int]:
    return rig.board.board.writes, [name for name in journal_names(rig) if name != "ref_exists"], rig.clock.reads


def lookups(rig: Rig) -> list[tuple]:
    return [entry[1:] for entry in rig.journal if entry[0] == "ref_exists"]


def milestone_preview(rig: Rig, milestone: str = MILESTONE, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 4}
    given.update(overrides)
    return rig.dry_runs().milestone(milestone, **given)


def story_preview(rig: Rig, story: str = S2, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return rig.dry_runs().story(story, **given)


def board_preview(rig: Rig, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
    given.update(overrides)
    return rig.dry_runs().board(**given)


def a_chain_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(rig.board.board, MILESTONE, 3, subtasks=2, blocked_by=[S2])
    return rig


def rows_of(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["story"]: row for level in answer["levels"] for row in level["stories"]}


def stories_by_level(answer: dict[str, Any]) -> list[list[str]]:
    return [[row["story"] for row in level["stories"]] for level in answer["levels"]]


def test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip():
    rig = a_chain_rig()
    board = rig.board.board

    def subtask(card_id: str, base: str) -> dict[str, str]:
        card = board.cards[card_id]
        return {"id": card_id, "title": card.title, "status": "todo", "branch": branch_of(board, card_id), "base": base}

    answer = milestone_preview(rig)

    assert (list(answer), stories_by_level(answer), [level["concurrent"] for level in answer["levels"]]) == (
        ["max_concurrent", "levels", "already_done", "integrate"], [[S1], [S2], [S3]], [1, 1, 1],
    )
    assert [row for level in answer["levels"] for row in level["stories"]] == [
        {"story": S1, "title": "Story 1", "root": "main", "subtasks": [
            subtask(a_plan_id(11), "main"), subtask(a_plan_id(12), branch_of(board, a_plan_id(11))),
        ]},
        {"story": S2, "title": "Story 2", "root": branch_of(board, a_plan_id(12)), "subtasks": [
            subtask(a_plan_id(21), branch_of(board, a_plan_id(12))), subtask(a_plan_id(22), branch_of(board, a_plan_id(21))),
        ]},
        {"story": S3, "title": "Story 3", "root": branch_of(board, a_plan_id(22)), "subtasks": [
            subtask(a_plan_id(31), branch_of(board, a_plan_id(22))), subtask(a_plan_id(32), branch_of(board, a_plan_id(31))),
        ]},
    ]
    assert (answer["already_done"], lookups(rig), behind(rig)) == ([], [], NOTHING_WRITTEN)


def test_done_work_is_already_done_and_still_anchors_the_stack():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S2])
    board.cards[a_plan_id(21)].status = "done"

    answer = milestone_preview(rig)

    rows = rows_of(answer)
    assert (
        answer["already_done"], stories_by_level(answer), rows[S2]["root"],
        [each["id"] for each in rows[S2]["subtasks"]], [each["base"] for each in rows[S2]["subtasks"]], rows[S3]["root"],
    ) == (
        [
            {"kind": "story", "id": S1, "title": "Story 1"},
            {"kind": "subtask", "id": a_plan_id(21), "title": "Story 2 subtask 1", "story": S2},
        ],
        [[S2], [S3]],
        branch_of(board, a_plan_id(12)),
        [a_plan_id(22)],
        [branch_of(board, a_plan_id(21))],
        branch_of(board, a_plan_id(22)),
    )
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_milestone_preview_shows_the_integrate_plan_over_every_story():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S2])

    answer = milestone_preview(rig)

    assert answer["integrate"] == {
        "branch": "m3-integrate",
        "worktree": str(worktree_for(ROOT, "m3-integrate")),
        "order": [
            {"story": S1, "tip": branch_of(board, a_plan_id(12))},
            {"story": S2, "tip": branch_of(board, a_plan_id(22))},
            {"story": S3, "tip": branch_of(board, a_plan_id(32))},
        ],
    }
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_title_piece_names_the_same_milestone_as_its_id():
    rig = a_chain_rig()

    assert milestone_preview(rig, "orchestration") == milestone_preview(rig, MILESTONE)


@pytest.mark.parametrize("bound", [4, 3])
def test_a_milestone_preview_echoes_its_bound(bound):
    rig = a_chain_rig()

    answer = milestone_preview(rig, max_concurrent=bound)

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (bound, [1, 1, 1])


def test_a_story_blocked_by_two_stories_previews_on_a_merged_base():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1)
    seed_story(board, MILESTONE, 2)
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S1, S2])

    answer = milestone_preview(rig)

    rows = rows_of(answer)
    assert (
        rows[S3]["merged_from"], rows[S3]["root"], rows[S3]["subtasks"][0]["base"],
        "merged_from" in rows[S1], "merged_from" in rows[S2],
    ) == ([S1, S2], "m3/base-00000003", "m3/base-00000003", False, False)
    assert behind(rig) == NOTHING_WRITTEN


def a_sibling_cycle(rig: Rig) -> None:
    seed_story(rig.board.board, MILESTONE, 4, blocked_by=[a_plan_id(5)])
    seed_story(rig.board.board, MILESTONE, 5, blocked_by=[a_plan_id(4)])


def a_board_down(rig: Rig) -> None:
    rig.board.down = True


def nothing(rig: Rig) -> None:
    return None


@pytest.mark.parametrize("seed, needle, overrides, error, match, calls", [
    pytest.param(nothing, "Milestone 404", {}, MilestoneNotFoundError, 'no milestone card matching "Milestone 404"',
                 [("roots", False)], id="unknown-milestone"),
    pytest.param(a_sibling_cycle, MILESTONE, {}, CensusOrderError, f"cyclic blocked_by among siblings: {a_plan_id(4)}, {a_plan_id(5)}",
                 [("roots", False), ("tree", False)], id="sibling-cycle"),
    pytest.param(nothing, MILESTONE, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0", [],
                 id="bound-zero"),
    pytest.param(nothing, MILESTONE, {"root": Path("repo")}, ValueError,
                 "preflight needs an absolute root, got PosixPath('repo')", [], id="relative-root"),
    pytest.param(a_board_down, MILESTONE, {}, BoardError, "the board is down", [], id="board-down"),
])
def test_a_milestone_preview_refusal_reads_and_writes_nothing(seed, needle, overrides, error, match, calls):
    rig = a_chain_rig()
    seed(rig)

    with pytest.raises(error, match=re.escape(match)):
        milestone_preview(rig, needle, **overrides)

    assert (rig.board.board.calls, lookups(rig), behind(rig)) == (calls, [], NOTHING_WRITTEN)


@pytest.mark.parametrize("shape", SHAPES)
def test_a_milestone_preview_refuses_a_misshapen_milestone_reading_and_writing_nothing(shape):
    rig = a_chain_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 4, shape)

    with pytest.raises(CardShapeError) as caught:
        milestone_preview(rig)

    assert (str(caught.value), rig.board.board.calls, lookups(rig), behind(rig)) == (
        shape_refusal(MILESTONE, MILESTONE_TITLE, shape_problem(4, shape)),
        [("roots", False), ("tree", False)],
        [],
        NOTHING_WRITTEN,
    )


def test_a_milestone_preview_names_every_misshapen_story_in_one_refusal():
    rig = a_chain_rig()
    seed_misshapen_story(rig.board.board, MILESTONE, 4, "deep card")
    seed_misshapen_story(rig.board.board, MILESTONE, 5, "unchained")

    with pytest.raises(CardShapeError) as caught:
        milestone_preview(rig)

    assert str(caught.value) == shape_refusal(
        MILESTONE, MILESTONE_TITLE, shape_problem(4, "deep card"), shape_problem(5, "unchained"),
    )


def a_story_cycle_beside_a_misshapen_story(board: FakeBoardPort) -> None:
    seed_misshapen_story(board, MILESTONE, 4, "unchained")
    seed_story(board, MILESTONE, 5, blocked_by=[a_plan_id(6)])
    seed_story(board, MILESTONE, 6, blocked_by=[a_plan_id(5)])


def a_misshapen_story_whose_subtasks_cycle(board: FakeBoardPort) -> None:
    story = seed_misshapen_story(board, MILESTONE, 4, "deep card")
    board.add_card("Story 4 subtask 2", parent_id=story, card_id=a_plan_id(42), blocked_by=[a_plan_id(43)])
    board.add_card("Story 4 subtask 3", parent_id=story, card_id=a_plan_id(43), blocked_by=[a_plan_id(42)])


@pytest.mark.parametrize("seed, stuck", [
    pytest.param(a_story_cycle_beside_a_misshapen_story, f"{a_plan_id(5)}, {a_plan_id(6)}",
                 id="a story cycle beside a misshapen story"),
    pytest.param(a_misshapen_story_whose_subtasks_cycle, f"{a_plan_id(42)}, {a_plan_id(43)}",
                 id="a misshapen story whose own subtasks cycle"),
])
def test_a_cycle_wins_over_a_misshapen_story(seed, stuck):
    rig = a_chain_rig()
    seed(rig.board.board)

    with pytest.raises(CensusOrderError, match=re.escape(f"cyclic blocked_by among siblings: {stuck}")):
        milestone_preview(rig)

    assert (rig.board.board.calls, lookups(rig), behind(rig)) == (
        [("roots", False), ("tree", False)], [], NOTHING_WRITTEN,
    )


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


def test_a_story_preview_shows_only_that_story_with_no_integrate():
    rig = a_story_rig()
    board = rig.board.board

    answer = story_preview(rig)

    assert list(answer) == ["max_concurrent", "levels", "already_done", "integrate"]
    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": S2,
            "title": "Story S: cols",
            "root": "main",
            "subtasks": [
                {"id": a_plan_id(22), "title": "s2: cols two", "status": "todo",
                 "branch": branch_of(board, a_plan_id(22)), "base": branch_of(board, a_plan_id(21))},
                {"id": a_plan_id(23), "title": "s3: cols three", "status": "todo",
                 "branch": branch_of(board, a_plan_id(23)), "base": branch_of(board, a_plan_id(22))},
            ],
        }]}],
        "already_done": [{"kind": "subtask", "id": a_plan_id(21), "title": "s1: cols one", "story": S2}],
        "integrate": None,
    }
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def a_story_behind(rig: Rig, blocker_status: str) -> str:
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status=blocker_status)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done" if blocker_status == "done" else "todo")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, blocked_by=[S1])
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21))
    return branch_of(board, a_plan_id(11))


@pytest.mark.parametrize("blocker_status, tip_exists, rooted_on_tip, looked_up", [
    pytest.param("done", True, True, True, id="done-tip-local"),
    pytest.param("done", False, False, True, id="done-tip-gone"),
    pytest.param("canceled", None, False, False, id="canceled-blocker"),
])
def test_a_story_preview_roots_the_story_where_the_real_run_would(blocker_status, tip_exists, rooted_on_tip, looked_up):
    rig = a_bare_rig()
    tip = a_story_behind(rig, blocker_status)
    if tip_exists is not None:
        rig.steps.refs[f"refs/heads/{tip}"] = tip_exists
    root = tip if rooted_on_tip else "main"

    answer = story_preview(rig)

    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": S2,
            "title": "Story S: cols",
            "root": root,
            "subtasks": [{"id": a_plan_id(21), "title": "s1: cols one", "status": "todo",
                          "branch": branch_of(rig.board.board, a_plan_id(21)), "base": root}],
        }]}],
        "already_done": [],
        "integrate": None,
    }
    assert (lookups(rig), behind(rig)) == ([(ROOT, f"refs/heads/{tip}")] if looked_up else [], NOTHING_WRITTEN)


def test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers():
    rig = a_bare_rig()
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status="done")
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done")
    board.add_card("Story B: cells", parent_id=MILESTONE, card_id=S2, status="done")
    board.add_card("b1: cells", parent_id=S2, card_id=a_plan_id(21), status="done")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S3, blocked_by=[S2, S1])
    board.add_card("s1: cols one", parent_id=S3, card_id=a_plan_id(31))
    rig.steps.refs.update({
        f"refs/heads/{branch_of(board, a_plan_id(11))}": True, f"refs/heads/{branch_of(board, a_plan_id(21))}": True,
    })

    answer = story_preview(rig, S3)

    (level,) = answer["levels"]
    (row,) = level["stories"]
    assert (row["story"], row["root"], row["merged_from"], row["subtasks"][0]["base"], answer["already_done"]) == (
        S3, "m3/base-00000003", [S1, S2], "m3/base-00000003", [],
    )
    assert behind(rig) == NOTHING_WRITTEN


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
