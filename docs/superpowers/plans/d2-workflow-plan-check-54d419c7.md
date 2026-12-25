# D2: workflow: `plan_check` discards stale documents

Card: `54d419c7`. Parent design: `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch
`docs/live-board-spec` (read with `git show docs/live-board-spec:<path>`), §4 rule 3 (lines 79-81), the order
paragraph (lines 83-87) and open questions 2 and 3 (lines 176-179). Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, Task D2 (lines 187-203) and "Global
constraints" (lines 19-37).

## 1. Goal

On a fresh walk of the `task` workflow, the step `plan_check` keeps a plan of the card only when it was signed off for
the card's current title and description (or signed off before the card-text line existed), and removes every other
plan and spec of the card from the card's working tree. The removals are not committed here.

## 2. Inherited constraints

- A plan is kept only when it is validated and its digest is the card's, or it has no digest line; any other plan or
  spec of the card's short id under `<worktree>/docs/superpowers/` is deleted, and the step answers `found: false`
  with `discarded: [paths]` (design §4 rule 3, lines 79-81).
- `plan_check` deletes in the working tree only; `docs_commit` stages the deletions later (design lines 83-86; that
  is card D3).
- The step keeps its name, so the `task` digest and saved checkpoints of unchanged cards stay valid (design line 87).
- A draft never validated is discarded (open question 2, assumed answer, design lines 176-177).
- A validated plan with no digest line is kept (open question 3, assumed answer, design lines 178-179).
- `mark_validated` writes `<!-- task-pipeline: card-text <8 hex> -->`, the digest of title and description (design
  §4 rule 1, lines 73-74), through D1's `marker_suffix(text, digest)`.
- Plan global constraints (plan lines 19-37), copied:
  - Gates, all green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
    No release, tag, version bump or reinstall. Push nothing.
  - A card changes at most about 300 lines of code and tests and about ten files.
  - Run `uv run xarch where <path>` before creating a file. Fix what `xarch check` reports by its `fix:` line. Never
    loosen the profile, a guard, a gate or an existing test. No existing test is deleted or weakened.
  - No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
  - Tests run real code wired by `bootstrap/`; only edges are faked. No wall-clock wait.
  - Temporary files only through `tmp_path` or `tempfile`. `tests/recordings/` is never edited.

## 3. Definitions

- **Short id**: `card_short_id(card)` (D1 module `unlit/modules/workflow/application/logic/plan_check.py`).
- **Digest**: `card_text_digest(card_details)`.
- **Plans folder**: `<worktree>/docs/superpowers/plans` (`WRITTEN_PLANS`). **Specs folder**:
  `<worktree>/docs/superpowers/specs` (where the `spec` phase writes, `bundled_workflows.py:37`). A constant for the
  specs folder, next to `WRITTEN_PLANS` or private to the service, is the planner's choice.
- **A document of the card**: a regular file (`Files.is_file`) in the plans or specs folder whose name
  `matches_card(name, short)` holds for. Folders and other names are never touched.
- **Current plan**: a plan of the card whose text `is_current(text, digest)` holds for.
- **Worktree given**: `worktree` is not `None` and `str(worktree).strip()` is not empty.

## 4. Behavior

### 4.1 `Files.remove(path)` (port and `DiskFiles`)

- `remove(path: Path) -> None` deletes the file at `path`.
- A missing path raises `FileNotFoundError` with the file system's message
  (`[Errno 2] No such file or directory: '<path>'`). Any other `OSError` reaches the caller as it is.
- The port's docstring states this contract. `DiskFiles.remove` must raise for a missing file, so it does not use
  `LocalFiles.delete` (which passes `missing_ok=True`); it uses `Path.unlink()` without `missing_ok`.

### 4.2 `PlanCheckService.mark_validated(plan_path, worktree=None, card_details=None)`

- Without `card_details` (or `None`): unchanged; exactly today's bytes and answer.
- With `card_details`: appends `marker_suffix(text, card_text_digest(card_details))`, so the plan gains the
  validated line (when missing) and the card-text line for this text (when its last card-text line is not this
  digest). Answer `{"path": <path>, "appended": <whether anything was written>}`.
- Called twice with the same `card_details`, the second call appends nothing and the card-text line appears once.
- All existing error paths (blank `plan_path`, relative path without worktree, unreadable file) are unchanged.
- `card_details` binds by name from the walk's context (`bind_arguments`), so the step entry `mark_validated` needs no
  change.

### 4.3 `PlanCheckService.find_validated_plan(card, plans_dir=None, *, repo_dir=None, worktree=None, card_details=None)`

The step `plan_check` already runs `find_validated_plan`; it gains the keyword-only parameter `card_details` (default
`None`) and keeps its name. `Workflow.digest()` hashes each step's `run` as `module.qualname`
(`unlit/modules/workflow/domain/phases.py:105` and `:246`), so registering a method of another name would change
`task().digest()` and every saved `task` checkpoint would be refused on resume; the design's rule that the step keeps
its name and the digest stays valid (design line 87) requires the existing method.

`card` is resolved with `card_short_id` first, so a bad card id raises `ValueError` before any folder is listed or any
file removed.

**A. `plans_dir` is `None`, worktree given and `card_details` not `None`** (a fresh walk in a worktree):

1. List the plans folder. A folder that cannot be listed (`OSError`) counts as holding nothing.
2. For each plan of the card, in name order: read its text. It is kept when `is_current(text, digest)`. It is removed
   when not current, including a draft that holds no validated marker and a plan that cannot be read or decoded
   (`OSError`, `UnicodeDecodeError`): an unreadable plan cannot be shown to be current.
3. List the specs folder (same `OSError` rule). Each spec of the card is removed unless a kept plan has the same file
   name (a spec and its plan share the task stem). With no kept plan, every spec of the card is removed.
4. An `OSError` raised by `remove` reaches the caller (the step fails); files removed before it stay removed.
5. `discarded` is the list of removed files as worktree-relative POSIX strings (for example
   `docs/superpowers/plans/task-rows-a32af745.md`), plans first, then specs, each group in name order.
6. Answer:
   - No kept plan: `{"found": False, "path": "", "validated": False, "discarded": discarded}`.
   - A kept plan: what the same call without `card_details` answers after the removals
     (so `found` and `validated` are true, the path is the greatest kept plan, and `has_validated_plan` sends the walk
     to `docs_commit`), plus the key `"discarded": discarded` (possibly empty), so card D3 can commit the removal of a
     stale plan of another file name even when the walk skips ahead.

**B. Otherwise** (`plans_dir` given, no worktree given, or `card_details` is `None`): exactly today's answer and
effects, that is what the same call without `card_details` answers, no `discarded` key, and nothing removed.

Only the card's documents are ever removed: plans and specs of another short id, files of other names, and files
outside the two folders keep their bytes.

### 4.4 `find_validated_plan` without `card_details`

Called without `card_details` (as every caller but the fresh walk does), its answer and effects are today's. The
docstring grows to state case A. `tests/modules/workflow/application/services/test_plan_check_replay.py` and every
existing `find_validated_plan` test stay green unchanged.

### 4.5 Registration

- `DeclaredWorkflowsService.registry` is not changed: the step entry keyed `"find_validated_plan"` keeps running
  `self._plan_check.find_validated_plan`, which binds `card_details` by name from the walk's context. The key, the
  callable, the bundled declaration (`bundled_workflows.py:31`) and the phase name `plan_check` do not change, so `task().digest()` stays `TASK_DIGEST`
  (`1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`).
- `"mark_validated"` keeps running `self._plan_check.mark_validated`.

## 5. Tests

Run in steps (the card's command):
`uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/adapters/test_disk_files.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_plan_check_replay.py`

Service tests are in the **integration tier** (`test_plan_check_service.py`): they build `PlanCheckService` on the
real `DiskFiles` of a wired program (`service(files, folders)`, `WORKTREE`, `WRITTEN`, `CARD_UUID`), because the
contract is which files are left on disk, which only real files show. Card details are a mapping such as
`{"title": "Rows", "description": "old text"}`; a plan "signed for" a text holds `VALIDATED_MARKER` and the line
`<!-- task-pipeline: card-text <card_text_digest(details)> -->`.

| Test | File, tier, why | Given / When / Then |
|---|---|---|
| `test_a_plan_signed_for_another_text_is_discarded_with_its_spec` | plan_check_service, integration: files on disk | A plan and spec `task-rows-a32af745.md` signed for the old text; `find_validated_plan` with the new text (`card_details`) and the worktree. Both files are gone; answer `found False, path "", validated False, discarded [plan path, spec path]` (worktree-relative). |
| `test_a_draft_never_validated_is_discarded` | same | A plan with no marker and its spec. Both removed; `found False`; both in `discarded`. |
| `test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit` | same | A plan and spec signed for the same text. Both keep their bytes; answer is `found True, validated True`, path the plan, `discarded []`; `has_validated_plan(answer)` is true. |
| `test_a_plan_signed_before_the_digest_is_kept` | same | A plan with the marker and no card-text line, and its spec. Both kept; `has_validated_plan` true; `discarded []`. |
| `test_only_this_cards_documents_are_removed` | same | Stale plan and spec of `a32af745`, plus a plan and spec of `deadbeef`, an unrelated `notes.md`, and a file named like the card's plan outside the two folders. Only the two `a32af745` files are gone; every other file keeps its bytes (`held()` before/after). |
| `test_without_a_worktree_nothing_is_removed` | same | Parametrized ids `no_worktree`, `blank_worktree`, `no_card_details`, `plans_dir_given`: a stale plan; the answer equals the answer of the same call without `card_details`, has no `discarded` key, and every file keeps its bytes. |
| `test_mark_validated_writes_the_card_text_line_once` | same | An unmarked plan; `mark_validated(path, card_details=details)` twice. First `appended True`, second `appended False`; the text ends with the marker line then the card-text line, which appears once; `is_current(text, digest)` holds. |
| `test_the_task_digest_did_not_change` | test_task_declared, application tier where `TASK_DIGEST` lives: the step's name and declaration are a contract checkpoints depend on | `task().digest() == TASK_DIGEST`, the phase `plan_check` runs `parts.plan_check.find_validated_plan`, and that callable takes `card_details`. |
| `test_remove_deletes_a_file` | test_disk_files, adapter tier: real file system under `tmp_path` | A file; `disk().remove(path)`; it no longer exists and its sibling stays. |
| `test_remove_of_a_missing_file_raises` | same | `disk().remove(tmp_path / "gone.md")` raises `FileNotFoundError` matching `No such file or directory`. |

Review-focus tests the planner adds to the service task (same tier, same reason):

- `test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found`: a current plan
  `a-rows-a32af745.md` and a stale `z-rows-a32af745.md` (greater name) with specs of both names; the stale plan and
  its spec are removed, the current plan and its spec kept; answer `found True, validated True`, path the current plan,
  `discarded` the two stale paths.
- `test_an_unreadable_plan_is_discarded`: a plan that is not UTF-8 is removed and listed in `discarded`.
- `test_a_worktree_with_no_documents_folders_answers_not_found`: neither folder exists; answer `found False`,
  `discarded []`, nothing raised.
- `test_a_folder_named_like_a_plan_is_left_alone`: a folder `x-a32af745.md` in the plans folder is not removed and
  not in `discarded`.
- `test_a_bad_card_id_raises_before_anything_is_removed`: a fresh-walk call with the card `A32AF745` raises
  `ValueError` and every file keeps its bytes.
- `test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds`: `bind_arguments(checks.find_validated_plan, table,
  ...)` over a `subtask_context` table that holds `card_details` binds `card_details` and `worktree`, and the bound
  call discards a stale plan (proves the walk passes the arguments by name).

**Carry (changed contract, updated, not loosened):**
`tests/modules/workflow/application/task_walk.py` sets `PLAN_HASH` to the hash of the plan as `mark_validated` signs
it; the walk binds `card_details` into `mark_validated`, so the signed bytes gain the card-text line and `PLAN_HASH`
becomes the hash of those bytes (still the exact hash of the exact signed bytes).
`test_task_declared.py::test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists` (line 218, asserts
`phase.run == parts.plan_check.find_validated_plan`) and `test_declared_workflows_service.py:260` stay green
unchanged.

## 6. Out of scope

- Committing the deletions, binding `discarded` into `docs_commit` (card D3).
- Dropping a checkpoint of another card text (card D4).
- Renaming the step `find_validated_plan` or the phase `plan_check`, changing the bundled declaration or the
  registry, or adding a public method for the step.
- Any change to `find_validated_plan` when called without `card_details`, to `marker_suffix`/`is_current`/`card_text_digest` (D1), or to the specs and
  plans under `<repo_dir>/.claude/plans`.
- Engine-deviation notes and docs (card F1).

---

# D2: `plan_check` discards stale documents — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** On a fresh walk in a worktree, the `plan_check` step keeps only a plan signed off for the card's current
text (or signed before the card-text line existed) and deletes every other plan and spec of the card from the
worktree, answering which files it discarded.

**Architecture:** The `Files` port gains `remove(path)`, implemented by `DiskFiles` with `Path.unlink()`.
`PlanCheckService.find_validated_plan` (the method the `plan_check` step already runs) gains a keyword-only
`card_details`: with a worktree and card details it uses the D1 logic (`card_short_id`, `card_text_digest`,
`matches_card`, `is_current`) to keep a current plan and delete the card's other plans and specs; without them it is
exactly today's lookup. `mark_validated` gains `card_details` and signs the plan with the card-text line through
`marker_suffix(text, digest)`. No registry or declaration change, so `TASK_DIGEST` stays: the digest hashes the step's
`module.qualname` (spec §4.3, §4.5).

**Tech Stack:** Python 3, pytest (+ `pytest-xdist`), ruff, xarch; run everything through `uv run`.

**Spec:** `docs/superpowers/specs/d2-workflow-plan-check-54d419c7.md` (prepended above).

## Global Constraints

- Gates, all green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- No release, tag, version bump or reinstall. Push nothing.
- A card changes at most about 300 lines of code and tests and about ten files.
- Run `uv run xarch where <path>` before creating a file (this plan creates none). Fix what `xarch check` reports by
  its `fix:` line. Never loosen the profile, a guard, a gate or an existing test. No existing test is deleted or
  weakened.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges are faked. No wall-clock wait.
- Temporary files only through `tmp_path` or `tempfile`. `tests/recordings/` is never edited.
- `find_validated_plan` called without `card_details`, `marker_suffix`, `is_current`, `card_text_digest`, the registry,
  the bundled declaration (`bundled_workflows.py:31`) and the phase name `plan_check` do not change.
- Ruff line length is 140.

## Review Focus

1. **A stale plan beside a current one** (re-planned card keeps an older signed plan of another file name): the stale
   plan and its spec go, the current plan is found. Test `test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found` (Task 3).
2. **A plan that is not UTF-8**: it cannot be shown current, so it is removed and listed, not a crash. Test
   `test_an_unreadable_plan_is_discarded` (Task 3).
3. **A worktree with no `docs/superpowers` folders** (the usual first walk): answer `found False`, `discarded []`,
   nothing raised. Test `test_a_worktree_with_no_documents_folders_answers_not_found` (Task 3).
4. **A folder named like a plan**: never removed, never listed, and never answered as the found plan even when its
   name sorts after the kept plan. Test `test_a_folder_named_like_a_plan_is_left_alone` (Task 3).
5. **The walk binds by name**: the real binding table carries `card_details` (a `Card`) and `worktree`, and the bound
   call discards. Test `test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds` (Task 3).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/workflow/application/ports/files.py` | Modify | Port gains `remove(path)` and its contract. |
