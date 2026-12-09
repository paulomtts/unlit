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
