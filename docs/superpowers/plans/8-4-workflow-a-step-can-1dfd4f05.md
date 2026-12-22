STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

---

# 8.4 workflow: a step can be heavy Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `StepEntry` and `Step` carry `heavy: bool` (default `False`); `read_phase` copies the entry's `heavy` onto the step; the registry marks `run_suite` and `run_commands` heavy; no digest changes.

**Architecture:** Two new trailing defaulted dataclass fields in the workflow domain, one keyword in `read_phase._read_step`, two `heavy=True` in `DeclaredWorkflowsService.registry`. `Workflow.digest` builds its records from an explicit field list, so it is left alone and every digest pin proves it.

**Tech Stack:** Python 3, frozen dataclasses, pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/8-4-workflow-a-step-can-1dfd4f05.md` (prepended above).

## Global Constraints

- A card changes at most about 300 lines of code and tests.
- Every card leaves all three gates green: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict` (the full suite is run by the run's verify step, not by this card's steps).
- This card creates no file (so no `xarch where` is needed).
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched docstring is updated to the new contract.
- Tests run real code and fake only the edges. No `Fake*` class is added; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are not edited.
- Nothing under `tests/scenario/` is edited. **No workflow digest changes.** `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile` or `tmp_path`.
- No test is renamed or removed, so no row of `docs/project/engine-test-map/` changes.
- No test asserts on the wall clock.
- Never run `uv run pytest -q -n 4` or a whole folder; run only the files named in each step.

## Review Focus

1. A declaration table that writes `heavy = true` on a step: refused with `("heavy", "is not a key of a step")`, so a declaration can never make a step heavy. Pinned in Task 1 (`test_heavy_is_not_a_key_of_a_step`).
2. The checked `task(1)`: its `check`/`recheck` steps run `run_check`, which stays light; only `verify` is heavy. Pinned in Task 2's integration test.
3. `repair(1)`: built by `replace(...)` from the checked phases; it has no heavy phase (it holds `fix` and `recheck` only). Pinned in Task 2's integration test.
4. Equality: `Step(..., heavy=True) != Step(...)` and `StepEntry(f, heavy=True) != StepEntry(f)`, so an exact-equality assertion on the registry notices a lost mark. Pinned in Task 1 (`test_a_step_of_a_heavy_entry_is_heavy` compares with `==` against a `Step(..., heavy=True)`) and Task 2 (the tightened `run_commands` equality).
5. The digest: a workflow whose `verify` is now heavy keeps every pinned digest. Pinned by running the unmodified `test_declared_digest.py`, `test_task_declared.py`, `test_checked_declared.py` in Task 2.

---

### Task 1: `heavy` on `StepEntry` and `Step`, carried by `read_phase`

**Files:**
- Modify: `unlit/modules/workflow/domain/declaration.py` (class `StepEntry`, lines 40-48)
- Modify: `unlit/modules/workflow/domain/phases.py` (class `Step`, lines 37-53)
- Modify: `unlit/modules/workflow/application/logic/read_phase.py` (docstring of `read_phase`; `_read_step` return, lines 169-170)
- Test: `tests/modules/workflow/application/logic/test_read_phase.py` (append two tests at the end)

**Interfaces:**
- Consumes: nothing new.
- Produces: `StepEntry(run, args={}, texts=(), heavy: bool = False)`; `Step(name, run, args={}, gates=(), best_effort=False, when=None, skip_to=None, on_fail=None, heavy: bool = False)`; `read_phase` returns a `Step` whose `heavy` equals `registry.steps[table["step"]].heavy`.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/workflow/application/logic/test_read_phase.py` (the registry is built inside the test so the rest of the file still collects before the change):

```python
def test_a_step_of_a_heavy_entry_is_heavy():
    registry = dataclasses.replace(REGISTRY, steps={**REGISTRY.steps, "suite": StepEntry(run, heavy=True)})

    heavy, heavy_problems = read_phase({"name": "verify", "step": "suite"}, registry, key="")
    light, light_problems = read_phase({"name": "plan_check", "step": "plain"}, registry, key="")

    assert (heavy_problems, light_problems) == ((), ())
    assert heavy == Step("verify", run, heavy=True)
    assert (heavy.heavy, light.heavy) == (True, False)