| `unlit/modules/workflow/adapters/disk_files.py` | Modify | `DiskFiles.remove` with `Path.unlink()`. |
| `tests/modules/workflow/adapters/test_disk_files.py` | Modify | Two adapter tests for `remove`. |
| `unlit/modules/workflow/application/services/plan_check_service.py` | Modify | `mark_validated(card_details)`, `find_validated_plan(card_details)`, three private helpers, `_WRITTEN_SPECS`. |
| `tests/modules/workflow/application/services/test_plan_check_service.py` | Modify | Integration tests for `mark_validated` and the discarding `find_validated_plan`. |
| `tests/modules/workflow/application/task_walk.py` | Modify (lines 37, 113) | `PLAN_HASH` is the hash of the plan as `mark_validated` now signs it for `CARD`. |
| `tests/modules/workflow/application/services/test_task_declared.py` | Modify (new test) | The step still runs `find_validated_plan`, which takes `card_details`; `TASK_DIGEST` unchanged. |

---

### Task 1: `Files.remove` on the port and on `DiskFiles`

**Files:**
- Modify: `unlit/modules/workflow/application/ports/files.py` (append a method to `Files`)
- Modify: `unlit/modules/workflow/adapters/disk_files.py` (append a method to `DiskFiles`)
- Test: `tests/modules/workflow/adapters/test_disk_files.py` (append two tests at the end)

