# D3: `docs_commit` commits the deletions — design spec

Card `e680060a` (plan task D3, Milestone 1, Story D "stale plan and spec files"). Blocked by D2, which is in place:
`PlanCheckService.find_validated_plan` on a fresh walk deletes the card's stale plans and specs from the working tree
and answers `discarded: [worktree-relative POSIX paths]` (`unlit/modules/workflow/application/services/plan_check_service.py:27-87`).

## 1. Inherited constraints

Read with `git show docs/live-board-spec:<path>`; they are not in the working tree.

- **Parent design, `docs/superpowers/specs/2026-12-26-live-board-design.md` §4 lines 83-87 (Order):** `plan_check`
  deletes in the working tree only; `spec` and `plan` write the new files; `docs_commit` *first* retires the stale
  branch (commits that all carry another `Plan-Hash` are kept under `refs/unlit/stale/` and the branch is reset),
  *then* stages the new documents **and the deletions of the discarded paths** in its one commit. A test on real git
  proves the tree is clean at `review`. "The step keeps its name, so the `task` digest and saved checkpoints of
  unchanged cards stay valid" (line 87).
- **Parent design §4 lines 79-81:** what `plan_check` discards (plans not current for the card text, and every spec of
  the card's short id with no kept plan of its name).
- **Parent design §7 lines 112-115:** no release, tag, version bump or reinstall.
- **Parent plan, `docs/superpowers/plans/2026-12-26-live-board.md` "Global constraints" lines 19-37:** gates green after
  the task (`uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`); at most about 300 lines and
  about ten files; `uv run xarch where <path>` before creating a file; never loosen the profile, a guard, a gate or an
  existing test, no existing test deleted or weakened; no `#` comments in `unlit/` or `tests/`; docstrings state the
  contract only; tests run real code wired by `bootstrap/`, only edges faked; temporary files only through `tmp_path`
  or `tempfile`; `tests/recordings/` never edited.
- **Parent plan Task D3, lines 205-218:** the files, the order, the five test names, and "`test_docs_commit_replay.py`
  stays green: with no `discarded` nothing changes".
- **Card:** out of scope are checkpoints (D4) and any change to `retire_stale_branch` itself.

## 2. Behavior

### 2.1 `DocsCommitService.commit_documents` takes `discarded`

`commit_documents(card_details, spec_path, plan_path, worktree, base_branch, discarded=None)` — a new optional keyword
parameter, default `None`. `commit_plan` and `commit_spec` do not change (no bundled workflow calls them with a
`plan_check` before them; see §4).

**Accepted values.** `None` or an empty list or tuple means "no discarded paths". Otherwise a list or tuple whose every
item is a worktree-relative path (`str` or `Path`, non-blank, not absolute: the rule of `required_relative_path`, with
field name `discarded`).

**Refusals.** `discarded` that is not `None`, a list or a tuple, or an item that breaks the path rule, is a
`ValueError` whose text starts `docs_commit.commit_documents` and names `discarded` and the bad value. It is raised in
the existing argument-validation stage: before any git command runs and before any file is read, after the existing
checks of `worktree`, the document paths, `card_details` and `base_branch` (so every existing refusal keeps its
message and its order).

**The deletion candidates.** The discarded items, stripped, in their given order, with duplicates and any path equal to
`spec_path` or `plan_path` (after stripping) left out. A discarded path that is also a new document is committed as
that document (its new bytes), never as a deletion. This is the common case: the spec phase writes the new spec to the
same `docs/superpowers/specs/<stem>.md` that `plan_check` just deleted.

**Order inside the step** (everything not named here stays as it is today,
`unlit/modules/workflow/application/services/docs_commit_service.py:94-134`):

1. Validation, hashing and the ignored check, as today.
2. `retire_stale_branch(root, base, digest, (*paths, *candidates))`, `paths` being the documents. The candidates are
   passed in the `documents` tuple so that their deletions (the ` D` lines `plan_check` left) do not count as a dirty
   tree and so stop the branch from being retired. This is a call-site change only: `retire_stale_branch` is not
   edited. Its existing contract already covers a missing document (its `hash-object` exits 128 and the path is not
   saved or restored, `docs_backfill_service.py:71-81`).
3. `backfill`, as today.
4. When git ignores both documents, the step returns as today (`documents_committed: False`); no candidate is looked at
   and no git command is added.
5. Each candidate is checked against the index, in order (a read-only git command; `git ls-files -- <path>` is the
   expected one, a non-empty answer meaning tracked). A candidate git does not track is skipped: that is a path the
   reset of step 2 already removed, or one that was never committed. The tracked candidates are the **deletions**.
6. The deletions join the documents in the `git add -- …`, the `git diff --cached --name-only -- …` and the
   `git commit … -- …` pathspecs, documents first then deletions in candidate order. `git add -- <tracked path missing
   from the working tree>` stages its deletion (git ≥ 2.0). The step still makes exactly one commit, under the same
   subject and the same `Plan-Hash: <digest>` trailer.
7. If nothing is staged over that pathspec, the existing "already committed under this hash / `UntaggedDocumentsError`"
   rule applies unchanged.

**Return value.** Unchanged keys and meaning (`plan_hash`, `backfilled`, `documents_committed`, `preserved_ref` only
when a branch was retired). No new key.

**With no candidates** (`discarded` absent, `None`, empty, or every item a document path) the step issues exactly the
git commands it issues today, argv for argv, and returns exactly what it returns today. No index check is run.

**Forbidden verbs.** The step must keep passing `test_the_step_runs_no_forbidden_git_verb`
(`tests/modules/workflow/application/services/test_docs_commit_service.py:381`): no `rm`, no `-A`/`--all`, no
`restore`, no `add .` or globs. Staging the deletion through `git add -- <path>` satisfies it. The test and its
`FORBIDDEN` set are not changed.

**Docstring.** The `commit_documents` docstring states the `discarded` contract (accepted values, its refusal, that
tracked discarded paths are deleted in the one documents commit, that untracked ones are skipped, and that a discarded
document path is committed as the document).

### 2.2 The workflow binds `discarded` from the `plan_check` result

Steps bind arguments by parameter name from the walk table (`unlit/modules/workflow/application/logic/binding.py:13`);
the result of the `plan_check` phase sits in that table under the key `plan_check`
(`unlit/modules/workflow/application/logic/bundled_workflows.py:31`), and the `docs_commit` phase
(`bundled_workflows.py:67`) declares no `args`.

`DeclaredWorkflowsService` gains one public method bound as the registry's `commit_documents` step
(`declared_workflows_service.py:160`), recommended name `commit_task_documents`, with the signature
`(card_details, spec_path, plan_path, worktree, base_branch, plan_check=None)`. It calls
`DocsCommitService.commit_documents` with the same five values and `discarded` = `plan_check["discarded"]` when
`plan_check` is a mapping that holds the key `discarded`, else `None`; it returns that call's answer and lets its
errors through unchanged.

So: a `plan_check` that was not run (absent from the table), a non-mapping value, or a mapping without `discarded`
(the answer of a walk that was not fresh, `plan_check_service.py:45`) gives no deletions; a malformed `discarded`
inside a mapping reaches `DocsCommitService` and is refused there.

- The registry word stays `commit_documents`, the phase name stays `docs_commit`, and `TASK_DIGEST` /
  `INTEGRATE_DIGEST` stay as they are (`test_task_declared.py:187`, `:214` stay green unchanged).
- `STEP_FALLBACKS` (`flow_rules.py:35`) is untouched: the fallbacks `commit_plan` / `commit_spec` keep their bindings.
- `commit_plan` and `commit_spec` registry entries are untouched.

## 3. Tests

Step runs, per the card's STEP LIMIT RULE:
`uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/services/test_task_declared.py tests/git/modules/workflow/application/services/test_stale_documents.py`

### 3.1 Integration tier, `tests/modules/workflow/application/services/test_docs_commit_service.py`

Tier: integration over the wired program's real files and scratch with `FakeGitPort` (git outside `tests/git` is an
edge), the tier the existing file already is; these tests pin the exact git argv the step issues, which only the
scripted fake can observe. Use the existing helpers of `docs_commit_answers.py` (`add`, `staged`, `commit`,
`retire_probes`, `drafted_calls`, …); extend a helper with an optional trailing parameter only if it keeps every
existing caller's argv byte-identical. Every new argv (the index check, the `status` with an extra `:(exclude)`, a
`hash-object` that exits 128) is scripted in the new tests only. The old stale spec in these tests is a path under
`docs/superpowers/specs/` of another file name than `SPEC`, for example `docs/superpowers/specs/old-<short>.md`.

