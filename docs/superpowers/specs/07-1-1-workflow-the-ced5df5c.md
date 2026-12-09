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
