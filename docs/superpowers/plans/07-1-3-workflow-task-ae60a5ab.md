# 07.1.3 workflow: task and integrate as bundled declarations — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the `task` and `integrate` workflows from Python literals into two data constants, `TASK` and `INTEGRATE`, read through `read_phase` by a new pure `read_bundled`, so the service builds them from data, while every workflow it builds stays equal (`==`) to today's and keeps today's digest.

**Architecture:** One new pure file, `unlit/modules/workflow/application/logic/bundled_workflows.py`, holds the two constants and `read_bundled(document, registry) -> Bundled`, which reads each table with `read_phase(..., bundled=True)`, judges the document's own `name`/`phases` and each table's `fixed`, and raises `WorkflowDeclarationError` with every problem. Two records join `domain/`: `Bundled` in `declaration.py` and `WorkflowDeclarationError` in `errors.py` (which imports `DeclarationProblem` only under `TYPE_CHECKING`, so neither import order cycles). `read_phase` gains one change: with `bundled=True` it accepts a binding-owned phase name such as `worktree`. `DeclaredWorkflowsService.task()`/`.integrate()` become `read_bundled(...)` over `self.registry()`, and `task(max_fixes)` splices today's Python check phases in before `verify`.

**Tech Stack:** Python 3.13, standard library only, pytest; gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

**Spec:** `docs/superpowers/specs/07-1-3-workflow-task-ae60a5ab.md` (prepended verbatim below, headings demoted one level).

## Global Constraints

- Gates green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before every test run (pytest temp must stay off the slow disk).
- Run `uv run xarch where <path>` before creating any file; `bundled_workflows.py` imports only `workflow`'s `application/logic/` and `domain/` and `kernel/`, no outside library, no I/O, no clock.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); docstrings state the contract only, not history or implementation.
- No file under `unlit/modules/workflow/adapters/bundles/` and nothing in `unlit/bootstrap/` changes; nothing under `tests/scenario/` is touched.
- No existing test is edited: tests are only **added** to `test_declared_workflows_service.py`, `test_read_phase.py`, `test_errors.py` (plus the one import), `test_declaration.py`; `test_bundled_workflows.py` is new. `test_task_declared.py`, `test_integrate_declared.py`, `test_checked_declared.py`, `test_describe_workflows.py` and every `test_walk_*.py` stay unedited and green.
- `UNDECLARABLE_PHASE_NAMES` does not change; with `bundled=False` `read_phase`'s refusal and its message stay as they are.
- The digests stay: `task()` `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62`, `integrate()` `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1`, `task(1)` `25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea`, `task(2)` `9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020`.
- No deviation entry in `docs/project/engine-deviations.md`: nothing recorded differs.
- The final commit message is `workflow: task and integrate as bundled declarations`; the `read_phase` change is named in a commit message as a departure from the design's "everything else is read the same way" and the revised plan's "07.1.2 stands".
- Never loosen the profile, a guard, a gate or an existing test; never skip a test or mark it xfail; no test asserts on the wall clock.
- Every commit on the card branch carries the `Plan-Hash` trailer: the run's implement phase gives it as the input `plan_hash`; a hand commit copies it from this branch's docs commit (`git log -1 --format=%B <docs-commit>`).

## Review Focus

1. **A phase entry that is not a table** (`"phases": ["worktree"]`): a person expects one problem `phases[0]: must be a table`, not an `AttributeError` from looking up `fixed` on a string. Pinned in Task 4 (`test_a_phase_that_is_not_a_table_is_one_problem`).
2. **`fixed = 1` or `fixed = 0`** (a TOML/JSON integer where a boolean belongs): a boolean is never an integer in this grammar, so both are `phases[<n>].fixed: must be a boolean`, never read as true or false. Pinned in Task 4 (the parametrization of `test_a_fixed_that_is_not_a_boolean_is_a_problem`).
3. **A bad document name and bad tables together**: one error listing the document's problem first, then each table's `read_phase` problems followed by its `fixed` problem, in index order. Pinned in Task 4 (`test_the_documents_problems_come_before_each_tables_and_fixed_comes_last`).
4. **A bundled table whose binding-owned name has the wrong form** (`"Worktree"`, `"worktree!"`): the `bundled` exemption is for the binding-owned *names* only; the name's form and presence are still judged. Pinned in Task 2 (`test_a_bundled_table_still_has_its_name_judged`).
5. **An empty `phases` list**: `read_bundled` judges only its grammar, so it returns `Bundled(Workflow(name, ()), frozenset())` and leaves emptiness to `Workflow.validate`, rather than inventing a refusal. Pinned in Task 4 (`test_an_empty_list_of_phases_is_read_as_no_phases`).

---

## The spec (verbatim)

## 07.1.3 workflow: task and integrate as bundled declarations

Card `ae60a5ab`, story S1 (`0a652892`), blocked by 07.1.2 (landed on this branch at `519d4853`, `b1781066`).

**Parent documents.** "The design" is the first M07 design,
`git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md` (`m07-spec` at
`320042c9`). "The plan" is its plan,
`git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`. "The revised design" and "the
revised plan" are `git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` and
`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`.

The revised plan leaves this card as it is (revised plan, lines 91-93): "`fixed` is read by no later card: what a
repository may not remove is decided by `read_flow`." So `fixed` is built and tested here, and nothing in this card
gives it a meaning beyond being recorded in `Bundled`.

### 1. What it delivers

The two unchecked workflows stop being Python literals and become data read through `read_phase`:

1. `TASK` and `INTEGRATE`, two constants in the grammar of the design's section 4 (lines 110-153), in a new file
   `unlit/modules/workflow/application/logic/bundled_workflows.py` (design section 5, lines 157-160).
2. `read_bundled(document, registry) -> Bundled`, in the same file, which reads one such constant into a `Workflow`
   and the set of its `fixed` phase names, or raises `WorkflowDeclarationError` with every problem (design section 5,
   lines 162-164).
3. `Bundled(workflow, fixed)` in `domain/declaration.py` and `WorkflowDeclarationError` in `domain/errors.py` (design
   section 7, lines 266-270).
4. `DeclaredWorkflowsService.task()`, `.task(max_fixes)` and `.integrate()` built from `read_bundled(...)`; the
   literals, `_verify_phase` and the imports only they used deleted (design section 5, lines 166-169).

5. One change to `read_phase`, without which `TASK` cannot be read: with `bundled=True` it accepts a binding-owned
   phase name (section 3.0).

**Nothing observable changes.** Every workflow the service builds is equal (`==`) to what it builds today and has
today's digest (design section 10, lines 376-378; revised design section 11, lines 374-377; the card's rule "No
declaration, no difference").

### 2. What it builds on, as landed (the code wins)

