# The spec (prepended)

> Verbatim copy of `docs/superpowers/specs/07-1-10-workflow-the-a2b0cf04.md`; the plan follows the line below.

# 07.1.10 workflow: the steps and gates a shortened flow needs

**Card:** `a2b0cf04` (story S1 `0a652892`). Sits after 07.1.9, before 07.1.5.

**Parent spec** (the revised design, called **the spec** below):
`git show 041e8e1b:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 041e8e1b:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.10 (plan lines 133-169).

## 1. Goal

Give the engine the words a flow without some built-in steps will need, registered but used by nothing yet:

- the gate `review_commits`: `review`'s dirty-tree and no-commit tests, without the trailer count;
- the steps `commit_plan` and `commit_spec`: `docs_commit` for a flow with a plan and no spec, or a spec and no plan;
- the step `run_commands`: an own command step, answering `{ok, feedback}`;
- an input that names an earlier phase, rendered as that phase's result.

Nothing in the engine places any of these yet (07.1.11 does). With no declaration nothing observable changes
(section 5).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A command step answers `{ok, feedback}`: `ok` whether every command exited 0, `feedback` the failure's detail as `verify` words it; the commands run as the suite's do (`shlex`, no shell, same limit and environment, output in the step's logs) | spec §4 (lines 156-159) |
| `review_commits`: the dirty-tree and no-commit tests, without the trailer count | spec §7.2 (line 276) |
| `commit_documents` (spec and plan), `commit_plan` (no `spec`), `commit_spec` (no `plan`); `plan_hash` is the plan's hash, the spec's when there is no plan; the trailer is `Plan-Hash` either way | spec §7.2 (lines 281-284) |
| The documents are always on the branch; a spec with no plan is committed and tags the code commits (owner's decision) | spec §7.3 (lines 291-293); §15 row 9 |
| An earlier step's name is an input | spec §12 (line 408); §9 (line 337) |
| The registry gains the gate `review_commits`, the steps `commit_plan`, `commit_spec`, `run_commands` | spec §9 (lines 339-344) |
| No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones unchanged; no file under `unlit/modules/workflow/adapters/bundles/` changes; no existing test of `review_gate`, `render_prompt`, `run_suite` or `commit_documents` changes | spec §11 (lines 375-378); plan Global Constraints (lines 48-51) |
| Tests by tier: the gate and a phase as an input in `tests/modules/workflow/application/logic/`; `run_commands`, `commit_plan`, `commit_spec` in `tests/modules/workflow/application/services/` | spec §13 (lines 419-421) |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; no `#` comments; docstrings state the contract only; nothing in `bootstrap/`; nothing under `tests/scenario/` | plan Global Constraints (lines 40-46); `CLAUDE.md` |

### Where the code differs from the card (the code wins)

1. **`UntaggedDocumentsError`** (`unlit/modules/workflow/domain/errors.py:106-121`) types `spec_path` and `plan_path`
   as `str` and words two documents. The card asks for `plan_path=None` from `commit_spec`; `commit_plan` needs
   `spec_path=None`. Both become `str | None` and the error gets a one-document wording (3.3). `errors.py` is not in
   the card's Files line; it changes because the card's bullet requires it.
2. **`DocsBackfillService.retire_stale_branch`** (`application/services/docs_backfill_service.py:34`) types
   `documents` as `tuple[str, str]`; its body already works for any number. The annotation becomes
   `tuple[str, ...]` (so does that of the private `_saved`, which receives it), its docstring "apart from `documents`"
   unchanged in meaning. Not in the Files line either.
3. **There is no real-repository fixture** in `tests/modules/workflow/application/services/test_docs_commit_service.py`:
   it runs over `FakeGitPort`, `FakeFiles`, `FakeScratch`, `FakeClock`, with the exact git argv built by
   `docs_commit_answers.py`. The spec's §13 "over real folders" and the card's "real-repository fixture" are read as
   *that* file's fixture: the seven docs tests run over the same fakes. Real git lives only in `tests/git/`, which
   this card does not touch.
4. **`document_paths.py`** is not in the Files line, but the card's bullet renames `_DOCUMENT_INPUTS` there.
5. **Two name pins turn** though the card names none: the sorted step and gate lists of
   `tests/modules/workflow/application/services/test_declared_workflows_service.py` (lines 194-202) and `NAMED_GATES`
   of `tests/modules/workflow/application/logic/test_registry_names.py` (lines 29-39). They only gain the new names.
6. **The refusal texts of `docs_commit`** (`application/logic/docs_commit.py:54-121`) all start
   `docs_commit.commit_documents`. For the two new steps that names a method the caller did not call: each helper
   gains a keyword `step: str = "commit_documents"`, and `commit_plan` and `commit_spec` pass their own name, so their
   refusals start `docs_commit.commit_plan` / `docs_commit.commit_spec`. Every existing text stays byte for byte.

## 3. Observable behavior

### 3.1 `review_commits_gate` (`application/logic/gates.py`)

`review_commits_gate(review: object, branch: object, base_branch: object) -> dict[str, str] | None`, in this order:

| `review` | Returns |
|---|---|
| `porcelain`, read as `review_gate` reads it (falsy is `""`, else its JS text, stripped), is not empty | exactly `review_gate`'s dirty-tree verdict: `{"blocked": "tests", "detail": "worktree still dirty after review, so this subtask's commit would not contain this work (nothing was pushed):\n<porcelain>"}` |
| `commit_count` (else `commitCount`) is not an integer by `count_of` and `_is_integer` (missing, `None`, `bool`, `"x"`, `2.5`, `nan`) | `{"warn": "review did not report a usable commit count (<value>)"}`, `<value>` the raw field's JS text (`null`, `true`, `x`, `2.5`) |
| the count is 0 (`0`, `"0"`, `0.0`) | exactly `review_gate`'s no-commit verdict: `{"blocked": "implement", "detail": "branch <branch> has no commits on top of <base_branch> — implementation produced nothing to ship."}` |
| any other integer count | `None` |

- It never reads `tagged_count` or `taggedCount`: a count of 3 with `tagged_count` 0, missing or `"x"` passes.
- It never raises; `review` that is not a mapping reads as no porcelain and no count, so it warns with `null`.
- The dirty-tree and the no-commit verdicts are two private helpers of `gates.py` that both gates call. `review_gate`'s
  behavior, order and texts do not change; none of its tests changes.
- Its docstring states this contract.

### 3.2 `render_prompt`: a phase as an input (`application/logic/prompt.py`)

For each name of `phase.inputs`, in order and once each:

1. a name `_TABLE` carries resolves exactly as today (table names keep precedence, so `explore` and `card` render as
   now);
2. else, when `context` has the key and the name is not one of `RESERVED_CONTEXT_KEYS`
   (`domain/gate_verdict.py:6-18`), the section `## <name>` holds `json.dumps` of the value (`model_dump(mode="json")`
   first when it has one), `indent=2`, `ensure_ascii=False`, `default=str`; the same rendering `_inline_json` gives.
   A value of `None`, `{}` or `""` still renders (`null`, `{}`, `""`);
3. else today's `EngineError`, byte for byte: `'<name>' is not an input this engine knows how to resolve; the fixed §7
   table is: <sorted table>`, with `phase` and `parameter`.

- A reserved key is never an input by this rule: `worktree` declared as an input, with `worktree` in the context,
  is today's `EngineError`.
- `INPUT_NAMES`, `INPUT_PRODUCERS` and `_TABLE` do not change.
- `test_an_unknown_input_name_names_the_phase_the_input_and_the_table` stays untouched and green (its context has no
  key `the_whole_repo`).
- The docstring states the three cases.

### 3.3 `DocsCommitService.commit_plan` and `.commit_spec` (`application/services/docs_commit_service.py`)

```python
def commit_plan(self, card_details, plan_path, worktree, base_branch) -> dict[str, object]
def commit_spec(self, card_details, spec_path, worktree, base_branch) -> dict[str, object]
```

Each is `commit_documents` for one document. The three methods share one private method that takes the documents (as
`(field, path)` pairs), the field whose bytes are hashed, the subject template and the step name;
`commit_documents` keeps its signature, its git argv, its order of checks and every text.

| | `commit_plan` | `commit_spec` |
|---|---|---|
| Document | `plan_path` | `spec_path` |
| Hash (`plan_hash`, trailer `Plan-Hash: <hash>`, what backfill stamps, what retiring compares) | first 8 hex of SHA-256 of the plan file | first 8 hex of SHA-256 of **the spec file** |
| Subject | `docs: add plan for <title>` | `docs: add spec for <title>` |
| A missing document | `missing_document("plan_path", …)` | `missing_document("spec_path", …)` |
| `UntaggedDocumentsError` | `spec_path=None`, `plan_path=<plan>` | `spec_path=<spec>`, `plan_path=None` |

The same, for both:

- Order: worktree is an absolute existing folder; the path is relative; title; base; the path is inside the worktree;
  the file exists; the hash; `check-ignore`; `retire_stale_branch(root, base, digest, (path,))`; `backfill`; `add`;
  `diff --cached --name-only`; then `log` or `commit`. Every git argv names the one document where
  `commit_documents` names two.
- Returns the same keys as `commit_documents`: `plan_hash`, `backfilled`, `documents_committed`, and `preserved_ref`
  only when a branch was retired.
- An ignored document: hashed, retire and backfill run, never added or committed, `documents_committed` `False`.
  There is no partly-ignored case.
- Nothing staged and a branch commit carries the hash: `documents_committed` `True`, nothing committed (the second call
  commits once). Nothing staged and none carries it: `UntaggedDocumentsError`.
- The commit is `git -C <root> commit -m <subject> -m "Plan-Hash: <hash>" -- <path>`.
- Refusals: the same `ValueError`s as `commit_documents`, worded with the method's own name (section 2, point 6), e.g.
  `docs_commit.commit_spec cannot find the spec_path document at '<path>'; the \`spec\` phase was supposed to write it`.
- The docstrings state this contract.

**`UntaggedDocumentsError`** (`domain/errors.py`): `spec_path: str | None`, `plan_path: str | None`, at least one a
`str` (both `None` is a `ValueError`). With both, `str()` stays byte for byte. With one, it reads:
`<path> has nothing to commit, but no commit on this branch carries the trailer Plan-Hash: <hash>. The document is
tracked and untagged, so a resumed run would read it as debris. Commit it with the trailer, or remove it, by hand.`

