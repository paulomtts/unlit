import json
import os
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace

from typer.testing import CliRunner

from unlit.bootstrap import edges as wiring
from unlit.bootstrap.app import App, build_app
from unlit.bootstrap.edges import real_edges
from unlit.bootstrap.settings import Settings

NOW = datetime(2031, 5, 6, 7, 8, 9, tzinfo=UTC)


class FixedClock:
    def now(self) -> datetime:
        return NOW


def _data(app: App, args: list[str]) -> dict:
    result = CliRunner().invoke(app.cli, args, obj=app)
    assert (result.exit_code, result.stderr) == (0, "")
    document = json.loads(result.stdout)
    assert document["ok"] is True
    return document["data"]


def _closed(app: App) -> None:
    try:
        app.store.close()
    finally:
        app.run_store.close()


def test_an_app_built_over_a_given_clock_stamps_with_that_clock(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings, replace(real_edges(settings), clock=FixedClock()))
    try:
        _data(app, ["init"])
        card = _data(app, ["add", "--title", "A card"])
    finally:
        _closed(app)
    assert (card["created_at"], card["updated_at"]) == (NOW.isoformat(), NOW.isoformat())


def test_an_app_built_without_edges_runs_on_the_real_ones(settings: Settings, tmp_path: Path, monkeypatch):
    stamps = []
    for name, edges in (("default", None), ("explicit", real_edges(settings))):
        folder = tmp_path / name
        folder.mkdir()
        monkeypatch.chdir(folder)
        app = build_app(settings, edges)
        try:
            _data(app, ["init"])
            card = _data(app, ["add", "--title", f"A {name} card"])
        finally:
            _closed(app)
        stamps.append(datetime.fromisoformat(card["created_at"]))
    assert [stamp.utcoffset() is not None and stamp != NOW for stamp in stamps] == [True, True]


def test_the_ports_the_app_hands_out_are_the_ones_its_controllers_use(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        _data(app, ["init"])
        card = _data(app, ["add", "--title", "A card"])
        stored = app.ports.board.cards.get(card["id"])
        roots = [project.root_path for project in app.ports.projects.repo.all()]
    finally:
        _closed(app)
    assert (stored is not None and stored.title, roots) == ("A card", [str(folder.resolve())])


def test_the_runstore_port_locates_the_folder_the_controller_locates(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        located = app.ports.runstore.folders.locate(folder)
        one_journal = app.ports.runstore.journal is app.ports.runstore.holds
    finally:
        _closed(app)
    assert (listed["runs"], located, one_journal) == ([], (folder.resolve(), True), True)


def test_the_harness_port_reads_the_log_the_controller_reads(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    monkeypatch.chdir(folder)
    log = tmp_path / "stdout.log"
    log.write_text("the last line\n", encoding="utf-8")
    app = build_app(settings)
    try:
        _data(app, ["runs"])
        tail = app.ports.harness.log_tail.tail(log)
    finally:
        _closed(app)
    assert tail is not None and "the last line" in tail


def test_the_runs_ports_read_the_profile_the_repository_holds(settings: Settings, tmp_path: Path, monkeypatch):
    folder = tmp_path / "home"
    folder.mkdir()
    (folder / "unlit.toml").write_text('version = 1\n\n[verify]\ncommands = ["true"]\n', encoding="utf-8")
    monkeypatch.chdir(folder)
    app = build_app(settings)
    try:
        listed = _data(app, ["runs"])
        verify = app.ports.runs.settings.profile_values(folder.resolve()).verify
        one_board = app.ports.workflow.board is app.workflow_board
    finally:
        _closed(app)
    assert (listed["runs"], verify, one_board) == ([], ("true",), True)


def test_the_real_detacher_takes_its_child_out_of_the_callers_scope(settings: Settings, tmp_path: Path, monkeypatch):
    asked: list[int] = []

    def refused(pid: int) -> str:
        asked.append(pid)
        return "no scope"

    monkeypatch.setattr(wiring, "UserScopes", lambda: SimpleNamespace(give_own=refused))
    log = tmp_path / "run.log"
    log.touch()

    spawned = real_edges(settings).detacher.spawn(lambda: None, log)
    spawned.abort()
    os.waitpid(spawned.pid, 0)

    assert (asked, (spawned.warning or "").endswith(": no scope")) == ([spawned.pid], True)
