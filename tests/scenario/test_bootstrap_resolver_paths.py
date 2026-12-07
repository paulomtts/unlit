"""The merged base and the integration branch where the `integrate` resolver does not simply finish, through the real
composition: two stories that rewrite one line, and stories blocked by both that need a merged base of the two."""

import json
import os
import sqlite3
import subprocess
import sys
import time
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest

from tests.scenario.fake_claude import IMPLEMENT_EDITS_MARKER, RESOLVER_ENV, RESOLVER_REFUSE
from tests.scenario.sandbox import git, install_stand_in, write_git_config

UNLIT = str(Path(sys.executable).with_name("unlit"))
VERIFY = "git rev-parse --verify HEAD"
RUN_TIMEOUT = 600

SHARED = "shared.txt"
BASE_LINE = "the line both stories rewrite\n"
A_LINE = "story A rewrote this line\n"
B_LINE = "story B rewrote this line\n"
PREFIX = "m5"
INTEGRATION = f"{PREFIX}-integrate"
REPLAYS_CLEAN = {"checked": True, "reason": None, "mismatches": []}

HOLD_AFTER_THE_BASE_MERGE = """#!/bin/sh
case "$(git rev-parse --abbrev-ref HEAD)" in */base-*) ;; *) exit 0 ;; esac
: > '{held}'
waited=0
while [ ! -e '{release}' ] && [ "$waited" -lt 2400 ]; do sleep 0.05; waited=$((waited + 1)); done
"""


def wait_while(pending: Callable[[], bool]) -> None:
    deadline = time.monotonic() + RUN_TIMEOUT
    while pending() and time.monotonic() < deadline:
        time.sleep(0.05)