**`docs_commit.py`** gains `PLAN_SUBJECT_TEMPLATE = "docs: add plan for {title}"` and
`SPEC_SUBJECT_TEMPLATE = "docs: add spec for {title}"`, each with a docstring; `SUBJECT_TEMPLATE` is unchanged.

### 3.4 `VerifyService.run_commands` (`application/services/verify.py`)

```python
def run_commands(self, step_commands: object, worktree: object, *, log_dir: Path | None = None,
                 run_id: str | None = None, card: str | None = None) -> dict[str, object]
```

- Runs `step_commands` exactly as `run_suite(step_commands, worktree, None, log_dir=…, run_id=…, card=…)` runs the
  card's commands: in order, stopping at the first non-zero exit, with the id overlay and the logs. Explore's commands
  are never run, whatever the context holds.
- Answers exactly `{"ok": <passed>, "feedback": <detail>}`, those two keys in that order: `{"ok": True,
  "feedback": ""}` when all exited 0 (or there was none to run), else `{"ok": False, "feedback": "verification
  failed: <command> — <exit label> — <diagnostic>"}` as `failure_detail` words it.
- A tuple of strings is accepted (what `read_phase` hands over for a `texts` argument).
- Refusals as `run_suite`'s, unchanged: a bad worktree or a malformed list is a `ValueError` before anything runs; a
  command that cannot start is `VerifyError`.
- The docstring states this contract.

### 3.5 `DOCUMENT_INPUTS` (`application/logic/document_paths.py`)

`_DOCUMENT_INPUTS` is renamed `DOCUMENT_INPUTS`, with the same value and docstring; nothing else changes.

### 3.6 The registry

- `GATES` (`application/logic/registry_names.py`) gains `"review_commits": review_commits_gate`.
- `DeclaredWorkflowsService.registry()` gains the steps
  `commit_plan=StepEntry(self._docs_commit.commit_plan)`, `commit_spec=StepEntry(self._docs_commit.commit_spec)`,
  `run_commands=StepEntry(self._verify.run_commands, texts=("step_commands",))`, with and without `checked`.
- No other behavior of the service changes; the bundled tables name none of the new words.
- Docstrings that the new words make false are restated as contract: `registry()`'s ("the very code `task()` and
  `integrate()` use"), the module docstring of `registry_names.py` ("only those an unchecked workflow uses") and
  `DocsCommitService`'s class docstring ("Commits a task's spec and plan": now both, or either alone).

## 4. Error paths, summarized

| Input | Result |
|---|---|
| `review_commits_gate` with dirty porcelain and any count | the dirty-tree verdict (porcelain wins) |
| `review_commits_gate` with an unusable count | `warn`, never blocked |
| `render_prompt` with an unknown name absent from the context, or a reserved name | today's `EngineError` |
| `commit_spec`/`commit_plan`: bad worktree, absolute path, blank title or base, path outside the worktree, missing file | `ValueError` before any git command, naming the method |
| tracked document with nothing staged and no tagged commit | `UntaggedDocumentsError` with the other path `None` |
| branch of an older hash holding another branch's commits | `SharedStaleBranchError`, as today |
| `run_commands` with a bad worktree or a string for `step_commands` | `ValueError` before anything runs |
| `run_commands` with a program that does not exist | `VerifyError` |

## 5. No declaration, no difference

- No bundled table names `review_commits`, `commit_plan`, `commit_spec` or `run_commands`; the `task`, `integrate` and
  checked digests stay the literals 07.1.3 pins.
- No file under `unlit/modules/workflow/adapters/bundles/` changes; every brief renders byte for byte (every input a
  bundled phase declares is a table name).
- The existing tests of `review_gate`, `render_prompt`, `run_suite`, `commit_documents`, `UntaggedDocumentsError` and
  the replays (`test_docs_commit_replay.py`, `test_verify_replay.py`) pass unchanged.

## 6. Tests (tests first)

| Test | File | Tier, and why |
|---|---|---|
| `test_review_commits_gate` (a row per case: dirty tree; unusable count `None`, `"x"`, `2.5`, `True`; count 0; count 3 with `tagged_count` 0, which passes; count 3 with no tagged count; a review that is no mapping) | `tests/modules/workflow/application/logic/test_gates.py` | unit: a pure function |
| `test_review_commits_and_review_agree_on_a_dirty_tree_and_on_no_commits` (for `review_gate` the no-commit row carries a usable `tagged_count`) | same | unit |
| `test_an_input_naming_an_earlier_phase_renders_its_result` (a dict and a model with `model_dump`) | `tests/modules/workflow/application/logic/test_prompt.py` | unit: pure rendering |
| `test_a_reserved_key_is_never_an_input` (`worktree` in the context and declared) | same | unit |
| `test_commit_plan_commits_the_plan_alone_under_its_hash` | `tests/modules/workflow/application/services/test_docs_commit_service.py` | integration: a service over the fakes (section 2, point 3) |
| `test_commit_plan_twice_commits_once` | same | integration |
| `test_commit_plan_backfills_the_branch` | same | integration |
| `test_commit_spec_commits_the_spec_alone_under_the_specs_hash` (trailer and `plan_hash` are `sha256(SPEC_BODY)[:8]`) | same | integration |
| `test_commit_spec_twice_commits_once` | same | integration |
| `test_commit_spec_backfills_the_branch` | same | integration |
| `test_a_spec_edited_after_its_commit_makes_the_branch_stale` (the branch's commits carry the old spec hash; the new spec hash retires the branch, `preserved_ref` present) | same | integration |
| `test_commit_spec_refuses_a_missing_spec_naming_itself` | same | integration: the refusal names `commit_spec` and `spec_path` |
| `test_commit_spec_with_nothing_to_commit_and_no_tagged_commit_is_untagged` (`plan_path is None`) | same | integration |
| `test_run_commands_answers_ok_and_the_failures_detail` | `tests/modules/workflow/application/services/test_verify.py` | integration: a service over `FakeCommandRunner` and `FakeSuiteLogs` |
| `test_run_commands_never_runs_explores_commands` | same | integration |
| `test_untagged_documents_names_the_one_document` (spec only, plan only; both-`None` refused) | `tests/modules/workflow/domain/test_errors.py` | unit: a record |

`docs_commit_answers.py` gains one-document argv builders (or a `documents` parameter defaulting to `(SPEC, PLAN)`);
every existing builder returns what it returns today.

**Turns** (only adding names): the sorted step and gate lists of `test_declared_workflows_service.py` and
`NAMED_GATES` of `test_registry_names.py`.

## 7. Out of scope

- Placing any new word in a flow, the adaptation table of §7.2, `compose_flow`, `read_flow`: cards 07.1.5, 07.1.6,
  07.1.11.
- The brief's notes and instructions: 07.1.12. The walk's handling of `blocks` and advice: 07.1.8 and 07.3.8.
- `docs/project/engine-deviations.md` and the README: card 07.3.5.
- Everything of the spec's §14 and §16; a `[workflow]` table in this repository's `unlit.toml`; `bootstrap/`;
  `tests/scenario/`; `tests/git/`.

Commit: `workflow: the steps and gates a shortened flow needs`.

---

# 07.1.10 workflow: the steps and gates a shortened flow needs — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Register, unused, the gate `review_commits`, the steps `commit_plan`, `commit_spec` and `run_commands`, and let `render_prompt` render an input that names an earlier phase as that phase's result.

**Architecture:** Each new word is a thin variant of code that exists: `review_commits_gate` shares two private verdict helpers with `review_gate`; `commit_plan`/`commit_spec` and `commit_documents` share one private method of `DocsCommitService` that takes the documents, the hashed field, the subject template and the step name; `run_commands` wraps `run_suite`; `render_prompt` gains one fallback branch between the table and the refusal. The registry (`GATES`, `DeclaredWorkflowsService.registry()`) names them; no bundled workflow uses them, so every digest stays.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140), `xarch check --strict`, `uv`.

**Spec:** `docs/superpowers/specs/07-1-10-workflow-the-a2b0cf04.md` (prepended above).

## Global Constraints