1. **`test_discarded_tracked_documents_are_deleted_in_the_documents_commit`** — a branch that is not retired (as in
   the `DRAFTED` scenario) and `discarded=[OLD_SPEC]`, where the index check answers `OLD_SPEC`. Then: the retire
   status probe carries `:(exclude)OLD_SPEC`; the add, the staged diff and the commit pathspecs are
   `SPEC, PLAN, OLD_SPEC`; the result is what the `DRAFTED` row returns; the full call list is asserted.
2. **`test_a_discarded_path_the_reset_removed_is_skipped`** — a branch that is retired (the scenario of the existing
   retire rows: all commits stamped with another hash, reset to `main`), `discarded=[OLD_SPEC]`; `hash-object` of
   `OLD_SPEC` exits 128 (missing file), the index check after the reset answers empty. Then: `preserved_ref` is
   returned, the add/diff/commit pathspecs hold only `SPEC, PLAN`, and the full call list is asserted.
3. **`test_without_discarded_paths_the_commit_is_as_before`** — parametrized with ids `omitted`, `none`, `empty list`,
   `only document paths` (`discarded=[SPEC, PLAN]`). Then: the same result and the same call list, argv for argv, as
   the `DRAFTED` scenario without `discarded`; no index-check argv appears.
4. **Rows added to the existing table `test_a_bad_argument_raises_value_error_before_any_git_runs`** (line 269),
   with ids `discarded not a list`, `discarded item not a path`, `discarded item blank`, `discarded item absolute`:
   each a `ValueError` starting `docs_commit.commit_documents` naming `discarded`, with no git call and no file read.
   Adding rows is not loosening: every existing row stays as it is.

