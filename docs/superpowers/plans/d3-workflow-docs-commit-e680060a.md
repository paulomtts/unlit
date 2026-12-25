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


---

# D3: `docs_commit` commits the deletions — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** The `docs_commit` step stages the deletions of the stale documents `plan_check` removed, in its one documents
commit, so the task worktree is clean when `review` runs.

**Architecture:** A pure rule `discarded_paths(plan_check)` in `logic/docs_commit.py` reads and checks the
`discarded` list of the `plan_check` answer. `DocsCommitService.commit_documents` takes that answer as a new optional
parameter `plan_check` (the walk binds step arguments by parameter name, and the `plan_check` answer sits in the walk
table under `plan_check`), passes the candidates to `retire_stale_branch` so their deletions do not read as a dirty
tree, asks `git ls-files` which candidates git still tracks, and adds those to the `add`, `diff --cached` and `commit`
pathspecs.

**Tech Stack:** Python 3, pytest (+ xdist), `FakeGitPort` for exact argv, the real `git` (through
`fake_edges(real_git=True)`) in the sandbox for the end-to-end proof.

**Spec:** `docs/superpowers/specs/d3-workflow-docs-commit-e680060a.md` (prepended above).

## Deviations from the spec, and why

Read these first; each is forced by the code as it is, and each keeps a constraint the spec states as binding.