- No declaration, no difference: digests `task` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` and 06's checked ones unchanged.
- No file under `unlit/modules/workflow/adapters/bundles/` changes; nothing in `unlit/bootstrap/`; nothing under `tests/scenario/` or `tests/git/`.
- No existing test of `review_gate`, `render_prompt`, `run_suite`, `commit_documents` or `UntaggedDocumentsError` changes, nor the replays `test_docs_commit_replay.py` and `test_verify_replay.py`. The only existing tests that change are the two name pins (`NAMED_GATES` in `tests/modules/workflow/application/logic/test_registry_names.py`, and `test_the_registry_names_exactly_these` in `tests/modules/workflow/application/services/test_declared_workflows_service.py`), which only gain the new names. Any other red existing test is a defect of this card's code: fix the code, never the test.
- Every existing refusal text of `docs_commit` stays byte for byte (the new `step` keyword defaults to `"commit_documents"`).
- Every existing builder of `tests/modules/workflow/application/services/docs_commit_answers.py` returns what it returns today (new parameters only with defaults that reproduce today's value).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only (what a caller can rely on), never history or implementation.
- Never loosen a guard, a gate or an existing test.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green. Ruff line length is 140.
- One commit: `workflow: the steps and gates a shortened flow needs`, with the `Plan-Hash` trailer of this plan's docs commit (read it with `git log -1 --format=%B -- docs/superpowers/plans/07-1-10-workflow-the-a2b0cf04.md`, the line `Plan-Hash: <hash>`).
- Stop a stuck test with `timeout 600 uv run pytest ...`; never `pkill`/`killall`.

## Review Focus

1. **A document git ignores, for a one-document step.** There is no partly-ignored case: an ignored plan (or spec) must be hashed, retire and backfill must run, and nothing is added or committed, `documents_committed` `False`. Pinned by `test_an_ignored_document_is_hashed_and_never_committed` (Cycle D).
2. **A one-document step where the other document does not exist on disk.** `commit_plan` must not look for a spec, `commit_spec` must not look for a plan. Every Cycle D test runs over `one_file(...)`, a `FakeFiles` holding only the one document, and asserts `fake.read` is that document alone.
3. **`run_commands` given a tuple** (what `read_phase` hands over for a `texts` argument), and given no command at all. Pinned by `test_run_commands_answers_ok_and_the_failures_detail` (a tuple and `[]`) (Cycle E).
4. **An earlier phase's result that is empty or not plain JSON** (`None`, `{}`, `""`, a `Path`, a model with `model_dump`). Must render, never be refused or crash. Pinned by `test_an_earlier_phase_result_renders_even_when_empty` and `test_an_input_naming_an_earlier_phase_renders_its_result` (Cycle B).
5. **A context key that shadows a table name** (`plan_hash` in the context while the table reads `docs_commit.plan_hash`). The table must win. Pinned by `test_a_table_name_keeps_its_table_meaning_when_the_context_has_the_key` (Cycle B).

---

## File Structure

| File | Change |
|---|---|
| `unlit/modules/workflow/application/logic/gates.py` | `_dirty_tree`, `_no_commits` (private, shared); `review_gate` uses them; new `review_commits_gate` |
| `unlit/modules/workflow/application/logic/registry_names.py` | `GATES` gains `review_commits`; module docstring restated |
| `unlit/modules/workflow/application/logic/prompt.py` | `render_prompt` renders a non-table, non-reserved context key as JSON |
| `unlit/modules/workflow/domain/errors.py` | `UntaggedDocumentsError` takes `str | None` paths, one-document wording |
| `unlit/modules/workflow/application/logic/docs_commit.py` | `PLAN_SUBJECT_TEMPLATE`, `SPEC_SUBJECT_TEMPLATE`; each refusal helper gains `step` |
| `unlit/modules/workflow/application/logic/document_paths.py` | `_DOCUMENT_INPUTS` renamed `DOCUMENT_INPUTS` |
| `unlit/modules/workflow/application/services/docs_backfill_service.py` | `documents: tuple[str, ...]` annotations |
| `unlit/modules/workflow/application/services/docs_commit_service.py` | private `_commit`; `commit_plan`, `commit_spec` |
| `unlit/modules/workflow/application/services/verify.py` | `run_commands` |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` | `registry()` gains three steps; docstring |
| `tests/modules/workflow/application/logic/test_gates.py` | two new tests |
| `tests/modules/workflow/application/logic/test_registry_names.py` | `NAMED_GATES` gains `review_commits` |
| `tests/modules/workflow/application/logic/test_prompt.py` | five new tests |
| `tests/modules/workflow/domain/test_errors.py` | two new tests |
| `tests/modules/workflow/application/services/docs_commit_answers.py` | one-document builders, `digest` parameter on three builders |
| `tests/modules/workflow/application/services/test_docs_commit_service.py` | eleven new tests |
| `tests/modules/workflow/application/services/test_verify.py` | four new tests |
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` | the name pin turns; one new test |

---

### Task 1: the steps and gates a shortened flow needs

One task, six red/green cycles, one commit (the card names one commit). Run the cycles in order: Cycle F's pins depend on A, D and E.

**Files:**
- Modify: `unlit/modules/workflow/application/logic/gates.py:116-155`
- Modify: `unlit/modules/workflow/application/logic/registry_names.py:1-2,4-15,18-29`
- Modify: `unlit/modules/workflow/application/logic/prompt.py:1-10,175-201`
- Modify: `unlit/modules/workflow/domain/errors.py:106-121`
- Modify: `unlit/modules/workflow/application/logic/docs_commit.py:13-15,54-121`
- Modify: `unlit/modules/workflow/application/logic/document_paths.py:9,28,32`
- Modify: `unlit/modules/workflow/application/services/docs_backfill_service.py:34,70`
- Modify: `unlit/modules/workflow/application/services/docs_commit_service.py` (whole file)
- Modify: `unlit/modules/workflow/application/services/verify.py` (append a method)
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py:83-95`
- Test: `tests/modules/workflow/application/logic/test_gates.py`, `tests/modules/workflow/application/logic/test_registry_names.py`, `tests/modules/workflow/application/logic/test_prompt.py`, `tests/modules/workflow/domain/test_errors.py`, `tests/modules/workflow/application/services/docs_commit_answers.py`, `tests/modules/workflow/application/services/test_docs_commit_service.py`, `tests/modules/workflow/application/services/test_verify.py`, `tests/modules/workflow/application/services/test_declared_workflows_service.py`

**Interfaces:**
- Consumes (existing): `count_of`, `_is_integer`, `_js_text`, `_field`, `_either_field` (gates.py); `_jsonable`, `_TABLE` (prompt.py); `RESERVED_CONTEXT_KEYS` (`unlit/modules/workflow/domain/gate_verdict.py`); `VerifyService.run_suite`; `DocsBackfillService.retire_stale_branch(worktree, base_branch, digest, documents)`, `.backfill(worktree, base_branch, digest)`; `StepEntry(run, args={}, texts=())`.
- Produces:
  - `review_commits_gate(review: object, branch: object, base_branch: object) -> dict[str, str] | None`
  - `GATES["review_commits"] is review_commits_gate`
  - `UntaggedDocumentsError(*, plan_hash: str, spec_path: str | None, plan_path: str | None)`
  - `PLAN_SUBJECT_TEMPLATE = "docs: add plan for {title}"`, `SPEC_SUBJECT_TEMPLATE = "docs: add spec for {title}"`
  - `DOCUMENT_INPUTS` (was `_DOCUMENT_INPUTS`)
  - `DocsCommitService.commit_plan(card_details, plan_path, worktree, base_branch) -> dict[str, object]`
  - `DocsCommitService.commit_spec(card_details, spec_path, worktree, base_branch) -> dict[str, object]`
  - `VerifyService.run_commands(step_commands, worktree, *, log_dir=None, run_id=None, card=None) -> dict[str, object]`
  - registry steps `commit_plan`, `commit_spec`, `run_commands` (`texts=("step_commands",)`)

#### Cycle A: the gate `review_commits`

- [ ] **Step 1: Write the failing gate tests**

In `tests/modules/workflow/application/logic/test_gates.py`, add `review_commits_gate` to the import from `unlit.modules.workflow.application.logic.gates` (between `review_blockers_gate` and `review_gate`; run `uv run ruff check --fix` on the file if ruff reports the import order). Then append at the end of the file:

```python
def unusable_count(text: str) -> dict[str, str]:
    return {"warn": f"review did not report a usable commit count ({text})"}


@pytest.mark.parametrize("review, verdict", [
    pytest.param({"porcelain": " M src/a.js", "commit_count": 3}, dirty("M src/a.js"), id="a dirty tree stops with its evidence"),
    pytest.param({"porcelain": "?? new.js", "commit_count": 0}, dirty("?? new.js"), id="the dirty tree is judged before the count"),
    pytest.param({"porcelain": "?? new.js"}, dirty("?? new.js"), id="the dirty tree is judged with no count at all"),
    pytest.param({"porcelain": "", "commit_count": None}, unusable_count("null"), id="a none count warns"),
    pytest.param({"porcelain": ""}, unusable_count("null"), id="a missing count warns"),
    pytest.param({"porcelain": "", "commit_count": "x"}, unusable_count("x"), id="a word count warns"),
    pytest.param({"porcelain": "", "commit_count": 2.5}, unusable_count("2.5"), id="a fractional count warns"),
    pytest.param({"porcelain": "", "commit_count": True}, unusable_count("true"), id="a true count warns"),
    pytest.param({"porcelain": "", "commit_count": math.nan}, unusable_count("NaN"), id="a nan count warns"),
    pytest.param({"porcelain": "", "commit_count": 0}, NO_COMMITS, id="zero commits stop at implement"),
    pytest.param({"porcelain": "", "commit_count": "0"}, NO_COMMITS, id="a zero from numeric text stops at implement"),
    pytest.param({"porcelain": "", "commit_count": 0.0}, NO_COMMITS, id="a whole float zero stops at implement"),
    pytest.param({"porcelain": "", "commitCount": 0}, NO_COMMITS, id="the camel case count is read too"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 0}, None, id="untagged commits pass"),
    pytest.param({"porcelain": "", "commit_count": 3}, None, id="no tagged count passes"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": "x"}, None, id="an unusable tagged count passes"),
    pytest.param({"porcelain": "", "commit_count": "3"}, None, id="numeric text passes"),
    pytest.param({"porcelain": "", "commit_count": 3, "commitCount": 0}, None, id="the snake case count wins"),
    pytest.param(None, unusable_count("null"), id="no review warns"),
    pytest.param("x", unusable_count("null"), id="a text review warns"),
    pytest.param(["x"], unusable_count("null"), id="a list review warns"),
    pytest.param(MappingProxyType({"porcelain": "", "commit_count": 1}), None, id="a read-only mapping is read"),
])
def test_review_commits_gate(review, verdict):
    assert review_commits_gate(review, BRANCH, BASE) == verdict


@pytest.mark.parametrize("review", [
    pytest.param({"porcelain": " M src/a.js", "commit_count": 3, "tagged_count": 3}, id="a dirty tree"),
    pytest.param({"porcelain": "?? new.js", "commit_count": 0, "tagged_count": 0}, id="a dirty tree with no commits"),
    pytest.param({"porcelain": "", "commit_count": 0, "tagged_count": 0}, id="no commits"),
    pytest.param({"porcelain": "", "commitCount": "0", "taggedCount": "0"}, id="no commits as camel case text"),
])
def test_review_commits_and_review_agree_on_a_dirty_tree_and_on_no_commits(review):
    verdict = review_gate(review, BRANCH, BASE)

    assert review_commits_gate(review, BRANCH, BASE) == verdict
    assert verdict is not None and "blocked" in verdict
```

(`math`, `MappingProxyType`, `BRANCH`, `BASE`, `NO_COMMITS` and `dirty` already exist in this file.)

- [ ] **Step 2: Turn the gate name pins**

In `tests/modules/workflow/application/logic/test_registry_names.py`, add `review_commits_gate,` to the import from `...logic.gates` (after `review_blockers_gate,`), and add one entry to `NAMED_GATES` after `"review": review_gate,`:

```python
    "review_commits": review_commits_gate,
```

In `tests/modules/workflow/application/services/test_declared_workflows_service.py`, in `test_the_registry_names_exactly_these`, replace the gates assertion with:

```python
    assert sorted(registry.gates) == [
        "critic_blockers", "exploration_output", "implement_blocked", "merge_completed", "plan_hash", "review",
        "review_blockers", "review_commits", "stale_branch", "step_ok", "verification", "verification_passed"]
```

(Its steps assertion turns in Cycle F.)

- [ ] **Step 3: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_gates.py tests/modules/workflow/application/logic/test_registry_names.py tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: collection ERROR `ImportError: cannot import name 'review_commits_gate'`.

- [ ] **Step 4: Add the gate**

