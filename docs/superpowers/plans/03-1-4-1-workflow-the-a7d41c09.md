# 03.1.4.1 workflow: the workflow model — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring `am`'s `workflow/phases.py` (the declared-workflow records, `validate()` and `digest()`) and its 21 tests into `unlit`'s `workflow` domain, with behaviour unchanged except that `validate()` takes the resolver names and the role-loading errors as values instead of doing I/O.

**Architecture:** `WorkflowError` is appended to `unlit/modules/workflow/domain/errors.py`. Everything else goes to a new `unlit/modules/workflow/domain/phases.py`: `LAUNCHER_MARGIN`, the frozen dataclasses `Goto`, `Retry`, `Step`, `AgentPhase`, `Workflow`, and the private `_qual`. `Workflow.validate()` gains two required keyword arguments, `input_names: frozenset[str]` and `role_errors: Mapping[str, Exception]`, and loses `role_root`. Every test is unit tier. Four test-map documents record where each `am` test went.

**Tech Stack:** Python 3.13, stdlib `dataclasses`/`hashlib`, pydantic (only `BaseModel` as a type), pytest, ruff (line length 140; `PT` rules want `parametrize` names as one comma-separated string and rows as a list), xarch (`uv run xarch`). The `am` source is the read-only checkout `/home/mtts/Code/agent-manager-pin`: never edit, import or install it. You do not need to open it: every line you need is in this plan.

**Spec:** `docs/superpowers/specs/03-1-4-1-workflow-the-a7d41c09.md` (prepended in full below, under "The spec").

**How this plan was made:** the code of Tasks 1-4 was written into this worktree at `28b64be`, run, and then removed again. With all of it applied, `uv run pytest -q` gave `3604 passed`, `uv run ruff check` gave `All checks passed!`, and `uv run xarch check --strict` gave `OK: no violations`. `tests/modules/workflow` alone gave `63 passed`.

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. The plan does not depart from it.

---

# 03.1.4.1 workflow: the workflow model — spec

Card `a7d41c09`, milestone 1 (inner rings) of phase 03, first subtask of story S4 (`22e2eb92`). Built on `28b64be`.
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as `am:<path>:<line>`
with paths under `src/agent_manager/` and `tests/`. Never edit, import or install it.

## Intent

`am:workflow/phases.py` (158 lines) comes over with its 21 test functions (`am:tests/workflow/test_phases.py`). It is
the workflow as declared data:

- `LAUNCHER_MARGIN`;
- `WorkflowError`;
- the frozen records `Goto`, `Retry`, `Step`, `AgentPhase` and `Workflow`;
- `Workflow.phase_names`, `Workflow.phase()`, `Workflow.validate()` and `Workflow.digest()`.

Fields, defaults, frozenness, error messages, the order in which `validate()` checks things, and the digest's bytes
all stay as they are. Two things change, and only in layout:

