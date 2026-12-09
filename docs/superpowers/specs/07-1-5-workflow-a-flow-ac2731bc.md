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
