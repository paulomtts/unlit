# 07.1.1 workflow: the registry of named steps and gates — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `DeclaredWorkflowsService.registry(checked: bool = False)` returns a `Registry`: four tables mapping a word to the very step, gate, predicate and result record today's `task()`, `task(max_fixes)` and `integrate()` use.

**Architecture:** Three frozen records (`DeclarationProblem`, `StepEntry`, `Registry`) and the constant `UNDECLARABLE_PHASE_NAMES` live in a new domain file `workflow/domain/declaration.py`. The plain (unbound) gates, predicates and result classes of the unchecked workflows are three read-only constants in a new pure file `workflow/application/logic/registry_names.py`. The service method copies those constants into new dicts, adds the bound methods of the services it already holds, and, with `checked=True`, the six check names. Nothing reads the registry yet; no workflow, digest or binding changes.

**Tech Stack:** Python 3.12, `pydantic` (domain only), `pytest`, `ruff`, `xarch`, `uv`.

**Spec:** `docs/superpowers/specs/07-1-1-workflow-the-ced5df5c.md` (reproduced in full below the header, under "The spec").

## Global Constraints

- Gates, all three green at the end of the task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Before every test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore`, `# pragma:`) stay.
- Docstrings state the contract only (what a caller can rely on), not history, implementation or a comparison with `am`.
- Never loosen the profile, a guard, a gate or an existing test. No existing test changes or turns red.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Run `uv run xarch where <path>` before creating each file (the outputs are recorded under "File structure").
- `task()`, `task(max_fixes)`, `integrate()`, `repair()`, `describe()` and `check()` are untouched; the digests stay `1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` (`task`) and `cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (`integrate`).
- Nothing in `unlit/bootstrap/` changes. No contract export is added. No section in `docs/project/engine-deviations.md`.
- `application/logic/` may use no third-party library: `registry_names.py` does not import `pydantic`.
- `domain/declaration.py` imports only `workflow/domain/`, `kernel/`, the standard library and `pydantic`; no clock, no I/O.
- Tests: nothing skipped, nothing on the wall clock, no `#` comments; the unit tests import no fakes.
- Never run `git commit` for anything but the commit step below; never `pkill`/`killall`; stop a stuck test with `timeout 600 uv run pytest ...`.

## Review Focus

