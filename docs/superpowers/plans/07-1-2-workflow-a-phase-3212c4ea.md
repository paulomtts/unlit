# 07.1.2 workflow: a phase table is read into a phase — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure function `read_phase`, which reads one phase table against a `Registry` into the `Step` or `AgentPhase` it describes, or into every `DeclarationProblem` the table has.

**Architecture:** One new file in `workflow`'s `application/logic/` (pure: imports only `workflow`'s `application/logic/` and `domain/`, no outside library, no I/O, no clock), split into private readers per kind (`_read_step`, `_read_agent`) and per compound key (`_read_args`, `_read_when`, `_read_names`, `_read_on_fail`, `_read_retry`, ...). Problems are collected as `(path, message)` pairs into one list, in the contract's key order, and prefixed with `key` at the end. One unit-tier test file, written first.

**Tech Stack:** Python 3.13, standard library only (`re`, `json`, `typing.get_args`), pytest.

**Spec:** `docs/superpowers/specs/07-1-2-workflow-a-phase-3212c4ea.md` (prepended verbatim below, headings demoted one level).

---

## The spec (verbatim)

## 07.1.2 workflow: a phase table is read into a phase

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

### 1. What it delivers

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

### 2. What it builds on, as landed (the code wins)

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

### 3. The contract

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

### 4. The keys

`(k)` below is the path of the key. A value is a **non-empty string** when it is a `str` of length at least 1.

#### Both kinds

