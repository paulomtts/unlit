# RC.46 tests(workflow): docs_commit_service runs the real code — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `tests/modules/workflow/application/services/test_docs_commit_service.py` runs `DocsCommitService` over the real files and the real scratch of a `wired(...)` program, with `FakeGitPort` and the wired `FakeClock` as the only fakes, in place of `FakeFiles`, `FakeScratch` and a hand-built `FakeClock`; all 68 ids are kept.

**Architecture:** The support file `services/docs_commit_answers.py` moves its worktree `WT` from `/abs/wt` to the wired worktree (`str(wired.WT)`, under the sandbox) and trades its two `FakeFiles` builders (`files`, `one_file`) for two builders that return the mapping `wired(files=...)` writes (`documents`, `one_document`). Each test builds a new wired program through one helper, `step(...)`, which builds `DocsCommitService` the way `services/test_docs_commit_replay.py` (RC.42) does: its git is `Scratched(w.fakes.git)` (git sees each real scratch file at the fixed `SCRATCH` path), its backfill is `DocsBackfillService` over the real `ports.scratch` and the wired clock at `NOW`, and its files are the real `ports.files` seen through `Reads`, a pass-through that notes each `read_bytes` (the pattern of `services/test_merge_gate_service.py`, RC.41). Fake-disk edits become real writes; the injected `PermissionError` becomes a real `chmod 000` (the pattern of `test_measure_merge.py`).

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff`, `xarch`.

**Spec:** this flow has no spec file. The card is the brief; the milestone spec and plan live on the local branch `docs/real-code-tests-spec` (commit `f649c345`):
`git show docs/real-code-tests-spec:docs/superpowers/specs/2026-12-09-real-code-tests-design.md` (sections 4, 5, 7, 8) and
`git show docs/real-code-tests-spec:docs/superpowers/plans/2026-12-09-real-code-tests.md` (Story F, Task 46, "The migration recipe").

### The card's work (prepended as the spec of this plan)

- Files (`tests/modules/workflow/application/`): `services/test_docs_commit_service.py` (553 lines).
- Deliverable: the file runs the real code over `wired(...)`, with its ids kept or named under `Dropped:`; a fake or
  helper with no user left is deleted with its port test and its `LEGACY_WORKFLOW` entry.
- Story F keeps `FakeGitPort`, `FakeCommandRunner`, `FakeSleeper` and `FakeClock`; `FakeFiles` and `FakeScratch` go
  (when nothing names them any more).
- Recipe: record the ids; read; swap the wiring to `wired`; see each test fail for the right reason with its outcome
  flipped; move assertions from own-code fakes to the result, real reads, or edge fakes (`FakeGitPort.calls`); inject
  failures at the edge or as a real sandbox condition, else drop the case by name (`Dropped: <id>: fake-only` /
  `moved to <test id>`); delete what nothing names; check ids and durations; gates; commit.
- A row of `docs/project/engine-test-map/` that names a test this card renames or removes is updated in this card.
- Out of scope: the other Story F files, `tests/fakes/*`, `tests/scenario/`, `tests/soak/`, any change in `unlit/`.

### What the code says (code wins over the card)

- `DocsCommitService(git: GitPort, files: Files, backfill: DocsBackfillService)` uses of `files` only `is_folder`,
  `real_path`, `is_file`, `read_bytes`. `DocsBackfillService(git, scratch, clock)` touches no file of the worktree.
- The real `files.read_bytes` (`unlit/modules/workflow/adapters/disk_files.py`) lets a `PermissionError` propagate as
  the OS raises it: `errno` 13, `filename` the path.
- `required_inside` names the *real* (resolved) candidate in its message, and `missing_document` names the located
  path, which is the resolved one too; so those messages use `REAL_WT` (`os.path.realpath(WT)`), which equals `WT` on
  Linux and protects a symlinked temp folder.
- `FakeGitPort` raises `LookupError` for an unscripted argv; `committed(...)` catches it, so a row that leaves its
  script is caught by its `calls` assertion.
- After this card `FakeFiles` is still named by `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`,
  `test_check_service.py`, `declared_workflows.py`, `ports/test_files.py`; `FakeScratch` by `declared_workflows.py` and
  `ports/test_scratch.py`. Neither is deleted; `LEGACY_WORKFLOW` keeps both.
- Users of `docs_commit_answers.WT` outside this card: `test_docs_backfill_service.py` (git argvs only, built from the
  same builders, so they move together) and `test_docs_commit_replay.py`, `task_walk.py`, `test_walk_declared.py`,
  which pass their worktree explicitly. `files` and `one_file` have no user outside this file.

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

1. **State leaking between rows of one test.** `test_the_step_runs_no_forbidden_git_verb` builds 22 wired programs in one sandbox; a file a row writes (the non-UTF-8 plan, the `x` hop folder) stays for the next. Expected: every row still runs exactly its own script. Pinned in Task 1 Step 3: the test now also asserts each row's `calls` equal the row's own.
2. **A row that passes over real disk for the wrong reason** (e.g. the dot-dot row refused as "no existing worktree" because the hop folder `x` does not exist, but the outcome is swallowed). Expected: the row reaches the commit. Pinned by Task 1 Step 4 (flip one row per outcome kind and read the real failure) and by the `calls` assertion of every row.
3. **A symlinked temporary folder** (`/var` → `/private/var`): the service names resolved paths. Expected: the messages and the noted reads match. Pinned in Task 1 Step 3 by `REAL_WT` in every message and read assertion that the code resolves.
4. **The backfill's scratch files left on disk.** Expected: each scratch folder is gone after the step. Pinned in Task 1 Step 3 in `test_commit_spec_backfills_the_branch` (`git.held` all gone).
5. **A plan left unreadable after its test** (`chmod 000`) breaking the sandbox reset of the next test. Expected: the mode is put back in a `finally`. Pinned in Task 1 Step 3 in `test_a_plan_unreadable_raises_before_any_git_runs`.

---

### Task 1: `services/test_docs_commit_service.py` runs the real code

**Files:**
- Modify: `tests/modules/workflow/application/services/docs_commit_answers.py:1-34` (docstring, imports, `WT`, `files`) and `:71-74` (`one_file`)
- Modify (rewrite): `tests/modules/workflow/application/services/test_docs_commit_service.py`
- Modify: `docs/project/engine-test-map/test_docs_commit.md:11`
- Test: the same test file; also run `services/test_docs_backfill_service.py`, `services/test_docs_commit_replay.py`, `test_walk_declared.py` (users of `docs_commit_answers`)

**Interfaces:**
- Consumes: `wired(git=..., files=..., folders=..., now=...) -> Wired`, `Wired.fakes.git: FakeGitPort`, `Wired.fakes.clock`, `Wired.app.ports.workflow.files`, `Wired.app.ports.workflow.scratch`, `WT: Path` from `tests/modules/workflow/application/wired.py`; `Scratched(git)` (`.held: list[Path]`, `.written: list[bytes]`) from `docs_commit_answers.py`.
- Produces (in `docs_commit_answers.py`): `WT: str` = `str(wired.WT)`; `documents(plan: bytes | str = PLAN_BODY, worktree: str = WT) -> dict[Path, bytes | str]`; `one_document(path: str, body: str, worktree: str = WT) -> dict[Path, bytes | str]`. `files` and `one_file` are removed.

- [ ] **Step 1: Record the ids**

Run:
```bash
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_docs_commit_service.py > /tmp/before.txt; tail -1 /tmp/before.txt
```
Expected: `68 tests collected`.

Also run `uv run xarch where tests/modules/workflow/application/services/docs_commit_answers.py` and confirm it says the support file may import from `tests/modules/workflow/` (so it may import `wired.py`).

- [ ] **Step 2: Move the support file onto the sandbox**

In `tests/modules/workflow/application/services/docs_commit_answers.py`, replace the module docstring and the import block (lines 1-11) with:

```python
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
```

(Keep `hashlib` only if the file already imports it; the current file does — check with `grep -n "^import\|^from" docs_commit_answers.py` and keep every import the file still uses; drop only `from tests.fakes.fake_files import FakeFiles`.)

Replace line 14 `WT = "/abs/wt"` with:

```python
WT = str(WORKTREE)
```

Replace the builder `files` (lines 30-33) with:

```python
def documents(plan: bytes | str = PLAN_BODY, worktree: str = WT) -> dict[Path, bytes | str]:
    """The spec and the plan (`plan` its body) under `worktree`, by path, as `wired(files=...)` writes them."""
    root = Path(worktree)
    return {root / SPEC: SPEC_BODY, root / PLAN: plan}
```

Replace the builder `one_file` (lines 71-74) with:

```python
def one_document(path: str, body: str, worktree: str = WT) -> dict[Path, bytes | str]:
    """The one document `path` (`body` its text) under `worktree`, by path, as `wired(files=...)` writes it."""
    return {Path(worktree) / path: body}
```

Run: `uv run ruff check tests/modules/workflow/application/services/docs_commit_answers.py`
Expected: clean (an unused import is reported here if one was left).

Run the other users, which must still pass on the new `WT`:
```bash
timeout 300 uv run pytest -q tests/modules/workflow/application/services/test_docs_backfill_service.py tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/test_walk_declared.py
```
Expected: all pass. (`test_docs_commit_service.py` fails to import now: it still names `files`/`one_file`; Step 3 rewrites it.)

- [ ] **Step 3: Rewrite the test file over `wired(...)`**

Replace the whole of `tests/modules/workflow/application/services/test_docs_commit_service.py` with the file below. The rows, their ids, their scripts and their expected calls are unchanged; what changes is the wiring (`step`, `committed`), the paths (`WT` under the sandbox, `REAL_WT`, `ESCAPED`, `MISSING`, `HOP`), the dot-dot row (it makes its hop folder), the reads (`Reads` in place of `FakeFiles.read`), the scratch (`Scratched.written`/`.held` in place of `FakeScratch.written`), the edits between runs (real writes) and the unreadable plan (`chmod 000`).

```python
"""Integration: `DocsCommitService` over `FakeGitPort`, the real files and the real scratch of a wired program and its
clock at `NOW`; the documents are written under the worktree `WT` in the sandbox, and git sees each scratch file at
the fixed `SCRATCH` path through `Scratched`."""
import errno
import hashlib
import os
import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from tests.fakes.fake_git import FakeGitPort
from tests.modules.workflow.application.services.docs_commit_answers import (
    A2,
    B2,
    BASE,
    C2,
    DIGEST,
    EDITED_SPEC_BODY,
    EDITED_SPEC_DIGEST,
    IDENTITY,
    OLD,
    PLAN,
    PLAN_BODY,
    PLAN_SUBJECT,
    SCRATCH,
    SPEC,
    SPEC_BODY,
    SPEC_DIGEST,
    SPEC_SUBJECT,
    STAGED_BOTH,
    STALE,
    SUBJECT,
    TASK,
    TITLE,
    WT,
    A,
    B,
    C,
    Scratched,
    add,
    add_one,
    backfill_probes,
    blob_of,
    cat,
    commit,
    commit_one,
    dirty,
    dirty_one,
    documents,
    draft_raws,
    drafted,
    drafted_calls,
    hashed,
    head_tip,
    ignore,
    listing,
    log,
    moved,
    not_ignored,
    old,
    on_main,
    on_task,
    one_document,
    ordered,
    preserve,
    probes,
    raw,
    rebuilt_raws,
    reset,
    resolves,
    restored,
    retire_probes,
    saved,
    staged,
    staged_one,
    tracked,
    under_head,
)
from tests.modules.workflow.application.wired import Wired, wired
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError

P = "docs_commit.commit_documents"
NOW = datetime(2026, 12, 3, 2, 7, 7, tzinfo=timezone.utc)
WORKTREE = Path(WT)
REAL_WT = Path(os.path.realpath(WT))
ESCAPED = f"{REAL_WT.parent}/escape.md"
MISSING = f"{WORKTREE.parent}/missing"
HOP = WORKTREE.parent / "x"
ARGS = dict(card_details=SimpleNamespace(title=TITLE), spec_path=SPEC, plan_path=PLAN, worktree=WT, base_branch="main")
TIP = BASE
PROBES = probes(TIP)
CHECKS = [ignore(SPEC), ignore(PLAN)]
COMMITTED = [*CHECKS, *PROBES, add(), staged(), commit()]
CHECKED = [*CHECKS, *PROBES, add(), staged(), log()]
IGNORED = {ignore(SPEC): "", ignore(PLAN): "", **on_main(TIP)}
TRACKED_AND_STAGED = {**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(): ""}
NOTHING_STAGED = {**tracked(), **on_main(TIP), add(): "", staged(): ""}
RESULT = {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True}
UNTAGGED = UntaggedDocumentsError(plan_hash=DIGEST, spec_path=SPEC, plan_path=PLAN)
EDITED_PLAN = "# plan\n\nrewritten.\n"
EDITED_DIGEST = "078495f9"
NOT_UTF8_DIGEST = "33145b47"
DOTTED = f"{HOP}/../{WORKTREE.name}"
SPACED_SUBJECT = "docs: add spec and plan for   Spaced  "
CHECK_FAILED = GitError("fatal: not a git repository", argv=list(ignore(SPEC)), exit_code=128)
NO_GIT = GitError("could not run git: [Errno 2] No such file or directory: 'git'", argv=list(ignore(SPEC)), exit_code=None)
ADD_FAILED = GitError(f"fatal: Unable to create '{WT}/.git/index.lock': File exists.", argv=list(add()), exit_code=128)
COMMIT_FAILED = GitError("Author identity unknown", argv=list(commit()), exit_code=128)
LOG_FAILED = GitError("fatal: your current branch 'main' does not have any commits yet", argv=list(log()), exit_code=128)
MOVED = GitError(f"cannot lock ref '{TASK}': is at {'9' * 40} but expected {C}", argv=list(moved(TASK, C2, C)), exit_code=128)
FORBIDDEN = {"-A", "--all", "--amend", "clean", "push", "rm", "restore", "rebase", "filter-branch", "cherry-pick"}
DRAFTED = {**tracked(), **drafted(), add(): "", staged(): STAGED_BOTH, commit(): ""}
HOLDING = {**tracked(), **on_task(A, f"{A} {BASE}\n", f"{A} {BASE}\n", {A: draft_raws()["a"]}), hashed(SCRATCH): f"{A2}\n",
           moved(TASK, A2, A): "", add(): "", staged(): "",
           log(): f"draft spec\n\nCo-Authored-By: Claude <noreply@anthropic.com>\nPlan-Hash: {DIGEST}\n\nbase\n\n"}
```

```python
HOLDING_CALLS = [*CHECKS, *retire_probes(), cat(A), *backfill_probes(A), cat(A), hashed(SCRATCH), moved(TASK, A2, A),
                 add(), staged(), log()]
RETIRING = {**tracked(), **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old()}), head_tip(): [f"{OLD}\n", f"{BASE}\n"],
            ordered(BASE, ["^main"]): "", dirty(): "", under_head(): f"{TASK}\n", preserve(STALE, OLD): "", reset("main"): "", add(): "",
            saved(SPEC): f"{blob_of(SPEC)}\n", saved(PLAN): f"{blob_of(PLAN)}\n",
            **{argv: "" for path in (SPEC, PLAN) for argv in restored(path)}, staged(): STAGED_BOTH, commit(): ""}
RETIRED_CALLS = [*CHECKS, *retire_probes(), cat(OLD), dirty(), under_head(), head_tip(), preserve(STALE, OLD),
                 resolves("origin/main"),
                 saved(SPEC), saved(PLAN), reset("main"), *restored(SPEC), *restored(PLAN), *backfill_probes(BASE), add(), staged(),
                 commit()]

ROWS = [
    pytest.param(dict(answers=TRACKED_AND_STAGED), RESULT, COMMITTED,
                 id="tracked documents are added and committed under the exact subject and trailer"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n\nbase\n\n"}), RESULT, CHECKED,
                 id="nothing staged and a branch commit carries the hash commits nothing"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): "docs: by hand\n\nPlan-Hash: 0123abcd\n\n"}), UNTAGGED, CHECKED,
                 id="nothing staged and only another hash on the branch raises untagged"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): f"Plan-Hash: {DIGEST}0\nx Plan-Hash: {DIGEST}\n"}), UNTAGGED, CHECKED,
                 id="the hash as part of a longer log line does not count"),
    pytest.param(dict(answers={**NOTHING_STAGED, log(): LOG_FAILED}), UNTAGGED, CHECKED,
                 id="a log that fails reads as no tagged commit"),
    pytest.param(dict(answers=IGNORED), {"plan_hash": DIGEST, "backfilled": [], "documents_committed": False},
                 [*CHECKS, *PROBES], id="both ignored are hashed and neither added nor committed"),
    pytest.param(dict(answers={ignore(SPEC): "", ignore(PLAN): not_ignored(PLAN)}),
                 PartlyIgnoredDocumentsError(ignored=SPEC, tracked=PLAN), CHECKS,
                 id="only the spec ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): not_ignored(SPEC), ignore(PLAN): ""}),
                 PartlyIgnoredDocumentsError(ignored=PLAN, tracked=SPEC), CHECKS,
                 id="only the plan ignored raises before any add"),
    pytest.param(dict(answers={ignore(SPEC): CHECK_FAILED}), CHECK_FAILED, [ignore(SPEC)],
                 id="a check-ignore failing otherwise propagates"),
    pytest.param(dict(answers={ignore(SPEC): NO_GIT}), NO_GIT, [ignore(SPEC)], id="git that cannot start propagates"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): ADD_FAILED}), ADD_FAILED, [*CHECKS, *PROBES, add()],
                 id="a failing add propagates"),
    pytest.param(dict(answers={**TRACKED_AND_STAGED, commit(): COMMIT_FAILED}), COMMIT_FAILED, COMMITTED,
                 id="a failing commit propagates"),
    pytest.param(dict(answers=TRACKED_AND_STAGED,
                      args=dict(worktree=f" {WT} ", spec_path=f"  {SPEC} ", plan_path=f" {PLAN}  ", base_branch=" main ")),
                 RESULT, COMMITTED, id="padded arguments reach git stripped"),
    pytest.param(dict(answers=TRACKED_AND_STAGED, args=dict(worktree=Path(WT), spec_path=Path(SPEC), plan_path=Path(PLAN))),
                 RESULT, COMMITTED, id="path objects are accepted"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(subject=SPACED_SUBJECT): ""},
                      args=dict(card_details=SimpleNamespace(title="  Spaced  "))),
                 RESULT, [*CHECKS, *PROBES, add(), staged(), commit(subject=SPACED_SUBJECT)],
                 id="a padded title is kept in the subject"),
    pytest.param(dict(answers={**tracked(), **on_main(TIP), add(): "", staged(): STAGED_BOTH, commit(NOT_UTF8_DIGEST): ""},
                      files=dict(plan=b"\xff\xfe plan")),
                 {**RESULT, "plan_hash": NOT_UTF8_DIGEST}, [*CHECKS, *PROBES, add(), staged(), commit(NOT_UTF8_DIGEST)],
                 id="a plan that is not utf8 is hashed"),
    pytest.param(dict(answers={**tracked(DOTTED), **on_main(TIP, DOTTED), add(DOTTED): "", staged(DOTTED): STAGED_BOTH,
                               commit(worktree=DOTTED): ""},
                      args=dict(worktree=DOTTED), folders=[HOP]),
                 RESULT, [ignore(SPEC, DOTTED), ignore(PLAN, DOTTED), *probes(TIP, DOTTED), add(DOTTED), staged(DOTTED),
                          commit(worktree=DOTTED)],
                 id="a worktree spelled with a dot-dot hop still works"),
    pytest.param(dict(answers=DRAFTED), {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True},
                 [*CHECKS, *drafted_calls(), add(), staged(), commit()],
                 id="drafts on the branch are backfilled before the documents are committed"),
    pytest.param(dict(answers=HOLDING), {"plan_hash": DIGEST, "backfilled": [A], "documents_committed": True}, HOLDING_CALLS,
                 id="drafts that already hold the documents are stamped instead of raising"),
    pytest.param(dict(answers={ignore(SPEC): "", ignore(PLAN): "", **drafted()}),
                 {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": False}, [*CHECKS, *drafted_calls()],
                 id="ignored documents still get their drafts backfilled"),
    pytest.param(dict(answers=RETIRING),
                 {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}, RETIRED_CALLS,
                 id="a stale branch is retired before the documents are committed"),
    pytest.param(dict(answers={**DRAFTED, moved(TASK, C2, C): MOVED}), MOVED, [*CHECKS, *drafted_calls()],
                 id="a refused backfill update-ref propagates before any add"),
]


class Reads:
    """The real files of the wired program as the docs commit sees them: `read` holds the path of each `read_bytes`
    asked, noted before the real read, so a read that raises is noted too."""

    def __init__(self, files: Files) -> None:
        self.files = files
        self.read: list[Path] = []

    def is_folder(self, path: Path) -> bool:
        return self.files.is_folder(path)

    def real_path(self, path: Path) -> Path:
        return self.files.real_path(path)

    def is_file(self, path: Path) -> bool:
        return self.files.is_file(path)

    def read_bytes(self, path: Path) -> bytes:
        self.read.append(path)
        return self.files.read_bytes(path)


@dataclass(frozen=True)
class Step:
    """The docs commit `service` of the wired program `w`, the git it runs through and the file reads it asked."""

    service: DocsCommitService
    w: Wired
    git: Scratched
    reads: Reads


def step(
    answers: Mapping[tuple[str, ...], object] | None = None,
    written: Mapping[Path, bytes | str] | None = None,
    folders: Iterable[Path] = (),
) -> Step:
    """The docs commit of a program wired over the git `answers` and the clock at `NOW`, with the folder `WORKTREE` and
    `folders` made and `written` (both documents, unless given) written."""
    w = wired(git=answers, files=documents() if written is None else written, folders=[WORKTREE, *folders], now=NOW)
    ports = w.app.ports.workflow
    git = Scratched(w.fakes.git)
    reads = Reads(ports.files)
    return Step(DocsCommitService(git, reads, DocsBackfillService(git, ports.scratch, w.fakes.clock)), w, git, reads)


def committed(given: dict[str, object]) -> tuple[object, FakeGitPort]:
    s = step(given["answers"], documents(**given.get("files", {})), given.get("folders", ()))
    try:
        outcome: object = s.service.commit_documents(**{**ARGS, **given.get("args", {})})
    except (RuntimeError, ValueError, OSError, LookupError) as error:
        outcome = error
    return outcome, s.w.fakes.git


def shape(error: BaseException) -> tuple[type, str, dict[str, object]]:
    return type(error), str(error), vars(error)


@pytest.mark.parametrize("given, then, calls", ROWS)
def test_commit_documents(given, then, calls):
    outcome, git = committed(given)

    assert git.calls == [list(argv) for argv in calls]
    if isinstance(then, GitError):
        assert outcome is then
    elif isinstance(then, Exception):
        assert isinstance(outcome, Exception) and shape(outcome) == shape(then)
    else:
        assert outcome == then
        assert list(outcome) == list(then)


@pytest.mark.parametrize("overrides, extra, message", [
    pytest.param(dict(plan_path="docs/superpowers/plans/absent.md"), {},
                 f"{P} cannot find the plan_path document at '{REAL_WT}/docs/superpowers/plans/absent.md'; the `plan` phase "
                 "was supposed to write it", id="absent plan"),
    pytest.param(dict(spec_path="docs/superpowers/specs/absent.md"), {},
                 f"{P} cannot find the spec_path document at '{REAL_WT}/docs/superpowers/specs/absent.md'; the `spec` phase "
                 "was supposed to write it", id="absent spec"),
    pytest.param(dict(spec_path=""), {}, f"{P} needs a non-empty spec_path, got ''", id="empty spec"),
    pytest.param(dict(plan_path="   "), {}, f"{P} needs a non-empty plan_path, got '   '", id="blank plan"),
    pytest.param(dict(plan_path=None), {}, f"{P} needs a path string for plan_path, got None", id="none plan"),
    pytest.param(dict(spec_path="/etc/passwd"), {},
                 f"{P} needs a worktree-relative spec_path, but '/etc/passwd' is absolute; `git add --` would stage a file "
                 "outside the run", id="absolute spec"),
    pytest.param(dict(plan_path="/tmp/absolute-plan.md"), {},
                 f"{P} needs a worktree-relative plan_path, but '/tmp/absolute-plan.md' is absolute; `git add --` would stage "
                 "a file outside the run", id="absolute plan"),
    pytest.param(dict(worktree="relative/worktree"), {},
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="relative worktree"),
    pytest.param(dict(worktree=MISSING), {},
                 f"{P} needs an existing absolute worktree directory, got '{MISSING}'", id="missing worktree"),
    pytest.param(dict(card_details=None), {},
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got None", id="none card"),
    pytest.param(dict(card_details=SimpleNamespace(title="  ")), {},
                 f"{P} needs card_details carrying a non-blank title for the commit subject, got namespace(title='  ')",
                 id="blank title"),
    pytest.param(dict(spec_path="../escape.md"), {},
                 f"{P} refuses spec_path '{WT}/../escape.md': it resolves to '{ESCAPED}', which is outside the "
                 f"worktree '{WT}'", id="spec escaping by dot-dot"),
    pytest.param(dict(base_branch=""), {}, f"{P} needs a non-empty base_branch, got ''", id="empty base"),
    pytest.param(dict(base_branch="   "), {}, f"{P} needs a non-empty base_branch, got '   '", id="blank base"),
    pytest.param(dict(base_branch=None), {}, f"{P} needs a non-empty base_branch, got None", id="none base"),
    pytest.param(dict(spec_path="../escape.md"), {WORKTREE.parent / "escape.md": "# not in the worktree\n"},
                 f"{P} refuses spec_path '{WT}/../escape.md': it resolves to '{ESCAPED}', which is outside the "
                 f"worktree '{WT}'", id="outside through an existing file"),
    pytest.param(dict(worktree=f"{WT}/{SPEC}"), {},
                 f"{P} needs an existing absolute worktree directory, got '{WT}/{SPEC}'", id="a worktree that is a file"),
    pytest.param(dict(worktree="relative/worktree", spec_path=""), {},
                 f"{P} needs an existing absolute worktree directory, got 'relative/worktree'", id="the worktree is checked first"),
])
def test_a_bad_argument_raises_value_error_before_any_git_runs(overrides, extra, message):
    s = step(written={**documents(), **extra})

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        s.service.commit_documents(**{**ARGS, **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert s.w.fakes.git.calls == []
    assert s.reads.read == []


def test_a_plan_unreadable_raises_before_any_git_runs():
    s = step()
    plan = WORKTREE / PLAN
    plan.chmod(0o000)
    try:
        with pytest.raises(PermissionError) as raised:
            s.service.commit_documents(**ARGS)
    finally:
        plan.chmod(0o644)

    assert (raised.value.errno, raised.value.filename) == (errno.EACCES, str(REAL_WT / PLAN))
    assert s.w.fakes.git.calls == []
    assert s.reads.read == [REAL_WT / PLAN]


def test_a_plan_edited_between_runs_gets_its_own_commit():
    s = step({**tracked(), **on_main(TIP), add(): "", staged(): [STAGED_BOTH, f"{PLAN}\n"], commit(): "",
              commit(EDITED_DIGEST): ""})

    first = s.service.commit_documents(**ARGS)
    (WORKTREE / PLAN).write_text(EDITED_PLAN, encoding="utf-8")
    second = s.service.commit_documents(**ARGS)

    assert (first, second) == (RESULT, {**RESULT, "plan_hash": EDITED_DIGEST})
    assert s.w.fakes.git.calls == [list(argv) for argv in [*COMMITTED, *CHECKS, *PROBES, add(), staged(), commit(EDITED_DIGEST)]]


def test_ignored_documents_track_a_plan_edited_between_runs():
    s = step(IGNORED)

    first = s.service.commit_documents(**ARGS)
    (WORKTREE / PLAN).write_text(EDITED_PLAN, encoding="utf-8")
    second = s.service.commit_documents(**ARGS)

    assert (first, second) == ({"plan_hash": DIGEST, "backfilled": [], "documents_committed": False},
                               {"plan_hash": EDITED_DIGEST, "backfilled": [], "documents_committed": False})
    assert s.w.fakes.git.calls == [list(argv) for argv in [*CHECKS, *PROBES, *CHECKS, *PROBES]]


def test_a_second_call_after_a_backfill_is_a_no_op():
    docs = "5" * 40
    rebuilt = rebuilt_raws()
    docs_raw = raw("6" * 40, C2, f"{IDENTITY} 1767225600 +0000", f"{IDENTITY} 1767225600 +0000",
                   f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n")
    s = step({**DRAFTED,
              listing(["^main"]): [f"{C} {B}\n{B} {A}\n{A} {BASE}\n", f"{docs} {C2}\n{C2} {B2}\n{B2} {A2}\n{A2} {BASE}\n"],
              head_tip(): [f"{C}\n", f"{docs}\n"],
              ordered(docs, ["^main"]): f"{A2} {BASE}\n{B2} {A2}\n{C2} {B2}\n{docs} {C2}\n",
              cat(A2): rebuilt["a"], cat(B2): rebuilt["b"], cat(C2): rebuilt["c"], cat(docs): docs_raw,
              staged(): [STAGED_BOTH, ""], log(): f"{SUBJECT}\n\nPlan-Hash: {DIGEST}\n\n"})

    first = s.service.commit_documents(**ARGS)
    second = s.service.commit_documents(**ARGS)

    assert (first, second) == ({"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True}, RESULT)
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        *CHECKS, *drafted_calls(), add(), staged(), commit(),
        *CHECKS, *retire_probes(), cat(docs), *backfill_probes(docs), cat(A2), cat(B2), cat(C2), cat(docs), add(), staged(), log(),
    ]]
    assert [argv for argv in s.w.fakes.git.calls if "update-ref" in argv] == [list(moved(TASK, C2, C))]


def test_the_step_runs_no_forbidden_git_verb():
    seen = [committed(row.values[0])[1].calls for row in ROWS]
    every = [argv for calls in seen for argv in calls]
    resets = [(calls, index) for calls in seen for index, argv in enumerate(calls) if "reset" in argv]

    assert seen == [[list(argv) for argv in row.values[2]] for row in ROWS]
    for argv in every:
        assert not set(argv) & FORBIDDEN, argv
        if "add" in argv:
            assert "." not in argv and "*" not in " ".join(argv), argv
        if "checkout" in argv:
            assert "-f" not in argv, argv
    assert [calls[index] for calls, index in resets] == [list(reset("main"))]
    assert all(any(argv[:4] == ["-C", WT, "update-ref", STALE] for argv in calls[:index]) for calls, index in resets)
    assert any("add" in argv for argv in every)
    assert any("commit" in argv for argv in every)
    assert any("update-ref" in argv for argv in every)


PLAN_ARGS = dict(card_details=SimpleNamespace(title=TITLE), plan_path=PLAN, worktree=WT, base_branch="main")
SPEC_ARGS = dict(card_details=SimpleNamespace(title=TITLE), spec_path=SPEC, worktree=WT, base_branch="main")
SPEC_RESULT = {"plan_hash": SPEC_DIGEST, "backfilled": [], "documents_committed": True}
KEYS = ["plan_hash", "backfilled", "documents_committed"]
COMMIT_PLAN = commit_one(PLAN, DIGEST, PLAN_SUBJECT)
COMMIT_SPEC = commit_one(SPEC, SPEC_DIGEST, SPEC_SUBJECT)
ONE_DOCUMENT = [
    pytest.param("commit_plan", PLAN, PLAN_BODY, DIGEST, dict(spec_path=None, plan_path=PLAN), id="the plan"),
    pytest.param("commit_spec", SPEC, SPEC_BODY, SPEC_DIGEST, dict(spec_path=SPEC, plan_path=None), id="the spec"),
]


def one_step_args(method: str) -> dict[str, object]:
    return {"commit_plan": PLAN_ARGS, "commit_spec": SPEC_ARGS}[method]


def test_commit_plan_commits_the_plan_alone_under_its_hash():
    s = step({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
              COMMIT_PLAN: ""}, one_document(PLAN, PLAN_BODY))

    outcome = s.service.commit_plan(**PLAN_ARGS)

    assert (outcome, list(outcome)) == (RESULT, KEYS)
    assert s.w.fakes.git.calls == [list(argv) for argv in [ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]
    assert s.reads.read == [REAL_WT / PLAN]


def test_commit_plan_twice_commits_once():
    s = step({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "",
              staged_one(PLAN): [f"{PLAN}\n", ""], COMMIT_PLAN: "",
              log(): f"{PLAN_SUBJECT}\n\nPlan-Hash: {DIGEST}\n\nbase\n\n"}, one_document(PLAN, PLAN_BODY))

    first = s.service.commit_plan(**PLAN_ARGS)
    second = s.service.commit_plan(**PLAN_ARGS)

    assert (first, second) == (RESULT, RESULT)
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN,
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), log(),
    ]]


def test_commit_plan_backfills_the_branch():
    s = step({ignore(PLAN): not_ignored(PLAN), **drafted(), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
              COMMIT_PLAN: ""}, one_document(PLAN, PLAN_BODY))

    outcome = s.service.commit_plan(**PLAN_ARGS)

    assert outcome == {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(PLAN), *drafted_calls(), add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]


def test_commit_spec_commits_the_spec_alone_under_the_specs_hash():
    s = step({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n",
              COMMIT_SPEC: ""}, one_document(SPEC, SPEC_BODY))

    outcome = s.service.commit_spec(**SPEC_ARGS)

    assert SPEC_DIGEST == hashlib.sha256(SPEC_BODY.encode("utf-8")).hexdigest()[:8]
    assert (outcome, list(outcome)) == (SPEC_RESULT, KEYS)
    assert s.w.fakes.git.calls == [list(argv) for argv in [ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert s.reads.read == [REAL_WT / SPEC]


def test_commit_spec_twice_commits_once():
    s = step({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "",
              staged_one(SPEC): [f"{SPEC}\n", ""], COMMIT_SPEC: "",
              log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"}, one_document(SPEC, SPEC_BODY))

    first = s.service.commit_spec(**SPEC_ARGS)
    second = s.service.commit_spec(**SPEC_ARGS)

    assert (first, second) == (SPEC_RESULT, SPEC_RESULT)
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC,
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), log(),
    ]]


def test_commit_spec_backfills_the_branch():
    s = step({ignore(SPEC): not_ignored(SPEC), **drafted(digest=SPEC_DIGEST), add_one(SPEC): "",
              staged_one(SPEC): f"{SPEC}\n", COMMIT_SPEC: ""}, one_document(SPEC, SPEC_BODY))

    outcome = s.service.commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": SPEC_DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(SPEC), *drafted_calls(digest=SPEC_DIGEST), add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert [f"Plan-Hash: {SPEC_DIGEST}" in text.decode("utf-8") for text in s.git.written] == [True, False, True]
    assert [path.exists() for path in s.git.held] == [False, False, False]


def test_a_spec_edited_after_its_commit_makes_the_branch_stale():
    commit_edited = commit_one(SPEC, EDITED_SPEC_DIGEST, SPEC_SUBJECT)
    s = step({ignore(SPEC): not_ignored(SPEC),
              **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
              head_tip(): [f"{OLD}\n", f"{BASE}\n"], ordered(BASE, ["^main"]): "", dirty_one(SPEC): "",
              under_head(): f"{TASK}\n", preserve(STALE, OLD): "", reset("main"): "",
              saved(SPEC): f"{blob_of(SPEC)}\n", **{argv: "" for argv in restored(SPEC)},
              add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n", commit_edited: ""}, one_document(SPEC, EDITED_SPEC_BODY))

    outcome = s.service.commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": EDITED_SPEC_DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), dirty_one(SPEC), under_head(), head_tip(), preserve(STALE, OLD),
        resolves("origin/main"), saved(SPEC), reset("main"), *restored(SPEC), *backfill_probes(BASE),
        add_one(SPEC), staged_one(SPEC), commit_edited,
    ]]


def test_an_unedited_spec_keeps_its_branch():
    s = step({ignore(SPEC): not_ignored(SPEC),
              **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
              add_one(SPEC): "", staged_one(SPEC): "", log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"},
             one_document(SPEC, SPEC_BODY))

    outcome = s.service.commit_spec(**SPEC_ARGS)

    assert outcome == SPEC_RESULT
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), *backfill_probes(OLD), add_one(SPEC), staged_one(SPEC), log()]]


def test_commit_spec_refuses_a_missing_spec_naming_itself():
    s = step(written=one_document(PLAN, PLAN_BODY))

    with pytest.raises(ValueError, match="cannot find the spec_path document") as raised:
        s.service.commit_spec(**SPEC_ARGS)

    assert str(raised.value) == (
        f"docs_commit.commit_spec cannot find the spec_path document at '{REAL_WT}/{SPEC}'; the `spec` phase was supposed "
        "to write it"
    )
    assert (s.w.fakes.git.calls, s.reads.read) == ([], [])


@pytest.mark.parametrize("method, overrides, message", [
    pytest.param("commit_plan", dict(plan_path="docs/superpowers/plans/absent.md"),
                 f"docs_commit.commit_plan cannot find the plan_path document at '{REAL_WT}/docs/superpowers/plans/absent.md'; "
                 "the `plan` phase was supposed to write it", id="plan absent"),
    pytest.param("commit_plan", dict(plan_path="/tmp/p.md"),
                 "docs_commit.commit_plan needs a worktree-relative plan_path, but '/tmp/p.md' is absolute; `git add --` would "
                 "stage a file outside the run", id="plan absolute"),
    pytest.param("commit_spec", dict(spec_path=None), "docs_commit.commit_spec needs a path string for spec_path, got None",
                 id="spec none"),
    pytest.param("commit_spec", dict(spec_path="  "), "docs_commit.commit_spec needs a non-empty spec_path, got '  '",
                 id="spec blank"),
    pytest.param("commit_plan", dict(worktree="relative/worktree"),
                 "docs_commit.commit_plan needs an existing absolute worktree directory, got 'relative/worktree'",
                 id="plan relative worktree"),
    pytest.param("commit_spec", dict(worktree=None), "docs_commit.commit_spec needs an absolute worktree path, got None",
                 id="spec no worktree"),
    pytest.param("commit_spec", dict(worktree=MISSING),
                 f"docs_commit.commit_spec needs an existing absolute worktree directory, got '{MISSING}'",
                 id="spec missing worktree"),
    pytest.param("commit_plan", dict(card_details=SimpleNamespace(title="  ")),
                 "docs_commit.commit_plan needs card_details carrying a non-blank title for the commit subject, got "
                 "namespace(title='  ')", id="plan blank title"),
    pytest.param("commit_spec", dict(base_branch=""), "docs_commit.commit_spec needs a non-empty base_branch, got ''",
                 id="spec empty base"),
    pytest.param("commit_plan", dict(plan_path="../escape.md"),
                 f"docs_commit.commit_plan refuses plan_path '{WT}/../escape.md': it resolves to '{ESCAPED}', which "
                 f"is outside the worktree '{WT}'", id="plan escaping by dot-dot"),
])
def test_the_one_document_steps_refuse_naming_themselves(method, overrides, message):
    s = step()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        getattr(s.service, method)(**{**one_step_args(method), **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert (s.w.fakes.git.calls, s.reads.read) == ([], [])


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_commit_spec_with_nothing_to_commit_and_no_tagged_commit_is_untagged(method, path, body, digest, paths):
    s = step({ignore(path): not_ignored(path), **on_main(TIP), add_one(path): "", staged_one(path): "",
              log(): "docs: by hand\n\nPlan-Hash: 0123abcd\n\n"}, one_document(path, body))

    with pytest.raises(UntaggedDocumentsError) as raised:
        getattr(s.service, method)(**one_step_args(method))

    assert shape(raised.value) == shape(UntaggedDocumentsError(plan_hash=digest, **paths))
    assert s.w.fakes.git.calls == [list(argv) for argv in [ignore(path), *PROBES, add_one(path), staged_one(path), log()]]


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_an_ignored_document_is_hashed_and_never_committed(method, path, body, digest, paths):
    s = step({ignore(path): "", **on_main(TIP)}, one_document(path, body))

    outcome = getattr(s.service, method)(**one_step_args(method))

    assert outcome == {"plan_hash": digest, "backfilled": [], "documents_committed": False}
    assert s.w.fakes.git.calls == [list(argv) for argv in [ignore(path), *PROBES]]
```

Notes for the engineer:
- The file above is one file, shown in two blocks only for length; paste them one after the other. If ruff reports the import order (`I001`), run `uv run ruff check --fix <file>` once and read the diff.
- The rows of `ROWS` are the old ones word for word, except: `DOTTED` is under the sandbox and its row adds `folders=[HOP]` (on real disk `x/..` needs `x` to exist); `ADD_FAILED`'s text names the sandbox worktree.
- `test_the_step_runs_no_forbidden_git_verb` gains one line, `assert seen == [...]`: each of the 22 wired programs shares one sandbox, and the line proves every row still ran its own script (Review Focus 1).
- `test_commit_spec_backfills_the_branch` gains `assert [path.exists() for path in s.git.held] == [False, False, False]` (Review Focus 4).
- `test_a_plan_unreadable_raises_before_any_git_runs` asserted `raised.value is denied` (the object the fake held); over real disk it asserts the error's `errno` and `filename`, and now also that the plan was the one file read.

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_docs_commit_service.py
```
Expected: `68 passed`. If a message row fails only on its path text, print `raised.value` and check whether the service names the given path (`WT`) or the resolved one (`REAL_WT`): `required_inside` and `missing_document` name the resolved one, every "got '...'" message echoes the argument as given.

- [ ] **Step 4: See each kind of test fail for the right reason, then put it back**

Make each edit below alone, run the named test, read the failure, and undo the edit (`git diff` must show none of them afterwards). Each failure must show the real outcome the id names, not a `LookupError` or an unrelated refusal.

1. Result row: in the row `tracked documents are added and committed under the exact subject and trailer`, change `RESULT` to `{**RESULT, "documents_committed": False}`.
   Run: `uv run pytest -q "tests/modules/workflow/application/services/test_docs_commit_service.py::test_commit_documents[tracked documents are added and committed under the exact subject and trailer]"`
   Expected: FAIL, the real outcome shows `'documents_committed': True`.
2. Error row: in `only the spec ignored raises before any add`, swap to `PartlyIgnoredDocumentsError(ignored=PLAN, tracked=SPEC)`.
   Expected: FAIL, the real error names `ignored=SPEC`.
3. GitError row: in `a failing add propagates`, change the expected `ADD_FAILED` to `COMMIT_FAILED`.
   Expected: FAIL, `outcome is then` false; the outcome is `ADD_FAILED`.
4. Dot-dot row: remove `folders=[HOP]` from `a worktree spelled with a dot-dot hop still works`.
   Expected: FAIL with `git.calls == []` against the expected calls: the real disk refuses the worktree (this is the row that would pass for the wrong reason without its folder).
5. Bad argument: in `missing worktree`, set the worktree to `WT` (an existing folder).
   Run: `uv run pytest -q "tests/modules/workflow/application/services/test_docs_commit_service.py::test_a_bad_argument_raises_value_error_before_any_git_runs[missing worktree]"`
   Expected: FAIL: no `ValueError` is raised before git; the step reaches git (`LookupError` for the unscripted check-ignore).
6. Unreadable plan: replace `plan.chmod(0o000)` with `plan.chmod(0o644)`.
   Expected: FAIL: the real read succeeds, the step goes on to git and raises `LookupError` (no git answer scripted for the check-ignore), not `PermissionError`. Run as root, the chmod cannot refuse a read; the suite does not run as root.
7. Reads: in `test_commit_plan_commits_the_plan_alone_under_its_hash`, change the expected read to `[REAL_WT / SPEC]`.
   Expected: FAIL, the real read is the plan.
8. Edited between runs: in `test_a_plan_edited_between_runs_gets_its_own_commit`, delete the `write_text` line.
   Expected: FAIL: the second run hashes `DIGEST` again and asks git `commit()`'s staged answer, not `commit(EDITED_DIGEST)`.
9. Scratch: in `test_commit_spec_backfills_the_branch`, change `[True, False, True]` to `[True, True, True]`.
   Expected: FAIL, the real scratch held the stamped `b` commit unchanged.

- [ ] **Step 5: Move the assertions (check)**

Run: `grep -n "\.read\b\|\.written\|\.held\|\.calls\|fake\.\|FakeFiles\|FakeScratch\|FakeClock" tests/modules/workflow/application/services/test_docs_commit_service.py`
Expected: only `s.reads.read` (the pass-through over the real files), `s.git.written`/`s.git.held` (paths and bytes of the real scratch files, noted as git is asked to hash them), and `FakeGitPort.calls` (`s.w.fakes.git.calls`, `git.calls`, `.calls` in the forbidden-verb test). No `FakeFiles`, `FakeScratch` or `FakeClock` remains.

- [ ] **Step 6: Failures and cases that do not survive**

Every failure in this file is a git failure scripted on `FakeGitPort` (an edge) or a real sandbox condition (a missing document, a file where the worktree folder is expected, a missing folder, an unreadable plan, a path outside the worktree). No id is dropped. Confirm in Step 8.

- [ ] **Step 7: Delete what nothing names**

Run:
```bash
grep -rlw FakeFiles tests | grep -v tests/fakes/fake_files.py
grep -rlw FakeScratch tests | grep -v tests/fakes/fake_scratch.py
grep -rn "docs_commit_answers import\|docs_commit_answers\.\(files\|one_file\)\b" tests
```
Expected: `FakeFiles` is still named by `helpers.py`, `test_ensure_worktree.py`, `test_merge_tip.py`, `test_check_service.py`, `declared_workflows.py`, `ports/test_files.py`, `tests/architecture/test_fakes_are_edges.py`; `FakeScratch` by `declared_workflows.py`, `ports/test_scratch.py`, `tests/architecture/test_fakes_are_edges.py`. Neither is deleted and `LEGACY_WORKFLOW` is not touched. No one names `files`/`one_file` of `docs_commit_answers`.

Update the test map: in `docs/project/engine-test-map/test_docs_commit.md` line 11, replace

```
   arguments, in the right order, for every state, over `FakeGitPort` and `FakeFiles`. The symlinked worktree is proved
```
with
```
   arguments, in the right order, for every state, over `FakeGitPort` and the real files of a wired program. The symlinked worktree is proved
```
Then re-wrap that paragraph to the file's line width (120 characters) if the line is now longer, without changing other words.

- [ ] **Step 8: Check**

Run:
```bash
timeout 300 uv run pytest -q --durations=10 tests/modules/workflow/application/services/test_docs_commit_service.py
uv run pytest --collect-only -q tests/modules/workflow/application/services/test_docs_commit_service.py > /tmp/after.txt; diff /tmp/before.txt /tmp/after.txt
timeout 300 uv run pytest -q tests/architecture
```
Expected: `68 passed`; any test over 1 s is named in the report (`test_the_step_runs_no_forbidden_git_verb` builds 22 wired programs and is the likeliest; if it is over 1 s, report its time — do not drop rows from it). The `diff` prints only the differing last line (the collection time) or nothing; no id is gone. `tests/architecture` passes (map rows, findings, no wall clock, fakes guard).

- [ ] **Step 9: Gates and commit**

Run:
```bash
timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all green.

```bash
git add -A tests docs/project/engine-test-map
git commit -m "tests(workflow): docs_commit_service runs the real code" -m "DocsCommitService is built over FakeGitPort through Scratched, the wired program's real files (seen through Reads, a pass-through that notes each read_bytes) and its real scratch, and the wired clock at NOW. docs_commit_answers puts its worktree WT in the sandbox (the wired WT) and its documents and one_document builders give what wired(files=...) writes, in place of FakeFiles. The unreadable plan is a real chmod 000; the dot-dot worktree row makes its hop folder, as real disk needs it; the forbidden-verb test also checks every row ran its own script, and the spec backfill leaves no scratch file.
Code wins: the worktree is under the sandbox in place of /abs/wt; the refusals that name a resolved path name the real path of the worktree.
No id dropped. FakeFiles and FakeScratch keep users outside this card, so neither is deleted." -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review

- **Card coverage:** the one file of the card is migrated (Step 3); its support file moves with it (Step 2); ids recorded and compared (Steps 1, 8); fail-for-the-right-reason per outcome kind (Step 4); assertions on own-code fakes moved (Step 5); failures at the edge or as real sandbox conditions, nothing dropped (Step 6); deletion check with the result that nothing is deleted (Step 7); the map row that describes `S` over `FakeFiles` is updated (Step 7); gates and commit (Step 9).
- **Placeholders:** none; every code step carries its code.
- **Names:** `documents`, `one_document`, `WT`, `Scratched`, `Reads`, `Step`, `step`, `committed`, `REAL_WT`, `ESCAPED`, `MISSING`, `HOP`, `DOTTED` are defined once and used with the same signatures throughout.
- **Review Focus:** each of the five lines has its assertion in Task 1 Step 3 (rows' own scripts in the forbidden-verb test; Step 4 flips incl. the hop folder; `REAL_WT` in resolved-path messages and reads; scratch files gone; `chmod` restored in `finally`).
