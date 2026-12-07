import json
import re
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.settings import DEFAULT_MAX_CONCURRENT

REPO = Path("/repo")
WORKTREE = "/repo/.claude/worktrees/m3-integrate"


def payload(stories, **overrides: object) -> dict[str, object]:
    given: dict[str, object] = {"repo_dir": REPO, "branch_prefix": "m3", "base_branch": "main"}
    given.update(overrides)
    return dry_run_payload(stories, **given)


def branch(subtask: SubtaskPlan) -> str:
    return subtask_branch("m3", subtask)


def rows(answer: dict) -> dict[str, dict]:
    return {row["story"]: row for level in answer["levels"] for row in level["stories"]}


def three_then_one() -> list[StoryPlan]:
    return [
        a_plan_story(1, [a_plan_subtask(11)]),
        a_plan_story(2, [a_plan_subtask(21)]),
        a_plan_story(3, [a_plan_subtask(31)]),
        a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a_plan_id(1)]),
    ]


def test_the_payload_lists_remaining_subtasks_on_full_list_bases():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    b = a_plan_story(
        2, [a_plan_subtask(21, "done"), a_plan_subtask(22), a_plan_subtask(23, "in_progress")],
        status="in_progress", blocked_by=[a.id],
    )

    assert payload([a, b]) == {
        "max_concurrent": 4,
        "levels": [
            {
                "level": 0,
                "concurrent": 1,
                "stories": [
                    {
                        "story": b.id,
                        "title": b.title,
                        "root": branch(a.subtasks[-1]),
                        "subtasks": [
                            {"id": a_plan_id(22), "title": "subtask 22", "status": "todo",
                             "branch": branch(b.subtasks[1]), "base": branch(b.subtasks[0])},
                            {"id": a_plan_id(23), "title": "subtask 23", "status": "in_progress",
                             "branch": branch(b.subtasks[2]), "base": branch(b.subtasks[1])},
                        ],
                    },
                ],
            },
        ],
        "already_done": [
            {"kind": "story", "id": a.id, "title": a.title},
            {"kind": "subtask", "id": a_plan_id(21), "title": "subtask 21", "story": b.id},
        ],
        "integrate": {
            "branch": "m3-integrate",
            "worktree": WORKTREE,
            "order": [{"story": a.id, "tip": branch(a.subtasks[-1])}, {"story": b.id, "tip": branch(b.subtasks[-1])}],
        },
    }


def test_the_payload_keeps_census_order_across_and_within_levels():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id])

    answer = payload([a, b, c])

    assert (
        [level["level"] for level in answer["levels"]],
        [[row["story"] for row in level["stories"]] for level in answer["levels"]],
        [[row["root"] for row in level["stories"]] for level in answer["levels"]],
    ) == ([0, 1], [[a.id, b.id], [c.id]], [["main", "main"], [branch(a.subtasks[-1])]])


def test_a_blocker_cycle_is_refused_before_any_geometry():
    a = a_plan_story(1, [a_plan_subtask(11)], blocked_by=[a_plan_id(2)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])

    with pytest.raises(DependencyCycleError) as caught:
        payload([a, b])

    assert f"#{a.id} -> #{b.id} -> #{a.id}" in str(caught.value)


def test_a_story_with_two_in_milestone_blockers_roots_on_a_merged_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32)], blocked_by=[a.id, "outside", b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a.id])

    answer = payload([a, b, c, d])

    found = rows(answer)
    assert (
        found[c.id]["root"], found[c.id]["merged_from"], [row["base"] for row in found[c.id]["subtasks"]],
        found[a.id]["root"], found[b.id]["root"], found[d.id]["root"],
        ["merged_from" in found[story.id] for story in (a, b, d)],
    ) == (
        "m3/base-00000003", [a.id, b.id], ["m3/base-00000003", branch(c.subtasks[0])],
        "main", "main", branch(a.subtasks[-1]),
        [False, False, False],
    )
    assert json.loads(json.dumps(answer)) == answer


def test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done():
    closed = a_plan_story(1, [a_plan_subtask(11)], status="done")
    finished = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22, "Done")])
    empty = a_plan_story(3, [])

    assert payload([closed, finished, empty]) == {
        "max_concurrent": 4,
        "levels": [],
        "already_done": [
            {"kind": "story", "id": closed.id, "title": closed.title},
            {"kind": "story", "id": finished.id, "title": finished.title},
            {"kind": "story", "id": empty.id, "title": empty.title},
        ],
        "integrate": {
            "branch": "m3-integrate",
            "worktree": WORKTREE,
            "order": [
                {"story": closed.id, "tip": branch(closed.subtasks[-1])},
                {"story": finished.id, "tip": branch(finished.subtasks[-1])},
            ],
        },
    }