| Key | Accepts | Becomes | Problems (path: message) |
|---|---|---|---|
| `name` (required) | a string that fully matches `[a-z][a-z0-9_]{0,39}` and is not in `UNDECLARABLE_PHASE_NAMES` | the phase's `name` | absent → `name: is required`; not a `str`, or a `str` of another form (a trailing newline included) → `name: must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter`; in `UNDECLARABLE_PHASE_NAMES` → `name: '<name>' is a name the engine's binding owns` |
| `gates` | a list; each entry a non-empty string that is a key of `registry.gates` | `gates`: the registered callables, in the list's order; absent → `()` | not a list → `gates: must be a list of non-empty strings`; an entry not a non-empty string **(chosen)** → `gates[n]: must be a non-empty string`; an entry the registry lacks → `gates[n]: names no gate; the gates are: <sorted names>` |
| `on_fail` | a table with `phase` (required) and `max_loops` (default 1) | `on_fail = Goto(phase, max_loops)`; absent → `None` | not a table → `on_fail: must be a table`; `phase` absent **(chosen)** → `on_fail.phase: is required`; `phase` not a non-empty string → `on_fail.phase: must be a non-empty string`; `max_loops` not an integer from 1 to 5 → `on_fail.max_loops: must be an integer from 1 to 5`; another key **(chosen)** → `on_fail.<k>: is not a key of on_fail` |

#### A step

| Key | Accepts | Becomes | Problems |
|---|---|---|---|
| `step` (required) | a non-empty string that is a key of `registry.steps` | `run = registry.steps[step].run` | not a non-empty string **(chosen)** → `step: must be a non-empty string`; not a key → `step: names no step; the steps are: <sorted names>` |
| `args` | a table whose every key is a key of the step's `StepEntry.args` and whose value is one of that key's allowed values (contract point 6) | `args`: a new `dict` of the given pairs; absent → `{}` | not a table → `args: must be a table`; a key not declarable → `args.<k>: is not an argument a declaration may set for this step (it may set: <declarable names in the entry's order, joined by ", ", or "nothing">)`; a value not allowed → `args.<k>: must be one of <each allowed value as JSON, joined by ", ">` (`true, false`; `"in_progress", "done"`). The given value is never rendered. When `step` itself has a problem, the `args` keys are not judged **(chosen)**, but `args` not being a table still is |
| `best_effort` | `true` or `false` | `best_effort`; absent → `False` | not a `bool` → `best_effort: must be a boolean` |
| `when` | a non-empty string that is a key of `registry.predicates`, given with `skip_to` | `when = registry.predicates[when]` | given without `skip_to`, or `skip_to` given without `when` → `when`: `` `when` and `skip_to` must be given together `` (the backticks are part of the message); not a non-empty string → `when: must be a non-empty string`; not a key → `when: names no predicate; the predicates are: <sorted names>` (in this order) |
| `skip_to` | a non-empty string, given with `when` | `skip_to` | not a non-empty string → `skip_to: must be a non-empty string` (after `when`'s problems) |

#### An agent phase

| Key | Accepts | Becomes | Problems |
|---|---|---|---|
| `role` (required) | a non-empty string | `role` | not a non-empty string → `role: must be a non-empty string` |
| `inputs` (required) | a list, possibly empty, of non-empty strings | `inputs` as a tuple | absent **(chosen)** → `inputs: is required`; not a list → `inputs: must be a list of non-empty strings`; an entry not a non-empty string **(chosen)** → `inputs[n]: must be a non-empty string` |
| `result` | a non-empty string that is a key of `registry.results` | `result = registry.results[result]`; absent → `None` | not a non-empty string → `result: must be a non-empty string`; not a key → `result: names no result; the results are: <sorted names>` |
| `retry` | a table with `max_attempts` (required, integer 1 to 5) and `on` (required, a non-empty list of `schema_invalid`, `gate_failed`, `harness_error`) | `retry = Retry(max_attempts, tuple(on))` in the list's order; absent → `None` | not a table → `retry: must be a table`; `max_attempts` absent → `retry.max_attempts: is required`; not an integer 1 to 5 → `retry.max_attempts: must be an integer from 1 to 5`; `on` absent → `retry.on: is required`; not a list, or empty **(chosen)** → `retry.on: must be a non-empty list of schema_invalid, gate_failed, harness_error`; an entry not one of the three (of any type) → `retry.on[n]: must be one of schema_invalid, gate_failed, harness_error`; another key → `retry.<k>: is not a key of retry` |
| `writes` | a non-empty string `expand_writes` accepts | `writes`; absent → `None` | not a non-empty string **(chosen: the empty string names no file)** → `writes: must be a non-empty string`; refused by `expand_writes` (called with any fixed stem; its `EngineError` is caught) → `writes: must be a relative path with no .. and no placeholder but {stem}` |
| `timeout_minutes` | an `int` (not a `bool`) from 1 to 1440 | `timeout = agent_timeout(timeout_minutes)`; absent → `DEFAULT_AGENT_TIMEOUT` | otherwise → `timeout_minutes: must be an integer from 1 to 1440` |

Plus `gates` and `on_fail` of "Both kinds", judged at their places in contract point 7's order.

#### Not a table

`table` that is not a mapping (a list, a string, `None`, a number) → one problem, `<key>: must be a table`, and nothing
else is judged.

#### Values of another type

Any value that is not of the type a row accepts (a `datetime.date`, a `float`, a nested table, a list where a string is
asked, a `bool` where an integer is asked) is the row's "not a …" problem. Type is checked before any lookup, so an
unhashable value (a list or table given as `step`, `when`, `result`, a gate entry or a `retry.on` entry) is a problem,
never a `TypeError`.

### 5. Shape of the code (for the planner)

- Private functions per kind (`_read_step`, `_read_agent`) and per compound key (`_read_args`, `_read_retry`,
  `_read_on_fail`, `_read_names` for `gates`), so no function outgrows the lint limits (the plan, line 209).
- Each list of names and each limit is written once: the step keys, the agent keys, the retry outcomes (from the
  three non-`ok` values of `VerdictStatus`, in its order), the name pattern, `1..5`, `1..1440`. Card 07.1.9 adds keys
  to these lists.
- `json` (standard library) renders allowed `args` values; `re` holds the name pattern.

### 6. Tests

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

### 7. Gates and constraints

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` all green; `export TMPDIR=/home/mtts/.cache/ur-tmp`
  before a test run.
- No `#` comments in `unlit/` or `tests/`; the module and `read_phase` docstrings state the contract of section 3 only.
- No existing test changes; no file under `unlit/modules/workflow/adapters/bundles/` or `tests/scenario/` changes;
  nothing in `unlit/bootstrap/`. Digests, briefs, events and every refusal's text are untouched: nothing calls
  `read_phase` yet, so "no declaration, no difference" (revised design, section 11) holds trivially.
- Commit subject: `workflow: a phase table is read into a phase` (the plan, Task 2 step 5), made by the engineer who
  executes the plan.

### 8. Out of scope

- The bundled declarations `TASK`, `INTEGRATE` (07.1.3) and `CHECK_PHASES` (07.1.4), including who reads `fixed`.
  (The landed `repair` builds `Goto("fix", max_fixes - 1)`; `check.max_fixes` is held to 1 to 5 by
  `profile/domain/settings.py:132`, so its `max_loops` stays within this reader's 1 to 5.)
- A repository's flows and edits (`read_flow`, `compose_flow`, `after`/`before` placement), any service, the profile,
  `runs`.
- The keys card 07.1.9 adds (`prompt`, `instructions`, `model`, `limit_minutes`, `blocks`, `notes`, `StepEntry.texts`).
- Anything `Workflow.validate` judges across phases (contract point 9).
- Everything of the revised design's sections 14 and 16.

---

## Global Constraints

- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green; run `export TMPDIR=/home/mtts/.cache/ur-tmp` before any test run.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only (what a caller can rely on), never history, implementation or a comparison with `am`.
- `read_phase.py` lives in `unlit/modules/workflow/application/logic/`: it may import only `workflow`'s `application/logic/` and `domain/`, and `kernel/`; it uses no outside library, does no I/O and reads no clock.
- The test lives in `tests/modules/workflow/application/logic/test_read_phase.py` (unit tier): no port, no fake, no I/O, no outside library (no `pydantic` import in the test; `ExploreResult` stands in for a result record).
- No existing file changes: no existing test, nothing under `unlit/modules/workflow/adapters/bundles/`, `tests/scenario/` or `unlit/bootstrap/`.
- Never loosen the profile, a guard, a gate or an existing test.
- Line length is 140 (`ruff.toml`).
- Commit subject: `workflow: a phase table is read into a phase`.

## Review Focus

The spec's tables cover each key's own faults; these five inputs it implies but does not list are the most likely to bite, and each has a test in Task 1 (Step 1, the last five tests of the file):

1. **What only the whole workflow can judge** (contract point 9): `best_effort` beside `on_fail`, a `skip_to` naming no phase, an `on_fail.phase` naming the phase itself, an unknown role or input, a name such as `checks_done` that merely starts like an owned name. Expected: read with no problem, the values kept as given. Test: `test_what_only_the_whole_workflow_can_judge_is_accepted`.
2. **The limits themselves** (a 40-character name, `timeout_minutes = 1440`, `max_attempts = 5`, `max_loops = 5`, an empty `inputs` list): an off-by-one in a range would refuse them. Expected: accepted. Test: `test_the_limits_themselves_are_accepted`.
3. **A table written as data, not parsed from TOML** (07.1.3 and 07.1.6 pass tables written in code; a read-only `MappingProxyType` included, for the table and for `args`). Expected: read as a table; `Step.args` is still a new plain `dict`. Test: `test_a_read_only_mapping_reads_as_a_table`.
4. **A key that is not a string** (a table written as data may hold `{1: "x"}`). Expected: one problem `1: is not a key of a step`, no exception. Test: `test_a_key_that_is_not_a_string_is_a_problem`.
5. **An `args` value of an unhashable type** (`status = ["done"]`): the allowed-value check must compare type first, never hash. Expected: `args.status: must be one of "in_progress", "done"`. Test: the `args value a list` row of `test_read_phase_refuses`.

---

## File Structure

| File | Responsibility |
|---|---|
| Create `unlit/modules/workflow/application/logic/read_phase.py` | `read_phase` and its private readers; the key lists, limits, retry outcomes and messages, each written once |
| Create `tests/modules/workflow/application/logic/test_read_phase.py` | the unit tests of section 6 of the spec, plus the five Review Focus tests |

Nothing else changes. No code calls `read_phase` yet (card 07.1.3 does).

## Landed names this task uses (read them, do not change them)

- `unlit/modules/workflow/domain/declaration.py`: `UNDECLARABLE_PHASE_NAMES: frozenset[str]`, `DeclarationProblem(key: str, message: str)`, `StepEntry(run, args: Mapping[str, tuple[object, ...]] = {})`, `Registry(steps, gates, predicates, results)` (all four are `Mapping[str, ...]`).
- `unlit/modules/workflow/domain/phases.py`: `Step(name, run, args={}, gates=(), best_effort=False, when=None, skip_to=None, on_fail=None)`, `AgentPhase(name, role, inputs, result, gates=(), retry=None, writes=None, timeout=DEFAULT_AGENT_TIMEOUT, on_fail=None)`, `Goto(phase, max_loops=1)`, `Retry(max_attempts, on)`, `DEFAULT_AGENT_TIMEOUT`.
- `unlit/modules/workflow/domain/dispatch.py:37`: `VerdictStatus = Literal["ok", "schema_invalid", "gate_failed", "harness_error"]`.
- `unlit/modules/workflow/domain/errors.py`: `EngineError`.
- `unlit/modules/workflow/application/logic/agent_timeout.py`: `agent_timeout(minutes: int) -> timedelta` (raises `minutes` to a floor of 35 minutes).
- `unlit/modules/workflow/application/logic/writes_path.py`: `expand_writes(template, stem, *, phase, input_name) -> str`, raising `EngineError` on a placeholder other than `{stem}`, an absolute result or a `..`.
- `unlit/modules/workflow/domain/results.py`: `ExploreResult` (the test's stand-in result record).

---

### Task 1: a phase table is read into a phase

**Files:**
- Create: `unlit/modules/workflow/application/logic/read_phase.py`
- Test: `tests/modules/workflow/application/logic/test_read_phase.py`

**Interfaces:**
- Consumes: `Registry`, `StepEntry`, `DeclarationProblem`, `UNDECLARABLE_PHASE_NAMES` (`workflow/domain/declaration.py`); `Step`, `AgentPhase`, `Goto`, `Retry`, `DEFAULT_AGENT_TIMEOUT` (`workflow/domain/phases.py`); `VerdictStatus` (`workflow/domain/dispatch.py`); `EngineError` (`workflow/domain/errors.py`); `agent_timeout` (`workflow/application/logic/agent_timeout.py`); `expand_writes` (`workflow/application/logic/writes_path.py`).
- Produces (07.1.3, 07.1.4, 07.1.6 and 07.1.9 rely on it):
  `read_phase(table: object, registry: Registry, *, key: str, bundled: bool = False) -> tuple[Step | AgentPhase | None, tuple[DeclarationProblem, ...]]`
  in `unlit.modules.workflow.application.logic.read_phase`. Pure, never raises, never calls a registered callable; the phase is `None` exactly when the problem tuple is non-empty. The private tuples `_STEP_KEYS` and `_AGENT_KEYS` are where 07.1.9 adds keys.

How the code meets the contract (read before writing it):

- Every reader appends `(path, message)` to one shared list `found`; `read_phase` turns each pair into `DeclarationProblem(_join(key, path), message)` at the end. `_join` gives `key.path`, or whichever is non-empty, so a whole-table problem (path `""`) gets `key` itself.
- `_read` judges, in order: not a `Mapping` → stop; `name`; exactly one of `step`/`role` → stop; the kind's own keys (through `_read_step` or `_read_agent`, each in contract point 7's order); then every key not in the kind's list (plus `after`, `before`, and `fixed` when `bundled`), in the table's order. It returns `None` whenever `found` is non-empty.
- Type is always checked before a lookup (`_lookup` checks `_is_text` first), so a list or table as `step`, `when`, `result` or a gate never reaches `in` on a dict, and a `retry.on` entry is checked with `isinstance(entry, str)` before `in`.
- `_is_count` refuses a `bool` before the range check; an `args` value matches only `type(value) is type(allowed) and value == allowed`.
- The retry outcomes come from `get_args(VerdictStatus)` minus `"ok"`, so their order is `VerdictStatus`'s.
- `writes` is checked with `expand_writes(writes, "stem", phase="", input_name="writes")` inside `try/except EngineError`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_read_phase.py` with exactly this content:

```python
from datetime import date
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.read_phase import read_phase
from unlit.modules.workflow.domain.declaration import Registry, StepEntry
from unlit.modules.workflow.domain.phases import DEFAULT_AGENT_TIMEOUT, AgentPhase, Goto, Retry, Step
from unlit.modules.workflow.domain.results import ExploreResult


def find(*args, **kwargs):
    return None


def mark(*args, **kwargs):
    return None


def plain(*args, **kwargs):
    return None


def found(*args, **kwargs):
    return True


def gate(*args, **kwargs):
    return None


def other_gate(*args, **kwargs):
    return None


REGISTRY = Registry(
    steps={
        "find": StepEntry(find, {"status": ("in_progress", "done")}),
        "mark": StepEntry(mark, {"fast_forward": (True, False)}),
        "plain": StepEntry(plain),
    },
    gates={"gate": gate, "other_gate": other_gate},
    predicates={"found": found},
    results={"explore": ExploreResult},
)

STEP = {"name": "plan_check", "step": "find"}
AGENT = {"name": "explore", "role": "explorer", "inputs": ["card"]}

NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
ONE_KIND = "must have exactly one of `step` and `role`"
TOGETHER = "`when` and `skip_to` must be given together"
TEXT = "must be a non-empty string"
TEXTS = "must be a list of non-empty strings"
FEW = "must be an integer from 1 to 5"
MINUTES = "must be an integer from 1 to 1440"
OUTCOMES = "schema_invalid, gate_failed, harness_error"
WRITES = "must be a relative path with no .. and no placeholder but {stem}"
NO_GATE = "names no gate; the gates are: gate, other_gate"


def pairs(problems):
    return tuple((problem.key, problem.message) for problem in problems)


def test_a_step_table_becomes_the_step():
    phase, problems = read_phase(
        {"name": "plan_check", "step": "find", "when": "found", "skip_to": "docs_commit", "gates": ["gate"],
         "best_effort": True, "args": {"status": "done"}}, REGISTRY, key="")
    assert problems == ()
    assert phase == Step("plan_check", find, args={"status": "done"}, gates=(gate,), best_effort=True,
                         when=found, skip_to="docs_commit")


def test_an_agent_table_becomes_the_agent_phase():
    phase, problems = read_phase(
        {"name": "explore", "role": "explorer", "inputs": ["card", "verification"], "result": "explore",
         "gates": ["other_gate", "gate"], "retry": {"max_attempts": 2, "on": ["gate_failed", "schema_invalid"]},
         "writes": "docs/{stem}.md", "timeout_minutes": 50, "on_fail": {"phase": "spec"}}, REGISTRY, key="")
    assert problems == ()
    assert phase == AgentPhase("explore", role="explorer", inputs=("card", "verification"), result=ExploreResult,
                               gates=(other_gate, gate), retry=Retry(2, ("gate_failed", "schema_invalid")),
                               writes="docs/{stem}.md", timeout=agent_timeout(50), on_fail=Goto("spec", 1))


@pytest.mark.parametrize("table, expected", [
    pytest.param(["name"], (("", "must be a table"),), id="a list is not a table"),
    pytest.param("name = 'x'", (("", "must be a table"),), id="a string is not a table"),
    pytest.param(None, (("", "must be a table"),), id="none is not a table"),
    pytest.param({"step": "find"}, (("name", "is required"),), id="name absent"),
    pytest.param({**STEP, "name": "Plan"}, (("name", NAME_FORM),), id="name with a capital"),
    pytest.param({**STEP, "name": "a\n"}, (("name", NAME_FORM),), id="name with a trailing newline"),
    pytest.param({**STEP, "name": "a" * 41}, (("name", NAME_FORM),), id="name of 41 characters"),
    pytest.param({**STEP, "name": "1a"}, (("name", NAME_FORM),), id="name starting with a digit"),
    pytest.param({**STEP, "name": 7}, (("name", NAME_FORM),), id="name not a string"),
    pytest.param({**STEP, "name": "checks"}, (("name", "'checks' is a name the engine's binding owns"),),
                 id="name the binding owns"),
    pytest.param({"name": "x"}, (("", ONE_KIND),), id="neither step nor role"),
    pytest.param({"name": "x", "step": "find", "role": "r"}, (("", ONE_KIND),), id="both step and role"),
    pytest.param({"name": "X", "step": "find", "role": "r", "inputs": [], "gates": ["nope"]},
                 (("name", NAME_FORM), ("", ONE_KIND)), id="both step and role with a bad name"),
    pytest.param({**STEP, "inputs": ["card"]}, (("inputs", "is not a key of a step"),),
                 id="a key of an agent phase on a step"),
    pytest.param({**AGENT, "best_effort": True}, (("best_effort", "is not a key of an agent phase"),),
                 id="a key of a step on an agent phase"),
    pytest.param({**STEP, "colour": "red"}, (("colour", "is not a key of a step"),), id="a key of neither kind"),
    pytest.param({**STEP, "step": "nope"}, (("step", "names no step; the steps are: find, mark, plain"),),
                 id="step unknown"),
    pytest.param({**STEP, "step": ""}, (("step", TEXT),), id="step empty"),
    pytest.param({**STEP, "step": ["find"]}, (("step", TEXT),), id="step a list"),
    pytest.param({**STEP, "args": "done"}, (("args", "must be a table"),), id="args not a table"),
    pytest.param({**STEP, "args": {"speed": 1}},
                 (("args.speed", "is not an argument a declaration may set for this step (it may set: status)"),),
                 id="args key not declarable"),
    pytest.param({**STEP, "step": "plain", "args": {"status": "done"}},
                 (("args.status", "is not an argument a declaration may set for this step (it may set: nothing)"),),
                 id="args key on a step that declares no argument"),
    pytest.param({**STEP, "args": {"status": "open"}}, (("args.status", 'must be one of "in_progress", "done"'),),
                 id="args value not listed"),
    pytest.param({**STEP, "step": "mark", "args": {"fast_forward": 1}},
                 (("args.fast_forward", "must be one of true, false"),), id="args 1 is not true"),
    pytest.param({**STEP, "step": "mark", "args": {"fast_forward": 0}},
                 (("args.fast_forward", "must be one of true, false"),), id="args 0 is not false"),
    pytest.param({**STEP, "args": {"status": ["done"]}}, (("args.status", 'must be one of "in_progress", "done"'),),
                 id="args value a list"),
    pytest.param({**STEP, "step": "nope", "args": {"speed": 1}},
                 (("step", "names no step; the steps are: find, mark, plain"),),
                 id="args keys are not judged when step is at fault"),
    pytest.param({**STEP, "step": "nope", "args": "done"},
                 (("step", "names no step; the steps are: find, mark, plain"), ("args", "must be a table")),
                 id="args not a table is judged when step is at fault"),
    pytest.param({**STEP, "best_effort": 1}, (("best_effort", "must be a boolean"),), id="best_effort 1"),
    pytest.param({**STEP, "when": "found"}, (("when", TOGETHER),), id="when alone"),
    pytest.param({**STEP, "skip_to": "docs_commit"}, (("when", TOGETHER),), id="skip_to alone"),
    pytest.param({**STEP, "when": "nope", "skip_to": "docs_commit"},
                 (("when", "names no predicate; the predicates are: found"),), id="when unknown"),
    pytest.param({**STEP, "when": "nope"},
                 (("when", TOGETHER), ("when", "names no predicate; the predicates are: found")),
                 id="when alone and unknown"),
    pytest.param({**STEP, "when": "found", "skip_to": ""}, (("skip_to", TEXT),), id="skip_to empty"),
    pytest.param({**AGENT, "role": ""}, (("role", TEXT),), id="role empty"),
    pytest.param({"name": "explore", "role": "explorer"}, (("inputs", "is required"),), id="inputs absent"),
    pytest.param({**AGENT, "inputs": "card"}, (("inputs", TEXTS),), id="inputs a string"),
    pytest.param({**AGENT, "inputs": ["card", ""]}, (("inputs[1]", TEXT),), id="inputs entry empty"),
    pytest.param({**AGENT, "result": "nope"}, (("result", "names no result; the results are: explore"),),
                 id="result unknown"),
    pytest.param({**AGENT, "result": ""}, (("result", TEXT),), id="result empty"),
    pytest.param({**AGENT, "retry": 2}, (("retry", "must be a table"),), id="retry not a table"),
    pytest.param({**AGENT, "retry": {"on": ["gate_failed"]}}, (("retry.max_attempts", "is required"),),
                 id="retry max_attempts absent"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2}}, (("retry.on", "is required"),), id="retry on absent"),
    pytest.param({**AGENT, "retry": {"max_attempts": 0, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts 0"),
    pytest.param({**AGENT, "retry": {"max_attempts": 6, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts 6"),
    pytest.param({**AGENT, "retry": {"max_attempts": True, "on": ["gate_failed"]}}, (("retry.max_attempts", FEW),),
                 id="retry max_attempts true"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": []}},
                 (("retry.on", f"must be a non-empty list of {OUTCOMES}"),), id="retry on empty"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": "gate_failed"}},
                 (("retry.on", f"must be a non-empty list of {OUTCOMES}"),), id="retry on a string"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": ["gate_failed", "ok"]}},
                 (("retry.on[1]", f"must be one of {OUTCOMES}"),), id="retry on entry ok"),
    pytest.param({**AGENT, "retry": {"max_attempts": 2, "on": ["gate_failed"], "delay": 3}},
                 (("retry.delay", "is not a key of retry"),), id="retry unknown key"),
    pytest.param({**AGENT, "retry": {"delay": 3, "on": [], "max_attempts": 9}},
                 (("retry.max_attempts", FEW), ("retry.on", f"must be a non-empty list of {OUTCOMES}"),
                  ("retry.delay", "is not a key of retry")), id="retry keys in order then its unknown keys"),
    pytest.param({**AGENT, "writes": ""}, (("writes", TEXT),), id="writes empty"),
    pytest.param({**AGENT, "writes": "/abs"}, (("writes", WRITES),), id="writes absolute"),
    pytest.param({**AGENT, "writes": "../x"}, (("writes", WRITES),), id="writes climbs out"),
    pytest.param({**AGENT, "writes": "{card}.md"}, (("writes", WRITES),), id="writes another placeholder"),
    pytest.param({**AGENT, "timeout_minutes": 0}, (("timeout_minutes", MINUTES),), id="timeout_minutes 0"),
    pytest.param({**AGENT, "timeout_minutes": 1441}, (("timeout_minutes", MINUTES),), id="timeout_minutes 1441"),
    pytest.param({**AGENT, "timeout_minutes": True}, (("timeout_minutes", MINUTES),), id="timeout_minutes true"),
    pytest.param({**AGENT, "gates": "gate"}, (("gates", TEXTS),), id="gates a string"),
    pytest.param({**AGENT, "gates": ["gate", "nope"]}, (("gates[1]", NO_GATE),), id="gates entry unknown"),
    pytest.param({**STEP, "gates": [["gate"]]}, (("gates[0]", TEXT),), id="gates entry a list"),
    pytest.param({**STEP, "gates": [""]}, (("gates[0]", TEXT),), id="gates entry empty"),
    pytest.param({**STEP, "on_fail": "spec"}, (("on_fail", "must be a table"),), id="on_fail not a table"),
    pytest.param({**STEP, "on_fail": {"max_loops": 2}}, (("on_fail.phase", "is required"),), id="on_fail phase absent"),
    pytest.param({**AGENT, "on_fail": {"phase": ""}}, (("on_fail.phase", TEXT),), id="on_fail phase empty"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": 0}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops 0"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": 6}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops 6"),
    pytest.param({**STEP, "on_fail": {"phase": "spec", "max_loops": True}}, (("on_fail.max_loops", FEW),),
                 id="on_fail max_loops true"),
    pytest.param({**AGENT, "on_fail": {"phase": "spec", "tries": 2}}, (("on_fail.tries", "is not a key of on_fail"),),
                 id="on_fail unknown key"),
])
def test_read_phase_refuses(table, expected):
    phase, problems = read_phase(table, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, expected)


def test_every_problem_of_a_table_is_named():
    phase, problems = read_phase(
        {"colour": "red", "gates": ["nope"], "name": "X", "role": "explorer", "inputs": ["card"],
         "timeout_minutes": 0}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (
        ("name", NAME_FORM),
        ("timeout_minutes", MINUTES),
        ("gates[0]", NO_GATE),
        ("colour", "is not a key of an agent phase"),
    ))


@pytest.mark.parametrize("value", [
    pytest.param(date(2026, 12, 8), id="a date"),
    pytest.param(1.5, id="a float"),
    pytest.param({"a": 1}, id="a nested table"),
])
@pytest.mark.parametrize("key, message", [
    pytest.param("role", TEXT, id="role"),
    pytest.param("timeout_minutes", MINUTES, id="timeout_minutes"),
    pytest.param("gates", TEXTS, id="gates"),
])
def test_a_value_of_another_type_is_a_problem(key, message, value):
    phase, problems = read_phase({**AGENT, key: value}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((key, message),))


@pytest.mark.parametrize("value", [
    pytest.param(["find"], id="a list"),
    pytest.param({"find": 1}, id="a table"),
])
@pytest.mark.parametrize("table, path, message", [
    pytest.param(lambda v: {**STEP, "step": v}, "step", TEXT, id="step"),
    pytest.param(lambda v: {**STEP, "when": v, "skip_to": "docs_commit"}, "when", TEXT, id="when"),
    pytest.param(lambda v: {**AGENT, "result": v}, "result", TEXT, id="result"),
    pytest.param(lambda v: {**AGENT, "gates": [v]}, "gates[0]", TEXT, id="a gate entry"),
    pytest.param(lambda v: {**AGENT, "retry": {"max_attempts": 2, "on": [v]}}, "retry.on[0]",
                 f"must be one of {OUTCOMES}", id="a retry.on entry"),
])
def test_an_unhashable_value_is_a_problem(table, path, message, value):
    phase, problems = read_phase(table(value), REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, ((path, message),))


def test_an_agent_phase_without_a_time_limit_has_the_default():
    unlimited, _ = read_phase(AGENT, REGISTRY, key="")
    one_minute, _ = read_phase({**AGENT, "timeout_minutes": 1}, REGISTRY, key="")
    assert (unlimited.timeout, one_minute.timeout) == (DEFAULT_AGENT_TIMEOUT, agent_timeout(1))


def test_an_absent_key_takes_the_phase_default():
    assert read_phase(STEP, REGISTRY, key="") == (Step("plan_check", find), ())
    assert read_phase(AGENT, REGISTRY, key="") == (AgentPhase("explore", "explorer", ("card",), None), ())


@pytest.mark.parametrize("table, kind", [
    pytest.param(STEP, "a step", id="a step"),
    pytest.param(AGENT, "an agent phase", id="an agent phase"),
])
def test_fixed_is_a_key_only_of_a_bundled_table(table, kind):
    plain_phase, _ = read_phase(table, REGISTRY, key="")
    assert pairs(read_phase({**table, "fixed": True}, REGISTRY, key="")[1]) == (("fixed", f"is not a key of {kind}"),)
    assert read_phase({**table, "fixed": True}, REGISTRY, key="", bundled=True) == (plain_phase, ())
    assert read_phase({**table, "fixed": "x"}, REGISTRY, key="", bundled=True) == (plain_phase, ())


@pytest.mark.parametrize("bundled", [False, True])
@pytest.mark.parametrize("value", ["explore", 3, ["explore"], {"phase": "explore"}])
@pytest.mark.parametrize("table", [STEP, AGENT])
def test_after_and_before_are_not_judged(table, value, bundled):
    plain_phase, _ = read_phase(table, REGISTRY, key="")
    assert read_phase({**table, "after": value, "before": value}, REGISTRY, key="", bundled=bundled) == (plain_phase, ())


@pytest.mark.parametrize("table, expected", [
    pytest.param({**STEP, "step": "nope"}, "add[2].step", id="a key of the table"),
    pytest.param({**AGENT, "gates": ["nope"]}, "add[2].gates[0]", id="a list entry"),
    pytest.param({**AGENT, "retry": {"max_attempts": 1, "on": ["gate_failed", "ok"]}}, "add[2].retry.on[1]",
                 id="an entry of an inner table"),
    pytest.param("x", "add[2]", id="not a table"),
    pytest.param({"name": "x"}, "add[2]", id="not exactly one kind"),
])
def test_the_key_prefixes_every_problem(table, expected):
    _, problems = read_phase(table, REGISTRY, key="add[2]")
    assert tuple(problem.key for problem in problems) == (expected,)


def refuse(*args, **kwargs):
    raise AssertionError("a registered callable was called")


class Refused:
    def __init__(self, *args, **kwargs):
        raise AssertionError("a registered result was built")


def test_no_registered_code_is_called():
    refusing = Registry(steps={"find": StepEntry(refuse, {"status": ("done",)})}, gates={"gate": refuse},
                        predicates={"found": refuse}, results={"explore": Refused})
    step, step_problems = read_phase(
        {**STEP, "args": {"status": "done"}, "gates": ["gate"], "when": "found", "skip_to": "docs_commit"},
        refusing, key="")
    agent, agent_problems = read_phase({**AGENT, "result": "explore", "gates": ["gate"]}, refusing, key="")
    assert (step_problems, agent_problems) == ((), ())
    assert (step.run, step.when, step.gates, agent.result, agent.gates) == (refuse, refuse, (refuse,), Refused, (refuse,))


def test_a_step_may_loop_back():
    looped, _ = read_phase({**STEP, "on_fail": {"phase": "spec", "max_loops": 3}}, REGISTRY, key="")
    once, _ = read_phase({**STEP, "on_fail": {"phase": "spec"}}, REGISTRY, key="")
    assert (looped, once) == (Step("plan_check", find, on_fail=Goto("spec", 3)),
                              Step("plan_check", find, on_fail=Goto("spec", 1)))


def test_what_only_the_whole_workflow_can_judge_is_accepted():
    step, step_problems = read_phase(
        {**STEP, "best_effort": True, "on_fail": {"phase": "plan_check"}, "when": "found", "skip_to": "nowhere"},
        REGISTRY, key="")
    agent, agent_problems = read_phase(
        {"name": "checks_done", "role": "no_such_role", "inputs": ["no_such_input"], "on_fail": {"phase": "later"}},
        REGISTRY, key="")
    assert (step_problems, agent_problems) == ((), ())
    assert (step.skip_to, step.on_fail, agent.role, agent.inputs) == (
        "nowhere", Goto("plan_check", 1), "no_such_role", ("no_such_input",))


def test_the_limits_themselves_are_accepted():
    phase, problems = read_phase(
        {"name": "a" + "b" * 39, "role": "explorer", "inputs": [], "timeout_minutes": 1440,
         "retry": {"max_attempts": 5, "on": ["harness_error"]}, "on_fail": {"phase": "spec", "max_loops": 5}},
        REGISTRY, key="")
    assert problems == ()
    assert (phase.name, phase.inputs, phase.timeout, phase.retry, phase.on_fail) == (
        "a" + "b" * 39, (), agent_timeout(1440), Retry(5, ("harness_error",)), Goto("spec", 5))


def test_a_read_only_mapping_reads_as_a_table():
    phase, problems = read_phase(MappingProxyType({**STEP, "args": MappingProxyType({"status": "done"})}), REGISTRY,
                                 key="")
    assert (phase, problems) == (Step("plan_check", find, args={"status": "done"}), ())
    assert type(phase.args) is dict


def test_a_key_that_is_not_a_string_is_a_problem():
    phase, problems = read_phase({**STEP, 1: "x"}, REGISTRY, key="")
    assert (phase, pairs(problems)) == (None, (("1", "is not a key of a step"),))
```

Notes for the engineer:
- `test_read_phase_refuses` asserts `(phase, pairs(problems)) == (None, expected)`: the exact tuple of `(key, message)` pairs, in order, and that the phase is `None`.
- The row `both step and role with a bad name` also has an unknown gate: with no kind, no other key is judged, so only two problems come back.
- `test_after_and_before_are_not_judged` runs 16 cases (two kinds, four values, both modes).

- [ ] **Step 2: Run the tests and see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/logic/test_read_phase.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.read_phase'`.

- [ ] **Step 3: Write `read_phase`**

Create `unlit/modules/workflow/application/logic/read_phase.py` with exactly this content:

```python
"""Reading one phase table of a workflow declaration into the `Step` or `AgentPhase` it describes, or into every problem
the table has."""

import json
import re
from collections.abc import Mapping
from datetime import timedelta
from typing import Any, get_args

from unlit.modules.workflow.application.logic.agent_timeout import agent_timeout
from unlit.modules.workflow.application.logic.writes_path import expand_writes
from unlit.modules.workflow.domain.declaration import UNDECLARABLE_PHASE_NAMES, DeclarationProblem, Registry, StepEntry
from unlit.modules.workflow.domain.dispatch import VerdictStatus
from unlit.modules.workflow.domain.errors import EngineError
from unlit.modules.workflow.domain.phases import DEFAULT_AGENT_TIMEOUT, AgentPhase, Goto, Retry, Step

_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_STEP_KEYS = ("name", "step", "args", "best_effort", "when", "skip_to", "gates", "on_fail")
_AGENT_KEYS = ("name", "role", "inputs", "result", "retry", "writes", "timeout_minutes", "gates", "on_fail")
_OWNED_ELSEWHERE = ("after", "before")
_BUNDLED_ONLY = ("fixed",)
_RETRY_KEYS = ("max_attempts", "on")
_ON_FAIL_KEYS = ("phase", "max_loops")
_RETRY_OUTCOMES = tuple(status for status in get_args(VerdictStatus) if status != "ok")
_ATTEMPTS_OR_LOOPS = range(1, 6)
_MINUTES = range(1, 1441)

_TABLE = "must be a table"
_TEXT = "must be a non-empty string"
_TEXTS = "must be a list of non-empty strings"
_REQUIRED = "is required"
_NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_ONE_KIND = "must have exactly one of `step` and `role`"
_TOGETHER = "`when` and `skip_to` must be given together"
_WRITES = "must be a relative path with no .. and no placeholder but {stem}"
_OUTCOMES = ", ".join(_RETRY_OUTCOMES)

type _Found = list[tuple[str, str]]


def read_phase(
    table: object,
    registry: Registry,
    *,
    key: str,
    bundled: bool = False,
) -> tuple[Step | AgentPhase | None, tuple[DeclarationProblem, ...]]:
    """The `Step` or `AgentPhase` that `table` describes, or `None` with every problem the table has.

    The phase is `None` exactly when the problem tuple is not empty. It never raises, whatever `table` holds; it only
    looks names up in `registry` and never calls what they stand for; it reads no file, clock or environment.

    A table with `step` is a step, one with `role` an agent phase; neither or both is one problem. Every problem's key is
    `key` joined by `.` to the path inside the table (`add[0].gates[1]`), the path alone when `key` is empty, and `key`
    itself for a problem about the table as a whole. A boolean is never an integer, and an `args` value matches an
    allowed value only with its exact type. The problems come key by key in the order `name`, `step`, `args`,
    `best_effort`, `when`, `skip_to`, `role`, `inputs`, `result`, `retry`, `writes`, `timeout_minutes`, `gates`,
    `on_fail` (a kind judges only its own keys), then one per key the kind does not have, in the table's order. A
    problem about a name the registry lacks lists the names it holds, sorted.

    `after` and `before` are skipped, not judged; with `bundled`, `fixed` is too, and without it `fixed` is a key the
    kind does not have. What only the whole workflow can judge (where `skip_to` and `on_fail.phase` point, the role,
    the inputs, a duplicate name, `best_effort` beside `on_fail`) is accepted.
    """
    found: _Found = []
    phase = _read(table, registry, bundled, found)
    return phase, tuple(DeclarationProblem(_join(key, path), message) for path, message in found)


def _join(key: str, path: str) -> str:
    """`key` and `path` joined by `.`, or whichever of them is not empty."""
    return f"{key}.{path}" if key and path else key or path


def _read(table: object, registry: Registry, bundled: bool, found: _Found) -> Step | AgentPhase | None:
    """The phase of `table`, its problems added to `found`."""
    if not isinstance(table, Mapping):
        found.append(("", _TABLE))
        return None
    name = _read_name(table, found)
    if ("step" in table) == ("role" in table):
        found.append(("", _ONE_KIND))
        return None
    skipped = _OWNED_ELSEWHERE + (_BUNDLED_ONLY if bundled else ())
    if "step" in table:
        phase: Step | AgentPhase | None = _read_step(table, name, registry, found)
        _refuse_unknown(table, _STEP_KEYS + skipped, "", "is not a key of a step", found)
    else:
        phase = _read_agent(table, name, registry, found)
        _refuse_unknown(table, _AGENT_KEYS + skipped, "", "is not a key of an agent phase", found)
    return None if found else phase


def _is_text(value: object) -> bool:
    """Whether `value` is a `str` of at least one character."""
    return isinstance(value, str) and value != ""


def _is_count(value: object, allowed: range) -> bool:
    """Whether `value` is an `int`, not a `bool`, inside `allowed`."""
    return isinstance(value, int) and not isinstance(value, bool) and value in allowed


def _count_message(allowed: range) -> str:
    """The problem of a value outside `allowed`."""
    return f"must be an integer from {allowed.start} to {allowed.stop - 1}"


def _refuse_unknown(table: Mapping[Any, Any], known: tuple[str, ...], prefix: str, message: str, found: _Found) -> None:
    """One problem per key of `table` not in `known`, in the table's order, its path under `prefix`."""
    found.extend((_join(prefix, str(k)), message) for k in table if k not in known)


def _lookup(value: object, names: Mapping[str, Any], path: str, noun: str, found: _Found) -> Any:
    """What `value` names in `names`, or `None` with its problem added to `found`; the type is checked first."""
    if not _is_text(value):
        found.append((path, _TEXT))
        return None
    if value not in names:
        found.append((path, f"names no {noun}; the {noun}s are: {', '.join(sorted(names))}"))
        return None
    return names[value]


def _read_name(table: Mapping[Any, Any], found: _Found) -> str:
    """The table's `name`, or `""` with its problem added to `found`."""
    if "name" not in table:
        found.append(("name", _REQUIRED))
        return ""
    name = table["name"]
    if not isinstance(name, str) or _NAME.fullmatch(name) is None:
        found.append(("name", _NAME_FORM))
        return ""
    if name in UNDECLARABLE_PHASE_NAMES:
        found.append(("name", f"{name!r} is a name the engine's binding owns"))
    return name


def _read_step(table: Mapping[Any, Any], name: str, registry: Registry, found: _Found) -> Step | None:
    """The step `table` describes, or `None` when `found` holds a problem."""
    entry: StepEntry | None = _lookup(table["step"], registry.steps, "step", "step", found)
    args = _read_args(table, entry, found)
    best_effort = table.get("best_effort", False)
    if not isinstance(best_effort, bool):
        found.append(("best_effort", "must be a boolean"))
    when, skip_to = _read_when(table, registry, found)
    gates = _read_names(table, "gates", registry.gates, "gate", found)
    on_fail = _read_on_fail(table, found)
    if found or entry is None:
        return None
    return Step(name, entry.run, args=args, gates=gates, best_effort=best_effort, when=when, skip_to=skip_to,
                on_fail=on_fail)


def _read_args(table: Mapping[Any, Any], entry: StepEntry | None, found: _Found) -> dict[str, Any]:
    """The step's `args` as a new dict; its keys are judged only against a known step's entry."""
    if "args" not in table:
        return {}
    args = table["args"]
    if not isinstance(args, Mapping):
        found.append(("args", _TABLE))
        return {}
    if entry is None:
        return {}
    may_set = ", ".join(entry.args) or "nothing"
    read: dict[str, Any] = {}
    for k, value in args.items():
        path = _join("args", str(k))
        if k not in entry.args:
            found.append((path, f"is not an argument a declaration may set for this step (it may set: {may_set})"))
        elif not any(type(value) is type(allowed) and value == allowed for allowed in entry.args[k]):
            found.append((path, f"must be one of {', '.join(json.dumps(allowed) for allowed in entry.args[k])}"))
        else:
            read[k] = value
    return read


def _read_when(table: Mapping[Any, Any], registry: Registry, found: _Found) -> tuple[Any, str | None]:
    """The step's `when` predicate and `skip_to`, each `None` when absent or at fault."""
    has_when, has_skip_to = "when" in table, "skip_to" in table
    if has_when != has_skip_to:
        found.append(("when", _TOGETHER))
    when = _lookup(table["when"], registry.predicates, "when", "predicate", found) if has_when else None
    skip_to = table.get("skip_to")
    if has_skip_to and not _is_text(skip_to):
        found.append(("skip_to", _TEXT))
        skip_to = None
    return when, skip_to


def _read_names(table: Mapping[Any, Any], list_key: str, names: Mapping[str, Any], noun: str, found: _Found) -> tuple[Any, ...]:
    """What each entry of the list under `list_key` names in `names`, in the list's order; `()` when absent."""
    if list_key not in table:
        return ()
    entries = table[list_key]
    if not isinstance(entries, list):
        found.append((list_key, _TEXTS))
        return ()
    return tuple(_lookup(entry, names, f"{list_key}[{index}]", noun, found) for index, entry in enumerate(entries))


def _read_on_fail(table: Mapping[Any, Any], found: _Found) -> Goto | None:
    """The phase's `on_fail` as a `Goto`, or `None` when absent or at fault."""
    if "on_fail" not in table:
        return None
    on_fail = table["on_fail"]
    if not isinstance(on_fail, Mapping):
        found.append(("on_fail", _TABLE))
        return None
    before = len(found)
    if "phase" not in on_fail:
        found.append(("on_fail.phase", _REQUIRED))
    elif not _is_text(on_fail["phase"]):
        found.append(("on_fail.phase", _TEXT))
    max_loops = on_fail.get("max_loops", 1)
    if not _is_count(max_loops, _ATTEMPTS_OR_LOOPS):
        found.append(("on_fail.max_loops", _count_message(_ATTEMPTS_OR_LOOPS)))
    _refuse_unknown(on_fail, _ON_FAIL_KEYS, "on_fail", "is not a key of on_fail", found)
    if len(found) > before:
        return None
    return Goto(on_fail["phase"], max_loops)


def _read_agent(table: Mapping[Any, Any], name: str, registry: Registry, found: _Found) -> AgentPhase | None:
    """The agent phase `table` describes, or `None` when `found` holds a problem."""
    role = table["role"]
    if not _is_text(role):
        found.append(("role", _TEXT))
    inputs = _read_inputs(table, found)
    result = _lookup(table["result"], registry.results, "result", "result", found) if "result" in table else None
    retry = _read_retry(table, found)
    writes = _read_writes(table, found)
    timeout = _read_timeout(table, found)
    gates = _read_names(table, "gates", registry.gates, "gate", found)
    on_fail = _read_on_fail(table, found)
    if found:
        return None
    return AgentPhase(name, role, inputs, result, gates=gates, retry=retry, writes=writes, timeout=timeout,
                      on_fail=on_fail)


def _read_inputs(table: Mapping[Any, Any], found: _Found) -> tuple[str, ...]:
    """The agent phase's `inputs` as a tuple, possibly empty."""
    if "inputs" not in table:
        found.append(("inputs", _REQUIRED))
        return ()
    inputs = table["inputs"]
    if not isinstance(inputs, list):
        found.append(("inputs", _TEXTS))
        return ()
    found.extend((f"inputs[{index}]", _TEXT) for index, entry in enumerate(inputs) if not _is_text(entry))
    return tuple(inputs)


def _read_retry(table: Mapping[Any, Any], found: _Found) -> Retry | None:
    """The agent phase's `retry`, or `None` when absent or at fault."""
    if "retry" not in table:
        return None
    retry = table["retry"]
    if not isinstance(retry, Mapping):
        found.append(("retry", _TABLE))
        return None
    before = len(found)
    if "max_attempts" not in retry:
        found.append(("retry.max_attempts", _REQUIRED))
    elif not _is_count(retry["max_attempts"], _ATTEMPTS_OR_LOOPS):
        found.append(("retry.max_attempts", _count_message(_ATTEMPTS_OR_LOOPS)))
    if "on" not in retry:
        found.append(("retry.on", _REQUIRED))
    else:
        _judge_outcomes(retry["on"], found)
    _refuse_unknown(retry, _RETRY_KEYS, "retry", "is not a key of retry", found)
    if len(found) > before:
        return None
    return Retry(retry["max_attempts"], tuple(retry["on"]))


def _judge_outcomes(on: object, found: _Found) -> None:
    """The problems of `retry.on`: a non-empty list of the retry outcomes, each entry judged."""
    if not isinstance(on, list) or not on:
        found.append(("retry.on", f"must be a non-empty list of {_OUTCOMES}"))
        return
    found.extend((f"retry.on[{index}]", f"must be one of {_OUTCOMES}")
                 for index, entry in enumerate(on) if not (isinstance(entry, str) and entry in _RETRY_OUTCOMES))


def _read_writes(table: Mapping[Any, Any], found: _Found) -> str | None:
    """The agent phase's `writes` template, or `None` when absent or at fault."""
    if "writes" not in table:
        return None
    writes = table["writes"]
    if not isinstance(writes, str) or not writes:
        found.append(("writes", _TEXT))
        return None
    try:
        expand_writes(writes, "stem", phase="", input_name="writes")
    except EngineError:
        found.append(("writes", _WRITES))
        return None
    return writes


def _read_timeout(table: Mapping[Any, Any], found: _Found) -> timedelta:
    """The agent phase's timeout from `timeout_minutes`; `DEFAULT_AGENT_TIMEOUT` when absent or at fault."""
    if "timeout_minutes" not in table:
        return DEFAULT_AGENT_TIMEOUT
    minutes = table["timeout_minutes"]
    if not _is_count(minutes, _MINUTES):
        found.append(("timeout_minutes", _count_message(_MINUTES)))
        return DEFAULT_AGENT_TIMEOUT
    return agent_timeout(minutes)
```

- [ ] **Step 4: Run the tests and see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp && uv run pytest tests/modules/workflow/application/logic/test_read_phase.py -q`
Expected: `122 passed`.

If a row fails, compare its expected pairs with the spec's section 4 table, not with the code: the spec is the contract.

- [ ] **Step 5: Run the three gates; all pass**

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all three green (`xarch` prints `OK: no violations`). If `ruff check` reports `I001` (import order) in a file you touched, run `uv run ruff check --fix <that file>` and re-run. If `xarch check --strict` reports anything, follow its `fix:` line; never loosen the profile or a guard. `uv run xarch where unlit/modules/workflow/application/logic/read_phase.py` must say `application/logic/ in module 'workflow'` and name the test file as its unit test.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/read_phase.py \
        tests/modules/workflow/application/logic/test_read_phase.py
git commit -m "workflow: a phase table is read into a phase"
```

(The card branch's commit needs the `Plan-Hash` trailer the run engine expects; when the run's implement phase commits, it adds it. A hand commit copies the trailer from the docs commit of this branch: `git log -1 --format=%B <docs-commit>`.)

---

## Self-review against the spec

- **Section 1** (signature, place, purity): Task 1 Step 3; `xarch check --strict` (Step 5) holds the purity and imports.
- **Section 3**, point by point: 1 pure/never raises → `test_a_value_of_another_type_is_a_problem`, `test_an_unhashable_value_is_a_problem`, `test_no_registered_code_is_called`, `test_a_key_that_is_not_a_string_is_a_problem`; 2 phase or problems → every refusal row asserts `None`, the accepting tests assert `==` with the hand-written phase; 3 keys → `test_the_key_prefixes_every_problem`; 4 the kind, `name` first → rows `neither…`, `both…`, `both … with a bad name`; 5 skipped keys → `test_fixed_is_a_key_only_of_a_bundled_table`, `test_after_and_before_are_not_judged`; 6 boolean never an integer → rows `retry max_attempts true`, `timeout_minutes true`, `on_fail max_loops true`, `args 1 is not true`, `args 0 is not false`; 7 order → `test_every_problem_of_a_table_is_named`, rows `when alone and unknown`, `retry keys in order then its unknown keys`, `args not a table is judged when step is at fault`; 8 sorted names → rows `step unknown`, `gates entry unknown`, `when unknown`, `result unknown`; 9 cross-phase accepted → `test_what_only_the_whole_workflow_can_judge_is_accepted`.
- **Section 4**, every message and every **(chosen)** point has a row in `test_read_phase_refuses` (gate entry not a non-empty string, `on_fail.phase` absent, unknown `on_fail` key, `inputs` absent, `inputs[n]`, `retry.on` empty, `writes` empty, `args` keys skipped when `step` is at fault, unknown keys last).
- **Section 5**: private readers per kind and per compound key; key lists, `range(1, 6)`, `range(1, 1441)`, the name pattern and the retry outcomes written once; `json` and `re` used.
- **Section 6**: every test it names is in the file, with the stand-ins it names (`find`, `mark`, `plain`, `found`, `gate`, `other_gate`, `ExploreResult`).
- **Section 7**: Step 5 and Step 6. **Section 8**: nothing out of scope is touched.
- The code and tests in this plan were run before the plan was written: 122 passed, `ruff check` clean, `xarch check --strict` clean, full `pytest -q` green.
<!-- task-pipeline: validated -->
