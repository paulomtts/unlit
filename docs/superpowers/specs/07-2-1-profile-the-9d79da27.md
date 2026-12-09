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
