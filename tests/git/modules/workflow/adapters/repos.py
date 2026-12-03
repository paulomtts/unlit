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
    git(root, "config", "user.email", "tests@example.com")
    git(root, "config", "user.name", "unlit tests")
    git(root, "config", "commit.gpgsign", "false")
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