**Interfaces:**
- Consumes: nothing.
- Produces: `Files.remove(self, path: Path) -> None` and `DiskFiles.remove(self, path: Path) -> None`. Deletes the file;
  a missing path raises `FileNotFoundError` (`[Errno 2] No such file or directory: '<path>'`); any other `OSError`
  propagates as is.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/workflow/adapters/test_disk_files.py` (two blank lines before each `def`):

```python
def test_remove_deletes_a_file(tmp_path):
    plan = tmp_path / "task-a32af745.md"
    plan.write_text("# plan\n", encoding="utf-8")
    sibling = tmp_path / "task-deadbeef.md"
    sibling.write_text("# other\n", encoding="utf-8")

    disk().remove(plan)

    assert (plan.exists(), sibling.read_text(encoding="utf-8")) == (False, "# other\n")


def test_remove_of_a_missing_file_raises(tmp_path):
    gone = tmp_path / "gone.md"

    with pytest.raises(FileNotFoundError, match="No such file or directory") as raised:
        disk().remove(gone)

    assert str(raised.value) == f"[Errno 2] No such file or directory: '{gone}'"
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_disk_files.py -k remove`
Expected: 2 failed, `AttributeError: 'DiskFiles' object has no attribute 'remove'`.

- [ ] **Step 3: Add the port method**

Append inside `class Files(Protocol)` in `unlit/modules/workflow/application/ports/files.py`, after `link_target`:

```python
    def remove(self, path: Path) -> None:
        """Delete the file at `path`. A missing path raises `FileNotFoundError` with the message the file system gives,
        `[Errno 2] No such file or directory: '<path>'`; any other `OSError` deleting it reaches the caller as it is."""
        ...