1. **`commit_documents` takes `plan_check`, not `discarded`; no `DeclaredWorkflowsService.commit_task_documents`.**
   The spec (§2.2) binds the `docs_commit` phase to a new method on `DeclaredWorkflowsService` and also requires
   `TASK_DIGEST` / `INTEGRATE_DIGEST` to stay unchanged (§2.2 bullet 1; parent design line 87, "the `task` digest and
   saved checkpoints of unchanged cards stay valid"). Both cannot hold: `Workflow.digest()` hashes each step's
   `_qual(p.run)`, which is `module.qualname` (`unlit/modules/workflow/domain/phases.py:105-107`, `:242`). A bound
   method `DeclaredWorkflowsService.commit_task_documents` has another qualname than
   `DocsCommitService.commit_documents`, so the digest would change, `TASK_DIGEST` in six test files would break, and
   every saved checkpoint would be refused on resume. The plan keeps the digest: the phase still runs
   `DocsCommitService.commit_documents`, and that method takes the `plan_check` answer itself. The binding rule of
   §2.2 is kept word for word (`discarded` comes from `plan_check["discarded"]` when `plan_check` is a mapping holding
   that key; anything else gives no deletions; a malformed `discarded` inside a mapping is refused naming `discarded`).
   As a result `test_task_declared.py:236` (`phase.run == parts.docs_commit.commit_documents`) stays **unchanged** and
   no existing test changes at all. The §2.1 refusal texts, order and candidate rules are kept; only the parameter that
   carries the list is the whole answer instead of the bare list.
2. **The real-git tests live in the integration tier, not in `tests/git/`.** The git tier may import only
   `parts.adapters` and `parts.domain` (`architecture/unlit/unlit.yaml:291`), so it cannot build `PlanCheckService` or
   `DocsCommitService`; `xarch check --strict` would fail. The integration tier may touch "real `git` only in a
   repository in the sandbox" (`unlit.yaml:257`), and `fake_edges(real_git=True)` puts the production git adapter in a
   wired program (precedent: `tests/modules/workflow/application/services/test_worktree_service.py:310-334`). So
   tests 6 and 7 go to `tests/modules/workflow/application/services/test_stale_documents.py` (`uv run xarch where`
   confirms: integration tier, may import `tests/fakes/` and `tests/modules/workflow/`). No `tests/git/.../__init__.py`
   files are created.
3. **Test 1 uses a branch the retirement reads to the end and keeps.** The `DRAFTED` branch the spec names stops the
   retirement at its unstamped tip, before the `status` probe, so it could not show `:(exclude)OLD_SPEC`. Test 1 uses
   a branch whose one commit carries another hash and whose tree is dirty (` M work.txt`): the retirement runs the
   status probe and keeps the branch. Test 3 uses the existing `RETIRING` scenario (the status probe, the saves, the
   reset and the restores), which pins more argv than `DRAFTED` would.
4. **The rule is a pure function with unit rows.** `discarded_paths` sits in `logic/docs_commit.py` beside
   `required_relative_path`, with rows in the existing tables of `tests/modules/workflow/application/logic/test_docs_commit.py`.

## Global Constraints

- Gates, green after every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Step runs (card STEP LIMIT RULE): `uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_stale_documents.py tests/modules/workflow/application/logic/test_docs_commit.py`
- At most about 300 lines of code and tests and about ten files (`uv.lock` and plans not counted).
- Run `uv run xarch where <path>` before creating a file; fix what `xarch check` reports by its `fix:` line.
- Never loosen the profile, a guard, a gate or an existing test; no existing test deleted or weakened.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- Tests run real code wired by `bootstrap/`; only edges (git, clock) are faked. No wall-clock wait.
- Temporary files only through `tmp_path` or `tempfile` (the sandbox is under `tempfile`). `tests/recordings/` is never
  edited.
- `test_docs_commit_replay.py` stays green unchanged; `test_the_step_runs_no_forbidden_git_verb` and its `FORBIDDEN`
  set are unchanged.
- `retire_stale_branch`, `backfill`, `commit_plan`, `commit_spec`, `STEP_FALLBACKS`, the registry words and the phase
  names are not edited. `TASK_DIGEST` and `INTEGRATE_DIGEST` stay as they are.
- No release, tag, version bump, reinstall or push.

## Review Focus

1. **A discarded path given padded, as a `Path`, in a tuple, or twice** — it must reach git stripped, once, in the
   order given. Pinned by the parametrized ids of `test_discarded_tracked_documents_are_deleted_in_the_documents_commit`
   (Task 2) and the unit rows of `discarded_paths` (Task 1).
2. **A discarded path equal to a document, even padded or as a `Path`** (the common case: the spec phase rewrites the
   spec `plan_check` just deleted) — committed as the document, never a second time and never as a deletion. Pinned
   by ids `beside the documents` (Task 2 test 1) and `only document paths` / `padded document paths` (Task 2 test 3).
3. **A `plan_check` value that is not a fresh-walk answer** (no `discarded` key, `discarded: None`, a non-mapping
   such as a decoded leftover) — no deletions and exactly today's argv. Pinned by ids `not a mapping`,
   `no discarded key`, `discarded none` of `test_without_discarded_paths_the_commit_is_as_before` (Task 2).
4. **Both documents git-ignored while `plan_check` discarded something** — nothing about the candidates is asked of
   git; the step returns `documents_committed: False` as today. Pinned by
   `test_ignored_documents_leave_the_discarded_paths_alone` (Task 2).
5. **The index check failing** (a broken repository, a lock) — its `GitError` reaches the caller before anything is
   added or committed. Pinned by `test_an_index_check_that_fails_propagates_before_any_add` (Task 2).

## File Structure

- Modify `unlit/modules/workflow/application/logic/docs_commit.py` — new pure rule `discarded_paths`.
- Modify `tests/modules/workflow/application/logic/test_docs_commit.py` — its unit rows.
- Modify `unlit/modules/workflow/application/services/docs_commit_service.py` — `commit_documents(..., plan_check=None)`
  and the staging of deletions.
- Modify `tests/modules/workflow/application/services/test_docs_commit_service.py` — the argv-level tests.
- Modify `tests/modules/workflow/application/services/test_task_declared.py` — the binding test beside
  `test_docs_commit_sits_between_the_marker_and_the_coder` (that test unchanged).
- Create `tests/modules/workflow/application/services/test_stale_documents.py` — the real-git proof.

Six files, about 270 lines.

---

### Task 1: `discarded_paths` reads the `discarded` list of a `plan_check` answer

**Files:**
- Modify: `unlit/modules/workflow/application/logic/docs_commit.py` (imports at line 1-4; new function after
  `required_relative_path`, which ends at line 73)
- Test: `tests/modules/workflow/application/logic/test_docs_commit.py` (import block lines 8-29; refusal table ending
  line 126; kept table starting line 134)

**Interfaces:**
- Consumes: `required_relative_path(value, field, *, step="commit_documents") -> str` (same file, line 60).
- Produces: `discarded_paths(plan_check: object, *, step: str = "commit_documents") -> tuple[str, ...]` — used by
  Task 2.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/logic/test_docs_commit.py`, add `discarded_paths,` to the import list from
`unlit.modules.workflow.application.logic.docs_commit`, keeping it sorted (after `branch_carries,`):

```python
from unlit.modules.workflow.application.logic.docs_commit import (
    BACKFILL_REFLOG,
    STALE_REF_PREFIX,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    discarded_paths,
    excluded_range,
```

Add these rows at the end of the table of `test_a_bad_argument_is_refused` (just before the `])` that closes it, after
the row `id="a none base"`):

```python
    pytest.param(lambda: discarded_paths({"discarded": "docs/a.md"}),
                 f"{P} needs a list of worktree-relative paths for discarded, got 'docs/a.md'", id="a discarded that is not a list"),
    pytest.param(lambda: discarded_paths({"discarded": ["docs/a.md", 7]}), f"{P} needs a path string for discarded, got 7",
                 id="a discarded item that is not a path"),
    pytest.param(lambda: discarded_paths({"discarded": ["/etc/passwd"]}, step="commit_spec"),
                 "docs_commit.commit_spec needs a worktree-relative discarded, but '/etc/passwd' is absolute; `git add --` would "
                 "stage a file outside the run", id="an absolute discarded item names the step"),
