"""The runs module's rig: the program as `bootstrap/` wires it, over the edge fakes, with real `git` in a sandbox
repository copied from one template per test process, and its starting state written through the real CLI and the
real run store."""
import shutil
import subprocess
from collections.abc import Mapping, Sequence
from itertools import count
from pathlib import Path

from tests.fakes.edges import REPO, SANDBOX

SILENT_PROFILE = ""
"""An `unlit.toml` that sets nothing."""

VERIFIED_PROFILE = '[verify]\ncommands = ["true"]\n'
"""An `unlit.toml` whose one verify command is `true`."""

TEMPLATE: Path = SANDBOX.parent / "template"
"""The repository every `a_repository` copies, built once per test process beside `SANDBOX`."""

_FILES = count(1)


def git(repository: Path, *args: str) -> str:
    """Run `git -C <repository> <args>` as a child process and answer its stdout; a non-zero exit raises
    `subprocess.CalledProcessError`."""
    return subprocess.run(["git", "-C", str(repository), *args], check=True, capture_output=True, text=True).stdout


def a_repository(
    branches: Mapping[str, Sequence[str]] | None = None,
    profile: str | None = SILENT_PROFILE,
    *,
    cut_from: Mapping[str, str] | None = None,
) -> Path:
    """`REPO`, copied from `TEMPLATE` (`main` with one commit `first` and a `.gitignore` holding `.claude/`), left clean
    on `main`.

    `profile`, when not `None`, is committed on `main` as `unlit.toml`. Each branch of `branches`, in order, is cut from
    `cut_from.get(name, "main")` and gets one commit per message: `<path>=<text>` writes `text` as the whole of `path`,
    any other message adds a file no other commit adds. A name `origin/<rest>` is made as `refs/remotes/origin/<rest>`.
    `REPO` already existing raises `FileExistsError`; a `git` failure, a `cut_from` that resolves to nothing among them,
    raises `subprocess.CalledProcessError`.
    """
    shutil.copytree(_template(), REPO)
    if profile is not None:
        (REPO / "unlit.toml").write_text(profile, encoding="utf-8")
        git(REPO, "add", "unlit.toml")
        git(REPO, "commit", "-q", "-m", "profile")
    for name, messages in (branches or {}).items():
        _branch(name, (cut_from or {}).get(name, "main"), messages)
    git(REPO, "checkout", "-q", "main")
    return REPO


def _template() -> Path:
    if not TEMPLATE.exists():
        building = TEMPLATE.with_name(f"{TEMPLATE.name}-building")
        shutil.rmtree(building, ignore_errors=True)
        building.mkdir()
        git(building, "init", "-q", "-b", "main")
        git(building, "config", "user.email", "tester@example.invalid")
        git(building, "config", "user.name", "Tester")
        (building / ".gitignore").write_text(".claude/\n", encoding="utf-8")
        git(building, "add", "--all")
        git(building, "commit", "-q", "-m", "first")
        building.rename(TEMPLATE)
    return TEMPLATE


def _branch(name: str, base: str, messages: Sequence[str]) -> None:
    remote = name.startswith("origin/")
    if remote:
        git(REPO, "checkout", "-q", "--detach", base)
    else:
        git(REPO, "checkout", "-q", "-b", name, base)
    for message in messages:
        path, written, text = message.partition("=")
        target = REPO / path if written else REPO / f"commit-{next(_FILES)}.txt"
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text if written else f"{message}\n", encoding="utf-8")
        git(REPO, "add", "--all")
        git(REPO, "commit", "-q", "-m", message)
    if remote:
        git(REPO, "update-ref", f"refs/remotes/{name}", "HEAD")