| Name | Where | Landed shape |
|---|---|---|
| `read_phase(table, registry, *, key, bundled=False) -> (Step \| AgentPhase \| None, tuple[DeclarationProblem, ...])` | `application/logic/read_phase.py:41` | never raises; with `bundled=True` the key `fixed` is **skipped, not judged** (`:62-63`, `:84`); it does not return `fixed`. `inputs`, `gates`, `retry.on` must be `list`s, not tuples |
| `Registry`, `StepEntry`, `DeclarationProblem(key, message)` | `domain/declaration.py:29-58` | as 07.1.1 built them |
| `DeclaredWorkflowsService.registry(checked=False)` | `application/services/declared_workflows_service.py:178` | the names below; bound methods of the held services |
| `task(max_fixes=None)` | same, `:77-156` | **one** literal: with a `max_fixes`, `check`, `fix`, `recheck` (06's, Python) spliced between `review` and `verify` |
| `integrate()` | same, `:158-172` | `resolve`, then `_verify_phase()` |
| `Workflow(name, phases)` | `domain/phases.py:104` | a frozen dataclass; its constructor judges nothing (`validate` does) |

Registry names today's literals use (all present in `registry()`): steps `ensure_worktree` (arg `fast_forward`),
`set_card_status` (arg `status`), `find_validated_plan`, `mark_validated`, `commit_documents`, `run_suite`; gates
`exploration_output`, `verification`, `critic_blockers`, `stale_branch`, `implement_blocked`, `review_blockers`,
`review`, `plan_hash`, `verification_passed`, `merge_completed`; predicate `has_validated_plan`; results `explore`,
`spec`, `critic`, `plan`, `implement`, `review`, `resolve`.

The digests on the untouched code (HEAD `b1781066`), checked while writing this spec:

| Workflow | Digest |
|---|---|
| `task()` | `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` (the card's and the design's pin) |
| `integrate()` | `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (the card's and the design's pin) |
| `task(1)` | `25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea` |
| `task(2)` | `9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020` |

### 3. The contract

#### 3.0 `read_phase` accepts `worktree` in a bundled table

The landed `read_phase` refuses any name of `UNDECLARABLE_PHASE_NAMES`, with `bundled=True` too
(`application/logic/read_phase.py`, `_read_name`). `worktree` is one (`RESERVED_CONTEXT_KEYS`), so `TASK`'s first
table is refused: `phases[0].name: 'worktree' is a name the engine's binding owns`. Renaming the phase would change the
digest, so the reader changes:

- With `bundled=True`, a name of `UNDECLARABLE_PHASE_NAMES` is accepted. The name's form (`[a-z][a-z0-9_]{0,39}`) and
  its presence are still judged. With `bundled=False` the refusal and its message stay as they are.
- `read_phase`'s docstring says so. `UNDECLARABLE_PHASE_NAMES` itself does not change.
- This costs no later protection: the later `compose_flow` tables are also read with `bundled=True` (revised plan, card
  07.1.7), and `read_flow` itself refuses a repository's step named in `UNDECLARABLE_PHASE_NAMES` (revised plan, card
  07.1.6).
- No existing test changes: none reads a binding-owned name with `bundled=True`.
- It departs from the design's "everything else is read the same way" and the revised plan's "07.1.2 stands"; say so in
  the commit message and the report (the card's rule "the code wins").

#### 3.1 `TASK` and `INTEGRATE`

- Each is a mapping `{"name": <str>, "phases": [<phase table>, ...]}` (design section 5, lines 157-160; plan Task 3,
  "Produces").
- `TASK["name"] == "task"`; its phases are, in order: `worktree`, `explore`, `mark_in_progress`, `plan_check`, `spec`,
  `validate_spec`, `plan`, `validate_plan`, `mark_validated`, `docs_commit`, `implement`, `review`, `verify`,
  `mark_done`. Each table is today's phase transcribed key for key: `agent_timeout(n)` becomes `"timeout_minutes": n`;
  `Goto("spec")` becomes `"on_fail": {"phase": "spec"}`; `Retry(2, (a, b))` becomes
  `"retry": {"max_attempts": 2, "on": [a, b]}` with the outcomes in today's order (`explore`: `schema_invalid`,
  `gate_failed`; `resolve`: `gate_failed`, `schema_invalid`); the gates in today's order; a result class by its
  registry name. Keys whose value is today's default (no `result`, no `retry`, `best_effort` false) are left out.
- `worktree` and `verify` carry `"fixed": True`; no other table of `TASK` has the key `fixed` (design section 5,
  lines 159-160; question 7 and 8, lines 442-443).
- `INTEGRATE["name"] == "integrate"`; its phases are `resolve` then `verify`; no table has `fixed`.
- `verify` is the same table content in both (step `run_suite`, gates `["verification_passed"]`), with `fixed` only in
  `TASK`.
- No table names a check name (`run_check`, `no_findings`, `protected_untouched`, `fix_committed`, `check_is_clean`,
  `fix`): both are read over the unchecked `registry()`.

#### 3.2 `read_bundled(document, registry) -> Bundled`

- Pure: no I/O, no clock; it never calls a callable of the registry; it does not change `document` (the document is
  equal before and after the call).
- For each table at index `n` (0-based) of `document["phases"]`, it calls
  `read_phase(table, registry, key=f"phases[{n}]", bundled=True)`.
- `fixed` of a table that is a mapping, when present, must be a `bool`; otherwise one problem `phases[<n>].fixed`:
  `must be a boolean` **(chosen: `read_phase` skips `fixed` with `bundled=True`, so `read_bundled` is the only judge
  of it)**.
- `document` must be a mapping with `name` a non-empty string and `phases` a list; otherwise a problem with key `name`
  (`must be a non-empty string`) or `phases` (`must be a list of tables`), and the tables are not read when `phases`
  is not a list; a `document` that is not a mapping is one problem with key `""` and message `must be a table`
  **(chosen; the design says only that a problem raises)**.
- It collects **every** problem of every table before raising; the order is the document's problems first, then
  table by table in index order, each table's `read_phase` problems in `read_phase`'s order followed by its `fixed`
  problem.
- With at least one problem it raises `WorkflowDeclarationError(problems)`; it never returns a partial workflow.
- With none it returns `Bundled(Workflow(document["name"], phases), fixed)`, where `phases` is the tuple of read
  phases in order and `fixed` the `frozenset` of the names of the tables whose `fixed` is `True` (`fixed = false` is
  accepted and is not in the set).
- It judges only what `read_phase` and the three points above judge. A duplicate name, where `skip_to` and
  `on_fail.phase` point, roles and inputs remain `Workflow.validate`'s, called by `DeclaredWorkflowsService.check`
  as today (design section 4, lines 150-151).

#### 3.3 `Bundled` and `WorkflowDeclarationError`

- `Bundled(workflow: Workflow, fixed: frozenset[str])`: a frozen dataclass in `domain/declaration.py`, compared by
  value.
- `WorkflowDeclarationError(ValueError)` in `domain/errors.py`, built from one positional
  `Sequence[DeclarationProblem]`; `.problems` is that sequence as a `tuple`, in the given order; `str(error)` is each
  problem as `<key>: <message>` (the message alone when the key is `""`), joined by `"; "` (card; design section 7,
  lines 269-270). An empty sequence gives the text `""` **(chosen)**.
- Both import orders work: importing `domain/errors.py` first and importing `domain/declaration.py` first.
  `domain/phases.py` imports `domain/errors.py`, and `Bundled` makes `declaration.py` import `phases.py`, so
  `errors.py` must not import `declaration.py` at run time (an import under `typing.TYPE_CHECKING` with a quoted
  annotation is one way; `xarch check --strict` must accept whatever is used). `DeclarationProblem` stays in
  `declaration.py`.

#### 3.4 The service

- `task()` (no `max_fixes`) returns `read_bundled(TASK, self.registry()).workflow`.
- `task(max_fixes)` with a `max_fixes` returns that same workflow with today's `check` step and `_fix_and_recheck(max_fixes)`
  inserted directly before `verify`, the name still `task`. Its value and digest are today's (`task(1)`, `task(2)`
  above). The check phases stay Python: card 07.1.4 turns them into data (revised plan, line 95, and the design section 5, lines 171-176).