```

Add these rows at the end of the table of the kept-values test that starts at line 134 (`@pytest.mark.parametrize("check,
kept", [`), just before its closing `])`:

```python
    pytest.param(lambda: discarded_paths(None), (), id="no plan_check answer"),
    pytest.param(lambda: discarded_paths("skipped"), (), id="a plan_check answer that is not a mapping"),
    pytest.param(lambda: discarded_paths({"found": True, "path": "p", "validated": True}), (), id="an answer with no discarded"),
    pytest.param(lambda: discarded_paths({"discarded": None}), (), id="a none discarded"),
    pytest.param(lambda: discarded_paths({"discarded": []}), (), id="an empty discarded"),
    pytest.param(lambda: discarded_paths({"discarded": [" docs/b.md ", Path("docs/a.md"), "docs/b.md"]}),
                 ("docs/b.md", "docs/a.md"), id="discarded paths stripped in order once each"),
    pytest.param(lambda: discarded_paths({"discarded": ("docs/a.md",)}), ("docs/a.md",), id="a discarded tuple"),
```

Before editing, read the kept-values test's body (just after its table) to confirm it asserts `check() == kept`; the
rows above rely on that.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_docs_commit.py`
Expected: collection error, `ImportError: cannot import name 'discarded_paths'`.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/application/logic/docs_commit.py`, add the import (keep the stdlib imports sorted):

```python
import hashlib
import re
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
```

Add after `required_relative_path` (after line 73):

```python
def discarded_paths(plan_check: object, *, step: str = "commit_documents") -> tuple[str, ...]:
    """The paths `plan_check["discarded"]` names, each as `required_relative_path` gives it, in the given order, each
    once. `()` when `plan_check` is not a mapping, holds no `discarded` key, or holds `None` there. A `discarded` that is
    not `None`, a `list` or a `tuple` is a `ValueError` starting `docs_commit.<step>` naming `discarded` and the value; an
    item `required_relative_path` refuses raises its `ValueError`, with the field name `discarded`."""
    if not isinstance(plan_check, Mapping):
        return ()
    value = plan_check.get("discarded")
    if value is None:
        return ()
    if not isinstance(value, (list, tuple)):
        raise ValueError(f"docs_commit.{step} needs a list of worktree-relative paths for discarded, got {value!r}")
    return tuple(dict.fromkeys(required_relative_path(item, "discarded", step=step) for item in value))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_docs_commit.py`
Expected: all pass.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/docs_commit.py tests/modules/workflow/application/logic/test_docs_commit.py
git commit -m "feat(workflow): discarded_paths reads the paths a plan_check answer discarded"
```

---

### Task 2: `commit_documents` stages the tracked discarded paths as deletions in its one commit

**Files:**
- Modify: `unlit/modules/workflow/application/services/docs_commit_service.py:3-17` (import), `:33-55`
  (`commit_documents`), `:84-134` (`_commit`), and a new private `_tracked` after `_ignored` (line 136-143)
- Test: `tests/modules/workflow/application/services/test_docs_commit_service.py` (refusal table lines 269-307; new
  tests appended at the end of the file)
- Test: `tests/modules/workflow/application/services/test_task_declared.py` (new test after
  `test_docs_commit_sits_between_the_marker_and_the_coder`, which ends at line 244; that test itself is unchanged)

**Interfaces:**
- Consumes: `discarded_paths(plan_check: object, *, step: str = "commit_documents") -> tuple[str, ...]` (Task 1).
  `DocsBackfillService.retire_stale_branch(worktree: str, base_branch: str, digest: str, documents: tuple[str, ...]) -> str | None`
  (unchanged).
- Produces: `DocsCommitService.commit_documents(card_details, spec_path, plan_path, worktree, base_branch, plan_check: object = None) -> dict[str, object]`.
  Return keys unchanged. Used by Task 3 through `task.phase("docs_commit").run`.

- [ ] **Step 1: Write the failing refusal rows**

In `tests/modules/workflow/application/services/test_docs_commit_service.py`, add these rows at the end of the table
of `test_a_bad_argument_raises_value_error_before_any_git_runs`, after the row `id="the worktree is checked first"`
(line 306) and before the `])` on line 307. Every existing row stays as it is.

```python
    pytest.param(dict(plan_check={"discarded": "docs/x.md"}), {},
                 f"{P} needs a list of worktree-relative paths for discarded, got 'docs/x.md'", id="discarded not a list"),
    pytest.param(dict(plan_check={"discarded": [7]}), {}, f"{P} needs a path string for discarded, got 7",
                 id="discarded item not a path"),
    pytest.param(dict(plan_check={"discarded": ["  "]}), {}, f"{P} needs a non-empty discarded, got '  '",
                 id="discarded item blank"),
    pytest.param(dict(plan_check={"discarded": ["/etc/passwd"]}), {},
                 f"{P} needs a worktree-relative discarded, but '/etc/passwd' is absolute; `git add --` would stage a file "
                 "outside the run", id="discarded item absolute"),
    pytest.param(dict(base_branch="", plan_check={"discarded": 5}), {}, f"{P} needs a non-empty base_branch, got ''",
                 id="the base branch is checked before discarded"),
    pytest.param(dict(plan_path="docs/superpowers/plans/absent.md", plan_check={"discarded": 5}), {},
                 f"{P} cannot find the plan_path document at '{REAL_WT}/docs/superpowers/plans/absent.md'; the `plan` phase "
                 "was supposed to write it", id="a missing document is checked before discarded"),