def test_heavy_is_not_a_key_of_a_step():
    registry = dataclasses.replace(REGISTRY, steps={**REGISTRY.steps, "suite": StepEntry(run, heavy=True)})

    for step in ("suite", "plain"):
        phase, problems = read_phase({"name": "verify", "step": step, "heavy": step == "plain"}, registry, key="")
        assert (phase, pairs(problems)) == (None, (("heavy", "is not a key of a step"),))
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py`
Expected: the two new tests FAIL with `TypeError: StepEntry.__init__() got an unexpected keyword argument 'heavy'`; every other test of the file passes.

- [ ] **Step 3: Add `heavy` to `StepEntry`**

In `unlit/modules/workflow/domain/declaration.py`, replace the class `StepEntry` with:

```python
@dataclass(frozen=True)
class StepEntry:
    """The code of a named step, and for each argument a declaration may set, the values it may take; with no `args`, a
    fresh empty mapping. `texts` names the arguments a declaration may set to a list of one or more strings, none blank;
    `()` when none. `heavy` says whether a step of this entry runs a suite and so holds a `gate` slot; `False` when not
    given."""

    run: Callable[..., Any]
    args: Mapping[str, tuple[object, ...]] = field(default_factory=dict)
    texts: tuple[str, ...] = ()
    heavy: bool = False
```

- [ ] **Step 4: Run them again**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py`
Expected: `test_heavy_is_not_a_key_of_a_step` PASSES (the unknown-key rule already refuses `heavy`); `test_a_step_of_a_heavy_entry_is_heavy` FAILS with `TypeError: Step.__init__() got an unexpected keyword argument 'heavy'` (raised building the expected `Step`).

- [ ] **Step 5: Add `heavy` to `Step`**

In `unlit/modules/workflow/domain/phases.py`, replace the class docstring and field list of `Step` (keep `loop_back` unchanged) with:

```python
class Step:
    """A deterministic phase of a workflow.

    A step may run more than once for one walk (a resume re-runs a step whose completion was not checkpointed); it must
    be idempotent. When a gate fails it, the walk goes back to `on_fail` while its `max_loops` lasts; only a gate's
    verdict loops, a step that raises never does. `heavy` says whether the step runs a suite and so holds a `gate` slot
    while it runs; it takes no part in `Workflow.digest`.
    """

    name: str
    run: Callable[..., Any]
    args: Mapping[str, Any] = field(default_factory=dict)
    gates: tuple[Callable[..., Any], ...] = ()
    best_effort: bool = False
    when: Callable[..., bool] | None = None
    skip_to: str | None = None
    on_fail: Goto | None = None
    heavy: bool = False
```

Do not touch `Workflow.digest`.

- [ ] **Step 6: Run them again**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py`
Expected: `test_a_step_of_a_heavy_entry_is_heavy` FAILS on `assert heavy == Step("verify", run, heavy=True)` (the read step has `heavy=False`).

- [ ] **Step 7: Carry the entry's `heavy` in `read_phase`**

In `unlit/modules/workflow/application/logic/read_phase.py`, change the return at the end of `_read_step` to:

```python
    return Step(name, entry.run, args=args, gates=gates, best_effort=best_effort, when=when, skip_to=skip_to,
                on_fail=on_fail, heavy=entry.heavy)
```

and in the docstring of `read_phase`, replace the sentence

```
    A table with `step` is a step, one with `role` an agent phase; neither or both is one problem. Every problem's key is
```

with

```
    A table with `step` is a step, carrying the `heavy` of the registry entry its `step` names; one with `role` is an
    agent phase; neither or both is one problem. Every problem's key is