In `unlit/modules/workflow/application/logic/gates.py`, replace the whole of `review_gate` (lines 116-155) with:

```python
def _dirty_tree(review: object) -> dict[str, str] | None:
    """The blocked verdict of a review whose ``porcelain``, as JS text and stripped, is not empty; else ``None``."""
    raw_porcelain = _field(review, "porcelain")
    porcelain = ("" if not raw_porcelain else _js_text(raw_porcelain)).strip()
    if len(porcelain) == 0:
        return None
    return {
        "blocked": "tests",
        "detail": "worktree still dirty after review, so this subtask's commit "
        "would not contain this work (nothing was pushed):\n" + porcelain,
    }


def _no_commits(branch: object, base_branch: object) -> dict[str, str]:
    """The blocked verdict of a branch with no commits on top of its base."""
    return {
        "blocked": "implement",
        "detail": f"branch {branch} has no commits on top of {base_branch} — "
        "implementation produced nothing to ship.",
    }


def review_gate(
    review: object,
    branch: object,
    base_branch: object,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the counts are unusable."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty

    raw_commit = _either_field(review, "commit_count", "commitCount")
    raw_tagged = _either_field(review, "tagged_count", "taggedCount")
    commit_count = count_of(raw_commit)
    tagged_count = count_of(raw_tagged)
    if not _is_integer(commit_count) or not _is_integer(tagged_count):
        return {
            "warn": "review did not report usable commit/trailer counts "
            f"({_js_text(raw_commit)}/{_js_text(raw_tagged)}) — Plan-Hash gate skipped"
        }
    if commit_count == 0:
        return _no_commits(branch, base_branch)
    if tagged_count < commit_count:
        return {
            "blocked": "implement",
            "detail": f"only {_js_text(tagged_count)} of {_js_text(commit_count)} "
            f"commits on {branch} carry their Plan-Hash trailer, so a future run "
            "would read this branch as stale and hard-reset it. Nothing was pushed. "
            "Do NOT re-run this subtask until the trailers are added "
            "(interactively, by a human) or the work is otherwise preserved.",
        }
    return None


def review_commits_gate(
    review: object,
    branch: object,
    base_branch: object,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the commit count is unusable; the trailer
    count is never read.

    A ``porcelain`` that is not empty once read as text and stripped is ``review_gate``'s dirty-tree verdict, whatever the
    count. Else a ``commit_count`` (or, when that is missing or ``None``, ``commitCount``) that is not a whole number is
    ``{"warn": "review did not report a usable commit count (<value>)"}``, ``<value>`` the raw field as JS text; a count
    of 0 is ``review_gate``'s no-commit verdict naming ``branch`` and ``base_branch``; any other count is ``None``. A
    ``review`` that is not a mapping has no porcelain and no count. It never raises."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty
    raw_commit = _either_field(review, "commit_count", "commitCount")
    commit_count = count_of(raw_commit)
    if not _is_integer(commit_count):
        return {"warn": f"review did not report a usable commit count ({_js_text(raw_commit)})"}
    if commit_count == 0:
        return _no_commits(branch, base_branch)
    return None
```

- [ ] **Step 5: Register the gate**

In `unlit/modules/workflow/application/logic/registry_names.py`:

Replace the module docstring (lines 1-2) with:

```python
"""The plain functions and result classes a workflow declaration may name, by name, read-only; bound methods and the
names only a checked workflow may use are not here."""
```

Add `review_commits_gate,` to the import from `...logic.gates` (after `review_blockers_gate,`), and in `GATES` add after `"review": review_gate,`:

```python
    "review_commits": review_commits_gate,
```

- [ ] **Step 6: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_gates.py tests/modules/workflow/application/logic/test_registry_names.py tests/modules/workflow/application/services/test_declared_workflows_service.py -k "not test_the_registry_names_exactly_these"`
Expected: PASS (every existing `test_review_gate` row included). `test_the_registry_names_exactly_these` stays red until Cycle F (its steps list).

#### Cycle B: an input that names an earlier phase

- [ ] **Step 7: Write the failing prompt tests**

In `tests/modules/workflow/application/logic/test_prompt.py`, add the import

```python
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
```

(after the `domain.errors` import), and append at the end of the file:

```python
TABLE_REFUSAL = (
    "is not an input this engine knows how to resolve; the fixed §7 table is: "
    "base_branch, branch, card, checks, conflict_files, explore, feedback, findings, merge_tip, parent_story, "
    "plan_hash, plan_path, protected, repo_docs, spec_path, verification"
)


def test_an_input_naming_an_earlier_phase_renders_its_result():
    lint = {"ok": False, "feedback": "verification failed: uv run lint — exit 1 — café"}
    survey = ExploreResult(
        refused=False,
        reason=None,
        summary="read engine.py",
        verification=Verification(full_suite=["uv run pytest"], typecheck="", lint=["uv run ruff check"]),
    )

    rendered = render_prompt(phase(["branch", "lint", "survey"]), context(lint=lint, survey=survey))

    assert rendered.inputs == ("branch", "lint", "survey")
    assert section(rendered, "lint") == json.dumps(lint, indent=2, ensure_ascii=False)
    assert "café" in section(rendered, "lint")
    assert section(rendered, "survey") == json.dumps(survey.model_dump(mode="json"), indent=2, ensure_ascii=False)
    assert rendered.text.endswith(f"\n## lint\n{section(rendered, 'lint')}\n\n## survey\n{section(rendered, 'survey')}\n")


@pytest.mark.parametrize("value, body", [
    pytest.param(None, "null", id="none"),
    pytest.param({}, "{}", id="an empty mapping"),
    pytest.param("", '""', id="an empty string"),
    pytest.param([Path("/repo/a.md")], '[\n  "/repo/a.md"\n]', id="a value json cannot encode renders as its string"),
])
def test_an_earlier_phase_result_renders_even_when_empty(value, body):
    assert section(render_prompt(phase(["lint"]), context(lint=value)), "lint") == body


def test_a_table_name_keeps_its_table_meaning_when_the_context_has_the_key():
    rendered = render_prompt(phase(["plan_hash"]), context(plan_hash="not-this"))

    assert section(rendered, "plan_hash") == PLAN_HASH


@pytest.mark.parametrize("name", sorted(set(RESERVED_CONTEXT_KEYS) - INPUT_NAMES))
def test_a_reserved_key_is_never_an_input(name):
    given = context(worktree="/wt", repo_dir="/repo")

    error = refusal(phase([name]), given)

    assert name in given
    assert (error.phase, error.parameter, error.reason) == ("implement", name, f"{name!r} {TABLE_REFUSAL}")


def test_an_unknown_name_absent_from_the_context_is_still_refused():
    error = refusal(phase(["lint"]), context())

    assert (error.phase, error.parameter, error.reason) == ("implement", "lint", f"'lint' {TABLE_REFUSAL}")
```

(The parametrized reserved names are `base`, `card_details`, `commands`, `parent_story_details`, `repo_dir`, `worktree`; `context()` already holds all but `worktree` and `repo_dir`.)

- [ ] **Step 8: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_prompt.py`
Expected: FAIL in `test_an_input_naming_an_earlier_phase_renders_its_result` and the four `test_an_earlier_phase_result_renders_even_when_empty` rows (`EngineError: 'lint' is not an input ...`); the reserved-key, table-precedence and unknown-name tests already pass (they pin what must not change).

- [ ] **Step 9: Teach `render_prompt` the fallback**

In `unlit/modules/workflow/application/logic/prompt.py`, add the import after the `domain.errors` import:

```python
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
```

Replace `render_prompt` (lines 175-201) with:

```python
def render_prompt(phase: PromptPhase, context: Mapping[str, Any]) -> RenderedPrompt:
    """Resolve each name of `phase.inputs` from `context`, in declared order and once each, and assemble the prompt.

    A name the table carries is resolved by the table, even when `context` also has a key of that name; a context that
    cannot supply it raises `EngineError` naming the phase and the input, and a `feedback` input with no items gives no
    section. Any other name that is a key of `context` and not one of `RESERVED_CONTEXT_KEYS` (an earlier phase's
    result) renders that key's value as JSON indented by 2, non-ASCII kept, a model as its JSON dump, a value JSON
    cannot encode as its string; `None`, `{}` and `""` render too. Any other name raises `EngineError` naming the
    phase, the input and the table.
    """
    sections: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name in phase.inputs:
        if name in seen:
            continue
        seen.add(name)
        entry = _TABLE.get(name)
        if entry is not None:
            body = entry.resolve(phase.name, name, context)
        elif name in context and name not in RESERVED_CONTEXT_KEYS:
            body = json.dumps(_jsonable(context[name]), indent=2, ensure_ascii=False, default=str)
        else:
            raise EngineError(
                f"{name!r} is not an input this engine knows how to resolve; the fixed "
                f"§7 table is: {', '.join(sorted(_TABLE))}",
                phase=phase.name,
                parameter=name,
            )
        if body is None:
            continue
        sections.append((name, body))
    head = f"# phase: {phase.name}\n# role: {phase.role}\n"
    text = head + "".join(f"\n## {name}\n{body}\n" for name, body in sections)
    return RenderedPrompt(phase=phase.name, text=text, sections=tuple(sections))
```

`INPUT_NAMES`, `INPUT_PRODUCERS` and `_TABLE` stay as they are.

- [ ] **Step 10: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_prompt.py`
Expected: PASS, `test_an_unknown_input_name_names_the_phase_the_input_and_the_table` included and untouched.

#### Cycle C: `UntaggedDocumentsError` for one document

- [ ] **Step 11: Write the failing error tests**

In `tests/modules/workflow/domain/test_errors.py`, directly after `test_untagged_documents_carry_the_hash_and_both_paths`, add:

```python
@pytest.mark.parametrize("paths, document", [
    pytest.param(dict(spec_path=SPEC_DOC, plan_path=None), SPEC_DOC, id="the spec alone"),
    pytest.param(dict(spec_path=None, plan_path=PLAN_DOC), PLAN_DOC, id="the plan alone"),
])
def test_untagged_documents_names_the_one_document(paths, document):
    error = UntaggedDocumentsError(plan_hash="569a1c8b", **paths)

    assert (error.plan_hash, error.spec_path, error.plan_path) == ("569a1c8b", paths["spec_path"], paths["plan_path"])
    assert str(error) == (
        f"{document} has nothing to commit, but no commit on this branch carries the trailer Plan-Hash: 569a1c8b. The "
        "document is tracked and untagged, so a resumed run would read it as debris. Commit it with the trailer, or remove "
        "it, by hand."
    )
    assert isinstance(error, RuntimeError)