```

- [ ] **Step 2: Write the failing argv tests**

Append at the end of `tests/modules/workflow/application/services/test_docs_commit_service.py` (every name used is
already imported at the top of the file: `BASE`, `OLD`, `STALE`, `PLAN`, `SPEC`, `DIGEST`, `GitError`, `add`, `staged`,
`commit`, `dirty`, `cat`, `old`, `on_task`, `tracked`, `retire_probes`, `backfill_probes`, `head_tip`, `under_head`,
`preserve`, `resolves`, `saved`, `reset`, `restored`, `step`, `ARGS`, `CHECKS`, `PROBES`, `IGNORED`, `RESULT`,
`RETIRING`, `RETIRED_CALLS`, `FORBIDDEN`, `Path`, `pytest`):

```python
OLD_SPEC = "docs/superpowers/specs/old-ba15da20.md"
STALE_CHECK = {"found": False, "path": "", "validated": False, "discarded": [OLD_SPEC]}
TRACKS_OLD = ("-C", WT, "ls-files", "--", OLD_SPEC)
DIRTY_OLD = (*dirty(), f":(exclude){OLD_SPEC}")
ADD_OLD, STAGED_OLD, COMMIT_OLD = (*add(), OLD_SPEC), (*staged(), OLD_SPEC), (*commit(), OLD_SPEC)
GONE = GitError(f"fatal: could not open '{OLD_SPEC}' for reading: No such file or directory", argv=list(saved(OLD_SPEC)),
                exit_code=128)
KEPT = {**tracked(), **on_task(OLD, f"{OLD} {BASE}\n", f"{OLD} {BASE}\n", {OLD: old()}), DIRTY_OLD: " M work.txt\n",
        TRACKS_OLD: f"{OLD_SPEC}\n", ADD_OLD: "", STAGED_OLD: f"{OLD_SPEC}\n{PLAN}\n{SPEC}\n", COMMIT_OLD: ""}
KEPT_CALLS = [*CHECKS, *retire_probes(), cat(OLD), DIRTY_OLD, *backfill_probes(OLD), cat(OLD), TRACKS_OLD]
RETIRED = {"plan_hash": DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}


def no_forbidden_verb(calls: list[list[str]]) -> bool:
    return all(not set(argv) & FORBIDDEN for argv in calls)


@pytest.mark.parametrize("discarded", [
    pytest.param([OLD_SPEC], id="a path"),
    pytest.param([f"  {OLD_SPEC} "], id="a padded path"),
    pytest.param((Path(OLD_SPEC),), id="a path object in a tuple"),
    pytest.param([OLD_SPEC, OLD_SPEC], id="a path given twice"),
    pytest.param([SPEC, OLD_SPEC, PLAN], id="beside the documents"),
])
def test_discarded_tracked_documents_are_deleted_in_the_documents_commit(discarded):
    s = step(KEPT)

    outcome = s.service.commit_documents(**ARGS, plan_check={**STALE_CHECK, "discarded": discarded})

    assert (outcome, list(outcome)) == (RESULT, list(RESULT))
    assert s.w.fakes.git.calls == [list(argv) for argv in [*KEPT_CALLS, ADD_OLD, STAGED_OLD, COMMIT_OLD]]
    assert no_forbidden_verb(s.w.fakes.git.calls)


def test_a_discarded_path_the_reset_removed_is_skipped():
    s = step({**RETIRING, DIRTY_OLD: "", saved(OLD_SPEC): GONE, TRACKS_OLD: ""})

    outcome = s.service.commit_documents(**ARGS, plan_check=STALE_CHECK)

    assert outcome == RETIRED
    assert s.w.fakes.git.calls == [list(argv) for argv in [
        *CHECKS, *retire_probes(), cat(OLD), DIRTY_OLD, under_head(), head_tip(), preserve(STALE, OLD), resolves("origin/main"),
        saved(SPEC), saved(PLAN), saved(OLD_SPEC), reset("main"), *restored(SPEC), *restored(PLAN), *backfill_probes(BASE),
        TRACKS_OLD, add(), staged(), commit(),
    ]]
    assert no_forbidden_verb(s.w.fakes.git.calls)


@pytest.mark.parametrize("extra", [
    pytest.param({}, id="omitted"),
    pytest.param({"plan_check": None}, id="none"),
    pytest.param({"plan_check": "skipped"}, id="not a mapping"),
    pytest.param({"plan_check": {"found": True, "path": PLAN, "validated": True}}, id="no discarded key"),
    pytest.param({"plan_check": {**STALE_CHECK, "discarded": None}}, id="discarded none"),
    pytest.param({"plan_check": {**STALE_CHECK, "discarded": []}}, id="empty list"),
    pytest.param({"plan_check": {**STALE_CHECK, "discarded": [SPEC, PLAN]}}, id="only document paths"),
    pytest.param({"plan_check": {**STALE_CHECK, "discarded": (f" {SPEC} ", Path(PLAN))}}, id="padded document paths"),
])
def test_without_discarded_paths_the_commit_is_as_before(extra):
    s = step(RETIRING)

    outcome = s.service.commit_documents(**ARGS, **extra)

    assert outcome == RETIRED
    assert s.w.fakes.git.calls == [list(argv) for argv in RETIRED_CALLS]


def test_ignored_documents_leave_the_discarded_paths_alone():
    s = step(IGNORED)

    outcome = s.service.commit_documents(**ARGS, plan_check=STALE_CHECK)

    assert outcome == {"plan_hash": DIGEST, "backfilled": [], "documents_committed": False}
    assert s.w.fakes.git.calls == [list(argv) for argv in [*CHECKS, *PROBES]]