```

- [ ] **Step 4: Add the adapter method**

Append inside `class DiskFiles(Files)` in `unlit/modules/workflow/adapters/disk_files.py`, after `link_target`. Do
not use `LocalFiles.delete`: it passes `missing_ok=True` and would hide a missing file.

```python
    def remove(self, path: Path) -> None:
        """The file at `path` deleted; `FileNotFoundError` when it is missing, and any other `OSError` as it is."""
        path.unlink()
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/adapters/test_disk_files.py`
Expected: all pass.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`
Expected: all green. (If `xarch check --strict` reports `remove` as a file/method no test reaches, it is reached by
the adapter test above; fix any other report by its `fix:` line.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/ports/files.py unlit/modules/workflow/adapters/disk_files.py tests/modules/workflow/adapters/test_disk_files.py
git commit -m "feat(workflow): Files.remove deletes a file and raises for a missing one"
```

---

### Task 2: `mark_validated` signs the plan for the card text

**Files:**
- Modify: `unlit/modules/workflow/application/services/plan_check_service.py` (imports, `mark_validated`)
- Test: `tests/modules/workflow/application/services/test_plan_check_service.py` (append at the end)
- Modify (test fixture, changed contract): `tests/modules/workflow/application/task_walk.py:37` and `:113`

**Interfaces:**
- Consumes: `card_text_digest(card_details: object) -> str`, `card_text_of(text: str) -> str | None`,
  `is_current(text: str, digest: str) -> bool`, `marker_suffix(text: str, digest: str | None = None) -> str` from
  `unlit.modules.workflow.application.logic.plan_check` (D1, already on the branch).
- Produces: `PlanCheckService.mark_validated(self, plan_path: object, worktree: object | None = None,
  card_details: object | None = None) -> dict[str, object]` answering `{"path": str, "appended": bool}`.

- [ ] **Step 1: Write the failing test**

At the top of `tests/modules/workflow/application/services/test_plan_check_service.py`, change the `plan_check`
import line to:

```python
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_text_digest,
    has_validated_plan,
    is_current,
)
```

Then append at the end of the file (after `test_a_plans_dir_wins_over_the_worktree`, two blank lines before each
top-level statement):

```python
OLD = {"title": "Rows", "description": "old text"}
NEW = {"title": "Rows", "description": "new text"}


def card_text_line(details: dict[str, str]) -> str:
    return f"<!-- task-pipeline: card-text {card_text_digest(details)} -->\n"


def test_mark_validated_writes_the_card_text_line_once():
    checks = service({PLAN: "# plan\n"})

    first = checks.mark_validated(PLAN, card_details=NEW)
    second = checks.mark_validated(PLAN, card_details=NEW)

    text = PLAN.read_text(encoding="utf-8")
    assert (first, second) == ({"path": f"{PLAN}", "appended": True}, {"path": f"{PLAN}", "appended": False})
    assert text == f"# plan\n{VALIDATED_MARKER}\n{card_text_line(NEW)}"
    assert text.count("card-text") == 1
    assert is_current(text, card_text_digest(NEW)) is True
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py -k card_text_line_once`
Expected: FAIL with `TypeError: PlanCheckService.mark_validated() got an unexpected keyword argument 'card_details'`.

- [ ] **Step 3: Implement**

In `unlit/modules/workflow/application/services/plan_check_service.py`, replace the import block from
`unlit.modules.workflow.application.logic.plan_check` with:

```python
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    card_text_digest,
    marker_suffix,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
