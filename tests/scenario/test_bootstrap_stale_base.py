"""A local base behind its origin, over real repositories: a bare origin, a seed that pushes to it and the repository
cloned from it one commit behind, one card run in it through the `unlit` command line with the scripted stand-in."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
RUN_TIMEOUT = 600


class World:
    """The repository `repo`, cloned from `origin.git` and then one commit behind it with that commit fetched, an
    `unlit` board holding one subtask, and the environment every child runs with."""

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

    def card_run(self) -> dict:
        """The report of one run of the card from the base `main`, whether it ended `done` or escalated."""
        return self.unlit(
            "run", "--card", self.subtask, "--branch-prefix", "m5", "--base-branch", "main", "--repo-dir", str(self.repo),
            "--verify", VERIFY, exits=(0, 1),
        )

    def holds_upstream(self, branch: str) -> bool:
        return self.upstream in self.git(self.repo, "rev-list", branch).split()


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_stale_checked_out_base_is_fast_forwarded_and_the_card_is_cut_from_it(world: World) -> None:
    before = world.git(world.repo, "rev-parse", "main")

    report = world.card_run()

    assert (
        before != world.upstream, report["status"], world.git(world.repo, "rev-parse", "main"),
        (world.repo / "upstream-only").exists(), world.holds_upstream(report["branch"]),
    ) == (True, "done", world.upstream, True, True)


def test_a_stale_base_that_is_not_checked_out_is_moved(world: World) -> None:
    world.git(world.repo, "switch", "-q", "-c", "other")

    report = world.card_run()

    assert (report["status"], world.git(world.repo, "rev-parse", "main"), world.holds_upstream(report["branch"])) == (
        "done", world.upstream, True,
    )


def test_a_base_with_local_only_commits_is_never_touched(world: World) -> None:
    world.commit(world.repo, "local-only")
    mine = world.git(world.repo, "rev-parse", "main")

    report = world.card_run()

    assert (world.git(world.repo, "rev-parse", "main"), world.holds_upstream(report["branch"])) == (mine, True)


def test_a_base_with_local_only_commits_that_is_not_checked_out_is_never_touched(world: World) -> None:
    world.commit(world.repo, "local-only")
    mine = world.git(world.repo, "rev-parse", "main")
    world.git(world.repo, "switch", "-q", "-c", "other")

    world.card_run()

    assert world.git(world.repo, "rev-parse", "main") == mine


def test_a_dirty_checked_out_base_is_left_alone(world: World) -> None:
    before = world.git(world.repo, "rev-parse", "main")
    (world.repo / "a").write_text("edited", encoding="utf-8")

    report = world.card_run()

    assert (
        world.git(world.repo, "rev-parse", "main"), (world.repo / "a").read_text(encoding="utf-8"),
        world.holds_upstream(report["branch"]),
    ) == (before, "edited", True)