def test_an_index_check_that_fails_propagates_before_any_add():
    failure = GitError("fatal: not a git repository", argv=list(TRACKS_OLD), exit_code=128)
    s = step({**KEPT, TRACKS_OLD: failure})

    with pytest.raises(GitError) as raised:
        s.service.commit_documents(**ARGS, plan_check=STALE_CHECK)

    assert raised.value is failure
    assert s.w.fakes.git.calls == [list(argv) for argv in KEPT_CALLS]
```

Why these scripts are right (so a failure can be read against them):
- `KEPT`: the branch `task` holds one commit `OLD` stamped by another plan (`old()` carries `Plan-Hash: 11111111`).
  The retirement reads `OLD`, finds it stamped by another hash, then runs the status probe with three excludes, sees
  ` M work.txt`, and keeps the branch. The backfill reads `OLD` again, finds it stamped, and writes nothing. Then the
  index check says git tracks `OLD_SPEC`, and it joins the three pathspecs.
- `RETIRING` (existing, line 126): the same branch with a clean tree, so it is retired: preserved at `STALE`, reset to
  `main`, the documents saved and restored. With `OLD_SPEC` as a candidate, its `hash-object` exits 128 (the file is
  gone) and it is not saved; after the reset git no longer tracks it, so the commit holds only the two documents.

- [ ] **Step 3: Write the failing binding test**

In `tests/modules/workflow/application/services/test_task_declared.py`, change the import on line 10 to also bring
`WT`, and add `from types import SimpleNamespace` to the stdlib imports:

```python
import inspect
from collections.abc import Callable, Mapping
from types import SimpleNamespace
from typing import Any

import pytest

from tests.modules.workflow.application.wired import WT, Declared, declared_parts, wired
```

Add this test right after `test_docs_commit_sits_between_the_marker_and_the_coder` (which ends at line 244 and is not
changed):

```python
def test_docs_commit_takes_discarded_from_the_plan_check_result():
    w = wired(files={WT / SPEC_PATH: "# spec\n", WT / PLAN_PATH: "# plan\n"}, folders=[WT])
    run = declared_parts(w).service.task().phase("docs_commit").run
    answer = {"found": False, "path": "", "validated": False, "discarded": 5}

    with pytest.raises(ValueError, match="for discarded, got 5") as raised:
        run(card_details=SimpleNamespace(title="Commit the deletions"), spec_path=SPEC_PATH, plan_path=PLAN_PATH,
            worktree=str(WT), base_branch=BASE_BRANCH, plan_check=answer)

    assert inspect.signature(run).parameters["plan_check"].default is None
    assert str(raised.value) == "docs_commit.commit_documents needs a list of worktree-relative paths for discarded, got 5"
    assert w.fakes.git.calls == []
```

(`SPEC_PATH`, `PLAN_PATH` and `BASE_BRANCH` are module constants of that file, lines 68-71.)

- [ ] **Step 4: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_task_declared.py`
Expected: the six new refusal rows, every new test in `test_docs_commit_service.py` and
`test_docs_commit_takes_discarded_from_the_plan_check_result` FAIL with
`TypeError: DocsCommitService.commit_documents() got an unexpected keyword argument 'plan_check'` (the `omitted` row of
`test_without_discarded_paths_the_commit_is_as_before` passes already). Every existing test passes.

- [ ] **Step 5: Write the implementation**

In `unlit/modules/workflow/application/services/docs_commit_service.py`, add `discarded_paths,` to the import from
`unlit.modules.workflow.application.logic.docs_commit` (after `branch_carries,`):

```python
from unlit.modules.workflow.application.logic.docs_commit import (
    PLAN_SUBJECT_TEMPLATE,
    SPEC_SUBJECT_TEMPLATE,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    discarded_paths,
    missing_document,
    not_a_worktree,
    plan_hash,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
)
```

Replace `commit_documents` (lines 33-55) with:

