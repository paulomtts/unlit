import json
import sqlite3
from collections.abc import Callable
from pathlib import Path

import pytest
from typer.testing import CliRunner

from unlit.bootstrap.app import build_app
from unlit.bootstrap.settings import Settings

OLD = "2026-01-02T03:04:05.000006+00:00"
PROJECT_ID = "5e5e5e5e-5e5e-45e5-85e5-5e5e5e5e5e5e"
SHAPES = {10: (3, 2), 1000: (27, 36)}
GRAPH_EDGES = "SELECT card_id, blocks_on_id FROM blocked_by"


def _id(number: int) -> str:
    return f"{number:08x}-0000-4000-8000-{number:012x}"


def _node(number: int, status: str, blocked_by: list[str], children: list[dict], description: str | None = None) -> dict:
    return {"id": _id(number), "title": f"card {number}", "description": description, "status": status, "blocked_by": blocked_by,
            "created_at": OLD, "updated_at": OLD, "children": children}


def _snapshot(size: int) -> dict:
    """A `brd_export: 2` snapshot of one project holding exactly `size` cards: a milestone, its stories and their tasks,
    with blockers, done tasks, comments, explicit refs and description links."""
    story_count, task_count = SHAPES[size]
    number = 1
    stories: list[dict] = []
    comments: list[dict] = []
    refs: list[dict] = []
    previous = None
    for _ in range(story_count):
        number += 1
        story = number
        tasks = []
        for task in range(task_count):
            number += 1
            blockers = [_id(previous)] if task == 0 and previous is not None else []
            if task % 3 == 1 and task != task_count - 1:
                blockers = [_id(story + 1)]
            status = "done" if task == task_count - 1 else "todo"
            tasks.append(_node(number, status, blockers, []))
            if task % 5 == 0:
                comments.append({"id": _id(100000 + number), "entity_id": _id(number), "author": "claude",
                                 "body": f"note on {number}", "created_at": OLD})
        refs.append({"src_id": _id(story), "dst_id": _id(story + 1)})
        link = None if previous is None else f"after [[{_id(previous)}]]"
        stories.append(_node(story, "todo", [], tasks, link))
        previous = story
    milestone = _node(1, "todo", [], stories, f"starts with [[{_id(2)}]]")
    entry = {"project": {"id": PROJECT_ID, "name": "counted", "root_path": "/elsewhere/counted", "created_at": OLD},
             "cards": [milestone], "issues": [], "documents": [], "comments": comments, "tags": [], "refs": refs}
    return {"brd_export": 2, "projects": [entry]}


@pytest.fixture
def statements(monkeypatch) -> list[str]:
    seen: list[str] = []
    connect = sqlite3.connect

    def traced(*args, **kwargs):
        connection = connect(*args, **kwargs)
        connection.set_trace_callback(seen.append)
        return connection

    monkeypatch.setattr(sqlite3, "connect", traced)
    return seen


def _imported(tmp_path: Path, monkeypatch, size: int) -> Callable[[list[str]], object]:
    folder = tmp_path / f"board-{size}"
    work = folder / "work"
    work.mkdir(parents=True)
    (work / "s.json").write_text(json.dumps(_snapshot(size)), encoding="utf-8")
    monkeypatch.chdir(work)
    app = build_app(Settings.from_env({"XDG_DATA_HOME": str(folder / "data")}))

    def run(args: list[str]) -> object:
        result = CliRunner().invoke(app.cli, args, obj=app)
        assert (result.exit_code, result.stderr) == (0, ""), result.output
        return json.loads(result.stdout)["data"]
    return run


@pytest.mark.parametrize("args, saw_the_board", [
    pytest.param(["list"], lambda data, size: len(data) == size, id="list"),
    pytest.param(["list", "--status", "todo"], lambda data, size: 0 < len(data) < size, id="list --status"),
    pytest.param(["tree"], lambda data, size: len(data) == 1, id="tree"),
    pytest.param(["next"], lambda data, size: len(data) > 0, id="next"),
])
def test_a_command_runs_as_many_statements_on_a_thousand_cards_as_on_ten(args, saw_the_board, statements, tmp_path, monkeypatch):
    counts, seen = {}, {}
    for size in SHAPES:
        run = _imported(tmp_path, monkeypatch, size)
        run(["import", "s.json"])
        statements.clear()
        seen[size] = saw_the_board(run(args), size)
        counts[size] = len(statements)
    assert (seen, counts[10] > 0, counts[1000] == counts[10]) == ({10: True, 1000: True}, True, True), counts


@pytest.mark.parametrize("size", [pytest.param(10, id="10 cards"), pytest.param(1000, id="1000 cards")])
def test_an_import_loads_the_graph_once_whatever_its_size(size, statements, tmp_path, monkeypatch):
    run = _imported(tmp_path, monkeypatch, size)
    statements.clear()
    report = run(["import", "s.json"])
    loads = [statement for statement in statements if statement.startswith(GRAPH_EDGES)]
    assert (len(loads), report["imported"]) == (1, size)
