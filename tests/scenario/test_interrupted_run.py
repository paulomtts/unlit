"""Ctrl-C on a foreground run through the real composition: the agent is killed before the run's lease is released."""

import json
import os
import signal
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario.drive import wait_until
from tests.scenario.fake_claude import HOLD_AT_ENV, HOLD_DIR_ENV, HOLD_SUFFIX
from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
INTERRUPTED = 130
RUN_TIMEOUT = 600
STOPPED_WITHIN = 60.0


class Board:
    """A repository on `main` that is an `unlit` board of one milestone, story and subtask, with its own data folder."""

    def __init__(self, base: Path) -> None:
        self.repo = base / "project"
        self.repo.mkdir(parents=True)
        bin_dir = base / "bin"
        install_stand_in(bin_dir)
        self.env = {
            name: value for name, value in os.environ.items() if not name.startswith(("FAKE_CLAUDE_", "GIT_", "UNLIT_"))
        }
        self.env.update({
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "XDG_DATA_HOME": str(base / "data"),
            "XDG_CONFIG_HOME": str(base / "config"),
            "XDG_STATE_HOME": str(base / "state"),
            "GIT_CONFIG_GLOBAL": str(write_git_config(base / "gitconfig")),
            "GIT_CONFIG_NOSYSTEM": "1",
        })
        git(self.env, self.repo, "init", "-b", "main")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        git(self.env, self.repo, "add", "README.md")
        git(self.env, self.repo, "commit", "-m", "base")
        self.unlit("init")
        milestone = self.unlit("add", "--title", "Milestone 5")["id"]
        self.story = self.unlit("add", "--title", "Story 1", "--parent", milestone)["id"]
        self.subtask = self.unlit("add", "--title", "Subtask 1", "--parent", self.story)["id"]

    def unlit(self, *args: str) -> dict:
        completed = subprocess.run(
            [UNLIT, *args], cwd=self.repo, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RUN_TIMEOUT,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return json.loads(completed.stdout)["data"]


def alive(pid: int) -> bool:
    try:
        status = Path(f"/proc/{pid}/stat").read_text(encoding="utf-8")
    except (FileNotFoundError, ProcessLookupError):
        return False
    return status.rsplit(")", 1)[1].split()[0] != "Z"


def interruptible() -> None:
    signal.signal(signal.SIGINT, signal.SIG_DFL)


@pytest.mark.parametrize("target", [pytest.param("card", id="a card run"), pytest.param("story", id="a story run")])
def test_ctrl_c_kills_the_agent_and_then_releases_the_run(tmp_path: Path, target: str) -> None:
    board = Board(tmp_path)
    short = board.subtask.replace("-", "")[:8].lower()
    hold = tmp_path / "hold"
    hold.mkdir()
    held = hold / f"{short}.explore{HOLD_SUFFIX}"
    named = board.subtask if target == "card" else board.story
    child = subprocess.Popen(
        [UNLIT, "run", f"--{target}", named, "--branch-prefix", "m5", "--base-branch", "main",
         "--repo-dir", str(board.repo), "--verify", VERIFY, "--isolation", "none"],
        cwd=board.repo, env={**board.env, HOLD_DIR_ENV: str(hold), HOLD_AT_ENV: f"{short}:explore"},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL, preexec_fn=interruptible,
    )
    agent = None
    try:
        wait_until(lambda: True if held.exists() or child.poll() is not None else None, "the held agent", RUN_TIMEOUT)
        agent = int(held.read_text(encoding="utf-8"))
        run_id = board.unlit("runs", "--repo-dir", str(board.repo))["runs"][0]["id"]
        os.kill(child.pid, signal.SIGINT)
        wait_until(lambda: None if alive(agent) else True, "the interrupted run's agent to be killed", STOPPED_WITHIN)
        output = child.communicate(timeout=RUN_TIMEOUT)
    finally:
        if child.poll() is None:
            child.kill()
        if agent is not None and alive(agent):
            os.kill(agent, signal.SIGKILL)
    control = board.unlit("status", run_id, "--repo-dir", str(board.repo))["control"]
    assert (child.returncode, control["lease"], control["claims"]) == (INTERRUPTED, None, []), output