```python
    def commit_documents(
        self, card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object,
        plan_check: object = None,
    ) -> dict[str, object]:
        """Commit the spec and the plan at `spec_path` and `plan_path`, relative to `worktree`, under the subject
        `docs: add spec and plan for <title>` and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash.

        Returns `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (the pre-rewrite shas of the commits of
        the task branch that gained the trailer, oldest first) and `documents_committed`: `False` when git ignores both
        documents, which are then hashed but never added or committed; `True` when they are committed, or already
        committed under a commit carrying this hash. A fourth key, `preserved_ref`, is present only when a branch whose
        commits all belong to an older plan was preserved under that ref and recreated at its base. Only the two
        documents and the deletions below are committed; anything else in the index stays staged.

        `plan_check` is the answer of the `plan_check` step. The paths `discarded_paths(plan_check)` gives that are
        neither document are the candidates: their deletion does not make the worktree dirty for the retirement of a
        stale branch; each one git still tracks is staged as deleted and committed in the one documents commit, and
        each one git does not track is skipped. A discarded path equal to a document is committed as that document.
        When git ignores both documents no candidate is looked at. With no candidates the git commands are those of a
        call without `plan_check`.

        A bad argument, a worktree that is no existing absolute folder, a document outside the worktree or missing, then
        a `discarded` that `discarded_paths` refuses, is a `ValueError` before any git command and before any file is
        read; a plan that cannot be read raises its `OSError` before any git command. `PartlyIgnoredDocumentsError` when
        git ignores exactly one document, before anything is written; `SharedStaleBranchError` when a branch of an older
        plan holds another branch's commits, before anything is reset or committed; `UntaggedDocumentsError` when tracked
        documents and deletions have nothing to commit and no commit on the branch carries the hash. Any other
        `GitError` propagates as it is."""
        return self._commit(
            card_details, (("spec_path", spec_path), ("plan_path", plan_path)), "plan_path", worktree, base_branch,
            SUBJECT_TEMPLATE, "commit_documents", plan_check,
        )
```

Replace `_commit` (lines 84-134) with:

```python
    def _commit(
        self,
        card_details: object,
        documents: tuple[tuple[str, object], ...],
        hashed: str,
        worktree: object,
        base_branch: object,
        template: str,
        step: str,
        plan_check: object = None,
    ) -> dict[str, object]:
        root = required_worktree(worktree, step=step)
        if not self._files.is_folder(Path(root)):
            raise not_a_worktree(worktree, step=step)
        relative = {field: required_relative_path(path, field, step=step) for field, path in documents}
        title = required_title(card_details, step=step)
        base = required_base_branch(base_branch, step=step)

        real_root = self._files.real_path(Path(root))
        located: dict[str, Path] = {}
        for field, path in relative.items():
            candidate = Path(root) / path
            located[field] = required_inside(root, candidate, real_root, self._files.real_path(candidate), field, step=step)
        for field, path in located.items():
            if not self._files.is_file(path):
                raise missing_document(field, path, step=step)
        paths = tuple(relative.values())
        candidates = tuple(path for path in discarded_paths(plan_check, step=step) if path not in paths)

        digest = plan_hash(self._files.read_bytes(located[hashed]))
        flags = [(path, self._ignored(root, path)) for path in paths]
        ignored = [path for path, flag in flags if flag]
        tracked = [path for path, flag in flags if not flag]
        if ignored and tracked:
            raise PartlyIgnoredDocumentsError(ignored=ignored[0], tracked=tracked[0])
        preserved = self._backfill.retire_stale_branch(root, base, digest, (*paths, *candidates))
        backfilled = self._backfill.backfill(root, base, digest)
        kept: dict[str, object] = {} if preserved is None else {"preserved_ref": preserved}
        if not tracked:
            return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": False, **kept}

        staging = (*paths, *(path for path in candidates if self._tracked(root, path)))
        self._git.run(["-C", root, "add", "--", *staging])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", *staging])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
            raise UntaggedDocumentsError(
                plan_hash=digest, spec_path=relative.get("spec_path"), plan_path=relative.get("plan_path"),
            )
        self._git.run([
            "-C", root, "commit", "-m", template.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", *staging,
        ])
        return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
```

Add after `_ignored` (after line 143):

```python
    def _tracked(self, root: str, path: str) -> bool:
        return self._git.run(["-C", root, "ls-files", "--", path]).strip() != ""
```

`commit_plan` and `commit_spec` are not changed: they call `_commit` without `plan_check`, so their candidates are
`()` and their argv are as today.

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/logic/test_docs_commit.py`
Expected: all pass, `test_the_step_runs_no_forbidden_git_verb`, `test_docs_commit_sits_between_the_marker_and_the_coder`
and the `TASK_DIGEST` tests included, all unchanged.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/docs_commit_service.py tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_task_declared.py
git commit -m "feat(workflow): docs_commit stages the deletions plan_check left in its one documents commit"
```

---

### Task 3: on the real git, a stale walk leaves a clean tree at `review`

**Files:**
- Create: `tests/modules/workflow/application/services/test_stale_documents.py`

**Interfaces:**
- Consumes: `task.phase("plan_check").run` (`PlanCheckService.find_validated_plan(card, plans_dir=None, *, repo_dir=None, worktree=None, card_details=None) -> dict[str, object]`,
  answering `discarded` on a fresh walk) and `task.phase("docs_commit").run`
  (`DocsCommitService.commit_documents(..., plan_check: object = None)`, Task 2). `fake_edges(real_git=True)` and
  `wired_app` from `tests/fakes/edges.py`; `Wired` and `declared_parts` from `tests/modules/workflow/application/wired.py`.
- Produces: nothing used later.

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/modules/workflow/application/services/test_stale_documents.py`
Expected: `kind: test, integration tier`, `tier may touch: ... real git only in a repository in the sandbox`,
`fakes: may import tests/fakes/`, `test code: from tests/modules/workflow/ only`.

- [ ] **Step 2: Write the tests**

Create `tests/modules/workflow/application/services/test_stale_documents.py`:

```python
"""Integration: the `plan_check` and `docs_commit` steps of the `task` workflow of a program wired over the real `git`,
in a repository at `REPO` and a task worktree `WT` built in the sandbox; the spec and plan phases stand in as the files
they write."""

from collections.abc import Mapping
from pathlib import Path
from types import SimpleNamespace

from tests.fakes.edges import REPO, SANDBOX, fake_edges, wired_app
from tests.fakes.scripted_agent import ScriptedAgent
from tests.modules.workflow.application.wired import Wired, declared_parts
from unlit.modules.workflow.application.logic.plan_check import VALIDATED_MARKER
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.domain.phases import Workflow

WT = SANDBOX / "task-worktree"
SHORT = "5a1ed0c5"
STEM = f"task-commit-the-deletions-{SHORT}"
SPEC = f"docs/superpowers/specs/{STEM}.md"
PLAN = f"docs/superpowers/plans/{STEM}.md"
OLD_SPEC = f"docs/superpowers/specs/old-{SHORT}.md"
CARD = SimpleNamespace(title="Commit the deletions of stale documents", description="the card text as it reads now")
STALE_PLAN = f"# plan\n\nthe old steps.\n{VALIDATED_MARKER}\n<!-- task-pipeline: card-text 00000000 -->\n"
OLD_SPEC_BODY = "# spec\n\nthe old design.\n"
NEW_SPEC = "# spec\n\nthe new design.\n"
NEW_PLAN = f"# plan\n\nthe new steps.\n{VALIDATED_MARKER}\n"


def committed(git: GitPort, folder: Path, files: Mapping[str, str], message: str) -> str:
    """Write `files` under `folder` (each relative path to its text, parents made), commit them there under `message`,
    and return the new `HEAD`."""
    for name, body in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    git.run(["-C", str(folder), "add", "--", *files])
    git.run(["-C", str(folder), "commit", "-q", "-m", message])
    return git.run(["-C", str(folder), "rev-parse", "HEAD"]).strip()


def built() -> tuple[Workflow, GitPort]:
    """The `task` workflow of a program wired over the real git, and that git, once a repository on `main` with one
    commit holding `README.md` is at `REPO`, with a repository-local identity, and `WT` is added on a new branch `task`
    off `main`."""
    fakes = fake_edges(real_git=True)
    app = wired_app(fakes)
    git = fakes.git
    REPO.mkdir(parents=True)
    git.run(["init", "-q", "-b", "main", str(REPO)])
    for key, value in (("user.email", "tests@example.com"), ("user.name", "unlit tests"), ("commit.gpgsign", "false")):
        git.run(["-C", str(REPO), "config", key, value])
    committed(git, REPO, {"README.md": "base\n"}, "base")
    git.run(["-C", str(REPO), "worktree", "add", "-q", str(WT), "-b", "task", "main"])
    return declared_parts(Wired(app.workflow, app, fakes, ScriptedAgent())).service.task(), git


def walked(task: Workflow) -> tuple[dict[str, object], dict[str, object]]:
    """What `plan_check` answers on a fresh walk of the card in `WT`, and what `docs_commit` answers, given that answer
    as `plan_check`, after the spec and plan phases wrote `NEW_SPEC` at `SPEC` and `NEW_PLAN` at `PLAN`."""
    found = task.phase("plan_check").run(card=SHORT, worktree=str(WT), card_details=CARD)
    for name, body in ((SPEC, NEW_SPEC), (PLAN, NEW_PLAN)):
        (WT / name).parent.mkdir(parents=True, exist_ok=True)
        (WT / name).write_text(body, encoding="utf-8")
    answer = task.phase("docs_commit").run(
        card_details=CARD, spec_path=SPEC, plan_path=PLAN, worktree=str(WT), base_branch="main", plan_check=found,
    )
    return found, answer


def head_tree(git: GitPort) -> list[str]:
    """Every file path of the tree at `HEAD` of `WT`, in git's order."""
    return git.run(["-C", str(WT), "ls-tree", "-r", "--name-only", "HEAD"]).splitlines()