class World:
    """A repository on `main` that is an `unlit` board holding a milestone of two stories, A and B, whose one subtask
    each rewrites the same line, and the environment every child runs with."""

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
        self.git("init", "-b", "main")
        (self.repo / SHARED).write_text(BASE_LINE, encoding="utf-8")
        self.git("add", SHARED)
        self.git("commit", "-m", "base")
        self.unlit("init")
        self.milestone = self.add("Conflicts")
        self.a = self.add("Story A", "--parent", self.milestone)
        self.b = self.add("Story B", "--parent", self.milestone)
        self.subtasks = {story: self.add("Rewrite the line", "--parent", story) for story in (self.a, self.b)}
        self.target = (
            "run", "--milestone", self.milestone, "--branch-prefix", PREFIX, "--base-branch", "main",
            "--repo-dir", str(self.repo),
        )

    def add(self, title: str, *args: str) -> str:
        return self.unlit("add", "--title", title, *args)["data"]["id"]

    def blocked_story(self, title: str) -> str:
        story = self.add(title, "--parent", self.milestone, "--blocked-by", self.a, "--blocked-by", self.b)
        self.add("Build on both", "--parent", story)
        return story

    def git(self, *args: str, at: Path | None = None) -> str:
        return git(self.env, at or self.repo, *args).strip()

    def unlit(self, *args: str, exits: tuple[int, ...] = (0,), resolver: str = "") -> dict:
        completed = subprocess.run(
            [UNLIT, *args], cwd=self.repo, env={**self.env, RESOLVER_ENV: resolver}, capture_output=True, text=True,
            stdin=subprocess.DEVNULL, timeout=RUN_TIMEOUT,
        )
        assert completed.returncode in exits, completed.stdout + completed.stderr
        return json.loads(completed.stdout)

    def rewrite_the_line_twice(self) -> None:
        """Tell the stand-in that A and B each rewrite the shared line."""
        planned = self.unlit(*self.target, "--dry-run")["data"]
        branches = {
            each["id"]: each["branch"]
            for level in planned["levels"] for story in level["stories"] for each in story["subtasks"]
        }
        edits = {
            branches[self.subtasks[story]]: {SHARED: line}
            for story, line in ((self.a, A_LINE), (self.b, B_LINE)) if self.subtasks[story] in branches
        }
        (self.repo / ".git" / IMPLEMENT_EDITS_MARKER).write_text(json.dumps(edits), encoding="utf-8")

    def run(self, *, resolver: str = "", exits: tuple[int, ...] = (0,)) -> dict:
        """The report of one run of the milestone."""
        self.rewrite_the_line_twice()
        return self.unlit(*self.target, "--verify", VERIFY, resolver=resolver, exits=exits)["data"]

    def run_paused_after_the_base_merge(self) -> str:
        """The id of a run of the milestone that was asked to pause while the resolver of a merged base had committed
        its merge and not yet answered, once that run has ended."""
        self.rewrite_the_line_twice()
        held, release = self.repo / ".git" / "base-merge.held", self.repo / ".git" / "base-merge.release"
        hook = self.repo / ".git" / "hooks" / "post-commit"
        hook.write_text(HOLD_AFTER_THE_BASE_MERGE.format(held=held, release=release), encoding="utf-8")
        hook.chmod(0o755)
        child = subprocess.Popen(
            [UNLIT, *self.target, "--verify", VERIFY], cwd=self.repo, env=self.env, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL,
        )
        wait_while(lambda: not held.exists() and child.poll() is None)
        assert held.exists(), child.communicate(timeout=RUN_TIMEOUT)
        run_id = self.unlit("runs", "--repo-dir", str(self.repo))["data"]["runs"][0]["id"]
        self.unlit("pause", run_id, "--repo-dir", str(self.repo))
        wait_while(
            lambda: not any(each["handled_at"] for each in self.status(run_id)["control"]["requests"])
        )
        release.write_text("", encoding="utf-8")
        child.communicate(timeout=RUN_TIMEOUT)
        hook.unlink()
        return run_id

    def resume(self, run_id: str) -> dict:
        return self.unlit("resume", run_id, "--repo-dir", str(self.repo), "--verify", VERIFY)["data"]

    def status(self, run_id: str) -> dict:
        return self.unlit("status", run_id, "--repo-dir", str(self.repo))["data"]

    def resolvers(self, run_id: str, story_id: str) -> dict[str, list[tuple[str, int]]]:
        """Each resolver subtask under the run story `story_id`, with its phases and how many attempts each made."""
        return {
            subtask["card_id"]: [(phase["name"], len(phase["attempts"])) for phase in subtask["phases"]]
            for story in self.status(run_id)["stories"] if story["card_id"] == story_id
            for subtask in story["subtasks"]
        }

    def last_checkpoint(self, card_id: str) -> str:
        with closing(sqlite3.connect(Path(self.env["XDG_DATA_HOME"]) / "unlit" / "runs.db")) as database:
            rows = database.execute("SELECT reason FROM checkpoints WHERE card_id = ? ORDER BY seq", (card_id,)).fetchall()
        return rows[-1][0]

    def base_of(self, story_id: str) -> str:
        return f"{PREFIX}/base-{story_id.replace('-', '')[:8]}"

    def worktree_of(self, branch: str) -> Path:
        blocks = self.git("worktree", "list", "--porcelain").split("\n\n")
        for block in blocks:
            lines = block.splitlines()
            if f"branch refs/heads/{branch}" in lines:
                return Path(lines[0].removeprefix("worktree "))
        raise AssertionError(f"no worktree has {branch} checked out")

    def unfinished_merge(self, branch: str) -> bool:
        worktree = self.worktree_of(branch)
        return Path(worktree, self.git("rev-parse", "--git-path", "MERGE_HEAD", at=worktree)).exists()

    def finish_by_hand(self, branch: str) -> str:
        """The commit a person makes in the worktree of `branch`, keeping both lines."""
        worktree = self.worktree_of(branch)
        for name in self.git("diff", "--name-only", "--diff-filter=U", at=worktree).splitlines():
            self.git("checkout", "--theirs", "--", name, at=worktree)
        (worktree / SHARED).write_text(A_LINE + B_LINE, encoding="utf-8")
        self.git("add", "-A", at=worktree)
        self.git("commit", "-m", "merged by hand", at=worktree)
        return self.git("rev-parse", branch)

    def lines_on(self, branch: str) -> set[str]:
        return set(self.git("show", f"{branch}:{SHARED}").splitlines(keepends=False))

    def holds_both_lines(self, branch: str) -> bool:
        return self.lines_on(branch) >= {A_LINE.strip(), B_LINE.strip()}


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_two_merged_bases_of_one_run_share_one_bases_story_and_the_run_replays_from_its_events(world: World) -> None:
    c, d = world.blocked_story("Story C"), world.blocked_story("Story D")

    report = world.run()

    status = world.status(report["run_id"])
    assert (
        report["done"], [story["card_id"] for story in status["stories"]].count("bases"),
        sorted(world.resolvers(report["run_id"], "bases")),
        [world.last_checkpoint(f"base-{story}") for story in (c, d)],
    ) == (True, 1, sorted([f"base-{c}", f"base-{d}"]), ["done", "done"])
    assert world.resolvers(report["run_id"], "integrate")
    assert status["integrity"] == REPLAYS_CLEAN