`test_the_step_runs_no_forbidden_git_verb` and every existing test in the file stay unchanged and green.

### 3.2 Integration tier, `tests/modules/workflow/application/services/test_docs_commit_replay.py`

Unchanged; must stay green. It is the proof that "with no `discarded` nothing changes" for the recorded cases.

### 3.3 Integration tier, `tests/modules/workflow/application/services/test_task_declared.py` (CARRY RULE)

`test_docs_commit_sits_between_the_marker_and_the_coder` (line 231) asserts
`phase.run == parts.docs_commit.commit_documents`; that contract changes (the phase now runs the binding method), so
the assertion is updated to `phase.run == parts.service.commit_task_documents` (or the chosen name), every other
assertion of that test kept. This is the one existing test this card changes. Added beside it, same tier (wired
program, real `DeclaredWorkflowsService` and `DocsCommitService`):

5. **`test_docs_commit_takes_discarded_from_the_plan_check_result`** — the `docs_commit` phase's `run` declares a
   `plan_check` parameter with a default; called with valid documents arguments and
   `plan_check={"found": False, "path": "", "validated": False, "discarded": 5}` it raises the `ValueError` of
   §2.1 naming `discarded` before any git call. This proves the binding hands `discarded` through without scripting
   git. (If the wired documents arguments cannot be satisfied cheaply here, the planner may instead assert the
   binding with a `plan_check` mapping whose `discarded` holds an absolute path; the point is a refusal that can only
   come from `DocsCommitService` receiving the value.)