def test_a_stale_plan_committed_by_an_earlier_attempt_leaves_a_clean_tree_at_review():
    task, git = built()
    base = git.run(["-C", str(REPO), "rev-parse", "main"]).strip()
    earlier = committed(git, WT, {PLAN: STALE_PLAN, OLD_SPEC: OLD_SPEC_BODY}, "earlier attempt\n\nPlan-Hash: 0123abcd")

    found, answer = walked(task)

    preserved = str(answer["preserved_ref"])
    assert found["discarded"] == [PLAN, OLD_SPEC]
    assert preserved.startswith("refs/unlit/stale/task/")
    assert git.run(["-C", str(WT), "rev-parse", preserved]).strip() == earlier
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert git.run(["-C", str(WT), "rev-parse", "HEAD^"]).strip() == base
    assert head_tree(git) == ["README.md", PLAN, SPEC]
    assert git.run(["-C", str(WT), "show", f"HEAD:{PLAN}"]) == NEW_PLAN


def test_a_stale_spec_with_another_file_name_is_deleted_by_the_commit():
    task, git = built()
    base = git.run(["-C", str(REPO), "rev-parse", "main"]).strip()
    earlier = committed(git, WT, {OLD_SPEC: OLD_SPEC_BODY, "work.txt": "work\n"}, "earlier attempt")

    found, answer = walked(task)

    assert found["discarded"] == [OLD_SPEC]
    assert "preserved_ref" not in answer
    assert answer["backfilled"] == [earlier]
    assert git.run(["-C", str(WT), "for-each-ref", "refs/unlit/stale/"]) == ""
    assert git.run(["-C", str(WT), "status", "--porcelain"]) == ""
    assert git.run(["-C", str(WT), "rev-list", "--count", f"{base}..HEAD"]).strip() == "2"
    assert head_tree(git) == ["README.md", PLAN, SPEC, "work.txt"]
    assert f"Plan-Hash: {answer['plan_hash']}" in git.run(["-C", str(WT), "log", "-1", "--format=%B"]).splitlines()
