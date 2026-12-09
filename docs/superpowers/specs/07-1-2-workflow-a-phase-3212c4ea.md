# 07.1.2 workflow: a phase table is read into a phase

Card `3212c4ea`, story S1 (`0a652892`), blocked by 07.1.1 (landed on this branch at `0b98c921`).

**Parent documents.** "The design" is the first M07 design,
`git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md` (`m07-spec` at
`320042c9`). "The plan" is its plan, `git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md`.
"The revised design" and "the revised plan" are
`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` and
`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`. The revised plan leaves this card as it is
(revised plan, lines 85-89): `read_phase` is the engine's grammar, and the bundled declarations (07.1.3, 07.1.4) and the
tables `compose_flow` makes (07.1.6) are read through it. Card 07.1.9 later adds keys to it (revised plan, lines
117-123), so the reader must take new keys without being restructured.

## 1. What it delivers

One pure function, `read_phase`, that reads **one phase table** (a mapping parsed from TOML or written as data) against a
`Registry` and gives back either the `Step` or `AgentPhase` it describes, or every problem the table has. No code calls
it yet: card 07.1.3 does.

```python
def read_phase(
    table: object,
    registry: Registry,
    *,
    key: str,
    bundled: bool = False,
) -> tuple[Step | AgentPhase | None, tuple[DeclarationProblem, ...]]
```

In `unlit/modules/workflow/application/logic/read_phase.py` (new; `uv run xarch where` places it in
`application/logic/`: it may import only `workflow`'s `application/logic/` and `domain/` and `kernel/`, uses no outside
library, and does no I/O and reads no clock).

## 2. What it builds on, as landed (the code wins)

| Name | Where | Landed shape |
|---|---|---|
| `Registry(steps, gates, predicates, results)`, `StepEntry(run, args)`, `DeclarationProblem(key, message)`, `UNDECLARABLE_PHASE_NAMES` | `workflow/domain/declaration.py` | as the design's section 3 (lines 61-109) writes them |
| `Step(name, run, args, gates, best_effort, when, skip_to, on_fail)` | `workflow/domain/phases.py` | `on_fail: Goto \| None = None` **is** landed, so the design's section 12 row a (line 419) holds: a step offers `on_fail` |
| `AgentPhase(name, role, inputs, result, gates, retry, writes, timeout, on_fail)` | same | `result` has no default: an absent `result` is passed as `None` |
| `Goto(phase, max_loops=1)`, `Retry(max_attempts, on)`, `DEFAULT_AGENT_TIMEOUT` | same | |
| `agent_timeout(minutes) -> timedelta` | `workflow/application/logic/agent_timeout.py` | raises `minutes` to `AGENT_TIMEOUT_FLOOR` |
| `expand_writes(template, stem, *, phase, input_name) -> str` | `workflow/application/logic/writes_path.py` | raises `EngineError` on a placeholder other than `{stem}`, an absolute result or a `..` |
| `VerdictStatus` | `workflow/domain/dispatch.py:37` | `"ok", "schema_invalid", "gate_failed", "harness_error"`; the retry outcomes are the three that are not `ok`, in that order |

No existing file changes.

## 3. The contract

Inherited from the design's section 4 (lines 110-153) and the plan's Task 2 (the plan, lines 132-215); the points
marked **(chosen)** are left open by both and are settled here, each pinned by a test in section 6.

1. **Pure.** It never raises, whatever `table` holds, and never calls a callable it takes from the registry (it only
   looks names up). It reads no file, clock or environment.
2. **Phase or problems.** The phase is `None` exactly when the problem tuple is non-empty. With no problem the phase is
   a `Step` or an `AgentPhase` equal (by `==`) to the one written by hand from the same values.
3. **Keys of problems.** Every problem's `key` is `key` joined to the path inside the table by `.`
   (`key="add[0]"`, path `gates[1]` → `add[0].gates[1]`); with `key=""` it is the path alone. A problem about the
   table as a whole (not a table; not exactly one of `step` and `role`) has `key` itself as its key (so `""` when
   `key=""`). A list entry's path is `<list key>[<index from 0>]`; a key of an inner table is `<outer>.<inner>`.
4. **The kind.** A table with `step` and no `role` is a step; with `role` and no `step` an agent phase. Neither, or
   both, is the problem ``must have exactly one of `step` and `role` `` (the backticks are part of the message).
   `name` is still judged **(chosen)**, and its problem comes **before** this one; no other key is judged, as there is
   no kind to judge it against.
