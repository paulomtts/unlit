# 07.2.1 profile: the workflow table

Card `9d79da27` (story S2, `faa91e53`). Parent design: `docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`
on the branch `m07-spec` (commit `320042c9`), below "the parent spec". Parent plan: Task 7 of
`docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md` on the same branch, below "the plan". Line numbers
cite the parent spec as `git show m07-spec:<path>` prints it.

## 1. What this card delivers

`profile` learns the two keys a repository writes to edit the `task` workflow, checks the part of them it can know,
and hands them on as given. It does not judge what an edit means: that is `workflow`'s (parent spec 9.1, lines
321-324).

```toml
[workflow.task]
remove = ["validate_plan"]

[[workflow.task.add]]
name = "second_review"
after = "review"
step = "run_suite"
```

After this card, `read_profile` on that document returns a `Profile` whose `task_remove` is `("validate_plan",)`,
whose `task_add` is the one table as given, and whose `as_document()` ends with
`"workflow": {"task": {"remove": ["validate_plan"], "add": [<the table>]}}`. `unlit profile check` prints it under
`data.profile.workflow.task`. A repository with no `[workflow]` table sees no change at all.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| The two keys, their accepts and defaults: `workflow.task.remove` a list of non-empty strings, `[]`; `workflow.task.add` a list of tables, `[]` | parent spec 9.1, table, lines 316-319 |
| `profile` checks only: `workflow` a table whose only key is `task`; `task` a table whose only keys are `remove` and `add`, each of its type. Nothing inside an `add` table is judged; the lists are handed on as they are | parent spec 9.1, lines 321-324 |
| `Setting` gains the rule `TableList` (`type = "list of tables"`); `SETTINGS` gains the two keys after the last one, so every existing problem keeps its place and `unlit profile explain` lists them | parent spec 9.1, lines 326-327 |
| `Profile` gains `task_remove`, `task_add` and the property `task_edits`; `as_document` gains `workflow` only when `task_edits` is not `None` | parent spec 9.1, lines 328-330 |
| The `workflow` keys come after the three `check` keys **[06]** | parent spec 12 row h, line 426 |
| No declaration, no difference: `Profile.as_document` has no new key for a profile without edits; the output of `unlit profile check` is today's | parent spec 1, lines 34-37; 10, lines 376-382; 13 question 11, line 446 |
| The only existing tests that turn are the pins of a table that grows: the count and list of `SETTINGS` and of `KEYS` under `tests/modules/profile/` and in `tests/acceptance/test_profile.py` | parent spec 10, lines 386-390 |
| Exact problem texts and their order | plan Task 7, Interfaces |
| Envelope, exit codes, every existing refusal text and help text are frozen; no `#` comments; docstrings state the contract | card rules; `CLAUDE.md` |

Row h of parent spec 12 holds in the code: `SETTINGS` ends with `check.commands`, `check.max_fixes`,
`check.protected` (`unlit/modules/profile/domain/settings.py:130-133`), and `read_profile` reads the `check` table last
(`unlit/modules/profile/application/logic/read_profile.py:28,40-42`). Nothing in this card differs from the landed code.

## 3. Observable behavior

### 3.1 The rule `TableList`

`unlit/modules/profile/domain/settings.py` gains a rule beside `TextList`, and the `Rule` union names it.

| Property | Value |
|---|---|
| `type` | `"list of tables"` |
| `accepts` | `"a list of tables"` |
| `holds(value)` | true exactly when `value` is a `list` and every item is a `collections.abc.Mapping`. The empty list holds. A tuple, a string, a mapping, a list holding a string, a number or a list, does not hold |

### 3.2 The two settings

Appended to `SETTINGS`, after `check.protected`, in this order:

| `name` | `rule` | `meaning` | `default` |
|---|---|---|---|
| `workflow.task.remove` | `TextList()` | `the phases of task this repository does not run` | `()` |
| `workflow.task.add` | `TableList()` | `the phases this repository adds to task` | `()` |

So `KEYS` gains, last:

- `Key("workflow.task.remove", "list of strings", "[]", "a list of non-empty strings", "the phases of task this repository does not run")`
- `Key("workflow.task.add", "list of tables", "[]", "a list of tables", "the phases this repository adds to task")`

`unlit profile explain` lists fourteen keys, these two last; `unlit profile explain workflow` lists exactly these two
(the lookup already matches by prefix; no change to `lookup.py`).

### 3.3 `Profile`

`unlit/modules/profile/domain/published.py`:

- `task_remove: tuple[str, ...] = ()` and `task_add: tuple[Mapping[str, object], ...] = ()`, after `check_protected`.
  Existing constructions that omit them keep working.
- `task_edits -> dict[str, object] | None`: `{"remove": list(task_remove), "add": list(task_add)}`, the tables the
  same mappings that were read, unchanged; `None` when both tuples are empty. Both keys are always present when it is
  not `None` (an edit with only `remove` has `"add": []`).
