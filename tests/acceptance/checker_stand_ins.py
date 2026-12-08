"""The stand-ins of a run whose repository names a checker: the checker, the fixer, and the files that install them.

`install_claude` puts the fixer on a `bin` folder as `claude`, beside the scripted stand-in it hands every phase but
`fix` to; `seed_repository` commits the checker and a profile naming it, with the file names the checker needs. The
fixer reads its mode from the variable `FIXER_MODE_ENV`; the checker reports `FINDING` until the file `MARKER` exists
in the worktree it checks, and, when given file names, only while every one of them exists there. A test gives a
card's implement phase extra files through the JSON object `<repo>/.git/<IMPLEMENT_EDITS>`, keyed by branch.
"""

import json
import shlex
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).parent
"""The folder of this module and of the two stand-in scripts."""

CHECKER = HERE / "fake_checker.py"
"""The checker stand-in, copied into a repository as `check.py`."""

FIXER = HERE / "fake_fixer.py"
"""The fixer stand-in, installed as the executable `claude`."""

FAKE_CLAUDE = HERE.parent / "scenario" / "fake_claude.py"
"""The scripted stand-in for `claude` the fixer hands every phase but `fix` to; read, never edited."""

FINDING = "the marker checked-ok is missing"
"""The message of the one finding the checker reports while the marker is missing."""

MARKER = "checked-ok"
"""The file whose presence in the worktree makes the checker report no finding."""

IMPLEMENT_EDITS = "fake-claude-implement-edits"
"""The file, in the repository's git folder, whose JSON object maps a branch to the `{path: content}` the scripted
stand-in writes in that branch's implement phase, after and over its own `IMPLEMENTATION`."""

IMPLEMENTATION = "IMPLEMENTATION.md"
"""The file the scripted stand-in writes in every implement phase, naming the card's own plan."""

FIXER_MODE_ENV = "FAKE_FIXER_MODE"
"""The environment variable that says what the fixer does in the `fix` phase."""

MARK = "mark"
"""The fixer mode that commits `MARKER`."""

IDLE = "idle"
"""The fixer mode that changes nothing and says so."""

PROFILE = "profile"
"""The fixer mode that commits a change to `unlit.toml`, a protected path."""

LINK = "link"
"""The fixer mode that commits `MARKER` and `unlit.toml` replaced by a link to an identical copy."""

HIDDEN = "hidden"
"""The fixer mode that commits `MARKER` and a cut `unlit.toml`, then hides that change from `git status`."""

CACHE = "cache"
"""The fixer mode that commits `MARKER` and leaves an ignored cache file under `GUARD`."""

GUARD_EDIT = "guard"
"""The fixer mode that commits `MARKER` and a change to `GUARD_RULE`."""

LOOSE = "loose"
"""The fixer mode that writes `MARKER` and commits nothing."""

EXCLUDE = "exclude"
"""The fixer mode that commits `MARKER` and plants `PLANTED` under `GUARD`, hidden by the repository's `info/exclude`."""

REPLACE = "replace"
"""The fixer mode that commits `MARKER` and a cut `unlit.toml`, then hides that commit behind a replace ref."""

PLANTED = "guard/planted.txt"
"""The file the `exclude` and `selfignore` modes plant."""

SELF_IGNORE = "selfignore"
"""The fixer mode that commits `MARKER` and plants `PLANTED` beside a new `guard/.gitignore` that ignores itself."""

ABOVE_IGNORE = "aboveignore"
"""The fixer mode that commits `MARKER` and plants `DEEP_PLANTED`, hidden by a new `guard/.gitignore` above `DEEP` that
ignores itself."""

DEEP = "guard/deep/"
"""A folder under `GUARD` a test protects alone; `seed_repository` commits `DEEP_KEEP` in it."""

DEEP_KEEP = "guard/deep/keep.txt"
"""The one file `seed_repository` commits in `DEEP`."""

DEEP_PLANTED = "guard/deep/planted.txt"
"""The file the `aboveignore` mode plants."""

GUARD = "guard/"
"""A folder a test protects in the profile; `seed_repository` commits `GUARD_RULE` in it."""

GUARD_RULE = "guard/rule.txt"
"""The one file of `GUARD`."""

FOURTEEN = (
    "worktree", "explore", "mark_in_progress", "plan_check", "spec", "validate_spec", "plan", "validate_plan",
    "mark_validated", "docs_commit", "implement", "review", "verify", "mark_done",
)
"""The phases of the `task` workflow with no checker, in order."""


def install_claude(bin_dir: Path) -> None:
    """Write the fixer as the executable `<bin_dir>/claude`, run by this interpreter, and a verbatim copy of the
    scripted stand-in as `<bin_dir>/fake_claude.py`. `bin_dir` must exist; existing files are replaced."""
    claude = bin_dir / "claude"
    claude.write_text(f"#!{sys.executable}\n" + FIXER.read_text(encoding="utf-8"), encoding="utf-8")
    claude.chmod(0o755)
    (bin_dir / "fake_claude.py").write_text(FAKE_CLAUDE.read_text(encoding="utf-8"), encoding="utf-8")


def seed_repository(
    repo: Path, *, max_fixes: int | None, files: tuple[str, ...] = (), protected: tuple[str, ...] = (),
) -> None:
    """Write `check.py` (the checker), `GUARD_RULE`, `DEEP_KEEP` and `unlit.toml` into the git repository `repo` and commit them on
    its current branch. The profile is `version = 1` and, unless `max_fixes` is `None`, a `[check]` table whose one
    command runs `check.py` with this interpreter, followed by each of `files` shell-quoted, whose `max_fixes` is
    `max_fixes` and whose `protected` is `protected`."""
    (repo / "check.py").write_text(CHECKER.read_text(encoding="utf-8"), encoding="utf-8")
    (repo / GUARD_RULE).parent.mkdir(exist_ok=True)
    (repo / GUARD_RULE).write_text("keep the guard\n", encoding="utf-8")
    (repo / DEEP_KEEP).parent.mkdir(exist_ok=True)
    (repo / DEEP_KEEP).write_text("keep\n", encoding="utf-8")
    profile = "version = 1\n"
    if max_fixes is not None:
        command = " ".join([shlex.quote(sys.executable), "check.py", *(shlex.quote(name) for name in files)])
        profile += (
            f"\n[check]\ncommands = [{json.dumps(command)}]\nmax_fixes = {max_fixes}\n"
            f"protected = {json.dumps(list(protected))}\n"
        )
    (repo / "unlit.toml").write_text(profile, encoding="utf-8")
    subprocess.run(["git", "-C", str(repo), "add", "check.py", GUARD_RULE, DEEP_KEEP, "unlit.toml"], check=True, capture_output=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-m", "seed the checker"], check=True, capture_output=True)