1. **`validate()` does no I/O and imports nothing that does not exist yet.** In `am` it imports
   `prompt.INPUT_NAMES` (`am:workflow/phases.py:102`, `am:prompt.py:357`) and calls `roles.loader.load_role`
   (`am:workflow/phases.py:103,120`), which reads `system.md` and `policy.toml` from disk (`am:roles/loader.py:140-162`).
   A `domain/` part may not read files. `prompt` and `roles` land later, in story S5 (`849b7224`, "role files and
   prompts", which is blocked by this story). So the caller now passes both in as values:
   - `input_names: frozenset[str]` replaces `prompt.INPUT_NAMES`;
   - `role_errors: Mapping[str, Exception]` maps a role name to the error its loader raised. It replaces the
     `load_role` call and the `role_root` parameter.

   The check runs at the same point in the loop, with the same message and the same `from error` chaining, so a
   workflow with more than one fault reports the same first fault as `am` does. In `am`, no source code calls
   `validate()`: only `am:tests/workflow/test_declared.py:30-31` and `am:tests/runtime/test_compile.py:338,345` do.
   The callers that will load roles come in milestone 4. This gap is recorded under **Findings** in the test map.
2. **`WorkflowError` moves to `unlit/modules/workflow/domain/errors.py`**, beside the module's other errors. That is
   where the `domain/` litmus puts "the errors the module's rules raise" (`uv run xarch where`, below).

A trial on a scratch copy of this exact layout passed `uv run ruff check` and `uv run xarch check --strict`
(`OK: no violations`). On `uv run pytest -q`, every test passed except
`tests/acceptance/test_app.py::test_an_installed_script_shows_the_name_it_was_started_by`. That test needs the
installed script, which the scratch copy did not have. It passes in the worktree.

## Inherited constraints

| Constraint | Source |
|---|---|
| Code is brought over largely as it is; a move may reshape layout, never behaviour | card; *design* §6 line 162 ("a split may move code, never change what it does") |
| `workflow` holds `workflow/*` of `am`, and is the only home of `pygents` | *design* §6 line 145 |
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port | *design* §6 lines 136-139 |
| `pydantic` stays where records are validated; placement follows the profile | *design* §6 lines 150-152; card |
| The engine speaks as `unlit` in text a person, agent or repository sees | *design* §5 lines 112-116 |
| Tests are reshaped to this repository's tiers and shapes; no test reaches a private name; none skipped or xfailed | *design* §7 lines 177-181; card |
| The test map: every `am` test of the code brought over is listed against its `unlit` proof, or `left` with a reason; an unproved behaviour is a finding | *design* §7 lines 186-193 |
| Milestone 1 brings the pure parts only: no command, no store, no process, no git | *design* §7 line 171; card |
| `tests/scenario/` is frozen | *design* §7 line 194; card |
| No `#` comments; docstrings state the contract only | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | card; *design* §7 lines 206-207 |

## Placement (verified with `uv run xarch where`)

| Path | Part | What `xarch where` says that matters here |
|---|---|---|
| `unlit/modules/workflow/domain/phases.py` (new) | `domain/` of `workflow` | may import its own `domain/`, `kernel/`, `kernel/logic/`; library `pydantic` only; no `open`, `print`, `os.environ`, clock, `Path.resolve` … |
| `unlit/modules/workflow/domain/errors.py` (modified) | `domain/` of `workflow` | the module's errors live here |
| `tests/modules/workflow/domain/test_phases.py` (new) | unit tier | no I/O, no clock, no fakes; imports only the `workflow` domain and `kernel` (plus `pytest`, `pydantic`) |
| `tests/modules/workflow/domain/test_errors.py` (modified) | unit tier | as above |

`pygents` is not among the `domain/` part's libraries, so the profile already forbids importing it there. The guard
test `tests/architecture/test_rules.py` enforces this.

Nothing goes to `contract/` or `domain/published.py`. No other module names these records in this milestone, and
the card forbids wiring.

### Files

- Modify `unlit/modules/workflow/domain/errors.py`: append `WorkflowError`.
- Create `unlit/modules/workflow/domain/phases.py`.
- Modify `tests/modules/workflow/domain/test_errors.py`: one test for `WorkflowError`.
- Create `tests/modules/workflow/domain/test_phases.py`.
- Create the four test-map files `docs/project/engine-test-map/test_phases.md`, `test_task.md`, `test_integrate.md`
  and `test_declared.md`.

## Behaviour

### B1. `WorkflowError` (`unlit.modules.workflow.domain.errors`)

- It subclasses `ValueError`. Its signature is `WorkflowError(message: str, *, phase: str | None = None)`.
- `.phase` is the phase given, or `None`.
- `str(error)` is `f"phase {phase!r}: {message}"` when `phase` is truthy, and `message` otherwise
  (`am:workflow/phases.py:29-34`). An empty-string phase therefore gives the bare message, as in `am`.
- Docstring, contract only: "A declared workflow that must not run; `phase` names the phase at fault, or is `None`."

### B2. Records (`unlit.modules.workflow.domain.phases`)

- `LAUNCHER_MARGIN = timedelta(minutes=5)`, a module constant with a one-line docstring: how far an agent phase's
  turn timeout must stay above its launcher timeout.
- `Goto(phase: str, max_loops: int = 1)`.
- `Retry(max_attempts: int, on: tuple[str, ...])`.
- `Step(name, run, args={} (a fresh dict per instance), gates=(), best_effort=False, when=None, skip_to=None)`.
- `AgentPhase(name, role, inputs, result: type[BaseModel] | None, gates=(), retry=None, writes=None,
  timeout=timedelta(minutes=30), on_fail=None)`.
- `Workflow(name: str, phases: tuple[Step | AgentPhase, ...])`.

All five are `@dataclass(frozen=True)`, with the same field order as `am:workflow/phases.py:37-83`, so positional
construction such as `Retry(2, ("gate_failed",))` and `AgentPhase("a", "explorer", ("card",), None)` keeps working.
Assigning any field raises `dataclasses.FrozenInstanceError`. Use `collections.abc.Callable` and `Mapping`, not
`typing`'s. Leave out `from __future__ import annotations`: no existing `unlit` file uses it, and the trial passed
without it. The `Step` docstring keeps its contract: a step may run more than once for one walk, so it must be
idempotent.

### B3. `Workflow.phase_names` and `Workflow.phase(name)`

- `phase_names` is the tuple of phase names, in declared order.
- `phase(name)` returns the first phase with that name, the same object.
- With no such phase, it raises `WorkflowError(f"no phase named {name!r} (phases: {', '.join(phase_names)})")`,
  with `phase=None`.

### B4. `Workflow.validate(*, launcher_timeout: timedelta, input_names: frozenset[str], role_errors: Mapping[str, Exception]) -> None`

All three arguments are keyword-only and required: there is no default. A default of "every role loads" would let a
caller skip the role check without noticing. The method returns `None` when the workflow may run. Otherwise it raises
`WorkflowError` with `.phase` set to the phase at fault. It stops at the first fault, in this exact order:

1. **Duplicates first, over the whole workflow.** A name already seen gives `"duplicate phase name"`, raised for the
   second occurrence. Nothing else is checked before every name is known to be unique.
2. **Then each phase, in declared order.**
   - **A `Step`:**
     1. `when` and `skip_to` must be both set or both unset: ``"`when` and `skip_to` must be given together"``.
     2. A set `skip_to` must name a phase with a strictly greater index. An unknown name counts as earlier:
        `f"skip_to {skip_to!r} must name a later phase"`.
   - **An `AgentPhase`:**
     1. **The role.** If `role_errors` has an entry for `p.role`, raise
        `f"role {p.role!r} does not load: {error}"`, chained `from error`, so `__cause__` is that exact exception
        object. A role with no entry counts as loading. Entries for roles no phase uses are ignored.
     2. **The inputs.** Each input, in order, must be in `input_names` or be the name of a phase strictly earlier
        in the workflow: `f"input {name!r} has no resolver and no earlier phase"`. Neither the phase's own name nor a
        later phase's name counts.
     3. **The timeout.** `timeout` must be strictly greater than `launcher_timeout`:
        `f"timeout {timeout} must exceed the launcher timeout {launcher_timeout}"`, both shown with `str(timedelta)`.
     4. **`on_fail`.** If set, first `max_loops >= 1` (`"Goto max_loops must be at least 1"`), then `on_fail.phase`
        must name a phase with a strictly smaller index. An unknown name counts as not earlier:
        `f"Goto {phase!r} must name an earlier phase"`.

The order of the checks, the messages and the comparisons are those of `am:workflow/phases.py:105-138`. The role is
checked before the inputs, as `load_role` was in `am`.

### B5. `Workflow.digest() -> str`

- It is the sha256 hex digest (64 lowercase hex characters) of `name.encode()`, followed by one record per phase in
  declared order.
- Fields within a record are joined by `"\x1f"`, and each record ends with `b"\x1e"`. The fields are exactly those of
  `am:workflow/phases.py:149-157`:
  - for a step: `"step"`, the name, the run's qualified name, `repr(sorted(args.items()))`, each gate's qualified
    name, `str(best_effort)`, the `when`'s qualified name or `"-"`, and `skip_to` or `"-"`;
  - for an agent phase: `"agent"`, the name, the role, the inputs joined by `","`, the result class's qualified name
    or `"-"`, each gate's qualified name, `repr(retry)`, `writes` or `"-"`, `str(timeout)`, and `repr(on_fail)`.
- A callable's qualified name is `f"{module}.{qualname}"`, read with `getattr` and the fallbacks `"?"` and
  `repr(fn)`. That helper stays private (`_qual`), and no test names it.
- The same declaration always gives the same digest. `args` insertion order does not matter. Any change to the order,
  a name, a gate, the run, `best_effort`, `when`, `skip_to`, the role, the inputs, the result, `retry`, `writes`,
  `timeout` or `on_fail` (its target or `max_loops`) changes the digest.
- A workflow in `unlit` therefore digests to the same value as the same declaration in `am`, provided its callables
  have the same `__module__` and `__qualname__`. They will not, because the module paths differ. That is expected: no
  checkpoint written by `am` is resumed by `unlit` (*design* §5 and §8).

### B6. Text and docstrings

- There are no `#` comments in source or tests.
- Docstrings state the contract only. Leave out `am`'s references to spec G2/G3, `agent_manager.runtime`, `pygents`,
  "rule 1", `workflow.task.AGENT_TIMEOUT_FLOOR` and `runtime.compile.Compiled.turn_for`. None of those exist in
  `unlit` yet.
- No text a person sees names `am`, `brd` or `AM_`, so there is nothing to rename to `unlit` (*design* §5 lines
  112-116).

### Error paths

Every refusal is a `WorkflowError`, a `ValueError`. `validate()` never raises anything else for a well-typed
workflow. In particular it never calls a role loader, so no `OSError` or loader error can escape it. `phase()` with an
unknown name is the only refusal with `phase=None`.

## Tests

Every test is **unit tier**. Each proves an invariant or a pure rule by building the record and asking it, with no
I/O, no clock, no fakes and no port. That is the tier `xarch where` gives both test files. The test shape follows
`docs/project/testing.md` and `tests/modules/workflow/domain/test_errors.py`:

- bare `def test_...` functions;
- tables as `pytest.mark.parametrize` with `pytest.param(..., id=...)`;
- no `# type: ignore`. A frozen field is assigned with `setattr(obj, "field", value)` inside
  `pytest.raises(dataclasses.FrozenInstanceError)`.

Module-level helpers in `test_phases.py`:

- `LAUNCHER = timedelta(minutes=10)`.
- `INPUTS = frozenset({"card", "explore", "branch"})`. This is a stand-in for the resolver table. `"design"` is
  deliberately not in it.
- `step_fn`, `gate_ok`, `other_gate`, `other_step_fn` and `other_when`: plain one-line `def`s, as in `am`.
- `wf(*phases)` returns `Workflow("t", phases)`.
- `agent(name, **kw)` defaults `role="explorer"`, `inputs=("card",)` and `result=None`.
- `check(workflow, *, role_errors=None)` calls
  `workflow.validate(launcher_timeout=LAUNCHER, input_names=INPUTS, role_errors=role_errors or {})`.
- `class ResultA(BaseModel)` and `class ResultB(BaseModel)`, each with `ok: bool`.

### `tests/modules/workflow/domain/test_errors.py` (added)

- `test_a_workflow_error_names_the_phase`: `WorkflowError("boom", phase="spec")` is a `ValueError`, has
  `.phase == "spec"`, and `str` gives `"phase 'spec': boom"`. `WorkflowError("boom")` has `.phase is None` and `str`
  gives `"boom"`.

### `tests/modules/workflow/domain/test_phases.py`

| Test | Proves |
|---|---|
| `test_the_launcher_margin_is_five_minutes` | `LAUNCHER_MARGIN == timedelta(minutes=5)` (added: in `am` only `test_declared.py:58` pins it, and that file is left for milestone 4) |
| `test_defaults_match_the_declared_shape` | B2 defaults for `Step`, `AgentPhase`, `Goto`, `Retry` |
| `test_each_record_is_frozen` | table, ids `step`, `agent phase`, `workflow`, `goto`, `retry`: `setattr` raises `FrozenInstanceError` (`goto` and `retry` rows added) |
| `test_phase_names_and_lookup` | B3: names in order; `phase("b") is b` |
| `test_unknown_phase_lookup_lists_known_names` | B3: message matches `no phase named 'zz'.*a, b`; `.phase is None` |
| `test_a_valid_workflow_passes` | step, agent, agent with `on_fail=Goto("b")` validates with `role_errors={}` |
| `test_validate_refuses` | table of the 13 `am` rows, each with an `id`: `duplicate`, `skip_to to itself`, `when without skip_to`, `skip_to without when`, `goto to a later phase`, `goto with zero loops`, `role does not load`, `unknown input`, `timeout equal to the launcher`, `skip_to to an earlier phase`, `skip_to to an unknown phase`, `goto to itself`, `goto to an unknown phase`; each row gives the phases, the `role_errors` (only the role row has one: `{"no_such_role": LookupError("no such role bundle")}`) and the regex; asserts `.phase is not None` |
| `test_duplicate_is_checked_before_any_other_rule` | the first `"a"` has a role in `role_errors`, the second `"a"` is a step; `duplicate`; `.phase == "a"` |
| `test_when_without_skip_to_names_both_fields` | regex `when.*skip_to`; `.phase == "a"` |
| `test_an_earlier_phase_name_is_a_valid_input` | `explore` then `spec` with `inputs=("explore",)` passes |
| `test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input` | `"design"`, which is not in `INPUTS`, is accepted as an earlier phase |
| `test_an_input_naming_a_later_or_same_phase_is_refused` | later phase: exact message, `.phase == "a"`; same phase: `input 'a'` |
| `test_a_role_that_does_not_load_is_refused_with_its_error_chained` | message `role 'explorer' does not load: <the error's str>`; `.phase == "a"`; `__cause__ is` the very exception passed in |
| `test_a_role_absent_from_role_errors_counts_as_loading` | added: `role_errors={"other_role": LookupError("x")}` for a workflow that never uses `other_role` passes |
| `test_the_first_fault_in_declared_order_is_reported` | added, table: (1) phase `a` has a role error and phase `b` an unknown input, so `a`'s role is reported; (2) one phase has a role error, an unknown input and a timeout ≤ launcher, so the role is reported; (3) one phase has an unknown input and a timeout ≤ launcher, so the input is reported; (4) one phase has a timeout ≤ launcher and `on_fail=Goto(<later>, max_loops=0)`, so the timeout is reported |
| `test_timeout_just_above_the_launcher_passes` | `LAUNCHER + 1s` passes; `LAUNCHER - 1s` is refused with `timeout .* must exceed the launcher timeout` |
| `test_digest_is_stable` | the same declaration twice gives the same digest |
| `test_digest_is_sensitive` | table, ids `reorder`, `rename`, `gate swap`, `retry`, `timeout`, `role`, `inputs`: each differs from the base |
| `test_digest_is_a_sha256_hex_string` | 64 characters, all in `0123456789abcdef` |
| `test_digest_changes_when_skip_to_or_on_fail_is_retargeted` | `skip_to` b vs c; `Goto` a vs b; `max_loops` 1 vs 2 |
| `test_digest_ignores_args_order` | `{"x":1,"y":2}` equals `{"y":2,"x":1}`; `{"x":1,"y":3}` differs |
| `test_digest_covers_every_step_field` | table, ids `run`, `best_effort`, `when`, `gates` (as `am`) |
| `test_digest_covers_every_agent_field` | table, ids `result`, `writes`, `gates` (as `am`) |

The test names may be adjusted for clarity, but every row and assertion above must be present. No test imports or
names `_qual`.

## The test maps

Each of the four files follows `docs/project/engine-test-map/test_models.md`:

- a title and a `Source:` line (`am` at `74cc2a0`, the test file, the source file it tests, the card id `a7d41c09`);
- `## Findings`, then `## Where each class went`, then `## Tests`;
- the Tests table has the columns `am test` (`name:line`), `verdict` (`moved` / `reshaped` / `left` / `added`),
  `unlit test`, and `note`.

### `docs/project/engine-test-map/test_phases.md`

**Findings** (written at the top, not hidden):

1. `Workflow.validate()` no longer loads roles. The caller passes `role_errors`, one entry per role that failed to
   load. Until milestone 4 brings the callers (the declared workflows and the runtime) and they load each role through
   the loader that story S5 (`849b7224`) brings over, no `unlit` test proves that a real missing or broken bundle is
   refused, or that a `role_root` is honoured. A caller that passes `{}` without loading would let a broken role
   through.
2. `Workflow.validate()` no longer reads `prompt.INPUT_NAMES`. The caller passes `input_names`. The tests use a
   stand-in set (`card`, `explore`, `branch`). The real set is the keys of `am:prompt.py:326-340` (`card`,
   `parent_story`, `repo_docs`, `explore`, `verification`, `spec_path`, `plan_path`, `branch`, `base_branch`,
   `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it arrives with S5. Until a caller passes it, no
   `unlit` test proves the real resolver table is the one checked.

**Where each class went:**

| `am` name | `unlit` place |
|---|---|
| `LAUNCHER_MARGIN`, `Goto`, `Retry`, `Step`, `AgentPhase`, `Workflow`, `_qual` | `unlit/modules/workflow/domain/phases.py` |
| `WorkflowError` | `unlit/modules/workflow/domain/errors.py` |

**Tests:** one row per `am` test function (21), plus the `added` rows:

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_phases_module_never_imports_pygents:40` | left | — | the profile gives `domain/` only the `pydantic` library; `xarch check --strict`, which the guard test `tests/architecture/test_rules.py` runs, refuses a `pygents` import there. The docstring sentence it also asserts is not carried, because docstrings state the contract only |
| `test_defaults_match_the_declared_shape:52` | moved | `test_phases.py::test_defaults_match_the_declared_shape` | |
| `test_phase_model_is_frozen:62` | reshaped | `test_phases.py::test_each_record_is_frozen` | a table; `setattr` instead of `# type: ignore`; adds the `Goto` and `Retry` rows |
| `test_phase_names_and_lookup:71` | moved | … | |
| `test_unknown_phase_lookup_lists_known_names:78` | moved | … | |
| `test_workflow_error_names_the_phase:84` | moved | `test_errors.py::test_a_workflow_error_names_the_phase` | |
| `test_valid_workflow_passes:92` | reshaped | `test_phases.py::test_a_valid_workflow_passes` | passes `input_names` and `role_errors={}` (Findings 1, 2) |
| `test_validate_refuses:112` | reshaped | `test_phases.py::test_validate_refuses[<13 ids>]` | the role row gives a `role_errors` entry instead of a missing bundle (Finding 1) |
| `test_duplicate_is_checked_before_any_other_rule:118` | reshaped | … | the bad role is a `role_errors` entry |
| `test_when_without_skip_to_names_both_fields:125` | moved | … | |
| `test_an_earlier_phase_name_is_a_valid_input:131` | moved | … | |
| `test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input:135` | moved | … | `"design"` is outside the stand-in set (Finding 2) |
| `test_an_input_naming_a_later_or_same_phase_is_refused:141` | moved | … | |
| `test_role_failure_is_chained_and_honours_role_root:150` | reshaped | `test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained` | the chaining is proved here; the `role_root` half is left for S5 and milestone 4 (Finding 1) |
| `test_timeout_just_above_the_launcher_passes:160` | moved | … | |
| `test_digest_is_stable_and_sensitive:167` | reshaped | `test_digest_is_stable` and `test_digest_is_sensitive[<7 ids>]` | the loop is a table |
| `test_digest_is_a_sha256_hex_string:183` | moved | … | |
| `test_digest_changes_when_skip_to_or_on_fail_is_retargeted:188` | moved | … | |
| `test_digest_ignores_args_order:201` | moved | … | |
| `test_digest_covers_every_step_field:227` | moved | `…[run]`, `[best_effort]`, `[when]`, `[gates]` | |
| `test_digest_covers_every_agent_field:238` | moved | `…[result]`, `[writes]`, `[gates]` | |
| — | added | `test_the_launcher_margin_is_five_minutes` | `am` pins it only in `test_declared.py`, which is left |
| — | added | `test_a_role_absent_from_role_errors_counts_as_loading` | pins the new parameter's contract |
| — | added | `test_the_first_fault_in_declared_order_is_reported[<4 ids>]` | pins that values-in kept `am`'s order of checks |

In the file, write each `…` as the full `tests/modules/workflow/domain/test_phases.py::<name>` path.

### `test_task.md`, `test_integrate.md`, `test_declared.md`

One row per `def test_` function of `am:tests/workflow/test_task.py` (30), `test_integrate.py` (10) and
`test_declared.py` (10), each with the verdict `left`.

- The reason for `test_task.md` and `test_integrate.md`: "`workflow/task.py` and `workflow/integrate.py`, the declared
  workflows, import the steps and the dispatcher, and so land with them in milestone 4 (`workflow`)".
- The reason for `test_declared.md`: "it imports both declared workflows, which land in milestone 4 (`workflow`)".
  The `test_declared.md` row for `test_the_floor_is_the_launcher_timeout_plus_the_one_margin:55` adds that the
  margin's value alone is proved now by `test_phases.py::test_the_launcher_margin_is_five_minutes`.
- `## Findings` in each file: "None yet. Every test here is left for milestone 4, which writes its own findings."
- `## Where each class went`: `workflow/task.py` (and `workflow/integrate.py`, respectively) is left for milestone 4.

To list the rows, run `grep -n "def test_" <file>` in the pin. Do not type them from memory.

## Out of scope

- `am:workflow/task.py`, `am:workflow/integrate.py`, `AGENT_TIMEOUT_FLOOR`, and every declared workflow: milestone 4.
- `prompt.py` and `roles/` (the loader, the bundles, `INPUT_NAMES`): story S5 (`849b7224`).
- The result models (`results.py`): sibling card 03.1.4.2 (`c21cfc5c`).
- The gates (`steps/reducers.py`): sibling card 03.1.4.3 (`c386b8bf`).
- Any caller of `validate()` or `digest()`: the compiler, the checkpoint and the engine, in milestone 4.
- Any port or adapter for role loading. It comes with the loader, not with this card.
- `contract/` and `domain/published.py` exports; anything under `unlit/cli/` or `unlit/bootstrap/`; `tests/scenario/`;
  the profile; `tests/architecture/test_rules.py`.

## Calls flagged for the maintainer

- **Values in, not a port.** A `RoleLoader` port is the alternative. The `no-callbacks` guard forbids calling a
  parameter of callable type from `domain/`, and a port held by a `domain/` record is not this profile's shape.
  Passing in the loader's errors keeps `validate()` pure and keeps `am`'s order of checks.
- **`WorkflowError` in `errors.py`**, not in `phases.py`. The `domain/` litmus puts the module's errors there.

## Review Focus

1. A workflow with several faults must report the same first fault as `am` does. A reorder of the role, input or
   timeout checks would pass every single-fault row. `test_the_first_fault_in_declared_order_is_reported` covers this.
2. A `role_errors` entry for a role no phase uses must not refuse the workflow, and a used role with no entry must
   pass. `test_a_role_absent_from_role_errors_counts_as_loading` covers this.
3. `__cause__` must be the caller's exception object itself, not a copy or a wrapper.
   `test_a_role_that_does_not_load_is_refused_with_its_error_chained` asserts `is`.
4. `Step()` built twice must not share one `args` dict (`field(default_factory=dict)`). This is covered by B2 and by
   `test_defaults_match_the_declared_shape`. Add an `is not` assertion on two fresh `Step`s' `args` there.
5. The digest's field list must not lose a field in the move. `test_digest_is_sensitive`,
   `test_digest_covers_every_step_field` and `test_digest_covers_every_agent_field` cover every field that B5 lists.

## Verification

- `uv run pytest -q`
- `uv run ruff check`
- `uv run xarch check --strict`

All three must be green.

---

## Global Constraints

- Code is brought over largely as it is; a move may reshape layout, never behaviour.
- `pygents` is never imported in `domain/` (the profile forbids it; only `pydantic` is a `domain/` library).
- No `#` comments in source or tests; docstrings state the contract only. Do not mention spec G2/G3, `agent_manager.runtime`, `pygents`, "rule 1", `workflow.task.AGENT_TIMEOUT_FLOOR` or `runtime.compile.Compiled.turn_for` in any docstring.
- No `from __future__ import annotations`. Use `collections.abc.Callable` and `Mapping`, not `typing`'s.
- No test reaches a private name (no test imports or names `_qual`); none is skipped or xfailed; no `# type: ignore`.
- `tests/scenario/`, the profile and `tests/architecture/test_rules.py` are not touched. Nothing is added to `contract/` or `domain/published.py`.
- Gates, all three green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

## Review Focus

1. A workflow with several faults must report the same first fault as `am` (role, then inputs, then timeout, then `on_fail`). Pinned by `test_the_first_fault_in_declared_order_is_reported` in Task 3.
2. A `role_errors` entry for a role no phase uses must not refuse the workflow; a used role with no entry passes. Pinned by `test_a_role_absent_from_role_errors_counts_as_loading` in Task 3.
3. `__cause__` must be the caller's exception object itself. Pinned by `test_a_role_that_does_not_load_is_refused_with_its_error_chained` (asserts `is`) in Task 3.
4. Two `Step`s must not share one `args` dict. Pinned by the `is not` assertion in `test_defaults_match_the_declared_shape` in Task 2.
5. The digest must not lose a field in the move. Pinned by `test_digest_is_sensitive`, `test_digest_covers_every_step_field` and `test_digest_covers_every_agent_field` in Task 4.

---

### Task 1: `WorkflowError`

**Files:**
- Modify: `unlit/modules/workflow/domain/errors.py` (append at the end)
- Test: `tests/modules/workflow/domain/test_errors.py` (change the import on line 3; append one test)

**Interfaces:**
- Consumes: nothing.
- Produces: `unlit.modules.workflow.domain.errors.WorkflowError(message: str, *, phase: str | None = None)`, a `ValueError` with attribute `.phase`; `str()` is `f"phase {phase!r}: {message}"` when `phase` is truthy, else `message`.

- [ ] **Step 1: Write the failing test**

In `tests/modules/workflow/domain/test_errors.py`, replace line 3:

```python
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted
```

with:

```python
from unlit.modules.workflow.domain.errors import AgentPhaseFailed, EngineError, LimitWaitInterrupted, WorkflowError
```

and append at the end of the file:

```python


def test_a_workflow_error_names_the_phase():
    error = WorkflowError("boom", phase="spec")
    assert isinstance(error, ValueError)
    assert error.phase == "spec"
    assert str(error) == "phase 'spec': boom"
    bare = WorkflowError("boom")
    assert bare.phase is None
    assert str(bare) == "boom"
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py`
Expected: collection error, `ImportError: cannot import name 'WorkflowError'`.

- [ ] **Step 3: Write the implementation**

Append to the end of `unlit/modules/workflow/domain/errors.py` (two blank lines before the class):

```python


class WorkflowError(ValueError):
    """A declared workflow that must not run; `phase` names the phase at fault, or is `None`."""

    def __init__(self, message: str, *, phase: str | None = None) -> None:
        self.phase = phase
        super().__init__(f"phase {phase!r}: {message}" if phase else message)
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/domain/test_errors.py`
Expected: all pass (10 passed).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/errors.py tests/modules/workflow/domain/test_errors.py
git commit -m "workflow: WorkflowError, from am's workflow/phases.py"
```

---

### Task 2: the records, `phase_names` and `phase()`

**Files:**
- Create: `unlit/modules/workflow/domain/phases.py`
- Create: `tests/modules/workflow/domain/test_phases.py`

**Interfaces:**
- Consumes: `WorkflowError` from Task 1.
- Produces, in `unlit.modules.workflow.domain.phases`:
  - `LAUNCHER_MARGIN: timedelta` (5 minutes);
  - `Goto(phase: str, max_loops: int = 1)`;
  - `Retry(max_attempts: int, on: tuple[str, ...])`;
  - `Step(name: str, run: Callable[..., Any], args: Mapping[str, Any] = {} (fresh per instance), gates: tuple[Callable[..., Any], ...] = (), best_effort: bool = False, when: Callable[..., bool] | None = None, skip_to: str | None = None)`;
  - `AgentPhase(name: str, role: str, inputs: tuple[str, ...], result: type[BaseModel] | None, gates=(), retry: Retry | None = None, writes: str | None = None, timeout: timedelta = timedelta(minutes=30), on_fail: Goto | None = None)`;
  - `Workflow(name: str, phases: tuple[Step | AgentPhase, ...])` with `phase_names -> tuple[str, ...]` (property) and `phase(name: str) -> Step | AgentPhase`.
  - All five are `@dataclass(frozen=True)`.
  - The test module's helpers (`LAUNCHER`, `INPUTS`, `step_fn`, `gate_ok`, `other_gate`, `other_step_fn`, `other_when`, `wf`, `agent`, `check`, `ResultA`, `ResultB`) are all written here, so Tasks 3 and 4 only append tests.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/domain/test_phases.py`:

```python
import dataclasses
from datetime import timedelta

import pytest
from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import WorkflowError
from unlit.modules.workflow.domain.phases import LAUNCHER_MARGIN, AgentPhase, Goto, Retry, Step, Workflow

LAUNCHER = timedelta(minutes=10)
INPUTS = frozenset({"card", "explore", "branch"})


def step_fn(worktree): return {"ok": True}
def gate_ok(result): return None
def other_gate(result): return None
def other_step_fn(worktree): return {"ok": True}
def other_when(state): return True


def wf(*phases): return Workflow("t", tuple(phases))


def agent(name, **kw):
    kw.setdefault("role", "explorer")
    kw.setdefault("inputs", ("card",))
    kw.setdefault("result", None)
    return AgentPhase(name, **kw)


def check(workflow, *, role_errors=None):
    workflow.validate(launcher_timeout=LAUNCHER, input_names=INPUTS, role_errors=role_errors or {})


class ResultA(BaseModel):
    ok: bool


class ResultB(BaseModel):
    ok: bool


def test_the_launcher_margin_is_five_minutes():
    assert LAUNCHER_MARGIN == timedelta(minutes=5)


def test_defaults_match_the_declared_shape():
    step = Step("a", step_fn)
    assert (step.args, step.gates, step.best_effort, step.when, step.skip_to) == ({}, (), False, None, None)
    assert Step("a", step_fn).args is not Step("b", step_fn).args
    phase = agent("b")
    assert phase.gates == () and phase.retry is None and phase.writes is None
    assert phase.timeout == timedelta(minutes=30) and phase.on_fail is None
    assert Goto("b").max_loops == 1
    assert Retry(2, ("gate_failed",)).on == ("gate_failed",)


@pytest.mark.parametrize("record, name, value", [
    pytest.param(Step("a", step_fn), "name", "b", id="step"),
    pytest.param(agent("a"), "timeout", timedelta(0), id="agent phase"),
    pytest.param(wf(Step("a", step_fn)), "name", "u", id="workflow"),
    pytest.param(Goto("a"), "max_loops", 2, id="goto"),
    pytest.param(Retry(2, ("gate_failed",)), "max_attempts", 3, id="retry"),
])
def test_each_record_is_frozen(record, name, value):
    with pytest.raises(dataclasses.FrozenInstanceError):
        setattr(record, name, value)


def test_phase_names_and_lookup():
    a, b = Step("a", step_fn), agent("b")
    workflow = wf(a, b)
    assert workflow.phase_names == ("a", "b")
    assert workflow.phase("b") is b


def test_unknown_phase_lookup_lists_known_names():
    with pytest.raises(WorkflowError, match=r"no phase named 'zz'.*a, b") as info:
        wf(Step("a", step_fn), agent("b")).phase("zz")
    assert info.value.phase is None
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.domain.phases'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/workflow/domain/phases.py`:

```python
"""The workflow as declared data: frozen records, and two pure checks, `Workflow.validate()` and `Workflow.digest()`."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from datetime import timedelta
from typing import Any

from pydantic import BaseModel

from unlit.modules.workflow.domain.errors import WorkflowError

LAUNCHER_MARGIN = timedelta(minutes=5)
"""How far an agent phase's turn timeout must stay above its launcher timeout."""


@dataclass(frozen=True)
class Goto:
    """Send a failed agent phase back to an earlier phase, at most `max_loops` times."""

    phase: str
    max_loops: int = 1


@dataclass(frozen=True)
class Retry:
    """Run an agent phase again, up to `max_attempts` times, when it ends on one of the outcomes in `on`."""

    max_attempts: int
    on: tuple[str, ...]


@dataclass(frozen=True)
class Step:
    """A step may run more than once for one walk (a resume re-runs a step whose completion was not checkpointed); it must be idempotent."""

    name: str
    run: Callable[..., Any]
    args: Mapping[str, Any] = field(default_factory=dict)
    gates: tuple[Callable[..., Any], ...] = ()
    best_effort: bool = False
    when: Callable[..., bool] | None = None
    skip_to: str | None = None


@dataclass(frozen=True)
class AgentPhase:
    """A phase an agent of `role` carries out, from the named `inputs`, answering with a `result` record or nothing."""

    name: str
    role: str
    inputs: tuple[str, ...]
    result: type[BaseModel] | None
    gates: tuple[Callable[..., Any], ...] = ()
    retry: Retry | None = None
    writes: str | None = None
    timeout: timedelta = timedelta(minutes=30)
    on_fail: Goto | None = None


@dataclass(frozen=True)
class Workflow:
    """A named sequence of phases, walked in declared order."""

    name: str
    phases: tuple[Step | AgentPhase, ...]

    @property
    def phase_names(self) -> tuple[str, ...]:
        """The phases' names, in declared order."""
        return tuple(p.name for p in self.phases)

    def phase(self, name: str) -> Step | AgentPhase:
        """The first phase named `name`; a `WorkflowError` with no phase when there is none."""
        for p in self.phases:
            if p.name == name:
                return p
        raise WorkflowError(f"no phase named {name!r} (phases: {', '.join(self.phase_names)})")
```

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: `9 passed`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/phases.py tests/modules/workflow/domain/test_phases.py
git commit -m "workflow: the declared-workflow records and phase lookup, from am's workflow/phases.py"
```

---

### Task 3: `Workflow.validate()`

**Files:**
- Modify: `unlit/modules/workflow/domain/phases.py` (add the `validate` method to `Workflow`, after `phase`)
- Test: `tests/modules/workflow/domain/test_phases.py` (append tests)

**Interfaces:**
- Consumes: the records and `WorkflowError` (Tasks 1-2); the test helpers `check`, `wf`, `agent`, `LAUNCHER`, `INPUTS`, `step_fn`, `gate_ok` (Task 2).
- Produces: `Workflow.validate(self, *, launcher_timeout: timedelta, input_names: frozenset[str], role_errors: Mapping[str, Exception]) -> None`. All three keyword-only, no defaults. Raises `WorkflowError` with `.phase` set, at the first fault, in the order of spec B4.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/domain/test_phases.py`:

```python


def test_a_valid_workflow_passes():
    check(wf(Step("a", step_fn), agent("b"), agent("c", on_fail=Goto("b"))))


@pytest.mark.parametrize("phases, role_errors, needle", [
    pytest.param((Step("a", step_fn), Step("a", step_fn)), {}, "duplicate", id="duplicate"),
    pytest.param((Step("a", step_fn, skip_to="a", when=gate_ok),), {}, "skip_to", id="skip_to to itself"),
    pytest.param((Step("a", step_fn, when=gate_ok),), {}, "when", id="when without skip_to"),
    pytest.param((Step("a", step_fn, skip_to="b"), Step("b", step_fn)), {}, "when", id="skip_to without when"),
    pytest.param((agent("a", on_fail=Goto("b")), agent("b")), {}, "Goto", id="goto to a later phase"),
    pytest.param((agent("a"), agent("b", on_fail=Goto("a", max_loops=0))), {}, "max_loops", id="goto with zero loops"),
    pytest.param((agent("a", role="no_such_role"),), {"no_such_role": LookupError("no such role bundle")}, "role",
                 id="role does not load"),
    pytest.param((agent("a", inputs=("nonsense",)),), {}, "input", id="unknown input"),
    pytest.param((agent("a", timeout=timedelta(minutes=10)),), {}, "timeout", id="timeout equal to the launcher"),
    pytest.param((Step("a", step_fn), Step("b", step_fn, when=gate_ok, skip_to="a")), {}, "skip_to .* must name a later phase",
                 id="skip_to to an earlier phase"),
    pytest.param((Step("a", step_fn, when=gate_ok, skip_to="nowhere"),), {}, "skip_to .* must name a later phase",
                 id="skip_to to an unknown phase"),
    pytest.param((agent("a", on_fail=Goto("a")),), {}, "Goto .* must name an earlier phase", id="goto to itself"),
    pytest.param((agent("a"), agent("b", on_fail=Goto("nowhere"))), {}, "Goto .* must name an earlier phase",
                 id="goto to an unknown phase"),
])
def test_validate_refuses(phases, role_errors, needle):
    with pytest.raises(WorkflowError, match=needle) as info:
        check(wf(*phases), role_errors=role_errors)
    assert info.value.phase is not None


def test_duplicate_is_checked_before_any_other_rule():
    with pytest.raises(WorkflowError, match="duplicate") as info:
        check(wf(agent("a", role="no_such_role"), Step("a", step_fn)), role_errors={"no_such_role": LookupError("missing")})
    assert info.value.phase == "a"


def test_when_without_skip_to_names_both_fields():
    with pytest.raises(WorkflowError, match=r"when.*skip_to") as info:
        check(wf(Step("a", step_fn, when=gate_ok), Step("b", step_fn)))
    assert info.value.phase == "a"


def test_an_earlier_phase_name_is_a_valid_input():
    check(wf(agent("explore"), agent("spec", inputs=("explore",))))


def test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input():
    check(wf(agent("design"), agent("impl", inputs=("card", "design"))))


def test_an_input_naming_a_later_or_same_phase_is_refused():
    with pytest.raises(WorkflowError, match="input 'b' has no resolver and no earlier phase") as info:
        check(wf(agent("a", inputs=("b",)), agent("b")))
    assert info.value.phase == "a"
    with pytest.raises(WorkflowError, match="input 'a'"):
        check(wf(agent("a", inputs=("a",))))


def test_a_role_that_does_not_load_is_refused_with_its_error_chained():
    cause = LookupError("no bundle at roles/explorer")
    with pytest.raises(WorkflowError) as info:
        check(wf(agent("a")), role_errors={"explorer": cause})
    assert str(info.value) == "phase 'a': role 'explorer' does not load: no bundle at roles/explorer"
    assert info.value.phase == "a"
    assert info.value.__cause__ is cause


def test_a_role_absent_from_role_errors_counts_as_loading():
    check(wf(agent("a"), agent("b", role="planner")), role_errors={"other_role": LookupError("x")})


@pytest.mark.parametrize("phases, needle, at", [
    pytest.param((agent("a", role="broken"), agent("b", inputs=("nonsense",))), "role 'broken'", "a",
                 id="an earlier phase's role before a later phase's input"),
    pytest.param((agent("a", role="broken", inputs=("nonsense",), timeout=LAUNCHER),), "role 'broken'", "a",
                 id="role before input and timeout"),
    pytest.param((agent("a", inputs=("nonsense",), timeout=LAUNCHER),), "input 'nonsense'", "a",
                 id="input before timeout"),
    pytest.param((agent("a", timeout=LAUNCHER, on_fail=Goto("b", max_loops=0)), agent("b")), "timeout", "a",
                 id="timeout before on_fail"),
])
def test_the_first_fault_in_declared_order_is_reported(phases, needle, at):
    with pytest.raises(WorkflowError, match=needle) as info:
        check(wf(*phases), role_errors={"broken": LookupError("no bundle")})
    assert info.value.phase == at


def test_timeout_just_above_the_launcher_passes():
    check(wf(agent("a", timeout=LAUNCHER + timedelta(seconds=1))))
    with pytest.raises(WorkflowError, match="timeout .* must exceed the launcher timeout"):
        check(wf(agent("a", timeout=LAUNCHER - timedelta(seconds=1))))
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: the new tests FAIL with `AttributeError: 'Workflow' object has no attribute 'validate'` (the `test_validate_refuses` and first-fault rows fail on the same `AttributeError`, which is not a `WorkflowError`); the 9 tests of Task 2 still pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/domain/phases.py`, add this method to `class Workflow`, directly after `phase` (one blank line before it, indented as a method):

```python
    def validate(
        self,
        *,
        launcher_timeout: timedelta,
        input_names: frozenset[str],
        role_errors: Mapping[str, Exception],
    ) -> None:
        """Refuse a workflow that must not run, with a `WorkflowError` naming the first phase at fault.

        Phase names must be unique. A step's `when` and `skip_to` go together, and `skip_to` names a later phase. An
        agent phase's role must not be a key of `role_errors`, whose value is the error that role's loader raised and
        becomes the refusal's cause. Each of its inputs is in `input_names` or names an earlier phase, its `timeout`
        exceeds `launcher_timeout`, and its `on_fail` loops at least once back to an earlier phase.
        """
        order: dict[str, int] = {}
        for index, p in enumerate(self.phases):
            if p.name in order:
                raise WorkflowError("duplicate phase name", phase=p.name)
            order[p.name] = index

        seen: list[str] = []
        for index, p in enumerate(self.phases):
            if isinstance(p, Step):
                if (p.when is None) != (p.skip_to is None):
                    raise WorkflowError("`when` and `skip_to` must be given together", phase=p.name)
                if p.skip_to is not None and order.get(p.skip_to, -1) <= index:
                    raise WorkflowError(f"skip_to {p.skip_to!r} must name a later phase", phase=p.name)
            else:
                error = role_errors.get(p.role)
                if error is not None:
                    raise WorkflowError(f"role {p.role!r} does not load: {error}", phase=p.name) from error
                for name in p.inputs:
                    if name not in input_names and name not in seen:
                        raise WorkflowError(f"input {name!r} has no resolver and no earlier phase", phase=p.name)
                if p.timeout <= launcher_timeout:
                    raise WorkflowError(
                        f"timeout {p.timeout} must exceed the launcher timeout {launcher_timeout}",
                        phase=p.name,
                    )
                if p.on_fail is not None:
                    if p.on_fail.max_loops < 1:
                        raise WorkflowError("Goto max_loops must be at least 1", phase=p.name)
                    if order.get(p.on_fail.phase, index) >= index:
                        raise WorkflowError(f"Goto {p.on_fail.phase!r} must name an earlier phase", phase=p.name)
            seen.append(p.name)
```

Notes for the implementer: `Mapping` is already imported from `collections.abc` (Task 2). `order.get(p.skip_to, -1)` makes an unknown `skip_to` count as earlier; `order.get(p.on_fail.phase, index)` makes an unknown `Goto` target count as not earlier. Keep both defaults exactly.

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: `35 passed`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/phases.py tests/modules/workflow/domain/test_phases.py
git commit -m "workflow: Workflow.validate(), with the resolver names and role errors passed in as values"
```

---

### Task 4: `Workflow.digest()`

**Files:**
- Modify: `unlit/modules/workflow/domain/phases.py` (add `import hashlib`, the private `_qual`, and the `digest` method)
- Test: `tests/modules/workflow/domain/test_phases.py` (append tests)

**Interfaces:**
- Consumes: the records (Task 2); the test helpers `wf`, `agent`, `step_fn`, `gate_ok`, `other_gate`, `other_step_fn`, `other_when`, `ResultA`, `ResultB` (Task 2).
- Produces: `Workflow.digest(self) -> str`, a 64-character lowercase sha256 hex digest, per spec B5. `_qual` is private: no test names it.

- [ ] **Step 1: Write the failing tests**

Append to `tests/modules/workflow/domain/test_phases.py`:

```python


def base_workflow():
    return wf(Step("a", step_fn, gates=(gate_ok,)), agent("b"))


def test_digest_is_stable():
    assert base_workflow().digest() == base_workflow().digest()


@pytest.mark.parametrize("changed", [
    pytest.param(wf(agent("b"), Step("a", step_fn, gates=(gate_ok,))), id="reorder"),
    pytest.param(wf(Step("a2", step_fn, gates=(gate_ok,)), agent("b")), id="rename"),
    pytest.param(wf(Step("a", step_fn, gates=(other_gate,)), agent("b")), id="gate swap"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", retry=Retry(2, ("gate_failed",)))), id="retry"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", timeout=timedelta(minutes=31))), id="timeout"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", role="planner")), id="role"),
    pytest.param(wf(Step("a", step_fn, gates=(gate_ok,)), agent("b", inputs=("card", "branch"))), id="inputs"),
])
def test_digest_is_sensitive(changed):
    assert changed.digest() != base_workflow().digest()


def test_digest_is_a_sha256_hex_string():
    digest = wf(Step("a", step_fn)).digest()
    assert len(digest) == 64 and all(c in "0123456789abcdef" for c in digest)


def test_digest_changes_when_skip_to_or_on_fail_is_retargeted():
    def skipping(target):
        return wf(Step("a", step_fn, when=gate_ok, skip_to=target), Step("b", step_fn), Step("c", step_fn))

    assert skipping("b").digest() != skipping("c").digest()

    def looping(target, max_loops=1):
        return wf(agent("a"), agent("b"), agent("c", on_fail=Goto(target, max_loops=max_loops)))

    assert looping("a").digest() != looping("b").digest()
    assert looping("a").digest() != looping("a", max_loops=2).digest()


def test_digest_ignores_args_order():
    first = wf(Step("a", step_fn, args={"x": 1, "y": 2}))
    second = wf(Step("a", step_fn, args={"y": 2, "x": 1}))
    assert first.digest() == second.digest()
    assert first.digest() != wf(Step("a", step_fn, args={"x": 1, "y": 3})).digest()


@pytest.mark.parametrize("changed", [
    pytest.param(Step("s", other_step_fn), id="run"),
    pytest.param(Step("s", step_fn, best_effort=True), id="best_effort"),
    pytest.param(Step("s", step_fn, when=other_when, skip_to="z"), id="when"),
    pytest.param(Step("s", step_fn, gates=(gate_ok, other_gate)), id="gates"),
])
def test_digest_covers_every_step_field(changed):
    base = Step("s", step_fn, when=gate_ok, skip_to="z") if changed.when else Step("s", step_fn)
    tail = (agent("z"),)
    assert wf(changed, *tail).digest() != wf(base, *tail).digest()


@pytest.mark.parametrize("name, before, after", [
    pytest.param("result", ResultA, ResultB, id="result"),
    pytest.param("writes", None, "docs/plan.md", id="writes"),
    pytest.param("gates", (gate_ok,), (other_gate,), id="gates"),
])
def test_digest_covers_every_agent_field(name, before, after):
    assert wf(agent("a", **{name: before})).digest() != wf(agent("a", **{name: after})).digest()
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: the 18 new tests FAIL with `AttributeError: 'Workflow' object has no attribute 'digest'`; the 35 earlier tests pass.

- [ ] **Step 3: Write the implementation**

In `unlit/modules/workflow/domain/phases.py`:

(a) Add `import hashlib` as the first import, above `from collections.abc import Callable, Mapping` (stdlib block, sorted):

```python
import hashlib
from collections.abc import Callable, Mapping
```

(b) Add this function between `class AgentPhase` and `class Workflow` (two blank lines around it):

```python
def _qual(fn: object) -> str:
    """A callable's stable identity for the digest: `module.qualname`."""
    return f"{getattr(fn, '__module__', '?')}.{getattr(fn, '__qualname__', repr(fn))}"
```

(c) Add this method to `class Workflow`, after `validate` (one blank line before it):

```python
    def digest(self) -> str:
        """The sha256 hex digest of the name and one record per phase, in declared order.

        Fields are joined by `\\x1f` and each record ends with `\\x1e`, so no two different workflows can concatenate to
        the same bytes by shifting a value across a field boundary.
        """
        h = hashlib.sha256(self.name.encode())
        for p in self.phases:
            if isinstance(p, Step):
                parts = ["step", p.name, _qual(p.run), repr(sorted(p.args.items())),
                         *map(_qual, p.gates), str(p.best_effort),
                         _qual(p.when) if p.when else "-", p.skip_to or "-"]
            else:
                parts = ["agent", p.name, p.role, ",".join(p.inputs),
                         _qual(p.result) if p.result else "-", *map(_qual, p.gates),
                         repr(p.retry), p.writes or "-", str(p.timeout), repr(p.on_fail)]
            h.update("\x1f".join(parts).encode() + b"\x1e")
        return h.hexdigest()
```

The `"\x1f"` and `b"\x1e"` in the code are real escape sequences (single backslash); only the docstring doubles the backslash.

- [ ] **Step 4: Run the tests and the gates**

Run: `uv run pytest -q tests/modules/workflow/domain/test_phases.py`
Expected: `53 passed`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass (the whole suite gave `3604 passed` in the trial); `All checks passed!`; `OK: no violations`.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/domain/phases.py tests/modules/workflow/domain/test_phases.py
git commit -m "workflow: Workflow.digest(), the declaration's sha256"
```

---

### Task 5: the four test maps

**Files:**
- Create: `docs/project/engine-test-map/test_phases.md`
- Create: `docs/project/engine-test-map/test_task.md`
- Create: `docs/project/engine-test-map/test_integrate.md`
- Create: `docs/project/engine-test-map/test_declared.md`

**Interfaces:**
- Consumes: the test names of Tasks 1-4 (each must exist; Step 2 checks this).
- Produces: documentation only.

- [ ] **Step 1: Write `docs/project/engine-test-map/test_phases.md`**

```markdown
# Test map: `am` `tests/workflow/test_phases.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_phases.py`, which tests `src/agent_manager/workflow/phases.py`. Card
`a7d41c09`.

## Findings

1. `Workflow.validate()` no longer loads roles. The caller passes `role_errors`, one entry per role that failed to
   load. Until milestone 4 brings the callers (the declared workflows and the runtime) and they load each role through
   the loader that story S5 (`849b7224`) brings over, no `unlit` test proves that a real missing or broken bundle is
   refused, or that a `role_root` is honoured. A caller that passes `{}` without loading would let a broken role
   through.
2. `Workflow.validate()` no longer reads `prompt.INPUT_NAMES`. The caller passes `input_names`. The tests use a
   stand-in set (`card`, `explore`, `branch`). The real set is the keys of `am:prompt.py:326-340` (`card`,
   `parent_story`, `repo_docs`, `explore`, `verification`, `spec_path`, `plan_path`, `branch`, `base_branch`,
   `plan_hash`, `merge_tip`, `conflict_files`, `feedback`), and it arrives with S5. Until a caller passes it, no
   `unlit` test proves the real resolver table is the one checked.

## Where each class went

| `am` name | `unlit` place |
|---|---|
| `LAUNCHER_MARGIN`, `Goto`, `Retry`, `Step`, `AgentPhase`, `Workflow`, `_qual` | `unlit/modules/workflow/domain/phases.py` |
| `WorkflowError` | `unlit/modules/workflow/domain/errors.py` |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_phases_module_never_imports_pygents:40` | left | — | the profile gives `domain/` only the `pydantic` library; `xarch check --strict`, which the guard test `tests/architecture/test_rules.py` runs, refuses a `pygents` import there. The docstring sentence it also asserts is not carried, because docstrings state the contract only |
| `test_defaults_match_the_declared_shape:52` | moved | `tests/modules/workflow/domain/test_phases.py::test_defaults_match_the_declared_shape` | adds that two `Step`s do not share one `args` dict |
| `test_phase_model_is_frozen:62` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_each_record_is_frozen` | a table; `setattr` instead of `# type: ignore`; adds the `Goto` and `Retry` rows |
| `test_phase_names_and_lookup:71` | moved | `tests/modules/workflow/domain/test_phases.py::test_phase_names_and_lookup` | |
| `test_unknown_phase_lookup_lists_known_names:78` | moved | `tests/modules/workflow/domain/test_phases.py::test_unknown_phase_lookup_lists_known_names` | |
| `test_workflow_error_names_the_phase:84` | moved | `tests/modules/workflow/domain/test_errors.py::test_a_workflow_error_names_the_phase` | |
| `test_valid_workflow_passes:92` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_a_valid_workflow_passes` | passes `input_names` and `role_errors={}` (Findings 1, 2) |
| `test_validate_refuses:112` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_validate_refuses[duplicate, skip_to to itself, when without skip_to, skip_to without when, goto to a later phase, goto with zero loops, role does not load, unknown input, timeout equal to the launcher, skip_to to an earlier phase, skip_to to an unknown phase, goto to itself, goto to an unknown phase]` | the role row gives a `role_errors` entry instead of a missing bundle (Finding 1) |
| `test_duplicate_is_checked_before_any_other_rule:118` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_duplicate_is_checked_before_any_other_rule` | the bad role is a `role_errors` entry |
| `test_when_without_skip_to_names_both_fields:125` | moved | `tests/modules/workflow/domain/test_phases.py::test_when_without_skip_to_names_both_fields` | |
| `test_an_earlier_phase_name_is_a_valid_input:131` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_earlier_phase_name_is_a_valid_input` | |
| `test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input:135` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_earlier_phase_name_outside_the_resolver_table_is_a_valid_input` | `"design"` is outside the stand-in set (Finding 2) |
| `test_an_input_naming_a_later_or_same_phase_is_refused:141` | moved | `tests/modules/workflow/domain/test_phases.py::test_an_input_naming_a_later_or_same_phase_is_refused` | |
| `test_role_failure_is_chained_and_honours_role_root:150` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_a_role_that_does_not_load_is_refused_with_its_error_chained` | the chaining is proved here; the `role_root` half is left for S5 and milestone 4 (Finding 1) |
| `test_timeout_just_above_the_launcher_passes:160` | moved | `tests/modules/workflow/domain/test_phases.py::test_timeout_just_above_the_launcher_passes` | |
| `test_digest_is_stable_and_sensitive:167` | reshaped | `tests/modules/workflow/domain/test_phases.py::test_digest_is_stable` and `tests/modules/workflow/domain/test_phases.py::test_digest_is_sensitive[reorder, rename, gate swap, retry, timeout, role, inputs]` | the loop is a table |
| `test_digest_is_a_sha256_hex_string:183` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_is_a_sha256_hex_string` | |
| `test_digest_changes_when_skip_to_or_on_fail_is_retargeted:188` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_changes_when_skip_to_or_on_fail_is_retargeted` | |
| `test_digest_ignores_args_order:201` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_ignores_args_order` | |
| `test_digest_covers_every_step_field:227` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_covers_every_step_field[run, best_effort, when, gates]` | |
| `test_digest_covers_every_agent_field:238` | moved | `tests/modules/workflow/domain/test_phases.py::test_digest_covers_every_agent_field[result, writes, gates]` | |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_the_launcher_margin_is_five_minutes` | `am` pins it only in `test_declared.py`, which is left |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_a_role_absent_from_role_errors_counts_as_loading` | pins the new parameter's contract |
| — | added | `tests/modules/workflow/domain/test_phases.py::test_the_first_fault_in_declared_order_is_reported` | four rows; pins that values-in kept `am`'s order of checks |
```

- [ ] **Step 2: Write `docs/project/engine-test-map/test_task.md`**

```markdown
# Test map: `am` `tests/workflow/test_task.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_task.py`, which tests `src/agent_manager/workflow/task.py`. Card
`a7d41c09`.

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/task.py` is left for milestone 4.

## Tests

Every row is `left`: `workflow/task.py` and `workflow/integrate.py`, the declared workflows, import the steps and the
dispatcher, and so land with them in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_task_has_the_fourteen_phases_in_spec_order:59` | left | — | milestone 4 |
| `test_the_worktree_phase_is_the_real_worktree_step:64` | left | — | milestone 4 |
| `test_no_agent_phase_precedes_the_worktree_phase:71` | left | — | milestone 4 |
| `test_plan_check_skips_forward_to_docs_commit_when_a_plan_exists:88` | left | — | milestone 4 |
| `test_docs_commit_sits_between_the_marker_and_the_coder:96` | left | — | milestone 4 |
| `test_mark_validated_stamps_the_plan_between_validation_and_implement:120` | left | — | milestone 4 |
| `test_the_rollup_phases_are_best_effort_with_their_status:146` | left | — | milestone 4 |
| `test_verify_runs_the_suite_and_gates_on_it_passing:156` | left | — | milestone 4 |
| `test_explore_carries_both_gates_and_its_retry_policy:165` | left | — | milestone 4 |
| `test_spec_declares_the_spec_result_and_still_writes_the_specs_document:175` | left | — | milestone 4 |
| `test_plan_declares_the_plan_result_and_writes_the_plans_document:191` | left | — | milestone 4 |
| `test_every_agent_phase_declares_a_result:201` | left | — | milestone 4 |
| `test_review_carries_its_three_gates_blockers_first:210` | left | — | milestone 4 |
| `test_the_plan_hash_gate_is_the_adapter_not_the_bare_reducer:225` | left | — | milestone 4 |
| `test_implement_is_handed_the_plan_hash_last_after_the_documents:235` | left | — | milestone 4 |
| `test_no_phase_declares_plan_hash_before_docs_commit_runs:256` | left | — | milestone 4 |
| `test_every_declared_result_model_is_in_the_shipped_table:272` | left | — | milestone 4 |
| `test_both_validation_phases_declare_the_same_critic_model:287` | left | — | milestone 4 |
| `test_each_critic_brief_names_only_its_phases_inputs:295` | left | — | milestone 4 |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:449` | left | — | milestone 4 |
| `test_every_gate_binds_every_parameter_against_real_results:467` | left | — | milestone 4 |
| `test_every_gate_passes_on_a_healthy_run:479` | left | — | milestone 4 |
| `test_review_gate_reads_a_real_dumped_zero_commit_count_and_blocks:486` | left | — | milestone 4 |
| `test_review_gate_reads_a_real_dumped_untagged_count_and_blocks:498` | left | — | milestone 4 |
| `test_the_plan_hash_gate_compares_the_recorded_hash_to_the_review_hash:508` | left | — | milestone 4 |
| `test_exploration_output_gate_matches_a_caller_provided_suite:530` | left | — | milestone 4 |
| `test_exploration_output_gate_still_catches_an_implausible_dumped_suite:543` | left | — | milestone 4 |
| `test_critic_blockers_gate_fires_on_both_validation_phases:553` | left | — | milestone 4 |
| `test_verification_passed_gate_blocks_a_red_suite_on_the_verify_phase:566` | left | — | milestone 4 |
| `test_implement_blocked_gate_reads_a_real_dumped_blocked_result_and_blocks:575` | left | — | milestone 4 |
```

- [ ] **Step 3: Write `docs/project/engine-test-map/test_integrate.md`**

```markdown
# Test map: `am` `tests/workflow/test_integrate.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_integrate.py`, which tests `src/agent_manager/workflow/integrate.py`.
Card `a7d41c09`.

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/integrate.py` is left for milestone 4.

## Tests

Every row is `left`: `workflow/task.py` and `workflow/integrate.py`, the declared workflows, import the steps and the
dispatcher, and so land with them in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_integrate_is_resolve_then_verify_with_no_worktree_phase:47` | left | — | milestone 4 |
| `test_resolve_is_the_resolver_judged_by_the_merge_gate_with_two_attempts:60` | left | — | milestone 4 |
| `test_verify_is_shaped_exactly_like_the_task_workflows_verify:72` | left | — | milestone 4 |
| `test_no_resolve_input_is_produced_by_another_phase_or_reserved:84` | left | — | milestone 4 |
| `test_the_workflow_still_holds_exactly_the_gates_this_suite_covers:137` | left | — | milestone 4 |
| `test_every_gate_binds_every_required_parameter_against_real_results:153` | left | — | milestone 4 |
| `test_the_merge_gate_binds_the_integration_worktree_and_never_the_git_runner:162` | left | — | milestone 4 |
| `test_the_verification_gate_passes_a_green_suite_on_the_verify_phase:172` | left | — | milestone 4 |
| `test_every_resolve_input_renders_through_the_shipped_table:180` | left | — | milestone 4 |
| `test_integrates_verify_binds_the_synthetic_subtasks_card_id:195` | left | — | milestone 4 |
```

- [ ] **Step 4: Write `docs/project/engine-test-map/test_declared.md`**

```markdown
# Test map: `am` `tests/workflow/test_declared.py`

Source: `am` at `74cc2a0`, `tests/workflow/test_declared.py`, which tests `src/agent_manager/workflow/task.py` and
`src/agent_manager/workflow/integrate.py`. Card `a7d41c09`.

## Findings

None yet. Every test here is left for milestone 4, which writes its own findings.

## Where each class went

`workflow/task.py` and `workflow/integrate.py` are left for milestone 4.

## Tests

Every row is `left`: it imports both declared workflows, which land in milestone 4 (`workflow`).

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_both_validate:29` | left | — | milestone 4 |
| `test_launcher_timeout_is_the_dispatch_default:34` | left | — | milestone 4 |
| `test_task_timeouts_are_the_chosen_values_floored_above_the_launcher:39` | left | — | milestone 4 |
| `test_the_floor_is_the_launcher_timeout_plus_the_one_margin:55` | left | — | milestone 4; the margin's value alone is proved now by `tests/modules/workflow/domain/test_phases.py::test_the_launcher_margin_is_five_minutes` |
| `test_integrate_timeout_is_floored_above_the_launcher:64` | left | — | milestone 4 |
| `test_integrate_reuses_the_task_timeout_floor:69` | left | — | milestone 4 |
| `test_declared_modules_never_import_pygents:77` | left | — | milestone 4 |
| `test_each_validation_phase_names_its_own_critic:83` | left | — | milestone 4 |
| `test_task_critics_loop_back_once:88` | left | — | milestone 4 |
| `test_integrate_declares_no_loop_and_no_feedback:104` | left | — | milestone 4 |
```

- [ ] **Step 5: Check every `unlit` test the maps name exists, and the row counts**

Run:

```bash
for t in $(grep -oh 'test_phases.py::test_[a-z_]*' docs/project/engine-test-map/*.md | sort -u | cut -d: -f3); do
  grep -q "def $t(" tests/modules/workflow/domain/test_phases.py || echo "MISSING $t"; done
grep -q "def test_a_workflow_error_names_the_phase(" tests/modules/workflow/domain/test_errors.py || echo "MISSING errors test"
for f in test_phases test_task test_integrate test_declared; do
  echo "$f $(grep -c '^| `test_' docs/project/engine-test-map/$f.md)"; done
```

Expected: no `MISSING` line; counts `test_phases 21`, `test_task 30`, `test_integrate 10`, `test_declared 10`.

- [ ] **Step 6: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `All checks passed!`; `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add docs/project/engine-test-map/test_phases.md docs/project/engine-test-map/test_task.md \
        docs/project/engine-test-map/test_integrate.md docs/project/engine-test-map/test_declared.md
git commit -m "docs: the test maps for am's workflow tests (phases, task, integrate, declared)"
```

---

## Self-review against the spec

- B1 `WorkflowError`: Task 1 (empty-string phase gives the bare message: `if phase` is falsy for `""`, as in `am`).
- B2 records, field order, defaults, frozenness, `Callable`/`Mapping` from `collections.abc`, no `__future__`: Task 2.
- B3 `phase_names` / `phase()`: Task 2.
- B4 `validate()` with keyword-only required `input_names` and `role_errors`, the order of checks, the messages, `from error`: Task 3; first-fault order pinned by its four-row table.
- B5 `digest()` and the private `_qual`: Task 4.
- B6 no `#` comments, contract-only docstrings with none of the listed `am` references: Tasks 1-4 code.
- Every row of the spec's Tests table is present (names as given); the spec's Review Focus items 1-5 are pinned in Tasks 2-4.
- The four test maps with their findings, sections and rows: Task 5; rows were listed with `grep -n "def test_"` in the pin.
- Out of scope respected: no `contract/`, `published.py`, `cli/`, `bootstrap/`, `tests/scenario/`, profile or guard-test change.

<!-- task-pipeline: validated -->