- `as_document()`: today's document, and when `task_edits` is not `None`, one more key `"workflow": {"task":
  task_edits}`, placed after `"check"`. When it is `None`, the document is exactly today's, key for key and in order.

### 3.4 `read_profile`

The `workflow` table is read with its own small function, as `_timeouts` is (plan Task 7, Step 3): `_TOP` and `_known`
derive names from the first two parts of a setting's name, which already gives `workflow` as a top-level key whose only
known key is `task`; the third level needs the new function.

Accepted: no `workflow` key; `workflow = {}`; `workflow.task = {}`; `remove` and `add` each present or absent; empty
lists. Each of these, without content, gives `task_edits is None`. A table inside `add` may hold anything TOML allows
(an empty table, unknown keys, a date): `profile` passes it on unjudged.

Problems, exact (key / message):

| Input | Problem |
|---|---|
| `workflow` is not a table (`workflow = 3`, `workflow = []`) | `workflow` / `must be a table` |
| a key under `workflow` other than `task` (`[workflow.integrate]`) | `workflow.<k>` / `is not a key of the profile` |
| `workflow.task` is not a table | `workflow.task` / `must be a table` |
| a key under `workflow.task` other than `remove` and `add` | `workflow.task.<k>` / `is not a key of the profile` |
| `remove` not a list of non-empty strings (`"x"`, `["a", ""]`, `[1]`) | `workflow.task.remove` / `must be a list of non-empty strings` |
| `add` not a list of tables (`{...}` written as one table, `["x"]`, `[{...}, 1]`, `"x"`) | `workflow.task.add` / `must be a list of tables` |

When `workflow` is not a table, nothing under it is reported. When `workflow.task` is not a table, neither value is
reported. A bad `remove` reports one problem however many items are bad. As today, every problem is reported at once,
in one `ProfileInvalid`, and nothing is returned.

Order (plan Task 7, Interfaces; parent spec 9.1 line 327 "every existing problem keeps its place"):

1. the unknown top-level keys, in the document's order (unchanged);
2. the table problems of `run`, `verify`, `harness`, `docs`, `check` (unchanged), **then** those of `workflow`: first
   `workflow` not a table or its unknown keys in the document's order, then `workflow.task` not a table or its unknown
   keys in the document's order;
3. the value problems in the order of the profile's keys (unchanged), **then** `workflow.task.remove`, then
   `workflow.task.add`.

The `read_profile` docstring states this order, naming the `workflow` and `workflow.task` tables after `check`.

### 3.5 `unlit profile check`

No change to the command, the controller, the service or `cli/`. Because the command prints `Profile.as_document()`:

- a file with `[workflow.task]` and `remove = ["validate_plan"]` prints `data.profile.workflow.task` as
  `{"remove": ["validate_plan"], "add": []}`, exit 0;
- a file with `workflow.task.remove = "x"` answers the `ProfileInvalid` envelope with the problem
  `{"key": "workflow.task.remove", "message": "must be a list of non-empty strings"}`, exit 1;
- a file without a `[workflow]` table prints no `workflow` key.

## 4. Tests

All in existing files; no file is created, so `xarch where` places nothing new. Each is written before its code and
seen to fail for the right reason; a pin of today's value passes on the untouched code. No test asserts on the wall
clock; nothing is skipped.

### 4.1 New tests

| Test | File | Tier, and why |
|---|---|---|
| `TableList` row in `test_a_rule_says_its_type_and_what_it_accepts` (`"list of tables"`, `"a list of tables"`) | `tests/modules/profile/domain/test_settings.py` | unit: a pure domain record |
| `test_table_list(value, held)`: `[]` held; `[{}]` held; `[{"a": 1}, {}]` held; `({},)` (tuple) refused; `{}` refused; `"x"` refused; `["x"]` refused; `[{}, 1]` refused; `[[]]` refused | same | unit: a pure predicate, a row per input class |
| `test_the_workflow_table_is_read_as_given` (code in plan Task 7, Step 1) | `tests/modules/profile/application/logic/test_read_profile.py` | unit: `read_profile` is a pure rule in `application/logic/` |
| `test_a_profile_with_no_edits_has_no_workflow_in_its_document` over `{}`, `{"workflow": {}}`, `{"workflow": {"task": {}}}`, `{"workflow": {"task": {"remove": [], "add": []}}}` | same | unit: the "no declaration, no difference" pin at the reader |
| `test_only_a_removal_has_an_empty_add` (`remove = ["a"]` gives `task_edits == {"remove": ["a"], "add": []}`) and its mirror `test_only_an_addition_has_an_empty_remove` | same | unit: both keys always present |
| `test_an_add_table_is_not_judged`: `add = [{}, {"colour": 1, "when": datetime.date(2026, 1, 1)}]` is accepted and `task_add` holds those mappings unchanged | same | unit: pins that `profile` judges nothing inside a table (parent spec 9.1, line 324) |
| `test_read_profile_refuses`: one row per problem of 3.4 (keys `workflow`, `workflow.integrate`, `workflow.task`, `workflow.task.colour`, `workflow.task.remove`, `workflow.task.add`) | same | unit: a refusal per row |
| `test_a_workflow_refusal_says_what_is_accepted(document, problems)`: exact `(key, message)` lists, one row per input class of 3.4's table, plus `workflow = 3` with a `task` inside reporting only `workflow`, and `workflow.task = 1` reporting only `workflow.task` | same | unit: exact messages, as `test_a_check_refusal_says_what_is_accepted` does for `check` |
| `test_the_problems_come_in_the_order_of_the_document_walk`: `_MANY_MISTAKES` gains `"workflow": {"zz": 1, "task": {"yy": 1, "remove": "x", "add": "x"}}`; the expected list gains `("workflow.zz", "is not a key of the profile")`, `("workflow.task.yy", "is not a key of the profile")` after `check.yy`, and `("workflow.task.remove", "must be a list of non-empty strings")`, `("workflow.task.add", "must be a list of tables")` after `check.protected` | same | unit: the order pin. This is a row added to the order test, which the card names; no existing expected entry moves |
| `test_workflow_not_a_table_comes_after_check`: `{"workflow": 1, "check": 2}` gives `check` then `workflow`, both `must be a table` | same | unit: table order across tables |
| `test_as_document_shows_the_workflow_table`: a `Profile` built with `task_remove=("a",)`, `task_add=({"name": "x"},)` has `document["workflow"] == {"task": {"remove": ["a"], "add": [{"name": "x"}]}}` and `list(document)` ends `"check", "workflow"` | `tests/modules/profile/domain/test_published.py` | unit: the record's own rendering |
| `test_profile` row: a file `[workflow.task]\nremove = ["validate_plan"]` with `profile check` prints `{"ok": true, "data": {"profile": {"workflow": {"task": {"remove": ["validate_plan"], "add": []}}}}}`, exit 0 | `tests/acceptance/test_profile.py` | acceptance: through the CLI and `bootstrap/`, as the card names |
| `test_profile` row: `[workflow.task]\nremove = "x"` gives `ProfileInvalid` with the problem `workflow.task.remove` / `must be a list of non-empty strings`, exit 1 | same | acceptance: as the card names |
| `test_a_profile_without_a_workflow_table_prints_none`: `profile check` on `VALID` has no `workflow` key in `data.profile` | same | acceptance: `_holds` matches a subset, so absence needs its own assertion; pins parent spec 13 question 11 |
| `test_profile` row: `profile explain workflow` lists exactly the two keys with their type, default, accepts and meaning | same | acceptance: the explain output for the new table |

### 4.2 Pins that turn

Each is read before it is touched, and only grows by the two new keys (parent spec 10, lines 386-390):

- `tests/modules/profile/domain/test_settings.py`: `test_the_settings_are_these_twelve_in_order`, renamed
  `test_the_settings_are_these_fourteen_in_order`, the two names appended.
- `tests/modules/profile/domain/test_published.py`: `test_every_key_is_listed_once` and
  `test_the_key_catalogue_is_this_table`, the two names and the two `Key`s of 3.2 appended.
- `tests/modules/profile/application/test_explain.py`: the `ALL` tuple, the two names appended.
- `tests/acceptance/test_profile.py`: `test_explaining_every_key_lists_the_keys`, whose last-three pin becomes the last
  five: `check.commands`, `check.max_fixes`, `check.protected`, `workflow.task.remove`, `workflow.task.add`.
- `tests/modules/profile/application/logic/test_read_profile.py`: the helper `_refused` of
  `test_a_refusal_says_exactly_what_the_catalogue_accepts` is a table keyed by rule class and raises `KeyError` for a
  rule it lacks; it gains `TableList: "x"` and the import. The card does not name it; it is extended, no assertion is
  weakened. The test then gains two parametrized cases by itself.

`test_as_document_has_every_key` does **not** turn. `test_a_default_satisfies_its_own_rule` gains two cases by itself
and passes (`list(())` is `[]`, which both rules hold). Any other red test means something is wrong: stop and say so.

## 5. Error paths and edge cases the planner must carry

1. A TOML array of tables (`[[workflow.task.add]]`) arrives from `tomllib` as a `list` of `dict`; an inline single
   table (`add = { name = "x" }`) arrives as a `dict` and is refused as `must be a list of tables`.
2. `remove` with duplicates or with names that are not phases is accepted here; `workflow` refuses it later (parent
   spec 6, line 199). No test here asserts a refusal for it.
3. A `Profile` that holds `add` tables is not hashable (its tuple holds `dict`s). Nothing hashes a `Profile` today;
   the planner must not add a `__hash__` or freeze the tables into another type, since the tables are handed on as
   given.
4. `as_document()` returns new lists each call; the tables inside are the mappings read.

## 6. Out of scope

- `runs`, `ProfileValues.task_edits`, the run settings and their recording: card 07.2.2 (plan Task 8).
- The `profile check` command asking `workflow` about the edits, and `cli/dependencies.py`'s `workflow_controller`:
  card 07.3.3 (plan Task 10). Until it lands, `profile check` prints any well-formed table as given; a table holding a
  TOML date or time cannot be printed by `cli/terminal.py`'s plain `json.dumps` and would end in a traceback. Judging
  the inside of a table is not `profile`'s (parent spec 9.1), so this card leaves it; card 07.3.3 refuses such a table
  before it is printed (plan Review Focus 1).
- Any file under `unlit/modules/workflow/`; `lookup.py`, `starter.py`, the controller, the service and
  `cli/commands/profile.py` need no change.
- `harness.timeouts.<phase>` for an added phase (parent spec 13 question 6); a flag for the workflow; edits of
  `integrate` or `repair`; a `[workflow]` table in this repository's `unlit.toml`; the README and docs (plan Task 12);
  `docs/roadmap.html`; `docs/project/engine-deviations.md` (the milestone's one deviation belongs with the work that
  changes a run).
- Nothing in `unlit/bootstrap/` and nothing under `tests/scenario/` changes.

## 7. Done when

- The tests of 4.1 pass, the pins of 4.2 have turned exactly as listed, and no other existing test changed.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green (with
  `TMPDIR=/home/mtts/.cache/ur-tmp`).
- One commit, `profile: the workflow table`, carrying the `Plan-Hash` trailer the workflow adds.

---

# 07.2.1 profile: the workflow table — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `profile` reads `[workflow.task]` (`remove`, a list of non-empty strings, and `add`, a list of tables),
checks only their shape, and hands them on unjudged in `Profile.task_remove`, `Profile.task_add`,
`Profile.task_edits` and, only when there is an edit, a `workflow` table at the end of `Profile.as_document()`.

**Architecture:** One new rule `TableList` beside `TextList` in `domain/settings.py`; two settings appended to
`SETTINGS` (so `KEYS` and `unlit profile explain` grow by themselves); two defaulted fields and a property on the
`Profile` record in `domain/published.py`; and `application/logic/read_profile.py` reads the `workflow` table and its
`task` table after `check`, with its problems placed after every problem read today. No change to the controller,
the service, `lookup.py`, `starter.py`, `cli/` or `bootstrap/`.

**Tech Stack:** Python 3.13, `uv`, `pytest`, `ruff`, `xarch`; TOML is parsed by `tomllib` in the existing adapter.

**Spec:** `docs/superpowers/specs/07-2-1-profile-the-9d79da27.md` (printed above, verbatim). Parent spec and plan are on
the branch `m07-spec`: `git show m07-spec:docs/superpowers/specs/2026-12-08-phase-07-workflow-in-profile-design.md`
and `git show m07-spec:docs/superpowers/plans/2026-12-08-phase-07-workflow-in-profile.md` (Task 7).

## Global Constraints

- The two keys, exactly: `workflow.task.remove`, rule `TextList()`, meaning `the phases of task this repository does not run`, default `()`; `workflow.task.add`, rule `TableList()`, meaning `the phases this repository adds to task`, default `()`; appended to `SETTINGS` after `check.protected`, in that order.
- `TableList`: `type = "list of tables"`, `accepts = "a list of tables"`, holds exactly a `list` whose every item is a `collections.abc.Mapping` (the empty list holds).
- Problem texts, exact: `workflow` / `must be a table`; `workflow.<k>` / `is not a key of the profile`; `workflow.task` / `must be a table`; `workflow.task.<k>` / `is not a key of the profile`; `workflow.task.remove` / `must be a list of non-empty strings`; `workflow.task.add` / `must be a list of tables`.
- Problem order: unknown top-level keys; table problems of `run`, `verify`, `harness`, `docs`, `check`, **then** `workflow`, **then** `workflow.task`; value problems in the order of the keys, `workflow.task.remove` then `workflow.task.add` last. No existing problem moves.
- No declaration, no difference: a profile with no edits has today's `as_document()`, key for key and in order; `unlit profile check` prints today's output for it.
- `profile` judges nothing inside an `add` table: the mappings read are the mappings handed on. No `__hash__`, no freezing of the tables into another type.
- Envelope, exit codes, every existing refusal text and help text are frozen.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay); docstrings state the contract only.
- Never loosen the profile, a guard, a gate or an existing test. Only these pins turn: the `SETTINGS`/`KEYS` lists in `test_settings.py`, `test_published.py`, `test_explain.py`'s `ALL`, and the last-three pin of `test_explaining_every_key_lists_the_keys`; `_refused` in `test_read_profile.py` is extended. Any other red test: stop and say so.
- No file is created. No test asserts on the wall clock; nothing is skipped.
- Gates, all green, with RAM temp: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- One commit: `profile: the workflow table` (the run's workflow adds the `Plan-Hash` trailer; do not write one).
- Process safety: never `pkill`/`killall`/`kill` by pattern; bound a stuck test with `timeout 600 ...`.

## Review Focus

1. **A real `[[workflow.task.add]]` file.** The TOML array-of-tables syntax (spec §1's example) must reach `profile check` as a list of tables and print back exactly as written. Pinned by the acceptance row `an array of tables is printed as written` (Step 9 e).
2. **One `add` table written inline** (`add = { name = "x" }`) arrives as a `dict`, not a list; it must be refused with `workflow.task.add` / `must be a list of tables`, not silently wrapped. Pinned in the unit table (Step 9) and by the acceptance row `one inline add table is refused` (Step 9 e).
3. **`remove` naming a phase twice, or a name that is no phase** must be accepted here (it is `workflow`'s to refuse later). Pinned by `test_remove_is_not_judged_against_the_phases` (Step 9).
4. **The document is a fresh copy, the tables are the ones read.** Mutating the lists of one `as_document()` must not change the next one, and the `add` entries must be the very mappings handed in. Pinned by `test_as_document_hands_on_the_tables_and_fresh_lists` (Step 5).
5. **Two bad values in `workflow.task` at once** (`remove = [""]`, `add = {}`) must both be reported, in one `ProfileInvalid`, `remove` first. Pinned by a row of `test_a_workflow_refusal_says_what_is_accepted` (Step 9).

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/profile/domain/settings.py` | Modify | the rule `TableList`, the `Rule` union, two settings appended to `SETTINGS` |
| `unlit/modules/profile/domain/published.py` | Modify | `Profile.task_remove`, `Profile.task_add`, `Profile.task_edits`, `as_document` gains `workflow` |
| `unlit/modules/profile/application/logic/read_profile.py` | Modify | read `workflow` and `workflow.task`, their problems in place, the docstring |
| `tests/modules/profile/domain/test_settings.py` | Modify | `TableList` rows, the settings pin grows to fourteen |
| `tests/modules/profile/domain/test_published.py` | Modify | the `workflow` document, the `KEYS` pins grow |
| `tests/modules/profile/application/test_explain.py` | Modify | `ALL` grows; a row for `workflow` |
| `tests/modules/profile/application/logic/test_read_profile.py` | Modify | the reading, the refusals, the order, `_refused` gains `TableList` |
| `tests/acceptance/test_profile.py` | Modify | the CLI rows and the last-five pin |

