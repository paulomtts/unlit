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
