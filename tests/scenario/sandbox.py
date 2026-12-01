"""A sandbox for one scenario: a git repository that is a `brd` board, private data folders and the stand-in `claude`.

Everything lies inside one base folder. The sandbox's environment points `brd`'s data, config and state folders and
git's global config into that folder, drops every inherited `GIT_` and `FAKE_CLAUDE_` variable, and puts the folder
holding the stand-in first on `PATH`. The process's own environment is never changed.
"""

import json
import os
import shutil
import subprocess
import sys
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any

STAND_IN_SOURCE = Path(__file__).with_name("fake_claude.py")
"""The stand-in's source, copied as the sandbox's `claude`."""

GIT_IDENTITY = (
    ("user", "name", "scenario tests"),
    ("user", "email", "scenario@example.com"),
    ("commit", "gpgsign", "false"),
)
"""The three settings of the sandbox's global git config: an identity, and no signing."""

STAND_IN_SWITCH_PREFIX = "FAKE_CLAUDE_"
"""Every switch of the stand-in starts with this; none is inherited by a sandbox."""

GIT_VARIABLE_PREFIX = "GIT_"
"""Every variable git reads starts with this; none is inherited by a sandbox."""


class SandboxError(RuntimeError):
    """The sandbox cannot be built, or a command run inside it failed."""


@dataclass(frozen=True)
class Sandbox:
    """One built sandbox: its folders, the stand-in's path and the environment child processes run with."""

    base: Path
    root: Path
    data_home: Path
    config_home: Path
    state_home: Path
    bin_dir: Path
    stand_in: Path
    env: Mapping[str, str]


def write_git_config(path: Path) -> Path:
    """Write the three `GIT_IDENTITY` settings to `path` as a git config file, and return `path`."""
    sections: dict[str, list[str]] = {}
    for section, key, value in GIT_IDENTITY:
        sections.setdefault(section, []).append(f"\t{key} = {value}\n")
    path.write_text("".join(f"[{name}]\n" + "".join(lines) for name, lines in sections.items()), encoding="utf-8")
    return path


def install_stand_in(bin_dir: Path) -> Path:
    """Write the stand-in as the executable `bin_dir / "claude"`, run by this interpreter, and return its path."""
    bin_dir.mkdir(parents=True, exist_ok=True)
    target = bin_dir / "claude"
    target.write_text(f"#!{sys.executable}\n" + STAND_IN_SOURCE.read_text(encoding="utf-8"), encoding="utf-8")
    target.chmod(0o755)
    return target


def _run(env: Mapping[str, str], cwd: Path, name: str, args: Sequence[str]) -> subprocess.CompletedProcess[str]:
    executable = shutil.which(name, path=env.get("PATH", ""))
    if executable is None:
        raise SandboxError(f"the {name} CLI must be on PATH for the scenario tier")
    return subprocess.run(
        [executable, *args], cwd=cwd, env=dict(env), capture_output=True, text=True, stdin=subprocess.DEVNULL
    )


def git(env: Mapping[str, str], cwd: Path, *args: str) -> str:
    """Run `git -C <cwd> <args>` with `env` and return its stdout; a non-zero exit raises `SandboxError`."""
    completed = _run(env, cwd, "git", ["-C", str(cwd), *args])
    if completed.returncode != 0:
        raise SandboxError(f"git {' '.join(args)} failed: {completed.stderr.strip()}")
    return completed.stdout


def brd(sandbox: Sandbox, *args: str) -> Any:
    """Run `brd <args>` in the sandbox's repository with its environment and return the `data` of its ok envelope.

    A non-zero exit, or output that is not an ok envelope, raises `SandboxError` naming the command and `brd`'s message.
    """
    completed = _run(sandbox.env, sandbox.root, "brd", args)
    try:
        envelope = json.loads(completed.stdout)
    except json.JSONDecodeError:
        envelope = None
    if isinstance(envelope, dict) and envelope.get("ok") is True and completed.returncode == 0:
        return envelope["data"]
    if isinstance(envelope, dict) and isinstance(envelope.get("error"), dict):
        detail = envelope["error"].get("message", "")
    else:
        detail = completed.stderr.strip()
    raise SandboxError(f"brd {' '.join(args)} failed: {detail}")


def add_card(sandbox: Sandbox, title: str, parent: str | None = None, blocked_by: Sequence[str] = ()) -> str:
    """Add a card to the sandbox's board, under `parent` and blocked by each of `blocked_by`, and return its id."""
    args = ["add", "--title", title]
    if parent is not None:
        args += ["--parent", parent]
    card = brd(sandbox, *args)["id"]
    for blocker in blocked_by:
        brd(sandbox, "block", card, "--by", blocker)
    return card


def _sandbox_env(base: Path, search_path: str, bin_dir: Path, gitconfig: Path) -> dict[str, str]:
    env = {
        name: value
        for name, value in os.environ.items()
        if not name.startswith(STAND_IN_SWITCH_PREFIX) and not name.startswith(GIT_VARIABLE_PREFIX)
    }
    env["PATH"] = f"{bin_dir}{os.pathsep}{search_path}"
    env["XDG_DATA_HOME"] = str(base / "data")
    env["XDG_CONFIG_HOME"] = str(base / "config")
    env["XDG_STATE_HOME"] = str(base / "state")
    env["GIT_CONFIG_GLOBAL"] = str(gitconfig)
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    return env


def build_sandbox(base: Path, *, search_path: str | None = None, board_name: str = "scenario-board") -> Sandbox:
    """Build a sandbox under `base`: a repository on `main` holding two commits, `base` and `brd init`, that is a board.

    `git` and `brd` are looked up on `search_path` (the current `PATH` when `None`); a missing one raises
    `SandboxError` before anything is written under `base`.
    """
    path = os.environ.get("PATH", "") if search_path is None else search_path
    for name in ("git", "brd"):
        if shutil.which(name, path=path) is None:
            raise SandboxError(f"the {name} CLI must be on PATH for the scenario tier")
    root = base / "project"
    folders = [root, base / "data", base / "config", base / "state", base / "bin"]
    for folder in folders:
        folder.mkdir(parents=True, exist_ok=True)
    gitconfig = write_git_config(base / "gitconfig")
    stand_in = install_stand_in(base / "bin")
    env = _sandbox_env(base, path, base / "bin", gitconfig)
    git(env, root, "init", "-b", "main")
    (root / "README.md").write_text("base\n", encoding="utf-8")
    git(env, root, "add", "README.md")
    git(env, root, "commit", "-m", "base")
    sandbox = Sandbox(
        base=base,
        root=root,
        data_home=base / "data",
        config_home=base / "config",
        state_home=base / "state",
        bin_dir=base / "bin",
        stand_in=stand_in,
        env=MappingProxyType(env),
    )
    brd(sandbox, "init", "--name", board_name)
    git(env, root, "add", "-A")
    git(env, root, "commit", "--allow-empty", "-m", "brd init")
    return sandbox
