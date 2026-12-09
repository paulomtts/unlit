# 07.1.3 workflow: task and integrate as bundled declarations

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

## 1. What it delivers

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

## 2. What it builds on, as landed (the code wins)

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

## 3. The contract

### 3.0 `read_phase` accepts `worktree` in a bundled table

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

### 3.1 `TASK` and `INTEGRATE`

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

### 3.2 `read_bundled(document, registry) -> Bundled`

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

### 3.3 `Bundled` and `WorkflowDeclarationError`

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

### 3.4 The service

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

## 4. Error paths

| Input | Answer |
|---|---|
| a table naming an unknown step | `WorkflowDeclarationError`, a problem `phases[<n>].step` with `read_phase`'s message |
| a table with no `name` | a problem `phases[<n>].name` (`is required`) |
| problems in several tables | one error with all of them, in index order |
| `fixed` not a boolean (`"yes"`, `1`) | a problem `phases[<n>].fixed`: `must be a boolean` |
| `phases` missing or not a list | a problem `phases`: `must be a list of tables` |
| `name` missing, empty or not a string | a problem `name`: `must be a non-empty string` |
| `document` not a mapping | a problem `""`: `must be a table`; the error's text is the message alone |

## 5. Tests

Tests first (card; plan Task 3, Steps 1-3). The pins are written and run on the untouched service and pass **before**
any code changes; the refusals' tests fail first for the right reason. No test asserts on the wall clock; nothing is
skipped or marked as expected to fail.

### 5.1 Pins of today's values — integration tier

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

### 5.2 The constants and the reader — unit tier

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

### 5.3 The records — unit tier

`tests/modules/workflow/domain/test_errors.py` (add `WorkflowDeclarationError` to its import list) and
`tests/modules/workflow/domain/test_declaration.py`: unit, plain records.

- `test_a_declaration_error_holds_its_problems_and_joins_them`: from a list of `DeclarationProblem("gates[1]", "a")`
  and `DeclarationProblem("", "b")`: `problems` is a tuple equal to the two in order; `str(error) == "gates[1]: a; b"`;
  it is a `ValueError`.
- `test_a_bundled_record_compares_by_value`: two `Bundled` of equal workflows and fixed sets are equal; it is frozen.

### 5.4 What stays as it is

`test_task_declared.py`, `test_integrate_declared.py`, `test_checked_declared.py`, `test_describe_workflows.py`, every
`test_walk_*.py` and every existing test of `test_declared_workflows_service.py` stay unedited and green; `git diff
--stat` names none of them (card; plan Task 3, Step 5). They are the proof that `task()`, `task(max_fixes)` and
`integrate()` are equal to today's, phase by phase and callable by callable.

## 6. Constraints inherited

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

## 7. Out of scope

- 06's check phases as data (`CHECK_PHASES`), `repair` built from tables, and the pins of `repair`'s digests: card
  07.1.4.
- Any meaning of `fixed` (refusing to remove a phase): no later card reads it; `read_flow` decides (revised plan,
  line 93).
- A repository's edits, `read_edits`, `apply_edits`, `compose_flow`, `read_flow`, the profile, `runs`, `bootstrap/`
  and `profile check`: later cards of the milestone.
- Bundled declarations as files (design question 1, line 436: data in the package).
- Calling `Workflow.validate` from `read_bundled`.
