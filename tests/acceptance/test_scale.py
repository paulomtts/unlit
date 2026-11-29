import json
import time
from pathlib import Path

import pytest

OLD = "2026-01-02T03:04:05.000006+00:00"
STORIES = 30
TASKS = 99
CARDS = 1 + STORIES * (1 + TASKS)
BUDGETS = {"import": 15.0, "list": 15.0, "tree": 0.7, "next": 10.0}
PROJECT_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"


def _id(number: int) -> str:
    return f"{number:08x}-0000-4000-8000-{number:012x}"


def _node(number: int, status: str, blocked_by: list[str], children: list[dict]) -> dict:
    return {"id": _id(number), "title": f"card {number}", "description": None, "status": status, "blocked_by": blocked_by,
            "created_at": OLD, "updated_at": OLD, "children": children}


def _snapshot() -> dict:
    number = 1
    stories = []
    comments = []
    previous_story = None
    for story in range(STORIES):
        number += 1
        story_number = number
        tasks = []
        for task in range(TASKS):
            number += 1
            blockers = [_id(story_number + 1)] if task % 3 == 1 else []
            if task == 0 and previous_story is not None:
                blockers = [_id(previous_story)]
            status = "done" if task % 7 == 0 and task else "todo"
            tasks.append(_node(number, status, blockers, []))
            if task % 5 == 0:
                comments.append({"id": _id(100000 + number), "entity_id": _id(number), "author": "claude",
                                 "body": f"note on {number}", "created_at": OLD})
        stories.append(_node(story_number, "todo", [], tasks))
        previous_story = story_number
    milestone = _node(1, "todo", [], stories)
    entry = {"project": {"id": PROJECT_ID, "name": "scale", "root_path": "/elsewhere/scale", "created_at": OLD},
             "cards": [milestone], "issues": [], "documents": [], "comments": comments, "tags": [], "refs": []}
    return {"brd_export": 2, "projects": [entry]}


def _timed(client, args: list[str]) -> tuple[float, dict]:
    started = time.perf_counter()
    result = client(args)
    elapsed = time.perf_counter() - started
    assert (result.exit_code, result.stderr) == (0, "")
    return elapsed, json.loads(result.stdout)["data"]


@pytest.fixture
def board(client, tmp_path: Path, monkeypatch) -> Path:
    folder = tmp_path / "fresh"
    folder.mkdir()
    monkeypatch.chdir(folder)
    (folder / "s.json").write_text(json.dumps(_snapshot()), encoding="utf-8")
    return folder


def test_a_board_of_three_thousand_cards_imports_lists_trees_and_picks_next_within_budget(client, board):
    timings = {}
    timings["import"], report = _timed(client, ["import", "s.json"])
    assert report["imported"] == CARDS
    timings["list"], listed = _timed(client, ["list"])
    assert len(listed) == CARDS
    timings["tree"], trees = _timed(client, ["tree"])
    assert len(trees) == 1
    timings["next"], ready = _timed(client, ["next"])
    assert ready
    assert {name: seconds < BUDGETS[name] for name, seconds in timings.items()} == dict.fromkeys(BUDGETS, True), timings