One task: the spec asks for one commit, and every piece is needed for the next one to be observable (a setting
without a reader fails `test_a_refusal_says_exactly_what_the_catalogue_accepts`). The task runs three small RED/GREEN
cycles before its single commit.

---

### Task 1: the `workflow` table of the profile

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py:57-87` (after `TextList`; the `Rule` union at line 87) and `:130-133` (end of `SETTINGS`)
- Modify: `unlit/modules/profile/domain/published.py:1-58`
- Modify: `unlit/modules/profile/application/logic/read_profile.py:1-68`
- Test: `tests/modules/profile/domain/test_settings.py`, `tests/modules/profile/domain/test_published.py`,
  `tests/modules/profile/application/test_explain.py`, `tests/modules/profile/application/logic/test_read_profile.py`,
  `tests/acceptance/test_profile.py`

**Interfaces:**
- Consumes: `TextList`, `Setting`, `SETTINGS` (`domain/settings.py`); `Profile`, `KEYS`, `Key`, `Problem`
  (`domain/published.py`); `_table`, `_known`, `_unknown`, `_value` (`read_profile.py`); `ProfileInvalid`.
- Produces (cards 07.2.2 and 07.3.3 rely on these names):
  - `unlit.modules.profile.domain.settings.TableList` with `type = "list of tables"`, `accepts = "a list of tables"`, `holds(value: object) -> bool`.
  - `Profile.task_remove: tuple[str, ...] = ()`, `Profile.task_add: tuple[Mapping[str, object], ...] = ()`.
  - `Profile.task_edits -> dict[str, object] | None`: `{"remove": list(task_remove), "add": list(task_add)}`, or `None` when both are empty.
  - `Profile.as_document()` ends `..., "check": {...}, "workflow": {"task": task_edits}` only when `task_edits is not None`.

All commands run from the worktree root,
`/home/mtts/Code/unlit/.claude/worktrees/m07/task-07-2-1-profile-the-9d79da27`.

#### Cycle A: the rule `TableList`

- [ ] **Step 1: Write the failing tests for `TableList`**

In `tests/modules/profile/domain/test_settings.py`, replace the import block at the top with (ruff's isort order puts
`TableList` before `Text`):

```python
import pytest