5. **Skipped keys.** `after` and `before` are skipped, not judged, on either kind and in either mode: their owners read
   them (the plan, line 145). With `bundled=True`, `fixed` is skipped too, whatever its value; with `bundled=False`,
   `fixed` is an unknown key (`is not a key of a step` / `is not a key of an agent phase`).
6. **A boolean is never an integer** (the plan, line 165): `true` is refused wherever an integer is asked for. An `args`
   value matches an allowed value only when it has the allowed value's exact type and equals it, so `1` is not `true`
   and `0` is not `false`.
7. **Order of problems.** All problems of one key come together. Keys are judged in the order of the design's table of
   keys (line 124 onward): `name`, `step`, `args`, `best_effort`, `when`/`skip_to`, `role`, `inputs`, `result`, `retry`,
   `writes`, `timeout_minutes`, `gates`, `on_fail`; a kind judges only its own keys. Then **(chosen)** every key that
   is not a key of the table's kind (a key of the other kind, `fixed` when not bundled, or a key of neither), one
   problem each, in the order the table gives them. Inside a list, entries in index order; inside `retry` and
   `on_fail`, their keys in the order written below, then their unknown keys in the table's order.
8. **Names.** A problem about a name the registry lacks lists the names it holds, sorted, joined by `, `.
9. **Nothing beyond one table.** Whether `skip_to` and `on_fail.phase` name a phase in the right place, whether the
   role loads, whether each input resolves, a duplicate name, and `best_effort` given with `on_fail` stay
   `Workflow.validate`'s to say (the design, lines 147-149). `read_phase` accepts them.

## 4. The keys

`(k)` below is the path of the key. A value is a **non-empty string** when it is a `str` of length at least 1.

### Both kinds

