"""A card cut from `origin/<base>` while the local base cannot follow it, over real repositories: the whole card run
through the `unlit` command line ends `done`, measured against and recreated from the ref it was cut from."""

import json
import os
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
RUN_TIMEOUT = 600


class Behind:
    """The repository `repo`, one fetched commit behind its bare origin, an `unlit` board holding one subtask, and the
    environment every child runs with."""

    def __init__(self, base: Path) -> None:
        self.repo = base / "project"
        install_stand_in(base / "bin")
        self.env = {
            name: value for name, value in os.environ.items() if not name.startswith(("FAKE_CLAUDE_", "GIT_", "UNLIT_"))
        }
        self.env.update({
            "PATH": f"{base / 'bin'}{os.pathsep}{os.environ.get('PATH', '')}",
            "XDG_DATA_HOME": str(base / "data"),
            "XDG_CONFIG_HOME": str(base / "config"),
            "XDG_STATE_HOME": str(base / "state"),
            "GIT_CONFIG_GLOBAL": str(write_git_config(base / "gitconfig")),
            "GIT_CONFIG_NOSYSTEM": "1",
        })
        origin, seed = base / "origin.git", base / "seed"
        git(self.env, base, "init", "-q", "-b", "main", "--bare", str(origin))
        git(self.env, base, "init", "-q", "-b", "main", str(seed))
        self.commit(seed, "a")
        self.git(seed, "remote", "add", "origin", str(origin))
        self.git(seed, "push", "-q", "origin", "main")
        git(self.env, base, "clone", "-q", str(origin), str(self.repo))
        self.commit(seed, "upstream-only")
        self.git(seed, "push", "-q", "origin", "main")
        self.git(self.repo, "fetch", "-q", "origin")
        self.upstream = self.git(self.repo, "rev-parse", "origin/main")
        self.unlit("init")
        milestone = self.unlit("add", "--title", "Milestone 5")["id"]
        story = self.unlit("add", "--title", "Story 1", "--parent", milestone)["id"]
        self.subtask = self.unlit("add", "--title", "Subtask 1", "--parent", story)["id"]

    def git(self, repo: Path, *args: str) -> str:
        return git(self.env, repo, *args).strip()

    def commit(self, repo: Path, name: str) -> None:
        (repo / name).write_text(name, encoding="utf-8")
        self.git(repo, "add", name)
        self.git(repo, "commit", "-q", "-m", name)

    def unlit(self, *args: str, exits: tuple[int, ...] = (0,)) -> dict:
        completed = subprocess.run(
            [UNLIT, *args], cwd=self.repo, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RUN_TIMEOUT,
        )
        assert completed.returncode in exits, completed.stdout + completed.stderr
        return json.loads(completed.stdout)["data"]


def dirty(world: Behind) -> None:
    (world.repo / "a").write_text("edited", encoding="utf-8")


def diverged(world: Behind) -> None:
    world.commit(world.repo, "local-only")


def gone(world: Behind) -> None:
    world.git(world.repo, "switch", "-q", "-c", "other")
    world.git(world.repo, "branch", "-q", "-D", "main")


def older_plan_on_a_diverged_base(world: Behind) -> None:
    diverged(world)
    world.git(world.repo, "switch", "-q", "-c", f"m5/task-subtask-1-{world.subtask[:8]}", "origin/main")
    world.git(world.repo, "commit", "-q", "--allow-empty", "-m", "older work", "-m", "Plan-Hash: 0123abcd")
    world.git(world.repo, "switch", "-q", "main")


@pytest.mark.parametrize("leave_the_base", [
    pytest.param(dirty, id="a dirty checked-out base behind origin"),
    pytest.param(diverged, id="a base diverged from origin"),
    pytest.param(gone, id="a base only origin holds"),
    pytest.param(older_plan_on_a_diverged_base, id="a stale branch recreated while the base is diverged"),
])
def test_a_card_cut_from_origin_passes_review(tmp_path: Path, leave_the_base: Callable[[Behind], None]) -> None:
    world = Behind(tmp_path)
    leave_the_base(world)

    report = world.unlit(
        "run", "--card", world.subtask, "--branch-prefix", "m5", "--base-branch", "main", "--repo-dir", str(world.repo),
        "--verify", "git rev-parse --verify HEAD", exits=(0, 1),
    )

    held = world.git(world.repo, "rev-list", report["branch"]).split()
    assert (report["status"], report["failed_phase"], world.upstream in held) == ("done", None, True), report
