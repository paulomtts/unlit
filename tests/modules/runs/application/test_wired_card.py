"""One card runs from `worktree` to `mark_done` through the real `runs`, `workflow`, `runstore`, `harness` and `board`
code, wired by `bootstrap/`, over the edge fakes, with real `git` in a sandbox repository."""
import json
import subprocess

import pytest
from typer.testing import CliRunner

from tests.fakes.edges import REPO, fake_edges, wired_app
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_process_launcher import FakeProcessLauncher
from tests.fakes.scripted_agent import ScriptedAgent
from unlit.bootstrap.app import App
from unlit.modules.runs.contract import RunCard, RunReported, RunSettled, SettleRun, StartRun

WORKTREE = REPO / ".claude/worktrees/t/task-c-00000000"
GIT_ENV = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1"}


def _git(*args: str) -> None:
    subprocess.run(["git", "-C", str(REPO), *args], check=True, capture_output=True, text=True)


def _repository(monkeypatch: pytest.MonkeyPatch) -> None:
    for key, value in GIT_ENV.items():
        monkeypatch.setenv(key, value)
    REPO.mkdir()
    _git("init", "-q", "-b", "main")
    _git("config", "user.email", "tester@example.invalid")
    _git("config", "user.name", "Tester")
    (REPO / ".gitignore").write_text(".claude/\n", encoding="utf-8")
    (REPO / "unlit.toml").write_text('[verify]\ncommands = ["true"]\n', encoding="utf-8")
    _git("add", "--all")
    _git("commit", "-q", "-m", "first")
    monkeypatch.chdir(REPO)


def _added(app: App, *args: str) -> str:
    result = CliRunner().invoke(app.cli, list(args), obj=app)
    assert result.exit_code == 0, result.stdout
    return json.loads(result.stdout)["data"]["id"]


def test_a_card_runs_to_done_through_the_real_workflow_store_and_board(monkeypatch: pytest.MonkeyPatch) -> None:
    _repository(monkeypatch)
    fakes = fake_edges(
        real_git=True,
        launcher=FakeProcessLauncher(agent=ScriptedAgent()),
        commands=FakeCommandRunner(passing=[["true"]], directories=[str(WORKTREE)]),
    )
    app = wired_app(fakes)
    initialised = CliRunner().invoke(app.cli, ["init"], obj=app)
    assert initialised.exit_code == 0, initialised.stdout
    milestone = _added(app, "add", "--title", "M")
    story = _added(app, "add", "--title", "S", "--parent", milestone)
    card = _added(app, "add", "--title", "C", "--parent", story)

    settled = app.runs.settle(SettleRun(REPO, card=card, branch_prefix="t", base_branch="main", isolation="none"))
    assert isinstance(settled, RunSettled), settled
    result = app.runs.run(StartRun(
        RunCard(card, "t"), settled.root, settled.base_branch, commands=settled.settings.verify,
        launcher=settled.launcher,
    ))

    assert isinstance(result, RunReported), result
    assert (result.report["status"], app.ports.runs.board.show(card, repo_dir=REPO).status) == ("done", "done"), (
        f"{result.report}"
    )