```

Replace the whole `mark_validated` method with:

```python
    def mark_validated(
        self, plan_path: object, worktree: object | None = None, card_details: object | None = None,
    ) -> dict[str, object]:
        """Append `VALIDATED_MARKER` as the plan's last line unless it already holds it and, when `card_details` is given,
        then the line `<!-- task-pipeline: card-text <card_text_digest(card_details)> -->` unless the plan's last
        card-text line is already that digest: `{"path": <path>, "appended": <whether anything was written>}`; a plan
        needing neither keeps its bytes.

        A blank `plan_path`, or a relative one with a blank `worktree`, raises `ValueError` before anything is read;
        any error reading the plan, `UnicodeDecodeError` included, reaches the caller and nothing is written.
        """
        path = resolved_plan_path(plan_path, worktree)
        digest = None if card_details is None else card_text_digest(card_details)
        suffix = marker_suffix(self._files.read_text(path), digest)
        if suffix == "":
            return {"path": str(path), "appended": False}
        self._files.append_text(path, suffix)
        return {"path": str(path), "appended": True}
```

- [ ] **Step 4: Run the file to see it pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/application/services/test_plan_check_replay.py`
Expected: all pass (existing `mark_validated` tests prove the no-`card_details` bytes are unchanged).

- [ ] **Step 5: See the walk tests fail on the plan hash**

The real walk binds `card_details` (the walk's `CARD`) into `mark_validated` by name, so the signed plan now ends
with the card-text line, and the `Plan-Hash` that `docs_commit` puts in its commit changes. The walk fixture
scripts git with the hash of the old bytes.

Run: `uv run pytest -q -n 4 tests/modules/workflow/application/test_walk_task.py`
Expected: failures such as `test_a_task_walk_runs_every_phase_in_order_and_ends_done` with status `escalated` at
`docs_commit` and `LookupError: no git answer scripted for [... 'commit', ..., 'Plan-Hash: a5827fa6', ...]`
(about 60 walk tests fail this way across `tests/modules/workflow/application/test_walk_*.py`).

- [ ] **Step 6: Hash the plan as `mark_validated` now signs it**

In `tests/modules/workflow/application/task_walk.py`, change the import at line 37

```python
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER
```

to

```python
from unlit.modules.workflow.application.logic.plan_check import card_text_digest, marker_suffix
```

and replace line 113

```python
PLAN_HASH = plan_hash(f"The scripted plan at {PLAN_PATH}.\n{VALIDATED_MARKER}\n".encode("utf-8"))
```

with

```python
SCRIPTED_PLAN = f"The scripted plan at {PLAN_PATH}.\n"
PLAN_HASH = plan_hash((SCRIPTED_PLAN + marker_suffix(SCRIPTED_PLAN, card_text_digest(CARD))).encode("utf-8"))
```

(keep the docstring line under it). `VALIDATED_MARKER` has no other use in that file. This is the changed contract,
not a loosened test: the walk tests still assert the exact hash of the exact signed bytes. Do not touch
`tests/recordings/`, even though some recordings hold `PLAN_HASH`-like values: they are `am` data and are never edited.

Run: `uv run pytest -q -n 4 tests/modules/workflow`
Expected: all pass.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/plan_check_service.py tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/application/task_walk.py
git commit -m "feat(workflow): mark_validated signs a plan for the card's title and description"
```

---

### Task 3: `find_validated_plan(card_details=...)` keeps a current plan and discards the card's other documents

**Files:**
- Modify: `unlit/modules/workflow/application/services/plan_check_service.py` (imports, constant,
  `find_validated_plan`, new private `_current_plan`, `_documents`, `_holds_current`)
- Test: `tests/modules/workflow/application/services/test_plan_check_service.py` (append at the end)
- Test: `tests/modules/workflow/application/services/test_task_declared.py` (one new test)

**Interfaces:**
- Consumes: `Files.remove(path: Path) -> None` (Task 1); `Files.list_names`, `Files.read_text`, `Files.is_file`;
  `card_short_id`, `card_text_digest`, `matches_card(filename: object, card: str) -> bool`,
  `is_current(text: str, digest: str) -> bool`, `WRITTEN_PLANS: Path` from the logic module; `NEW`, `OLD`,
  `card_text_line` defined in the test file by Task 2.
- Produces: `PlanCheckService.find_validated_plan(self, card: object, plans_dir: object | None = None, *,
  repo_dir: object | None = None, worktree: object | None = None, card_details: object | None = None)
  -> dict[str, object]`. With `plans_dir` `None`, `worktree` not blank and `card_details` not `None` (a fresh walk in
  a worktree): `{"found": bool, "path": str, "validated": bool, "discarded": list[str]}` (`discarded` holds
  worktree-relative POSIX paths, plans first then specs, each group in name order). Otherwise exactly today's answer,
  with no `discarded` key. The registry entry and the declaration are not touched.

**Why the existing method (spec §4.3, §4.5):** `Workflow.digest()`
(`unlit/modules/workflow/domain/phases.py:239-253`) hashes each step's `run` as `module.qualname` (`_qual`, line 105).
Registering a method of another name (for example `PlanCheckService.current_plan`) changes `task().digest()` from
`TASK_DIGEST` (`1c951e88…de62`); `test_task_declared.py`, `test_explain_task.py`,
`tests/acceptance/test_workflow_show.py`, `test_workflow_profile.py` and `test_walk_subtask.py` all pin `TASK_DIGEST`,
and every saved checkpoint of the `task` workflow would be refused on resume. So the step keeps running
`PlanCheckService.find_validated_plan`, which gains a keyword-only `card_details`; without it (or without a worktree,
or with `plans_dir`) its answer and effects are exactly today's, so `test_plan_check_replay.py` and every existing
test stay green. The registry (`declared_workflows_service.py:158`) and `test_task_declared.py:218` need no change.

**Path of a kept plan:** the answer is built as `os.path.join(str(<plans folder>), <greatest kept name>)`, the very
string the lookup builds (`os.path.join(directory, name)` with `directory = str(Path(<worktree stripped>) /
WRITTEN_PLANS)`), so for a kept plan the answer equals the lookup's answer after the removals plus `discarded`, and a
folder named like a later plan is never answered as the plan.

- [ ] **Step 1: Write the failing service tests**

Add this import with the other `unlit` imports at the top of
`tests/modules/workflow/application/services/test_plan_check_service.py`, after the `plan_check_service` import
(`domain` sorts after `application`, as ruff's isort wants):

```python
from unlit.modules.workflow.domain.board import Card
```

Append at the end of the file (after the Task 2 test; two blank lines between top-level statements):

```python
SPECS = WORKTREE / "docs" / "superpowers" / "specs"
NAME = "task-rows-a32af745.md"
PLAN_REL = f"docs/superpowers/plans/{NAME}"
SPEC_REL = f"docs/superpowers/specs/{NAME}"


def signed(details: dict[str, str] | None) -> str:
    """A plan signed off for the text of `details`; with `None`, signed before the card-text line existed."""
    return f"# plan\n{VALIDATED_MARKER}\n" + ("" if details is None else card_text_line(details))


def worktree_with(documents: dict[Path, bytes | str], folders: tuple[Path, ...] = ()) -> PlanCheckService:
    return service(documents, folders=(ROOT, *folders))


def fresh_walk(checks: PlanCheckService, card: object = "a32af745") -> dict[str, object]:
    """The plan_check step as a fresh walk in `WORKTREE` calls it, for the card text `NEW`."""
    return checks.find_validated_plan(card, repo_dir=ROOT, worktree=WORKTREE, card_details=NEW)


def test_a_plan_signed_for_another_text_is_discarded_with_its_spec():
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})

    got = fresh_walk(checks)

    assert got == {"found": False, "path": "", "validated": False, "discarded": [PLAN_REL, SPEC_REL]}
    assert held() == {}