from unlit.modules.profile.domain.settings import (
    PHASES,
    SETTINGS,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableList,
    Text,
    TextList,
    Whole,
)
```

In `test_a_rule_says_its_type_and_what_it_accepts`, add this row after the `id="a list of paths"` row (the last one):

```python
    pytest.param(TableList(), "list of tables", "a list of tables", id="a list of tables"),
```

Add this test directly after `test_relative_path_list`:

```python
@pytest.mark.parametrize("value, held", [
    pytest.param([], True, id="an empty list is held"),
    pytest.param([{}], True, id="one empty table is held"),
    pytest.param([{"a": 1}, {}], True, id="tables with anything in them are held"),
    pytest.param(({},), False, id="a tuple is not a list"),
    pytest.param({}, False, id="one table not in a list is refused"),
    pytest.param("x", False, id="a string is refused"),
    pytest.param(["x"], False, id="a list holding a string is refused"),
    pytest.param([{}, 1], False, id="a number among the tables is refused"),
    pytest.param([[]], False, id="a list among the tables is refused"),
])
def test_table_list(value, held):
    assert TableList().holds(value) is held
```

- [ ] **Step 2: Run them and see them fail**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile/domain/test_settings.py -q`
Expected: collection error, `ImportError: cannot import name 'TableList' from 'unlit.modules.profile.domain.settings'`.

- [ ] **Step 3: Write `TableList`**

In `unlit/modules/profile/domain/settings.py`, add the import as the first line of the file:

```python
from collections.abc import Mapping
from dataclasses import dataclass
```

Add the class directly after `class TextList` (before `class RelativePath`):

```python
@dataclass(frozen=True)
class TableList:
    type = "list of tables"
    accepts = "a list of tables"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(isinstance(item, Mapping) for item in value)
```

Replace the `Rule` line with:

```python
Rule = Whole | Text | OneOf | TextList | RelativePath | RelativePathList | TableList
```

- [ ] **Step 4: Run them and see them pass**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile/domain/test_settings.py -q`
Expected: all pass (`test_the_settings_are_these_twelve_in_order` still passes: `SETTINGS` is untouched so far).

#### Cycle B: `Profile` holds the edits and shows them

- [ ] **Step 5: Write the failing tests for `Profile`**

In `tests/modules/profile/domain/test_published.py`, add after `test_as_document_shows_the_check_table`:

```python
def _profile(**edits) -> Profile:
    return Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans", **edits,
    )