def test_a_base_whose_resolver_does_not_finish_is_left_mid_merge_and_a_resume_continues_it(world: World) -> None:
    c = world.blocked_story("Story C")
    base, card = world.base_of(c), f"base-{c}"

    escalated = world.run(resolver=RESOLVER_REFUSE, exits=(1,))

    assert (world.last_checkpoint(card), world.unfinished_merge(base)) == ("escalated", True)
    assert world.status(escalated["run_id"])["integrity"] == REPLAYS_CLEAN
    assert world.resolvers(escalated["run_id"], "bases")[card] == [("resolve", 2)]

    resumed = world.resume(escalated["run_id"])

    assert (
        resumed["done"], world.last_checkpoint(card), world.unfinished_merge(base), world.holds_both_lines(base),
        world.resolvers(escalated["run_id"], "bases")[card],
    ) == (True, "done", False, True, [("resolve", 3), ("verify", 0)])


def test_a_resolver_paused_after_its_merge_is_parked_and_a_resume_continues_at_verify(world: World) -> None:
    c = world.blocked_story("Story C")
    base, card = world.base_of(c), f"base-{c}"

    run_id = world.run_paused_after_the_base_merge()

    assert (world.last_checkpoint(card), world.resolvers(run_id, "bases")[card]) == ("parked", [("resolve", 1)])
    assert world.status(run_id)["integrity"] == REPLAYS_CLEAN
    merged = world.git("rev-parse", base)

    resumed = world.resume(run_id)

    assert (resumed["done"], world.git("rev-parse", base), world.last_checkpoint(card)) == (True, merged, "done")
    assert world.resolvers(run_id, "bases")[card] == [("resolve", 1), ("verify", 0)]


def test_a_relaunch_keeps_the_base_a_person_merged_and_adds_back_its_removed_worktree(world: World) -> None:
    c = world.blocked_story("Story C")
    base = world.base_of(c)
    world.run(resolver=RESOLVER_REFUSE, exits=(1,))
    worktree = world.worktree_of(base)
    by_hand = world.finish_by_hand(base)
    world.git("worktree", "remove", "--force", str(worktree))

    relaunched = world.run()

    assert (
        relaunched["done"], world.git("rev-parse", base), world.worktree_of(base),
        world.resolvers(relaunched["run_id"], "bases"),
    ) == (True, by_hand, worktree, {})


def test_an_unfinished_integration_merge_is_left_for_a_person_whose_commit_a_relaunch_keeps(world: World) -> None:
    escalated = world.run(resolver=RESOLVER_REFUSE, exits=(1,))

    assert (world.unfinished_merge(INTEGRATION), world.last_checkpoint(world.b)) == (True, "escalated")
    assert world.status(escalated["run_id"])["integrity"] == REPLAYS_CLEAN
    by_hand = world.finish_by_hand(INTEGRATION)

    relaunched = world.run()

    assert (
        relaunched["done"], world.git("rev-parse", INTEGRATION), world.resolvers(relaunched["run_id"], "integrate"),
    ) == (True, by_hand, {})