def test_a_draft_never_validated_is_discarded():
    checks = worktree_with({WRITTEN / NAME: "# plan\ndraft\n", SPECS / NAME: "# spec\n"})

    got = fresh_walk(checks)

    assert got == {"found": False, "path": "", "validated": False, "discarded": [PLAN_REL, SPEC_REL]}
    assert held() == {}


def test_a_plan_signed_for_this_text_is_kept_and_skips_to_docs_commit():
    checks = worktree_with({WRITTEN / NAME: signed(NEW), SPECS / NAME: "# spec\n"})
    before = held()

    got = fresh_walk(checks)

    assert got == {"found": True, "path": f"{WRITTEN}/{NAME}", "validated": True, "discarded": []}
    assert got == {**checks.find_validated_plan("a32af745", repo_dir=ROOT, worktree=WORKTREE), "discarded": []}
    assert has_validated_plan(got) is True
    assert held() == before


def test_a_plan_signed_before_the_digest_is_kept():
    checks = worktree_with({WRITTEN / NAME: signed(None), SPECS / NAME: "# spec\n"})
    before = held()

    got = fresh_walk(checks)

    assert (has_validated_plan(got), got["discarded"], held()) == (True, [], before)


def test_only_this_cards_documents_are_removed():
    others = {
        WRITTEN / "task-rows-deadbeef.md": signed(OLD),
        SPECS / "task-rows-deadbeef.md": "# other spec\n",
        WRITTEN / "notes.md": "# notes\n",
        WORKTREE / "docs" / NAME: "# outside the folders\n",
        PLANS / NAME: signed(OLD),
    }
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n", **others})
    kept = {path: body for path, body in held().items() if path not in (WRITTEN / NAME, SPECS / NAME)}

    got = fresh_walk(checks)

    assert (got["discarded"], held()) == ([PLAN_REL, SPEC_REL], kept)


@pytest.mark.parametrize("given", [
    pytest.param({"worktree": None, "card_details": NEW}, id="no_worktree"),
    pytest.param({"worktree": "   ", "card_details": NEW}, id="blank_worktree"),
    pytest.param({"worktree": WORKTREE}, id="no_card_details"),
    pytest.param({"worktree": WORKTREE, "card_details": NEW, "plans_dir": WRITTEN}, id="plans_dir_given"),
])
def test_without_a_worktree_nothing_is_removed(given):
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n", PLANS / NAME: signed(OLD)})
    before = held()
    plain = {key: value for key, value in given.items() if key != "card_details"}

    got = checks.find_validated_plan("a32af745", repo_dir=ROOT, **given)

    assert got == checks.find_validated_plan("a32af745", repo_dir=ROOT, **plain)
    assert ("discarded" in got, held()) == (False, before)


def test_a_stale_plan_beside_a_current_plan_is_discarded_and_the_current_one_found():
    current, stale = "a-rows-a32af745.md", "z-rows-a32af745.md"
    checks = worktree_with({
        WRITTEN / current: signed(NEW), SPECS / current: "# spec a\n",
        WRITTEN / stale: signed(OLD), SPECS / stale: "# spec z\n",
    })

    got = fresh_walk(checks)

    assert got == {
        "found": True, "path": f"{WRITTEN}/{current}", "validated": True,
        "discarded": [f"docs/superpowers/plans/{stale}", f"docs/superpowers/specs/{stale}"],
    }
    assert sorted(held()) == [WRITTEN / current, SPECS / current]