```

(re-wrap the following lines of that paragraph to at most 120 characters if ruff asks; keep the words unchanged).

- [ ] **Step 8: Run the tests, ruff and xarch**

Run:
```
uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py
uv run ruff check
uv run xarch check --strict
```
Expected: all tests of the file PASS; ruff and xarch clean.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/domain/declaration.py unlit/modules/workflow/domain/phases.py unlit/modules/workflow/application/logic/read_phase.py tests/modules/workflow/application/logic/test_read_phase.py
git commit -m "feat(workflow): a step carries its entry's heavy mark"
```

---

### Task 2: the registry marks `run_suite` and `run_commands` heavy

**Files:**
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (`registry`, lines 147-177)
- Test: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (line 301 updated; one test added after `test_a_command_step_runs_its_own_commands`, which ends near line 440)

**Interfaces:**
- Consumes: `StepEntry(..., heavy=True)` and `Step.heavy` from Task 1.
- Produces: `DeclaredWorkflowsService.registry(checked)` whose `steps["run_suite"].heavy` and `steps["run_commands"].heavy` are `True` and every other entry's is `False`; card 8.5 reads `Step.heavy` of the walked phases.

- [ ] **Step 1: Write the failing test and tighten the existing assertion**

In `tests/modules/workflow/application/services/test_declared_workflows_service.py`, change line 301 from

```python
        assert registry.steps["run_commands"] == StepEntry(built.verify.run_commands, texts=("step_commands",))
```

to

```python
        assert registry.steps["run_commands"] == StepEntry(
            built.verify.run_commands, texts=("step_commands",), heavy=True)
        assert {name for name, entry in registry.steps.items() if entry.heavy} == {"run_suite", "run_commands"}
```

Then add this test directly after `test_a_command_step_runs_its_own_commands`:

```python
def heavy_names(workflow: Workflow) -> set[str]:
    return {phase.name for phase in workflow.phases if isinstance(phase, Step) and phase.heavy}


def test_verify_and_a_command_step_are_heavy_and_no_other_step_is():
    service = declared().service
    edits = {"step": {"lint": {"run": ["ruff check", "ty check"], "after": "implement"}}}

    assert heavy_names(service.task()) == {"verify"}
    assert heavy_names(service.integrate()) == {"verify"}
    assert heavy_names(service.task(None, edits)) == {"lint", "verify"}
    assert heavy_names(service.task(1)) == {"verify"}
    assert heavy_names(service.repair(1)) == set()
```

(`Workflow` and `Step` are already imported at the top of the file.)

- [ ] **Step 2: Run the file to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/services/test_declared_workflows_service.py`
Expected: `test_verify_and_a_command_step_are_heavy_and_no_other_step_is` FAILS (`set() == {'verify'}` is false) and `test_the_registry_names_the_words_a_shortened_flow_needs_and_no_bundled_workflow_uses_them` FAILS on the `run_commands` equality; the rest pass.

- [ ] **Step 3: Mark the two entries heavy**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, in `registry`, change the two lines

```python
            "run_suite": StepEntry(self._verify.run_suite),
            "run_commands": StepEntry(self._verify.run_commands, texts=("step_commands",)),
```

to

```python
            "run_suite": StepEntry(self._verify.run_suite, heavy=True),
            "run_commands": StepEntry(self._verify.run_commands, texts=("step_commands",), heavy=True),
```

and replace the docstring's last sentence

```
        Each call returns a new `Registry` with new tables; two calls with the same `checked` compare equal."""
```

with

```
        The entries `run_suite` and `run_commands` are heavy and no other is. Each call returns a new `Registry` with new
        tables; two calls with the same `checked` compare equal."""
```

- [ ] **Step 4: Run the named tests, ruff and xarch**

Run:
```
uv run pytest -q tests/modules/workflow/application/logic/test_read_phase.py tests/modules/workflow/application/services/test_declared_workflows_service.py tests/modules/workflow/application/services/test_declared_digest.py tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_checked_declared.py
uv run ruff check
uv run xarch check --strict
```
Expected: every test PASSES, the digest files unmodified (if a digest pin fails, the digest was touched: revert that change, never edit a pin); ruff and xarch clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/services/declared_workflows_service.py tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "feat(workflow): the suite steps are marked heavy"
```
<!-- task-pipeline: validated -->