def test_as_document_shows_the_workflow_table():
    document = _profile(task_remove=("a",), task_add=({"name": "x"},)).as_document()
    assert document["workflow"] == {"task": {"remove": ["a"], "add": [{"name": "x"}]}}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check", "workflow"]


def test_a_profile_without_edits_has_no_task_edits():
    profile = _profile()
    assert (profile.task_remove, profile.task_add, profile.task_edits) == ((), (), None)
    assert list(profile.as_document()) == ["version", "run", "verify", "harness", "docs", "check"]


def test_task_edits_always_has_both_keys():
    assert (_profile(task_remove=("a",)).task_edits, _profile(task_add=({},)).task_edits) == (
        {"remove": ["a"], "add": []}, {"remove": [], "add": [{}]},
    )


def test_as_document_hands_on_the_tables_and_fresh_lists():
    table = {"name": "x"}
    profile = _profile(task_add=(table,))
    first = profile.as_document()["workflow"]["task"]
    first["add"].append({"name": "y"})
    first["remove"].append("z")
    again = profile.as_document()["workflow"]["task"]
    assert (again, again["add"][0] is table) == ({"remove": [], "add": [{"name": "x"}]}, True)
```

- [ ] **Step 6: Run them and see them fail**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile/domain/test_published.py -q`
Expected: the four new tests FAIL with `TypeError: Profile.__init__() got an unexpected keyword argument 'task_remove'`
(or `'task_add'`), and `test_a_profile_without_edits_has_no_task_edits` with
`AttributeError: 'Profile' object has no attribute 'task_remove'`; the existing tests pass.

- [ ] **Step 7: Write the fields, the property and the document**

Replace the whole of `unlit/modules/profile/domain/published.py` with:

```python
from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)


@dataclass(frozen=True)
class Problem:
    key: str
    message: str


@dataclass(frozen=True)
class Key:
    name: str
    type: str
    default: str
    accepts: str
    meaning: str


KEYS: tuple[Key, ...] = tuple(
    Key(setting.name, setting.type, setting.shown_default, setting.accepts, setting.meaning) for setting in SETTINGS
)


@dataclass(frozen=True)
class Profile:
    version: int
    base_branch: str | None
    max_concurrent: int
    isolation: str
    verify_commands: tuple[str, ...]
    harness_timeout: int | None
    harness_timeouts: tuple[tuple[str, int], ...]
    specs_dir: str
    plans_dir: str
    check_commands: tuple[str, ...] = ()
    check_max_fixes: int = 2
    check_protected: tuple[str, ...] = ()
    task_remove: tuple[str, ...] = ()
    task_add: tuple[Mapping[str, object], ...] = ()

    @property
    def task_edits(self) -> dict[str, object] | None:
        """The edits of the task workflow this profile declares, as `{"remove": [...], "add": [...]}`, both keys always
        present and the `add` entries the very mappings the profile holds; `None` when it declares none."""
        if not self.task_remove and not self.task_add:
            return None
        return {"remove": list(self.task_remove), "add": list(self.task_add)}

    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `workflow` table, `{"task":
        task_edits}`, comes after `check` only when `task_edits` is not `None`."""
        document: dict[str, object] = {
            "version": self.version,
            "run": {"base_branch": self.base_branch, "max_concurrent": self.max_concurrent, "isolation": self.isolation},
            "verify": {"commands": list(self.verify_commands)},
            "harness": {"timeout": self.harness_timeout, "timeouts": dict(self.harness_timeouts)},
            "docs": {"specs": self.specs_dir, "plans": self.plans_dir},
            "check": {
                "commands": list(self.check_commands),
                "max_fixes": self.check_max_fixes,
                "protected": list(self.check_protected),
            },
        }
        edits = self.task_edits
        if edits is not None:
            document["workflow"] = {"task": edits}
        return document
```

- [ ] **Step 8: Run them and see them pass**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile/domain/test_published.py -q`
Expected: all pass, `test_as_document_has_every_key` unchanged and green.

#### Cycle C: the two settings, their reading, and the CLI

- [ ] **Step 9: Write the failing tests: the turned pins and the reading**

(a) `tests/modules/profile/domain/test_settings.py`: replace `test_the_settings_are_these_twelve_in_order` with:

```python
def test_the_settings_are_these_fourteen_in_order():
    assert [s.name for s in SETTINGS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "workflow.task.remove", "workflow.task.add",
    ]
```

(b) `tests/modules/profile/domain/test_published.py`: replace `test_every_key_is_listed_once` with:

```python
def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "workflow.task.remove", "workflow.task.add",
    ]
```

and in `test_the_key_catalogue_is_this_table`, append after the `Key("check.protected", ...)` entry (before the closing
`)`):

```python
        Key("workflow.task.remove", "list of strings", "[]", "a list of non-empty strings",
            "the phases of task this repository does not run"),
        Key("workflow.task.add", "list of tables", "[]", "a list of tables", "the phases this repository adds to task"),
```

(c) `tests/modules/profile/application/test_explain.py`: replace `ALL` with:

```python
ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
       "workflow.task.remove", "workflow.task.add")
```

and add this row as the last row of `test_the_keys_asked_for_are_explained`:

```python
    pytest.param("workflow", ["workflow.task.remove", "workflow.task.add"], id="the workflow table explains its two keys"),
```

(d) `tests/modules/profile/application/logic/test_read_profile.py`:

Replace the import block at the top with:

```python
import datetime

import pytest

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASES, Profile
from unlit.modules.profile.domain.settings import (
    SETTINGS,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableList,
    Text,
    TextList,
    Whole,
)
```

Add these tests directly after `test_the_check_table_is_read`:

```python
def test_the_workflow_table_is_read_as_given():
    add = {"name": "x", "after": "verify", "step": "run_suite"}
    profile = read_profile({"workflow": {"task": {"remove": ["validate_plan"], "add": [add]}}})
    assert (profile.task_remove, profile.task_add) == (("validate_plan",), (add,))
    assert profile.task_edits == {"remove": ["validate_plan"], "add": [add]}
    assert profile.as_document()["workflow"] == {"task": profile.task_edits}


@pytest.mark.parametrize("document", [
    pytest.param({}, id="no workflow table"),
    pytest.param({"workflow": {}}, id="an empty workflow table"),
    pytest.param({"workflow": {"task": {}}}, id="an empty task table"),
    pytest.param({"workflow": {"task": {"remove": [], "add": []}}}, id="two empty lists"),
])
def test_a_profile_with_no_edits_has_no_workflow_in_its_document(document):
    profile = read_profile(document)
    assert (profile.task_edits, "workflow" in profile.as_document()) == (None, False)