def test_an_unreadable_plan_is_discarded():
    checks = worktree_with({WRITTEN / NAME: b"\xff\xfe not utf-8\n" + VALIDATED_MARKER.encode()})

    got = fresh_walk(checks)

    assert (got, held()) == ({"found": False, "path": "", "validated": False, "discarded": [PLAN_REL]}, {})


def test_a_worktree_with_no_documents_folders_answers_not_found():
    checks = worktree_with({}, folders=(WORKTREE,))

    assert fresh_walk(checks) == {"found": False, "path": "", "validated": False, "discarded": []}


def test_a_folder_named_like_a_plan_is_left_alone():
    folder = WRITTEN / "x-a32af745.md"
    checks = worktree_with({WRITTEN / NAME: signed(NEW)}, folders=(folder,))

    got = fresh_walk(checks)

    assert got == {"found": True, "path": f"{WRITTEN}/{NAME}", "validated": True, "discarded": []}
    assert (folder.is_dir(), sorted(held())) == (True, [WRITTEN / NAME])


def test_a_bad_card_id_raises_before_anything_is_removed():
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})
    before = held()

    with pytest.raises(ValueError, match="not a card id") as raised:
        fresh_walk(checks, "A32AF745")

    assert (str(raised.value), held()) == ("not a card id: 'A32AF745'", before)


def test_the_step_is_bound_by_name_with_the_card_details_the_walk_holds():
    facts = SimpleNamespace(card_id="a32af745", branch="b", base_branch="main", worktree_path=str(WORKTREE))
    card = Card(id=CARD_UUID, title="Rows", status="todo", description="new text")
    table = subtask_context(facts, ROOT, card=card)
    checks = worktree_with({WRITTEN / NAME: signed(OLD), SPECS / NAME: "# spec\n"})

    kwargs = bind_arguments(checks.find_validated_plan, table, None, phase="plan_check", function="find_validated_plan")

    assert (kwargs["card_details"], kwargs["worktree"]) == (card, str(WORKTREE))
    assert checks.find_validated_plan(**kwargs)["discarded"] == [PLAN_REL, SPEC_REL]
    assert held() == {}
```

Notes for the engineer:
- `held()` (already in the file) maps every regular file under `ROOT` to its bytes; the wired program writes no file
  of its own there, so `held() == {}` means every document is gone (folders may remain).
- `service(files, folders)` builds the wired program's real `DiskFiles` over the sandbox, with `files` written and
  `folders` made; `WORKTREE`, `WRITTEN`, `PLANS`, `ROOT`, `CARD_UUID` are defined earlier in the file.
- `Card(...)` with `description="new text"` digests the same as `NEW`: `card_text_digest` reads attributes or keys.
- The existing `test_the_step_is_bound_by_name_with_the_worktree_the_walk_holds` binds a table whose `card_details`
  is `None`, so it keeps today's lookup and stays green.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py`
Expected: the new tests FAIL with `TypeError: PlanCheckService.find_validated_plan() got an unexpected keyword
argument 'card_details'` (the `no_card_details` case and `test_a_worktree_…` may fail with a missing `discarded`
key instead); every older test passes.

- [ ] **Step 3: Implement**

In `unlit/modules/workflow/application/services/plan_check_service.py`, replace the logic import block with:

```python
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    WRITTEN_PLANS,
    card_short_id,
    card_text_digest,
    is_current,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
```

Add after the imports, before `class PlanCheckService`:

```python
_WRITTEN_SPECS = Path("docs") / "superpowers" / "specs"
```

