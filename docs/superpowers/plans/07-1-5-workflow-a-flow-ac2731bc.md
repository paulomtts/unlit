# The spec (prepended)

> Verbatim copy of `docs/superpowers/specs/07-1-5-workflow-a-flow-ac2731bc.md`; the plan follows the line below.

# 07.1.5 workflow: a flow's document is read

**Card:** `ac2731bc` (story S1 `0a652892`). Sits after 07.1.10, before 07.1.6 (plan, "Dependencies", line 662).

**Parent spec** (the revised design, called **the spec** below):
`git show 2820681f:docs/superpowers/specs/2026-12-08-phase-07-revised-design.md`. **Parent plan**:
`git show 2820681f:docs/superpowers/plans/2026-12-08-phase-07-revised.md`, card 07.1.5 (plan lines 169-222).

## 1. Goal

A pure reader that turns one flow's document (what a repository wrote under `[workflow.<name>]`, as `profile` hands it
on, or as a run row stored it) into a `Flow`, or into every problem of its **form**. It needs no registry and judges
nothing that only the whole composition can judge (order, placement, whether a name of `steps` has a table, where
`after` and `on_fail` point). Nothing calls it in this card; card 07.1.6 does (plan line 187).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| A flow's keys: `steps` (1 to 20 names, each once), `remove` (built-in names, each once, default `[]`), `verify` (boolean, default `true`), `step` (a table of step tables) | spec §3.1, lines 81-86 |
| `steps` or `remove`, never both | spec §3.1, line 88 |
| The nine bookkeeping names are written nowhere: not in `steps`, not in `remove`, not as an own step's name | spec §3.1, lines 93-95; plan Review Focus 2, lines 62-64 |
| The step keys and what each kind (built-in, own agent, own command) accepts or refuses | spec §3.2, lines 98-108 |
| Built-in steps a table may name: the seven, and `fix` | spec §3.2, line 110 (whether `[check]` exists is not this card's to judge: no registry, no profile) |
| The engine's grammar (`result`, `gates`, `role`, `writes`, `retry`, `args`, `when`, `skip_to`, `best_effort`, `before`) is not a repository's vocabulary | spec §3.2, lines 117-118 |
| Limits: 20 steps, 8 commands a step, 2000 characters of `instructions`, 5 loops | spec §15 row 12, line 458 |
| `prompt` reaches the engine as `{path, text}` | spec §5 point 2, lines 171-172 |
| `FlowStep(name, table)`; `Flow(name, steps, remove, verify, tables)` in `domain/declaration.py`; `read_flow.py` reads the form of one flow's document | spec §9, lines 324-326 and 332 |
| `read_flow`'s form and every refusal are unit-tested in `tests/modules/workflow/application/logic/` | spec §13, line 419 |
| No declaration, no difference: no existing value, brief, digest or bundle file changes | spec §11, lines 374-378; plan Global Constraints, lines 48-51 |
| The exact messages | plan, card 07.1.5's table, lines 199-220 |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; no `#` comments; docstrings state the contract only; nothing in `bootstrap/`; nothing under `tests/scenario/` | plan Global Constraints, lines 40-55; `CLAUDE.md` |

**Where the code differs from the card.** None found. `DeclarationProblem(key, message)` and
`UNDECLARABLE_PHASE_NAMES` exist in `unlit/modules/workflow/domain/declaration.py` as the card names them. Note that
`worktree` is both a bookkeeping name and in `UNDECLARABLE_PHASE_NAMES`; the bookkeeping message wins (section 3.4).

## 3. Observable behavior

### 3.1 The records and constants (`unlit/modules/workflow/domain/declaration.py`)

Added to the module, each constant with a one-line docstring, each class with a contract docstring; the module
docstring gains "a flow as read":

| Name | Value / shape |
|---|---|
| `MAX_STEPS` | `20` |
| `MAX_COMMANDS` | `8` |
| `MAX_INSTRUCTIONS` | `2000` |
| `WORK_STEPS: tuple[str, ...]` | `("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")`, in this order: the seven built-in agent steps a flow is made of, and the only names `remove` takes |
| `BUILT_IN_STEPS: frozenset[str]` | the seven of `WORK_STEPS` and `"fix"`: the names whose step table changes a built-in step |
| `BOOKKEEPING: tuple[str, ...]` | `("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "check", "recheck", "verify", "mark_done")`, in this order |
| `FlowStep` | frozen dataclass `(name: str, table: Mapping[str, object])`: one step table of a flow, by its name. Declared for later cards; `read_flow` does not return it |
| `Flow` | frozen dataclass `(name: str \| None, steps: tuple[str, ...] \| None, remove: tuple[str, ...], verify: bool, tables: Mapping[str, Mapping[str, object]])` |

`UNDECLARABLE_PHASE_NAMES`, `DeclarationProblem`, `StepEntry`, `Registry`, `Bundled` do not change.
`tests/modules/workflow/domain/test_declaration.py` stays as it is.

### 3.2 `read_flow` (`unlit/modules/workflow/application/logic/read_flow.py`, new)

`read_flow(document: object) -> tuple[Flow | None, tuple[DeclarationProblem, ...]]`

- Pure: no file, clock, environment or registry. **Never raises**, whatever `document` holds (any type at any depth:
  `None`, a `datetime.date`, a list, a set, an unhashable value where a name is expected, a non-string key).
- The `Flow` is `None` exactly when the problem tuple is not empty.
- Every problem's `key` is a path inside the flow (`""`, `steps`, `steps[3]`, `step.build.run`); the caller prefixes
  `workflow.<name>`. A non-string key of a table appears in a path as `str(key)`.
- A `bool` is never an integer.

**A flow that reads** gives:

| Field | Value |
|---|---|
| `name` | the document's `name`, or `None` when it wrote none |
| `steps` | the `steps` list as a tuple, in order, or `None` when not written |
| `remove` | the `remove` list as a tuple, in order; `()` when not written |
| `verify` | the `verify` boolean; `True` when not written |
| `tables` | a new `dict` of each step table by name, in the document's order, each a new `dict` equal to the table as written (the `prompt` table included), copied one level deep: the values inside a step table are not copied; `{}` when `step` is not written |

`{}` and `{"name": "task"}` read into `Flow(name=None, steps=None, remove=(), verify=True, tables={})` and
`Flow(name="task", …)` with the same other fields: a flow with nothing written.

### 3.3 The flow's own keys

| Case | Key | Message |
|---|---|---|
| `document` is not a mapping | `""` | `must be a table` (the only problem) |
| a key other than `name`, `steps`, `remove`, `verify`, `step` | `<k>` | `is not a key of a flow; the keys are steps, remove, verify, step` |
| `name` not a string that is non-blank once stripped | `name` | `must be a non-empty string` |
| `steps` not a list, an empty list, or any entry not a string that is non-blank once stripped | `steps` | `must be a list of non-empty strings` (one problem; its entries are not judged) |
| `remove` not a list, or any entry not a string that is non-blank once stripped (an empty list is accepted) | `remove` | `must be a list of non-empty strings` (one problem; its entries are not judged) |
| both `steps` and `remove` written (whatever their values) | `steps` | `cannot be combined with remove: list the steps, or remove from the built-in ones` |
| a list of strings with more than `MAX_STEPS` entries | `steps` | `holds <n> steps; at most 20` |
| `verify` not a `bool` | `verify` | `must be true or false` |
| `step` not a mapping | `step` | `must be a table of tables` |

`name` is only type-checked: the flow-name rule of spec §3.1 line 90 is `profile`'s (card 07.2.4).

### 3.4 The names in `steps` and `remove`

Each entry of a well-typed `steps` or `remove` list gets at most one problem, the first that applies, in this order:

1. a `BOOKKEEPING` name: `steps[<n>]` / `'<name>' is placed by the engine and is not written`;
2. a name of `UNDECLARABLE_PHASE_NAMES`: `steps[<n>]` / `'<name>' is a name the engine's binding owns` (the wording
   `read_phase` already uses);
3. `remove` only, a name not in `WORK_STEPS`: `remove[<n>]` /
   `names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review`;
4. an entry equal to an earlier entry of the same list: `steps[<n>]` (`remove[<n>]`) / `is named twice`, on every
   later occurrence, never on the first.

`<n>` is the entry's zero-based index. A name of `steps` that is neither built-in nor a step table is **not** judged
here (card 07.1.6).

### 3.5 The step tables

For each entry of a well-typed `step`, in the document's order. A step is **built-in** when its name is in
`BUILT_IN_STEPS`; otherwise it is **own**. An own step with `run` and no `prompt` is a **command step**; with `prompt`
and no `run` an **own agent step**; with both or neither its kind is **undetermined**.

**The table as a whole**, at `step.<name>`; the first that applies, and then the table's keys are not judged:

| Case | Message |
|---|---|
| the name is a `BOOKKEEPING` name | `'<name>' is placed by the engine and is not written` |
| the name is in `UNDECLARABLE_PHASE_NAMES` | `'<name>' is a name the engine's binding owns` |
| an own step whose name is not a `str` matching `[a-z][a-z0-9_]{0,39}` | `must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter` |
| the table is not a mapping | `must be a table` |

Otherwise, still at `step.<name>`, before the key problems:

| Case | Message |
|---|---|
| an own step with neither `prompt` nor `run` | `is no built-in step: give it a prompt or run` |
| an own step, in a flow that did not write `steps`, with no `after` key | `needs after: say which step it follows` |

**Each key of the table**, in the table's order, at `step.<name>.<k>`; at most one problem per key, the first that
applies:

1. not one of `prompt`, `run`, `instructions`, `model`, `inputs`, `blocks`, `on_fail`, `max_loops`, `timeout_minutes`,
   `after`: `is not a key of a step` (the engine's grammar, `result`, `gates`, `role`… included);
2. a key the step's kind refuses: `is not a key of a built-in step` (`run`, `blocks`, `after`), `is not a key of an
   own agent step` (`instructions`), `is not a key of a command step` (`instructions`, `model`, `inputs`,
   `timeout_minutes`); an undetermined kind refuses nothing here;
3. `run` beside `prompt` on an own step: `step.<name>.run` / `cannot be combined with prompt`;
4. `instructions` beside `prompt` on a built-in step: `step.<name>.instructions` /
   `cannot be combined with prompt: put the rule in the prompt file`;
5. `after` of an own step in a flow that wrote `steps` (whatever its value): `is for a flow with no steps list: place
   the step in steps`;
6. a value of the wrong type or over its limit:

   | Key | Accepts | Message |
   |---|---|---|
   | `prompt` | a mapping with exactly the keys `path` and `text`, both strings non-blank once stripped | `must be a table with path and text` |
   | `run` | a list of 1 to `MAX_COMMANDS` strings, each non-blank once stripped | `must be a list of 1 to 8 non-empty strings` |
   | `instructions` | a string non-blank once stripped, at most `MAX_INSTRUCTIONS` characters | `must be a non-empty string of at most 2000 characters` |
   | `model` | a string non-blank once stripped | `must be a non-empty string` |
   | `inputs` | a list (possibly empty) of strings, each non-blank once stripped | `must be a list of non-empty strings` |
   | `blocks` | a `bool` | `must be true or false` |
   | `on_fail`, `after` | a string non-blank once stripped | `must be a step name` |
   | `max_loops` | an `int`, not a `bool`, from 1 to 5 | `must be an integer from 1 to 5` |
   | `timeout_minutes` | an `int`, not a `bool`, from 1 to 1440 | `must be an integer from 1 to 1440` |

7. `on_fail` or `after` naming a `BOOKKEEPING` name: `'<name>' is placed by the engine and is not written`; naming one
   of `UNDECLARABLE_PHASE_NAMES`: `'<name>' is a name the engine's binding owns`.

Where `on_fail` and `after` point otherwise, `max_loops` without `on_fail`, whether `inputs` names real inputs, and
whether a prompt file exists are not judged here.

### 3.6 Order

All problems come in the document's order: the flow's keys in the order the document holds them, each key's problems
where that key stands (the `steps`/`remove` conflict is the first problem at `steps`' place, before `steps`' own); at `steps`' place the order is the conflict, then the too-many problem, then the entries'
problems (a list that is too long still has its entries judged); a list's entries by index; the step tables in the document's order, each table's whole-table problems first and then its
keys in the table's order. No problem is reported twice.

## 4. Error paths

Every error is a returned `DeclarationProblem`; `read_flow` never raises and defines no exception. Untrusted input
(a stored run row, a hand-edited document) of any shape gives problems, never a traceback.

## 5. What must not change

Every existing file other than `declaration.py` (additions only), every existing test and its expectations, every
digest, every bundle file under `unlit/modules/workflow/adapters/bundles/`, `bootstrap/`, `tests/scenario/`. Nothing
imports `read_flow` outside its test.

## 6. Tests

All **unit** tier, in the new `tests/modules/workflow/application/logic/test_read_flow.py` (confirmed by
`uv run xarch where`): `read_flow` is a pure function in `application/logic/`, so it is proved by calling it, with no
port, fake or I/O (`AGENTS.md`; spec §13, line 419). The constants of 3.1 are proved through these tests and one pin.
Written before the code; each refusal fails first because `read_flow` does not exist.

| Test | Proves |
|---|---|
| `test_read_flow_refuses` (`pytest.param`, an `id` per row of the plan's table and of 3.3-3.5, each asserting `(flow, [(key, message), …]) == (None, expected)` exactly) | every message of section 3, including: a `datetime.date` in `steps` (`steps` / `must be a list of non-empty strings`); a string for `step` (`step` / `must be a table of tables`); twenty-one built-in-or-own names in `steps` (`holds 21 steps; at most 20`); nine commands in `run`; `remove = ["fix"]`; a list as a step table; an unhashable value (a list) as an entry of `steps` and as `on_fail`; a non-string key in the document; `instructions` of 2001 characters; `max_loops` `True`; `prompt` as a bare string; `run` and `prompt` together; the engine's grammar (`gates`) in a step table |
| `test_a_flow_with_nothing_written` (`{}` and `{"name": "task"}`) | the two `Flow`s of 3.2, no problem |
| `test_the_owners_flow_is_read` | spec §1's flow (`steps = ["explore", "implement", "security_review"]`, a `security_review` table with `prompt` as `{path, text}`, `blocks = true`, `on_fail = "implement"`) reads into the exact `Flow` |
| `test_the_three_first_flows_are_read` (`id` per flow of spec §3.3: `quick`, `review`'s instruction with `build` and `changelog` by `after`) | the exact `Flow` of each; none has a problem |
| `test_every_problem_is_named_in_the_documents_order` | one document with problems in `verify`, `steps` (and `remove`), `step.b`, `step.a`, written in that order and with keys out of alphabetical order inside a table, gives the problems in exactly that order |
| `test_a_bookkeeping_name_is_refused_everywhere` (each of the nine names, in `steps`, in `remove`, as a step table, as `after`, as `on_fail`) | the bookkeeping message at the right key every time (plan Review Focus 2); the `after` case is an own step of a flow with no `steps`, since elsewhere 3.5's rules 2 and 5 answer first |
| `test_a_name_the_binding_owns_is_refused` (`card` in `steps`, `feedback` as a step table, `worktree` gives the bookkeeping message) | the precedence of 3.4 |
| `test_each_kind_refuses_its_column` (`id` per refused cell of spec §3.2, except an own agent step's `run` and a command step's `prompt`: a table with both is of undetermined kind and gives `cannot be combined with prompt`) | `is not a key of a built-in step / an own agent step / a command step` |
| `test_the_kind_comes_from_the_name_first` | `step.review` with `run` is a built-in step (`run` refused as a built-in's key), `step.fix` with `prompt` reads |
| `test_the_flow_is_a_copy` | adding or replacing a key of the document's `step` or of one step table after the read does not change `Flow.tables` |
| `test_read_flow_never_raises` (`id` per hostile value: `None`, `3`, a `set`, nested lists, a `date` everywhere a value goes) | a tuple of problems comes back |

No existing test changes; no scenario, recording or acceptance test is added.

## 7. Out of scope

- Ordering of the work steps, placement of the bookkeeping, `STEP_NEEDS`, whether a `steps` name has a table, where
  `after` and `on_fail` point, `max_loops` without `on_fail`, the default inputs: card 07.1.6.
- Inputs, gates and notes of a built-in step: card 07.1.11. Engine notes, roles, time limits: card 07.1.12.
- The service that builds a run's task from a flow, and every caller of `read_flow`: cards 07.1.6 and 07.1.7.
- `fix` only with a `[check]` table, the flow-name rule (`integrate`, `repair`), the prompt file itself: `profile`,
  cards 07.2.4 and 07.2.5.
- Everything of spec §14 and §16.

---

# 07.1.5 workflow: a flow's document is read — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the records and constants of a flow to `domain/declaration.py`, and a pure `read_flow` that turns one flow's document into a `Flow` or into every problem of its form.

**Architecture:** `declaration.py` gains three limits, three name constants and the frozen records `FlowStep` and `Flow` (additions only). The new `application/logic/read_flow.py` walks the document once, key by key in the document's order, appending `(path, message)` pairs to one list; the flow is returned only when that list stays empty. A step table's kind (built-in, own agent, command, undetermined) is decided from its name first and then from `prompt`/`run`; each key gets at most one problem, by the rule order of spec 3.5. Nothing calls `read_flow` yet.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140), `xarch check --strict`, `uv`.

**Spec:** `docs/superpowers/specs/07-1-5-workflow-a-flow-ac2731bc.md` (prepended above).

## Global Constraints

- Gates, all three green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Before any test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`. Stop a stuck test with `timeout 600 uv run pytest ...`; never `pkill`/`killall`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only (what a caller can rely on), never history, implementation or a comparison with `am`.
- `declaration.py` changes by additions only (plus its module docstring gaining "a flow as read"): `UNDECLARABLE_PHASE_NAMES`, `DeclarationProblem`, `StepEntry`, `Registry`, `Bundled` do not change. `tests/modules/workflow/domain/test_declaration.py` stays as it is.
- No declaration, no difference: no existing value, brief, digest, bundle file (`unlit/modules/workflow/adapters/bundles/`), existing test, `bootstrap/` or `tests/scenario/` file changes. Nothing imports `read_flow` outside its test.
- Never loosen the profile, a guard, a gate or an existing test.
- The messages are exact, byte for byte, as in spec section 3 (the test file below holds them as constants).
- One commit: `workflow: a flow's document is read`, with the `Plan-Hash` trailer of this plan's docs commit (read it with `git log -1 --format=%B -- docs/superpowers/plans/07-1-5-workflow-a-flow-ac2731bc.md`, the line `Plan-Hash: <hash>`).

## Review Focus

1. **A run row or hand-edited document of any shape** (hashable non-string keys such as a tuple, `None` or a float, unhashable values such as a list or a set where a name, `on_fail` or `after` goes, a `date` for every value). Must give problems, never a traceback (`x in frozenset` raises `TypeError` on a list, so every lookup in `UNDECLARABLE_PHASE_NAMES` is guarded by `isinstance(..., str)`). Pinned by `test_read_flow_never_raises` (rows "unhashable values where names go", "unhashable on_fail and after", "hashable non-string keys", "hashable non-string step names").
2. **Every value at exactly its limit** (20 steps, 8 commands, 2000 characters of `instructions`, `max_loops` 1 and 5, `timeout_minutes` 1 and 1440, an empty `remove`, an empty `inputs`). Must read, with no off-by-one. Pinned by `test_each_limit_takes_its_edge` and the "every value at its edge" row of `test_the_three_first_flows_are_read`.
3. **A document that is a `Mapping` but not a `dict`** (`MappingProxyType`, what a frozen run row may hand on), and a caller that mutates the document after the read. The flow must read and must not change. Pinned by `test_the_flow_is_a_copy`.
4. **A list that is both too long and has bad entries.** Both problems, the length first. Pinned by `test_a_long_list_still_has_its_entries_judged`.
5. **A table whose order is not alphabetical.** `tables` and the problems keep the document's order. Pinned by `test_the_tables_keep_the_documents_order` and `test_every_problem_is_named_in_the_documents_order`.

---

## File Structure

| File | Change |
|---|---|
| `unlit/modules/workflow/domain/declaration.py` | module docstring gains "a flow as read"; appended: `MAX_STEPS`, `MAX_COMMANDS`, `MAX_INSTRUCTIONS`, `WORK_STEPS`, `BUILT_IN_STEPS`, `BOOKKEEPING`, `FlowStep`, `Flow` |
| `unlit/modules/workflow/application/logic/read_flow.py` | new: `read_flow` and its private helpers |
| `tests/modules/workflow/application/logic/test_read_flow.py` | new: every unit test of the card |

`uv run xarch where unlit/modules/workflow/application/logic/read_flow.py` confirms: `application/logic/` of module `workflow`, pure, may import its own module's `application/logic/` and `domain/`; tested by the unit tier at `tests/modules/workflow/application/logic/test_read_flow.py`.

---

### Task 1: a flow's document is read

**Files:**
- Modify: `unlit/modules/workflow/domain/declaration.py:1-3` (module docstring) and append after line 65 (end of `Bundled`)
- Create: `unlit/modules/workflow/application/logic/read_flow.py`
- Test: `tests/modules/workflow/application/logic/test_read_flow.py` (new)

**Interfaces:**
- Consumes: `UNDECLARABLE_PHASE_NAMES: frozenset[str]` and `DeclarationProblem(key: str, message: str)` from `unlit/modules/workflow/domain/declaration.py` (they exist).
- Produces (later cards 07.1.6 and 07.1.7 rely on these exact names):
  - `unlit.modules.workflow.domain.declaration`: `MAX_STEPS: int = 20`, `MAX_COMMANDS: int = 8`, `MAX_INSTRUCTIONS: int = 2000`, `WORK_STEPS: tuple[str, ...]`, `BUILT_IN_STEPS: frozenset[str]`, `BOOKKEEPING: tuple[str, ...]`, `FlowStep(name: str, table: Mapping[str, object])`, `Flow(name: str | None, steps: tuple[str, ...] | None, remove: tuple[str, ...], verify: bool, tables: Mapping[str, Mapping[str, object]])`.
  - `unlit.modules.workflow.application.logic.read_flow.read_flow(document: object) -> tuple[Flow | None, tuple[DeclarationProblem, ...]]`.

#### Cycle A: the records and constants

- [ ] **Step 1: Write the failing pin test**

Create `tests/modules/workflow/application/logic/test_read_flow.py` with exactly this content (Cycle B replaces the whole file):

```python
from unlit.modules.workflow.domain.declaration import (
    BOOKKEEPING,
    BUILT_IN_STEPS,
    MAX_COMMANDS,
    MAX_INSTRUCTIONS,
    MAX_STEPS,
    WORK_STEPS,
    FlowStep,
)


def test_the_names_a_flow_is_judged_by():
    assert (MAX_STEPS, MAX_COMMANDS, MAX_INSTRUCTIONS) == (20, 8, 2000)
    assert WORK_STEPS == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
    assert BUILT_IN_STEPS == frozenset(WORK_STEPS) | {"fix"}
    assert BOOKKEEPING == ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "check",
                           "recheck", "verify", "mark_done")
    assert FlowStep("build", {"run": ["make"]}).table == {"run": ["make"]}
```

- [ ] **Step 2: Run it to see it fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_read_flow.py`
Expected: FAIL at collection, `ImportError: cannot import name 'BOOKKEEPING' from 'unlit.modules.workflow.domain.declaration'`.

- [ ] **Step 3: Add the records and constants**

In `unlit/modules/workflow/domain/declaration.py`, replace the module docstring (lines 1-3):

```python
"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, and a bundled workflow as
read."""
```

with:

```python
"""The vocabulary a workflow declaration is written in: the registry of named steps, gates, predicates and result
records, one problem found in a declaration, the phase names a declaration may not use, a bundled workflow as read, and
a flow as read."""
```

Then append to the end of the file, after `class Bundled` (two blank lines after `fixed: frozenset[str]`), exactly:

```python
MAX_STEPS = 20
"""The most steps a flow's `steps` list holds."""

MAX_COMMANDS = 8
"""The most commands an own command step's `run` list holds."""

MAX_INSTRUCTIONS = 2000
"""The most characters a step's `instructions` holds."""

WORK_STEPS: tuple[str, ...] = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
"""The seven built-in agent steps a flow is made of, in their order: the only names a flow's `remove` takes."""

BUILT_IN_STEPS: frozenset[str] = frozenset(WORK_STEPS) | frozenset({"fix"})
"""The names whose step table changes a built-in step: the seven of `WORK_STEPS`, and `fix`."""

BOOKKEEPING: tuple[str, ...] = (
    "worktree",
    "mark_in_progress",
    "plan_check",
    "mark_validated",
    "docs_commit",
    "check",
    "recheck",
    "verify",
    "mark_done",
)
"""The steps the engine places in every flow: a flow names none of them, in `steps`, in `remove` or as a step."""


@dataclass(frozen=True)
class FlowStep:
    """One step table of a flow, by the step's name."""

    name: str
    table: Mapping[str, object]


@dataclass(frozen=True)
class Flow:
    """One flow as read: its `name` or `None`; its `steps` in order, or `None` when it lists none; the built-in steps it
    `remove`s, in order; whether it `verify`s; and each step table by the step's name, in the document's order."""

    name: str | None
    steps: tuple[str, ...] | None
    remove: tuple[str, ...]
    verify: bool
    tables: Mapping[str, Mapping[str, object]]
```

The imports at the top (`Mapping`, `dataclass`) already cover these; add none.

- [ ] **Step 4: Run it to see it pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_read_flow.py tests/modules/workflow/domain/test_declaration.py`
Expected: PASS (the pin and every existing test of `declaration.py`).

#### Cycle B: `read_flow`

- [ ] **Step 5: Write the failing tests**

Replace the whole of `tests/modules/workflow/application/logic/test_read_flow.py` with exactly:

```python
from datetime import date
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.read_flow import read_flow
from unlit.modules.workflow.domain.declaration import (
    BOOKKEEPING,
    BUILT_IN_STEPS,
    MAX_COMMANDS,
    MAX_INSTRUCTIONS,
    MAX_STEPS,
    WORK_STEPS,
    Flow,
    FlowStep,
)

TEXTS = "must be a list of non-empty strings"
TEXT = "must be a non-empty string"
BOOLEAN = "must be true or false"
STEP_NAME = "must be a step name"
FLOW_KEY = "is not a key of a flow; the keys are steps, remove, verify, step"
COMBINED = "cannot be combined with remove: list the steps, or remove from the built-in ones"
TWICE = "is named twice"
NOT_WORK = "names no built-in step; they are: explore, spec, validate_spec, plan, validate_plan, implement, review"
TABLES = "must be a table of tables"
NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
NO_KIND = "is no built-in step: give it a prompt or run"
NEEDS_AFTER = "needs after: say which step it follows"
STEP_KEY = "is not a key of a step"
NOT_BUILT_IN = "is not a key of a built-in step"
NOT_AGENT = "is not a key of an own agent step"
NOT_COMMAND = "is not a key of a command step"
WITH_PROMPT = "cannot be combined with prompt"
INSTRUCTIONS_WITH_PROMPT = "cannot be combined with prompt: put the rule in the prompt file"
AFTER_WITH_STEPS = "is for a flow with no steps list: place the step in steps"
PROMPT = "must be a table with path and text"
RUN = "must be a list of 1 to 8 non-empty strings"
INSTRUCTIONS = "must be a non-empty string of at most 2000 characters"
LOOPS = "must be an integer from 1 to 5"
MINUTES = "must be an integer from 1 to 1440"

PROMPT_TABLE = {"path": ".unlit/prompts/security.md", "text": "Look for secrets."}
AGENT = {"prompt": PROMPT_TABLE}
COMMAND = {"run": ["cargo build --locked"]}
OWN_NAMES = [f"own_{index}" for index in range(21)]


def placed(name):
    return f"{name!r} is placed by the engine and is not written"


def owned(name):
    return f"{name!r} is a name the engine's binding owns"


def pairs(problems):
    return [(problem.key, problem.message) for problem in problems]


def test_the_names_a_flow_is_judged_by():
    assert (MAX_STEPS, MAX_COMMANDS, MAX_INSTRUCTIONS) == (20, 8, 2000)
    assert WORK_STEPS == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")
    assert BUILT_IN_STEPS == frozenset(WORK_STEPS) | {"fix"}
    assert BOOKKEEPING == ("worktree", "mark_in_progress", "plan_check", "mark_validated", "docs_commit", "check",
                           "recheck", "verify", "mark_done")
    assert FlowStep("build", {"run": ["make"]}).table == {"run": ["make"]}


@pytest.mark.parametrize("document, expected", [
    pytest.param(["steps"], [("", "must be a table")], id="a list is not a table"),
    pytest.param("steps = []", [("", "must be a table")], id="a string is not a table"),
    pytest.param({"colour": "red"}, [("colour", FLOW_KEY)], id="an unknown key"),
    pytest.param({"add": []}, [("add", FLOW_KEY)], id="the old add key"),
    pytest.param({1: "x"}, [("1", FLOW_KEY)], id="a non-string key"),
    pytest.param({"name": ""}, [("name", TEXT)], id="name empty"),
    pytest.param({"name": "  "}, [("name", TEXT)], id="name blank"),
    pytest.param({"name": 3}, [("name", TEXT)], id="name not a string"),
    pytest.param({"steps": "explore"}, [("steps", TEXTS)], id="steps a string"),
    pytest.param({"steps": []}, [("steps", TEXTS)], id="steps empty"),
    pytest.param({"steps": ["explore", date(2026, 12, 8)]}, [("steps", TEXTS)], id="a date in steps"),
    pytest.param({"steps": ["explore", " "]}, [("steps", TEXTS)], id="a blank name in steps"),
    pytest.param({"steps": ["explore", ["implement"]]}, [("steps", TEXTS)], id="a list in steps"),
    pytest.param({"remove": "spec"}, [("remove", TEXTS)], id="remove a string"),
    pytest.param({"remove": [""]}, [("remove", TEXTS)], id="an empty name in remove"),
    pytest.param({"steps": ["explore"], "remove": ["spec"]}, [("steps", COMBINED)], id="steps and remove"),
    pytest.param({"remove": [], "steps": []}, [("steps", COMBINED), ("steps", TEXTS)],
                 id="steps and remove of any value"),
    pytest.param({"steps": [*WORK_STEPS, *OWN_NAMES[:14]], "step": {name: AGENT for name in OWN_NAMES[:14]}},
                 [("steps", "holds 21 steps; at most 20")], id="twenty-one steps"),
    pytest.param({"steps": ["explore", "implement", "explore", "explore"]},
                 [("steps[2]", TWICE), ("steps[3]", TWICE)], id="a name of steps twice"),
    pytest.param({"remove": ["spec", "plan", "spec"]}, [("remove[2]", TWICE)], id="a name of remove twice"),
    pytest.param({"steps": ["explore", "mark_done"]}, [("steps[1]", placed("mark_done"))], id="bookkeeping in steps"),
    pytest.param({"steps": ["card"]}, [("steps[0]", owned("card"))], id="a binding name in steps"),
    pytest.param({"steps": ["worktree"]}, [("steps[0]", placed("worktree"))], id="worktree in steps"),
    pytest.param({"remove": ["fix"]}, [("remove[0]", NOT_WORK)], id="remove fix"),
    pytest.param({"remove": ["security_review"]}, [("remove[0]", NOT_WORK)], id="remove an own step"),
    pytest.param({"remove": ["verify"]}, [("remove[0]", placed("verify"))], id="bookkeeping in remove"),
    pytest.param({"remove": ["feedback"]}, [("remove[0]", owned("feedback"))], id="a binding name in remove"),
    pytest.param({"verify": "yes"}, [("verify", BOOLEAN)], id="verify a string"),
    pytest.param({"verify": 1}, [("verify", BOOLEAN)], id="verify an integer"),
    pytest.param({"step": "build"}, [("step", TABLES)], id="step a string"),
    pytest.param({"step": [AGENT]}, [("step", TABLES)], id="step a list"),
    pytest.param({"steps": ["build"], "step": {"build": ["make"]}}, [("step.build", "must be a table")],
                 id="a list as a step table"),
    pytest.param({"steps": ["x"], "step": {"Build": COMMAND}}, [("step.Build", NAME_FORM)], id="a capital name"),
    pytest.param({"steps": ["x"], "step": {"a" * 41: COMMAND}}, [(f"step.{'a' * 41}", NAME_FORM)],
                 id="a name of 41 characters"),
    pytest.param({"steps": ["x"], "step": {"1a": COMMAND}}, [("step.1a", NAME_FORM)], id="a name with a digit first"),
    pytest.param({"steps": ["x"], "step": {"a\n": COMMAND}}, [("step.a\n", NAME_FORM)], id="a trailing newline"),
    pytest.param({"steps": ["x"], "step": {3: COMMAND}}, [("step.3", NAME_FORM)], id="a non-string step name"),
    pytest.param({"steps": ["x"], "step": {"check": COMMAND}}, [("step.check", placed("check"))],
                 id="bookkeeping as a step table"),
    pytest.param({"steps": ["x"], "step": {"feedback": "x"}}, [("step.feedback", owned("feedback"))],
                 id="a binding name as a step table"),
    pytest.param({"steps": ["x"], "step": {"lint": {}}}, [("step.lint", NO_KIND)], id="an own step of no kind"),
    pytest.param({"step": {"lint": COMMAND}}, [("step.lint", NEEDS_AFTER)], id="an own step without after"),
    pytest.param({"step": {"lint": {"model": "m"}}}, [("step.lint", NO_KIND), ("step.lint", NEEDS_AFTER)],
                 id="no kind and no after"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "gates": ["review"]}}}, [("step.lint.gates", STEP_KEY)],
                 id="the engine's gates in a step table"),
    pytest.param({"steps": ["x"], "step": {"review": {"result": "review", "role": "critic"}}},
                 [("step.review.result", STEP_KEY), ("step.review.role", STEP_KEY)], id="the engine's grammar"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, 7: 1}}}, [("step.lint.7", STEP_KEY)],
                 id="a non-string key in a step table"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, **AGENT}}}, [("step.lint.run", WITH_PROMPT)],
                 id="run and prompt together"),
    pytest.param({"steps": ["x"], "step": {"review": {**AGENT, "instructions": "Be brief."}}},
                 [("step.review.instructions", INSTRUCTIONS_WITH_PROMPT)], id="instructions with prompt"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "after": "implement"}}},
                 [("step.lint.after", AFTER_WITH_STEPS)], id="after in a flow with steps"),
    pytest.param({"steps": ["x"], "step": {"lint": {**COMMAND, "after": 3}}},
                 [("step.lint.after", AFTER_WITH_STEPS)], id="after of any value in a flow with steps"),
    pytest.param({"step": {"lint": {"prompt": "lint.md", "after": "implement"}}}, [("step.lint.prompt", PROMPT)],
                 id="prompt a bare string"),
    pytest.param({"step": {"lint": {"prompt": {"path": "a.md"}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt without text"),
    pytest.param({"step": {"lint": {"prompt": {**PROMPT_TABLE, "extra": "x"}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt with another key"),
    pytest.param({"step": {"lint": {"prompt": {"path": "a.md", "text": " "}, "after": "implement"}}},
                 [("step.lint.prompt", PROMPT)], id="prompt with a blank text"),
    pytest.param({"step": {"lint": {"run": [], "after": "implement"}}}, [("step.lint.run", RUN)], id="run empty"),
    pytest.param({"step": {"lint": {"run": ["make"] * 9, "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="nine commands"),
    pytest.param({"step": {"lint": {"run": "make", "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="run a string"),
    pytest.param({"step": {"lint": {"run": ["make", ""], "after": "implement"}}}, [("step.lint.run", RUN)],
                 id="a blank command"),
    pytest.param({"step": {"review": {"instructions": "x" * 2001}}}, [("step.review.instructions", INSTRUCTIONS)],
                 id="instructions of 2001 characters"),
    pytest.param({"step": {"review": {"instructions": " "}}}, [("step.review.instructions", INSTRUCTIONS)],
                 id="instructions blank"),
    pytest.param({"step": {"review": {"model": ""}}}, [("step.review.model", TEXT)], id="model empty"),
    pytest.param({"step": {"review": {"inputs": "card"}}}, [("step.review.inputs", TEXTS)], id="inputs a string"),
    pytest.param({"step": {"review": {"inputs": ["card", 3]}}}, [("step.review.inputs", TEXTS)],
                 id="an integer in inputs"),
    pytest.param({"step": {"lint": {**AGENT, "after": "implement", "blocks": "no"}}},
                 [("step.lint.blocks", BOOLEAN)], id="blocks a string"),
    pytest.param({"step": {"review": {"on_fail": ""}}}, [("step.review.on_fail", STEP_NAME)], id="on_fail empty"),
    pytest.param({"step": {"review": {"on_fail": ["implement"]}}}, [("step.review.on_fail", STEP_NAME)],
                 id="a list as on_fail"),
    pytest.param({"step": {"lint": {**AGENT, "after": 3}}}, [("step.lint.after", STEP_NAME)], id="after a number"),
    pytest.param({"step": {"review": {"max_loops": True}}}, [("step.review.max_loops", LOOPS)], id="max_loops true"),
    pytest.param({"step": {"review": {"max_loops": 0}}}, [("step.review.max_loops", LOOPS)], id="max_loops 0"),
    pytest.param({"step": {"review": {"max_loops": 6}}}, [("step.review.max_loops", LOOPS)], id="max_loops 6"),
    pytest.param({"step": {"review": {"max_loops": 2.0}}}, [("step.review.max_loops", LOOPS)],
                 id="max_loops a float"),
    pytest.param({"step": {"review": {"timeout_minutes": 0}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes 0"),
    pytest.param({"step": {"review": {"timeout_minutes": 1441}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes 1441"),
    pytest.param({"step": {"review": {"timeout_minutes": False}}}, [("step.review.timeout_minutes", MINUTES)],
                 id="timeout_minutes false"),
    pytest.param({"step": {"review": {"on_fail": "mark_done"}}}, [("step.review.on_fail", placed("mark_done"))],
                 id="on_fail bookkeeping"),
    pytest.param({"step": {"review": {"on_fail": "result"}}}, [("step.review.on_fail", owned("result"))],
                 id="on_fail a binding name"),
])
def test_read_flow_refuses(document, expected):
    flow, problems = read_flow(document)
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("document, name", [
    pytest.param({}, None, id="nothing"),
    pytest.param({"name": "task"}, "task", id="a name only"),
])
def test_a_flow_with_nothing_written(document, name):
    assert read_flow(document) == (Flow(name=name, steps=None, remove=(), verify=True, tables={}), ())


def test_the_owners_flow_is_read():
    table = {"prompt": PROMPT_TABLE, "blocks": True, "on_fail": "implement"}
    flow, problems = read_flow({"steps": ["explore", "implement", "security_review"],
                                "step": {"security_review": table}})
    assert problems == ()
    assert flow == Flow(name=None, steps=("explore", "implement", "security_review"), remove=(), verify=True,
                        tables={"security_review": table})


CHANGELOG = {"path": ".unlit/prompts/changelog.md", "text": "Write the changelog entry."}


@pytest.mark.parametrize("document, expected", [
    pytest.param({"name": "quick", "remove": ["spec", "validate_spec", "plan", "validate_plan"]},
                 Flow(name="quick", steps=None, remove=("spec", "validate_spec", "plan", "validate_plan"), verify=True,
                      tables={}), id="quick"),
    pytest.param({"step": {"review": {"instructions": "Reject any new dependency."},
                           "build": {"after": "implement", "run": ["cargo build --locked"], "on_fail": "implement"},
                           "changelog": {"after": "review", "prompt": CHANGELOG, "blocks": False}}},
                 Flow(name=None, steps=None, remove=(), verify=True,
                      tables={"review": {"instructions": "Reject any new dependency."},
                              "build": {"after": "implement", "run": ["cargo build --locked"], "on_fail": "implement"},
                              "changelog": {"after": "review", "prompt": CHANGELOG, "blocks": False}}),
                 id="task with review, build and changelog"),
    pytest.param({"name": "task", "verify": False, "remove": [],
                  "step": {"fix": {"model": "opus", "max_loops": 5, "timeout_minutes": 1440, "inputs": []}}},
                 Flow(name="task", steps=None, remove=(), verify=False,
                      tables={"fix": {"model": "opus", "max_loops": 5, "timeout_minutes": 1440, "inputs": []}}),
                 id="every value at its edge"),
])
def test_the_three_first_flows_are_read(document, expected):
    assert read_flow(document) == (expected, ())


def test_the_tables_keep_the_documents_order():
    flow, _ = read_flow({"step": {"zeta": {**COMMAND, "after": "implement"}, "alpha": {**AGENT, "after": "zeta"}}})
    assert flow is not None
    assert list(flow.tables) == ["zeta", "alpha"]


def test_every_problem_is_named_in_the_documents_order():
    document = {
        "verify": "no",
        "steps": ["explore", "explore", "worktree"],
        "remove": ["spec"],
        "step": {
            "b": {"timeout_minutes": 0, "after": "x", "model": ""},
            "a": "not a table",
        },
        "colour": "red",
    }
    assert pairs(read_flow(document)[1]) == [
        ("verify", BOOLEAN),
        ("steps", COMBINED),
        ("steps[1]", TWICE),
        ("steps[2]", placed("worktree")),
        ("step.b", NO_KIND),
        ("step.b.timeout_minutes", MINUTES),
        ("step.b.after", AFTER_WITH_STEPS),
        ("step.b.model", TEXT),
        ("step.a", "must be a table"),
        ("colour", FLOW_KEY),
    ]


def test_a_long_list_still_has_its_entries_judged():
    steps = [*WORK_STEPS, *OWN_NAMES[:13], "explore"]
    flow, problems = read_flow({"steps": steps, "step": {name: AGENT for name in OWN_NAMES[:13]}})
    assert (flow, pairs(problems)) == (None, [("steps", "holds 21 steps; at most 20"), ("steps[20]", TWICE)])


@pytest.mark.parametrize("name", BOOKKEEPING)
def test_a_bookkeeping_name_is_refused_everywhere(name):
    message = placed(name)
    assert pairs(read_flow({"steps": ["explore", name]})[1]) == [("steps[1]", message)]
    assert pairs(read_flow({"remove": [name]})[1]) == [("remove[0]", message)]
    assert pairs(read_flow({"step": {name: COMMAND}})[1]) == [(f"step.{name}", message)]
    assert pairs(read_flow({"step": {"lint": {**COMMAND, "after": name}}})[1]) == [("step.lint.after", message)]
    assert pairs(read_flow({"step": {"review": {"on_fail": name}}})[1]) == [("step.review.on_fail", message)]


@pytest.mark.parametrize("document, expected", [
    pytest.param({"steps": ["card"]}, [("steps[0]", owned("card"))], id="card in steps"),
    pytest.param({"step": {"feedback": AGENT}}, [("step.feedback", owned("feedback"))], id="feedback as a table"),
    pytest.param({"steps": ["worktree"]}, [("steps[0]", placed("worktree"))], id="worktree is bookkeeping first"),
    pytest.param({"step": {"worktree": COMMAND}}, [("step.worktree", placed("worktree"))],
                 id="worktree as a table is bookkeeping first"),
    pytest.param({"remove": ["card", "card"]}, [("remove[0]", owned("card")), ("remove[1]", owned("card"))],
                 id="a binding name before twice"),
    pytest.param({"remove": ["fix", "fix"]}, [("remove[0]", NOT_WORK), ("remove[1]", NOT_WORK)],
                 id="no built-in step before twice"),
])
def test_a_name_the_binding_owns_is_refused(document, expected):
    flow, problems = read_flow(document)
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("name, table, expected", [
    pytest.param("review", {"run": ["make"]}, [("step.review.run", NOT_BUILT_IN)], id="built-in run"),
    pytest.param("review", {"blocks": True}, [("step.review.blocks", NOT_BUILT_IN)], id="built-in blocks"),
    pytest.param("review", {"after": "implement"}, [("step.review.after", NOT_BUILT_IN)], id="built-in after"),
    pytest.param("lint", {**AGENT, "after": "review", "instructions": "x"}, [("step.lint.instructions", NOT_AGENT)],
                 id="own agent instructions"),
    pytest.param("lint", {**COMMAND, "after": "review", "instructions": "x"},
                 [("step.lint.instructions", NOT_COMMAND)], id="command instructions"),
    pytest.param("lint", {**COMMAND, "after": "review", "model": "opus"}, [("step.lint.model", NOT_COMMAND)],
                 id="command model"),
    pytest.param("lint", {**COMMAND, "after": "review", "inputs": ["card"]}, [("step.lint.inputs", NOT_COMMAND)],
                 id="command inputs"),
    pytest.param("lint", {**COMMAND, "after": "review", "timeout_minutes": 5},
                 [("step.lint.timeout_minutes", NOT_COMMAND)], id="command timeout_minutes"),
    pytest.param("lint", {"after": "review", "instructions": "x"}, [("step.lint", NO_KIND)],
                 id="an undetermined kind refuses nothing"),
    pytest.param("review", {"run": "make"}, [("step.review.run", NOT_BUILT_IN)], id="a refused key's value is not judged"),
])
def test_each_kind_refuses_its_column(name, table, expected):
    flow, problems = read_flow({"step": {name: table}})
    assert (flow, pairs(problems)) == (None, expected)


@pytest.mark.parametrize("name, table", [
    pytest.param("lint", {**AGENT, "after": "review", "model": "opus", "inputs": ["card"], "blocks": False,
                          "on_fail": "implement", "max_loops": 1, "timeout_minutes": 30}, id="an own agent step"),
    pytest.param("lint", {**COMMAND, "after": "review", "blocks": True, "on_fail": "implement", "max_loops": 5},
                 id="a command step"),
    pytest.param("implement", {**AGENT, "model": "opus", "inputs": ["card", "feedback"], "on_fail": "explore",
                               "max_loops": 2, "timeout_minutes": 60}, id="a built-in step"),
])
def test_each_kind_takes_its_column(name, table):
    assert read_flow({"step": {name: table}}) == (Flow(name=None, steps=None, remove=(), verify=True,
                                                       tables={name: table}), ())


def test_the_kind_comes_from_the_name_first():
    assert pairs(read_flow({"step": {"review": {"run": ["make"]}}})[1]) == [("step.review.run", NOT_BUILT_IN)]
    assert read_flow({"step": {"fix": AGENT}}) == (Flow(name=None, steps=None, remove=(), verify=True,
                                                        tables={"fix": AGENT}), ())


def test_the_flow_is_a_copy():
    table = {"run": ["make"], "after": "implement"}
    step = {"build": table}
    flow, _ = read_flow(MappingProxyType({"step": step}))
    step["lint"] = {"run": ["ruff check"], "after": "build"}
    step["build"] = {"run": ["other"], "after": "implement"}
    table["run"] = ["replaced"]
    table["on_fail"] = "implement"
    assert flow == Flow(name=None, steps=None, remove=(), verify=True,
                        tables={"build": {"run": ["make"], "after": "implement"}})


@pytest.mark.parametrize("document", [
    pytest.param(None, id="none"),
    pytest.param(3, id="an integer"),
    pytest.param({"steps"}, id="a set"),
    pytest.param([[["x"]]], id="nested lists"),
    pytest.param(date(2026, 12, 8), id="a date"),
    pytest.param({"name": date(2026, 12, 8), "steps": date(2026, 12, 8), "remove": date(2026, 12, 8),
                  "verify": date(2026, 12, 8), "step": date(2026, 12, 8)}, id="a date for every key"),
    pytest.param({"step": {"lint": date(2026, 12, 8)}}, id="a date as a step table"),
    pytest.param({"steps": ["lint"], "step": {"lint": {key: date(2026, 12, 8) for key in (
        "prompt", "run", "instructions", "model", "inputs", "blocks", "on_fail", "max_loops", "timeout_minutes",
        "after")}}}, id="a date for every key of a step"),
    pytest.param({"steps": [[1], {2}], "remove": [None], "step": {"lint": {"prompt": {"path": [], "text": {}}}}},
                 id="unhashable values where names go"),
    pytest.param({"step": {"review": {"on_fail": {"x": 1}}, "lint": {**AGENT, "after": [[]]}}},
                 id="unhashable on_fail and after"),
    pytest.param({(1, 2): None, None: None, 3.5: [], frozenset(): set()}, id="hashable non-string keys"),
    pytest.param({"step": {(1, 2): COMMAND, None: {}}}, id="hashable non-string step names"),
])
def test_read_flow_never_raises(document):
    flow, problems = read_flow(document)
    assert flow is None
    assert problems != ()
    assert all(isinstance(problem.key, str) and isinstance(problem.message, str) for problem in problems)


def test_each_limit_takes_its_edge():
    steps = [*WORK_STEPS, *OWN_NAMES[:12], "lint"]
    tables = {name: AGENT for name in OWN_NAMES[:12]}
    tables["lint"] = {"run": ["make"] * 8}
    tables["review"] = {"instructions": "x" * 2000, "max_loops": 5, "timeout_minutes": 1440}
    tables["fix"] = {"max_loops": 1, "timeout_minutes": 1}
    flow, problems = read_flow({"steps": steps, "step": tables})
    assert problems == ()
    assert flow == Flow(name=None, steps=tuple(steps), remove=(), verify=True, tables=tables)
```

What each test proves (spec section 6): `test_read_flow_refuses` holds one row per message of spec 3.3-3.5, each asserting `(None, [(key, message), …])` exactly; `test_a_flow_with_nothing_written` the two empty flows of 3.2; `test_the_owners_flow_is_read` spec §1's flow; `test_the_three_first_flows_are_read` spec §3.3's flows (`quick`, and `task` with `review`, `build`, `changelog`) plus every value at an edge; `test_every_problem_is_named_in_the_documents_order` the order of 3.6; `test_a_bookkeeping_name_is_refused_everywhere` each of the nine in `steps`, `remove`, as a table, as `after` (an own step of a flow with no `steps`), as `on_fail`; `test_a_name_the_binding_owns_is_refused` the precedence of 3.4; `test_each_kind_refuses_its_column` / `test_each_kind_takes_its_column` spec §3.2's table; `test_the_kind_comes_from_the_name_first`; `test_the_flow_is_a_copy`; `test_read_flow_never_raises`; and the Review Focus pins `test_the_tables_keep_the_documents_order`, `test_a_long_list_still_has_its_entries_judged`, `test_each_limit_takes_its_edge`.

- [ ] **Step 6: Run them to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_read_flow.py`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.read_flow'`.

- [ ] **Step 7: Write `read_flow`**

Create `unlit/modules/workflow/application/logic/read_flow.py` with exactly:

```python
"""Reading one flow's document into the `Flow` it describes, or into every problem of its form."""

import re
from collections.abc import Callable, Mapping
from typing import Any

from unlit.modules.workflow.domain.declaration import (
    BOOKKEEPING,
    BUILT_IN_STEPS,
    MAX_COMMANDS,
    MAX_INSTRUCTIONS,
    MAX_STEPS,
    UNDECLARABLE_PHASE_NAMES,
    WORK_STEPS,
    DeclarationProblem,
    Flow,
)

_NAME = re.compile(r"[a-z][a-z0-9_]{0,39}")
_FLOW_KEYS = ("name", "steps", "remove", "verify", "step")
_STEP_KEYS = ("prompt", "run", "instructions", "model", "inputs", "blocks", "on_fail", "max_loops", "timeout_minutes",
              "after")
_PROMPT_KEYS = frozenset({"path", "text"})
_LOOPS = range(1, 6)
_MINUTES = range(1, 1441)

_TABLE = "must be a table"
_TEXT = "must be a non-empty string"
_TEXTS = "must be a list of non-empty strings"
_BOOLEAN = "must be true or false"
_STEP_NAME = "must be a step name"
_FLOW_KEY = "is not a key of a flow; the keys are steps, remove, verify, step"
_COMBINED = "cannot be combined with remove: list the steps, or remove from the built-in ones"
_TWICE = "is named twice"
_NOT_WORK = f"names no built-in step; they are: {', '.join(WORK_STEPS)}"
_TABLES = "must be a table of tables"
_NAME_FORM = "must be 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_NO_KIND = "is no built-in step: give it a prompt or run"
_NEEDS_AFTER = "needs after: say which step it follows"
_STEP_KEY = "is not a key of a step"
_WITH_PROMPT = "cannot be combined with prompt"
_INSTRUCTIONS_WITH_PROMPT = "cannot be combined with prompt: put the rule in the prompt file"
_AFTER_WITH_STEPS = "is for a flow with no steps list: place the step in steps"

_BUILT_IN = "built-in"
_AGENT = "agent"
_COMMAND = "command"
_UNDETERMINED = "undetermined"
_REFUSED: dict[str, tuple[tuple[str, ...], str]] = {
    _BUILT_IN: (("run", "blocks", "after"), "is not a key of a built-in step"),
    _AGENT: (("instructions",), "is not a key of an own agent step"),
    _COMMAND: (("instructions", "model", "inputs", "timeout_minutes"), "is not a key of a command step"),
    _UNDETERMINED: ((), ""),
}

type _Found = list[tuple[str, str]]


def read_flow(document: object) -> tuple[Flow | None, tuple[DeclarationProblem, ...]]:
    """The `Flow` that one flow's `document` describes, or `None` with every problem of its form.

    The flow is `None` exactly when the problem tuple is not empty. It never raises, whatever `document` holds, and
    reads no file, clock, environment or registry. Every problem's key is a path inside the flow (`""`, `steps`,
    `steps[3]`, `step.build.run`), a non-string key written as `str(key)`; the problems come in the document's order,
    each table's whole-table problems before its keys', none twice. A boolean is never an integer.

    It judges the form only: the keys of the flow and of each step table, their types and limits, `steps` beside
    `remove`, a name written twice, and a name of `BOOKKEEPING` or `UNDECLARABLE_PHASE_NAMES` in `steps`, in `remove`,
    as a step's name or as its `on_fail` or `after`. A step whose name is in `BUILT_IN_STEPS` is built-in; an own
    step with `run` and no `prompt` is a command step, with `prompt` and no `run` an own agent step. Whether a name of
    `steps` has a table, where `on_fail` and `after` point, and the order of the steps are not judged.

    A flow that reads has the document's `name` or `None`, its `steps` as a tuple or `None`, its `remove` as a tuple
    (`()` when not written), its `verify` (`True` when not written), and `tables`: a new dict of each step table by
    name, in the document's order, each table a new dict whose values are the document's own.
    """
    found: _Found = []
    flow = _read(document, found)
    return (None if found else flow), tuple(DeclarationProblem(path, message) for path, message in found)


def _read(document: object, found: _Found) -> Flow | None:
    """The flow of `document`, its problems added to `found`."""
    if not isinstance(document, Mapping):
        found.append(("", _TABLE))
        return None
    has_steps = "steps" in document
    combined = has_steps and "remove" in document
    name: str | None = None
    steps: tuple[str, ...] | None = None
    remove: tuple[str, ...] = ()
    verify = True
    tables: dict[str, Mapping[str, object]] = {}
    for key, value in document.items():
        if key == "name":
            name = _read_name(value, found)
        elif key == "steps":
            if combined:
                found.append(("steps", _COMBINED))
            steps = _read_names(value, "steps", found)
        elif key == "remove":
            remove = _read_names(value, "remove", found) or ()
        elif key == "verify":
            verify = _read_verify(value, found)
        elif key == "step":
            tables = _read_tables(value, has_steps, found)
        else:
            found.append((str(key), _FLOW_KEY))
    return Flow(name=name, steps=steps, remove=remove, verify=verify, tables=tables)


def _is_filled(value: object) -> bool:
    """Whether `value` is a `str` that is not blank once stripped."""
    return isinstance(value, str) and value.strip() != ""


def _is_texts(value: object) -> bool:
    """Whether `value` is a list whose every entry is a `str` not blank once stripped."""
    return isinstance(value, list) and all(_is_filled(entry) for entry in value)


def _is_count(value: object, allowed: range) -> bool:
    """Whether `value` is an `int`, not a `bool`, inside `allowed`."""
    return isinstance(value, int) and not isinstance(value, bool) and value in allowed


def _reserved(name: object) -> str | None:
    """The problem of a name the engine owns: a `BOOKKEEPING` name first, then one of `UNDECLARABLE_PHASE_NAMES`;
    `None` for any other value."""
    if not isinstance(name, str):
        return None
    if name in BOOKKEEPING:
        return f"{name!r} is placed by the engine and is not written"
    if name in UNDECLARABLE_PHASE_NAMES:
        return f"{name!r} is a name the engine's binding owns"
    return None


def _read_name(value: object, found: _Found) -> str | None:
    """The flow's `name`, or `None` with its problem added to `found`."""
    if not _is_filled(value):
        found.append(("name", _TEXT))
        return None
    return str(value)


def _read_verify(value: object, found: _Found) -> bool:
    """The flow's `verify`, or `True` with its problem added to `found`."""
    if not isinstance(value, bool):
        found.append(("verify", _BOOLEAN))
        return True
    return value


def _read_names(value: object, key: str, found: _Found) -> tuple[str, ...] | None:
    """The `steps` or `remove` list as a tuple, or `None` when it is not a list of names; its problems, then each
    entry's, added to `found`."""
    if not _is_texts(value) or (key == "steps" and not value):
        found.append((key, _TEXTS))
        return None
    names = tuple(str(entry) for entry in value)
    if key == "steps" and len(names) > MAX_STEPS:
        found.append((key, f"holds {len(names)} steps; at most {MAX_STEPS}"))
    for index, entry in enumerate(names):
        problem = _reserved(entry)
        if problem is None and key == "remove" and entry not in WORK_STEPS:
            problem = _NOT_WORK
        if problem is None and entry in names[:index]:
            problem = _TWICE
        if problem is not None:
            found.append((f"{key}[{index}]", problem))
    return names


def _read_tables(value: object, has_steps: bool, found: _Found) -> dict[str, Mapping[str, object]]:
    """Each step table of `step` by name, as a new dict, the problems of each added to `found`."""
    if not isinstance(value, Mapping):
        found.append(("step", _TABLES))
        return {}
    tables: dict[str, Mapping[str, object]] = {}
    for name, table in value.items():
        path = f"step.{name}"
        if _read_table(name, table, has_steps, path, found):
            tables[name] = dict(table)
    return tables


def _read_table(name: object, table: object, has_steps: bool, path: str, found: _Found) -> bool:
    """Whether the step table `table` of the step `name` is a table under a name it may take; its problems added to
    `found`, the whole table's first and then its keys' in the table's order."""
    built_in = name in BUILT_IN_STEPS
    problem = _reserved(name)
    if problem is None and not built_in and not (isinstance(name, str) and _NAME.fullmatch(name)):
        problem = _NAME_FORM
    if problem is not None or not isinstance(table, Mapping):
        found.append((path, problem or _TABLE))
        return False
    kind = _kind(built_in, table)
    if not built_in and "prompt" not in table and "run" not in table:
        found.append((path, _NO_KIND))
    if not built_in and not has_steps and "after" not in table:
        found.append((path, _NEEDS_AFTER))
    for key, value in table.items():
        problem = _key_problem(key, value, kind, table, has_steps)
        if problem is not None:
            found.append((f"{path}.{key}", problem))
    return True


def _kind(built_in: bool, table: Mapping[Any, Any]) -> str:
    """The kind of a step: built-in by its name, otherwise by which of `prompt` and `run` its table holds."""
    if built_in:
        return _BUILT_IN
    has_prompt, has_run = "prompt" in table, "run" in table
    if has_run and not has_prompt:
        return _COMMAND
    if has_prompt and not has_run:
        return _AGENT
    return _UNDETERMINED


def _key_problem(key: object, value: object, kind: str, table: Mapping[Any, Any], has_steps: bool) -> str | None:
    """The first problem of one key of a step table, or `None`."""
    if key not in _STEP_KEYS:
        return _STEP_KEY
    refused, message = _REFUSED[kind]
    if key in refused:
        return message
    if key == "run" and "prompt" in table:
        return _WITH_PROMPT
    if key == "instructions" and kind == _BUILT_IN and "prompt" in table:
        return _INSTRUCTIONS_WITH_PROMPT
    if key == "after" and has_steps:
        return _AFTER_WITH_STEPS
    accepts, wrong = _VALUES[str(key)]
    if not accepts(value):
        return wrong
    if key in ("on_fail", "after"):
        return _reserved(value)
    return None


def _is_prompt(value: object) -> bool:
    """Whether `value` is a table of exactly `path` and `text`, both strings not blank once stripped."""
    return (isinstance(value, Mapping) and frozenset(value) == _PROMPT_KEYS
            and _is_filled(value["path"]) and _is_filled(value["text"]))


def _is_commands(value: object) -> bool:
    """Whether `value` is a list of 1 to `MAX_COMMANDS` strings, none blank once stripped."""
    return _is_texts(value) and isinstance(value, list) and 1 <= len(value) <= MAX_COMMANDS


def _is_instructions(value: object) -> bool:
    """Whether `value` is a string not blank once stripped, of at most `MAX_INSTRUCTIONS` characters."""
    return _is_filled(value) and isinstance(value, str) and len(value) <= MAX_INSTRUCTIONS


_VALUES: dict[str, tuple[Callable[[object], bool], str]] = {
    "prompt": (_is_prompt, "must be a table with path and text"),
    "run": (_is_commands, f"must be a list of 1 to {MAX_COMMANDS} non-empty strings"),
    "instructions": (_is_instructions, f"must be a non-empty string of at most {MAX_INSTRUCTIONS} characters"),
    "model": (_is_filled, _TEXT),
    "inputs": (_is_texts, _TEXTS),
    "blocks": (lambda value: isinstance(value, bool), _BOOLEAN),
    "on_fail": (_is_filled, _STEP_NAME),
    "after": (_is_filled, _STEP_NAME),
    "max_loops": (lambda value: _is_count(value, _LOOPS), "must be an integer from 1 to 5"),
    "timeout_minutes": (lambda value: _is_count(value, _MINUTES), "must be an integer from 1 to 1440"),
}
```

Notes for the implementer (they are not to be written as comments):
- `_reserved` checks `isinstance(name, str)` before `name in UNDECLARABLE_PHASE_NAMES`: a list is unhashable and `in` on a `frozenset` would raise.
- `_read_names` judges the list's type before anything else; only a well-typed list has its length and entries judged, and a too-long list still has its entries judged.
- `_read_table` returns `False` for a whole-table problem so that table's keys are not judged and it is not copied; `_key_problem` returns the first problem of one key in the rule order 1-7 of spec 3.5.
- `_VALUES` sits at the end of the module because it names the predicates defined above it.

- [ ] **Step 8: Run the tests to see them pass**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_read_flow.py`
Expected: PASS, 128 tests.

- [ ] **Step 9: Run the three gates**

Run:
```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green; `xarch check --strict` prints `OK: no violations`. A red existing test is a defect of this card's code: fix the code, never the test. Confirm nothing else imports the new module: `grep -rn "read_flow" unlit/ tests/ --include=*.py` lists only `read_flow.py` and `test_read_flow.py`.

- [ ] **Step 10: Commit**

```bash
HASH=$(git log -1 --format=%B -- docs/superpowers/plans/07-1-5-workflow-a-flow-ac2731bc.md | sed -n 's/^Plan-Hash: //p')
git add unlit/modules/workflow/domain/declaration.py unlit/modules/workflow/application/logic/read_flow.py \
        tests/modules/workflow/application/logic/test_read_flow.py
git commit -m "workflow: a flow's document is read" \
  -m "The records Flow and FlowStep, the limits and the names a flow is judged by in domain/declaration.py, and read_flow: one flow's document into a Flow, or every problem of its form. Nothing calls it yet." \
  -m "Plan-Hash: $HASH"
```

---

## Self-review against the spec

| Spec | Where |
|---|---|
| 3.1 constants, `FlowStep`, `Flow`, module docstring | Step 3; pinned by `test_the_names_a_flow_is_judged_by` |
| 3.2 pure, never raises, `None` exactly with problems, paths, `str(key)`, bool not int, the read flow's fields, the copy one level deep | Step 7; `test_read_flow_never_raises`, `test_a_flow_with_nothing_written`, `test_the_flow_is_a_copy`, `test_read_flow_refuses` (`verify 1`, `max_loops true`, `timeout_minutes false`, `a non-string key`) |
| 3.3 every row | `test_read_flow_refuses` rows "a list is not a table" … "step a list" |
| 3.4 the four rules and their order, `<n>` zero-based, unjudged own names in `steps` | `test_read_flow_refuses`, `test_a_name_the_binding_owns_is_refused`, `test_a_bookkeeping_name_is_refused_everywhere`; row "a capital name" writes `steps = ["x"]` with no table for `x` and gets no problem for it |
| 3.5 whole-table rules, no-kind and needs-after, key rules 1-7, every value type | `test_read_flow_refuses` rows from "a list as a step table" on, `test_each_kind_refuses_its_column`, `test_each_kind_takes_its_column`, `test_the_kind_comes_from_the_name_first` |
| 3.6 order | `test_every_problem_is_named_in_the_documents_order`, `test_the_tables_keep_the_documents_order`, `test_a_long_list_still_has_its_entries_judged` |
| 4 no exception | `test_read_flow_never_raises` |
| 5 what must not change | Global Constraints; Step 9's full suite and `grep` |
| 6 the test list | Step 5 holds every named test |
<!-- task-pipeline: validated -->