def test_integrate_covers_every_story_in_integrate_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])
    empty = a_plan_story(3, [])
    done = a_plan_story(4, [a_plan_subtask(41, "done")], status="done")

    assert payload([b, a, empty, done])["integrate"] == {
        "branch": "m3-integrate",
        "worktree": WORKTREE,
        "order": [
            {"story": a.id, "tip": branch(a.subtasks[-1])},
            {"story": done.id, "tip": branch(done.subtasks[-1])},
            {"story": b.id, "tip": branch(b.subtasks[-1])},
        ],
    }


@pytest.mark.parametrize("bound, concurrent", [(2, [2, 1]), (1, [1, 1]), (3, [3, 1]), (10, [3, 1])])
def test_the_payload_reports_the_bound_and_each_levels_concurrency(bound, concurrent):
    answer = payload(three_then_one(), max_concurrent=bound)

    assert (
        answer["max_concurrent"], [len(level["stories"]) for level in answer["levels"]],
        [level["concurrent"] for level in answer["levels"]],
    ) == (bound, [3, 1], concurrent)


def test_the_payload_defaults_to_four_lanes():
    answer = payload(three_then_one())

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (
        DEFAULT_MAX_CONCURRENT, [3, 1],
    )


def test_the_payload_keeps_every_key_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id, b.id])
    done = a_plan_story(4, [a_plan_subtask(41, "done")], status="done")
    partial = a_plan_story(5, [a_plan_subtask(51, "done"), a_plan_subtask(52)])

    answer = payload([a, b, c, done, partial])

    story_rows = [row for level in answer["levels"] for row in level["stories"]]
    assert (
        list(answer),
        [list(level) for level in answer["levels"]],
        [list(row) for row in story_rows],
        {tuple(subtask) for row in story_rows for subtask in row["subtasks"]},
        [list(entry) for entry in answer["already_done"]],
        list(answer["integrate"]),
        {tuple(entry) for entry in answer["integrate"]["order"]},
    ) == (
        ["max_concurrent", "levels", "already_done", "integrate"],
        [["level", "concurrent", "stories"]] * 2,
        [
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks", "merged_from"],
        ],
        {("id", "title", "status", "branch", "base")},
        [["kind", "id", "title"], ["kind", "id", "title", "story"]],
        ["branch", "worktree", "order"],
        {("story", "tip")},
    )


def test_the_payload_accepts_a_one_shot_iterator():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])
    done = a_plan_story(3, [a_plan_subtask(31, "done")], status="done")
    stories = [a, b, done]

    from_iterator = payload(iter(stories))

    assert (from_iterator == payload(stories), from_iterator["already_done"] != [],
            [len(level["stories"]) for level in from_iterator["levels"]]) == (True, True, [1, 1])


def test_an_empty_census_gives_an_empty_payload():
    assert payload([]) == {
        "max_concurrent": 4,
        "levels": [],
        "already_done": [],
        "integrate": {"branch": "m3-integrate", "worktree": WORKTREE, "order": []},
    }


def test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=["not-in-this-milestone"])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=["not-in-this-milestone", a.id])

    roots = {story: row["root"] for story, row in rows(payload([a, b, c])).items()}

    assert roots == {a.id: "main", b.id: "main", c.id: branch(a.subtasks[-1])}


def test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a.id])
    done = a_plan_story(3, [a_plan_subtask(31, "done")], status="done")
    stories = [a, b, done]
    plan = compute_dry_run_plan(stories, repo_dir=REPO, branch_prefix="m3", base_branch="main", max_concurrent=3)

    assert payload(stories, max_concurrent=3) == {
        "max_concurrent": 3,
        "levels": plan.levels,
        "already_done": [
            {"kind": "subtask", "id": a_plan_id(11), "title": "subtask 11", "story": a.id},
            {"kind": "story", "id": done.id, "title": done.title},
        ],
        "integrate": plan.integrate,
    }


def test_a_relative_repo_dir_is_refused():
    with pytest.raises(ValueError, match=re.escape("worktree_for needs an absolute repo_dir, got PosixPath('repo')")):
        payload([a_plan_story(1, [a_plan_subtask(11)])], repo_dir=Path("repo"))
