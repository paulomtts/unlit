"""What the steps of `DocsCommitService` are given and what git answers them, as `FakeGitPort` scripts: the usual
arguments, the documents' bodies and their hash, the documents as `wired(files=...)` writes them, and the argv of each
command the step runs. Every builder takes the worktree as `worktree`, `WT` (the wired worktree, under the sandbox)
unless given; the branch builders script a task branch's commits as 40-character fake shas."""

import hashlib
from collections.abc import Mapping, Sequence
from pathlib import Path

from tests.modules.workflow.application.wired import WT as WORKTREE
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.errors import GitError

WT = str(WORKTREE)
SPEC = "docs/superpowers/specs/task-commit-the-spec-and-ba15da20.md"
PLAN = "docs/superpowers/plans/task-commit-the-spec-and-ba15da20.md"
TITLE = "Commit the spec and plan with the Plan-Hash trailer"
SUBJECT = f"docs: add spec and plan for {TITLE}"
SPEC_BODY = "# spec\n\nthe design.\n"
PLAN_BODY = "# plan\n\nthe steps.\n<!-- task-pipeline: validated -->\n"
DIGEST = "28140e8b"
STAGED_BOTH = f"{PLAN}\n{SPEC}\n"
PLAN_SUBJECT = f"docs: add plan for {TITLE}"
SPEC_SUBJECT = f"docs: add spec for {TITLE}"
SPEC_DIGEST = "569a1c8b"
EDITED_SPEC_BODY = "# spec\n\nthe design, revised.\n"
EDITED_SPEC_DIGEST = "44610932"


def documents(plan: bytes | str = PLAN_BODY, worktree: str = WT) -> dict[Path, bytes | str]:
    """The spec and the plan (`plan` its body) under `worktree`, by path, as `wired(files=...)` writes them."""
    root = Path(worktree)
    return {root / SPEC: SPEC_BODY, root / PLAN: plan}


