"""One milestone run end to end through the real composition: two stories that rewrite one line and a third blocked by
both, so a merged base and the integration branch each need the `integrate` resolver."""

import json
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

import pytest

from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER
from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
RUN_TIMEOUT = 600

SHARED = "shared.txt"
BASE_LINE = "the line both stories rewrite\n"
A_LINE = "story A rewrote this line\n"
B_LINE = "story B rewrote this line\n"
PREFIX = "m5"


class World:
    """A repository on `main` that is an `unlit` board holding one milestone, one story and one subtask, a data folder,
    and the environment every child runs with."""

    def __init__(self, base: Path) -> None:
        self.repo = base / "project"
        self.repo.mkdir(parents=True)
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
        git(self.env, self.repo, "init", "-b", "main")
        (self.repo / "README.md").write_text("base\n", encoding="utf-8")
        git(self.env, self.repo, "add", "README.md")
        git(self.env, self.repo, "commit", "-m", "base")
        self.unlit("init")
        self.milestone = self.unlit("add", "--title", "Milestone 5")["data"]["id"]
        self.story = self.unlit("add", "--title", "Story 1", "--parent", self.milestone)["data"]["id"]
        self.unlit("add", "--title", "Subtask 1", "--parent", self.story)

    def unlit(self, *args: str) -> dict:
        completed = subprocess.run(
            [UNLIT, *args], cwd=self.repo, env=self.env, capture_output=True, text=True, stdin=subprocess.DEVNULL,
            timeout=RUN_TIMEOUT,
        )
        assert completed.returncode == 0, completed.stdout + completed.stderr
        return json.loads(completed.stdout)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_milestone_run_resolves_a_merged_base_and_an_integration_conflict_through_the_real_wiring(world: World) -> None:
    (world.repo / SHARED).write_text(BASE_LINE, encoding="utf-8")
    git(world.env, world.repo, "add", SHARED)
    git(world.env, world.repo, "commit", "-m", "seed the shared line")
    milestone = world.unlit("add", "--title", "Conflicts")["data"]["id"]
    a = world.unlit("add", "--title", "Story A", "--parent", milestone)["data"]["id"]
    b = world.unlit("add", "--title", "Story B", "--parent", milestone)["data"]["id"]
    c = world.unlit(
        "add", "--title", "Story C", "--parent", milestone, "--blocked-by", a, "--blocked-by", b,
    )["data"]["id"]
    subtasks = {
        story: world.unlit("add", "--title", f"Subtask {name}", "--parent", story)["data"]["id"]
        for name, story in (("A", a), ("B", b), ("C", c))
    }
    target = ("run", "--milestone", milestone, "--branch-prefix", PREFIX, "--base-branch", "main",
              "--repo-dir", str(world.repo))
    planned = world.unlit(*target, "--dry-run")["data"]
    branches = {
        each["id"]: each["branch"]
        for level in planned["levels"] for story in level["stories"] for each in story["subtasks"]
    }
    edits = {branches[subtasks[a]]: {SHARED: A_LINE}, branches[subtasks[b]]: {SHARED: B_LINE}}
    (world.repo / ".git" / IMPLEMENT_EDITS_MARKER).write_text(json.dumps(edits), encoding="utf-8")

    report = world.unlit(*target, "--verify", VERIFY)["data"]

    base = f"{PREFIX}/base-{c.replace('-', '')[:8]}"
    assert (report["done"], report["bases"], report["integrated"]["resolved"]) == (
        True, [{"story": c, "branch": base, "blockers": sorted([a, b])}], [b, c],
    )
    status = world.unlit("status", report["run_id"], "--repo-dir", str(world.repo))["data"]
    resolvers = {
        story["card_id"]: [
            (subtask["card_id"], [phase["name"] for phase in subtask["phases"]]) for subtask in story["subtasks"]
        ]
        for story in status["stories"] if story["card_id"] in ("bases", "integrate")
    }
    assert resolvers == {
        "bases": [(f"base-{c}", ["resolve", "verify"])],
        "integrate": [(b, ["resolve", "verify"]), (c, ["resolve", "verify"])],
    }
    for branch in (base, f"{PREFIX}-integrate"):
        lines = git(world.env, world.repo, "show", f"{branch}:{SHARED}").splitlines(keepends=True)
        assert set(lines) == {A_LINE, B_LINE}, branch
    comments = {
        name: len(world.unlit("comment", "list", card)["data"])
        for name, card in (("subtask", subtasks[a]), ("milestone", milestone))
    }
    assert comments == {"subtask": 1, "milestone": 1}
    events = world.unlit("events", report["run_id"])["data"]["events"]
    for story, card in (("bases", f"base-{c}"), ("integrate", b)):
        written = list(dict.fromkeys(each["event"] for each in events if each["story"] == story))
        assert written[:3] == ["story_upsert", "subtask_upsert", "phase_upsert"], story
        with closing(sqlite3.connect(Path(world.env["XDG_DATA_HOME"]) / "unlit" / "runs.db")) as database:
            reasons = database.execute("SELECT reason FROM checkpoints WHERE card_id = ? ORDER BY seq", (card,)).fetchall()
        assert reasons[-1:] == [("done",)], card


def test_a_relaunch_rolls_a_stale_story_up_through_the_real_wiring(world: World) -> None:
    target = ("run", "--milestone", world.milestone, "--branch-prefix", PREFIX, "--base-branch", "main",
              "--repo-dir", str(world.repo), "--verify", VERIFY)
    world.unlit(*target)
    world.unlit("update", world.story, "--status", "todo")
    stale = world.unlit("show", world.story)["data"]["status"]

    report = world.unlit(*target)["data"]

    assert (stale, report["done"], report["warnings"], world.unlit("show", world.story)["data"]["status"]) == (
        "todo", True, [], "done",
    )
