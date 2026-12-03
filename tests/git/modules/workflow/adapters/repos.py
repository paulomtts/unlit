"""Repositories built in a test's temporary folder through `GitCli` itself, on `main`, with a repository-local identity,
so no test depends on the machine's global git configuration."""

import shutil
from collections.abc import Mapping, Sequence
from contextlib import suppress
from pathlib import Path

from unlit.modules.workflow.adapters.git_cli import GitCli
from unlit.modules.workflow.domain.errors import GitError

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


IDENTITY = "unlit tests <tests@example.com>"
"""The committer every repository of this tier is given."""

DRAFT_AUTHOR = "Draft Author <draft@example.com>"
"""A foreign author, so a rewrite that kept only the repository's identity would show."""

DRAFTS = (
    ("drafts/a.md", "draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\n", f"{DRAFT_AUTHOR} 981153306 +0530",
     f"{IDENTITY} 1015243567 -0700"),
    ("drafts/b.md", "stamped by an earlier plan\n\nPlan-Hash: 0123abcd\n", f"{IDENTITY} 1049519228 +0100",
     f"{IDENTITY} 1083827289 +0000"),
    ("drafts/c.md", "draft plan\n", f"{IDENTITY} 1118142550 -0300", f"{IDENTITY} 1152317411 +0900"),
)
"""Drafts A (unstamped, a `Co-Authored-By` block), B (stamped by another plan) and C (unstamped): each its file, message,
author line and committer line, dates and time zones literal."""

SIGNATURE = ("gpgsig -----BEGIN PGP SIGNATURE-----", " ", " iQEzBAABCAAdFiEEfake", " -----END PGP SIGNATURE-----")
"""A signature header and its continuation lines, as a signed commit carries them."""


def commit_object(
    folder: Path, tree: str, parent: str | None, author: str, committer: str, message: str, extra_headers: Sequence[str] = (),
) -> str:
    """Write the commit object whose raw text is exactly `tree`, `parent` (none when `None`), `author`, `committer`,
    `extra_headers`, a blank line and `message`, through a file beside `folder`, outside the repository; returns its
    sha."""
    lines = [f"tree {tree}", *([f"parent {parent}"] if parent is not None else []), f"author {author}",
             f"committer {committer}", *extra_headers]
    text = folder.parent / "commit-object"
    text.write_bytes(("\n".join(lines) + "\n\n" + message).encode("utf-8"))
    return git(folder, "hash-object", "-t", "commit", "-w", str(text)).strip()


def drafts(root: Path) -> dict[str, str]:
    """Cut `task` off `main` in the repository at `root` and check it out, then commit drafts A, B and C on it as `DRAFTS`
    says, each a `commit_object` of the tree holding its file and the ones before, and move `task` to C. Returns the shas
    `base`, `a`, `b`, `c`, the trees `a_tree`, `b_tree`, `c_tree`, and `c_short`, C's first 8 characters."""
    git(root, "checkout", "-q", "-b", "task")
    shas = {"base": git(root, "rev-parse", "HEAD").strip()}
    parent = shas["base"]
    for key, (name, message, author, committer) in zip("abc", DRAFTS, strict=True):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}\n", encoding="utf-8")
        git(root, "add", "--", name)
        tree = git(root, "write-tree").strip()
        parent = commit_object(root, tree, parent, author, committer, message)
        shas[key], shas[f"{key}_tree"] = parent, tree
    git(root, "update-ref", "refs/heads/task", parent)
    shas["c_short"] = parent[:8]
    return shas


def make_tip(repo: Path, tmp: Path, branch: str, files: Mapping[str, str]) -> str:
    """Cut `branch` from `main` in a throwaway worktree under `tmp`, write and commit `files` there (each name to its
    text), then remove that worktree, so the story exists only as a branch. Returns the branch's commit."""
    scratch = tmp / f"scratch-{branch.replace('/', '-')}"
    git(repo, "worktree", "add", "-q", str(scratch), "-b", branch, "main")
    for name, body in files.items():
        (scratch / name).write_text(body, encoding="utf-8")
        git(scratch, "add", "--", name)
    git(scratch, "commit", "-q", "-m", f"work on {branch}")
    head = git(scratch, "rev-parse", "HEAD").strip()
    git(repo, "worktree", "remove", str(scratch))
    return head


def leave_a_conflict(repo: Path, wt: Path, tmp: Path) -> str:
    """Make stories `m5/story-a` and `m5/story-b`, each writing `a.js` its own way, add `wt` on a new `m5-integrate` cut
    from `main`, merge story-a into it, then merge story-b, which conflicts on `a.js` and is left in progress. Returns
    story-b's commit."""
    make_tip(repo, tmp, "m5/story-a", {"a.js": "from story a\n"})
    tip_b = make_tip(repo, tmp, "m5/story-b", {"a.js": "from story b\n"})
    git(repo, "worktree", "add", "-q", str(wt), "-b", "m5-integrate", "main")
    git(wt, "merge", "--no-ff", "--no-edit", "m5/story-a")
    with suppress(GitError):
        git(wt, "merge", "--no-ff", "--no-edit", "m5/story-b")
    return tip_b
