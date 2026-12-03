"""Repositories built in a test's temporary folder through `GitCli` itself, on `main`, with a repository-local identity,
so no test depends on the machine's global git configuration."""

import shutil
from pathlib import Path

from unlit.modules.workflow.adapters.git_cli import GitCli

GIT = GitCli()


def git(folder: Path, *argv: str) -> str:
    """git's stdout for `argv` run in `folder`."""
    return GIT.run(["-C", str(folder), *argv])


def commit(folder: Path, name: str, body: str) -> str:
    """Write `name` in `folder`, commit it and return the new `HEAD`."""
    (folder / name).write_text(body, encoding="utf-8")
    git(folder, "add", name)
    git(folder, "commit", "-q", "-m", f"add {name}")
    return git(folder, "rev-parse", "HEAD").strip()


def init_repo(root: Path) -> Path:
    """A repository at `root` on `main` with one commit holding `README.md`."""
    root.mkdir(parents=True)
    GIT.run(["init", "-q", "-b", "main", str(root)])
    identify(root)
    commit(root, "README.md", "base\n")
    return root


def stale_worktree(repo: Path, worktree: Path, branch: str) -> str:
    """Add `worktree` on a new `branch`, commit `prior.txt` on it, then delete its folder as `rm -rf` would, leaving git's
    registration behind. Returns that commit."""
    git(repo, "worktree", "add", "-q", str(worktree), "-b", branch)
    head = commit(worktree, "prior.txt", "work from before the rm -rf\n")
    shutil.rmtree(worktree)
    return head


def names(folder: Path) -> list[str]:
    """The sorted names in `folder`, git's own `.git` left out."""
    return sorted(path.name for path in folder.iterdir() if path.name != ".git")


def registered(repo: Path) -> list[str]:
    """The path of every worktree `repo` has registered, in git's order."""
    return [line.removeprefix("worktree ") for line in git(repo, "worktree", "list", "--porcelain").splitlines()
            if line.startswith("worktree ")]


def identify(folder: Path) -> None:
    """Give the repository at `folder` a repository-local identity and no commit signing."""
    git(folder, "config", "user.email", "tests@example.com")
    git(folder, "config", "user.name", "unlit tests")
    git(folder, "config", "commit.gpgsign", "false")


def behind_origin(root: Path) -> tuple[Path, Path]:
    """A clone one commit behind its origin, and the repository that pushed that commit: a bare `origin.git` on `main`; a
    `seed` that commits `a` and pushes it; `local`, cloned from origin; then `upstream-only` committed in `seed`, pushed,
    and fetched into `local`, whose `main` stays at `a`. Returns `(local, seed)`."""
    origin = root / "origin.git"
    GIT.run(["init", "-q", "--bare", "-b", "main", str(origin)])
    seed = root / "seed"
    seed.mkdir(parents=True)
    GIT.run(["init", "-q", "-b", "main", str(seed)])
    identify(seed)
    commit(seed, "a", "a\n")
    git(seed, "remote", "add", "origin", str(origin))
    git(seed, "push", "-q", "origin", "main")
    local = root / "local"
    GIT.run(["clone", "-q", str(origin), str(local)])
    identify(local)
    commit(seed, "upstream-only", "upstream-only\n")
    git(seed, "push", "-q", "origin", "main")
    git(local, "fetch", "-q", "origin")
    return local, seed



SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
"""Where a task's spec is written, relative to its worktree."""

PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
"""Where a task's plan is written, relative to its worktree."""


def write_documents(root: Path) -> None:
    """Write the spec and the plan under `root` at `SPEC` and `PLAN`, their folders made."""
    for relative, body in ((SPEC, "# spec\n\nthe design.\n"), (PLAN, "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n")):
        path = root / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")


def ignore_documents(root: Path, source: str) -> None:
    """Make git ignore `docs/superpowers/` in the repository at `root`: `"gitignore"` commits a `.gitignore` holding the
    rule on the current branch; `"exclude"` writes it, uncommitted, to the file `git rev-parse --git-path info/exclude`
    names."""
    if source == "gitignore":
        (root / ".gitignore").write_text("docs/superpowers/\n", encoding="utf-8")
        git(root, "add", ".gitignore")
        git(root, "commit", "-q", "-m", "ignore docs/superpowers")
        return
    exclude = Path(git(root, "rev-parse", "--git-path", "info/exclude").strip())
    exclude = exclude if exclude.is_absolute() else root / exclude
    exclude.parent.mkdir(parents=True, exist_ok=True)
    exclude.write_text("docs/superpowers/\n", encoding="utf-8")