def ignore(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether git ignores `path`."""
    return ("-C", worktree, "check-ignore", "-q", "--", path)


def not_ignored(path: str, worktree: str = WT) -> GitError:
    """What git raises when it does not ignore `path`: exit 1, no output."""
    return GitError("no output", argv=list(ignore(path, worktree)), exit_code=1)


def tracked(worktree: str = WT) -> dict[tuple[str, ...], GitError]:
    """The answers that say git ignores neither document."""
    return {ignore(SPEC, worktree): not_ignored(SPEC, worktree), ignore(PLAN, worktree): not_ignored(PLAN, worktree)}


def listed(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the files git tracks in the plans and specs folders."""
    return ("-C", worktree, "ls-files", "--", "docs/superpowers/plans", "docs/superpowers/specs")


def add(worktree: str = WT) -> tuple[str, ...]:
    """The argv that stages the two documents."""
    return ("-C", worktree, "add", "--", SPEC, PLAN)


def staged(worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists which of the two documents the index changes."""
    return ("-C", worktree, "diff", "--cached", "--name-only", "--", SPEC, PLAN)


def log(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints every message reachable from `HEAD`."""
    return ("-C", worktree, "log", "--format=%B")


def commit(digest: str = DIGEST, subject: str = SUBJECT, worktree: str = WT) -> tuple[str, ...]:
    """The argv that commits only the two documents under `subject` and the trailer of `digest`."""
    return ("-C", worktree, "commit", "-m", subject, "-m", f"Plan-Hash: {digest}", "--", SPEC, PLAN)


def one_document(path: str, body: str, worktree: str = WT) -> dict[Path, bytes | str]:
    """The one document `path` (`body` its text) under `worktree`, by path, as `wired(files=...)` writes it."""
    return {Path(worktree) / path: body}


def add_one(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that stages the one document `path`."""
    return ("-C", worktree, "add", "--", path)


def staged_one(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether the index changes the one document `path`."""
    return ("-C", worktree, "diff", "--cached", "--name-only", "--", path)


def commit_one(path: str, digest: str, subject: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that commits only `path` under `subject` and the trailer of `digest`."""
    return ("-C", worktree, "commit", "-m", subject, "-m", f"Plan-Hash: {digest}", "--", path)


def dirty_one(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints what is dirty in the worktree, the one document `path` left out."""
    return ("-C", worktree, "status", "--porcelain", "--", ".", f":(exclude){path}")


BASE = "1" * 40
A, B, C = "a" * 40, "b" * 40, "c" * 40
A2, B2, C2 = "d" * 40, "e" * 40, "f" * 40
ORIGIN = "8" * 40
SHAS = {"base": BASE, "a": A, "b": B, "c": C, "a2": A2, "b2": B2, "c2": C2}
TREES = {"a": "2" * 40, "b": "3" * 40, "c": "4" * 40}
TASK = "refs/heads/task"
SCRATCH = "/scratch/unlit-docs-commit-fake/commit"
OTHER_HASH = "0123abcd"
IDENTITY = "unlit tests <tests@example.com>"
DRAFT_AUTHOR = "Draft Author <draft@example.com>"
CO_AUTHORED = "Co-Authored-By: Claude <noreply@anthropic.com>"
MESSAGES = {"a": f"draft spec\n\n{CO_AUTHORED}\n", "b": f"stamped by an earlier plan\n\nPlan-Hash: {OTHER_HASH}\n",
            "c": "draft plan\n"}
STAMPED = {"a": f"draft spec\n\n{CO_AUTHORED}\nPlan-Hash: {DIGEST}\n", "b": MESSAGES["b"], "c": f"draft plan\n\nPlan-Hash: {DIGEST}\n"}
AUTHORS = {"a": f"{DRAFT_AUTHOR} 981153306 +0530", "b": f"{IDENTITY} 1049519228 +0100", "c": f"{IDENTITY} 1118142550 -0300"}
COMMITTERS = {"a": f"{IDENTITY} 1015243567 -0700", "b": f"{IDENTITY} 1083827289 +0000", "c": f"{IDENTITY} 1152317411 +0900"}
OLD = "7fc72f9f" + "0" * 32
OLD_MESSAGE = "old work\n\nPlan-Hash: 11111111\n"
STALE = "refs/unlit/stale/task/7fc72f9f-20261203T020707Z"


def raw(tree: str, parent: str | None, author: str, committer: str, message: str, extra_headers: Sequence[str] = ()) -> str:
    """The `cat-file commit` text of a commit: its headers (no `parent` line when `parent` is `None`, `extra_headers`
    after `committer`), a blank line, and `message` as given."""
    lines = [f"tree {tree}", *([f"parent {parent}"] if parent is not None else []), f"author {author}",
             f"committer {committer}", *extra_headers]
    return "\n".join(lines) + "\n\n" + message


def resolves(rev: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `rev` names a commit."""
    return ("-C", worktree, "rev-parse", "--verify", "--quiet", f"{rev}^{{commit}}")


def unresolved(rev: str, worktree: str = WT) -> GitError:
    """What git raises when `rev` names no commit: exit 1, no output."""
    return GitError("no output", argv=list(resolves(rev, worktree)), exit_code=1)


def head_ref(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the ref `HEAD` points at."""
    return ("-C", worktree, "symbolic-ref", "-q", "HEAD")


def head_tip(worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the commit `HEAD` names."""
    return ("-C", worktree, "rev-parse", "--verify", "HEAD^{commit}")


def excluding(origin: bool = False) -> list[str]:
    """The revisions the task range leaves out: `^main`, and `^origin/main` when origin resolves."""
    return ["^main", "^origin/main"] if origin else ["^main"]


def listing(excluded: Sequence[str], worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the task commits newest first, each with its parents."""
    return ("-C", worktree, "rev-list", "--parents", "HEAD", *excluded, "--")


def ordered(tip: str, excluded: Sequence[str], worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the task commits up to `tip` oldest first, each with its parents."""
    return ("-C", worktree, "rev-list", "--reverse", "--topo-order", "--parents", tip, *excluded, "--")


def cat(sha: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints the raw commit `sha`."""
    return ("-C", worktree, "cat-file", "commit", sha)


def hashed(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that writes the commit object whose text is the file at `path`."""
    return ("-C", worktree, "hash-object", "-t", "commit", "-w", path)


def moved(ref: str, new: str, old: str, digest: str = DIGEST, worktree: str = WT) -> tuple[str, ...]:
    """The argv that moves `ref` from `old` to `new` under the backfill's reflog message."""
    return ("-C", worktree, "update-ref", "-m", f"docs_commit: backfill Plan-Hash {digest}", ref, new, old)


def dirty(spec: str = SPEC, plan: str = PLAN, worktree: str = WT) -> tuple[str, ...]:
    """The argv that prints what is dirty in the worktree, the two documents left out."""
    return ("-C", worktree, "status", "--porcelain", "--", ".", f":(exclude){spec}", f":(exclude){plan}")


def under_head(excluded: Sequence[str] = ("^main",), worktree: str = WT) -> tuple[str, ...]:
    """The argv that lists the local branches whose tip is on `HEAD` and on none of `excluded`."""
    unmerged = [word for revision in excluded for word in ("--no-merged", revision.removeprefix("^"))]
    return ("-C", worktree, "for-each-ref", "--format=%(refname)", "--merged", "HEAD", *unmerged, "refs/heads/")


def preserve(ref: str, tip: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that writes `ref` at `tip`."""
    return ("-C", worktree, "update-ref", ref, tip)


def is_ancestor(base: str = "main", worktree: str = WT) -> tuple[str, ...]:
    """The argv that asks whether `base` is an ancestor of `origin/<base>`."""
    return ("-C", worktree, "merge-base", "--is-ancestor", base, f"origin/{base}")


def reset(target: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that moves the branch, the index and the worktree to `target`."""
    return ("-C", worktree, "reset", "--hard", "-q", target)


def saved(path: str, worktree: str = WT) -> tuple[str, ...]:
    """The argv that writes the file at `path` into git's object store and prints the blob."""
    return ("-C", worktree, "hash-object", "-w", "--", path)


def blob_of(path: str) -> str:
    """The blob `saved(path)` answers: 40 hex characters, one per distinct path."""
    return hashlib.sha1(path.encode("utf-8")).hexdigest()


def restored(path: str, worktree: str = WT) -> list[tuple[str, ...]]:
    """The two calls that put `blob_of(path)` back in the index and on disk."""
    return [("-C", worktree, "update-index", "--add", "--cacheinfo", f"100644,{blob_of(path)},{path}"),
            ("-C", worktree, "checkout-index", "-f", "--", path)]


def retire_probes(origin: bool = False, worktree: str = WT) -> list[tuple[str, ...]]:
    """The retirement's first four calls: the base, the head ref, origin, and the newest-first listing."""
    return [resolves("main", worktree), head_ref(worktree), resolves("origin/main", worktree),
            listing(excluding(origin), worktree)]


def backfill_probes(tip: str, origin: bool = False, worktree: str = WT) -> list[tuple[str, ...]]:
    """The backfill's first five calls: the base, the head ref, the tip, origin, and the oldest-first listing of `tip`."""
    return [resolves("main", worktree), head_ref(worktree), head_tip(worktree), resolves("origin/main", worktree),
            ordered(tip, excluding(origin), worktree)]


def probes(tip: str, worktree: str = WT) -> list[tuple[str, ...]]:
    """The nine calls the step makes on `main` with no origin and nothing on top of the base, `tip` being `HEAD`."""
    return [*retire_probes(worktree=worktree), *backfill_probes(tip, worktree=worktree)]


def on_main(tip: str, worktree: str = WT) -> dict[tuple[str, ...], str | GitError]:
    """The answers of `probes(tip)`: on `main`, no origin, empty ranges."""
    return {resolves("main", worktree): f"{tip}\n", head_ref(worktree): "refs/heads/main\n",
            resolves("origin/main", worktree): unresolved("origin/main", worktree), listing(["^main"], worktree): "",
            head_tip(worktree): f"{tip}\n", ordered(tip, ["^main"], worktree): ""}


def on_task(
    tip: str, newest_first: str, oldest_first: str, raws: Mapping[str, str], origin: bool = False, worktree: str = WT,
) -> dict[tuple[str, ...], object]:
    """The answers of a branch `task` off `main` at `tip`: the two listings as given, the `cat-file` text of each sha of
    `raws`, origin resolving at `ORIGIN` only when `origin`."""
    return {resolves("main", worktree): f"{BASE}\n", head_ref(worktree): f"{TASK}\n",
            resolves("origin/main", worktree): f"{ORIGIN}\n" if origin else unresolved("origin/main", worktree),
            listing(excluding(origin), worktree): newest_first, head_tip(worktree): f"{tip}\n",
            ordered(tip, excluding(origin), worktree): oldest_first,
            **{cat(sha, worktree): text for sha, text in raws.items()}}


def draft_raws(shas: Mapping[str, str] = SHAS) -> dict[str, str]:
    """The `cat-file commit` texts of drafts A (unstamped, a `Co-Authored-By` block, a foreign author), B (stamped by
    another plan) and C (unstamped), keyed `a`, `b`, `c`, on the shas of `shas`."""
    parents = {"a": shas["base"], "b": shas["a"], "c": shas["b"]}
    return {key: raw(TREES[key], parents[key], AUTHORS[key], COMMITTERS[key], MESSAGES[key]) for key in "abc"}


def rebuilt_raws(shas: Mapping[str, str] = SHAS) -> dict[str, str]:
    """The texts the backfill writes for A, B and C: each on the rebuilt parent, A and C with this plan's trailer."""
    parents = {"a": shas["base"], "b": shas["a2"], "c": shas["b2"]}
    return {key: raw(TREES[key], parents[key], AUTHORS[key], COMMITTERS[key], STAMPED[key]) for key in "abc"}


def drafted(worktree: str = WT, shas: Mapping[str, str] = SHAS, digest: str = DIGEST) -> dict[tuple[str, ...], object]:
    """The answers of a branch `task` holding drafts A, B and C on `main` with no origin, rewritten to A2, B2 and C2
    under `digest`."""
    s = shas
    raws = draft_raws(shas)
    return {**on_task(s["c"], f"{s['c']} {s['b']}\n{s['b']} {s['a']}\n{s['a']} {s['base']}\n",
                      f"{s['a']} {s['base']}\n{s['b']} {s['a']}\n{s['c']} {s['b']}\n",
                      {s[key]: raws[key] for key in "abc"}, worktree=worktree),
            hashed(SCRATCH, worktree): [f"{s['a2']}\n", f"{s['b2']}\n", f"{s['c2']}\n"],
            moved(TASK, s["c2"], s["c"], digest=digest, worktree=worktree): ""}


def backfilled_calls(worktree: str = WT, shas: Mapping[str, str] = SHAS, digest: str = DIGEST) -> list[tuple[str, ...]]:
    """The backfill's calls on `drafted`'s branch: probes, three `cat-file`s, three `hash-object`s, one `update-ref`
    under `digest`."""
    s = shas
    return [*backfill_probes(s["c"], worktree=worktree), cat(s["a"], worktree), cat(s["b"], worktree),
            cat(s["c"], worktree), hashed(SCRATCH, worktree), hashed(SCRATCH, worktree), hashed(SCRATCH, worktree),
            moved(TASK, s["c2"], s["c"], digest=digest, worktree=worktree)]


def drafted_calls(worktree: str = WT, shas: Mapping[str, str] = SHAS, digest: str = DIGEST) -> list[tuple[str, ...]]:
    """The step's calls on `drafted`'s branch after the `check-ignore`s: the retirement stops at C, then the backfill."""
    return [*retire_probes(worktree=worktree), cat(shas["c"], worktree), *backfilled_calls(worktree, shas, digest)]


def old(message: str = OLD_MESSAGE) -> str:
    """The `cat-file commit` text of `OLD`, on `BASE`, carrying `message`."""
    return raw(TREES["a"], BASE, AUTHORS["b"], COMMITTERS["b"], message)


class Scratched:
    """`GitPort` over `git` for the docs backfill: a `hash-object -t commit -w <path>` is passed on with `<path>` given as
    `SCRATCH`, after the path is noted in `held` and the bytes of the file there in `written`; any other argv is passed
    on as it is."""

    def __init__(self, git: GitPort) -> None:
        self._git = git
        self.held: list[Path] = []
        self.written: list[bytes] = []

    def run(self, argv: Sequence[str], *, timeout: float | None = None) -> str:
        if list(argv[2:6]) == ["hash-object", "-t", "commit", "-w"] and len(argv) == 7:
            path = Path(argv[6])
            self.held.append(path)
            self.written.append(path.read_bytes())
            argv = [*argv[:6], SCRATCH]
        return self._git.run(argv, timeout=timeout)