```

What each test walks through (to read a failure against):
- First test: the earlier commit carries another hash, so it belongs to an older plan. `plan_check` deletes the stale
  plan (signed for card text `00000000`) and `old-<short>.md` (no kept plan of its name). The new plan is written to
  the same path as the stale one. `docs_commit` retires the branch: the status probe excludes both documents and
  `OLD_SPEC`, so the ` M` plan, the `??` spec and the ` D` old spec do not read as dirty. The old tip is kept under
  `refs/unlit/stale/task/...`, the branch is reset to `main`, and the documents are restored. `OLD_SPEC` cannot be
  saved (exit 128, skipped) and is untracked after the reset, so the commit holds the two documents only.
- Second test: the earlier commit has no trailer, so the branch is not retired; the backfill stamps it (so
  `backfilled == [earlier]` and there are two commits on `main..HEAD`). `OLD_SPEC` is still tracked, so
  `git add -- SPEC PLAN OLD_SPEC` stages its deletion and the one documents commit removes it.

- [ ] **Step 3: Run the tests**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_stale_documents.py`
Expected: 2 passed (the behavior landed in Task 2). If one fails, read the assertion against the walkthrough above
before you change anything. Do not edit Task 2's code to fit the test without finding the cause first.

To see these tests guard the behavior, change `staging = (*paths, *(path for path in candidates if self._tracked(root, path)))`
in `docs_commit_service.py` to `staging = paths`, run the file again (the second test FAILS: `git status --porcelain`
shows ` D docs/superpowers/specs/old-5a1ed0c5.md`), then undo that change and run the file again (2 passed).

- [ ] **Step 4: Run every gate**

Run: `uv run pytest -q -n 4`
Expected: all pass.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/workflow/application/services/test_stale_documents.py
git commit -m "test(workflow): on the real git a stale walk leaves a clean tree at review"
```

---

## Self-review against the spec

**Coverage, section by section:**
- §2.1 accepted values (`None`, empty list or tuple, items `str`/`Path`, non-blank, relative): Task 1 unit rows; Task 2
  tests 1 and 3. Carried in `plan_check["discarded"]` (Deviation 1).
- §2.1 refusals, text and order (after the worktree, document, card and base checks; before git and before any read):
  Task 2 Step 1 rows, including the two order rows; Task 1 refusal rows.
- §2.1 candidates (stripped, in order, no duplicates, no document path): Task 1 row `discarded paths stripped in order
  once each`; Task 2 ids `a padded path`, `a path given twice`, `beside the documents`, `padded document paths`.
- §2.1 order steps 1-7: step 2 (`retire_stale_branch` gets `(*paths, *candidates)`): `DIRTY_OLD` and
  `saved(OLD_SPEC)` in tests 1 and 2. Step 4 (ignored): `test_ignored_documents_leave_the_discarded_paths_alone`.
  Step 5 (`ls-files`, untracked skipped): tests 1 and 2. Step 6 (pathspecs, documents first, one commit, same subject
  and trailer): test 1's `ADD_OLD`, `STAGED_OLD`, `COMMIT_OLD`. Step 7 (untagged rule unchanged): the code path is
  unchanged except that the pathspec is wider; the existing untagged rows stay green.
- §2.1 return value unchanged; with no candidates, argv for argv as today: test 3 (eight ids).
- §2.1 forbidden verbs: `no_forbidden_verb` in tests 1 and 2; `test_the_step_runs_no_forbidden_git_verb` unchanged.
- §2.1 docstring: Task 2 Step 5.
- §2.2 binding from the `plan_check` result: Task 2 Step 3 test (the phase's `run` declares `plan_check` with default
  `None`; a `discarded: 5` is refused before git). Registry word, phase name, `TASK_DIGEST`, `INTEGRATE_DIGEST`,
  `STEP_FALLBACKS`, `commit_plan`, `commit_spec` untouched (Deviation 1 explains why no new method).
- §3.2 replay unchanged: run in Task 2 Step 6.
- §3.3 test 5: Task 2 Step 3. The spec's change to line 236 is no longer needed (Deviation 1).
- §3.4 tests 6 and 7: Task 3, in the integration tier (Deviation 2).
- §4 out of scope: D4, `retire_stale_branch`/`backfill`, `commit_plan`/`commit_spec`, `plan_check`, docs, release: none
  touched.
- §5 size: six files, about 270 lines.

**Placeholder scan:** no "TBD", no "similar to", every code step has its code.

**Type consistency:** `discarded_paths(plan_check, *, step)` is the same in Tasks 1 and 2;
`commit_documents(..., plan_check=None)` is the same in Tasks 2 and 3; `_commit(..., step, plan_check=None)` is
called with `plan_check` only from `commit_documents`.

**Review Focus:** each of the five lines has its test in Task 1 or Task 2.
<!-- task-pipeline: validated -->
