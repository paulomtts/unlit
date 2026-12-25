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