`test_declared_workflows_service.py:262` (`steps["commit_documents"].run == task.phase("docs_commit").run`) stays green
unchanged, because both sides are the same bound method.

### 3.4 Git tier, `tests/git/modules/workflow/application/services/test_stale_documents.py` (new)

`uv run xarch where` places it here: git tier, real `git` only in a repository the test builds in `tmp_path`, no
fakes imported, test code imported from `tests/git/` only. Create the missing package folders
`tests/git/modules/workflow/application/` and `.../services/` with `__init__.py` files, as the sibling `adapters/`
has. Reuse `tests/git/modules/workflow/adapters/repos.py` (`git`, `commit`, `init_repo`, `identify`, `GIT`).

The services are built for real: `PlanCheckService(DiskFiles(...))` and `DocsCommitService(GitCli(), DiskFiles(...),
DocsBackfillService(GitCli(), TempScratch(<tmp_path folder>), clock))`, `clock` a small class defined in the test file
whose `now()` returns a fixed aware UTC datetime (the clock is an edge; a local stand-in is not an imported fake). Each
test: a repository on `main`, a worktree on a task branch, then `find_validated_plan(card, worktree=<wt>,
card_details=<card text>)`, then the new spec and plan written as the spec and plan phases would, then
`commit_documents(..., discarded=<the answer's discarded>)`.

6. **`test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review`** — the task branch has one
   earlier-attempt commit holding a plan `docs/superpowers/plans/<stem>.md` signed for another card text and a spec
   `docs/superpowers/specs/old-<short>.md`, with a `Plan-Hash: <another hash>` trailer. Then `discarded` holds both;
   after `docs_commit`: `git status --porcelain` is empty; a ref under `refs/unlit/stale/` (the returned
   `preserved_ref`) points at the earlier tip; `HEAD` is one commit on `main` whose tree holds the new plan and new
   spec and not `old-<short>.md`.
7. **`test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit`** — the task branch has one commit holding
   `docs/superpowers/specs/old-<short>.md` and a work file, with **no** `Plan-Hash` trailer, so the branch is not
   retired. Then after `docs_commit`: no `preserved_ref` in the answer and no ref under `refs/unlit/stale/`;
   `git status --porcelain` is empty; the `HEAD` commit's tree holds the new spec and plan and not
   `old-<short>.md`, and that commit carries `Plan-Hash: <the returned plan_hash>`.

## 4. Out of scope

- **D4:** a checkpoint saved for another card text (`continuable_checkpoint`, `lane_service`).
- **`retire_stale_branch`** and `backfill` themselves (`docs_backfill_service.py`): not edited; only the `documents`
  tuple at the call site grows.
- **`commit_plan` / `commit_spec`** (and the `STEP_FALLBACKS` that route to them): they take no `discarded`. A walk that
  falls back to them after a stale discard is not handled by this card.
- **The ignored-documents case:** when git ignores both documents, discarded paths are not staged (behavior as today).
- **`plan_check` itself** (D2) and `Files.remove`.
- **Docs:** `docs/project/engine-deviations.md` ("A plan or checkpoint of another card text is not reused"), the
  engine test map rows and `README.md` belong to task F1 (parent plan lines 268-277).
- Release, tag, version bump, reinstall, push.

## 5. Size

About 220 lines: `docs_commit_service.py` ~35, `declared_workflows_service.py` ~20, `test_docs_commit_service.py`
~90, `test_task_declared.py` ~15, `test_stale_documents.py` ~80, two empty `__init__.py`. Six code/test files plus the
two `__init__.py`, inside the ten-file and 300-line limits.