def test_untagged_documents_refuses_neither_document():
    with pytest.raises(ValueError, match="got neither") as raised:
        UntaggedDocumentsError(plan_hash="569a1c8b", spec_path=None, plan_path=None)

    assert str(raised.value) == "UntaggedDocumentsError needs a spec_path, a plan_path or both, got neither"
```

- [ ] **Step 12: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py`
Expected: FAIL: the one-document rows give the two-document text (`docs/... and None have nothing to commit`), and the neither row raises nothing.

- [ ] **Step 13: Change the error**

In `unlit/modules/workflow/domain/errors.py`, replace the class `UntaggedDocumentsError` (lines 106-121) with:

```python
class UntaggedDocumentsError(RuntimeError):
    """The documents are committed, but no commit on the branch carries their hash.

    `plan_hash`, `spec_path` and `plan_path` are as given; at least one path is a `str`, and both `None` is a
    `ValueError`. `str()` names the hash and the one or two documents, and says they must be committed with the trailer,
    or removed, by hand.
    """

    def __init__(self, *, plan_hash: str, spec_path: str | None, plan_path: str | None) -> None:
        if spec_path is None and plan_path is None:
            raise ValueError("UntaggedDocumentsError needs a spec_path, a plan_path or both, got neither")
        self.plan_hash = plan_hash
        self.spec_path = spec_path
        self.plan_path = plan_path
        if spec_path is not None and plan_path is not None:
            message = (
                f"{spec_path} and {plan_path} have nothing to commit, but no commit on this branch carries the trailer "
                f"Plan-Hash: {plan_hash}. The documents are tracked and untagged, so a resumed run would read them as debris. "
                "Commit them with the trailer, or remove them, by hand."
            )
        else:
            document = plan_path if spec_path is None else spec_path
            message = (
                f"{document} has nothing to commit, but no commit on this branch carries the trailer "
                f"Plan-Hash: {plan_hash}. The document is tracked and untagged, so a resumed run would read it as debris. "
                "Commit it with the trailer, or remove it, by hand."
            )
        super().__init__(message)
```

- [ ] **Step 14: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py`
Expected: PASS, `test_untagged_documents_carry_the_hash_and_both_paths` untouched.

#### Cycle D: `commit_plan` and `commit_spec`

- [ ] **Step 15: Add the one-document builders to the answers module**

In `tests/modules/workflow/application/services/docs_commit_answers.py`:

Replace the first line of the module docstring, `"""What \`DocsCommitService.commit_documents\` is given and what git answers it, as \`FakeGitPort\` scripts: the usual`, with `"""What the steps of \`DocsCommitService\` are given and what git answers them, as \`FakeGitPort\` scripts: the usual` (the rest of the docstring stays).

After `STAGED_BOTH = f"{PLAN}\n{SPEC}\n"` (line 21) add:

```python
PLAN_SUBJECT = f"docs: add plan for {TITLE}"
SPEC_SUBJECT = f"docs: add spec for {TITLE}"
SPEC_DIGEST = "569a1c8b"
EDITED_SPEC_BODY = "# spec\n\nthe design, revised.\n"
EDITED_SPEC_DIGEST = "44610932"
```