def test_only_a_removal_has_an_empty_add():
    assert read_profile({"workflow": {"task": {"remove": ["a"]}}}).task_edits == {"remove": ["a"], "add": []}


def test_only_an_addition_has_an_empty_remove():
    assert read_profile({"workflow": {"task": {"add": [{"name": "x"}]}}}).task_edits == {"remove": [], "add": [{"name": "x"}]}


def test_an_add_table_is_not_judged():
    empty, odd = {}, {"colour": 1, "when": datetime.date(2026, 1, 1)}
    profile = read_profile({"workflow": {"task": {"add": [empty, odd]}}})
    assert (len(profile.task_add), profile.task_add[0] is empty, profile.task_add[1] is odd) == (2, True, True)


def test_remove_is_not_judged_against_the_phases():
    profile = read_profile({"workflow": {"task": {"remove": ["validate_plan", "validate_plan", "nope"]}}})
    assert profile.task_remove == ("validate_plan", "validate_plan", "nope")
```

Add these rows at the end of the table of `test_read_profile_refuses` (after the
`id="a misspelled phase and another mistake are both reported"` row):

```python
    pytest.param({"workflow": 3}, ["workflow"], id="a number where the workflow table belongs is refused"),
    pytest.param({"workflow": {"integrate": {}}}, ["workflow.integrate"], id="a workflow other than task is refused"),
    pytest.param({"workflow": {"task": 1}}, ["workflow.task"], id="a number where the task table belongs is refused"),
    pytest.param({"workflow": {"task": {"colour": 1}}}, ["workflow.task.colour"], id="an unknown key of task is refused"),
    pytest.param({"workflow": {"task": {"remove": "x"}}}, ["workflow.task.remove"], id="one removal not in a list is refused"),
    pytest.param({"workflow": {"task": {"add": {"name": "x"}}}}, ["workflow.task.add"], id="one addition not in a list is refused"),
