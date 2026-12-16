# RC.47 tests(workflow): check_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/workflow/application/services/test_check_service.py` runs `CheckService` over the real files and the real suite logs of a `wired(...)` program, with `FakeGitPort` and `FakeCommandRunner` (edges) as the only fakes, in place of `FakeFiles`, `FakeSuiteLogs` and hand-built edge fakes; all 54 ids are kept.

**Architecture:** Each test builds one wired program through one helper, `a_check(...)`: the worktree is the wired `WT` (under the sandbox), made as a real folder that `FakeCommandRunner` also knows; the profile, the protected tree and its links are real files and real symlinks in the sandbox; `CheckService` gets `w.fakes.commands`, the real `ports.logs`, the real `ports.files` seen through `Seen` (a pass-through that notes each read and each question, the pattern of `Reads` in `services/test_merge_gate_service.py`, RC.41) and `w.fakes.git`. A test that judges a later state of the same tree builds the same service over a new `FakeGitPort` (`Check.over`), and changes the tree with real writes, unlinks and symlinks. Assertions on `FakeSuiteLogs.files`/`.asked` and `FakeFiles.files` become reads of the real files under `LOGS`.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 47, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_check_service.py` (593 lines).
- Deliverable: the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a fake or
  helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- Story F keeps `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper` and `FakeClock`; `FakeFiles` and `FakeSuiteLogs` go
  (when nothing names them any more).
- Recipe: record the ids; read; swap the wiring to `wired`; see each test fail for the right reason with its outcome
  flipped; move assertions from own-code fakes to the result, real reads, or edge fakes (`FakeGitPort.calls`,
  `FakeCommandRunner.calls`); inject failures at the edge or as a real sandbox condition, else drop the case by name
  (`Dropped: <id>: fake-only` / `moved to <test id>`); delete what nothing names; check ids and durations; gates; commit.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- Out of scope: the other Story F files, `tests/fakes/*`, `tests/scenario/`, `tests/soak/`, any change in `unlit/`.

### What the code says (code wins over the card)

- `CheckService(runner: CommandRunner, logs: SuiteLogs, files: Files, git: GitPort)`. It asks the worktree's existence
  of the *runner* (`runner.is_directory(text)`), so the worktree must be among `wired(folders=...)` (which are both
  made on disk and given to `FakeCommandRunner` as its `directories`). Of `files` it uses only `real_path`,
  `link_target`, `is_file`, `is_folder`, `read_bytes` (fingerprint) and `append_text` (`findings.json`). Of `logs` it
  uses `start` and `append`.
- `w.app.ports.workflow.logs` is the real `LocalSuiteLogs` (`unlit/modules/workflow/adapters/local_suite_logs.py`):
  `start` writes `stdout.log` and `stderr.log` empty (so a stale log is emptied), `append` appends to each.
  `w.app.ports.workflow.files` is the real `DiskFiles`: `link_target` is the link's text, never followed; `real_path`
  resolves links.
- `wired(...)` writes `files`, then makes `folders`, then makes `links` (so a link to a folder that `files` creates
  works). Calling `wired(...)` twice in one test writes into the same sandbox (a second symlink would fail), so a test
  that needs a second git builds a second `CheckService` over the same program (`Check.over`).
- The sandbox is `SANDBOX` (`tests/fakes/edges.py`, a `tempfile.mkdtemp` folder); it is emptied before every test by
  `tests/modules/workflow/application/conftest.py`. `/case/...` paths of the old file become sandbox paths:
  `WT` is `str(wired.WT)`, `OUTSIDE = SANDBOX / "outside"`, `LOGS = SANDBOX / "run" / "check.1"`,
  `MISSING = str(SANDBOX / "missing")`. Messages that name a path name the sandbox path.
- No row of `docs/project/engine-test-map/` names `test_check_service.py`
  (`grep -rn test_check_service docs/project/engine-test-map` is empty); `docs/project/engine-deviations.md` names
  the file as a pin, which stays true. No doc is updated.
- After this card `FakeFiles` is still named by `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`,
  `services/declared_workflows.py`, `ports/test_files.py`; `FakeSuiteLogs` by `helpers.py`,
  `services/declared_workflows.py`, `ports/test_suite_logs.py`. Neither is deleted; `LEGACY_WORKFLOW` keeps both.

## Global Constraints

- Tests run real code and fake only the edges (the ten edge fakes of spec section 4.1 plus `Mock(spec=Reexec)`); disk and SQLite are real, in the sandbox. No fake is added for `unlit`'s own code.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- A test keeps its path, its function name and its row ids; an id that goes is named in the commit body under `Dropped:` as `<id>: fake-only` or `<id>: moved to <test id>`.
- Never loosen the profile, a guard, a gate or an existing test's strength; `tests/architecture/test_rules.py` is not edited; `guards.dead-code.known` is not extended.
- `tests/scenario/` and `tests/soak/` are not edited.
- No test outside `tests/scenario/` reads or asserts on the wall clock.
- Where the card, the spec or the plan and the code disagree, the code wins; say so in the commit message.
- The repository is public: no private name, personal path or personal detail in code, tests or docs.
- The card starts no run, pushes nothing.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. **A file call no assertion sees any more.** The old tests asserted `files.listed == []` (no folder listed) and `files.asked == []` (no question asked). Expected: a listing, a `read_text` or a `same_place` still fails the test. Pinned in Step 3: `Seen` implements only the six methods `CheckService` uses, so any other call raises `AttributeError`; `asked` notes every question of the four it answers.
2. **`start` no longer proven.** `FakeSuiteLogs.asked == [LOGS, LOGS, LOGS]` proved one `start` and two `append`s. Expected: a check with an attempt folder empties stale logs before the first command. Pinned in Step 3: `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings` writes `stale\n` into both logs first and asserts neither holds it after, and the folder holds exactly the three files.
3. **A refusal that writes logs anyway.** Expected: a refused call (malformed argument, uncommitted worktree) leaves `LOGS` empty. Pinned in Step 3: `list(LOGS.iterdir()) == []` in the malformed test and in the committed test.
4. **A link's target named by the sandbox path.** Expected: the fingerprint holds `link <the sandbox path>`, never a `/case/...` path, and a protected folder that is a real symlink out reads `beyond a link`. Pinned in Step 3 by `TREE_PRINT` (built from `OUTSIDE`) and `test_a_listed_path_under_a_linked_folder_is_not_read`.
5. **A row that passes over real disk for the wrong reason** (the worktree not among the runner's folders, so every `run` is refused as "missing worktree" and a `pytest.raises(ValueError)` row passes regardless). Expected: each outcome kind fails with its outcome flipped. Pinned by Step 4 and by the `runner.calls`/`git.calls` assertions.

---

### Task 1: `services/test_check_service.py` runs the real code

**Files:**
- Modify (rewrite): `tests/modules/workflow/application/services/test_check_service.py`
- Test: the same file

**Interfaces:**
- Consumes: `wired(git=..., files=..., folders=..., links=..., commands=...) -> Wired`, `Wired.fakes.git: FakeGitPort`, `Wired.fakes.commands: FakeCommandRunner`, `Wired.app.ports.workflow.files: Files`, `Wired.app.ports.workflow.logs: SuiteLogs`, `WT: Path` from `tests/modules/workflow/application/wired.py`; `SANDBOX: Path` from `tests/fakes/edges.py`.
- Produces (inside the test file only): `Seen(files: Files)` with `read: list[Path]`, `asked: list[tuple[str, str]]`; `Check` (`service`, `runner`, `logs`, `files`, `git`, `over(answers) -> CheckService`); `a_check(git=None, commands=(), files=None, links=None, folders=(LOGS,)) -> Check`; `a_git(...) -> dict[tuple[str, ...], object]`; `tree_git(ignored=TREE_IGNORED) -> dict[tuple[str, ...], object]`; `a_tree() -> Check`; `put(path: Path, data: bytes) -> None`.

- [ ] **Step 1: Record the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_check_service.py > /tmp/before.txt; tail -1 /tmp/before.txt
uv run xarch where tests/modules/workflow/application/services/test_check_service.py
```
Expected: `54 tests collected`; `xarch where` says the file may import `tests/fakes/` and test code from `tests/modules/workflow/` only, and the module's `application/services/`, `application/ports/`, `domain/`.

- [ ] **Step 2: Read**

The file reaches `FakeFiles` (`a_service`, `a_tree`, inline), `FakeSuiteLogs` (`a_service`, inline), `FakeCommandRunner` (`a_runner`, edge) and `FakeGitPort` (`a_git`, edge); no helper module. The assertions that read an own-code fake: `files.read`, `files.asked`, `files.listed`, `files.files[...]`, `logs.asked`, `logs.files`. The `given` of each row as real state: the profile `unlit.toml` at the worktree root, a tree of protected files, two real symlinks (`architecture/link.md` to a file outside, `linked` to a folder outside), an attempt folder `LOGS`. No failure is injected into `FakeFiles` or `FakeSuiteLogs` (no `refused=`), so nothing needs a new real condition: every failure in the file is scripted on the runner or on git (edges).

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/workflow/application/services/test_check_service.py` with the file below. Every test name, every row and every id is unchanged; what changes is the wiring (`a_check`, `Check.over`), the paths (sandbox paths in place of `/case/...`), the tree (real files and symlinks, `TREE_FILES`/`TREE_LINKS`), the edits between runs (`put`, `unlink`, `symlink_to`), the file reads (`Seen` in place of `FakeFiles.read`/`.asked`; `.listed` goes because `Seen` has no `list_names`, so a listing raises) and the logs (real files under `LOGS` in place of `FakeSuiteLogs`).

```python
"""Integration: `CheckService` over `FakeCommandRunner`, `FakeGitPort`, and the real files and real suite logs of a
wired program; the worktree is the wired `WT` in the sandbox, its protected tree real files and real symlinks."""

import hashlib
import inspect
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

import pytest

from tests.fakes.edges import SANDBOX
from tests.fakes.fake_command_runner import FakeCommandRunner
from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.wired import WT as WORKTREE
from tests.modules.workflow.application.wired import wired
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.suite_logs import SuiteLogs
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.domain.command_result import CommandResult
from unlit.modules.workflow.domain.errors import CheckError, GitError, UncommittedError

ROOT = WORKTREE
WT = str(WORKTREE)
OUTSIDE = SANDBOX / "outside"
LOGS = SANDBOX / "run" / "check.1"
MISSING = str(SANDBOX / "missing")
PROFILE = b"[verify]\ncommands = []\n"
NONE_FOUND = CommandResult(0, '{"findings": []}\n', "")
ONE_FINDING = '{"findings": [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401"}]}\n'
TWO_FINDINGS = '{"findings": [{"message": "too long", "file": "b.py"}, {"message": "no docstring", "fix": "add one"}]}\n'
TWO_LINTERS = [
    (["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint-b"], CommandResult(1, TWO_FINDINGS, "b warned\n")),
]
ROWS = [
    {"command": "lint-a", "message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "too long", "file": "b.py", "line": None, "rule": None, "fix": None, "hint": None},
    {"command": "lint-b --json", "message": "no docstring", "file": None, "line": None, "rule": None, "fix": "add one",
     "hint": None},
]
BRIEF = "3 finding(s) from the check:\n- a.py:3: unused import [F401]\n- b.py: too long\n- no docstring Fix: add one"
NOT_A_DOCUMENT = 'lint printed no findings document (one JSON object with a "findings" list): '
PROTECTED = ("architecture/", "missing", "pyproject.toml", "linked", "architecture/sub")
STATUS = ("-C", WT, "--no-replace-objects", "status", "--porcelain", "--untracked-files=all")
HIDDEN = ("-C", WT, "--no-replace-objects", "ls-files", "-v", "-z")
PROFILE_BLOB = "100644 3b18e512dba79e4c8300dd08aeb37f8e728b8dad"
OTHER_BLOB = "100644 9e2f8a1c0b3d4e5f60718293a4b5c6d7e8f90a1b"
LINK_BLOB = "120000 1f2a3b4c5d6e7f8091a2b3c4d5e6f708192a3b4c"
NO_FINGERPRINT = {
    "blocked": "protected",
    "detail": "the check holds no fingerprint of the protected paths, so nothing the fixer did is accepted.",
}


def sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def held(working: str, committed: str = PROFILE_BLOB) -> str:
    """A fingerprint's value: what the working tree holds at the path, then what `HEAD` holds there."""
    return f"{working} | {committed}"


def put(path: Path, data: bytes) -> None:
    """Write `data` to the real file `path`, its folders made."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def ls_files(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--cached", "--others",
        "--exclude-per-directory=.gitignore", "--", "unlit.toml", *entries, *ignores,
    )


def ls_ignored(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-files", "-z", "--others", "--ignored",
        "--exclude-per-directory=.gitignore", "--", "unlit.toml", *entries, *ignores,
    )


def ls_tree(*entries: str, ignores: tuple[str, ...] = (".gitignore",)) -> tuple[str, ...]:
    return (
        "-C", WT, "--no-replace-objects", "--literal-pathspecs", "ls-tree", "-r", "-z", "HEAD", "--", "unlit.toml",
        *entries, *ignores,
    )


def tree(entries: dict[str, str]) -> str:
    return "".join(f"{mode_object.split()[0]} blob {mode_object.split()[1]}\t{path}\0" for path, mode_object in entries.items())


def a_git(
    listed: tuple[str, ...] = ("unlit.toml",),
    committed: dict[str, str] | None = None,
    entries: tuple[str, ...] = (),
    more: dict[tuple[str, ...], object] | None = None,
    ignores: tuple[str, ...] = (".gitignore",),
    ignored: tuple[str, ...] = (),
) -> dict[tuple[str, ...], object]:
    """The answers of a git that lists `listed` as tracked or not ignored, `ignored` as untracked and ignored, and holds
    `committed` at `HEAD`, for the protected `entries` after `unlit.toml` and the `ignores` above them; `more` adds
    answers by argv."""
    held_at_head = {"unlit.toml": PROFILE_BLOB} if committed is None else committed
    return {
        ls_files(*entries, ignores=ignores): "".join(f"{path}\0" for path in listed),
        ls_ignored(*entries, ignores=ignores): "".join(f"{path}\0" for path in ignored),
        ls_tree(*entries, ignores=ignores): tree(held_at_head),
        **(more or {}),
    }


class Seen:
    """The real files of the wired program as the check sees them: `read` holds the path of each `read_bytes`, `asked`
    each `real_path`, `link_target`, `is_file` and `is_folder` question as `(name, path)`, each noted before the real
    call. It answers nothing else the `Files` port has, so any other call raises `AttributeError`."""

    def __init__(self, files: Files) -> None:
        self.files = files
        self.read: list[Path] = []
        self.asked: list[tuple[str, str]] = []

    def real_path(self, path: Path) -> Path:
        self.asked.append(("real_path", str(path)))
        return self.files.real_path(path)

    def link_target(self, path: Path) -> str | None:
        self.asked.append(("link_target", str(path)))
        return self.files.link_target(path)

    def is_file(self, path: Path) -> bool:
        self.asked.append(("is_file", str(path)))
        return self.files.is_file(path)

    def is_folder(self, path: Path) -> bool:
        self.asked.append(("is_folder", str(path)))
        return self.files.is_folder(path)

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        return self.files.read_bytes(path)

    def append_text(self, path: Path, text: str) -> None:
        self.files.append_text(path, text)


@dataclass(frozen=True)
class Check:
    """The check `service` of a wired program, the runner and git it runs through, its real logs and its seen files."""

    service: CheckService
    runner: FakeCommandRunner
    logs: SuiteLogs
    files: Seen
    git: FakeGitPort

    def over(self, answers: Mapping[tuple[str, ...], object]) -> CheckService:
        """The same check of the same program, its runner, logs and files, over a new git scripted with `answers`."""
        return CheckService(self.runner, self.logs, self.files, FakeGitPort(answers))


def a_check(
    git: Mapping[tuple[str, ...], object] | None = None,
    commands: Iterable[tuple[Sequence[str], CommandResult | BaseException]] = (),
    files: Mapping[Path, bytes | str] | None = None,
    links: Mapping[Path, Path] | None = None,
    folders: Iterable[Path] = (LOGS,),
) -> Check:
    """The check of a program wired over the git answers `git` (`a_git()`'s unless given) and the runner answers
    `commands`, then `NONE_FOUND` for any other command; the folders `ROOT` and `folders` are made (and known to the
    runner), `files` (the profile alone unless given) written and `links` made."""
    w = wired(
        git=a_git() if git is None else git,
        commands=[*commands, ([], NONE_FOUND)],
        files={ROOT / "unlit.toml": PROFILE} if files is None else files,
        folders=[ROOT, *folders],
        links=links,
    )
    ports = w.app.ports.workflow
    seen = Seen(ports.files)
    service = CheckService(w.fakes.commands, ports.logs, seen, w.fakes.git)
    return Check(service, w.fakes.commands, ports.logs, seen, w.fakes.git)


TREE_ENTRIES = ("architecture", "missing", "pyproject.toml", "linked", "architecture/sub")
"""The protected entries of `a_tree`, after `unlit.toml`, as the listings name them."""

TREE_IGNORES = (".gitignore", "architecture/.gitignore")
"""The `.gitignore` files above `a_tree`'s protected entries."""

TREE_LISTED = (
    "unlit.toml", ".gitignore", "architecture/gone.md", "architecture/link.md", "architecture/new.md", "architecture/rules.md",
    "architecture/sub/deep.md", "linked", "pyproject.toml",
)
"""What git lists of `a_tree`'s protected entries: tracked, or untracked and not ignored."""

TREE_IGNORED = ("architecture/__pycache__/rules.cpython-313.pyc",)
"""What git lists of `a_tree`'s protected entries as untracked and ignored: the cache file, which the committed root
`.gitignore` ignores."""

TREE_COMMITTED = {
    "unlit.toml": PROFILE_BLOB,
    ".gitignore": OTHER_BLOB,
    "architecture/gone.md": OTHER_BLOB,
    "architecture/link.md": LINK_BLOB,
    "architecture/rules.md": OTHER_BLOB,
    "architecture/sub/deep.md": OTHER_BLOB,
    "linked": LINK_BLOB,
    "pyproject.toml": OTHER_BLOB,
}
"""What `HEAD` holds of `a_tree`'s protected entries."""

TREE_FILES: dict[Path, bytes | str] = {
    ROOT / "unlit.toml": PROFILE,
    ROOT / ".gitignore": b"__pycache__/\n",
    ROOT / "architecture" / "rules.md": b"rules",
    ROOT / "architecture" / "new.md": b"new",
    ROOT / "architecture" / "sub" / "deep.md": b"deep",
    ROOT / "architecture" / "__pycache__" / "rules.cpython-313.pyc": b"cache",
    ROOT / "pyproject.toml": b"project",
    OUTSIDE / "secret.md": b"secret",
}
"""The files of `a_tree`."""

TREE_LINKS = {
    ROOT / "architecture" / "link.md": OUTSIDE / "secret.md",
    ROOT / "linked": OUTSIDE,
}
"""The symlinks of `a_tree`: one to a file outside the worktree, one protected folder that is a link out."""


def tree_git(ignored: tuple[str, ...] = TREE_IGNORED) -> dict[tuple[str, ...], object]:
    """The git answers of `a_tree`, listing `ignored` as untracked and ignored."""
    return a_git(TREE_LISTED, TREE_COMMITTED, TREE_ENTRIES, ignores=TREE_IGNORES, ignored=ignored)


def a_tree() -> Check:
    """The check of a worktree whose protected entries hold a file, a folder with a deeper folder, a link to a file
    outside, a file committed but deleted, an untracked file, an ignored cache file and a protected folder that is a
    link out, over `tree_git()`."""
    return a_check(git=tree_git(), files=TREE_FILES, links=TREE_LINKS)


TREE_PRINT = {
    ".gitignore": held(f"file {sha(b'__pycache__/' + bytes([10]))}", OTHER_BLOB),
    "architecture/gone.md": held("missing", OTHER_BLOB),
    "architecture/link.md": held(f"link {OUTSIDE / 'secret.md'}", LINK_BLOB),
    "architecture/new.md": held(f"file {sha(b'new')}", "uncommitted"),
    "architecture/rules.md": held(f"file {sha(b'rules')}", OTHER_BLOB),
    "architecture/sub/deep.md": held(f"file {sha(b'deep')}", OTHER_BLOB),
    "linked": held(f"link {OUTSIDE}", LINK_BLOB),
    "pyproject.toml": held(f"file {sha(b'project')}", OTHER_BLOB),
    "unlit.toml": held(f"file {sha(PROFILE)}"),
}
"""The fingerprint of `a_tree`."""


def test_run_takes_the_keyword_only_options_after_protected():
    parameters = inspect.signature(CheckService.run).parameters
    shape = [(name, parameter.kind.name, parameter.default) for name, parameter in parameters.items()]
    assert shape == [
        ("self", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("checks", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("worktree", "POSITIONAL_OR_KEYWORD", inspect.Parameter.empty),
        ("protected", "POSITIONAL_OR_KEYWORD", ()),
        ("log_dir", "KEYWORD_ONLY", None),
        ("run_id", "KEYWORD_ONLY", None),
        ("card", "KEYWORD_ONLY", None),
        ("committed", "KEYWORD_ONLY", False),
    ]


def test_a_clean_check_reports_clean_and_the_fingerprint():
    check = a_check()

    report = check.service.run(["lint"], WT)

    assert report == {
        "clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": held(f"file {sha(PROFILE)}")},
    }
    assert list(report) == ["clean", "count", "findings", "detail", "protected"]
    (ROOT / "unlit.toml").unlink()
    nothing = check.over(a_git(listed=(), committed={}))
    assert nothing.run(["lint"], WT)["protected"] == {}


def test_findings_of_every_command_are_reported_in_order():
    check = a_check(commands=TWO_LINTERS)

    report = check.service.run(["lint-a", "lint-b --json"], WT)

    assert [call[0] for call in check.runner.calls] == [["lint-a"], ["lint-b", "--json"]]
    assert report == {
        "clean": False, "count": 3, "findings": ROWS, "detail": BRIEF,
        "protected": {"unlit.toml": held(f"file {sha(PROFILE)}")},
    }


@pytest.mark.parametrize("commands, answers, message, argv, ran", [
    pytest.param(["lint", "after"], [(["lint"], CommandResult(0, "oops\n", ""))],
                 NOT_A_DOCUMENT + "the output is not JSON: Expecting value: line 1 column 1 (char 0)", ["lint"], [["lint"]],
                 id="not json on exit 0"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(1, '{"other": []}\n', ""))],
                 NOT_A_DOCUMENT + 'it has no "findings" key', ["lint"], [["lint"]], id="no findings key on exit 1"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult(2, '{"findings": []}\n', "boom\n"))],
                 "lint exited 2 but reported no finding", ["lint"], [["lint"]], id="non-zero with no finding"),
    pytest.param(["lint", "after"], [(["lint"], CommandResult.timed_out(600.0, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint"]], id="timed out with nothing printed"),
    pytest.param(["lint", "after"], [(["lint"], FileNotFoundError(2, "No such file or directory", "lint"))],
                 "could not run lint: [Errno 2] No such file or directory: 'lint'", ["lint"], [["lint"]],
                 id="cannot start"),
    pytest.param(["lint-a", "lint", "after"],
                 [(["lint-a"], CommandResult(0, ONE_FINDING, "")), (["lint"], CommandResult(3, "", ""))],
                 NOT_A_DOCUMENT + "the output is empty", ["lint"], [["lint-a"], ["lint"]],
                 id="findings then a broken command"),
])
def test_a_broken_checker_raises(commands, answers, message, argv, ran):
    check = a_check(commands=answers)

    with pytest.raises(CheckError) as raised:
        check.service.run(commands, WT)

    assert (raised.value.message, raised.value.argv) == (message, argv)
    assert [call[0] for call in check.runner.calls] == ran
    assert check.files.read == []


@pytest.mark.parametrize("arguments, message", [
    pytest.param(dict(worktree=3), "check.run needs an absolute worktree path, got 3", id="a worktree that is not a path"),
    pytest.param(dict(worktree="  "), "check.run needs an existing absolute worktree directory, got '  '",
                 id="a blank worktree"),
    pytest.param(dict(worktree="case/wt"), "check.run needs an existing absolute worktree directory, got 'case/wt'",
                 id="a relative worktree"),
    pytest.param(dict(worktree=MISSING),
                 f"check.run needs an existing absolute worktree directory, got {MISSING!r}", id="a missing worktree"),
    pytest.param(dict(checks="lint"), "verify.run_suite needs a sequence of commands, got 'lint'", id="checks as a string"),
    pytest.param(dict(checks=["lint 'unclosed"]),
                 "verify.run_suite could not split command \"lint 'unclosed\": No closing quotation",
                 id="a command that cannot be split"),
    pytest.param(dict(checks=[]), "check.run needs at least one checker command, got []", id="no command"),
    pytest.param(dict(checks=["", "  "]), "check.run needs at least one checker command, got ['', '  ']",
                 id="only blank commands"),
    pytest.param(dict(run_id=3), "verify.run_suite needs run_id to be a string, got 3", id="a run id not a string"),
    pytest.param(dict(card=["c"]), "verify.run_suite needs card to be a string, got ['c']", id="a card not a string"),
    pytest.param(dict(protected="architecture"),
                 "the protected paths need a list of relative paths, got 'architecture'", id="protected as a string"),
    pytest.param(dict(protected=["/etc"]),
                 "a protected path must be a relative path inside the repository, got '/etc'", id="an absolute entry"),
])
def test_a_malformed_command_or_worktree_is_refused_before_anything_runs(arguments, message):
    check = a_check()
    call = {"checks": ["lint"], "worktree": WT, **arguments}

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        check.service.run(call.pop("checks"), call.pop("worktree"), log_dir=LOGS, **call)

    assert str(raised.value) == message
    assert (check.runner.calls, check.files.read, check.files.asked) == ([], [], [])
    assert list(LOGS.iterdir()) == []


def test_a_check_with_an_attempt_folder_writes_its_logs_and_findings():
    check = a_check(
        commands=TWO_LINTERS,
        files={ROOT / "unlit.toml": PROFILE, LOGS / "stdout.log": "stale\n", LOGS / "stderr.log": "stale\n"},
    )

    report = check.service.run(["lint-a", "lint-b --json"], WT, log_dir=LOGS)

    assert sorted(path.name for path in LOGS.iterdir()) == ["findings.json", "stderr.log", "stdout.log"]
    assert (LOGS / "stdout.log").read_text(encoding="utf-8") == (
        "==> lint-a (exit 0)\n" + ONE_FINDING + "==> lint-b --json (exit 1)\n" + TWO_FINDINGS
    )
    assert (LOGS / "stderr.log").read_text(encoding="utf-8") == "==> lint-a (exit 0)\n" + "==> lint-b --json (exit 1)\nb warned\n"
    assert (LOGS / "findings.json").read_bytes() == (json.dumps(ROWS, indent=2) + "\n").encode("utf-8")
    assert report["findings"] == ROWS
    assert report["detail"] == BRIEF + f"\nAll of them: {LOGS}/findings.json"


def test_a_clean_check_with_an_attempt_folder_writes_an_empty_findings_list():
    check = a_check()

    report = check.service.run(["lint"], WT, log_dir=LOGS)

    assert report["clean"] is True
    assert report["detail"] == ""
    assert (LOGS / "findings.json").read_bytes() == b"[]\n"


def test_a_broken_checker_keeps_its_log_section_and_writes_no_findings():
    check = a_check(commands=[(["lint"], CommandResult(2, '{"findings": []}\n', "boom\n"))])

    with pytest.raises(CheckError):
        check.service.run(["lint"], WT, log_dir=LOGS)

    assert sorted(path.name for path in LOGS.iterdir()) == ["stderr.log", "stdout.log"]
    assert (LOGS / "stdout.log").read_text(encoding="utf-8") == '==> lint (exit 2)\n{"findings": []}\n'
    assert (LOGS / "stderr.log").read_text(encoding="utf-8") == "==> lint (exit 2)\nboom\n"


def test_a_finding_that_is_not_ascii_is_written_escaped():
    check = a_check(commands=[(["lint"], CommandResult(1, '{"findings": [{"message": "caf\\u00e9 \\udcff"}]}\n', ""))])

    report = check.service.run(["lint"], WT, log_dir=LOGS)

    assert report["findings"][0]["message"] == "caf\u00e9 \udcff"
    written = (LOGS / "findings.json").read_bytes()
    assert b'"message": "caf\\u00e9 \\udcff"' in written
    assert written.isascii()


@pytest.mark.parametrize("worktree, ids, env", [
    pytest.param(WT, dict(run_id="r1", card="c1"), {"UNLIT_RUN_ID": "r1", "UNLIT_CARD_ID": "c1"}, id="both ids"),
    pytest.param(WT, dict(card="c1"), {"UNLIT_CARD_ID": "c1"}, id="only the card"),
    pytest.param(WT, dict(), None, id="no ids"),
    pytest.param(f"  {WT} ", dict(run_id=" ", card=None), None, id="a padded worktree and blank ids"),
])
def test_each_command_gets_the_run_and_card_ids(worktree, ids, env):
    check = a_check()

    check.service.run(["lint", "lint-b --json"], worktree, **ids)

    assert check.runner.calls == [(["lint"], WT, env), (["lint-b", "--json"], WT, env)]


def test_the_fingerprint_holds_each_listed_path_s_kind_and_what_head_holds_there():
    check = a_tree()

    report = check.service.run(["lint"], WT, PROTECTED)

    assert report["protected"] == TREE_PRINT
    assert list(report["protected"]) == sorted(report["protected"])
    assert check.git.calls == [
        list(ls_files(*TREE_ENTRIES, ignores=TREE_IGNORES)), list(ls_ignored(*TREE_ENTRIES, ignores=TREE_IGNORES)),
        list(ls_tree(*TREE_ENTRIES, ignores=TREE_IGNORES)),
    ]
    assert sorted(check.files.read) == [
        ROOT / ".gitignore", ROOT / "architecture" / "new.md", ROOT / "architecture" / "rules.md",
        ROOT / "architecture" / "sub" / "deep.md", ROOT / "pyproject.toml", ROOT / "unlit.toml",
    ]


def test_a_listed_path_under_a_linked_folder_is_not_read():
    check = a_check(
        git=a_git(("unlit.toml", "linked/secret.md"), {"unlit.toml": PROFILE_BLOB, "linked/secret.md": OTHER_BLOB}, ("linked",)),
        files={ROOT / "unlit.toml": PROFILE, OUTSIDE / "secret.md": b"secret"},
        links={ROOT / "linked": OUTSIDE},
    )

    report = check.service.run(["lint"], WT, ["linked"])

    assert report["protected"] == {
        "linked/secret.md": held("beyond a link", OTHER_BLOB), "unlit.toml": held(f"file {sha(PROFILE)}"),
    }
    assert check.files.read == [ROOT / "unlit.toml"]


def test_a_protected_entry_spelled_with_dots_or_doubled_slashes_is_listed_in_posix_form():
    check = a_check(
        git=a_git(
            ("unlit.toml", "c.md", "a/b.md"), {"unlit.toml": PROFILE_BLOB}, ("c.md", "a/b.md"),
            ignores=(".gitignore", "a/.gitignore"),
        ),
        files={ROOT / "unlit.toml": PROFILE, ROOT / "a" / "b.md": b"b", ROOT / "c.md": b"c"},
    )

    report = check.service.run(["lint"], WT, ["./c.md", "a//b.md"])

    assert report["protected"] == {
        "a/b.md": held(f"file {sha(b'b')}", "uncommitted"),
        "c.md": held(f"file {sha(b'c')}", "uncommitted"),
        "unlit.toml": held(f"file {sha(PROFILE)}"),
    }


def test_a_changed_added_or_removed_protected_path_fails_the_fix():
    check = a_tree()
    fingerprint = check.service.run(["lint"], WT, PROTECTED)
    put(ROOT / "architecture" / "rules.md", b"rules, edited")
    put(ROOT / "architecture" / "added.md", b"added")
    (ROOT / "pyproject.toml").unlink()
    put(ROOT / "unlit.toml", b"[check]\n")
    later = check.over(a_git((*TREE_LISTED, "architecture/added.md"), TREE_COMMITTED, TREE_ENTRIES, ignores=TREE_IGNORES))

    verdict = later.protected_untouched_gate(fingerprint, WT, PROTECTED)

    assert verdict == {
        "blocked": "protected",
        "detail": "the fixer changed protected path(s): architecture/added.md, architecture/rules.md, pyproject.toml, "
        "unlit.toml. Nothing it did is accepted; put those paths back as they were, then resume.",
    }


def test_a_link_that_replaces_a_protected_file_fails_the_fix_committed_or_not():
    check = a_check(files={ROOT / "unlit.toml": PROFILE, ROOT / "copy.toml": PROFILE})
    fingerprint = check.service.run(["lint"], WT)
    (ROOT / "unlit.toml").unlink()
    (ROOT / "unlit.toml").symlink_to(ROOT / "copy.toml")
    blocked = {
        "blocked": "protected",
        "detail": "the fixer changed protected path(s): unlit.toml. Nothing it did is accepted; put those paths back as "
        "they were, then resume.",
    }

    assert check.over(a_git()).protected_untouched_gate(fingerprint, WT, ()) == blocked
    committed = a_git(committed={"unlit.toml": LINK_BLOB})
    assert check.over(committed).protected_untouched_gate(fingerprint, WT, ()) == blocked


def test_a_committed_change_the_working_tree_does_not_show_fails_the_fix():
    check = a_check()
    fingerprint = check.service.run(["lint"], WT)

    verdict = check.over(a_git(committed={"unlit.toml": OTHER_BLOB})).protected_untouched_gate(fingerprint, WT, ())

    assert verdict is not None and verdict["detail"].startswith("the fixer changed protected path(s): unlit.toml.")


def test_an_ignored_file_that_appears_under_a_protected_folder_does_not_fail_the_fix():
    check = a_tree()
    fingerprint = check.service.run(["lint"], WT, PROTECTED)
    put(ROOT / "architecture" / "sub" / "__pycache__" / "deep.cpython-313.pyc", b"new cache")
    later = check.over(tree_git((*TREE_IGNORED, "architecture/sub/__pycache__/deep.cpython-313.pyc")))

    assert later.protected_untouched_gate(fingerprint, WT, PROTECTED) is None


@pytest.mark.parametrize("planted", [
    pytest.param(("architecture/.gitignore", "architecture/planted.md"), id="a gitignore inside the entry"),
    pytest.param(("architecture/sub/.gitignore", "architecture/sub/conftest.py"), id="a gitignore in a deeper folder"),
])
def test_a_file_hidden_by_a_gitignore_head_does_not_hold_fails_the_fix(planted):
    check = a_tree()
    fingerprint = check.service.run(["lint"], WT, PROTECTED)
    for path in planted:
        put(ROOT / path, b"*\n")

    verdict = check.over(tree_git((*TREE_IGNORED, *planted))).protected_untouched_gate(fingerprint, WT, PROTECTED)

    assert verdict is not None, planted
    named = verdict["detail"].removeprefix("the fixer changed protected path(s): ").split(". Nothing")[0].split(", ")
    assert set(planted) <= set(named), verdict


def test_untouched_protected_paths_pass():
    check = a_tree()
    fingerprint = check.service.run(["lint"], WT, PROTECTED)

    assert check.over(tree_git()).protected_untouched_gate(fingerprint, WT, PROTECTED) is None
    nothing = check.over(a_git(listed=(), committed={}))
    assert nothing.protected_untouched_gate({"protected": {}}, WT, ()) is None


@pytest.mark.parametrize("fingerprint", [
    pytest.param(None, id="no check"),
    pytest.param("text", id="a string"),
    pytest.param({}, id="no protected key"),
    pytest.param({"protected": None}, id="protected none"),
    pytest.param({"protected": ["a"]}, id="protected a list"),
])
def test_a_check_without_a_fingerprint_fails_the_fix(fingerprint):
    check = a_tree()

    verdict = check.service.protected_untouched_gate(fingerprint, WT, PROTECTED)

    assert verdict == NO_FINGERPRINT
    assert (check.files.read, check.files.asked, check.git.calls) == ([], [], [])


@pytest.mark.parametrize("worktree, protected, message", [
    pytest.param(3, (), "check.protected_untouched_gate needs an absolute worktree path, got 3", id="not a path"),
    pytest.param(MISSING, (),
                 f"check.protected_untouched_gate needs an existing absolute worktree directory, got {MISSING!r}",
                 id="a missing worktree"),
    pytest.param(WT, ["../x"], "a protected path must be a relative path inside the repository, got '../x'",
                 id="an entry outside"),
])
def test_the_protected_gate_refuses_a_bad_worktree_or_protected_list(worktree, protected, message):
    check = a_tree()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        check.service.protected_untouched_gate({"protected": {}}, worktree, protected)

    assert str(raised.value) == message
    assert (check.files.read, check.files.asked, check.git.calls) == ([], [], [])


def test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes():
    check = a_check(git={STATUS: ["", "?? new.py\nM  a.py\n"], HIDDEN: "H a.py\0H new.py\0"})

    assert check.service.fix_committed_gate(WT) is None
    assert check.service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "the fix is not committed, so the branch would not hold it: ?? new.py; M a.py (staged)",
    }
    assert check.git.calls == [list(STATUS), list(HIDDEN), list(STATUS), list(HIDDEN)]


def test_a_file_the_index_hides_from_git_status_fails_the_fix():
    check = a_check(git={STATUS: ["", "?? new.py\n"], HIDDEN: "H a.py\0S unlit.toml\0h b.py\0"})

    assert check.service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "git status cannot see unlit.toml (skip-worktree), b.py (assume-unchanged), so the branch may not "
        "hold what the tree does",
    }
    assert check.service.fix_committed_gate(WT) == {
        "blocked": "fix",
        "detail": "the fix is not committed, so the branch would not hold it: ?? new.py. git status cannot see "
        "unlit.toml (skip-worktree), b.py (assume-unchanged), so the branch may not hold what the tree does",
    }


@pytest.mark.parametrize("failing", [STATUS, HIDDEN])
def test_a_git_error_in_the_commit_gate_propagates(failing):
    error = GitError("fatal: not a git repository", argv=list(failing), exit_code=128)
    answers = {STATUS: "", HIDDEN: "", failing: error}

    with pytest.raises(GitError) as raised:
        a_check(git=answers).service.fix_committed_gate(WT)

    assert raised.value is error


def test_neither_gate_takes_the_fixers_result():
    protected = list(inspect.signature(CheckService.protected_untouched_gate).parameters)
    committed = list(inspect.signature(CheckService.fix_committed_gate).parameters)

    assert protected == ["self", "check", "worktree", "protected"]
    assert committed == ["self", "worktree"]


def test_a_committed_check_refuses_uncommitted_work_before_any_command_and_otherwise_runs():
    dirty = a_check(git=a_git(more={STATUS: "?? checked-ok\n", HIDDEN: "S unlit.toml\0"}))

    with pytest.raises(UncommittedError) as raised:
        dirty.service.run(["lint"], WT, committed=True, log_dir=LOGS)

    assert str(raised.value) == (
        "the worktree holds work no commit holds, so the check would not judge what the branch holds: ?? checked-ok. git "
        "status cannot see unlit.toml (skip-worktree), so the branch may not hold what the tree does"
    )
    assert dirty.runner.calls == []
    assert list(LOGS.iterdir()) == []
    clean = dirty.over(a_git(more={STATUS: "", HIDDEN: "H unlit.toml\0"}))
    assert clean.run(["lint"], WT, committed=True)["clean"] is True


def test_a_changed_gitignore_above_a_protected_entry_fails_the_fix():
    check = a_tree()
    fingerprint = check.service.run(["lint"], WT, PROTECTED)
    put(ROOT / ".gitignore", b"__pycache__/\narchitecture/planted.md\n")

    verdict = check.over(tree_git()).protected_untouched_gate(fingerprint, WT, PROTECTED)

    assert verdict is not None and verdict["detail"].startswith("the fixer changed protected path(s): .gitignore.")
```

Notes for the implementer:
- `test_a_check_without_a_fingerprint_fails_the_fix` renames its parameter `check` to `fingerprint` (the local `check` is now the `Check`). The row ids are unchanged, so the collected ids are unchanged; confirm in Step 8.
- In the gate tests the old local `check` (the first run's report) is now `fingerprint`; the names of the tests are unchanged.
- If `ruff check` reports a line over the limit, wrap it; do not add a `# noqa`.

Run:
```bash
uv run ruff check tests/modules/workflow/application/services/test_check_service.py
timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_check_service.py
```
Expected: ruff clean; `54 passed`. If a fingerprint row fails, print `report["protected"]` and compare it with `TREE_PRINT`: a `link` value must name the sandbox path `OUTSIDE`; a `/case/...` text left anywhere is a missed path.

- [ ] **Step 4: See each kind of test fail for the right reason, then put it back**

Make each edit below alone, run the named test, read the failure, and undo the edit (`git diff` must show none of them afterwards). Each failure must show the real outcome the id names (the real report, the real message, the real verdict), not a `ValueError` about a missing worktree, an `AssertionError("no scripted answer ...")` from the runner, or a `LookupError` from git.

1. Report: in `test_a_clean_check_reports_clean_and_the_fingerprint` change `"clean": True` to `"clean": False`. Run `-k test_a_clean_check_reports_clean_and_the_fingerprint`. The diff shows the real report with `'clean': True` and the `unlit.toml` fingerprint `file <sha> | 100644 3b18...`.
2. Findings: in `test_findings_of_every_command_are_reported_in_order` change `"count": 3` to `"count": 2`. The diff shows `count` 3 and the three `ROWS`.
3. `CheckError`: in the row `cannot start` change the message's `'lint'` to `'lint2'`. Run `-k "cannot start"`. The failure shows the real message `could not run lint: [Errno 2] ...`.
4. `ValueError` (refusal by the runner's folders): in the row `a missing worktree` of `test_a_malformed_command_or_worktree_is_refused_before_anything_runs` replace `worktree=MISSING` with `worktree=WT` (message unchanged). Run `-k "test_a_malformed and missing"`. It must fail with `DID NOT RAISE` — proving `WT` is a known folder and the refusal is real.
5. Fingerprint: in `TREE_PRINT` change `"linked": held(f"link {OUTSIDE}", LINK_BLOB)` to `held("folder", LINK_BLOB)`. Run `-k test_the_fingerprint_holds`. The diff shows the real `link <sandbox>/outside`.
6. Beyond a link: in `test_a_listed_path_under_a_linked_folder_is_not_read` remove `links={ROOT / "linked": OUTSIDE},`. The failure shows `linked/secret.md` as `missing | ...` (no link, so it is reached and absent), not `beyond a link`.
7. Logs: in `test_a_check_with_an_attempt_folder_writes_its_logs_and_findings` change the expected stdout's first line to `"stale\n==> lint-a (exit 0)\n"`. The failure shows the real log starts with `==> lint-a`, proving `start` emptied the stale log.
8. Gate blocked: in `test_a_changed_added_or_removed_protected_path_fails_the_fix` delete the four edit lines (`put`, `put`, `unlink`, `put`). The failure shows the verdict names `architecture/added.md` only (it is still listed by the later git, absent on disk), proving the other three names come from real disk changes.
9. Gate passes: in `test_untouched_protected_paths_pass` add `put(ROOT / "architecture" / "rules.md", b"edited")` before the first assert. The failure shows a real verdict naming `architecture/rules.md`.
10. Link swap: in `test_a_link_that_replaces_a_protected_file_fails_the_fix_committed_or_not` remove the two lines `unlink()` and `symlink_to(...)`. The first assert fails with `None` (an untouched file passes).
11. `UncommittedError`: in `test_a_committed_check_refuses_uncommitted_work_before_any_command_and_otherwise_runs` change `"?? checked-ok\n"` to `""` and `"S unlit.toml\0"` to `"H unlit.toml\0"` in `dirty`. The failure is `DID NOT RAISE`.
12. Commit gate: in `test_a_dirty_tree_fails_the_fix_and_a_clean_one_passes` change `"M  a.py\n"` to `" M a.py\n"`. The failure shows the real detail with `M a.py` not staged.

Run after each edit: `timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_check_service.py -k "<name>"`, then undo it. A test that still passes with its outcome flipped does not reach its path: fix its `given`, not the expectation.

- [ ] **Step 5: Move the assertions (check)**

Run: `grep -n "FakeFiles\|FakeSuiteLogs\|\.listed\|logs\.\(asked\|files\)\|files\.files\|/case/" tests/modules/workflow/application/services/test_check_service.py`
Expected: no line. The assertions left read the `Result`/report, the real files under `LOGS` and `ROOT`, `Seen.read`/`Seen.asked` (the pass-through over the real files), `FakeCommandRunner.calls` (`check.runner.calls`, `dirty.runner.calls`) and `FakeGitPort.calls` (`check.git.calls`).

- [ ] **Step 6: Failures and cases that do not survive**

Every failure in this file is scripted on an edge (`FakeCommandRunner` raising `FileNotFoundError` or answering a bad document; `FakeGitPort` raising `GitError`) or a real sandbox condition (a missing worktree folder, a deleted file, a link in place of a file, a link out of the worktree). No id is dropped. Confirm in Step 8.

- [ ] **Step 7: Delete what nothing names**

Run:
```bash
grep -rlw FakeFiles tests
grep -rlw FakeSuiteLogs tests
grep -rn test_check_service docs/project/engine-test-map
```
Expected: `FakeFiles` is still named by `tests/fakes/fake_files.py`, `tests/architecture/test_fakes_are_edges.py`, `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `services/declared_workflows.py`, `ports/test_files.py`; `FakeSuiteLogs` by `tests/fakes/fake_suite_logs.py`, `tests/architecture/test_fakes_are_edges.py`, `helpers.py`, `services/declared_workflows.py`, `ports/test_suite_logs.py`. So neither fake, nor its port test, nor its `LEGACY_WORKFLOW` entry is deleted. The map grep prints nothing: no map row to update. If either fake had no user left outside `tests/fakes/`, `tests/architecture/` and its own port test, delete `tests/fakes/<fake>.py`, `tests/modules/workflow/application/ports/test_<port>.py` and its name in `LEGACY_WORKFLOW` of `tests/architecture/test_fakes_are_edges.py`.

- [ ] **Step 8: Check**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_check_service.py
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_check_service.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q tests/architecture
```
Expected: `54 passed`; no test over 1 s (each builds one wired program); any that is over 1 s is named in the report with its time. The `diff` prints only the differing last line (the collection time) or nothing; no id is gone. `tests/architecture` passes (map rows, findings, no wall clock, fakes guard).

- [ ] **Step 9: Gates and commit**

Run:
```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all green.

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(workflow): check_service runs the real code" -m "CheckService is built over the wired program's FakeCommandRunner and FakeGitPort, its real suite logs, and its real files seen through Seen, a pass-through that notes each read and each question and answers nothing else the port has (so a listing fails the test, in place of FakeFiles.listed). The worktree is the wired WT, a real folder the runner knows; the protected tree is real files and real symlinks in the sandbox, changed between the check and the gate by real writes, unlinks and symlinks; a later git is a new FakeGitPort over the same program (Check.over). The logs and findings.json are read from disk; the attempt-folder test writes stale logs first to prove start empties them, and the refusals assert the log folder stays empty.
Code wins: the /case paths are sandbox paths, so a link's fingerprint names the sandbox path and the missing-worktree refusals name a sandbox path.
No id dropped. FakeFiles and FakeSuiteLogs keep users outside this card, so neither is deleted." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

## Self-review

- **Card coverage:** the one file of the card is migrated (Step 3); ids recorded and compared (Steps 1, 8); fail-for-the-right-reason per outcome kind — report, findings, `CheckError`, `ValueError`, fingerprint, beyond-a-link, logs, gate blocked, gate passes, link swap, `UncommittedError`, commit gate (Step 4); assertions on own-code fakes moved (Step 5); failures at the edge or as real sandbox conditions, nothing dropped (Step 6); deletion check with the result that nothing is deleted and no map row to update (Step 7); durations and architecture tests (Step 8); gates and commit (Step 9).
- **Placeholders:** none; every code step carries its code.
- **Names:** `Seen`, `Check`, `Check.over`, `a_check`, `a_git`, `tree_git`, `a_tree`, `put`, `TREE_FILES`, `TREE_LINKS`, `TWO_LINTERS`, `ROOT`, `WT`, `OUTSIDE`, `LOGS`, `MISSING` are defined once and used with the same signatures throughout; `wired`'s keywords (`git`, `commands`, `files`, `folders`, `links`) and `Wired.fakes.commands`/`.git`, `app.ports.workflow.files`/`.logs` match `tests/modules/workflow/application/wired.py` and `unlit/bootstrap/ports.py`.
- **Review Focus:** each of the five lines has its assertion in Step 3 (`Seen` answers only six methods and notes four questions; stale logs emptied; `LOGS` empty after refusals; `TREE_PRINT` built from `OUTSIDE` and the linked-folder test; Step 4 flip 4 proves `WT` is a known folder).