| Key | Accepts | Becomes | Problems (path: message) |
|---|---|---|---|
| `name` (required) | a string that fully matches `[a-z][a-z0-9_]{0,39}` and is not in `UNDECLARABLE_PHASE_NAMES` | the phase's `name` | absent → `name: is required`; not a `str`, or a `str` of another form (a trailing newline included) → `name: must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter`; in `UNDECLARABLE_PHASE_NAMES` → `name: '<name>' is a name the engine's binding owns` |
| `gates` | a list; each entry a non-empty string that is a key of `registry.gates` | `gates`: the registered callables, in the list's order; absent → `()` | not a list → `gates: must be a list of non-empty strings`; an entry not a non-empty string **(chosen)** → `gates[n]: must be a non-empty string`; an entry the registry lacks → `gates[n]: names no gate; the gates are: <sorted names>` |
| `on_fail` | a table with `phase` (required) and `max_loops` (default 1) | `on_fail = Goto(phase, max_loops)`; absent → `None` | not a table → `on_fail: must be a table`; `phase` absent **(chosen)** → `on_fail.phase: is required`; `phase` not a non-empty string → `on_fail.phase: must be a non-empty string`; `max_loops` not an integer from 1 to 5 → `on_fail.max_loops: must be an integer from 1 to 5`; another key **(chosen)** → `on_fail.<k>: is not a key of on_fail` |

### A step

| Key | Accepts | Becomes | Problems |
|---|---|---|---|
| `step` (required) | a non-empty string that is a key of `registry.steps` | `run = registry.steps[step].run` | not a non-empty string **(chosen)** → `step: must be a non-empty string`; not a key → `step: names no step; the steps are: <sorted names>` |
| `args` | a table whose every key is a key of the step's `StepEntry.args` and whose value is one of that key's allowed values (contract point 6) | `args`: a new `dict` of the given pairs; absent → `{}` | not a table → `args: must be a table`; a key not declarable → `args.<k>: is not an argument a declaration may set for this step (it may set: <declarable names in the entry's order, joined by ", ", or "nothing">)`; a value not allowed → `args.<k>: must be one of <each allowed value as JSON, joined by ", ">` (`true, false`; `"in_progress", "done"`). The given value is never rendered. When `step` itself has a problem, the `args` keys are not judged **(chosen)**, but `args` not being a table still is |
| `best_effort` | `true` or `false` | `best_effort`; absent → `False` | not a `bool` → `best_effort: must be a boolean` |
| `when` | a non-empty string that is a key of `registry.predicates`, given with `skip_to` | `when = registry.predicates[when]` | given without `skip_to`, or `skip_to` given without `when` → `when`: `` `when` and `skip_to` must be given together `` (the backticks are part of the message); not a non-empty string → `when: must be a non-empty string`; not a key → `when: names no predicate; the predicates are: <sorted names>` (in this order) |
| `skip_to` | a non-empty string, given with `when` | `skip_to` | not a non-empty string → `skip_to: must be a non-empty string` (after `when`'s problems) |

### An agent phase

| Key | Accepts | Becomes | Problems |
|---|---|---|---|
| `role` (required) | a non-empty string | `role` | not a non-empty string → `role: must be a non-empty string` |
| `inputs` (required) | a list, possibly empty, of non-empty strings | `inputs` as a tuple | absent **(chosen)** → `inputs: is required`; not a list → `inputs: must be a list of non-empty strings`; an entry not a non-empty string **(chosen)** → `inputs[n]: must be a non-empty string` |
| `result` | a non-empty string that is a key of `registry.results` | `result = registry.results[result]`; absent → `None` | not a non-empty string → `result: must be a non-empty string`; not a key → `result: names no result; the results are: <sorted names>` |
| `retry` | a table with `max_attempts` (required, integer 1 to 5) and `on` (required, a non-empty list of `schema_invalid`, `gate_failed`, `harness_error`) | `retry = Retry(max_attempts, tuple(on))` in the list's order; absent → `None` | not a table → `retry: must be a table`; `max_attempts` absent → `retry.max_attempts: is required`; not an integer 1 to 5 → `retry.max_attempts: must be an integer from 1 to 5`; `on` absent → `retry.on: is required`; not a list, or empty **(chosen)** → `retry.on: must be a non-empty list of schema_invalid, gate_failed, harness_error`; an entry not one of the three (of any type) → `retry.on[n]: must be one of schema_invalid, gate_failed, harness_error`; another key → `retry.<k>: is not a key of retry` |
| `writes` | a non-empty string `expand_writes` accepts | `writes`; absent → `None` | not a non-empty string **(chosen: the empty string names no file)** → `writes: must be a non-empty string`; refused by `expand_writes` (called with any fixed stem; its `EngineError` is caught) → `writes: must be a relative path with no .. and no placeholder but {stem}` |
| `timeout_minutes` | an `int` (not a `bool`) from 1 to 1440 | `timeout = agent_timeout(timeout_minutes)`; absent → `DEFAULT_AGENT_TIMEOUT` | otherwise → `timeout_minutes: must be an integer from 1 to 1440` |

Plus `gates` and `on_fail` of "Both kinds", judged at their places in contract point 7's order.

### Not a table

`table` that is not a mapping (a list, a string, `None`, a number) → one problem, `<key>: must be a table`, and nothing
else is judged.

### Values of another type

Any value that is not of the type a row accepts (a `datetime.date`, a `float`, a nested table, a list where a string is
asked, a `bool` where an integer is asked) is the row's "not a …" problem. Type is checked before any lookup, so an
unhashable value (a list or table given as `step`, `when`, `result`, a gate entry or a `retry.on` entry) is a problem,
never a `TypeError`.

## 5. Shape of the code (for the planner)

- Private functions per kind (`_read_step`, `_read_agent`) and per compound key (`_read_args`, `_read_retry`,
  `_read_on_fail`, `_read_names` for `gates`), so no function outgrows the lint limits (the plan, line 209).
- Each list of names and each limit is written once: the step keys, the agent keys, the retry outcomes (from the
  three non-`ok` values of `VerdictStatus`, in its order), the name pattern, `1..5`, `1..1440`. Card 07.1.9 adds keys
  to these lists.
- `json` (standard library) renders allowed `args` values; `re` holds the name pattern.

## 6. Tests

All in `tests/modules/workflow/application/logic/test_read_phase.py`, **unit** tier: `read_phase` is a pure function
of `application/logic/`, and the tier proves a pure rule by calling it with no port, fake or I/O
(`docs/project/testing.md`, section 3.1; `xarch where` names this file as its unit test). A registry of stand-ins is
built in the file: plain functions `find`, `mark`, `plain`, `found`, `gate`, `other_gate`, and `ExploreResult` from
`workflow/domain/results.py` as the stand-in result record (the tier lists no outside library, so no pydantic model is
declared in the test). `find`'s entry declares `{"status": ("in_progress", "done")}`, `mark`'s
`{"fast_forward": (True, False)}`, and a third step, `plain`, declares no argument (the `"nothing"` form of the
`args` message). Tests are written first and fail on the missing module.

| Test | Proves |
|---|---|
| `test_a_step_table_becomes_the_step` | the plan's example: every step key read into the equal `Step` |
| `test_an_agent_table_becomes_the_agent_phase` | the plan's example: every agent key read into the equal `AgentPhase`, `retry.on` and `gates` in the given order |
| `test_read_phase_refuses` | parametrized, an `id` per message of section 4 and per **(chosen)** point, each asserting the exact tuple of `(key, message)` pairs and that the phase is `None`. Rows include: not a table; `name` absent, of another form, `"a\n"`, 41 characters, starting with a digit, `"checks"` (owned); neither and both of `step`/`role` (with a bad `name` as well: two problems); a key of the other kind on each kind; `step` unknown and a list; `args` not a table, key not declarable (both forms of the list), value not listed, `1` for `fast_forward`; `best_effort = 1`; `when` alone, `skip_to` alone, `when` unknown; `role` empty; `inputs` absent, a string, `[""]`; `result` unknown; `retry` not a table, each inner key absent, `max_attempts` 0, 6 and `true`, `on` empty, `on` entry `"ok"`, unknown key in `retry`; `writes` empty, `"/abs"`, `"../x"`, `"{card}.md"`; `timeout_minutes` 0, 1441, `true`; `gates` a string, entry unknown, entry a list; `on_fail` not a table, `phase` absent, `max_loops` 0 and 6, unknown key in `on_fail` |
| `test_every_problem_of_a_table_is_named` | three faults in one table (say a bad `name`, an unknown gate, a `timeout_minutes` of 0) give three problems, in contract point 7's order, the unknown keys last |
| `test_a_value_of_another_type_is_a_problem` | a `datetime.date`, `1.5` and a nested table, each under `role`, `timeout_minutes` and `gates` (nine rows): one problem each, the row's message, no exception (review focus 1 of the plan) |
| `test_an_unhashable_value_is_a_problem` | a list and a table given as `step`, `when`, `result`, a gate entry and a `retry.on` entry, in an otherwise valid table (`skip_to` given beside `when`): one problem each, no exception |
| `test_an_agent_phase_without_a_time_limit_has_the_default` | no `timeout_minutes` → `timeout == DEFAULT_AGENT_TIMEOUT`; `timeout_minutes = 1` → `agent_timeout(1)` |
| `test_an_absent_key_takes_the_phase_default` | a minimal step (`name`, `step`) and a minimal agent phase (`name`, `role`, `inputs`) equal `Step(name, run)` and `AgentPhase(name, role, inputs, None)` |
| `test_fixed_is_a_key_only_of_a_bundled_table` | `bundled=False`: `fixed` → `fixed: is not a key of a step` (and of an agent phase); `bundled=True`: `fixed = true` and `fixed = "x"` give no problem and the same phase |
| `test_after_and_before_are_not_judged` | `after`/`before` of any value, in both modes, give no problem |
| `test_the_key_prefixes_every_problem` | `key="add[2]"` → `add[2].step`, `add[2].gates[0]`, `add[2].retry.on[1]`, and `add[2]` for a non-table and for the exactly-one problem |
| `test_no_registered_code_is_called` | a registry whose every callable raises when called: a table naming each of them reads with no problem |
| `test_a_step_may_loop_back` **[06]** | a step with `on_fail = {phase = "spec", max_loops = 3}` → `Step(..., on_fail=Goto("spec", 3))`; with `on_fail = {phase = "spec"}` → `Goto("spec", 1)` |

The two `test_a_..._becomes_...` tests and `test_a_step_may_loop_back` pass only on correct reading;
`test_read_phase_refuses` fails first on the missing module, then row by row on each missing check.

## 7. Gates and constraints

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green; `export TMPDIR=/home/mtts/.cache/ur-tmp`
  before a test run.
- No `#` comments in `unlit/` or `tests/`; the module and `read_phase` docstrings state the contract of section 3 only.
- No existing test changes; no file under `unlit/modules/workflow/adapters/bundles/` or `tests/scenario/` changes;
  nothing in `unlit/bootstrap/`. Digests, briefs, events and every refusal's text are untouched: nothing calls
  `read_phase` yet, so "no declaration, no difference" (revised design, section 11) holds trivially.
- Commit subject: `workflow: a phase table is read into a phase` (the plan, Task 2 step 5), made by the engineer who
  executes the plan.

## 8. Out of scope

- The bundled declarations `TASK`, `INTEGRATE` (07.1.3) and `CHECK_PHASES` (07.1.4), including who reads `fixed`.
  (The landed `repair` builds `Goto("fix", max_fixes - 1)`; `check.max_fixes` is held to 1 to 5 by
  `profile/domain/settings.py:132`, so its `max_loops` stays within this reader's 1 to 5.)
- A repository's flows and edits (`read_flow`, `compose_flow`, `after`/`before` placement), any service, the profile,
  `runs`.
- The keys card 07.1.9 adds (`prompt`, `instructions`, `model`, `limit_minutes`, `blocks`, `notes`, `StepEntry.texts`).
- Anything `Workflow.validate` judges across phases (contract point 9).
- Everything of the revised design's sections 14 and 16.