(`569a1c8b` is the first 8 hex of SHA-256 of `SPEC_BODY`, `44610932` of `EDITED_SPEC_BODY`; `DIGEST` `28140e8b` is the plan's.)

After the function `commit` (line 62) add:

```python
def one_file(path: str, body: str, worktree: str = WT) -> FakeFiles:
    """A `FakeFiles` with the folder `worktree` and the one document `path` (`body` its text) under it."""
    root = Path(worktree)
    return FakeFiles(files={root / path: body}, folders=[root])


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
```

Replace the functions `drafted`, `backfilled_calls` and `drafted_calls` (lines 236-257) with these, which only gain a `digest` parameter defaulting to `DIGEST`:

```python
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
```

- [ ] **Step 16: Write the failing docs-commit tests**

In `tests/modules/workflow/application/services/test_docs_commit_service.py`:

Add `import hashlib` at the top (before `import re`). Add these names to the existing import from `tests.modules.workflow.application.services.docs_commit_answers`: `EDITED_SPEC_BODY`, `EDITED_SPEC_DIGEST`, `PLAN_BODY`, `PLAN_SUBJECT`, `SPEC_BODY`, `SPEC_DIGEST`, `SPEC_SUBJECT`, `add_one`, `commit_one`, `dirty_one`, `one_file`, `staged_one`; then run `uv run ruff check --fix tests/modules/workflow/application/services/test_docs_commit_service.py` to sort the block. Append at the end of the file:

```python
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
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
                       COMMIT_PLAN: ""})
    fake = one_file(PLAN, PLAN_BODY)

    outcome = service(git, fake).commit_plan(**PLAN_ARGS)

    assert (outcome, list(outcome)) == (RESULT, KEYS)
    assert git.calls == [list(argv) for argv in [ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]
    assert fake.read == [Path(WT) / PLAN]


def test_commit_plan_twice_commits_once():
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **on_main(TIP), add_one(PLAN): "",
                       staged_one(PLAN): [f"{PLAN}\n", ""], COMMIT_PLAN: "",
                       log(): f"{PLAN_SUBJECT}\n\nPlan-Hash: {DIGEST}\n\nbase\n\n"})
    step = service(git, one_file(PLAN, PLAN_BODY))

    first = step.commit_plan(**PLAN_ARGS)
    second = step.commit_plan(**PLAN_ARGS)

    assert (first, second) == (RESULT, RESULT)
    assert git.calls == [list(argv) for argv in [
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), COMMIT_PLAN,
        ignore(PLAN), *PROBES, add_one(PLAN), staged_one(PLAN), log(),
    ]]


def test_commit_plan_backfills_the_branch():
    git = FakeGitPort({ignore(PLAN): not_ignored(PLAN), **drafted(), add_one(PLAN): "", staged_one(PLAN): f"{PLAN}\n",
                       COMMIT_PLAN: ""})

    outcome = service(git, one_file(PLAN, PLAN_BODY)).commit_plan(**PLAN_ARGS)

    assert outcome == {"plan_hash": DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert git.calls == [list(argv) for argv in [ignore(PLAN), *drafted_calls(), add_one(PLAN), staged_one(PLAN), COMMIT_PLAN]]


def test_commit_spec_commits_the_spec_alone_under_the_specs_hash():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n",
                       COMMIT_SPEC: ""})
    fake = one_file(SPEC, SPEC_BODY)

    outcome = service(git, fake).commit_spec(**SPEC_ARGS)

    assert SPEC_DIGEST == hashlib.sha256(SPEC_BODY.encode("utf-8")).hexdigest()[:8]
    assert (outcome, list(outcome)) == (SPEC_RESULT, KEYS)
    assert git.calls == [list(argv) for argv in [ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert fake.read == [Path(WT) / SPEC]


def test_commit_spec_twice_commits_once():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **on_main(TIP), add_one(SPEC): "",
                       staged_one(SPEC): [f"{SPEC}\n", ""], COMMIT_SPEC: "",
                       log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"})
    step = service(git, one_file(SPEC, SPEC_BODY))

    first = step.commit_spec(**SPEC_ARGS)
    second = step.commit_spec(**SPEC_ARGS)

    assert (first, second) == (SPEC_RESULT, SPEC_RESULT)
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), COMMIT_SPEC,
        ignore(SPEC), *PROBES, add_one(SPEC), staged_one(SPEC), log(),
    ]]


def test_commit_spec_backfills_the_branch():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC), **drafted(digest=SPEC_DIGEST), add_one(SPEC): "",
                       staged_one(SPEC): f"{SPEC}\n", COMMIT_SPEC: ""})
    scratch = FakeScratch()
    step = DocsCommitService(git, one_file(SPEC, SPEC_BODY), DocsBackfillService(git, scratch, FakeClock(NOW)))

    outcome = step.commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": SPEC_DIGEST, "backfilled": [A, C], "documents_committed": True}
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *drafted_calls(digest=SPEC_DIGEST), add_one(SPEC), staged_one(SPEC), COMMIT_SPEC]]
    assert [f"Plan-Hash: {SPEC_DIGEST}" in text.decode("utf-8") for text in scratch.written] == [True, False, True]


def test_a_spec_edited_after_its_commit_makes_the_branch_stale():
    commit_edited = commit_one(SPEC, EDITED_SPEC_DIGEST, SPEC_SUBJECT)
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC),
                       **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
                       head_tip(): [f"{OLD}\n", f"{BASE}\n"], ordered(BASE, ["^main"]): "", dirty_one(SPEC): "",
                       under_head(): f"{TASK}\n", preserve(STALE, OLD): "", reset("main"): "",
                       saved(SPEC): f"{blob_of(SPEC)}\n", **{argv: "" for argv in restored(SPEC)},
                       add_one(SPEC): "", staged_one(SPEC): f"{SPEC}\n", commit_edited: ""})

    outcome = service(git, one_file(SPEC, EDITED_SPEC_BODY)).commit_spec(**SPEC_ARGS)

    assert outcome == {"plan_hash": EDITED_SPEC_DIGEST, "backfilled": [], "documents_committed": True, "preserved_ref": STALE}
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), dirty_one(SPEC), under_head(), head_tip(), preserve(STALE, OLD),
        resolves("origin/main"), saved(SPEC), reset("main"), *restored(SPEC), *backfill_probes(BASE),
        add_one(SPEC), staged_one(SPEC), commit_edited,
    ]]


def test_an_unedited_spec_keeps_its_branch():
    git = FakeGitPort({ignore(SPEC): not_ignored(SPEC),
                       **on_task(OLD, f"{OLD} {BASE}\n", "", {OLD: old(f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n")}),
                       add_one(SPEC): "", staged_one(SPEC): "", log(): f"{SPEC_SUBJECT}\n\nPlan-Hash: {SPEC_DIGEST}\n\nbase\n\n"})

    outcome = service(git, one_file(SPEC, SPEC_BODY)).commit_spec(**SPEC_ARGS)

    assert outcome == SPEC_RESULT
    assert git.calls == [list(argv) for argv in [
        ignore(SPEC), *retire_probes(), cat(OLD), *backfill_probes(OLD), add_one(SPEC), staged_one(SPEC), log()]]


def test_commit_spec_refuses_a_missing_spec_naming_itself():
    fake = one_file(PLAN, PLAN_BODY)
    git = FakeGitPort()

    with pytest.raises(ValueError, match="cannot find the spec_path document") as raised:
        service(git, fake).commit_spec(**SPEC_ARGS)

    assert str(raised.value) == (
        f"docs_commit.commit_spec cannot find the spec_path document at '/abs/wt/{SPEC}'; the `spec` phase was supposed to "
        "write it"
    )
    assert (git.calls, fake.read) == ([], [])


@pytest.mark.parametrize("method, overrides, message", [
    pytest.param("commit_plan", dict(plan_path="docs/superpowers/plans/absent.md"),
                 "docs_commit.commit_plan cannot find the plan_path document at '/abs/wt/docs/superpowers/plans/absent.md'; "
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
    pytest.param("commit_spec", dict(worktree="/nonexistent/wt"),
                 "docs_commit.commit_spec needs an existing absolute worktree directory, got '/nonexistent/wt'",
                 id="spec missing worktree"),
    pytest.param("commit_plan", dict(card_details=SimpleNamespace(title="  ")),
                 "docs_commit.commit_plan needs card_details carrying a non-blank title for the commit subject, got "
                 "namespace(title='  ')", id="plan blank title"),
    pytest.param("commit_spec", dict(base_branch=""), "docs_commit.commit_spec needs a non-empty base_branch, got ''",
                 id="spec empty base"),
    pytest.param("commit_plan", dict(plan_path="../escape.md"),
                 "docs_commit.commit_plan refuses plan_path '/abs/wt/../escape.md': it resolves to '/abs/escape.md', which "
                 "is outside the worktree '/abs/wt'", id="plan escaping by dot-dot"),
])
def test_the_one_document_steps_refuse_naming_themselves(method, overrides, message):
    fake = files()
    git = FakeGitPort()

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        getattr(service(git, fake), method)(**{**one_step_args(method), **overrides})

    assert (type(raised.value), str(raised.value)) == (ValueError, message)
    assert (git.calls, fake.read) == ([], [])


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_commit_spec_with_nothing_to_commit_and_no_tagged_commit_is_untagged(method, path, body, digest, paths):
    git = FakeGitPort({ignore(path): not_ignored(path), **on_main(TIP), add_one(path): "", staged_one(path): "",
                       log(): "docs: by hand\n\nPlan-Hash: 0123abcd\n\n"})

    with pytest.raises(UntaggedDocumentsError) as raised:
        getattr(service(git, one_file(path, body)), method)(**one_step_args(method))

    assert shape(raised.value) == shape(UntaggedDocumentsError(plan_hash=digest, **paths))
    assert git.calls == [list(argv) for argv in [ignore(path), *PROBES, add_one(path), staged_one(path), log()]]


@pytest.mark.parametrize("method, path, body, digest, paths", ONE_DOCUMENT)
def test_an_ignored_document_is_hashed_and_never_committed(method, path, body, digest, paths):
    git = FakeGitPort({ignore(path): "", **on_main(TIP)})

    outcome = getattr(service(git, one_file(path, body)), method)(**one_step_args(method))

    assert outcome == {"plan_hash": digest, "backfilled": [], "documents_committed": False}
    assert git.calls == [list(argv) for argv in [ignore(path), *PROBES]]
```

- [ ] **Step 17: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py`
Expected: the new tests FAIL with `AttributeError: 'DocsCommitService' object has no attribute 'commit_plan'` (or `commit_spec`); every existing test PASSES (the answer builders still return today's values).

- [ ] **Step 18: Give the refusal helpers a step name and add the two subjects**

In `unlit/modules/workflow/application/logic/docs_commit.py`, after the `SUBJECT_TEMPLATE` docstring (line 120) add:

```python

PLAN_SUBJECT_TEMPLATE = "docs: add plan for {title}"
"""The subject of the commit that adds a plan with no spec; `{title}` is the card's title as given."""

SPEC_SUBJECT_TEMPLATE = "docs: add spec for {title}"
"""The subject of the commit that adds a spec with no plan; `{title}` is the card's title as given."""
```

Replace the functions `required_relative_path`, `not_a_worktree`, `required_worktree`, `required_title`, `required_base_branch`, `required_inside` and `missing_document` (lines 54-121 of the original file) with:

```python
def required_relative_path(value: object, field: str, *, step: str = "commit_documents") -> str:
    """`value` as stripped text when it is a `str` or `Path` naming a non-empty relative path; otherwise a `ValueError`
    starting `docs_commit.<step>` and naming `field` and the value."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.{step} needs a path string for {field}, got {value!r}")
    text = str(value).strip()
    if text == "":
        raise ValueError(f"docs_commit.{step} needs a non-empty {field}, got {value!r}")
    if Path(text).is_absolute():
        raise ValueError(
            f"docs_commit.{step} needs a worktree-relative {field}, but {text!r} is absolute; "
            "`git add --` would stage a file outside the run"
        )
    return text


def not_a_worktree(value: object, *, step: str = "commit_documents") -> ValueError:
    """The error, starting `docs_commit.<step>`, that refuses `value` as the worktree: not an existing absolute
    directory."""
    return ValueError(f"docs_commit.{step} needs an existing absolute worktree directory, got {value!r}")


def required_worktree(value: object, *, step: str = "commit_documents") -> str:
    """`value` as stripped text when it is a `str` or `Path` naming an absolute path; otherwise a `ValueError` starting
    `docs_commit.<step>`. Whether the folder exists is the caller's question."""
    if not isinstance(value, (str, Path)):
        raise ValueError(f"docs_commit.{step} needs an absolute worktree path, got {value!r}")
    text = str(value).strip()
    if text == "" or not Path(text).is_absolute():
        raise not_a_worktree(value, step=step)
    return text


def required_title(card_details: object, *, step: str = "commit_documents") -> str:
    """The `title` attribute of `card_details`, as given and not stripped, when it is a non-blank `str`; otherwise a
    `ValueError` starting `docs_commit.<step>`. `None`, a mapping or an object with no `title` is refused, never an
    `AttributeError`."""
    title = getattr(card_details, "title", None)
    if not isinstance(title, str) or title.strip() == "":
        raise ValueError(
            f"docs_commit.{step} needs card_details carrying a non-blank title for the commit subject, "
            f"got {card_details!r}"
        )
    return title


def required_base_branch(value: object, *, step: str = "commit_documents") -> str:
    """`value` stripped when it is a non-blank `str`; otherwise a `ValueError` starting `docs_commit.<step>`."""
    if not isinstance(value, str) or value.strip() == "":
        raise ValueError(f"docs_commit.{step} needs a non-empty base_branch, got {value!r}")
    return value.strip()


def required_inside(
    root: str, candidate: Path, real_root: Path, real_candidate: Path, field: str, *, step: str = "commit_documents",
) -> Path:
    """`real_candidate` when it is `real_root` or lies under it; otherwise a `ValueError` starting `docs_commit.<step>`
    and naming `field`, `candidate`, `real_candidate` and `root`. The real paths are the caller's."""
    if real_root != real_candidate and real_root not in real_candidate.parents:
        raise ValueError(
            f"docs_commit.{step} refuses {field} {str(candidate)!r}: it resolves to {str(real_candidate)!r}, "
            f"which is outside the worktree {root!r}"
        )
    return real_candidate


def missing_document(field: str, path: Path, *, step: str = "commit_documents") -> ValueError:
    """The error, starting `docs_commit.<step>`, that says no document named by `field` is at `path`, and which phase
    should have written it."""
    return ValueError(
        f"docs_commit.{step} cannot find the {field} document at {str(path)!r}; "
        f"the `{field.removesuffix('_path')}` phase was supposed to write it"
    )
```

- [ ] **Step 19: Widen the backfill's `documents` and make `DOCUMENT_INPUTS` public**

In `unlit/modules/workflow/application/services/docs_backfill_service.py`, change the two annotations `documents: tuple[str, str]` to `documents: tuple[str, ...]`: in `def retire_stale_branch(self, worktree: str, base_branch: str, digest: str, documents: tuple[str, ...]) -> str | None:` (line 34) and in `def _saved(self, worktree: str, documents: tuple[str, ...]) -> list[tuple[str, str]]:` (line 70). Nothing else changes.

In `unlit/modules/workflow/application/logic/document_paths.py`, rename `_DOCUMENT_INPUTS` to `DOCUMENT_INPUTS` at its three places (lines 9, 28, 32); its value and docstring stay.

- [ ] **Step 20: Rewrite `DocsCommitService` over one private method**

Replace the whole of `unlit/modules/workflow/application/services/docs_commit_service.py` with:

```python
from pathlib import Path

from unlit.modules.workflow.application.logic.docs_commit import (
    PLAN_SUBJECT_TEMPLATE,
    SPEC_SUBJECT_TEMPLATE,
    SUBJECT_TEMPLATE,
    TRAILER_PREFIX,
    branch_carries,
    missing_document,
    not_a_worktree,
    plan_hash,
    required_base_branch,
    required_inside,
    required_relative_path,
    required_title,
    required_worktree,
)
from unlit.modules.workflow.application.ports.files import Files
from unlit.modules.workflow.application.ports.git import GitPort
from unlit.modules.workflow.application.services.docs_backfill_service import DocsBackfillService
from unlit.modules.workflow.domain.errors import GitError, PartlyIgnoredDocumentsError, UntaggedDocumentsError


class DocsCommitService:
    """Commits a task's documents in its worktree, the spec and the plan or either alone, tagged with one document's
    hash."""

    def __init__(self, git: GitPort, files: Files, backfill: DocsBackfillService) -> None:
        self._git = git
        self._files = files
        self._backfill = backfill

    def commit_documents(
        self, card_details: object, spec_path: object, plan_path: object, worktree: object, base_branch: object,
    ) -> dict[str, object]:
        """Commit the spec and the plan at `spec_path` and `plan_path`, relative to `worktree`, under the subject
        `docs: add spec and plan for <title>` and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash.

        Returns `plan_hash` (the hash of the plan's bytes on disk), `backfilled` (the pre-rewrite shas of the commits of
        the task branch that gained the trailer, oldest first) and `documents_committed`: `False` when git ignores both
        documents, which are then hashed but never added or committed; `True` when they are committed, or already
        committed under a commit carrying this hash. A fourth key, `preserved_ref`, is present only when a branch whose
        commits all belong to an older plan was preserved under that ref and recreated at its base. Only the two
        documents are committed; anything else in the index stays staged.

        A bad argument, a worktree that is no existing absolute folder, a document outside the worktree or missing, is a
        `ValueError` before any git command and before any file is read; a plan that cannot be read raises its `OSError`
        before any git command. `PartlyIgnoredDocumentsError` when git ignores exactly one document, before anything is
        written; `SharedStaleBranchError` when a branch of an older plan holds another branch's commits, before anything is
        reset or committed; `UntaggedDocumentsError` when tracked documents have nothing to commit and no commit on the branch
        carries the hash. Any other `GitError` propagates as it is."""
        return self._commit(
            card_details, (("spec_path", spec_path), ("plan_path", plan_path)), "plan_path", worktree, base_branch,
            SUBJECT_TEMPLATE, "commit_documents",
        )

    def commit_plan(self, card_details: object, plan_path: object, worktree: object, base_branch: object) -> dict[str, object]:
        """Commit the plan alone at `plan_path`, relative to `worktree`, under the subject `docs: add plan for <title>`
        and the trailer `Plan-Hash: <hash>`, `<hash>` being the plan file's hash; no spec is read or committed.

        Returns what `commit_documents` returns, for the one document: `plan_hash` (the plan's hash), `backfilled`,
        `documents_committed` (`False` when git ignores the plan, which is then hashed but never added or committed) and
        `preserved_ref` only when a branch of an older hash was retired. Its refusals are those of `commit_documents`, in
        its order, every `ValueError` starting `docs_commit.commit_plan`; there is no partly-ignored case, and
        `UntaggedDocumentsError` carries `spec_path` `None`."""
        return self._commit(
            card_details, (("plan_path", plan_path),), "plan_path", worktree, base_branch, PLAN_SUBJECT_TEMPLATE, "commit_plan",
        )

    def commit_spec(self, card_details: object, spec_path: object, worktree: object, base_branch: object) -> dict[str, object]:
        """Commit the spec alone at `spec_path`, relative to `worktree`, under the subject `docs: add spec for <title>`
        and the trailer `Plan-Hash: <hash>`, `<hash>` being the spec file's hash; no plan is read or committed.

        Returns what `commit_documents` returns, for the one document: `plan_hash` (the spec's hash: what is stamped by
        the backfill and compared when a branch is retired), `backfilled`, `documents_committed` (`False` when git
        ignores the spec, which is then hashed but never added or committed) and `preserved_ref` only when a branch of
        an older hash was retired. Its refusals are those of `commit_documents`, in its order, every `ValueError`
        starting `docs_commit.commit_spec`; there is no partly-ignored case, and `UntaggedDocumentsError` carries
        `plan_path` `None`."""
        return self._commit(
            card_details, (("spec_path", spec_path),), "spec_path", worktree, base_branch, SPEC_SUBJECT_TEMPLATE, "commit_spec",
        )

    def _commit(
        self,
        card_details: object,
        documents: tuple[tuple[str, object], ...],
        hashed: str,
        worktree: object,
        base_branch: object,
        template: str,
        step: str,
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

        digest = plan_hash(self._files.read_bytes(located[hashed]))
        paths = tuple(relative.values())
        flags = [(path, self._ignored(root, path)) for path in paths]
        ignored = [path for path, flag in flags if flag]
        tracked = [path for path, flag in flags if not flag]
        if ignored and tracked:
            raise PartlyIgnoredDocumentsError(ignored=ignored[0], tracked=tracked[0])
        preserved = self._backfill.retire_stale_branch(root, base, digest, paths)
        backfilled = self._backfill.backfill(root, base, digest)
        kept: dict[str, object] = {} if preserved is None else {"preserved_ref": preserved}
        if not tracked:
            return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": False, **kept}

        self._git.run(["-C", root, "add", "--", *paths])
        staged = self._git.run(["-C", root, "diff", "--cached", "--name-only", "--", *paths])
        if staged.strip() == "":
            if branch_carries(self._log(root), digest):
                return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}
            raise UntaggedDocumentsError(
                plan_hash=digest, spec_path=relative.get("spec_path"), plan_path=relative.get("plan_path"),
            )
        self._git.run([
            "-C", root, "commit", "-m", template.format(title=title), "-m", f"{TRAILER_PREFIX}{digest}", "--", *paths,
        ])
        return {"plan_hash": digest, "backfilled": backfilled, "documents_committed": True, **kept}

    def _ignored(self, root: str, path: str) -> bool:
        try:
            self._git.run(["-C", root, "check-ignore", "-q", "--", path])
        except GitError as error:
            if error.exit_code == 1:
                return False
            raise
        return True

    def _log(self, root: str) -> str:
        try:
            return self._git.run(["-C", root, "log", "--format=%B"])
        except GitError:
            return ""
```

Why it keeps `commit_documents` byte for byte: the documents are checked spec then plan as before; both `check-ignore`s run before the comparison; for two documents `ignored[0]`/`tracked[0]` are exactly today's `(spec, plan) if spec_ignored else (plan, spec)`; every argv names `spec, plan` in that order; the subject is `SUBJECT_TEMPLATE` and every text starts `docs_commit.commit_documents`.

- [ ] **Step 21: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_docs_commit_service.py tests/modules/workflow/application/services/test_docs_commit_replay.py tests/modules/workflow/application/logic tests/modules/workflow/domain/test_errors.py`
Expected: PASS, every existing `test_commit_documents` row and the replay untouched.

#### Cycle E: `run_commands`

- [ ] **Step 22: Write the failing verify tests**

In `tests/modules/workflow/application/services/test_verify.py`, add the import (after the `domain.command_result` import):

```python
from unlit.modules.workflow.domain.errors import VerifyError
```

and append at the end of the file (add `import re` to the standard-library imports at the top if it is not there):

```python
RED = CommandResult(1, "ok so far\n", "lint: 2 errors\n")


def test_run_commands_answers_ok_and_the_failures_detail():
    runner = FakeCommandRunner([(["lint"], RED), ([], GREEN)], directories=[WT])
    logs = FakeSuiteLogs([LOGS])
    service = VerifyService(runner, logs)

    passed = service.run_commands(("uv run pytest",), WT, run_id="run-1", card="card-1")
    nothing = service.run_commands([], WT)
    failed = service.run_commands(["uv run pytest", "uv run lint", "uv run never"], WT, log_dir=LOGS)

    assert (passed, list(passed)) == ({"ok": True, "feedback": ""}, ["ok", "feedback"])
    assert nothing == {"ok": True, "feedback": ""}
    assert (failed, list(failed)) == (
        {"ok": False, "feedback": "verification failed: uv run lint — exit 1 — lint: 2 errors"}, ["ok", "feedback"])
    assert runner.calls == [
        (["uv", "run", "pytest"], WT, {"UNLIT_RUN_ID": "run-1", "UNLIT_CARD_ID": "card-1"}),
        (["uv", "run", "pytest"], WT, None),
        (["uv", "run", "lint"], WT, None),
    ]
    assert logs.files == {
        LOGS / "stdout.log": "==> uv run pytest (exit 0)\nfine\n==> uv run lint (exit 1)\nok so far\n",
        LOGS / "stderr.log": "==> uv run pytest (exit 0)\n==> uv run lint (exit 1)\nlint: 2 errors\n",
    }


def test_run_commands_never_runs_explores_commands():
    parameters = list(inspect.signature(VerifyService.run_commands).parameters)
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])

    answer = VerifyService(runner, FakeSuiteLogs()).run_commands(["uv run lint"], WT)

    assert parameters == ["self", "step_commands", "worktree", "log_dir", "run_id", "card"]
    assert runner.resolved == []
    assert [call[0] for call in runner.calls] == [["uv", "run", "lint"]]
    assert answer == {"ok": True, "feedback": ""}


@pytest.mark.parametrize("commands, worktree, message", [
    pytest.param(["uv run lint"], "relative/wt", "verify.run_suite needs an existing absolute worktree directory, got 'relative/wt'",
                 id="a relative worktree"),
    pytest.param(["uv run lint"], None, "verify.run_suite needs an absolute worktree path, got None", id="no worktree"),
    pytest.param("uv run lint", WT, "verify.run_suite needs a sequence of commands, got 'uv run lint'", id="a string of commands"),
])
def test_run_commands_refuses_before_anything_runs(commands, worktree, message):
    runner = FakeCommandRunner([([], GREEN)], directories=[WT])

    with pytest.raises(ValueError, match=re.escape(message)) as raised:
        VerifyService(runner, FakeSuiteLogs()).run_commands(commands, worktree)

    assert str(raised.value) == message
    assert runner.calls == []


def test_run_commands_raises_verify_error_for_a_program_that_cannot_start():
    missing = FileNotFoundError(2, "No such file or directory", "nosuch")
    runner = FakeCommandRunner([(["nosuch"], missing)], directories=[WT])

    with pytest.raises(VerifyError) as raised:
        VerifyService(runner, FakeSuiteLogs()).run_commands(["nosuch --flag"], WT)

    assert raised.value.argv == ["nosuch", "--flag"]
    assert raised.value.__cause__ is missing
```

- [ ] **Step 23: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_verify.py`
Expected: the new tests FAIL with `AttributeError: ... 'run_commands'`.

- [ ] **Step 24: Add `run_commands`**

In `unlit/modules/workflow/application/services/verify.py`, append inside `VerifyService`, after `run_suite`:

```python

    def run_commands(
        self,
        step_commands: object,
        worktree: object,
        *,
        log_dir: Path | None = None,
        run_id: str | None = None,
        card: str | None = None,
    ) -> dict[str, object]:
        """Run `step_commands` in `worktree` exactly as `run_suite` runs the card's commands, and never an Explore
        command, then answer `{"ok", "feedback"}` (exactly those keys, in that order).

        `ok` is whether every command exited 0, `True` when there was none to run; `feedback` is `""` then, else
        `run_suite`'s `detail` for the command that failed, the commands after it not run. A list or a tuple of commands
        is accepted. The logs under `log_dir`, the `UNLIT_RUN_ID` and `UNLIT_CARD_ID` overlay and the refusals are
        `run_suite`'s: a bad `worktree` or a malformed `step_commands` is a `ValueError` before anything runs, and a
        command that cannot be started is `VerifyError`."""
        report = self.run_suite(step_commands, worktree, None, log_dir=log_dir, run_id=run_id, card=card)
        return {"ok": report["passed"], "feedback": report["detail"]}
```

- [ ] **Step 25: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_verify.py tests/modules/workflow/application/services/test_verify_replay.py`
Expected: PASS.

#### Cycle F: the registry steps

- [ ] **Step 26: Turn the step pin and write the failing registry test**

In `tests/modules/workflow/application/services/test_declared_workflows_service.py`, in `test_the_registry_names_exactly_these`, replace the steps assertion with:

```python
    assert sorted(registry.steps) == [
        "commit_documents", "commit_plan", "commit_spec", "ensure_worktree", "find_validated_plan", "mark_validated",
        "run_commands", "run_suite", "set_card_status"]
```

Add `review_commits_gate` to the import from `unlit.modules.workflow.application.logic.gates` (it becomes `from unlit.modules.workflow.application.logic.gates import plan_hash_gate_adapter, review_commits_gate`), and append after `test_with_a_checker_the_registry_also_names_the_check_phases`:

```python
def test_the_registry_names_the_words_a_shortened_flow_needs_and_no_bundled_workflow_uses_them():
    built = declared()
    for registry in (built.service.registry(), built.service.registry(checked=True)):
        assert registry.steps["commit_plan"] == StepEntry(built.docs_commit.commit_plan)
        assert registry.steps["commit_spec"] == StepEntry(built.docs_commit.commit_spec)
        assert registry.steps["run_commands"] == StepEntry(built.verify.run_commands, texts=("step_commands",))
        assert registry.gates["review_commits"] is review_commits_gate
        assert {name: entry.texts for name, entry in registry.steps.items() if entry.texts} == {"run_commands": ("step_commands",)}
    new_runs = (built.docs_commit.commit_plan, built.docs_commit.commit_spec, built.verify.run_commands)
    phases = built.service.task(1).phases + built.service.integrate().phases + built.service.task().phases
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.run in new_runs] == []
    assert [phase.name for phase in phases if review_commits_gate in phase.gates] == []
```

- [ ] **Step 27: Run them and see them fail**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: FAIL in `test_the_registry_names_exactly_these` (steps list) and the new test (`KeyError: 'commit_plan'`).

- [ ] **Step 28: Register the steps**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, replace the docstring and the `steps` dict of `registry` (lines 84-95) with:

```python
        """The words a declaration may use and the code each stands for, bound to the held services: every word `task()`
        and `integrate()` use, with the very code they use, and the steps `commit_plan`, `commit_spec` and
        `run_commands` (whose `step_commands` a declaration sets as a list of texts) and the gate `review_commits`, which
        no bundled workflow uses; with `checked`, also the step `run_check`, the gates `no_findings`,
        `protected_untouched`, `fix_committed`, the predicate `check_is_clean` and the result `fix` of `task(max_fixes)`.
        Each call returns a new `Registry` with new tables; two calls with the same `checked` compare equal."""
        steps = {
            "ensure_worktree": StepEntry(self._worktree.ensure, {"fast_forward": (True, False)}),
            "set_card_status": StepEntry(self._rollup.set_status, {"status": ("in_progress", "done")}),
            "find_validated_plan": StepEntry(self._plan_check.find_validated_plan),
            "mark_validated": StepEntry(self._plan_check.mark_validated),
            "commit_documents": StepEntry(self._docs_commit.commit_documents),
            "commit_plan": StepEntry(self._docs_commit.commit_plan),
            "commit_spec": StepEntry(self._docs_commit.commit_spec),
            "run_suite": StepEntry(self._verify.run_suite),
            "run_commands": StepEntry(self._verify.run_commands, texts=("step_commands",)),
        }
```

The rest of `registry()` (gates, predicates, results, `checked`) stays.

- [ ] **Step 29: Run them and see them pass**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/logic/test_registry_names.py`
Expected: PASS, the digest tests (`test_the_bundled_task_and_integrate_have_the_digests_they_had_as_literals`, `test_the_checked_task_keeps_its_digests`) included.

#### Gates and commit

- [ ] **Step 30: Run the three gates**

Run each, all must be green:

```bash
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

If `ruff` reports `I001` (import order) in a file you edited, run `uv run ruff check --fix <file>` and re-run. If `xarch` reports a guard, fix the code, never the guard.

- [ ] **Step 31: Check what must not change**

Run:

```bash
git status --short
git diff --stat -- unlit/modules/workflow/adapters/bundles/ unlit/bootstrap/ tests/scenario/ tests/git/
grep -rn "^\s*#" unlit/modules/workflow/application/logic/gates.py unlit/modules/workflow/application/logic/prompt.py \
  unlit/modules/workflow/application/logic/docs_commit.py unlit/modules/workflow/application/services/docs_commit_service.py \
  unlit/modules/workflow/application/services/verify.py unlit/modules/workflow/domain/errors.py
```

Expected: `git status` lists only the files of the File Structure table (plus the spec and the plan if not yet committed); the `git diff --stat` prints nothing; the `grep` prints nothing.

- [ ] **Step 32: Commit**

Read the hash: `git log -1 --format=%B -- docs/superpowers/plans/07-1-10-workflow-the-a2b0cf04.md` and take the line `Plan-Hash: <hash>`. Then:

```bash
git add unlit/modules/workflow/application/logic/gates.py \
        unlit/modules/workflow/application/logic/registry_names.py \
        unlit/modules/workflow/application/logic/prompt.py \
        unlit/modules/workflow/application/logic/docs_commit.py \
        unlit/modules/workflow/application/logic/document_paths.py \
        unlit/modules/workflow/application/services/docs_backfill_service.py \
        unlit/modules/workflow/application/services/docs_commit_service.py \
        unlit/modules/workflow/application/services/verify.py \
        unlit/modules/workflow/application/services/declared_workflows_service.py \
        unlit/modules/workflow/domain/errors.py \
        tests/modules/workflow/application/logic/test_gates.py \
        tests/modules/workflow/application/logic/test_registry_names.py \
        tests/modules/workflow/application/logic/test_prompt.py \
        tests/modules/workflow/domain/test_errors.py \
        tests/modules/workflow/application/services/docs_commit_answers.py \
        tests/modules/workflow/application/services/test_docs_commit_service.py \
        tests/modules/workflow/application/services/test_verify.py \
        tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "$(cat <<'EOF'
workflow: the steps and gates a shortened flow needs

The gate review_commits (review's dirty-tree and no-commit tests without the
trailer count), the steps commit_plan and commit_spec (docs_commit for one
document, hashed by that document) and run_commands (an own command step
answering ok and feedback), and an input naming an earlier phase rendered as
its result. Registered, used by no bundled workflow.

Turned: test_registry_names.py (NAMED_GATES) and
test_declared_workflows_service.py::test_the_registry_names_exactly_these.

Plan-Hash: <the hash read above>
EOF
)"
```

---

## Self-review against the spec

- 3.1 `review_commits_gate`: Step 4; every table row and both bullets (tagged count never read, non-mapping warns `null`, never raises) in Step 1; shared private helpers `_dirty_tree`/`_no_commits`, `review_gate`'s order and texts unchanged (existing `test_review_gate` rows run in Step 6); agreement test in Step 1.
- 3.2 `render_prompt`: Step 9; table precedence (`test_a_table_name_keeps_its_table_meaning_when_the_context_has_the_key`), the JSON rendering incl. model and `None`/`{}`/`""` (Step 7), reserved keys refused with today's text (`test_a_reserved_key_is_never_an_input`, `worktree` among its rows), unknown absent name refused; `INPUT_NAMES`/`INPUT_PRODUCERS`/`_TABLE` untouched; docstring states the three cases.
- 3.3 `commit_plan`/`commit_spec`: Step 20 (one private `_commit` taking `(field, path)` pairs, the hashed field, the template and the step name); hash, subject, missing document, `UntaggedDocumentsError` paths per the table (Step 16 tests); order of checks and returned keys; ignored document; nothing staged with/without tagged commit; commit argv; refusals naming the method (`test_the_one_document_steps_refuse_naming_themselves`, `test_commit_spec_refuses_a_missing_spec_naming_itself`). `UntaggedDocumentsError` one-document wording and both-`None` refusal: Cycle C. `PLAN_SUBJECT_TEMPLATE`/`SPEC_SUBJECT_TEMPLATE` with docstrings: Step 18.
- Section 2 points: 1 (errors.py) Cycle C; 2 (backfill annotation) Step 19; 3 (fakes, no real git) Cycle D runs over `FakeGitPort`/`FakeFiles`/`FakeScratch`/`FakeClock`; 4 (`DOCUMENT_INPUTS`) Step 19; 5 (two pins) Steps 2 and 26; 6 (`step` keyword, existing texts byte for byte) Step 18.
- 3.4 `run_commands`: Step 24; ok/feedback keys and order, tuple accepted, empty list, logs and overlay, no Explore (`test_run_commands_never_runs_explores_commands`), refusals `ValueError` and `VerifyError`.
- 3.5 `DOCUMENT_INPUTS`: Step 19.
- 3.6 registry: `GATES` Step 5; steps with and without `checked` Step 28 and test in Step 26; docstrings restated (`registry()` Step 28, `registry_names.py` module Step 5, `DocsCommitService` class Step 20).
- 4 error paths: each row has a test (dirty wins, unusable count warns, render refusals, one-document `ValueError`s, untagged with the other path `None`, `SharedStaleBranchError` unchanged code path, `run_commands` `ValueError`/`VerifyError`).
- 5 no declaration, no difference: digest tests run in Step 29; Step 26's test checks no bundled phase uses a new word; Step 31 checks bundles untouched.
- 6 tests: every listed test name exists in the plan (the `UntaggedDocumentsError` both-`None` case is its own test, `test_untagged_documents_refuses_neither_document`; `test_commit_spec_with_nothing_to_commit_and_no_tagged_commit_is_untagged` also has a plan row); the answers module gains one-document builders and a defaulted `digest` parameter only.
- Placeholder scan: the only unfilled value is the `Plan-Hash`, which the docs commit determines after this plan is written.
- Types: `review_commits_gate`, `commit_plan`, `commit_spec`, `run_commands`, `PLAN_SUBJECT_TEMPLATE`, `SPEC_SUBJECT_TEMPLATE`, `DOCUMENT_INPUTS`, `one_file`, `add_one`, `staged_one`, `commit_one`, `dirty_one`, `SPEC_DIGEST`, `EDITED_SPEC_DIGEST` are spelled the same everywhere they appear.
<!-- task-pipeline: validated -->
