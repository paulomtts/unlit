"""One subtask card run end to end through the real composition: real git, the real board, the scripted stand-in for
the agent, and the `unlit` command line only."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from tests.scenario.fake_claude import HOLD_AT_ENV, HOLD_DIR_ENV, HOLD_SUFFIX, LOG_NAME, RELEASE_SUFFIX
from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
RUN_TIMEOUT = 600


class World:
    """A repository on `main` that is an `unlit` board holding one milestone, one story and one subtask, a data folder,
    and the environment every child runs with."""

    def __init__(self, base: Path) -> None:
        self.repo = base / "project"
        self.repo.mkdir(parents=True)
        gitconfig = write_git_config(base / "gitconfig")
        bin_dir = base / "bin"
        install_stand_in(bin_dir)
        self.env = {
            name: value for name, value in os.environ.items()
            if not name.startswith("FAKE_CLAUDE_") and not name.startswith("GIT_") and not name.startswith("UNLIT_")
        }
        self.env.update({
            "PATH": f"{bin_dir}{os.pathsep}{os.environ.get('PATH', '')}",
            "XDG_DATA_HOME": str(base / "data"),
            "XDG_CONFIG_HOME": str(base / "config"),
            "XDG_STATE_HOME": str(base / "state"),
            "GIT_CONFIG_GLOBAL": str(gitconfig),
            "GIT_CONFIG_NOSYSTEM": "1",
        })
        git(self.env, self.repo, "init", "-b", "main")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        git(self.env, self.repo, "add", "README.md")
        git(self.env, self.repo, "commit", "-m", "base")
        self.unlit("init")
        self.milestone = self.unlit("add", "--title", "Milestone 5")["data"]["id"]
        self.story = self.unlit("add", "--title", "Story 1", "--parent", self.milestone)["data"]["id"]
        self.subtask = self.unlit("add", "--title", "Subtask 1", "--parent", self.story)["data"]["id"]

    def run(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [UNLIT, *args], cwd=self.repo, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RUN_TIMEOUT,
        )

    def unlit(self, *args: str) -> dict:
        completed = self.run(*args)
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return json.loads(completed.stdout)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_card_run_drives_the_subtask_to_done_through_the_real_wiring(world: World) -> None:
    completed = world.run("run", "--card", world.subtask, "--branch-prefix", "m5", "--repo-dir", str(world.repo), "--verify", VERIFY)
    assert completed.returncode == 0, completed.stdout + completed.stderr
    report = json.loads(completed.stdout)
    assert (report["ok"], report["data"]["status"]) == (True, "done")
    run_id = report["data"]["run_id"]

    status = world.unlit("status", run_id, "--repo-dir", str(world.repo))["data"]
    subtasks = [subtask for story in status["stories"] for subtask in story["subtasks"]]
    assert [(subtask["card_id"], subtask["status"]) for subtask in subtasks] == [(world.subtask, "done")]

    events = world.unlit("events", run_id)["data"]["events"]
    phases = list(dict.fromkeys(event["phase"] for event in events if event.get("phase")))
    assert phases[0] == "worktree" and phases[-1] == "mark_done" and "explore" in phases and "verify" in phases

    shown = world.unlit("show", world.subtask)["data"]
    assert shown["status"] == "done"

    branch = subtasks[0]["branch"]
    log = git(world.env, world.repo, "log", "--format=%s", f"main..{branch}")
    assert log.strip() != ""


def test_a_cancelled_run_launches_nothing_after_the_cancel(world: World, tmp_path: Path) -> None:
    short = world.subtask.replace("-", "")[:8].lower()
    hold = tmp_path / "hold"
    hold.mkdir()
    held, release = hold / f"{short}.explore{HOLD_SUFFIX}", hold / f"{short}.explore{RELEASE_SUFFIX}"
    child = subprocess.Popen(
        [UNLIT, "run", "--card", world.subtask, "--branch-prefix", "m5", "--repo-dir", str(world.repo), "--verify", VERIFY],
        cwd=world.repo, env={**world.env, HOLD_DIR_ENV: str(hold), HOLD_AT_ENV: f"{short}:explore"},
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL,
    )
    deadline = time.monotonic() + RUN_TIMEOUT
    while not held.exists() and child.poll() is None and time.monotonic() < deadline:
        time.sleep(0.05)
    assert held.exists(), child.communicate(timeout=RUN_TIMEOUT)
    runs = world.unlit("runs", "--repo-dir", str(world.repo))["data"]["runs"]
    run_id = runs[0]["id"]
    cancelled = world.run("cancel", run_id, "--repo-dir", str(world.repo))
    while time.monotonic() < deadline and not any(
        each["handled_at"] for each in world.unlit("status", run_id, "--repo-dir", str(world.repo))["data"]["control"]["requests"]
    ):
        time.sleep(0.05)
    release.write_text("", encoding="utf-8")
    child.communicate(timeout=RUN_TIMEOUT)
    status = world.unlit("status", run_id, "--repo-dir", str(world.repo))["data"]
    subtasks = [subtask for story in status["stories"] for subtask in story["subtasks"]]
    launches = [line for each in Path(world.env["XDG_DATA_HOME"]).rglob(LOG_NAME) for line in each.read_text().splitlines()]
    phases_run = {path.parent.name.split(".")[0] for path in Path(world.env["XDG_DATA_HOME"]).rglob("prompt.txt")}
    assert (cancelled.returncode, status["run"]["status"], [subtask["status"] for subtask in subtasks], len(launches),
            phases_run) == (0, "canceled", ["stopped"], 1, {"explore"},
    ), (cancelled.stdout, launches)