Replace the whole `find_validated_plan` method with this (the lookup body after the new branch is today's, unchanged):

```python
    def find_validated_plan(
        self, card: object, plans_dir: object | None = None, *, repo_dir: object | None = None,
        worktree: object | None = None, card_details: object | None = None,
    ) -> dict[str, object]:
        """The card's newest plan and whether it holds `VALIDATED_MARKER`; on a fresh walk, the card's stale documents
        removed first.

        A bad card id, or no folder to look in, raises `ValueError` before any folder is listed or any file removed.

        With `plans_dir` not given, `worktree` not blank and `card_details` given, each regular file of
        `docs/superpowers/plans` of `worktree` that `matches_card` holds for is kept when `is_current` holds for its
        text and `card_text_digest(card_details)`, and deleted otherwise (an unreadable plan included); each such file
        of `docs/superpowers/specs` is deleted unless a kept plan has its name. A folder that cannot be listed holds
        nothing; an `OSError` deleting reaches the caller. The answer carries `discarded`, the deleted files relative to
        `worktree` as POSIX text, plans then specs, each in name order: with no kept plan `{"found": False, "path": "",
        "validated": False, "discarded": ...}`, else `{"found": True, "path": <the greatest kept plan>, "validated":
        True, "discarded": ...}`.

        Otherwise nothing is removed and there is no `discarded` key. The plans are looked for in `plans_dir` when
        given, else in `docs/superpowers/plans` of `worktree` when that is given and not blank, else in `.claude/plans`
        of `repo_dir`. A folder that cannot be listed, or holds no plan of the card, gives `{"found": False, "path": "",
        "validated": False}`. A plan that cannot be read gives `found` true, `validated` false and an `error` naming the
        path and why; otherwise `{"found": True, "path": <path>, "validated": <marker held>}`, with no `error` key.
        """
        short = card_short_id(card)
        root = "" if worktree is None else str(worktree).strip()
        if plans_dir is None and root != "" and card_details is not None:
            return self._current_plan(short, card_text_digest(card_details), Path(root))
        directory = plans_directory(plans_dir, repo_dir, worktree)
        try:
            names = self._files.list_names(Path(directory))
        except OSError:
            return {"found": False, "path": "", "validated": False}
        name = pick_plan(names, short)
        if name is None:
            return {"found": False, "path": "", "validated": False}
        path = os.path.join(directory, name)
        try:
            text = self._files.read_text(Path(path))
        except (OSError, UnicodeDecodeError) as error:
            return {"found": True, "path": path, "validated": False, "error": f"could not read {path}: {error}"}
        return {"found": True, "path": path, "validated": VALIDATED_MARKER in text}

    def _current_plan(self, short: str, digest: str, root: Path) -> dict[str, object]:
        plans, specs = root / WRITTEN_PLANS, root / _WRITTEN_SPECS
        kept: list[str] = []
        discarded: list[str] = []
        for name in self._documents(plans, short):
            if self._holds_current(plans / name, digest):
                kept.append(name)
                continue
            self._files.remove(plans / name)
            discarded.append((WRITTEN_PLANS / name).as_posix())
        for name in self._documents(specs, short):
            if name in kept:
                continue
            self._files.remove(specs / name)
            discarded.append((_WRITTEN_SPECS / name).as_posix())
        if not kept:
            return {"found": False, "path": "", "validated": False, "discarded": discarded}
        return {"found": True, "path": os.path.join(str(plans), kept[-1]), "validated": True, "discarded": discarded}

    def _documents(self, folder: Path, short: str) -> list[str]:
        try:
            names = self._files.list_names(folder)
        except OSError:
            return []
        return sorted(name for name in names if matches_card(name, short) and self._files.is_file(folder / name))

    def _holds_current(self, path: Path, digest: str) -> bool:
        try:
            return is_current(self._files.read_text(path), digest)
        except (OSError, UnicodeDecodeError):
            return False
```

- [ ] **Step 4: Run the service tests to see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/application/services/test_plan_check_replay.py`
Expected: all pass (the replay test proves the lookup without `card_details` is today's).

- [ ] **Step 5: Pin the step's name and the task digest**

In `tests/modules/workflow/application/services/test_task_declared.py`, add after
`test_task_without_a_cap_is_the_fourteen_phases_with_the_digest_it_had` (two blank lines around it):

```python
def test_the_task_digest_did_not_change():
    parts = built()
    workflow = parts.service.task()
    assert workflow.digest() == TASK_DIGEST
    assert workflow.phase("plan_check").run == parts.plan_check.find_validated_plan
    assert "card_details" in inspect.signature(workflow.phase("plan_check").run).parameters
```

(`inspect` is already imported at the top of that file.) This test is a guard of the contract checkpoints depend on:
it passes once Step 3 is in, and fails if anyone later registers a differently named method for the step.

- [ ] **Step 6: Run the card's command**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/adapters/test_disk_files.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_plan_check_replay.py tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/test_explain_task.py`
Expected: all pass; in particular every `TASK_DIGEST` assertion is unchanged and green.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest -q -n 4 && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/application/services/plan_check_service.py tests/modules/workflow/application/services/test_plan_check_service.py tests/modules/workflow/application/services/test_task_declared.py
git commit -m "feat(workflow): plan_check discards the card's stale plans and specs on a fresh walk"
```

---

## Self-review against the spec

| Spec | Task |
|---|---|
| §4.1 `Files.remove`, port contract, `Path.unlink()` without `missing_ok` | Task 1 |
| §4.2 `mark_validated(card_details)`; unchanged without; idempotent; bound by name | Task 2 (existing tests carry the unchanged path; the walk fixture's `PLAN_HASH` follows the new signed bytes) |
| §4.3 A.1 unlistable folder holds nothing | Task 3 `_documents`, `test_a_worktree_with_no_documents_folders_answers_not_found` |
| §4.3 A.2 keep current, remove stale/draft/unreadable | Task 3: signed-for-another-text, draft, unreadable, stale-beside-current |
| §4.3 A.3 specs removed unless a kept plan shares the name | Task 3: tests 1, 3, stale-beside-current |
| §4.3 A.4 `OSError` from `remove` reaches the caller | Task 3 (`remove` is not wrapped) |
| §4.3 A.5 `discarded` order and relative POSIX | Task 3 tests assert exact lists |
| §4.3 A.6 answers, `has_validated_plan` true for a kept plan | Task 3 tests 3, 4 |
| §4.3 B fallback, no `discarded`, nothing removed | Task 3 `test_without_a_worktree_nothing_is_removed` (plus `plans_dir_given`) |
| Bad card id before any removal | Task 3 `test_a_bad_card_id_raises_before_anything_is_removed` |
| Only the card's documents | Task 3 `test_only_this_cards_documents_are_removed`, folder test |
| §4.4 `find_validated_plan` unchanged without `card_details` | Task 3; replay and every existing test stay green; the docstring states case A |
| §4.5 registration unchanged, `TASK_DIGEST` | Task 3 Step 5 `test_the_task_digest_did_not_change` |
| §5 tests table and review-focus tests | all named tests are in Tasks 1–3 |
| §5 Carry: `PLAN_HASH`; line 218 and `test_declared_workflows_service.py:260` unchanged | Task 2 Step 6; Task 3 Step 6 runs both files |

Size: about 75 lines of production code and about 190 lines of tests across 7 files.
<!-- task-pipeline: validated -->