- `integrate()` returns `read_bundled(INTEGRATE, self.registry()).workflow`.
- `repair(max_fixes)`, `describe`, `registry` and `check` are unchanged.
- The `task()` and `integrate()` literals, `_verify_phase`, and every import only they used are deleted. Signatures and
  docstring contracts of `task`, `integrate` and `registry` stay (the `registry` docstring's "the very code `task()` and
  `integrate()` use" stays true).
- A `WorkflowDeclarationError` from `read_bundled` would be a defect of the package; the service does not catch it.

### 4. Error paths

| Input | Answer |
|---|---|
| a table naming an unknown step | `WorkflowDeclarationError`, a problem `phases[<n>].step` with `read_phase`'s message |
| a table with no `name` | a problem `phases[<n>].name` (`is required`) |
| problems in several tables | one error with all of them, in index order |
| `fixed` not a boolean (`"yes"`, `1`) | a problem `phases[<n>].fixed`: `must be a boolean` |
| `phases` missing or not a list | a problem `phases`: `must be a list of tables` |
| `name` missing, empty or not a string | a problem `name`: `must be a non-empty string` |
| `document` not a mapping | a problem `""`: `must be a table`; the error's text is the message alone |

### 5. Tests

Tests first (card; plan Task 3, Steps 1-3). The pins are written and run on the untouched service and pass **before**
any code changes; the refusals' tests fail first for the right reason. No test asserts on the wall clock; nothing is
skipped or marked as expected to fail.

#### 5.1 Pins of today's values — integration tier

`tests/modules/workflow/application/services/test_declared_workflows_service.py`, through `declared().service`
(the fakes of `tests/modules/workflow/application/services/declared_workflows.py`): integration, because what is
pinned is the service wired over the real registry and its held services.

- `test_the_bundled_task_and_integrate_have_the_digests_they_had_as_literals`: `task().digest()` and
  `integrate().digest()` equal the two literals of section 2. **Passes on the untouched code**; if it does not, stop
  and say so (card).
- `test_the_checked_task_keeps_its_digests`: `task(1).digest()` and `task(2).digest()` equal the two literals of
  section 2. Passes on the untouched code. This card rebuilds `task(max_fixes)` on the bundled `task`, and
  `test_checked_declared.py` only compares the checked task with the (also rebuilt) unchecked one, so without this pin
  a drift in both would go unseen.

#### 5.2 The constants and the reader — unit tier

`tests/modules/workflow/application/logic/test_bundled_workflows.py` (new; `xarch where` names it as the unit test of
`bundled_workflows.py`): unit, because `read_bundled` is a pure function over domain objects. It uses a stand-in
`Registry` built in the test file (plain module-level functions, the style of `test_read_phase.py:14-46`) holding every
name of section 2, no fakes, no service.

- `test_the_task_declaration_names_the_fourteen_phases_in_order`: `read_bundled(TASK, REGISTRY).workflow` has name
  `task` and the fourteen names of 3.1 in order.
- `test_only_worktree_and_verify_are_fixed`: its `fixed == frozenset({"worktree", "verify"})`.
- `test_integrate_is_resolve_then_verify_with_nothing_fixed`: name `integrate`, phases `("resolve", "verify")`,
  `fixed == frozenset()`.
- `test_a_bundled_declaration_with_a_problem_raises_every_problem`: a document whose second table names an unknown
  step and whose third has no name raises `WorkflowDeclarationError` whose problems' keys are, in order,
  `phases[1].step` and `phases[2].name`.
- `test_a_fixed_that_is_not_a_boolean_is_a_problem`: `fixed = "yes"` on table 0 gives the problem
  `("phases[0].fixed", "must be a boolean")`; `fixed = False` is accepted and the name is not in `fixed`.
- `test_a_document_that_is_not_a_declaration_is_refused`: parametrized over a non-mapping, a missing `phases`, a
  `phases` that is a tuple, a missing or empty `name`; each raises with the keys and messages of section 4.
- `test_reading_leaves_the_document_as_it_was`: a deep copy of `TASK` taken before `read_bundled(TASK, REGISTRY)`
  equals `TASK` after it.

In `tests/modules/workflow/application/logic/test_read_phase.py` (add a test; edit none):

- `test_a_bundled_table_may_take_a_name_the_binding_owns`: `{**STEP, "name": "worktree"}` with `bundled=True` gives a
  `Step` named `worktree` and no problems. Written first; it fails on the untouched reader with the refusal of 3.0.
  The existing tests keep proving that `bundled=False` refuses.

#### 5.3 The records — unit tier

`tests/modules/workflow/domain/test_errors.py` (add `WorkflowDeclarationError` to its import list) and
`tests/modules/workflow/domain/test_declaration.py`: unit, plain records.

- `test_a_declaration_error_holds_its_problems_and_joins_them`: from a list of `DeclarationProblem("gates[1]", "a")`
  and `DeclarationProblem("", "b")`: `problems` is a tuple equal to the two in order; `str(error) == "gates[1]: a; b"`;
  it is a `ValueError`.
- `test_a_bundled_record_compares_by_value`: two `Bundled` of equal workflows and fixed sets are equal; it is frozen.

#### 5.4 What stays as it is

`test_task_declared.py`, `test_integrate_declared.py`, `test_checked_declared.py`, `test_describe_workflows.py`, every
`test_walk_*.py` and every existing test of `test_declared_workflows_service.py` stay unedited and green; `git diff
--stat` names none of them (card; plan Task 3, Step 5). They are the proof that `task()`, `task(max_fixes)` and
`integrate()` are equal to today's, phase by phase and callable by callable.

### 6. Constraints inherited

- Gates green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (CLAUDE.md; plan
  Global Constraints).
- `uv run xarch where <path>` before creating any file; `bundled_workflows.py` imports only `workflow`'s
  `application/logic/` and `domain/` and `kernel/`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only.
- No file under `unlit/modules/workflow/adapters/bundles/` and nothing in `unlit/bootstrap/` changes; nothing under
  `tests/scenario/` is touched; no existing test is edited except by adding new tests to the files named above (revised
  design section 11, lines 374-386).
- No deviation entry: nothing recorded differs.
- `export TMPDIR=/home/mtts/.cache/ur-tmp` before a test run.
- Commit message `workflow: task and integrate as bundled declarations`.

### 7. Out of scope

- 06's check phases as data (`CHECK_PHASES`), `repair` built from tables, and the pins of `repair`'s digests: card
  07.1.4.
- Any meaning of `fixed` (refusing to remove a phase): no later card reads it; `read_flow` decides (revised plan,
  line 93).
- A repository's edits, `read_edits`, `apply_edits`, `compose_flow`, `read_flow`, the profile, `runs`, `bootstrap/`
  and `profile check`: later cards of the milestone.
- Bundled declarations as files (design question 1, line 436: data in the package).
- Calling `Workflow.validate` from `read_bundled`.

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` | add 2 tests + 4 constants | pins today's digests of `task()`, `integrate()`, `task(1)`, `task(2)` |
| `unlit/modules/workflow/application/logic/read_phase.py` | modify `read_phase` docstring, `_read`, `_read_name` | with `bundled=True`, a binding-owned name is accepted |
| `tests/modules/workflow/application/logic/test_read_phase.py` | add 2 tests | the bundled exemption, and that the name's form is still judged |
| `unlit/modules/workflow/domain/errors.py` | add `WorkflowDeclarationError` | the error carrying every `DeclarationProblem` |
| `unlit/modules/workflow/domain/declaration.py` | add `Bundled` | a bundled workflow as read, with its `fixed` names |
| `tests/modules/workflow/domain/test_errors.py` | add 1 import name + 1 test | the error's record |
| `tests/modules/workflow/domain/test_declaration.py` | add 1 test | `Bundled` compares by value, is frozen |
| `unlit/modules/workflow/application/logic/bundled_workflows.py` | create | `TASK`, `INTEGRATE`, `read_bundled` |
| `tests/modules/workflow/application/logic/test_bundled_workflows.py` | create | unit tests of the constants and the reader |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` | modify | `task`/`integrate` built from `read_bundled`; literals, `_verify_phase`, dead imports deleted |

---

### Task 1: Pin today's digests (passes on the untouched code)

The pins go in first and must pass **before any code changes**. If either test fails on the untouched code, stop and report it: the spec's digests are wrong, not the code.

**Files:**
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (append at the end; edit nothing else)

**Interfaces:**
- Consumes: `declared().service` from `tests/modules/workflow/application/services/declared_workflows.py` (already imported in the file); `Workflow.digest() -> str`.
- Produces: the tests `test_the_bundled_task_and_integrate_have_the_digests_they_had_as_literals` and `test_the_checked_task_keeps_its_digests`, which Task 5 must keep green.

- [ ] **Step 1: Add the pins**

Append to the end of `tests/modules/workflow/application/services/test_declared_workflows_service.py`:

```python


TASK_DIGEST = "1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62"
INTEGRATE_DIGEST = "cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1"
TASK_1_DIGEST = "25bc765ebe08eb61301acc101955ed2de022782946f2e59827a2f2b94817ddea"
TASK_2_DIGEST = "9beadbbbf271478044d3861d26b96d05b4caac3d4f8bbeadefa03d1568975020"


def test_the_bundled_task_and_integrate_have_the_digests_they_had_as_literals():
    service = declared().service
    assert (service.task().digest(), service.integrate().digest()) == (TASK_DIGEST, INTEGRATE_DIGEST)


def test_the_checked_task_keeps_its_digests():
    service = declared().service
    assert (service.task(1).digest(), service.task(2).digest()) == (TASK_1_DIGEST, TASK_2_DIGEST)
```

(The constants sit below the existing tests so that no existing line of the file moves or changes.)

- [ ] **Step 2: Run the pins on the untouched code**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py -k "digests"
```
Expected: `2 passed`. If not, stop and report: nothing else in this plan may proceed.

- [ ] **Step 3: Lint**

Run: `uv run ruff check tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: `All checks passed!`

- [ ] **Step 4: Commit**

```bash
git add tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "workflow: pin the digests of task, integrate and the checked task

Plan-Hash: <the plan_hash input of the implement phase>"
```

---

### Task 2: `read_phase` accepts a binding-owned name in a bundled table

Without this, `TASK`'s first table (`worktree`) is refused: `worktree` is in `RESERVED_CONTEXT_KEYS`, hence in `UNDECLARABLE_PHASE_NAMES`. Only the refusal of a binding-owned name is lifted, only with `bundled=True`; the name's presence and form are still judged.

**Files:**
- Modify: `unlit/modules/workflow/application/logic/read_phase.py` (the `read_phase` docstring, `_read`'s call of `_read_name`, `_read_name`)
- Test: `tests/modules/workflow/application/logic/test_read_phase.py` (append two tests; edit nothing else)

**Interfaces:**
- Consumes: nothing new.
- Produces: `read_phase(table, registry, *, key, bundled=True)` accepts any name of `UNDECLARABLE_PHASE_NAMES` (signature unchanged). Task 4's `read_bundled` relies on it.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/workflow/application/logic/test_read_phase.py` (it already imports `pytest`, `read_phase`, `Step`, and defines `REGISTRY`, `STEP`, `find`, `NAME_FORM`, `pairs`):

```python


def test_a_bundled_table_may_take_a_name_the_binding_owns():
    assert read_phase({**STEP, "name": "worktree"}, REGISTRY, key="", bundled=True) == (Step("worktree", find), ())


@pytest.mark.parametrize("table, expected", [
    pytest.param({**STEP, "name": "Worktree"}, (("name", NAME_FORM),), id="capital letter"),
    pytest.param({**STEP, "name": "worktree!"}, (("name", NAME_FORM),), id="punctuation"),
    pytest.param({**STEP, "name": 3}, (("name", NAME_FORM),), id="not a string"),
    pytest.param({"step": "find"}, (("name", "is required"),), id="no name"),
])
def test_a_bundled_table_still_has_its_name_judged(table, expected):
    phase, problems = read_phase(table, REGISTRY, key="", bundled=True)
    assert (phase, pairs(problems)) == (None, expected)
```

- [ ] **Step 2: Run them to see the first fail for the right reason**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py -k "bundled_table"
```
Expected: `test_a_bundled_table_may_take_a_name_the_binding_owns` FAILS, its left side being `(None, (DeclarationProblem(key='name', message="'worktree' is a name the engine's binding owns"),))`; the four `test_a_bundled_table_still_has_its_name_judged` cases pass already (they guard the change).

- [ ] **Step 3: Implement**

In `unlit/modules/workflow/application/logic/read_phase.py`:

(a) In `_read`, replace the line

```python
    name = _read_name(table, found)
```

with

```python
    name = _read_name(table, bundled, found)
```

(b) Replace the whole `_read_name` function with:

```python
def _read_name(table: Mapping[Any, Any], bundled: bool, found: _Found) -> str:
    """The table's `name`, or `""` with its problem added to `found`; a name the engine's binding owns is a problem
    only when not `bundled`."""
    if "name" not in table:
        found.append(("name", _REQUIRED))
        return ""
    name = table["name"]
    if not isinstance(name, str) or _NAME.fullmatch(name) is None:
        found.append(("name", _NAME_FORM))
        return ""
    if name in UNDECLARABLE_PHASE_NAMES and not bundled:
        found.append(("name", f"{name!r} is a name the engine's binding owns"))
    return name
```

(c) In the `read_phase` docstring, replace its last paragraph

```
    `after` and `before` are skipped, not judged; with `bundled`, `fixed` is too, and without it `fixed` is a key the
    kind does not have. What only the whole workflow can judge (where `skip_to` and `on_fail.phase` point, the role,
    the inputs, a duplicate name, `best_effort` beside `on_fail`) is accepted.
```

with

```
    `after` and `before` are skipped, not judged; with `bundled`, `fixed` is too, and without it `fixed` is a key the
    kind does not have. A name of `UNDECLARABLE_PHASE_NAMES` is a problem without `bundled` and accepted with it; the
    name's presence and form are judged either way. What only the whole workflow can judge (where `skip_to` and
    `on_fail.phase` point, the role, the inputs, a duplicate name, `best_effort` beside `on_fail`) is accepted.
```

- [ ] **Step 4: Run the whole file**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py
```
Expected: all pass, including the existing `name the binding owns` case of `test_read_phase_refuses` (proof that `bundled=False` still refuses `checks`).

- [ ] **Step 5: Gates on the touched files**

Run: `uv run ruff check unlit/modules/workflow/application/logic/read_phase.py tests/modules/workflow/application/logic/test_read_phase.py && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/read_phase.py tests/modules/workflow/application/logic/test_read_phase.py
git commit -m "workflow: a bundled phase table may take a name the binding owns

TASK's first phase is named worktree, a key the binding owns; renaming it
would change the digest, so read_phase accepts such a name with bundled=True.
This departs from the design's \"everything else is read the same way\" and
the revised plan's \"07.1.2 stands\": the code wins. With bundled=False the
refusal is unchanged, and read_flow refuses a repository's step so named.

Plan-Hash: <the plan_hash input of the implement phase>"
```

---

### Task 3: The records `Bundled` and `WorkflowDeclarationError`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (imports at the top; new class appended)
- Modify: `unlit/modules/workflow/domain/declaration.py` (module docstring, imports, new class appended)
- Test: `tests/modules/workflow/domain/test_errors.py` (add `WorkflowDeclarationError` to the import list, plus an import of `DeclarationProblem`; append one test)
- Test: `tests/modules/workflow/domain/test_declaration.py` (extend imports; append one test)

**Interfaces:**
- Consumes: `DeclarationProblem(key: str, message: str)` from `domain/declaration.py`; `Workflow`, `Step` from `domain/phases.py`.
- Produces:
  - `WorkflowDeclarationError(problems: Sequence[DeclarationProblem])`, a `ValueError`; `.problems: tuple[DeclarationProblem, ...]`; `str()` = each as `<key>: <message>` (message alone when key is `""`), joined by `"; "`; `""` for no problems.
  - `Bundled(workflow: Workflow, fixed: frozenset[str])`, a frozen dataclass compared by value.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/domain/test_errors.py`, add `WorkflowDeclarationError,` to the existing `from unlit.modules.workflow.domain.errors import (...)` list directly before `WorkflowError,` (ruff's import sort puts it there), and add above that import the line

```python
from unlit.modules.workflow.domain.declaration import DeclarationProblem
```

(so the import block reads `from pathlib import Path` / blank / `import pytest` / blank / `from unlit.modules.workflow.domain.declaration import DeclarationProblem` / `from unlit.modules.workflow.domain.errors import (`...). Then append at the end of the file:

```python


def test_a_declaration_error_holds_its_problems_and_joins_them():
    given = [DeclarationProblem("gates[1]", "a"), DeclarationProblem("", "b")]

    error = WorkflowDeclarationError(given)

    assert (error.problems, str(error), isinstance(error, ValueError)) == (tuple(given), "gates[1]: a; b", True)
    assert (WorkflowDeclarationError([]).problems, str(WorkflowDeclarationError([]))) == ((), "")
```

In `tests/modules/workflow/domain/test_declaration.py`, change the import line

```python
from unlit.modules.workflow.domain.declaration import UNDECLARABLE_PHASE_NAMES, DeclarationProblem, Registry, StepEntry
```

to

```python
from unlit.modules.workflow.domain.declaration import (
    UNDECLARABLE_PHASE_NAMES,
    Bundled,
    DeclarationProblem,
    Registry,
    StepEntry,
)
```

add below the `gate_verdict` import the line

```python
from unlit.modules.workflow.domain.phases import Step, Workflow
```

and append at the end of the file:

```python


def test_a_bundled_record_compares_by_value():
    workflow = Workflow("task", (Step("verify", run_a),))
    bundled = Bundled(workflow, frozenset({"verify"}))
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(bundled, "fixed", frozenset())
    assert (
        bundled == Bundled(Workflow("task", (Step("verify", run_a),)), frozenset({"verify"})),
        bundled == Bundled(workflow, frozenset()),
        bundled == Bundled(Workflow("integrate", workflow.phases), frozenset({"verify"})),
    ) == (True, False, False)
```

- [ ] **Step 2: Run them to see them fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_declaration.py
```
Expected: collection errors, `ImportError: cannot import name 'WorkflowDeclarationError'` and `ImportError: cannot import name 'Bundled'`.

- [ ] **Step 3: Implement `WorkflowDeclarationError`**

In `unlit/modules/workflow/domain/errors.py`, replace the top import

```python
from typing import Any
```

with

```python
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from unlit.modules.workflow.domain.declaration import DeclarationProblem
```

(The import is for the annotation only: `declaration.py` imports `phases.py`, which imports this file, so a run-time import here would cycle.) Then append at the end of the file:

```python


class WorkflowDeclarationError(ValueError):
    """A workflow declaration with problems: `problems` holds every one, as a tuple in the order given. The text is each
    problem as `<key>: <message>`, the message alone when the key is empty, joined by `"; "`."""

    def __init__(self, problems: Sequence["DeclarationProblem"]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(
            f"{problem.key}: {problem.message}" if problem.key else problem.message for problem in self.problems
        ))
```

- [ ] **Step 4: Implement `Bundled`**

In `unlit/modules/workflow/domain/declaration.py`:

(a) Replace the module docstring with:

```python
"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, and a bundled workflow as
read."""
```

(b) Below `from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS` add:

```python
from unlit.modules.workflow.domain.phases import Workflow
```

(c) Append at the end of the file:

```python


@dataclass(frozen=True)
class Bundled:
    """A bundled workflow as read: the `workflow`, and the names of its phases its declaration marks `fixed`."""

    workflow: Workflow
    fixed: frozenset[str]
```

- [ ] **Step 5: Run the tests**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_declaration.py
```
Expected: all pass.

- [ ] **Step 6: Prove both import orders work**

Run each in a fresh interpreter:
```bash
uv run python -c "import unlit.modules.workflow.domain.errors, unlit.modules.workflow.domain.declaration; print('errors first: ok')"
uv run python -c "import unlit.modules.workflow.domain.declaration, unlit.modules.workflow.domain.errors; print('declaration first: ok')"
```
Expected: `errors first: ok` and `declaration first: ok`, no `ImportError`.

- [ ] **Step 7: Gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py unlit/modules/workflow/domain/declaration.py tests/modules/workflow/domain/test_errors.py tests/modules/workflow/domain/test_declaration.py
git commit -m "workflow: the records Bundled and WorkflowDeclarationError

Plan-Hash: <the plan_hash input of the implement phase>"
```

---

### Task 4: `TASK`, `INTEGRATE` and `read_bundled`

**Files:**
- Create: `unlit/modules/workflow/application/logic/bundled_workflows.py`
- Create: `tests/modules/workflow/application/logic/test_bundled_workflows.py`

**Interfaces:**
- Consumes: `read_phase(table, registry, *, key, bundled=True)` (Task 2); `Bundled`, `DeclarationProblem`, `Registry`, `StepEntry` from `domain/declaration.py`; `WorkflowDeclarationError` (Task 3); `Step`, `AgentPhase`, `Workflow` from `domain/phases.py`.
- Produces (Task 5 relies on them):
  - `TASK: Mapping[str, Any]` — `{"name": "task", "phases": [<14 tables>]}`
  - `INTEGRATE: Mapping[str, Any]` — `{"name": "integrate", "phases": [<resolve>, <verify>]}`
  - `read_bundled(document: object, registry: Registry) -> Bundled`, raising `WorkflowDeclarationError`.

- [ ] **Step 1: Check the placement**

Run:
```bash
uv run xarch where unlit/modules/workflow/application/logic/bundled_workflows.py
uv run xarch where tests/modules/workflow/application/logic/test_bundled_workflows.py
```
Expected: the first is `application/logic/ in module 'workflow'`, may import its own module's `application/logic/` and `domain/`, `kernel/`; tested by the unit tier at `tests/modules/workflow/application/logic/test_bundled_workflows.py`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_bundled_workflows.py`. The stand-ins raise when called, so every test that reads a declaration also proves the reader never calls registered code.

```python
import copy

import pytest

from unlit.modules.workflow.application.logic.bundled_workflows import INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.domain.declaration import Bundled, Registry, StepEntry
from unlit.modules.workflow.domain.errors import WorkflowDeclarationError
from unlit.modules.workflow.domain.phases import Step, Workflow
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)


def ensure_worktree(*args, **kwargs):
    raise AssertionError("a reader called ensure_worktree")


def set_card_status(*args, **kwargs):
    raise AssertionError("a reader called set_card_status")


def find_validated_plan(*args, **kwargs):
    raise AssertionError("a reader called find_validated_plan")


def mark_validated(*args, **kwargs):
    raise AssertionError("a reader called mark_validated")


def commit_documents(*args, **kwargs):
    raise AssertionError("a reader called commit_documents")


def run_suite(*args, **kwargs):
    raise AssertionError("a reader called run_suite")


def gate(*args, **kwargs):
    raise AssertionError("a reader called a gate")


def has_validated_plan(*args, **kwargs):
    raise AssertionError("a reader called has_validated_plan")


GATE_NAMES = (
    "exploration_output",
    "verification",
    "critic_blockers",
    "stale_branch",
    "implement_blocked",
    "review_blockers",
    "review",
    "plan_hash",
    "verification_passed",
    "merge_completed",
)

REGISTRY = Registry(
    steps={
        "ensure_worktree": StepEntry(ensure_worktree, {"fast_forward": (True, False)}),
        "set_card_status": StepEntry(set_card_status, {"status": ("in_progress", "done")}),
        "find_validated_plan": StepEntry(find_validated_plan),
        "mark_validated": StepEntry(mark_validated),
        "commit_documents": StepEntry(commit_documents),
        "run_suite": StepEntry(run_suite),
    },
    gates=dict.fromkeys(GATE_NAMES, gate),
    predicates={"has_validated_plan": has_validated_plan},
    results={
        "explore": ExploreResult,
        "critic": CriticResult,
        "spec": SpecResult,
        "plan": PlanResult,
        "implement": ImplementResult,
        "review": ReviewResult,
        "resolve": ResolveResult,
    },
)

TASK_PHASES = (
    "worktree",
    "explore",
    "mark_in_progress",
    "plan_check",
    "spec",
    "validate_spec",
    "plan",
    "validate_plan",
    "mark_validated",
    "docs_commit",
    "implement",
    "review",
    "verify",
    "mark_done",
)

VERIFY = {"name": "verify", "step": "run_suite", "gates": ["verification_passed"]}
TEXT = "must be a non-empty string"
TABLES = "must be a list of tables"
BOOLEAN = "must be a boolean"
NO_STEP = f"names no step; the steps are: {', '.join(sorted(REGISTRY.steps))}"
NO_GATE = f"names no gate; the gates are: {', '.join(sorted(GATE_NAMES))}"


def pairs(problems):
    return tuple((problem.key, problem.message) for problem in problems)


def problems_of(document):
    with pytest.raises(WorkflowDeclarationError) as raised:
        read_bundled(document, REGISTRY)
    return pairs(raised.value.problems)


def test_the_task_declaration_names_the_fourteen_phases_in_order():
    workflow = read_bundled(TASK, REGISTRY).workflow
    assert (workflow.name, workflow.phase_names) == ("task", TASK_PHASES)


def test_the_fixed_steps_are_read_as_the_steps_they_name():
    workflow = read_bundled(TASK, REGISTRY).workflow
    assert (workflow.phase("worktree"), workflow.phase("verify")) == (
        Step("worktree", ensure_worktree, args={"fast_forward": True}),
        Step("verify", run_suite, gates=(gate,)),
    )


def test_only_worktree_and_verify_are_fixed():
    assert read_bundled(TASK, REGISTRY).fixed == frozenset({"worktree", "verify"})
    assert [table["name"] for table in TASK["phases"] if "fixed" in table] == ["worktree", "verify"]


def test_integrate_is_resolve_then_verify_with_nothing_fixed():
    bundled = read_bundled(INTEGRATE, REGISTRY)
    assert (bundled.workflow.name, bundled.workflow.phase_names, bundled.fixed) == (
        "integrate", ("resolve", "verify"), frozenset())
    assert [table["name"] for table in INTEGRATE["phases"] if "fixed" in table] == []


def test_verify_is_the_same_table_in_both_but_fixed_only_in_task():
    in_task = next(table for table in TASK["phases"] if table["name"] == "verify")
    in_integrate = next(table for table in INTEGRATE["phases"] if table["name"] == "verify")
    assert ({key: value for key, value in in_task.items() if key != "fixed"}, in_integrate) == (VERIFY, VERIFY)


def test_a_bundled_declaration_with_a_problem_raises_every_problem():
    document = {"name": "task", "phases": [VERIFY, {"name": "explore_more", "step": "nope"}, {"step": "run_suite"}]}
    assert problems_of(document) == (("phases[1].step", NO_STEP), ("phases[2].name", "is required"))


@pytest.mark.parametrize("value", ["yes", 1, 0, None], ids=["text", "one", "zero", "none"])
def test_a_fixed_that_is_not_a_boolean_is_a_problem(value):
    assert problems_of({"name": "task", "phases": [{**VERIFY, "fixed": value}]}) == (("phases[0].fixed", BOOLEAN),)


def test_a_fixed_that_is_false_is_accepted_and_not_fixed():
    assert read_bundled({"name": "task", "phases": [{**VERIFY, "fixed": False}]}, REGISTRY) == Bundled(
        Workflow("task", (Step("verify", run_suite, gates=(gate,)),)), frozenset())


@pytest.mark.parametrize("document, expected", [
    pytest.param(["task"], (("", "must be a table"),), id="a list"),
    pytest.param("task", (("", "must be a table"),), id="a string"),
    pytest.param({"name": "task"}, (("phases", TABLES),), id="no phases"),
    pytest.param({"name": "task", "phases": (VERIFY,)}, (("phases", TABLES),), id="phases a tuple"),
    pytest.param({"name": "task", "phases": ({"step": "nope"},)}, (("phases", TABLES),), id="tables of a tuple unread"),
    pytest.param({"name": "task", "phases": {"verify": VERIFY}}, (("phases", TABLES),), id="phases a table"),
    pytest.param({"phases": [VERIFY]}, (("name", TEXT),), id="no name"),
    pytest.param({"name": "", "phases": [VERIFY]}, (("name", TEXT),), id="empty name"),
    pytest.param({"name": 3, "phases": [VERIFY]}, (("name", TEXT),), id="name not a string"),
    pytest.param({"phases": "x"}, (("name", TEXT), ("phases", TABLES)), id="neither"),
])
def test_a_document_that_is_not_a_declaration_is_refused(document, expected):
    assert problems_of(document) == expected


def test_a_problem_with_no_key_reads_as_its_message_alone():
    with pytest.raises(WorkflowDeclarationError, match=r"^must be a table$"):
        read_bundled("task", REGISTRY)


def test_a_phase_that_is_not_a_table_is_one_problem():
    assert problems_of({"name": "task", "phases": [VERIFY, "worktree"]}) == (("phases[1]", "must be a table"),)


def test_the_documents_problems_come_before_each_tables_and_fixed_comes_last():
    document = {"name": "", "phases": [
        {"name": "a", "step": "nope", "fixed": "yes"},
        {"name": "b", "step": "run_suite", "gates": ["nope"], "fixed": 1},
    ]}
    assert problems_of(document) == (
        ("name", TEXT),
        ("phases[0].step", NO_STEP),
        ("phases[0].fixed", BOOLEAN),
        ("phases[1].gates[0]", NO_GATE),
        ("phases[1].fixed", BOOLEAN),
    )


def test_an_empty_list_of_phases_is_read_as_no_phases():
    assert read_bundled({"name": "task", "phases": []}, REGISTRY) == Bundled(Workflow("task", ()), frozenset())


def test_reading_leaves_the_document_as_it_was():
    task_before, integrate_before = copy.deepcopy(TASK), copy.deepcopy(INTEGRATE)
    read_bundled(TASK, REGISTRY)
    read_bundled(INTEGRATE, REGISTRY)
    assert (TASK, INTEGRATE) == (task_before, integrate_before)
```

- [ ] **Step 3: Run them to see them fail**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_bundled_workflows.py
```
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.bundled_workflows'`.

- [ ] **Step 4: Implement**

Create `unlit/modules/workflow/application/logic/bundled_workflows.py`. Each table transcribes today's phase of `DeclaredWorkflowsService.task()` / `.integrate()` key for key: `agent_timeout(n)` → `"timeout_minutes": n`; `Goto("spec")` → `"on_fail": {"phase": "spec"}`; `Retry(2, (a, b))` → `"retry": {"max_attempts": 2, "on": [a, b]}` in the same order; gates in today's order by registry name; a result class by its registry name; default-valued keys left out. Lists, never tuples (`read_phase` requires `list`s). The `verify` table is written out in both constants, so neither shares a list with the other.

```python
"""The bundled `task` and `integrate` workflows, written as declarations in the phase-table grammar, and the reading of
one such declaration into its workflow and the names of its fixed phases."""

from collections.abc import Mapping
from typing import Any

from unlit.modules.workflow.application.logic.read_phase import read_phase
from unlit.modules.workflow.domain.declaration import Bundled, DeclarationProblem, Registry
from unlit.modules.workflow.domain.errors import WorkflowDeclarationError
from unlit.modules.workflow.domain.phases import AgentPhase, Step, Workflow

_TABLE = "must be a table"
_NAME = "must be a non-empty string"
_PHASES = "must be a list of tables"
_FIXED = "must be a boolean"

TASK: Mapping[str, Any] = {
    "name": "task",
    "phases": [
        {"name": "worktree", "step": "ensure_worktree", "args": {"fast_forward": True}, "fixed": True},
        {
            "name": "explore",
            "role": "explorer",
            "inputs": ["card", "parent_story", "repo_docs", "verification"],
            "result": "explore",
            "gates": ["exploration_output", "verification"],
            "retry": {"max_attempts": 2, "on": ["schema_invalid", "gate_failed"]},
            "timeout_minutes": 20,
        },
        {"name": "mark_in_progress", "step": "set_card_status", "args": {"status": "in_progress"}, "best_effort": True},
        {"name": "plan_check", "step": "find_validated_plan", "when": "has_validated_plan", "skip_to": "docs_commit"},
        {
            "name": "spec",
            "role": "spec_author",
            "inputs": ["card", "explore", "spec_path", "feedback"],
            "result": "spec",
            "writes": "docs/superpowers/specs/{stem}.md",
            "timeout_minutes": 30,
        },
        {
            "name": "validate_spec",
            "role": "spec_critic",
            "inputs": ["card", "spec_path"],
            "result": "critic",
            "gates": ["critic_blockers"],
            "timeout_minutes": 20,
            "on_fail": {"phase": "spec"},
        },
        {
            "name": "plan",
            "role": "planner",
            "inputs": ["spec_path", "plan_path", "feedback"],
            "result": "plan",
            "writes": "docs/superpowers/plans/{stem}.md",
            "timeout_minutes": 30,
        },
        {
            "name": "validate_plan",
            "role": "plan_critic",
            "inputs": ["spec_path", "plan_path"],
            "result": "critic",
            "gates": ["critic_blockers"],
            "timeout_minutes": 20,
            "on_fail": {"phase": "plan"},
        },
        {"name": "mark_validated", "step": "mark_validated"},
        {"name": "docs_commit", "step": "commit_documents", "gates": ["stale_branch"]},
        {
            "name": "implement",
            "role": "coder",
            "inputs": ["plan_path", "spec_path", "branch", "base_branch", "plan_hash"],
            "result": "implement",
            "gates": ["implement_blocked"],
            "timeout_minutes": 90,
        },
        {
            "name": "review",
            "role": "reviewer",
            "inputs": ["branch", "base_branch", "plan_path", "plan_hash"],
            "result": "review",
            "gates": ["review_blockers", "review", "plan_hash"],
            "timeout_minutes": 45,
        },
        {"name": "verify", "step": "run_suite", "gates": ["verification_passed"], "fixed": True},
        {"name": "mark_done", "step": "set_card_status", "args": {"status": "done"}, "best_effort": True},
    ],
}
"""The `task` workflow as a declaration: fourteen phase tables from `worktree` to `mark_done`, `worktree` and `verify`
marked `fixed`; it names only words of the unchecked registry."""

INTEGRATE: Mapping[str, Any] = {
    "name": "integrate",
    "phases": [
        {
            "name": "resolve",
            "role": "resolver",
            "inputs": ["branch", "base_branch", "merge_tip", "conflict_files", "verification"],
            "result": "resolve",
            "gates": ["merge_completed"],
            "retry": {"max_attempts": 2, "on": ["gate_failed", "schema_invalid"]},
            "timeout_minutes": 30,
        },
        {"name": "verify", "step": "run_suite", "gates": ["verification_passed"]},
    ],
}
"""The `integrate` workflow as a declaration: `resolve`, then the `task` declaration's `verify` table without `fixed`;
it names only words of the unchecked registry."""


def read_bundled(document: object, registry: Registry) -> Bundled:
    """The workflow `document` declares and the names of its phases whose `fixed` is true, or a
    `WorkflowDeclarationError` with every problem it has; never a partial workflow.

    `document` is a table with `name`, a non-empty string, and `phases`, a list of phase tables. The table at index `n`
    is read by `read_phase` with the key `phases[n]` and `bundled`; its `fixed`, when present, must be a boolean. The
    problems come in this order: the document's own (`""` when it is not a table, else `name` then `phases`), then
    table by table in index order, each table's `read_phase` problems followed by its `fixed` problem. The tables are
    not read when `phases` is not a list.

    It reads no file or clock, never calls what the registry's names stand for and leaves `document` as it was. What
    only the whole workflow can judge (a duplicate name, where `skip_to` and `on_fail.phase` point, roles, inputs) is
    left to `Workflow.validate`.
    """
    if not isinstance(document, Mapping):
        raise WorkflowDeclarationError([DeclarationProblem("", _TABLE)])
    problems: list[DeclarationProblem] = []
    name = document.get("name")
    if not isinstance(name, str) or not name:
        problems.append(DeclarationProblem("name", _NAME))
    tables = document.get("phases")
    if not isinstance(tables, list):
        problems.append(DeclarationProblem("phases", _PHASES))
        tables = []
    phases: list[Step | AgentPhase] = []
    fixed: set[str] = set()
    for index, table in enumerate(tables):
        key = f"phases[{index}]"
        phase, found = read_phase(table, registry, key=key, bundled=True)
        problems.extend(found)
        flag = table.get("fixed", False) if isinstance(table, Mapping) else False
        if not isinstance(flag, bool):
            problems.append(DeclarationProblem(f"{key}.fixed", _FIXED))
        if phase is not None:
            phases.append(phase)
            if flag is True:
                fixed.add(phase.name)
    if problems:
        raise WorkflowDeclarationError(problems)
    return Bundled(Workflow(str(name), tuple(phases)), frozenset(fixed))
```

- [ ] **Step 5: Run the tests**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/logic/test_bundled_workflows.py
```
Expected: all pass.

- [ ] **Step 6: Gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. (If `xarch` reports `bundled_workflows.py` as a file no test reaches, the new test file is misplaced: it must be exactly `tests/modules/workflow/application/logic/test_bundled_workflows.py`.)

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/bundled_workflows.py tests/modules/workflow/application/logic/test_bundled_workflows.py
git commit -m "workflow: the bundled task and integrate declarations and their reader

Plan-Hash: <the plan_hash input of the implement phase>"
```

---

### Task 5: The service builds `task` and `integrate` from the declarations

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (imports; `task`; `integrate`; delete `_verify_phase`)

**Interfaces:**
- Consumes: `TASK`, `INTEGRATE`, `read_bundled(document, registry) -> Bundled` (Task 4); `self.registry()` (unchanged); `self._fix_and_recheck(max_fixes)` (unchanged); `Workflow.phase_names`.
- Produces: `task(max_fixes=None) -> Workflow` and `integrate() -> Workflow`, same signatures, same docstrings, values `==` today's and digests equal to Task 1's pins.

- [ ] **Step 1: Confirm the pins are green before the change**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py tests/modules/workflow/application/services/test_checked_declared.py
```
Expected: all pass. These are the proof for this task: they must stay green and unedited after it.

- [ ] **Step 2: Replace the imports**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, replace everything from the first `from unlit...` import down to and including the `from unlit.modules.workflow.domain.results import (...)` block with:

```python
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.application.logic.bundled_workflows import INTEGRATE, TASK, read_bundled
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.prompt import INPUT_NAMES
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.application.ports.role_files import RoleFiles
from unlit.modules.workflow.application.services.check_service import CheckService
from unlit.modules.workflow.application.services.docs_commit_service import DocsCommitService
from unlit.modules.workflow.application.services.merge_gate_service import MergeGateService
from unlit.modules.workflow.application.services.plan_check_service import PlanCheckService
from unlit.modules.workflow.application.services.rollup import RollupService
from unlit.modules.workflow.application.services.verify import VerifyService
from unlit.modules.workflow.application.services.worktree_service import WorktreeService
from unlit.modules.workflow.contract import WorkflowDescription
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Retry, Step, Workflow
from unlit.modules.workflow.domain.results import FixResult
```

(Removed because only the literals or `_verify_phase` used them: the nine gates of `logic/gates.py`, `has_validated_plan`, and the result classes `CriticResult`, `ExploreResult`, `ImplementResult`, `PlanResult`, `ResolveResult`, `ReviewResult`, `SpecResult`. `agent_timeout`, `Goto`, `Retry`, `check_is_clean`, `no_findings_gate`, `FixResult` stay: `_fix_and_recheck`, `task(max_fixes)` and `registry` still use them.)

- [ ] **Step 3: Replace `task` and `integrate`, delete `_verify_phase`**

Replace the whole `task` method (from `def task(` through the closing `))` of its `return Workflow("task", (...))`) with:

```python
    def task(self, max_fixes: int | None = None) -> Workflow:
        """The `task` workflow, its steps the bound methods of the held services; two calls with the same `max_fixes`
        give equal workflows.

        With no `max_fixes`, the fourteen phases from `worktree` to `mark_done`. With a `max_fixes` of at least 1,
        seventeen: `check`, `fix` and `recheck` between `review` and `verify`, `check` skipping to `verify` on a clean
        report, and the fixer running at most `max_fixes` times."""
        workflow = read_bundled(TASK, self.registry()).workflow
        if max_fixes is None:
            return workflow
        at = workflow.phase_names.index("verify")
        checked = (
            Step("check", self._checks.run, when=check_is_clean, skip_to="verify"),
            *self._fix_and_recheck(max_fixes),
        )
        return Workflow(workflow.name, workflow.phases[:at] + checked + workflow.phases[at:])
```

Replace the whole `integrate` method with:

```python
    def integrate(self) -> Workflow:
        """The `integrate` workflow: `resolve`, judged by the held merge gate, then the `task` workflow's `verify`; two
        calls give equal workflows."""
        return read_bundled(INTEGRATE, self.registry()).workflow
```

Delete the whole `_verify_phase` method:

```python
    def _verify_phase(self) -> Step:
        return Step("verify", self._verify.run_suite, gates=(verification_passed_gate,))
```

`describe`, `repair`, `registry`, `check` and `_fix_and_recheck` stay exactly as they are. Do not catch `WorkflowDeclarationError`: a bundled declaration that does not read is a defect of the package.

- [ ] **Step 4: Run the proof**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 600 uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py tests/modules/workflow/application/services/test_checked_declared.py
```
Expected: all pass, including both digest pins of Task 1. If a pin fails, a table of `TASK`/`INTEGRATE` differs from the literal it replaced: compare the failing workflow phase by phase with `git show b1781066:unlit/modules/workflow/application/services/declared_workflows_service.py` (the literal before this card) and fix the table, never the pin.

- [ ] **Step 5: Run every gate**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1200 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: pytest all passed (nothing skipped or xfailed that was not before), `All checks passed!`, `OK: no violations`. Fix every violation by its `fix:` line; never loosen the profile.

- [ ] **Step 6: Prove no protected file changed**

Run:
```bash
git diff --stat b1781066 -- tests/ unlit/modules/workflow/adapters/bundles/ unlit/bootstrap/
```
Expected: exactly these five test paths and nothing else —
`tests/modules/workflow/application/logic/test_bundled_workflows.py`,
`tests/modules/workflow/application/logic/test_read_phase.py`,
`tests/modules/workflow/application/services/test_declared_workflows_service.py`,
`tests/modules/workflow/domain/test_declaration.py`,
`tests/modules/workflow/domain/test_errors.py`.
And `git diff b1781066 -- tests/` shows only added lines (`+`), apart from the import lines of `test_errors.py` and `test_declaration.py` named in Task 3.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py
git commit -m "workflow: task and integrate as bundled declarations

task() and integrate() are read from the TASK and INTEGRATE declarations
through read_bundled; task(max_fixes) splices the check phases in before
verify. Every workflow the service builds is equal to the literal it
replaces and keeps its digest. read_phase now accepts a binding-owned name
with bundled=True (see the earlier commit), a departure from the design's
\"everything else is read the same way\": the code wins.

Plan-Hash: <the plan_hash input of the implement phase>"
```

---

## Self-review against the spec

| Spec point | Task |
|---|---|
| 1.1 `TASK`, `INTEGRATE` in `bundled_workflows.py` | 4 |
| 1.2 / 3.2 `read_bundled`: per-table `read_phase(..., key=f"phases[{n}]", bundled=True)`, `fixed` judged, document judged, every problem, order, no partial workflow, `Bundled` returned, pure, document unchanged | 4 (every bullet has a test: names/order, fixed set, every problem, fixed non-bool, false accepted, document refusals, key-less text, order across document/tables/fixed, not mutated, raising stand-ins prove no call) |
| 1.3 / 3.3 `Bundled`, `WorkflowDeclarationError` (tuple, join, empty → `""`, `ValueError`, both import orders) | 3 |
| 1.4 / 3.4 service: `task()`, `task(max_fixes)` before `verify`, `integrate()`; literals, `_verify_phase`, dead imports deleted; contracts kept; error not caught | 5 |
| 1.5 / 3.0 `read_phase` accepts a binding-owned name with `bundled=True`, form still judged, docstring, commit message names the departure | 2 |
| 3.1 tables transcribed key for key, `fixed` only on `worktree`/`verify` in `TASK`, none in `INTEGRATE`, same `verify` content, no check names | 4 (`test_only_worktree_and_verify_are_fixed`, `test_verify_is_the_same_table_in_both_but_fixed_only_in_task`; check names absent because the stand-in registry lacks them), 5 (digest pins prove the transcription) |
| 4 error paths (all seven rows) | 4 |
| 5.1 pins pass on untouched code | 1 |
| 5.2, 5.3 named tests | 2, 3, 4 (every named test present under its spec name) |
| 5.4 untouched tests | 5 Step 6 |
| 6 constraints | Global Constraints; 5 Steps 5-6 |
<!-- task-pipeline: validated -->
