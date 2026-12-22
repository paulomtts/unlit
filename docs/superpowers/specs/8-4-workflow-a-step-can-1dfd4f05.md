# 8.4 workflow: a step can be heavy: design

Card `1dfd4f05` (milestone M08 Run ergonomics, re-cut; Story 8 "Steps hold slots"). Plan: Task 8.4 of
`docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` (lines 898-916). Parent spec:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md`, called **M08** below, section 8.1 (lines
190-199). Neither file is in this checkout's tree: read them with
`git show docs/m08-recut-spec:<path>`.

## 0. Step limit (read first)

**STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and
xarch; the verify step runs the gate.**

- In every step of this card (spec, plan, implement, review) never run `uv run pytest -q -n 4`, and never a whole
  folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with the run's temp
  folder on disk does not fit in it; steps of two earlier milestones were killed for this.
- Run only the test files named in section 6, plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
  verify step runs the full gate after review. The reviewer does not run the suite either.
- The plan must open with that exact first line (the bold sentence above, without the bold), and the implement and
  review steps obey it even where a methodology text says to run the project's whole suite.

## 1. Goal

A step of a workflow says whether it is **heavy**: whether running it runs a suite (CPU, memory, temp files) and so,
from card 8.5 on, must hold a `gate` slot. This card adds the mark and sets it; it does not act on it.

Observable result:

- `StepEntry` (the registry's entry for a named step) has `heavy: bool`, `False` unless given.
- `Step` (a deterministic phase) has `heavy: bool`, `False` unless given.
- A step read from a declaration table carries the `heavy` of the registry entry its `step` word names.
- In the registry of `DeclaredWorkflowsService`, the entries `run_suite` and `run_commands` are heavy, and no other
  entry is.
- `Workflow.digest()` does not read `heavy`: every pinned digest stays exactly as it is.

## 2. Inherited constraints

- M08 8.1 (lines 192-195): the `gate` class is held by "one suite: the steps `run_suite` and `run_commands`, and the
  verification of a merged base and of the integrated branch". This card marks the two steps; the verifications outside
  a walk are card 8.6.
- Plan Global Constraints (plan lines 20-42), each one verbatim in force:
  - A card changes at most about 300 lines of code and tests.
  - Every card leaves all three gates green: `uv run pytest -q -n 4`, `uv run ruff check`,
    `uv run xarch check --strict` (the full suite is run by the run's verify step, not by this card's steps; section 0).
  - Before creating or moving a file: `uv run xarch where <path>`. This card creates no file.
  - No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
    docstring is updated to the new contract.
  - Tests run real code and fake only the edges. No `Fake*` class is added; `architecture/unlit/unlit.yaml`, the guards
    and `tests/architecture/` are not edited.
  - Nothing under `tests/scenario/` is edited. **No workflow digest changes.** `SCHEMA_VERSION` stays 1.
  - Temporary files only through `tempfile` or `tmp_path` / the sandbox of `tests/fakes/edges.py`.
  - A test renamed or removed: update every row of `docs/project/engine-test-map/` that names it. This card renames
    and removes none.
  - No test asserts on the wall clock.

## 3. Behavior

### 3.1 The fields

| Type | File | New field | Default | Place |
|---|---|---|---|---|
| `StepEntry` | `unlit/modules/workflow/domain/declaration.py` | `heavy: bool` | `False` | last, after `texts` |
| `Step` | `unlit/modules/workflow/domain/phases.py` | `heavy: bool` | `False` | last, after `on_fail` |

Both types stay frozen dataclasses. Because the field is last and has a default, every existing positional and keyword
construction keeps working and keeps its meaning. Equality now includes `heavy`: `Step(..., heavy=True)` does not
equal the same `Step` without it, and `StepEntry(run, heavy=True)` does not equal `StepEntry(run)`.

Docstring contracts:

- `StepEntry`: adds that `heavy` says whether a step of this entry runs a suite and so holds a `gate` slot; `False`
  when not given.
- `Step`: adds that `heavy` says whether the step runs a suite and so holds a `gate` slot while it runs, and that it
  takes no part in `Workflow.digest`.

### 3.2 Reading a step

`read_phase` (`unlit/modules/workflow/application/logic/read_phase.py`) builds a `Step` whose `heavy` equals the
`heavy` of the `StepEntry` that the table's `step` word names. A declaration table has no `heavy` key: a table that
writes `heavy = true` is refused as today, with the problem `heavy`: "is not a key of a step" (the existing rule for any
unknown key; nothing new). So a declaration can never make a light step heavy or a heavy step light; only the
registry decides. The docstring of `read_phase` gains one sentence saying a step carries its entry's `heavy`.

When the table has a problem, the result is `None` with the problems, exactly as today; `heavy` has no error path.

### 3.3 The registry

`DeclaredWorkflowsService.registry(checked)` returns:

- `run_suite`: `StepEntry(verify.run_suite, heavy=True)`.
- `run_commands`: `StepEntry(verify.run_commands, texts=("step_commands",), heavy=True)`.
- every other step entry, with or without `checked` (`ensure_worktree`, `set_card_status`, `find_validated_plan`,
  `mark_validated`, `commit_documents`, `commit_plan`, `commit_spec`, `run_check`): `heavy=False`.

`run_check` stays light: M08 8.1 names only `run_suite` and `run_commands` for the `gate` class. The `registry`
docstring states which entries are heavy.

Consequences a caller sees, through the existing paths (`read_bundled`, `_compose` with `bundled=True`, and
`compose_flow`, which turns an own command step into `step: run_commands`):

- the bundled `task()` and `integrate()`: the only heavy phase is `verify`;
- a declared flow with an own command step (`[step.lint] run = [...]`): `lint` and `verify` are heavy, nothing else;
- the phases that `replace(...)` rebuilds in `declared_workflows_service.py` keep the `heavy` of the phase they copy.

### 3.4 The digest

`Workflow.digest()` (`phases.py`) is not changed. It builds each step's record from an explicit field list that does
not include `heavy`, so two workflows that differ only in a step's `heavy` have the same digest. The proof is that
every existing digest pin stays green unmodified while `verify` is now heavy: `TASK_DIGEST` and `INTEGRATE_DIGEST` of
`tests/modules/workflow/application/services/test_task_declared.py`, the pins of
`test_checked_declared.py`, and every test of `test_declared_digest.py`.

## 4. Error paths

None are added. `heavy` is a boolean set in code, never read from a file or a declaration. A declaration that writes
`heavy` meets the existing unknown-key problem (section 3.2).

## 5. Out of scope

- Holding a `gate` slot for a heavy step, `StepRunnerService(slots=...)`, `StepSettings.gates_max`, the compiler's
  re-queue on `SlotWaitInterrupted`: card 8.5.
- The verifications of a merged base and of the integrated branch outside a walk: card 8.6.
- The profile's `[resources]` keys and the walk's ceilings: cards 8.7 and 8.8.
- Any change to `Workflow.digest` or to any digest value (forbidden).
- A `heavy` key in declarations, or making `run_check` heavy.

## 6. Tests

All in files that exist; no file is created. Each command runs only the named files (section 0).

| Test | File | Tier | Why this tier |
|---|---|---|---|
| `test_a_step_of_a_heavy_entry_is_heavy` (new) | `tests/modules/workflow/application/logic/test_read_phase.py` | unit | `read_phase` is pure logic over a `Registry` the test builds from plain functions; no port, no disk |
| `test_verify_and_a_command_step_are_heavy_and_no_other_step_is` (new) | `tests/modules/workflow/application/services/test_declared_workflows_service.py` | integration | the heavy marks come from the registry bound to the real wired services (`declared()` over `wired()`); only that shows the real `task`, `integrate` and a composed flow |
| `test_the_registry_names_the_words_a_shortened_flow_needs_and_no_bundled_workflow_uses_them` (existing, one assertion updated) | same file | integration | its expected `run_commands` entry becomes `StepEntry(built.verify.run_commands, texts=("step_commands",), heavy=True)`; the assertion stays an exact equality, so this tightens, not loosens |
| every test, unmodified | `tests/modules/workflow/application/services/test_declared_digest.py` | integration | the digests of composed flows (with a command step, now heavy) stay as pinned |
| every test, unmodified | `tests/modules/workflow/application/services/test_task_declared.py`, `test_checked_declared.py` | integration | the absolute digest pins of `task`, `integrate`, `task(1)`, `task(2)`, `repair(n)` stay exactly as they are while `verify` is heavy |

`test_a_step_of_a_heavy_entry_is_heavy`: a `Registry` whose steps include one entry with `heavy=True` and one plain
entry; `read_phase` of a table naming the heavy one gives a `Step` with `heavy is True` and no problems; of the plain
one, `heavy is False`. The registry is built inside the test body, not at module level, so the other tests of the
file still collect and run before the change. Before the change this test fails with
`TypeError: StepEntry.__init__() got an unexpected keyword argument 'heavy'`; with only `StepEntry.heavy` added, it
fails with `AttributeError: 'Step' object has no attribute 'heavy'`, the failure the card names.

`test_verify_and_a_command_step_are_heavy_and_no_other_step_is`: over `built = declared()`, the names of the phases
that are `Step` instances with `heavy` true are exactly `{"verify"}` for `built.service.task()` and for
`built.service.integrate()`, and exactly `{"lint", "verify"}` for
`built.service.task(None, {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement"}}})`. Before the
change it fails with `AttributeError: 'Step' object has no attribute 'heavy'`.

Commands for the implement and review steps:

```
uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/services/test_declared_digest.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_checked_declared.py
uv run ruff check
uv run xarch check --strict
```

## 7. Size and commit

About 30 lines of code and tests across four source files and two test files, well under 300. No engine-test-map row
changes (no test renamed or removed). Commit message: `feat(workflow): the suite steps are marked heavy`.