```

Add these constants and the test directly after `test_check_not_a_table_comes_after_docs`:

```python
_NOT_A_KEY = "is not a key of the profile"
_NOT_A_TEXT_LIST = "must be a list of non-empty strings"
_NOT_A_TABLE_LIST = "must be a list of tables"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"workflow": 3}, [("workflow", "must be a table")], id="a number is not the workflow table"),
    pytest.param({"workflow": []}, [("workflow", "must be a table")], id="a list is not the workflow table"),
    pytest.param({"workflow": [{"task": {"remove": "x"}}]}, [("workflow", "must be a table")],
                 id="nothing under a workflow that is not a table is reported"),
    pytest.param({"workflow": {"integrate": {}}}, [("workflow.integrate", _NOT_A_KEY)], id="a workflow other than task"),
    pytest.param({"workflow": {"b": 1, "task": {}, "a": 2}}, [("workflow.b", _NOT_A_KEY), ("workflow.a", _NOT_A_KEY)],
                 id="unknown workflow keys in the document's order"),
    pytest.param({"workflow": {"task": 1}}, [("workflow.task", "must be a table")], id="a number is not the task table"),
    pytest.param({"workflow": {"task": [{"remove": "x", "add": "x"}]}}, [("workflow.task", "must be a table")],
                 id="neither value under a task that is not a table is reported"),
    pytest.param({"workflow": {"task": {"colour": 1}}}, [("workflow.task.colour", _NOT_A_KEY)], id="an unknown key of task"),
    pytest.param({"workflow": {"task": {"zz": 1, "remove": [], "yy": 2}}},
                 [("workflow.task.zz", _NOT_A_KEY), ("workflow.task.yy", _NOT_A_KEY)],
                 id="unknown task keys in the document's order"),
    pytest.param({"workflow": {"task": {"remove": "x"}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="one removal not in a list"),
    pytest.param({"workflow": {"task": {"remove": ["a", ""]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="an empty removal"),
    pytest.param({"workflow": {"task": {"remove": [1]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="a number among the removals"),
    pytest.param({"workflow": {"task": {"remove": ["", 1, ["a"]]}}}, [("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="many bad removals give one problem"),
    pytest.param({"workflow": {"task": {"add": {"name": "x"}}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="one addition written as a single table"),
    pytest.param({"workflow": {"task": {"add": ["x"]}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="a string among the additions"),
    pytest.param({"workflow": {"task": {"add": [{}, 1]}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="a number among the additions"),
    pytest.param({"workflow": {"task": {"add": "x"}}}, [("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="one addition written as a string"),
    pytest.param({"workflow": {"task": {"add": {}, "remove": [""]}}},
                 [("workflow.task.remove", _NOT_A_TEXT_LIST), ("workflow.task.add", _NOT_A_TABLE_LIST)],
                 id="both bad values are reported, remove first"),
])
def test_a_workflow_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_workflow_not_a_table_comes_after_check():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "check": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("check", "must be a table"), ("workflow", "must be a table")]
```

Replace `_MANY_MISTAKES` with (one key added, first, so the document's order is not what puts `workflow` last):

```python
_MANY_MISTAKES = {
    "workflow": {"zz": 1, "task": {"yy": 1, "remove": "x", "add": "x"}},
    "check": {"protected": ["../x"], "max_fixes": 0, "commands": [""], "yy": 1},
    "docs": {"plans": "", "specs": "/x", "zzz": 1},
    "harness": {"timeouts": {"bad": 1, "review": 5, "also": 2, "plan": 0, "implement": 60}, "timeout": 3, "q": 1},
    "verify": {"commands": [1], "x": 2},
    "run": {"isolation": "q", "max_concurrent": -1, "base_branch": 5, "w": 1},
    "version": "1",
    "top": 1,
    "alpha": 2,
}
```

In `test_the_problems_come_in_the_order_of_the_document_walk`, add two entries after
`("check.yy", "is not a key of the profile"),`:

```python
        ("workflow.zz", "is not a key of the profile"),
        ("workflow.task.yy", "is not a key of the profile"),
```

and two after the last entry, `("check.protected", "must be a list of non-empty relative paths with no `..` part"),`:

```python
        ("workflow.task.remove", "must be a list of non-empty strings"),
        ("workflow.task.add", "must be a list of tables"),
```

No other entry of that list changes.

Replace `_refused` with:

```python
def _refused(setting: Setting) -> object:
    return {
        Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs", RelativePathList: ["/abs"], TableList: "x",
    }[type(setting.rule)]
```

(e) `tests/acceptance/test_profile.py`: add these constants after `OUT_OF_RANGE`:

```python
REMOVED = 'version = 1\n\n[workflow.task]\nremove = ["validate_plan"]\n'
BAD_REMOVAL = 'version = 1\n\n[workflow.task]\nremove = "x"\n'
EDITED = (
    'version = 1\n\n[workflow.task]\nremove = ["validate_plan"]\n\n'
    '[[workflow.task.add]]\nname = "second_review"\nafter = "review"\nstep = "run_suite"\n'
)
INLINE_ADD = 'version = 1\n\n[workflow.task]\nadd = { name = "x" }\n'
```

Add these rows at the end of the table of `test_profile` (after the
`id="a check table out of range fails the check"` row):

```python
    pytest.param(REMOVED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {"task": {"remove": ["validate_plan"], "add": []}}}}},
                 id="a removal is printed under the workflow table"),
    pytest.param(BAD_REMOVAL, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.remove", "message": "must be a list of non-empty strings"}]}},
                 id="a removal not in a list fails the check"),
    pytest.param(EDITED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {"task": {
                     "remove": ["validate_plan"],
                     "add": [{"name": "second_review", "after": "review", "step": "run_suite"}]}}}}},
                 id="an array of tables is printed as written"),
    pytest.param(INLINE_ADD, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.add", "message": "must be a list of tables"}]}},
                 id="one inline add table is refused"),
    pytest.param(VALID, ["profile", "explain", "workflow"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "workflow.task.remove", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the phases of task this repository does not run"},
                     {"name": "workflow.task.add", "type": "list of tables", "default": "[]",
                      "accepts": "a list of tables", "meaning": "the phases this repository adds to task"},
                 ]}},
                 id="explaining workflow lists and explains its two keys"),
```

Replace the last line of `test_explaining_every_key_lists_the_keys` with:

```python
    assert [key["name"] for key in document["data"]["keys"]][-5:] == [
        "check.commands", "check.max_fixes", "check.protected", "workflow.task.remove", "workflow.task.add",
    ]
```

Add after `test_explaining_every_key_lists_the_keys`:

```python
def test_a_profile_without_a_workflow_table_prints_none(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(VALID, encoding="utf-8")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    document = json.loads(result.stdout)
    assert (result.exit_code, "workflow" in document["data"]["profile"]) == (0, False)
```

- [ ] **Step 10: Run them and see them fail for the right reason**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile tests/acceptance/test_profile.py -q`
Expected failures, and only these:
- `test_the_settings_are_these_fourteen_in_order`, `test_every_key_is_listed_once`, `test_the_key_catalogue_is_this_table`: the lists lack the two keys.
- `test_explain` rows (the `ALL` tuple in `Unknown(...)`) and `test_the_keys_asked_for_are_explained[no key explains them all]`, `[the workflow table explains its two keys]`.
- every new `test_read_profile.py` test and row that gives a `workflow` key, and `test_the_problems_come_in_the_order_of_the_document_walk`: the reader does not know `workflow` yet, so it answers `ProfileInvalid` with `workflow` / `is not a key of the profile` (the rows that expect another problem see that one instead; those that expect a profile see the exception). The empty-document row of `test_a_profile_with_no_edits_has_no_workflow_in_its_document`, and the `test_read_profile_refuses` row `a number where the workflow table belongs is refused`, already pass: `workflow` is refused today under that same key.
- in `tests/acceptance/test_profile.py`: the four `workflow` file rows (`ProfileInvalid` with `workflow` / `is not a key of the profile`, so `_holds` is false), `explaining workflow lists and explains its two keys` (`UnknownKey`, exit 1), and `test_explaining_every_key_lists_the_keys` (the last five names). `test_a_profile_without_a_workflow_table_prints_none` passes: it pins today's behaviour.
`test_a_refusal_says_exactly_what_the_catalogue_accepts` has no workflow case yet (`SETTINGS` is untouched) and passes.

- [ ] **Step 11: Write the settings and the reading**

(a) In `unlit/modules/profile/domain/settings.py`, append two entries at the end of `SETTINGS`, after the
`check.protected` line:

```python
    Setting("check.protected", RelativePathList(), "what the fixer may not change", default=()),
    Setting("workflow.task.remove", TextList(), "the phases of task this repository does not run", default=()),
    Setting("workflow.task.add", TableList(), "the phases this repository adds to task", default=()),
)
```

(b) Replace the whole of `unlit/modules/profile/application/logic/read_profile.py` with the code below. `_known` now
derives a table's known keys from every setting under it, at any depth (`run` gives `base_branch`, `max_concurrent`,
`isolation` as before; `harness` gives `timeout`, `timeouts` as before; `workflow` gives `task`; `workflow.task` gives
`remove`, `add`), and `_table` looks a table up by the last part of its dotted name, so `workflow.task` is read with the
same two functions as every other table. Nothing they return for today's tables changes.

```python
from collections.abc import Mapping

from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASE_KEY, Problem, Profile
from unlit.modules.profile.domain.settings import PHASES, SETTINGS, Setting

_BY_NAME = {setting.name: setting for setting in SETTINGS}
_PHASE_PREFIX = PHASE_KEY.removesuffix("<phase>")
_TOP = tuple(dict.fromkeys(name.split(".")[0] for name in _BY_NAME))

_Found = tuple[object, tuple[Problem, ...]]
_Table = tuple[Mapping[str, object], tuple[Problem, ...]]


def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default. Refuses with `ProfileInvalid`, naming
    every problem at once, when the document holds a key the profile does not have, a table that is not one, a value its
    setting does not accept, or a time limit under a name that is not a phase. The problems come in this order: the
    unknown top-level keys, in the document's order; then, for each of the tables run, verify, harness, docs, check,
    workflow and workflow.task in that order, that it is not a table or its unknown keys, in the document's order, a
    table under one that is not a table being neither read nor reported; then the values, in the order of the keys of
    the profile, those of harness.timeouts being first the names that are not phases and then the values of the phases,
    both in the document's order. The tables of workflow.task.add are handed on as they are, unjudged."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
    workflow, workflow_table = _table(document, "workflow")
    task, task_table = _table(workflow, "workflow.task")
    version, version_problems = _value(document, "version")
    base_branch, base_branch_problems = _value(run, "run.base_branch")
    max_concurrent, max_concurrent_problems = _value(run, "run.max_concurrent")
    isolation, isolation_problems = _value(run, "run.isolation")
    commands, commands_problems = _value(verify, "verify.commands")
    timeout, timeout_problems = _value(harness, "harness.timeout")
    timeouts, timeouts_problems = _timeouts(harness)
    specs, specs_problems = _value(docs, "docs.specs")
    plans, plans_problems = _value(docs, "docs.plans")
    checkers, checkers_problems = _value(check, "check.commands")
    max_fixes, max_fixes_problems = _value(check, "check.max_fixes")
    protected, protected_problems = _value(check, "check.protected")
    remove, remove_problems = _value(task, "workflow.task.remove")
    add, add_problems = _value(task, "workflow.task.add")
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *workflow_table, *task_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems, *remove_problems, *add_problems,
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
        task_remove=tuple(remove), task_add=tuple(add),
    )


def _known(table: str) -> tuple[str, ...]:
    prefix = table + "."
    return tuple(dict.fromkeys(name.removeprefix(prefix).split(".")[0] for name in _BY_NAME if name.startswith(prefix)))


def _table(document: Mapping[str, object], name: str) -> _Table:
    value = document.get(name.rpartition(".")[2], {})
    if not isinstance(value, Mapping):
        return {}, (Problem(name, "must be a table"),)
    return value, _unknown(value, _known(name), name + ".")


def _unknown(table: Mapping[str, object], known: tuple[str, ...], prefix: str) -> tuple[Problem, ...]:
    return tuple(Problem(prefix + name, "is not a key of the profile") for name in table if name not in known)


def _value(table: Mapping[str, object], key: str) -> _Found:
    return _read(table, key.rpartition(".")[2], key, _BY_NAME[key])


def _read(table: Mapping[str, object], name: str, path: str, setting: Setting) -> _Found:
    if name not in table:
        return setting.default, ()
    if setting.rule.holds(table[name]):
        return table[name], ()
    return setting.default, (Problem(path, "must be " + setting.accepts),)


def _timeouts(harness: Mapping[str, object]) -> tuple[tuple[tuple[str, int], ...], tuple[Problem, ...]]:
    raw = harness.get("timeouts", {})
    if not isinstance(raw, Mapping):
        return (), (Problem("harness.timeouts", "must be a table of phase name to seconds"),)
    strangers = tuple(
        Problem(_PHASE_PREFIX + name, f"is not a phase; the phases are {', '.join(PHASES)}") for name in raw if name not in PHASES
    )
    found = {name: _read(raw, name, _PHASE_PREFIX + name, _BY_NAME[PHASE_KEY]) for name in raw if name in PHASES}
    seconds = tuple(sorted((name, value) for name, (value, _) in found.items() if isinstance(value, int)))
    return seconds, (*strangers, *(problem for _, problems in found.values() for problem in problems))
```

The only differences from today's file: the docstring; the two `_table` calls for `workflow`; the two `_value` calls
for `remove` and `add`; `*workflow_table, *task_table` and `*remove_problems, *add_problems` in `problems`;
`task_remove=` and `task_add=` in `Profile(...)`; the bodies of `_known` and the lookup line of `_table`.

- [ ] **Step 12: Run them and see them pass**

Run: `TMPDIR=/home/mtts/.cache/ur-tmp uv run pytest tests/modules/profile tests/acceptance/test_profile.py -q`
Expected: all pass, including the two new parametrized cases of `test_a_refusal_says_exactly_what_the_catalogue_accepts`
(`workflow.task.remove`, `workflow.task.add`) and of `test_a_default_satisfies_its_own_rule`. If any other test is red,
stop and say so: no other test may turn.

#### Gates and commit

- [ ] **Step 13: Run the three gates**

```bash
TMPDIR=/home/mtts/.cache/ur-tmp timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. `ruff check` may ask for the import order of Steps 1 and 9 (`TableList` sits between `Setting`
and `Text`); `xarch check --strict` may flag nothing new, since no file is created and `collections.abc` is the
standard library. Fix any finding by its `fix:` line; never loosen a rule.

Check that only the expected files changed:

```bash
git status --short
```

Expected: ` M` on exactly the eight files of the File Structure table, plus the untracked spec and this plan (which the
workflow commits; leave them alone).

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/profile/domain/settings.py unlit/modules/profile/domain/published.py \
  unlit/modules/profile/application/logic/read_profile.py \
  tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/test_explain.py tests/modules/profile/application/logic/test_read_profile.py \
  tests/acceptance/test_profile.py
git commit -m "profile: the workflow table"
```

---

## Self-review against the spec

- **§1 delivery** (`task_remove`, `task_add`, `as_document` ends with `workflow`, `profile check` prints it, no
  `[workflow]` means no change): Steps 5-8, 9, 11.
- **§3.1 `TableList`**: Steps 1-4 (type, accepts, every input class of the spec's table, plus `[[]]`).
- **§3.2 the two settings, `KEYS`, `explain`, `explain workflow`**: Steps 9 (a, b, c, e), 11 (a).
- **§3.3 `Profile`**: Step 7; both keys always present (`test_task_edits_always_has_both_keys`), order of keys
  (`test_as_document_shows_the_workflow_table`), unchanged document without edits
  (`test_a_profile_without_edits_has_no_task_edits`, `test_as_document_has_every_key` untouched).
- **§3.4 `read_profile`**: accepted inputs (`test_a_profile_with_no_edits_has_no_workflow_in_its_document`,
  `test_an_add_table_is_not_judged`), every problem and its exact text, nothing under a non-table reported, one problem
  for many bad items (`test_a_workflow_refusal_says_what_is_accepted`), the order
  (`test_the_problems_come_in_the_order_of_the_document_walk`, `test_workflow_not_a_table_comes_after_check`), the
  docstring (Step 11 b). The spec suggests "its own small function, as `_timeouts` is" for the third level; the plan
  instead lets `_known` and `_table` take a dotted name, which reads `workflow.task` with the same two functions and
  gives the same problems, texts and order the spec demands. Nothing they return for the existing tables changes,
  and the existing order and refusal tests pin that.
- **§3.5 the CLI**: Step 9 (e) (print, refuse, absent), green at Step 12.
- **§4.1 every new test**: all present by the spec's names; the spec's "`workflow = 3` with a `task` inside" (which a
  number cannot hold) is written as a list holding a `task` table, `{"workflow": [{"task": {...}}]}`, and
  "`workflow.task = 1` reporting only `workflow.task`" adds a list holding `remove` and `add`, so the row shows that
  neither value is read.
- **§4.2 pins that turn**: Step 9 (a)-(e); `test_as_document_has_every_key` untouched.
- **§5 edge cases**: 1 (array of tables / inline table) Step 9 (d, e); 2 (`remove` duplicates and non-phases)
  `test_remove_is_not_judged_against_the_phases`; 3 (no `__hash__`, no freezing) Step 7 adds neither; 4 (new lists,
  same mappings) `test_as_document_hands_on_the_tables_and_fresh_lists`.
- **§6 out of scope**: nothing in `runs`, `workflow`, `cli/`, `bootstrap/`, `lookup.py`, `starter.py`, docs.
- **§7 done when**: Steps 13-14.
<!-- task-pipeline: validated -->