1. **`plan_hash` bound to the wrong function.** `gates.py` holds both `plan_hash_gate` (line 179) and `plan_hash_gate_adapter` (line 314); the `review` phase uses the adapter. A reader of the registry must get the adapter. Pinned in Task 1 by `test_the_gates_are_the_plain_gate_functions` (`is plan_hash_gate_adapter`, `is not plan_hash_gate`) and `test_every_entry_is_the_code_todays_task_and_integrate_use`.
2. **A caller changing a registry table it was handed** (07.1.2's reader, or a test, does `registry.gates["x"] = f`): the next `registry()` call and the module constants `GATES`, `PREDICATES`, `RESULTS` must not see it. Pinned in Task 1 by `test_a_changed_table_does_not_reach_the_next_registry`.
3. **Two services in one process** (a board run walks two repositories): each registry holds its own service's bound methods, so the two registries differ. Pinned in Task 1 by `test_two_services_build_registries_apart`.
4. **A gate, predicate or result today's workflows use that the registry does not name** (07.1.3 could not declare `task` with it): every gate, `when` and agent `result` of `task(1)` and `integrate()` must be a value of `registry(checked=True)`. Pinned in Task 1 by `test_every_gate_predicate_and_result_todays_workflows_use_is_named`.
5. **Two default `StepEntry`s sharing one mutable `args` mapping**: a fresh empty mapping per instance. Pinned in Task 1 by `test_a_step_entry_defaults_to_no_arguments` (`is not`).

---

## The spec

# 07.1.1 workflow: the registry of named steps and gates

Card `ced5df5c-a701-4d40-ad59-7cbb124d1b47`, subtask of story S1 (`0a652892`) of milestone M07.

Parent design: `docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md` on the branch `m07-spec`
(commit `320042c9`), cited below as **P** with its line numbers. Parent plan: Task 1 of
`docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md` on the same branch, cited as **PP**.

## 1. What this card delivers

A **registry**: four tables that map a word to the code it stands for (steps, gates, predicates, result records), built
by `DeclaredWorkflowsService.registry(checked: bool = False)`. It is the vocabulary that card 07.1.2's phase reader and
card 07.1.3's bundled declarations will resolve words through. On this card nothing reads it: no workflow, digest,
event, binding, stored row or output changes.

Also delivered: the records the later cards share (`DeclarationProblem`, `StepEntry`, `Registry`) and the constant
`UNDECLARABLE_PHASE_NAMES`.

## 2. Phase 06 recheck (P section 12, rows c and d, P:421-422)

Phase 06 has landed. Every name this card relies on exists in the code under the spec's name, so nothing deviates from
P:

| Claim | Landed code |
|---|---|
| step `run_check` is `CheckService.run` | `unlit/modules/workflow/application/services/check_service.py:36`, used by the `check` and `recheck` steps of `task(max_fixes)` |
| gate `no_findings` is `no_findings_gate` (a plain function) | `unlit/modules/workflow/application/logic/check_gates.py:11` |
| gates `protected_untouched`, `fix_committed` are `CheckService.protected_untouched_gate`, `.fix_committed_gate` (bound methods) | `check_service.py:82`, `:108`; used as the `fix` phase's gates (`declared_workflows_service.py:202`) |
| predicate `check_is_clean` (a plain function) | `check_gates.py:6` |
| result `fix` is `FixResult` | `unlit/modules/workflow/domain/results.py:101` |
| the binding gains `checks` and `protected` only for a checked run (row d) | `unlit/modules/workflow/application/services/walk_service.py:140-144` (set only when `check_commands` is given) |
| `DeclaredWorkflowsService` holds `CheckService` | its constructor argument `checks` |

Consequence (row d): `checks` and `protected` are in `UNDECLARABLE_PHASE_NAMES`, and the check names are in the
registry only when `checked=True`.

## 3. Observable behavior

### 3.1 The records (`unlit/modules/workflow/domain/declaration.py`, new; P:63-81, P:267-268)

All three are frozen dataclasses: assigning a field raises `dataclasses.FrozenInstanceError`; two instances built from
equal values compare equal.

- `DeclarationProblem(key: str, message: str)`: one thing wrong with a declaration; `key` is a path into the table
  (`gates[1]`, `args.status`). This card only defines it; nothing produces one yet.
- `StepEntry(run: Callable[..., Any], args: Mapping[str, tuple[object, ...]] = <empty>)`: the code of a step and, for
  each argument a declaration may set, the values it may take (P:79-80). The default is a fresh empty mapping per
  instance (no shared mutable default), so `StepEntry(f).args == {}`.
- `Registry(steps: Mapping[str, StepEntry], gates: Mapping[str, Callable[..., Any]], predicates: Mapping[str,
  Callable[..., bool]], results: Mapping[str, type[BaseModel]])` (P:72-77).

`UNDECLARABLE_PHASE_NAMES: frozenset[str]` (P:140-142): exactly the eleven keys of `RESERVED_CONTEXT_KEYS`
(`unlit/modules/workflow/domain/gate_verdict.py:6-18`: `card`, `card_details`, `parent_story_details`, `branch`,
`base`, `base_branch`, `worktree`, `repo_dir`, `commands`, `spec_path`, `plan_path`) and the eleven other names
`result`, `feedback`, `repo_documents`, `suite_cmds`, `allow_no_verification`, `caller_provided`,
`provided_verification`, `merge_tip`, `conflict_files`, `checks`, `protected`: twenty-two names, no more. It is built
from `RESERVED_CONTEXT_KEYS` so the two cannot drift apart.

The module imports only `workflow/domain/`, `kernel/`, the standard library and `pydantic` (`xarch where`: domain may
use `pydantic`); no clock, no I/O.

### 3.2 The plain names (`unlit/modules/workflow/application/logic/registry_names.py`, new; P:105-107)

Three read-only mappings (`types.MappingProxyType`; assigning a key raises `TypeError`), holding only plain functions
and classes and only the **unchecked** names:

- `GATES`: `exploration_output`, `verification`, `critic_blockers`, `stale_branch`, `implement_blocked`,
  `review_blockers`, `review`, `verification_passed` → the function of that name plus `_gate` in
  `application/logic/gates.py`; `plan_hash` → `plan_hash_gate_adapter` (**not** `plan_hash_gate`, a different
  function at `gates.py:179`).
- `PREDICATES`: `has_validated_plan` → `application/logic/plan_check.has_validated_plan`.
- `RESULTS`: `explore`, `critic`, `spec`, `plan`, `implement`, `review`, `resolve` → `ExploreResult`, `CriticResult`,
  `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult`.

Not in them: `merge_completed` (a bound method), and every check name (`no_findings`, `check_is_clean`, `fix`), plain
or not: those enter only through `registry(checked=True)` (section 3.3). `application/logic/` may use no third-party
library, so the file does not import `pydantic`.

### 3.3 `DeclaredWorkflowsService.registry(checked: bool = False) -> Registry` (P:83-103)

Built from the services the service already holds; no new constructor argument, no I/O, no role load.

With `checked=False` (or no argument):

| Table | Names, exactly | Code |
|---|---|---|
| steps | `ensure_worktree` | `StepEntry(self._worktree.ensure, {"fast_forward": (True, False)})` |
| steps | `set_card_status` | `StepEntry(self._rollup.set_status, {"status": ("in_progress", "done")})` |
| steps | `find_validated_plan`, `mark_validated` | `self._plan_check.find_validated_plan`, `.mark_validated`, no args |
| steps | `commit_documents` | `self._docs_commit.commit_documents`, no args |
| steps | `run_suite` | `self._verify.run_suite`, no args |
| gates | the nine of `GATES`, and `merge_completed` | `GATES`'s values; `self._merge_gate.merge_completed_gate` |
| predicates | `has_validated_plan` | `PREDICATES`'s value |
| results | the seven of `RESULTS` | `RESULTS`'s values |

With `checked=True`, everything above plus (P:99-103): the step `run_check` → `StepEntry(self._checks.run)` with no
args; the gates `no_findings` → `no_findings_gate`, `protected_untouched` → `self._checks.protected_untouched_gate`,
`fix_committed` → `self._checks.fix_committed_gate`; the predicate `check_is_clean` → `check_is_clean`; the result
`fix` → `FixResult`.

Every entry is the very code today's `task()`, `task(max_fixes)` and `integrate()` use: a bound method equal (`==`)
to the one in the phase, a plain function or class identical (`is`).

Each call returns a new `Registry` whose four tables are new mappings, never the module constants themselves; two calls
with the same `checked` compare equal; `registry()` and `registry(checked=True)` differ.

### 3.4 What does not change (P section 10, P:377-393)

`task()`, `task(max_fixes)`, `integrate()`, `repair()`, `describe()` and `check()` are untouched; the digests stay
`1c951e88bc6d72dadcb5d3a4b18f58f9c9f75ac47302fdaaadea4d347314de62` (`task`) and
`cb44e780882478f93ccecd837b5ca48ade65f08ddc734202594196267036c4d1` (`integrate`), and 06's checked digests stay
as pinned. No existing test changes or turns red. Nothing in `unlit/bootstrap/` changes. No contract export is added
(`DeclarationProblem` is published by card 07.1.6, P:281-283).

### 3.5 Error paths

None at runtime: `registry` takes a boolean and reads only held references; it raises nothing of its own. The records
validate nothing (the reader of 07.1.2 does). The only failure modes are structural and pinned by tests: a missing or
extra name, a wrong callable (above all `plan_hash_gate` for `plan_hash_gate_adapter`), a check name leaking into the
unchecked registry, a shared mutable table.

## 4. Tests

Tests are written first; each fails before the code exists (no module, no attribute) and passes after. Style follows
`docs/project/testing.md`; nothing skipped, nothing on the wall clock; no `#` comments.

### 4.1 Unit: `tests/modules/workflow/domain/test_declaration.py` (new)

Unit tier because `declaration.py` is `domain/` (`xarch where` names this file as its unit test; P:399). Imports only
`workflow/domain/` and the standard library; no fakes. Style model: `tests/modules/workflow/domain/test_phases.py`.

- `test_a_declaration_problem_is_frozen_and_compares_by_value`
- `test_a_step_entry_defaults_to_no_arguments` (and two default entries do not share one mapping)
- `test_a_step_entry_is_frozen_and_compares_by_value`
- `test_a_registry_is_frozen_and_compares_by_value` (stand-in callables, a domain result class)
- `test_the_undeclarable_names_are_the_reserved_keys_and_these_eleven`: equality with
  `set(RESERVED_CONTEXT_KEYS) | {eleven names}` and `len == 22`.

### 4.2 Unit: `tests/modules/workflow/application/logic/test_registry_names.py` (new)

Unit tier because `registry_names.py` is a pure `application/logic/` file and `xarch where` names this mirroring file
as its unit test (the card's rules ask for it; `xarch check --strict` does not fail without it).

- `test_the_gates_are_the_plain_gate_functions`: exact key set; each value `is` the function named key + `_gate`, and
  `GATES["plan_hash"] is plan_hash_gate_adapter` and `is not plan_hash_gate`.
- `test_the_predicates_and_results_are_these`: exact contents of `PREDICATES` and `RESULTS` by identity.
- `test_no_bound_method_or_check_name_is_a_plain_name`: `merge_completed`, `no_findings`, `protected_untouched`,
  `fix_committed`, `check_is_clean`, `fix` are in none of the three.
- `test_the_plain_names_are_read_only`: assigning a key of each raises `TypeError`.

### 4.3 Integration: `tests/modules/workflow/application/services/test_declared_workflows_service.py` (add)

Integration tier because `registry` is a service method; the tests build it through `declared()` in the sibling
`declared_workflows.py` (fakes from `tests/fakes/`), whose `Declared` record gives the very service instances. The
four names below are pinned by the card and PP; bodies follow PP Task 1 Step 1, extended as stated.

- `test_the_registry_names_exactly_these`: PP's four sorted lists.
- `test_a_step_may_be_given_only_these_arguments`: PP's mapping of the two steps with args.
- `test_every_entry_is_the_code_todays_task_and_integrate_use`: PP's five assertions, plus every step against its
  phase in `task()` (`set_card_status` ↔ `mark_in_progress` and `mark_done`, `find_validated_plan` ↔ `plan_check`,
  `mark_validated`, `commit_documents` ↔ `docs_commit`), `has_validated_plan` `is` `task().phase("plan_check").when`,
  and each agent phase's `result` `is` its registry entry: `explore`, `spec`, `plan`, `implement` and `review` under
  their own names, `validate_spec` and `validate_plan` under `critic` (there is no result named after either), and
  `integrate().phase("resolve")` under `resolve`.
- `test_with_a_checker_the_registry_also_names_the_check_phases` **[06]**: `registry(checked=True)` holds the six
  check names, each equal to the code in `task(1)` (`run_check` ↔ `check` and `recheck`, `no_findings` ↔ `recheck`'s
  gate, the two bound gates ↔ `fix`'s gates, `check_is_clean` ↔ `check`'s `when`, `fix` ↔ `fix`'s result), plus all
  the unchecked names; `registry()` holds none of the six.
- `test_each_call_builds_a_new_equal_registry`: `registry() == registry()`, `registry() != registry(checked=True)`,
  the tables of two calls are not the same objects, and none is `GATES`, `PREDICATES` or `RESULTS`.

The existing tests of `test_declared_workflows_service.py`, `test_task_declared.py`, `test_integrate_declared.py`
and `test_checked_declared.py` (digest pins included) stay untouched and green.

## 5. Out of scope

- Reading a phase table (`read_phase`, card 07.1.2); the bundled declarations `TASK`/`INTEGRATE` and the `fixed` key
  (07.1.3); the check phases as a declaration (07.1.4); `Bundled`, `Addition`, `TaskEdits`, `read_edits`,
  `apply_edits`, `shape_problems` (07.1.5); `WorkflowDeclarationError`, `task(edits=…)`, `describe(task_edits=…)`,
  publishing `DeclarationProblem` in the contract (07.1.6).
- Any change to `task()`, `integrate()`, `repair()`, `describe()`, `check()`, a digest, the walk or its binding.
- `profile`, `runs`, `cli`, `bootstrap/` (stories S2, S3); scenarios and recordings; `docs/roadmap.html`;
  everything of P section 14.
- A deviation section in `docs/project/engine-deviations.md`: the milestone's one deviation lands with the card that
  changes behavior, not here.

## 6. Hand-off to the planner

Follow the writing-plans format. One task suffices (files and tests are one deliverable): files
`unlit/modules/workflow/domain/declaration.py` (create), `unlit/modules/workflow/application/logic/registry_names.py`
(create), `unlit/modules/workflow/application/services/declared_workflows_service.py` (add `registry`, import
`registry_names` and `declaration`), and the three test files of section 4. Run `uv run xarch where <path>` before
creating each file. `export TMPDIR=/home/mtts/.cache/ur-tmp` before test runs. Gates: `uv run pytest -q`,
`uv run ruff check`, `uv run xarch check --strict`.

---

## File structure

| File | Status | Responsibility | `xarch where` |
|---|---|---|---|
| `unlit/modules/workflow/domain/declaration.py` | create | the records `DeclarationProblem`, `StepEntry`, `Registry` and the constant `UNDECLARABLE_PHASE_NAMES` | `domain/` of `workflow`; may import own `domain/`, `kernel/`, `kernel/logic/`; library `pydantic`; no clock, no I/O; unit test `tests/modules/workflow/domain/test_declaration.py` |
| `unlit/modules/workflow/application/logic/registry_names.py` | create | the read-only tables `GATES`, `PREDICATES`, `RESULTS` of plain functions and classes (unchecked names only) | `application/logic/` of `workflow`; may import own `application/logic/`, `domain/`, `kernel/`, `kernel/logic/`; libraries: none; unit test `tests/modules/workflow/application/logic/test_registry_names.py` |
| `unlit/modules/workflow/application/services/declared_workflows_service.py` | modify | add `registry(checked=False)`; import `registry_names` and `declaration` | (existing) |
| `tests/modules/workflow/domain/test_declaration.py` | create | unit tests of the records and the constant | unit tier, no fakes, imports own `domain/` only |
| `tests/modules/workflow/application/logic/test_registry_names.py` | create | unit tests of the three tables | unit tier, no fakes, imports own `application/logic/` and `domain/` |
| `tests/modules/workflow/application/services/test_declared_workflows_service.py` | modify (append only) | integration tests of `registry` through `declared()` | integration tier; fakes allowed (through `declared()`) |

Facts the code below relies on (checked in the current tree):

- `RESERVED_CONTEXT_KEYS` is a tuple of eleven names in `unlit/modules/workflow/domain/gate_verdict.py:6-18`.
- `gates.py` defines `exploration_output_gate`, `verification_gate`, `critic_blockers_gate`, `stale_branch_gate`, `implement_blocked_gate`, `review_blockers_gate`, `review_gate`, `verification_passed_gate`, `plan_hash_gate` (line 179, NOT the registry's) and `plan_hash_gate_adapter` (line 314, the registry's).
- `check_gates.py` defines `check_is_clean` (line 6) and `no_findings_gate` (line 11); `plan_check.py` defines `has_validated_plan` (line 61).
- `domain/results.py` defines `ExploreResult`, `CriticResult`, `SpecResult`, `PlanResult`, `ImplementResult`, `ReviewResult`, `ResolveResult`, `FixResult`.
- In `DeclaredWorkflowsService.task()`: phase `worktree` runs `self._worktree.ensure`; `mark_in_progress` and `mark_done` run `self._rollup.set_status`; `plan_check` runs `self._plan_check.find_validated_plan` with `when=has_validated_plan`; `mark_validated` runs `self._plan_check.mark_validated`; `docs_commit` runs `self._docs_commit.commit_documents`; `verify` runs `self._verify.run_suite`. `task(1)` adds `check` (`self._checks.run`, `when=check_is_clean`), `fix` (gates `self._checks.protected_untouched_gate`, `self._checks.fix_committed_gate`, result `FixResult`) and `recheck` (`self._checks.run`, gates `(no_findings_gate,)`). `integrate()`'s `resolve` has gates `(self._merge_gate.merge_completed_gate,)` and result `ResolveResult`.
- Two bound methods compare equal (`==`) exactly when they are the same function bound to the same instance; `is` is false between two accesses of a bound method, so bound entries are compared with `==`, plain functions and classes with `is`.
- `tests/modules/workflow/application/services/declared_workflows.py` has `declared(roles=None) -> Declared`; `Declared` has fields `service`, `worktree`, `plan_check`, `docs_commit`, `rollup`, `verify`, `merge_gate`, `checks` — the very instances the service holds.

---

### Task 1: the registry of named steps and gates

**Files:**
- Create: `unlit/modules/workflow/domain/declaration.py`
- Create: `unlit/modules/workflow/application/logic/registry_names.py`
- Modify: `unlit/modules/workflow/application/services/declared_workflows_service.py` (imports at lines 3-40; new method after `repair`, before `check`, around line 168)
- Test (create): `tests/modules/workflow/domain/test_declaration.py`
- Test (create): `tests/modules/workflow/application/logic/test_registry_names.py`
- Test (modify, append only): `tests/modules/workflow/application/services/test_declared_workflows_service.py`

**Interfaces:**
- Consumes: `RESERVED_CONTEXT_KEYS` (`unlit/modules/workflow/domain/gate_verdict.py`); the gate functions above; `declared()` / `Declared` from `tests/modules/workflow/application/services/declared_workflows.py`.
- Produces, in `unlit/modules/workflow/domain/declaration.py`:
  - `DeclarationProblem(key: str, message: str)` — frozen dataclass.
  - `StepEntry(run: Callable[..., Any], args: Mapping[str, tuple[object, ...]] = field(default_factory=dict))` — frozen dataclass.
  - `Registry(steps: Mapping[str, StepEntry], gates: Mapping[str, Callable[..., Any]], predicates: Mapping[str, Callable[..., bool]], results: Mapping[str, type[BaseModel]])` — frozen dataclass.
  - `UNDECLARABLE_PHASE_NAMES: frozenset[str]` — 22 names.
- Produces, in `unlit/modules/workflow/application/logic/registry_names.py`: `GATES: Mapping[str, Callable[..., Any]]`, `PREDICATES: Mapping[str, Callable[..., bool]]`, `RESULTS: Mapping[str, type]`, each a `types.MappingProxyType`.
- Produces: `DeclaredWorkflowsService.registry(self, checked: bool = False) -> Registry`. Cards 07.1.2 and 07.1.3 use these exact names.

- [ ] **Step 1: Write the failing unit tests of the records**

Create `tests/modules/workflow/domain/test_declaration.py`:

```python
import dataclasses

import pytest

from unlit.modules.workflow.domain.declaration import UNDECLARABLE_PHASE_NAMES, DeclarationProblem, Registry, StepEntry
from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS
from unlit.modules.workflow.domain.results import CriticResult, ExploreResult

OTHER_UNDECLARABLE = {
    "result",
    "feedback",
    "repo_documents",
    "suite_cmds",
    "allow_no_verification",
    "caller_provided",
    "provided_verification",
    "merge_tip",
    "conflict_files",
    "checks",
    "protected",
}


def run_a(worktree): return {"ok": True}
def run_b(worktree): return {"ok": True}
def gate_a(result): return None
def when_a(state): return True


def registry(**tables):
    return Registry(**{
        "steps": {"a": StepEntry(run_a)},
        "gates": {"a": gate_a},
        "predicates": {"a": when_a},
        "results": {"a": ExploreResult},
    } | tables)


def test_a_declaration_problem_is_frozen_and_compares_by_value():
    problem = DeclarationProblem("gates[1]", "no gate named 'nope'")
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(problem, "key", "args.status")
    assert (
        problem == DeclarationProblem("gates[1]", "no gate named 'nope'"),
        problem == DeclarationProblem("args.status", "no gate named 'nope'"),
        problem == DeclarationProblem("gates[1]", "another message"),
    ) == (True, False, False)


def test_a_step_entry_defaults_to_no_arguments():
    first, second = StepEntry(run_a), StepEntry(run_a)
    assert (first.args, first.args is second.args) == ({}, False)


def test_a_step_entry_is_frozen_and_compares_by_value():
    entry = StepEntry(run_a, {"status": ("in_progress", "done")})
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(entry, "run", run_b)
    assert (
        entry == StepEntry(run_a, {"status": ("in_progress", "done")}),
        entry == StepEntry(run_b, {"status": ("in_progress", "done")}),
        entry == StepEntry(run_a, {"status": ("done",)}),
        entry == StepEntry(run_a),
    ) == (True, False, False, False)


def test_a_registry_is_frozen_and_compares_by_value():
    built = registry()
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(built, "gates", {})
    assert (
        built == registry(),
        built == registry(steps={"a": StepEntry(run_b)}),
        built == registry(gates={"b": gate_a}),
        built == registry(predicates={}),
        built == registry(results={"a": CriticResult}),
    ) == (True, False, False, False, False)


def test_the_undeclarable_names_are_the_reserved_keys_and_these_eleven():
    assert UNDECLARABLE_PHASE_NAMES == frozenset(set(RESERVED_CONTEXT_KEYS) | OTHER_UNDECLARABLE)
    assert (len(UNDECLARABLE_PHASE_NAMES), isinstance(UNDECLARABLE_PHASE_NAMES, frozenset)) == (22, True)
```

- [ ] **Step 2: Run it and see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/domain/test_declaration.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.declaration'`.

- [ ] **Step 3: Write the records**

Create `unlit/modules/workflow/domain/declaration.py`:

```python
"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, and the phase names a declaration may not use."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.gate_verdict import RESERVED_CONTEXT_KEYS

UNDECLARABLE_PHASE_NAMES: frozenset[str] = frozenset(RESERVED_CONTEXT_KEYS) | frozenset({
    "result",
    "feedback",
    "repo_documents",
    "suite_cmds",
    "allow_no_verification",
    "caller_provided",
    "provided_verification",
    "merge_tip",
    "conflict_files",
    "checks",
    "protected",
})
"""The names a declared phase may not take: every key of `RESERVED_CONTEXT_KEYS` and the other names the walk's binding
owns."""


@dataclass(frozen=True)
class DeclarationProblem:
    """One thing wrong with a declaration: `key` is the path into the table at fault (`gates[1]`, `args.status`)."""

    key: str
    message: str


@dataclass(frozen=True)
class StepEntry:
    """The code of a named step, and for each argument a declaration may set, the values it may take; with no `args`, a
    fresh empty mapping."""

    run: Callable[..., Any]
    args: Mapping[str, tuple[object, ...]] = field(default_factory=dict)


@dataclass(frozen=True)
class Registry:
    """What each word of a declaration stands for: its steps, gates, predicates and result records, by name."""

    steps: Mapping[str, StepEntry]
    gates: Mapping[str, Callable[..., Any]]
    predicates: Mapping[str, Callable[..., bool]]
    results: Mapping[str, type[BaseModel]]
```

- [ ] **Step 4: Run it and see it pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/domain/test_declaration.py -q`
Expected: `5 passed`.

- [ ] **Step 5: Write the failing unit tests of the plain names**

Create `tests/modules/workflow/application/logic/test_registry_names.py`:

```python
import pytest

from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)

NAMED_GATES = {
    "exploration_output": exploration_output_gate,
    "verification": verification_gate,
    "critic_blockers": critic_blockers_gate,
    "stale_branch": stale_branch_gate,
    "implement_blocked": implement_blocked_gate,
    "review_blockers": review_blockers_gate,
    "review": review_gate,
    "verification_passed": verification_passed_gate,
}
NOT_PLAIN = ("merge_completed", "no_findings", "protected_untouched", "fix_committed", "check_is_clean", "fix")


def test_the_gates_are_the_plain_gate_functions():
    assert set(GATES) == {*NAMED_GATES, "plan_hash"}
    assert all(name + "_gate" == gate.__name__ for name, gate in NAMED_GATES.items())
    assert [name for name, gate in NAMED_GATES.items() if GATES[name] is not gate] == []
    assert (GATES["plan_hash"] is plan_hash_gate_adapter, GATES["plan_hash"] is plan_hash_gate) == (True, False)


def test_the_predicates_and_results_are_these():
    assert dict(PREDICATES) == {"has_validated_plan": has_validated_plan}
    assert PREDICATES["has_validated_plan"] is has_validated_plan
    assert dict(RESULTS) == {
        "explore": ExploreResult,
        "critic": CriticResult,
        "spec": SpecResult,
        "plan": PlanResult,
        "implement": ImplementResult,
        "review": ReviewResult,
        "resolve": ResolveResult,
    }


def test_no_bound_method_or_check_name_is_a_plain_name():
    assert [name for name in NOT_PLAIN if name in GATES or name in PREDICATES or name in RESULTS] == []


@pytest.mark.parametrize("table", [GATES, PREDICATES, RESULTS])
def test_the_plain_names_are_read_only(table):
    with pytest.raises(TypeError):
        table["stray"] = has_validated_plan
```

- [ ] **Step 6: Run it and see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/logic/test_registry_names.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.registry_names'`.

- [ ] **Step 7: Write the plain names**

Create `unlit/modules/workflow/application/logic/registry_names.py`:

```python
"""The plain functions and result classes a workflow declaration may name, by name: read-only, and only those an
unchecked workflow uses; bound methods and the check names are not here."""

from collections.abc import Callable, Mapping
from types import MappingProxyType
from typing import Any

from unlit.modules.workflow.application.logic.gates import (
    critic_blockers_gate,
    exploration_output_gate,
    implement_blocked_gate,
    plan_hash_gate_adapter,
    review_blockers_gate,
    review_gate,
    stale_branch_gate,
    verification_gate,
    verification_passed_gate,
)
from unlit.modules.workflow.application.logic.plan_check import has_validated_plan
from unlit.modules.workflow.domain.results import (
    CriticResult,
    ExploreResult,
    ImplementResult,
    PlanResult,
    ResolveResult,
    ReviewResult,
    SpecResult,
)

GATES: Mapping[str, Callable[..., Any]] = MappingProxyType({
    "exploration_output": exploration_output_gate,
    "verification": verification_gate,
    "critic_blockers": critic_blockers_gate,
    "stale_branch": stale_branch_gate,
    "implement_blocked": implement_blocked_gate,
    "review_blockers": review_blockers_gate,
    "review": review_gate,
    "verification_passed": verification_passed_gate,
    "plan_hash": plan_hash_gate_adapter,
})
"""The plain gate functions, by the name a declaration gives them."""

PREDICATES: Mapping[str, Callable[..., bool]] = MappingProxyType({
    "has_validated_plan": has_validated_plan,
})
"""The plain `when` predicates, by the name a declaration gives them."""

RESULTS: Mapping[str, type] = MappingProxyType({
    "explore": ExploreResult,
    "critic": CriticResult,
    "spec": SpecResult,
    "plan": PlanResult,
    "implement": ImplementResult,
    "review": ReviewResult,
    "resolve": ResolveResult,
})
"""The agent phases' result records, by the name a declaration gives them."""
```

- [ ] **Step 8: Run it and see it pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/logic/test_registry_names.py -q`
Expected: `6 passed` (the read-only test runs once per table).

- [ ] **Step 9: Write the failing integration tests of `registry`**

In `tests/modules/workflow/application/services/test_declared_workflows_service.py`, extend the imports at the top (keep the existing ones; `ruff check --fix` may re-sort them, which is fine). The import block becomes:

```python
from datetime import timedelta
from operator import methodcaller
from pathlib import Path

import pytest

from tests.modules.workflow.application.services.declared_workflows import (
    CountingRoleFiles,
    UnreadableRoleFiles,
    declared,
    role_files,
)
from unlit.modules.workflow.application.logic.agent_phase_names import agent_phase_names
from unlit.modules.workflow.application.logic.agent_timeout import LAUNCHER_TIMEOUT, agent_timeout
from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.gates import plan_hash_gate_adapter
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
from unlit.modules.workflow.application.services.declared_workflows_service import DeclaredWorkflowsService
from unlit.modules.workflow.domain.declaration import StepEntry
from unlit.modules.workflow.domain.errors import RoleBundleError, WorkflowError
from unlit.modules.workflow.domain.phases import AgentPhase, Goto, Step, Workflow
from unlit.modules.workflow.domain.results import CriticResult, FixResult
```

Below the existing constants (after `BROKEN_CODER = ...`), add:

```python
CHECK_NAMES = {"run_check", "no_findings", "protected_untouched", "fix_committed", "check_is_clean", "fix"}
AGENT_RESULTS = {
    "explore": "explore",
    "spec": "spec",
    "validate_spec": "critic",
    "plan": "plan",
    "validate_plan": "critic",
    "implement": "implement",
    "review": "review",
}
```

Append at the end of the file:

```python
def test_the_registry_names_exactly_these():
    registry = declared().service.registry()
    assert sorted(registry.steps) == [
        "commit_documents", "ensure_worktree", "find_validated_plan", "mark_validated", "run_suite", "set_card_status"]
    assert sorted(registry.gates) == [
        "critic_blockers", "exploration_output", "implement_blocked", "merge_completed", "plan_hash", "review",
        "review_blockers", "stale_branch", "verification", "verification_passed"]
    assert sorted(registry.predicates) == ["has_validated_plan"]
    assert sorted(registry.results) == ["critic", "explore", "implement", "plan", "resolve", "review", "spec"]


def test_a_step_may_be_given_only_these_arguments():
    steps = declared().service.registry().steps
    assert {name: dict(entry.args) for name, entry in steps.items() if entry.args} == {
        "ensure_worktree": {"fast_forward": (True, False)},
        "set_card_status": {"status": ("in_progress", "done")},
    }


def test_every_entry_is_the_code_todays_task_and_integrate_use():
    service = declared().service
    registry = service.registry()
    task, integrate = service.task(), service.integrate()
    steps = registry.steps
    assert steps["ensure_worktree"].run == task.phase("worktree").run
    assert steps["run_suite"].run == task.phase("verify").run
    assert (steps["set_card_status"].run, steps["set_card_status"].run) == (
        task.phase("mark_in_progress").run, task.phase("mark_done").run)
    assert steps["find_validated_plan"].run == task.phase("plan_check").run
    assert steps["mark_validated"].run == task.phase("mark_validated").run
    assert steps["commit_documents"].run == task.phase("docs_commit").run
    assert registry.gates["plan_hash"] is plan_hash_gate_adapter
    assert registry.gates["merge_completed"] == integrate.phase("resolve").gates[0]
    assert registry.predicates["has_validated_plan"] is task.phase("plan_check").when
    assert registry.results["critic"] is CriticResult
    assert all(task.phase(phase).result is registry.results[name] for phase, name in AGENT_RESULTS.items())
    assert integrate.phase("resolve").result is registry.results["resolve"]


def test_with_a_checker_the_registry_also_names_the_check_phases():
    built = declared()
    unchecked, checked, task = built.service.registry(), built.service.registry(checked=True), built.service.task(1)
    assert checked.steps["run_check"] == StepEntry(task.phase("check").run)
    assert checked.steps["run_check"].run == task.phase("recheck").run
    assert checked.steps["run_check"].run == built.checks.run
    assert checked.gates["no_findings"] is no_findings_gate
    assert checked.gates["no_findings"] is task.phase("recheck").gates[0]
    assert (checked.gates["protected_untouched"], checked.gates["fix_committed"]) == task.phase("fix").gates
    assert checked.predicates["check_is_clean"] is check_is_clean
    assert checked.predicates["check_is_clean"] is task.phase("check").when
    assert checked.results["fix"] is FixResult
    assert checked.results["fix"] is task.phase("fix").result
    assert (
        {name: checked.steps[name] for name in unchecked.steps},
        {name: checked.gates[name] for name in unchecked.gates},
        {name: checked.predicates[name] for name in unchecked.predicates},
        {name: checked.results[name] for name in unchecked.results},
    ) == (dict(unchecked.steps), dict(unchecked.gates), dict(unchecked.predicates), dict(unchecked.results))
    assert (
        set(checked.steps) | set(checked.gates) | set(checked.predicates) | set(checked.results)
    ) - (set(unchecked.steps) | set(unchecked.gates) | set(unchecked.predicates) | set(unchecked.results)) == CHECK_NAMES
    assert CHECK_NAMES & (set(unchecked.steps) | set(unchecked.gates) | set(unchecked.predicates) | set(unchecked.results)) == set()


def test_each_call_builds_a_new_equal_registry():
    service = declared().service
    first, second = service.registry(), service.registry()
    assert (first == second, first == service.registry(checked=True)) == (True, False)
    assert service.registry(checked=True) == service.registry(checked=True)
    firsts = (first.steps, first.gates, first.predicates, first.results)
    seconds = (second.steps, second.gates, second.predicates, second.results)
    assert [a is b for a, b in zip(firsts, seconds)] == [False, False, False, False]
    assert (first.gates is GATES, first.predicates is PREDICATES, first.results is RESULTS) == (False, False, False)


def test_a_changed_table_does_not_reach_the_next_registry():
    service = declared().service
    handed = service.registry()
    handed.steps["stray"] = StepEntry(check_is_clean)
    handed.gates["stray"] = no_findings_gate
    handed.predicates["stray"] = check_is_clean
    handed.results["stray"] = FixResult
    fresh = service.registry()
    assert [
        "stray" in table
        for table in (fresh.steps, fresh.gates, fresh.predicates, fresh.results, GATES, PREDICATES, RESULTS)
    ] == [False] * 7


def test_two_services_build_registries_apart():
    first, second = declared(), declared()
    theirs = second.service.registry()
    assert first.service.registry() != theirs
    assert theirs.steps["ensure_worktree"].run == second.worktree.ensure
    assert theirs.steps["ensure_worktree"].run != first.worktree.ensure
    assert theirs.gates["merge_completed"] == second.merge_gate.merge_completed_gate


def test_every_gate_predicate_and_result_todays_workflows_use_is_named():
    service = declared().service
    registry = service.registry(checked=True)
    phases = service.task(1).phases + service.integrate().phases
    gates = list(registry.gates.values())
    runs = [entry.run for entry in registry.steps.values()]
    predicates = list(registry.predicates.values())
    results = list(registry.results.values())
    assert [gate for phase in phases for gate in phase.gates if gate not in gates] == []
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.run not in runs] == []
    assert [phase.name for phase in phases if isinstance(phase, Step) and phase.when is not None and phase.when not in predicates] == []
    assert [phase.name for phase in phases if isinstance(phase, AgentPhase) and phase.result not in results] == []
```

- [ ] **Step 10: Run them and see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/services/test_declared_workflows_service.py -q`
Expected: the eight new tests FAIL with `AttributeError: 'DeclaredWorkflowsService' object has no attribute 'registry'`; every existing test of the file still passes.

- [ ] **Step 11: Write `registry`**

In `unlit/modules/workflow/application/services/declared_workflows_service.py`, add two imports, keeping isort order (after the `plan_check` import and after the `contract` import respectively):

```python
from unlit.modules.workflow.application.logic.registry_names import GATES, PREDICATES, RESULTS
```

```python
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
```

(`check_is_clean`, `no_findings_gate` and `FixResult` are already imported.)

Then add this method between `repair` and `check`:

```python
    def registry(self, checked: bool = False) -> Registry:
        """The words a declaration may use and the code each stands for, the very code `task()` and `integrate()` use;
        with `checked`, also the step `run_check`, the gates `no_findings`, `protected_untouched`, `fix_committed`, the
        predicate `check_is_clean` and the result `fix` of `task(max_fixes)`. Each call returns a new `Registry` with
        new tables; two calls with the same `checked` compare equal."""
        steps = {
            "ensure_worktree": StepEntry(self._worktree.ensure, {"fast_forward": (True, False)}),
            "set_card_status": StepEntry(self._rollup.set_status, {"status": ("in_progress", "done")}),
            "find_validated_plan": StepEntry(self._plan_check.find_validated_plan),
            "mark_validated": StepEntry(self._plan_check.mark_validated),
            "commit_documents": StepEntry(self._docs_commit.commit_documents),
            "run_suite": StepEntry(self._verify.run_suite),
        }
        gates = {**GATES, "merge_completed": self._merge_gate.merge_completed_gate}
        predicates = dict(PREDICATES)
        results = dict(RESULTS)
        if checked:
            steps["run_check"] = StepEntry(self._checks.run)
            gates |= {
                "no_findings": no_findings_gate,
                "protected_untouched": self._checks.protected_untouched_gate,
                "fix_committed": self._checks.fix_committed_gate,
            }
            predicates["check_is_clean"] = check_is_clean
            results["fix"] = FixResult
        return Registry(steps, gates, predicates, results)
```

- [ ] **Step 12: Run the three new test files and see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/domain/test_declaration.py tests/modules/workflow/application/logic/test_registry_names.py tests/modules/workflow/application/services/test_declared_workflows_service.py -q`
Expected: all pass, none skipped.

- [ ] **Step 13: Confirm nothing else moved**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/services/test_task_declared.py tests/modules/workflow/application/services/test_integrate_declared.py tests/modules/workflow/application/services/test_checked_declared.py -q`
Expected: all pass (the digest pins `1c951e88…` and `cb44e780…` and 06's checked digests unchanged). Then `git diff --stat` shows only the six files of this task (and `unlit/bootstrap/` untouched).

- [ ] **Step 14: Run the three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green. If `ruff check` reports `I001` (import order) in a file you touched, run `uv run ruff check --fix <that file>` and re-run. If `xarch check --strict` reports anything, follow its `fix:` line; never loosen the profile or a guard.

- [ ] **Step 15: Commit**

```bash
git add unlit/modules/workflow/domain/declaration.py \
        unlit/modules/workflow/application/logic/registry_names.py \
        unlit/modules/workflow/application/services/declared_workflows_service.py \
        tests/modules/workflow/domain/test_declaration.py \
        tests/modules/workflow/application/logic/test_registry_names.py \
        tests/modules/workflow/application/services/test_declared_workflows_service.py
git commit -m "workflow: the registry of named steps and gates"
```

(The card branch's commit needs the `Plan-Hash` trailer the run engine expects; when the run's implement phase commits, it adds it. A hand commit copies the trailer from the docs commit of this branch: `git log -1 --format=%B <docs-commit>`.)

---

## Self-review against the spec

1. **Spec coverage.**
   - §3.1 records and `UNDECLARABLE_PHASE_NAMES` (built from `RESERVED_CONTEXT_KEYS`, 22 names, frozen, compare by value, fresh default `args`): Steps 1-4.
   - §3.2 `GATES`/`PREDICATES`/`RESULTS` as `MappingProxyType`, unchecked names only, `plan_hash` → adapter, no `pydantic` import: Steps 5-8.
   - §3.3 `registry(checked)`: every row of the table and the checked additions, bound `==`/plain `is`, new tables per call, equality: Steps 9-12.
   - §3.4 nothing else changes, digests stay, no bootstrap or contract change: Step 13 and Global Constraints.
   - §3.5 structural failure modes (missing/extra name, wrong callable, check leak, shared table): `test_the_registry_names_exactly_these`, `test_the_gates_are_the_plain_gate_functions`, `test_with_a_checker_...`, `test_each_call_builds_a_new_equal_registry`, `test_a_changed_table_does_not_reach_the_next_registry`.
   - §4.1, §4.2, §4.3 test names: all present with the spec's exact names; extras added for the Review Focus.
   - §6 gates and `TMPDIR`: Step 14, Global Constraints.
2. **Placeholders:** none; every code step shows the code.
3. **Type consistency:** `Registry(steps, gates, predicates, results)`, `StepEntry(run, args)`, `DeclarationProblem(key, message)`, `GATES`/`PREDICATES`/`RESULTS`, `registry(checked: bool = False)` are spelled the same in every step and in the Interfaces block.
4. **Review Focus:** each of the five lines has its test in Task 1 (Steps 5, 9 and 1).
<!-- task-pipeline: validated -->
