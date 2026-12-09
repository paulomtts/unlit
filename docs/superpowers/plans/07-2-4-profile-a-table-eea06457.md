<!-- The spec this plan implements, prepended in full; the plan follows the line after it. -->

# 07.2.4 profile: a table of flows

Card `eea06457` (story S2, `faa91e53`), a follow-up of the built 07.2.1 (`9d79da27`, HEAD `393371ee`).

- **The spec**: `docs/superpowers/specs/2026-12-08-phase-07-revised-design.md` at commit `2820681f` (branch
  `docs/repository-roles-spec`), read with `git show 2820681f:<path>`. Line numbers below are of that print.
- **The plan**: `docs/superpowers/plans/2026-12-08-phase-07-revised.md` at the same commit; this card is its section
  "07.2.4 profile: a table of flows", lines 455-487. Its "Global Constraints" (lines 40-55) and "Review Focus"
  (lines 57-72) bind this card.
- The first design (`m07-spec`, `320042c9`) is background only.

All source paths below are under `unlit/modules/profile/` unless written in full.

## 1. What this card delivers

`profile` reads `[workflow]` as a table of **flows**, each a table of up to four keys, and hands each flow on as the
file wrote it. It judges the form only: the flow's name, its keys, the type of each value, `steps` with `remove`, and
the form of every `prompt` path inside a step table. It judges nothing else inside a step table: that is `workflow`'s
(card 07.1.5).

```toml
[workflow.quick]
remove = ["spec", "validate_spec", "plan", "validate_plan"]

[workflow.task]
verify = false

[workflow.task.step.changelog]
after  = "review"
prompt = ".unlit/prompts/changelog.md"
blocks = false
```

After this card, `read_profile` on that document returns a `Profile` whose `flows` is
`(("quick", {"name": "quick", "remove": [...]}), ("task", {"name": "task", "verify": False, "step": {"changelog":
{...}}}))`, whose `task_edits` is the second document, and whose `as_document()` ends with
`"workflow": {"quick": {"remove": [...]}, "task": {"verify": False, "step": {...}}}`. A repository with no
`[workflow]` table sees no change at all.

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Every table under `[workflow]` is a flow; `task` is the one a run uses unless told otherwise | spec 3, lines 74-77 |
| A flow's four keys: `steps` (a list of step names), `remove` (a list of built-in step names, default `[]`), `verify` (a boolean, default `true`), `step` (a table of step tables, default none). The default of `steps` is the seven built-in steps | spec 3.1, table, lines 81-86 |
| `steps` or `remove`, never both | spec 3.1, line 88 |
| A flow's name: 1 to 40 characters of `a-z`, `0-9`, `_`, starting with a letter; not `integrate` or `repair` | spec 3.1, line 90 |
| A flow stands alone: `[workflow.quick]` takes nothing from `[workflow.task]` | spec 3.1, line 91 |
| A step's `prompt` is a path of a file inside the repository | spec 3.2, line 100 |
| A malformed prompt is a problem under `workflow.<flow>.step.<name>.prompt`: not a string or blank, `must be a path`; absolute or a part `..`, `must be a relative path with no '..' part`. The other five rows of that table are card 07.2.5's | spec 5 point 5, lines 177-187 |
| `Profile.task_edits` stays the document of the flow `task`; `Profile.flows` holds every flow by name | spec 9, lines 349-350 |
| No declaration, no difference: with no `[workflow]` table, `Profile.as_document` and the output of `unlit profile check` are today's | spec 11, lines 374-378; card footer |
| The built cards are changed only by their follow-ups; the tests that turn are the pins of `SETTINGS`, `KEYS` and the `workflow` rows 07.2.1 wrote; any other red test means something is wrong | spec 11, lines 379-383; plan, Global Constraints, lines 44-47 |
| The settings, the `Profile` fields, the `read_profile` messages, `prompt_path_problem`, `prompt_keys`, the test names, the commit message | plan 07.2.4, lines 455-487 |
| A value that is `None`, empty or its default is left out of `Profile.as_document` and the document `profile` hands on | plan, Global Constraints, lines 52-53 (read with section 3.4 below) |
| No `#` comments; docstrings state the contract only; frozen envelope, exit codes and every existing refusal and help text | `CLAUDE.md`; card footer |

Where the code and these texts disagree, the code wins. Checked against HEAD: `TableList`, `task_remove`, `task_add`,
`task_edits` and the `workflow`/`workflow.task` reading are as the plan says
(`domain/settings.py:65-71,144-145`, `domain/published.py:44-73`, `application/logic/read_profile.py:29-30,43-58`).
Nothing outside `profile` reads `task_edits`, `task_remove` or `task_add`; the only outside reader of `Profile` is
`unlit/cli/commands/profile.py:40` (`as_document`).

## 3. Observable behavior

### 3.1 Two new rules, one deleted

In `domain/settings.py`, beside `TextList`; the `Rule` union names both and no longer names `TableList`, which is
deleted with its tests.

| Rule | `type` | `accepts` | `holds(value)` is true exactly when |
|---|---|---|---|
| `Flag` | `"boolean"` | `"a boolean"` | `value` is a `bool`. `1`, `0`, `"true"`, `None` do not hold |
| `TableOfTables` | `"table of tables"` | `"a table of tables"` | `value` is a `collections.abc.Mapping` and every value in it is a `Mapping`. The empty mapping holds. A list, a string, a mapping holding a number, a string or a list does not |

### 3.2 The settings

`workflow.task.remove` and `workflow.task.add` are replaced, at the end of `SETTINGS`, by four, in this order:

| `name` | `rule` | `default` | shown default | `meaning` |
|---|---|---|---|---|
| `workflow.<flow>.steps` | `TextList()` | `("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")` | `[explore, spec, validate_spec, plan, validate_plan, implement, review]` | `the steps that do the work of a flow, in order` |
| `workflow.<flow>.remove` | `TextList()` | `()` | `[]` | `the built-in steps a flow does not run` |
| `workflow.<flow>.verify` | `Flag()` | `True` | `true` | `whether the verification suite runs on a flow's subtasks` |
| `workflow.<flow>.step` | `TableOfTables()` | `MappingProxyType({})` | `{}` | `what a flow's own steps are, and what changes of its built-in ones` |

- None of the four has `per`: their `type` and `accepts` are the rule's own. `harness.timeouts.<phase>` stays the only
  setting with `per` (pinned by `test_only_the_per_phase_setting_names_phases`, which does not turn), so `PHASE_KEY`
  is unchanged.
- Every default is not `None` and holds its own rule (pinned by `test_a_setting_without_a_default_says_what_is_shown_instead`
  and `test_a_default_satisfies_its_own_rule`, which do not turn). The default of `step` is an immutable empty mapping.
- `Setting.shown_default` gains two cases, so the catalogue reads as TOML: a `bool` default is shown `true`/`false`,
  a `Mapping` default `{}` (an empty one; no default holds a non-empty mapping). Every existing shown default is
  unchanged.
- The defaults are the catalogue's: `read_profile` never adds a default to a flow's document (3.4).
- `KEYS` follows `SETTINGS`, so it ends with the four `Key`s of this table. `unlit profile explain` lists them, and
  `unlit profile explain workflow` lists exactly the four (by `keys_named`'s prefix match, unchanged).

### 3.3 `Profile`

In `domain/published.py`:

- `task_remove` and `task_add` are removed. `flows: tuple[tuple[str, Mapping[str, object]], ...] = ()` is added, last.
  It holds every flow the file names, in the document's order; each flow's document is `{"name": <flow>}` followed by
  the keys the file wrote, in the file's order, each value the very object the file held (a step table is not
  copied). A flow that wrote no key is there as `{"name": <flow>}`.
- `task_edits -> dict[str, object] | None`: a new dict equal to the document of the flow `task`; `None` when the file
  has no flow `task` or that flow wrote no key. Its `steps` and `remove` lists are new lists; changing the dict or
  those lists does not change the profile. The `step` table is the very object the profile holds.
- `as_document()`: unchanged up to `check`. After it, `"workflow"` is present only when at least one flow wrote a key;
  its value is `{<flow>: <the flow's document without "name">}` for each flow that wrote a key, in `flows`' order,
  each a new dict whose `steps`
  and `remove` lists are new lists (as 07.2.1's `as_document` gives fresh lists). A flow that wrote no key is not
  shown. Changing those dicts or lists does not change the profile; the `step` tables are the held ones, not copies.

### 3.4 `read_profile`

In `application/logic/read_profile.py`. Everything outside `workflow` is read and refused as today.

**The `workflow` table.** Absent: no flows. Not a mapping: `("workflow", "must be a table")`, and nothing under it is
read or reported. Otherwise every key of it, in the document's order, is a flow name:

1. A name that is not 1 to 40 characters of `a-z`, `0-9`, `_` starting with a letter:
   `("workflow.<name>", "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter")`.
2. Else `integrate` or `repair`: `("workflow.<name>", "is the engine's own workflow")`.
3. Else a value that is not a mapping: `("workflow.<name>", "must be a table")`.
4. Else each key of the flow that is not `steps`, `remove`, `verify` or `step`, in the document's order:
   `("workflow.<name>.<key>", "is not a key of the profile")`.

A flow refused by 1, 2 or 3 is neither read further nor reported further.

**The values of a flow**, for each flow that passed 1-3, in the document's order of flows:

5. `steps`, `remove`, `verify`, `step`, in that order, each only when written: a value its rule does not hold is
   `("workflow.<name>.<key>", "must be " + <the rule's accepts>)`, that is `must be a list of non-empty strings`,
   `must be a boolean`, `must be a table of tables`.
6. Both `steps` and `remove` written, whatever their values: `("workflow.<name>.steps", "cannot be combined with
   remove")`.
7. When `step` is written and holds `TableOfTables`: for each step table in the document's order that has a key
   `prompt`, `prompt_path_problem(value)`; a problem is `("workflow.<name>.step.<step>.prompt", <its message>)`.
   Nothing else of a step table is judged: not its keys, not its values, not the step's name.

**Order of all problems.** The unknown top-level keys; then, for run, verify, harness, docs, check, that the table is
not one or its unknown keys (as today); then the problems of 1-4 in the walk above; then the values of `version`
through `check.protected` (as today); then the problems of 5-7, flow by flow. All are raised at once as one
`ProfileInvalid`, as today.

**What a valid profile holds.** `Profile.flows` as 3.3 states: only keys the file wrote; `remove = []`,
`verify = true` and `step = {}` are handed on as written when written, and nothing is added when not. Step counts,
duplicate names, built-in or bookkeeping names in `steps`/`remove`, an empty `steps`, and every key of a step table
other than `prompt` are not judged here (card 07.1.5).

The docstring of `read_profile` is rewritten to state this contract (it names `workflow.task.add` today).

### 3.5 `application/logic/prompt_paths.py` (new, pure)

`uv run xarch where unlit/modules/profile/application/logic/prompt_paths.py` accepts it: pure, no I/O, tested in the
unit tier at `tests/modules/profile/application/logic/test_prompt_paths.py`.

- `prompt_path_problem(value: object) -> str | None`:
  - `"must be a path"` when `value` is not a `str`, or is empty or only whitespace;
  - else `"must be a relative path with no '..' part"` when it starts with `/`, or a part of it split on `/` is
    exactly `..` (`..`, `../x`, `a/../b`, `a/..`);
  - else `None`. `x.md`, `./x.md`, `.unlit/prompts/a.md`, `..x/a.md`, `a..b.md` are paths. Whether the file exists,
    is inside the repository, or is readable is card 07.2.5's.
- `prompt_keys(document: Mapping[str, object]) -> tuple[tuple[str, str, str], ...]`: for a document `read_profile`
  accepts, `(flow, "workflow.<flow>.step.<step>.prompt", path)` for every step table that has a `prompt`, flows in the
  document's order and steps in each flow's order. A document with no `workflow` table, or no prompt, gives `()`. Its
  behavior on a document `read_profile` refuses is not part of the contract.

### 3.6 What does not change

- With no `[workflow]` table, or `[workflow]` empty, or only flows that wrote no key: `as_document()` and
  `unlit profile check`'s output are today's byte for byte.
- `ProfileService`, `lookup.keys_named`, the contract's exports, `domain/errors.py`, and every file outside
  `unlit/modules/profile/` and its tests.
- Every existing refusal text outside `workflow`, every help text, the envelope, the exit codes.

## 4. Error paths, end to end

`unlit profile check <file>` reads the file through `ProfileService.check`, which calls `read_profile`; every problem
of 3.4 is printed in the existing `ProfileInvalid` envelope, exit code 1, in 3.4's order. `unlit run` reads the profile
the same way, so it refuses the same problems before any git call (no code change: the existing path).

## 5. Tests

Tests first: a refusal's test is written before its code and fails for the right reason. Every test is a table with
`pytest.param` ids where the cases share a shape; a refusal asserts `[(p.key, p.message) ...]`.
`export TMPDIR=/home/mtts/.cache/ur-tmp` before a run.

### 5.1 New tests

| Test | File | Tier, and why |
|---|---|---|
| `test_flag` (True and False held; `1`, `0`, `"true"`, `None` refused) | `tests/modules/profile/domain/test_settings.py` | unit: a value rule asked directly |
| `test_table_of_tables` (`{}`, `{"a": {}}`, `{"a": {"x": 1}, "b": {}}` held; `[]`, `"x"`, `{"a": 1}`, `{"a": "x"}`, `{"a": []}`, `{"a": {}, "b": 1}` refused) | same | unit: a value rule |
| rows of `test_a_rule_says_its_type_and_what_it_accepts` for `Flag` and `TableOfTables` | same | unit |
| `test_a_flag_and_a_table_default_are_shown_as_toml` (`shown_default` of the `verify` and `step` settings is `true` and `{}`) | same | unit: a value of the catalogue |
| `test_two_flows_are_read_as_given`: section 1's document gives `flows` with both documents, the `step` table being the same object the document held, and `as_document()["workflow"]` without `name` | `tests/modules/profile/application/logic/test_read_profile.py` | unit: a pure rule over a document |
| `test_a_profile_with_no_flow_has_no_workflow_in_its_document` (`{}`, `{"workflow": {}}`, `{"workflow": {"task": {}}}`): `task_edits` is `None` and `"workflow"` is not in `as_document()` | same | unit |
| `test_a_flow_that_wrote_no_key_is_held_but_not_shown` (`{"workflow": {"quick": {}, "task": {"verify": True}}}`): `flows` has both, `as_document()["workflow"] == {"task": {"verify": True}}` | same | unit |
| `test_task_edits_is_the_flow_named_task` (only `quick` written: `None`; `task` with `remove = []`: `{"name": "task", "remove": []}`) | same | unit |
| `test_a_written_default_is_handed_on_as_written` (`remove = []`, `verify = true`, `step = {}` each appear in the flow's document; an unwritten key does not) | same | unit |
| `test_a_step_table_is_not_judged_but_its_prompt_is` (a step table with any keys and a valid `prompt` is read as given) | same | unit |
| rows of `test_read_profile_refuses` / `test_a_workflow_refusal_says_what_is_accepted` for each problem of 3.4: `workflow` a number and a list; a flow name `Task`, `1x`, `_x`, `a-b`, 41 characters (40 accepted); `integrate`, `repair`; a flow a number and a list; an unknown key `add` and `name`; each of the four values wrong (`steps = "x"`, `remove = [""]`, `verify = 1`, `verify = "true"`, `step = []`, `step = {"a": 1}`); `steps` with `remove`; a prompt `5`, `""`, `"  "`, `"/abs.md"`, `"../x.md"`, `"a/../b.md"`; two flows' problems in the document's order; nothing under a refused flow reported | same | unit: one refusal per row |
| `test_the_names_of_a_flow_are_not_judged` (`remove = ["validate_plan", "validate_plan", "nope"]`, `steps = []`: read as given; it keeps what `test_remove_is_not_judged_against_the_phases` pins) | same | unit |
| `test_prompt_path_problem` (every row of 3.5) | `tests/modules/profile/application/logic/test_prompt_paths.py` | unit: a pure rule |
| `test_prompt_keys_lists_every_prompt_in_order` (two flows, three step tables of which two have a prompt; flows and steps in the document's order) and a row with no `workflow` and one with no prompt giving `()` | same | unit |
| `test_task_edits_and_as_document_are_fresh` (adding a key to either result's flow, or appending to its `steps` or `remove`, leaves the profile as it was; its `step` table is the held object) | `tests/modules/profile/domain/test_published.py` | unit: a value object's properties |
| acceptance rows: two flows printed under `data.profile.workflow`; `[workflow.integrate]` refused `is the engine's own workflow`; a `prompt = "../x.md"` refused under its key | `tests/acceptance/test_profile.py` | acceptance: the command line end to end, the user's view of `profile check` |

### 5.2 The pins that turn (only these)

- `tests/modules/profile/domain/test_settings.py`: the `TableList` import, its row of
  `test_a_rule_says_its_type_and_what_it_accepts`, `test_table_list` (deleted with the rule);
  `test_the_settings_are_these_fourteen_in_order` becomes `..._sixteen_...` with the four names.
- `tests/modules/profile/domain/test_published.py`: `_profile(**edits)` and the tests of `task_remove`/`task_add`
  (lines 39-64) become tests of `flows`; `test_every_key_is_listed_once` and `test_the_key_catalogue_is_this_table`
  end with the four keys of 3.2.
- `tests/modules/profile/application/logic/test_read_profile.py`: the `TableList` import;
  `test_the_workflow_table_is_read_as_given` and the five tests after it (lines 60-96) become the tests of 5.1; the six
  `workflow` rows of `test_read_profile_refuses`; `_NOT_A_TABLE_LIST` and the rows of
  `test_a_workflow_refusal_says_what_is_accepted` that name `workflow.task.*` or a flow other than `task`; the
  `workflow` entry of `_MANY_MISTAKES` and its lines of the expected list in
  `test_the_problems_come_in_the_order_of_the_document_walk` (the new entry exercises a bad name, a flow that is not a
  table, an unknown key, all four bad values and `steps` with `remove`); `_refused` maps `Flag` and `TableOfTables`
  instead of `TableList`; `_document` replaces `<flow>` with `task`.
  `test_workflow_not_a_table_comes_after_check` stays as it is and green.
- `tests/modules/profile/application/test_explain.py`: `ALL` ends with the four names; the row "the workflow table
  explains its two keys" lists the four.
- `tests/acceptance/test_profile.py`: `REMOVED`, `BAD_REMOVAL`, `EDITED`, `INLINE_ADD` and their rows; the "explaining
  workflow" row (the four keys with their type, shown default, accepts and meaning); the `[-5:]` list of
  `test_explaining_every_key_lists_the_keys` ends with the four. `test_a_profile_without_a_workflow_table_prints_none`
  stays as it is and green.

A refusal row that is still true under section 3.4 (for example `{"workflow": 3}`, a flow `task` that is a number, an
unknown key `colour`, `remove = "x"`) keeps its assertion; only its id or message constant changes where needed. A row
is removed or replaced only when section 3 makes its expectation false.

Any other test that turns red is a defect of this card: stop and say so.

## 6. Out of scope

- Reading the prompt files, and the other five rows of spec 5 point 5; `Profile.as_document` showing a prompt as
  `{path, sha256, bytes}`: card 07.2.5.
- Judging a flow's meaning (step names, counts, duplicates, bookkeeping names, an empty `steps`, step table keys):
  card 07.1.5.
- `runs` carrying `task_edits` (07.2.2, 07.2.3); `--workflow` and judging every flow in `profile check` (07.3.6);
  `unlit workflow show` (07.3.7); docs (07.3.5).
- `unlit profile explain workflow.<flow>.steps` resolving a real flow name to its key, as `harness.timeouts.<phase>`
  does: not asked by the card; `lookup.py` is not changed.
- Everything of the spec's sections 14 and 16; a `[workflow]` table in this repository's `unlit.toml`; any file in
  `unlit/bootstrap/`, `tests/scenario/` or `unlit/modules/workflow/adapters/bundles/`.

## 7. For the planner

One task is enough: the rules, the settings, `Profile`, `read_profile`, `prompt_paths` and the turned pins change
together (the pins of `SETTINGS` and `KEYS` turn the moment a setting changes). Order inside it: rule tests (`Flag`,
`TableOfTables`) red then green; `prompt_paths` tests red then green; the new `read_profile` and `Profile` tests and
refusal rows red; the settings, `Profile` and `read_profile` changed; the turned pins rewritten; the three gates
green. Commit `profile: a table of flows`, with the `Plan-Hash` trailer.

Review Focus for this card (inputs most likely to bite, each pinned by a row of 5.1):

1. A flow named `Task` or `quick-fix`: refused by name, never silently ignored.
2. `remove = []` with `steps`: refused, though the list is empty.
3. `verify = 1`: refused; TOML integers are not booleans.
4. A prompt `../shared/p.md` or `/etc/passwd`: refused here, before 07.2.5 ever reads a file.
5. `[workflow.task]` with no keys: no `workflow` in `profile check`'s output, as with no table at all.

---

# 07.2.4 profile: a table of flows Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `profile` reads `[workflow]` as a table of named flows (each with `steps`, `remove`, `verify`, `step`), judges only their form and the form of every step `prompt` path, and hands each flow on as the file wrote it.

**Architecture:** Two new value rules (`Flag`, `TableOfTables`) replace `TableList` in `domain/settings.py`; four `workflow.<flow>.*` settings replace `workflow.task.remove`/`add`. `Profile` swaps `task_remove`/`task_add` for `flows`, from which `task_edits` and `as_document()` are derived. `read_profile` walks `workflow` flow by flow with a new pure `application/logic/prompt_paths.py` judging prompt paths.

**Tech Stack:** Python 3.13, pytest, typer CLI (acceptance tests via `CliRunner`), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/07-2-4-profile-a-table-eea06457.md` (printed in full above this plan). The executor reads both.

## Global Constraints

- Gates, all three green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Before any test run: `export TMPDIR=/home/mtts/.cache/ur-tmp`. Stop a stuck run with `timeout`, never `pkill`/`killall`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only.
- `tests/scenario/` is frozen. Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- The only existing tests that change are the pins listed in spec 5.2. Any other test that turns red is a defect: stop and say so.
- Nothing the file did not write is added to a flow's document, in `Profile.flows`, `task_edits` or `as_document()`: no default, no `None`, no empty value. A key the file did write is handed on as written, even when empty or its default (`remove = []`, `verify = true`, `step = {}`; spec 3.4).
- No declaration, no difference: with no `[workflow]` table (or empty, or only flows with no key), `as_document()` and `unlit profile check` output are byte-for-byte today's.
- Only files under `unlit/modules/profile/`, `tests/modules/profile/` and `tests/acceptance/test_profile.py` change.
- Exact messages: `is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter`; `is the engine's own workflow`; `must be a table`; `is not a key of the profile`; `must be a list of non-empty strings`; `must be a boolean`; `must be a table of tables`; `cannot be combined with remove`; `must be a path`; `must be a relative path with no '..' part`.
- Commit message: `profile: a table of flows`, with the `Plan-Hash` trailer.

## Review Focus

1. **A flow named `Task` or `quick-fix`** must be refused by name (`workflow.Task` / `is not a flow name: ...`), never silently ignored. Pinned by rows `a capital letter`, `a hyphen`, `a hyphenated name` of `test_a_workflow_refusal_says_what_is_accepted` (Step 5) and the acceptance row `a flow name with a hyphen is refused` (Step 9).
2. **`remove = []` with `steps = []`** must be refused (`cannot be combined with remove`) though both lists are empty. Pinned by row `steps with remove is refused though both are empty` (Step 5).
3. **`verify = 1`** (a TOML integer) must be refused as `must be a boolean`. Pinned by `test_flag` (Step 1) and rows `one is not a boolean`, `zero is not a boolean` (Step 5).
4. **A prompt `../shared/p.md` or `/etc/passwd`** must be refused here, under `workflow.<flow>.step.<step>.prompt`, before 07.2.5 ever reads a file. Pinned by `test_prompt_path_problem` (Step 4), the prompt rows of Step 5 and the acceptance row `a prompt out of the repository is refused` (Step 9).
5. **`[workflow.task]` with no keys** must leave no `workflow` in `profile check`'s output, as with no table at all. Pinned by `test_a_profile_with_no_flow_has_no_workflow_in_its_document` (Step 5) and `test_a_flow_with_no_key_prints_no_workflow` (Step 9).

---

## File Structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/profile/domain/settings.py` | modify | rules `Flag`, `TableOfTables` added, `TableList` deleted; `Setting.shown_default` shows `bool` and `Mapping`; four `workflow.<flow>.*` settings |
| `unlit/modules/profile/domain/published.py` | modify | `Profile.flows`; `task_edits` and `as_document` derived from it |
| `unlit/modules/profile/application/logic/prompt_paths.py` | create | pure `prompt_path_problem`, `prompt_keys` |
| `unlit/modules/profile/application/logic/read_profile.py` | modify | the walk of `workflow` as a table of flows |
| `tests/modules/profile/domain/test_settings.py` | modify | rule tests, catalogue pins |
| `tests/modules/profile/domain/test_published.py` | modify | `flows`, `task_edits`, `as_document`, `KEYS` pins |
| `tests/modules/profile/application/logic/test_prompt_paths.py` | create | unit tests of `prompt_paths` |
| `tests/modules/profile/application/logic/test_read_profile.py` | modify | flows read and refused |
| `tests/modules/profile/application/test_explain.py` | modify | `ALL` and the `workflow` row |
| `tests/acceptance/test_profile.py` | modify | the command line end to end |

`uv run xarch where unlit/modules/profile/application/logic/prompt_paths.py` already accepts the new file (pure, no I/O, unit tier at `tests/modules/profile/application/logic/test_prompt_paths.py`).

One task, as spec section 7 asks: the pins of `SETTINGS` and `KEYS` turn the moment a setting changes, so the rules, settings, `Profile`, `read_profile` and the pins land together.

---

### Task 1: profile: a table of flows

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py` (whole file shown in Step 6)
- Modify: `unlit/modules/profile/domain/published.py` (whole file shown in Step 7)
- Create: `unlit/modules/profile/application/logic/prompt_paths.py`
- Modify: `unlit/modules/profile/application/logic/read_profile.py` (whole file shown in Step 8)
- Test: `tests/modules/profile/domain/test_settings.py`, `tests/modules/profile/domain/test_published.py`,
  `tests/modules/profile/application/logic/test_prompt_paths.py` (new),
  `tests/modules/profile/application/logic/test_read_profile.py`, `tests/modules/profile/application/test_explain.py`,
  `tests/acceptance/test_profile.py`

**Interfaces:**
- Consumes: `Setting`, `SETTINGS`, `TextList`, `PHASES` (`domain/settings.py`); `Problem`, `Key`, `KEYS`, `PHASE_KEY`, `Profile` (`domain/published.py`); `ProfileInvalid(problems)` (`domain/errors.py`).
- Produces:
  - `Flag()` — `type = "boolean"`, `accepts = "a boolean"`, `holds(value: object) -> bool`.
  - `TableOfTables()` — `type = "table of tables"`, `accepts = "a table of tables"`, `holds(value: object) -> bool`.
  - Settings `workflow.<flow>.steps`, `workflow.<flow>.remove`, `workflow.<flow>.verify`, `workflow.<flow>.step` (the last four of `SETTINGS`).
  - `Profile.flows: tuple[tuple[str, Mapping[str, object]], ...] = ()`; `Profile.task_edits -> dict[str, object] | None`; `Profile.as_document() -> dict[str, object]`.
  - `prompt_path_problem(value: object) -> str | None`; `prompt_keys(document: Mapping[str, object]) -> tuple[tuple[str, str, str], ...]` in `unlit/modules/profile/application/logic/prompt_paths.py`.

---

- [ ] **Step 1: Write the failing rule tests (`Flag`, `TableOfTables`)**

In `tests/modules/profile/domain/test_settings.py`, change the import block (lines 1-14) to:

```python
from types import MappingProxyType

import pytest

from unlit.modules.profile.domain.settings import (
    PHASES,
    SETTINGS,
    Flag,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableList,
    TableOfTables,
    Text,
    TextList,
    Whole,
)
```

(`TableList` stays imported for now; Step 9 removes it with the rule.)

In the parametrize list of `test_a_rule_says_its_type_and_what_it_accepts`, add these two rows after the `TableList()` row:

```python
    pytest.param(Flag(), "boolean", "a boolean", id="a boolean"),
    pytest.param(TableOfTables(), "table of tables", "a table of tables", id="a table of tables"),
```

Add after `test_table_list` (before `test_the_settings_are_these_fourteen_in_order`):

```python
@pytest.mark.parametrize("value, held", [
    pytest.param(True, True, id="true is held"),
    pytest.param(False, True, id="false is held"),
    pytest.param(1, False, id="one is not a boolean"),
    pytest.param(0, False, id="zero is not a boolean"),
    pytest.param("true", False, id="text is not a boolean"),
    pytest.param(None, False, id="nothing is refused"),
])
def test_flag(value, held):
    assert Flag().holds(value) is held


@pytest.mark.parametrize("value, held", [
    pytest.param({}, True, id="an empty table is held"),
    pytest.param({"a": {}}, True, id="one empty table is held"),
    pytest.param({"a": {"x": 1}, "b": {}}, True, id="tables with anything in them are held"),
    pytest.param(MappingProxyType({}), True, id="a read-only table is held"),
    pytest.param([], False, id="a list is refused"),
    pytest.param("x", False, id="a string is refused"),
    pytest.param({"a": 1}, False, id="a table holding a number is refused"),
    pytest.param({"a": "x"}, False, id="a table holding a string is refused"),
    pytest.param({"a": []}, False, id="a table holding a list is refused"),
    pytest.param({"a": {}, "b": 1}, False, id="a number among the tables is refused"),
])
def test_table_of_tables(value, held):
    assert TableOfTables().holds(value) is held
```

- [ ] **Step 2: Run them to see them fail**

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/domain/test_settings.py`
Expected: collection error, `ImportError: cannot import name 'Flag' from 'unlit.modules.profile.domain.settings'`.

- [ ] **Step 3: Add the two rules**

In `unlit/modules/profile/domain/settings.py`, insert after the `TextList` class (after line 62, before `class TableList`):

```python
@dataclass(frozen=True)
class Flag:
    type = "boolean"
    accepts = "a boolean"

    def holds(self, value: object) -> bool:
        return isinstance(value, bool)


@dataclass(frozen=True)
class TableOfTables:
    type = "table of tables"
    accepts = "a table of tables"

    def holds(self, value: object) -> bool:
        return isinstance(value, Mapping) and all(isinstance(item, Mapping) for item in value.values())
```

Do not touch `Rule` or `SETTINGS` yet.

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/domain/test_settings.py`
Expected: PASS (every test of the file).

- [ ] **Step 4: Write the failing `prompt_paths` tests, then the module**

Create `tests/modules/profile/application/logic/test_prompt_paths.py`:

```python
import pytest

from unlit.modules.profile.application.logic.prompt_paths import prompt_keys, prompt_path_problem

_NOT_A_PATH = "must be a path"
_OUT_OF_REPOSITORY = "must be a relative path with no '..' part"


@pytest.mark.parametrize("value, problem", [
    pytest.param(5, _NOT_A_PATH, id="a number is not a path"),
    pytest.param(None, _NOT_A_PATH, id="nothing is not a path"),
    pytest.param(["x.md"], _NOT_A_PATH, id="a list is not a path"),
    pytest.param("", _NOT_A_PATH, id="an empty string is not a path"),
    pytest.param("  ", _NOT_A_PATH, id="spaces are not a path"),
    pytest.param("\t\n", _NOT_A_PATH, id="whitespace is not a path"),
    pytest.param("/abs.md", _OUT_OF_REPOSITORY, id="an absolute path"),
    pytest.param("/etc/passwd", _OUT_OF_REPOSITORY, id="an absolute system path"),
    pytest.param("..", _OUT_OF_REPOSITORY, id="the parent alone"),
    pytest.param("../x.md", _OUT_OF_REPOSITORY, id="a leading parent part"),
    pytest.param("../shared/p.md", _OUT_OF_REPOSITORY, id="a sibling folder"),
    pytest.param("a/../b.md", _OUT_OF_REPOSITORY, id="a parent part in the middle"),
    pytest.param("a/..", _OUT_OF_REPOSITORY, id="a trailing parent part"),
    pytest.param("x.md", None, id="a file name is a path"),
    pytest.param("./x.md", None, id="a leading dot part is a path"),
    pytest.param(".unlit/prompts/a.md", None, id="a hidden folder is a path"),
    pytest.param("..x/a.md", None, id="two dots starting a name are a path"),
    pytest.param("a..b.md", None, id="two dots inside a name are a path"),
])
def test_prompt_path_problem(value, problem):
    assert prompt_path_problem(value) == problem


def test_prompt_keys_lists_every_prompt_in_order():
    document = {"workflow": {
        "quick": {"step": {"b": {"prompt": "q.md"}, "a": {"after": "plan"}}},
        "task": {"verify": False, "step": {"z": {"after": "review", "prompt": "z.md"}}},
    }}
    assert prompt_keys(document) == (
        ("quick", "workflow.quick.step.b.prompt", "q.md"),
        ("task", "workflow.task.step.z.prompt", "z.md"),
    )


@pytest.mark.parametrize("document", [
    pytest.param({}, id="no workflow table"),
    pytest.param({"version": 1, "run": {"max_concurrent": 2}}, id="other tables only"),
    pytest.param({"workflow": {"task": {"verify": False}, "quick": {"step": {"a": {"after": "plan"}}}}},
                 id="flows without a prompt"),
])
def test_a_document_without_a_prompt_has_no_prompt_keys(document):
    assert prompt_keys(document) == ()
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/application/logic/test_prompt_paths.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.profile.application.logic.prompt_paths'`.

Create `unlit/modules/profile/application/logic/prompt_paths.py`:

```python
from collections.abc import Mapping


def prompt_path_problem(value: object) -> str | None:
    """What is wrong with `value` as the path of a step's prompt, judged by its form alone: `must be a path` when it
    is not a string or is blank, `must be a relative path with no '..' part` when it starts with `/` or a part of it
    split on `/` is `..`; `None` when it is a path of that form."""
    if not isinstance(value, str) or not value.strip():
        return "must be a path"
    if value.startswith("/") or ".." in value.split("/"):
        return "must be a relative path with no '..' part"
    return None


def prompt_keys(document: Mapping[str, object]) -> tuple[tuple[str, str, str], ...]:
    """For a document `read_profile` accepts, `(flow, "workflow.<flow>.step.<step>.prompt", path)` for every step
    table that has a `prompt`, flows in the document's order and the steps of each in its order; `()` when there is
    no `workflow` table or no prompt."""
    workflow = document.get("workflow", {})
    return tuple(
        (flow, f"workflow.{flow}.step.{step}.prompt", table["prompt"])
        for flow, written in workflow.items()
        for step, table in written.get("step", {}).items()
        if "prompt" in table
    )
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/application/logic/test_prompt_paths.py`
Expected: PASS (all rows).

- [ ] **Step 5: Write the failing `read_profile` and `Profile` tests**

Replace the whole of `tests/modules/profile/application/logic/test_read_profile.py` with:

```python
import datetime

import pytest

from unlit.modules.profile.application.logic.read_profile import read_profile
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASES, Profile
from unlit.modules.profile.domain.settings import (
    SETTINGS,
    Flag,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    TableOfTables,
    Text,
    TextList,
    Whole,
)

FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
    "check": {"commands": ["c --findings"], "max_fixes": 5, "protected": ["architecture/", "unlit.toml"]},
}


def test_an_empty_document_is_the_defaults():
    assert read_profile({}) == Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
        check_commands=(), check_max_fixes=2, check_protected=(),
    )


def test_every_key_is_read():
    assert read_profile(FULL) == Profile(
        version=1, base_branch="main", max_concurrent=2, isolation="bwrap",
        verify_commands=("uv run pytest", "uv run ruff check"), harness_timeout=1800,
        harness_timeouts=(("implement", 5400), ("review", 600)), specs_dir="specs", plans_dir="plans",
        check_commands=("c --findings",), check_max_fixes=5, check_protected=("architecture/", "unlit.toml"),
    )


@pytest.mark.parametrize("document, commands, max_fixes, protected", [
    pytest.param({"check": {"max_fixes": 1}}, (), 1, (), id="one fix is the low end"),
    pytest.param({"check": {"max_fixes": 5}}, (), 5, (), id="five fixes is the high end"),
    pytest.param({"check": {"commands": [], "protected": ["architecture/"]}}, (), 2, ("architecture/",),
                 id="protected is read with no checker named"),
    pytest.param({"check": {}}, (), 2, (), id="an empty check table is the defaults"),
    pytest.param({"check": {"commands": ["a", "b c"]}}, ("a", "b c"), 2, (), id="the commands keep their order"),
])
def test_the_check_table_is_read(document, commands, max_fixes, protected):
    profile = read_profile(document)
    assert (profile.check_commands, profile.check_max_fixes, profile.check_protected) == (commands, max_fixes, protected)


def test_two_flows_are_read_as_given():
    remove = ["spec", "validate_spec", "plan", "validate_plan"]
    step = {"changelog": {"after": "review", "prompt": ".unlit/prompts/changelog.md", "blocks": False}}
    profile = read_profile({"workflow": {"quick": {"remove": remove}, "task": {"verify": False, "step": step}}})
    assert profile.flows == (
        ("quick", {"name": "quick", "remove": remove}),
        ("task", {"name": "task", "verify": False, "step": step}),
    )
    assert profile.flows[1][1]["step"] is step
    assert profile.task_edits == {"name": "task", "verify": False, "step": step}
    assert profile.as_document()["workflow"] == {"quick": {"remove": remove}, "task": {"verify": False, "step": step}}


@pytest.mark.parametrize("document", [
    pytest.param({}, id="no workflow table"),
    pytest.param({"workflow": {}}, id="an empty workflow table"),
    pytest.param({"workflow": {"task": {}}}, id="a task flow with no key"),
])
def test_a_profile_with_no_flow_has_no_workflow_in_its_document(document):
    profile = read_profile(document)
    assert (profile.task_edits, "workflow" in profile.as_document()) == (None, False)
    assert profile.as_document() == read_profile({}).as_document()


def test_a_flow_that_wrote_no_key_is_held_but_not_shown():
    profile = read_profile({"workflow": {"quick": {}, "task": {"verify": True}}})
    assert profile.flows == (("quick", {"name": "quick"}), ("task", {"name": "task", "verify": True}))
    assert profile.as_document()["workflow"] == {"task": {"verify": True}}


@pytest.mark.parametrize("document, edits", [
    pytest.param({"workflow": {"quick": {"verify": False}}}, None, id="only another flow is written"),
    pytest.param({"workflow": {"task": {"remove": []}}}, {"name": "task", "remove": []}, id="task with an empty remove"),
    pytest.param({"workflow": {"quick": {"verify": False}, "task": {"steps": ["plan"]}}},
                 {"name": "task", "steps": ["plan"]}, id="task beside another flow"),
])
def test_task_edits_is_the_flow_named_task(document, edits):
    assert read_profile(document).task_edits == edits


@pytest.mark.parametrize("flow", [
    pytest.param({"remove": []}, id="an empty remove"),
    pytest.param({"verify": True}, id="verify true"),
    pytest.param({"step": {}}, id="an empty step table"),
    pytest.param({"steps": ["explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review"]},
                 id="the default steps"),
])
def test_a_written_default_is_handed_on_as_written(flow):
    profile = read_profile({"workflow": {"task": flow}})
    assert (profile.flows, profile.as_document()["workflow"]) == ((("task", {"name": "task", **flow}),), {"task": flow})


def test_a_step_table_is_not_judged_but_its_prompt_is():
    odd = {"colour": 1, "when": datetime.date(2026, 1, 1), "after": ["x"], "prompt": "./prompts/odd.md"}
    bare = {}
    profile = read_profile({"workflow": {"task": {"step": {"Odd-Name": odd, "bare": bare}}}})
    step = profile.flows[0][1]["step"]
    assert (list(step), step["Odd-Name"] is odd, step["bare"] is bare) == (["Odd-Name", "bare"], True, True)


@pytest.mark.parametrize("flow", [
    pytest.param({"remove": ["validate_plan", "validate_plan", "nope"]}, id="remove names a step twice and a non-step"),
    pytest.param({"steps": []}, id="an empty steps"),
    pytest.param({"steps": ["worktree", "mark_done", "mine", "mine"]}, id="bookkeeping, own and repeated names in steps"),
])
def test_the_names_of_a_flow_are_not_judged(flow):
    assert read_profile({"workflow": {"task": flow}}).task_edits == {"name": "task", **flow}


@pytest.mark.parametrize("name", [
    pytest.param("a", id="one letter"),
    pytest.param("a" * 40, id="forty characters"),
    pytest.param("quick_2", id="letters, digits and an underscore"),
])
def test_these_flow_names_are_read(name):
    assert read_profile({"workflow": {name: {"verify": False}}}).flows == ((name, {"name": name, "verify": False}),)


@pytest.mark.parametrize("document, refused", [
    pytest.param({"version": 2}, ["version"], id="another version is refused"),
    pytest.param({"colour": "red"}, ["colour"], id="an unknown top-level key is refused"),
    pytest.param({"run": {"colour": "red"}}, ["run.colour"], id="an unknown key of a table is refused"),
    pytest.param({"run": 3}, ["run"], id="a number where a table belongs is refused"),
    pytest.param({"run": {"base_branch": ""}}, ["run.base_branch"], id="an empty branch name is refused"),
    pytest.param({"run": {"max_concurrent": 0}}, ["run.max_concurrent"], id="zero stories at once is refused"),
    pytest.param({"run": {"max_concurrent": True}}, ["run.max_concurrent"], id="a boolean is not a number"),
    pytest.param({"run": {"max_concurrent": "4"}}, ["run.max_concurrent"], id="a number written as text is refused"),
    pytest.param({"run": {"isolation": "docker"}}, ["run.isolation"], id="an isolation the engine lacks is refused"),
    pytest.param({"verify": {"commands": "uv run pytest"}}, ["verify.commands"], id="one command not in a list is refused"),
    pytest.param({"verify": {"commands": ["ok", ""]}}, ["verify.commands"], id="an empty command is refused"),
    pytest.param({"harness": {"timeout": 59}}, ["harness.timeout"], id="a timeout under a minute is refused"),
    pytest.param({"harness": {"timeout": 86401}}, ["harness.timeout"], id="a timeout over a day is refused"),
    pytest.param({"harness": {"timeout": 1800.5}}, ["harness.timeout"], id="a fraction of a second is refused"),
    pytest.param({"harness": {"timeouts": 60}}, ["harness.timeouts"], id="one number for every phase is refused"),
    pytest.param({"harness": {"timeouts": {"implement": 5}}}, ["harness.timeouts.implement"],
                 id="a phase's timeout is held to the same range"),
    pytest.param({"harness": {"timeouts": {"implment": 5400}}}, ["harness.timeouts.implment"],
                 id="a misspelled phase is refused"),
    pytest.param({"docs": {"specs": "/abs"}}, ["docs.specs"], id="an absolute docs folder is refused"),
    pytest.param({"docs": {"plans": ""}}, ["docs.plans"], id="an empty docs folder is refused"),
    pytest.param({"check": 3}, ["check"], id="a number where the check table belongs is refused"),
    pytest.param({"check": {"colour": 1}}, ["check.colour"], id="an unknown key of the check table is refused"),
    pytest.param({"check": {"commands": "c"}}, ["check.commands"], id="one checker not in a list is refused"),
    pytest.param({"check": {"commands": ["c", ""]}}, ["check.commands"], id="an empty checker is refused"),
    pytest.param({"check": {"max_fixes": 0}}, ["check.max_fixes"], id="zero fixes is refused"),
    pytest.param({"check": {"max_fixes": 6}}, ["check.max_fixes"], id="six fixes is refused"),
    pytest.param({"check": {"max_fixes": True}}, ["check.max_fixes"], id="a boolean is not a fix count"),
    pytest.param({"check": {"protected": "architecture/"}}, ["check.protected"], id="one protected path not in a list is refused"),
    pytest.param({"check": {"protected": ["a", ""]}}, ["check.protected"], id="an empty protected path is refused"),
    pytest.param({"check": {"protected": ["/etc"]}}, ["check.protected"], id="an absolute protected path is refused"),
    pytest.param({"check": {"protected": ["../x"]}}, ["check.protected"], id="a protected path out of the repository is refused"),
    pytest.param({"check": {"commands": ["c"], "max_fixes": 0, "zzz": 1}}, ["check.zzz", "check.max_fixes"],
                 id="every problem of the check table is reported at once"),
    pytest.param({"version": 2, "run": {"isolation": "x"}, "colour": 1}, ["version", "run.isolation", "colour"],
                 id="every problem is reported at once"),
    pytest.param({"harness": {"timeouts": {"implment": 5400}}, "run": {"max_concurrent": 0}},
                 ["harness.timeouts.implment", "run.max_concurrent"],
                 id="a misspelled phase and another mistake are both reported"),
    pytest.param({"workflow": 3}, ["workflow"], id="a number where the workflow table belongs is refused"),
    pytest.param({"workflow": {"integrate": {}}}, ["workflow.integrate"], id="the engine's own workflow is refused"),
    pytest.param({"workflow": {"task": 1}}, ["workflow.task"], id="a number where the task table belongs is refused"),
    pytest.param({"workflow": {"task": {"colour": 1}}}, ["workflow.task.colour"], id="an unknown key of task is refused"),
    pytest.param({"workflow": {"task": {"remove": "x"}}}, ["workflow.task.remove"], id="one removal not in a list is refused"),
    pytest.param({"workflow": {"task": {"add": [{"name": "x"}]}}}, ["workflow.task.add"], id="add is not a key of a flow"),
    pytest.param({"workflow": {"Task": {}}}, ["workflow.Task"], id="a flow name with a capital is refused"),
    pytest.param({"workflow": {"quick": {"verify": 1}}}, ["workflow.quick.verify"], id="a flow other than task is judged"),
])
def test_read_profile_refuses(document, refused):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert sorted(p.key for p in caught.value.problems) == sorted(refused)


def test_a_refusal_says_what_is_accepted():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeout": 5}})
    assert "60" in caught.value.problems[0].message and "86400" in caught.value.problems[0].message


def test_a_table_is_what_a_single_timeouts_number_lacks():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeouts": 60}})
    assert "table" in caught.value.problems[0].message


@pytest.mark.parametrize("phase", PHASES)
def test_every_phase_is_accepted(phase):
    assert read_profile({"harness": {"timeouts": {phase: 600}}}).harness_timeouts == ((phase, 600),)


def test_a_misspelled_phase_lists_the_phases():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"harness": {"timeouts": {"implment": 5400}}})
    assert "not a phase" in caught.value.problems[0].message and "implement" in caught.value.problems[0].message


def test_a_bare_fragment_reads_as_a_sentence_fragment():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"run": {"max_concurrent": 0}})
    assert caught.value.problems[0].message == "must be 1 or more"


def test_the_boundaries_of_a_timeout_are_accepted():
    assert read_profile({"harness": {"timeout": 60, "timeouts": {"review": 86400}}}).harness_timeouts == (("review", 86400),)

_PHASES_SAID = "explore, spec, validate_spec, plan, validate_plan, implement, review, resolve"
_NOT_A_PHASE = f"is not a phase; the phases are {_PHASES_SAID}"
_BAD_PHASE_TIMEOUT = f"must be an integer from 60 to 86400, under one of the phases {_PHASES_SAID}"

_MANY_MISTAKES = {
    "workflow": {
        "Bad": {"colour": 1},
        "zz": 1,
        "task": {"yy": 1, "step": [], "verify": 1, "remove": [""], "steps": "x"},
        "quick": {"step": {"a": {"prompt": "/x"}}},
    },
    "check": {"protected": ["../x"], "max_fixes": 0, "commands": [""], "yy": 1},
    "docs": {"plans": "", "specs": "/x", "zzz": 1},
    "harness": {"timeouts": {"bad": 1, "review": 5, "also": 2, "plan": 0, "implement": 60}, "timeout": 3, "q": 1},
    "verify": {"commands": [1], "x": 2},
    "run": {"isolation": "q", "max_concurrent": -1, "base_branch": 5, "w": 1},
    "version": "1",
    "top": 1,
    "alpha": 2,
}


_NOT_A_PATH_LIST = "must be a list of non-empty relative paths with no `..` part"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"check": 3}, [("check", "must be a table")], id="a number is not the check table"),
    pytest.param({"check": []}, [("check", "must be a table")], id="a list is not the check table"),
    pytest.param({"check": {"colour": 1}}, [("check.colour", "is not a key of the profile")], id="an unknown key"),
    pytest.param({"check": {"commands": "c"}}, [("check.commands", "must be a list of non-empty strings")],
                 id="one checker not in a list"),
    pytest.param({"check": {"commands": ["c", ""]}}, [("check.commands", "must be a list of non-empty strings")],
                 id="an empty checker"),
    pytest.param({"check": {"max_fixes": 0}}, [("check.max_fixes", "must be an integer from 1 to 5")], id="zero fixes"),
    pytest.param({"check": {"max_fixes": 6}}, [("check.max_fixes", "must be an integer from 1 to 5")], id="six fixes"),
    pytest.param({"check": {"max_fixes": True}}, [("check.max_fixes", "must be an integer from 1 to 5")],
                 id="a boolean fix count"),
    pytest.param({"check": {"max_fixes": 2.0}}, [("check.max_fixes", "must be an integer from 1 to 5")],
                 id="a float fix count"),
    pytest.param({"check": {"protected": "architecture/"}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="one protected path not in a list"),
    pytest.param({"check": {"protected": ["a", ""]}}, [("check.protected", _NOT_A_PATH_LIST)], id="an empty protected path"),
    pytest.param({"check": {"protected": ["/etc"]}}, [("check.protected", _NOT_A_PATH_LIST)], id="an absolute protected path"),
    pytest.param({"check": {"protected": ["../x"]}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="a protected path out of the repository"),
    pytest.param({"check": {"protected": ["a/../b", "c/.."]}}, [("check.protected", _NOT_A_PATH_LIST)],
                 id="many bad protected paths give one problem"),
])
def test_a_check_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_check_not_a_table_comes_after_docs():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"check": 1, "docs": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("docs", "must be a table"), ("check", "must be a table")]


_NOT_A_KEY = "is not a key of the profile"
_NOT_A_TEXT_LIST = "must be a list of non-empty strings"
_NOT_A_FLOW_NAME = "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"
_ENGINE_FLOW = "is the engine's own workflow"
_NOT_A_FLAG = "must be a boolean"
_NOT_TABLES = "must be a table of tables"
_COMBINED = "cannot be combined with remove"
_NOT_A_PATH = "must be a path"
_OUT_OF_REPOSITORY = "must be a relative path with no '..' part"
_PROMPT_KEY = "workflow.task.step.changelog.prompt"


def _task(**flow: object) -> dict[str, object]:
    return {"workflow": {"task": flow}}


def _with_prompt(value: object) -> dict[str, object]:
    return _task(step={"changelog": {"after": "review", "prompt": value}})


@pytest.mark.parametrize("document, problems", [
    pytest.param({"workflow": 3}, [("workflow", "must be a table")], id="a number is not the workflow table"),
    pytest.param({"workflow": []}, [("workflow", "must be a table")], id="a list is not the workflow table"),
    pytest.param({"workflow": [{"task": {"remove": "x"}}]}, [("workflow", "must be a table")],
                 id="nothing under a workflow that is not a table is reported"),
    pytest.param({"workflow": {"Task": {}}}, [("workflow.Task", _NOT_A_FLOW_NAME)], id="a capital letter"),
    pytest.param({"workflow": {"1x": {}}}, [("workflow.1x", _NOT_A_FLOW_NAME)], id="a leading digit"),
    pytest.param({"workflow": {"_x": {}}}, [("workflow._x", _NOT_A_FLOW_NAME)], id="a leading underscore"),
    pytest.param({"workflow": {"a-b": {}}}, [("workflow.a-b", _NOT_A_FLOW_NAME)], id="a hyphen"),
    pytest.param({"workflow": {"quick-fix": {"verify": False}}}, [("workflow.quick-fix", _NOT_A_FLOW_NAME)],
                 id="a hyphenated name"),
    pytest.param({"workflow": {"": {}}}, [("workflow.", _NOT_A_FLOW_NAME)], id="an empty name"),
    pytest.param({"workflow": {"a" * 41: {}}}, [("workflow." + "a" * 41, _NOT_A_FLOW_NAME)], id="forty-one characters"),
    pytest.param({"workflow": {"tâsk": {}}}, [("workflow.tâsk", _NOT_A_FLOW_NAME)], id="a letter outside a-z"),
    pytest.param({"workflow": {"integrate": {}}}, [("workflow.integrate", _ENGINE_FLOW)], id="integrate"),
    pytest.param({"workflow": {"repair": {"verify": False}}}, [("workflow.repair", _ENGINE_FLOW)], id="repair"),
    pytest.param({"workflow": {"task": 1}}, [("workflow.task", "must be a table")], id="a number is not a flow"),
    pytest.param({"workflow": {"quick": [{"steps": "x"}]}}, [("workflow.quick", "must be a table")],
                 id="a list is not a flow and nothing under it is reported"),
    pytest.param({"workflow": {"Task": {"colour": 1, "verify": 1}}}, [("workflow.Task", _NOT_A_FLOW_NAME)],
                 id="nothing under a refused name is reported"),
    pytest.param({"workflow": {"integrate": {"steps": "x"}}}, [("workflow.integrate", _ENGINE_FLOW)],
                 id="nothing under the engine's own workflow is reported"),
    pytest.param(_task(add=[]), [("workflow.task.add", _NOT_A_KEY)], id="add is not a key of a flow"),
    pytest.param(_task(name="task"), [("workflow.task.name", _NOT_A_KEY)], id="name is not a key of a flow"),
    pytest.param(_task(zz=1, remove=[], yy=2), [("workflow.task.zz", _NOT_A_KEY), ("workflow.task.yy", _NOT_A_KEY)],
                 id="unknown flow keys in the document's order"),
    pytest.param(_task(steps="x"), [("workflow.task.steps", _NOT_A_TEXT_LIST)], id="one step not in a list"),
    pytest.param(_task(steps=[1]), [("workflow.task.steps", _NOT_A_TEXT_LIST)], id="a number among the steps"),
    pytest.param(_task(remove="x"), [("workflow.task.remove", _NOT_A_TEXT_LIST)], id="one removal not in a list"),
    pytest.param(_task(remove=[""]), [("workflow.task.remove", _NOT_A_TEXT_LIST)], id="an empty removal"),
    pytest.param(_task(verify=1), [("workflow.task.verify", _NOT_A_FLAG)], id="one is not a boolean"),
    pytest.param(_task(verify=0), [("workflow.task.verify", _NOT_A_FLAG)], id="zero is not a boolean"),
    pytest.param(_task(verify="true"), [("workflow.task.verify", _NOT_A_FLAG)], id="text is not a boolean"),
    pytest.param(_task(step=[]), [("workflow.task.step", _NOT_TABLES)], id="a list is not a table of tables"),
    pytest.param(_task(step={"a": 1}), [("workflow.task.step", _NOT_TABLES)], id="a step that is a number"),
    pytest.param(_task(step={"a": {}, "b": "x"}), [("workflow.task.step", _NOT_TABLES)], id="a step that is a string"),
    pytest.param(_task(steps=["plan"], remove=["spec"]), [("workflow.task.steps", _COMBINED)], id="steps with remove"),
    pytest.param(_task(steps=[], remove=[]), [("workflow.task.steps", _COMBINED)],
                 id="steps with remove is refused though both are empty"),
    pytest.param(_task(steps="x", remove="x"),
                 [("workflow.task.steps", _NOT_A_TEXT_LIST), ("workflow.task.remove", _NOT_A_TEXT_LIST),
                  ("workflow.task.steps", _COMBINED)],
                 id="bad steps and remove are each reported and then their combination"),
    pytest.param(_task(step=[], verify=1, remove=2),
                 [("workflow.task.remove", _NOT_A_TEXT_LIST), ("workflow.task.verify", _NOT_A_FLAG),
                  ("workflow.task.step", _NOT_TABLES)],
                 id="a flow's values in the order steps, remove, verify, step"),
    pytest.param(_task(colour=1, verify=1), [("workflow.task.colour", _NOT_A_KEY), ("workflow.task.verify", _NOT_A_FLAG)],
                 id="an unknown key comes before a bad value"),
    pytest.param(_with_prompt(5), [(_PROMPT_KEY, _NOT_A_PATH)], id="a number is not a prompt path"),
    pytest.param(_with_prompt(""), [(_PROMPT_KEY, _NOT_A_PATH)], id="an empty prompt path"),
    pytest.param(_with_prompt("  "), [(_PROMPT_KEY, _NOT_A_PATH)], id="a blank prompt path"),
    pytest.param(_with_prompt("/abs.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="an absolute prompt path"),
    pytest.param(_with_prompt("/etc/passwd"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a system file as a prompt"),
    pytest.param(_with_prompt("../x.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a prompt above the repository"),
    pytest.param(_with_prompt("../shared/p.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a prompt in a sibling folder"),
    pytest.param(_with_prompt("a/../b.md"), [(_PROMPT_KEY, _OUT_OF_REPOSITORY)], id="a parent part inside a prompt path"),
    pytest.param(_task(step={"Odd-Name": {"prompt": "/x.md"}}),
                 [("workflow.task.step.Odd-Name.prompt", _OUT_OF_REPOSITORY)],
                 id="a step's name is not judged but names its prompt"),
    pytest.param(_task(step={"b": {"prompt": ""}, "a": {"prompt": "../a.md"}}),
                 [("workflow.task.step.b.prompt", _NOT_A_PATH), ("workflow.task.step.a.prompt", _OUT_OF_REPOSITORY)],
                 id="two prompts in the document's order"),
    pytest.param(_task(step={"a": {"prompt": "/x"}, "b": 1}), [("workflow.task.step", _NOT_TABLES)],
                 id="no prompt is judged under a step that is not a table of tables"),
    pytest.param({"workflow": {"quick": {"verify": 1}, "task": {"steps": "x"}}},
                 [("workflow.quick.verify", _NOT_A_FLAG), ("workflow.task.steps", _NOT_A_TEXT_LIST)],
                 id="two flows' problems in the document's order"),
    pytest.param({"workflow": {"quick": {"verify": 1}, "Bad": {}}},
                 [("workflow.Bad", _NOT_A_FLOW_NAME), ("workflow.quick.verify", _NOT_A_FLAG)],
                 id="a refused name comes before any flow's values"),
    pytest.param({"workflow": {"quick": {"step": {"a": {"prompt": "/q"}}}, "task": {"remove": 1}}},
                 [("workflow.quick.step.a.prompt", _OUT_OF_REPOSITORY), ("workflow.task.remove", _NOT_A_TEXT_LIST)],
                 id="a flow's prompts come before the next flow's values"),
])
def test_a_workflow_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_workflow_not_a_table_comes_after_check():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "check": 2})
    assert [(p.key, p.message) for p in caught.value.problems] == [("check", "must be a table"), ("workflow", "must be a table")]


def test_the_problems_come_in_the_order_of_the_document_walk():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(_MANY_MISTAKES)
    assert [(p.key, p.message) for p in caught.value.problems] == [
        ("top", "is not a key of the profile"),
        ("alpha", "is not a key of the profile"),
        ("run.w", "is not a key of the profile"),
        ("verify.x", "is not a key of the profile"),
        ("harness.q", "is not a key of the profile"),
        ("docs.zzz", "is not a key of the profile"),
        ("check.yy", "is not a key of the profile"),
        ("workflow.Bad", _NOT_A_FLOW_NAME),
        ("workflow.zz", "must be a table"),
        ("workflow.task.yy", "is not a key of the profile"),
        ("version", "must be exactly 1"),
        ("run.base_branch", "must be a non-empty string"),
        ("run.max_concurrent", "must be 1 or more"),
        ("run.isolation", "must be one of auto, bwrap, unshare, none"),
        ("verify.commands", "must be a list of non-empty strings"),
        ("harness.timeout", "must be an integer from 60 to 86400"),
        ("harness.timeouts.bad", _NOT_A_PHASE),
        ("harness.timeouts.also", _NOT_A_PHASE),
        ("harness.timeouts.review", _BAD_PHASE_TIMEOUT),
        ("harness.timeouts.plan", _BAD_PHASE_TIMEOUT),
        ("docs.specs", "must be a non-empty relative path"),
        ("docs.plans", "must be a non-empty relative path"),
        ("check.commands", "must be a list of non-empty strings"),
        ("check.max_fixes", "must be an integer from 1 to 5"),
        ("check.protected", "must be a list of non-empty relative paths with no `..` part"),
        ("workflow.task.steps", "must be a list of non-empty strings"),
        ("workflow.task.remove", "must be a list of non-empty strings"),
        ("workflow.task.verify", "must be a boolean"),
        ("workflow.task.step", "must be a table of tables"),
        ("workflow.task.steps", "cannot be combined with remove"),
        ("workflow.quick.step.a.prompt", "must be a relative path with no '..' part"),
    ]


def _refused(setting: Setting) -> object:
    return {
        Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs", RelativePathList: ["/abs"], Flag: 1,
        TableOfTables: [],
    }[type(setting.rule)]


def _document(setting: Setting, value: object) -> dict[str, object]:
    parts = ["task" if part == "<flow>" else part for part in setting.name.split(".")]
    if setting.per:
        parts = [*parts[:-1], setting.per[0]]
    document: dict[str, object] = {}
    inner = document
    for part in parts[:-1]:
        inner = inner.setdefault(part, {})
    inner[parts[-1]] = value
    return document


@pytest.mark.parametrize("setting", SETTINGS, ids=lambda s: s.name)
def test_a_refusal_says_exactly_what_the_catalogue_accepts(setting: Setting):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(_document(setting, _refused(setting)))
    assert [p.message for p in caught.value.problems] == ["must be " + setting.accepts]
```

Notes on what changed against HEAD, so a reviewer can check it is only the pins of spec 5.2: the import (`TableList` out, `Flag`, `TableOfTables` in); lines 60-96 (the 07.2.1 `workflow` tests) replaced by the tests of spec 5.1; the six `workflow` rows of `test_read_profile_refuses` (four kept as they were, `integrate` and `add` kept with new ids, two rows added); `_NOT_A_TABLE_LIST` and the `workflow.task.*` rows of `test_a_workflow_refusal_says_what_is_accepted`; the `workflow` entry of `_MANY_MISTAKES` and its lines of the expected list; `_refused`; `_document`. `test_workflow_not_a_table_comes_after_check` and everything outside `workflow` are byte-for-byte as before. The spec's `test_the_names_of_a_flow_are_not_judged` example (`remove = [...]` with `steps = []`) is split into separate rows: written together they would be refused by `cannot be combined with remove`.

Replace the whole of `tests/modules/profile/domain/test_published.py` with:

```python
import pytest

from unlit.modules.profile.domain.published import KEYS, PHASES, Key, Profile


def test_the_phases_are_these_eight_in_order():
    assert PHASES == ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def test_as_document_has_every_key():
    assert Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
    ).as_document() == {
        "version": 1,
        "run": {"base_branch": None, "max_concurrent": 4, "isolation": "auto"},
        "verify": {"commands": []},
        "harness": {"timeout": None, "timeouts": {}},
        "docs": {"specs": "docs/superpowers/specs", "plans": "docs/superpowers/plans"},
        "check": {"commands": [], "max_fixes": 2, "protected": []},
    }


def test_as_document_shows_the_check_table():
    document = Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans",
        check_commands=("a", "b"), check_max_fixes=3, check_protected=("x/",),
    ).as_document()
    assert document["check"] == {"commands": ["a", "b"], "max_fixes": 3, "protected": ["x/"]}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check"]


def _profile(**edits) -> Profile:
    return Profile(
        version=1, base_branch=None, max_concurrent=4, isolation="auto", verify_commands=(), harness_timeout=None,
        harness_timeouts=(), specs_dir="docs/superpowers/specs", plans_dir="docs/superpowers/plans", **edits,
    )


def test_as_document_shows_the_flows_that_wrote_a_key():
    step = {"changelog": {"after": "review"}}
    document = _profile(flows=(
        ("quick", {"name": "quick", "remove": ["spec"]}),
        ("idle", {"name": "idle"}),
        ("task", {"name": "task", "verify": False, "step": step}),
    )).as_document()
    assert document["workflow"] == {"quick": {"remove": ["spec"]}, "task": {"verify": False, "step": step}}
    assert list(document) == ["version", "run", "verify", "harness", "docs", "check", "workflow"]


@pytest.mark.parametrize("flows", [
    pytest.param((), id="no flow"),
    pytest.param((("task", {"name": "task"}), ("quick", {"name": "quick"})), id="flows that wrote no key"),
])
def test_a_profile_without_a_written_flow_has_no_task_edits_and_no_workflow(flows):
    profile = _profile(flows=flows)
    assert profile.task_edits is None
    assert list(profile.as_document()) == ["version", "run", "verify", "harness", "docs", "check"]


@pytest.mark.parametrize("flows, edits", [
    pytest.param((("quick", {"name": "quick", "verify": False}),), None, id="no flow named task"),
    pytest.param((("task", {"name": "task"}),), None, id="task wrote no key"),
    pytest.param((("quick", {"name": "quick", "verify": False}), ("task", {"name": "task", "steps": ["plan"]})),
                 {"name": "task", "steps": ["plan"]}, id="task beside another flow"),
])
def test_task_edits_is_the_document_of_the_flow_task(flows, edits):
    assert _profile(flows=flows).task_edits == edits


def test_task_edits_and_as_document_are_fresh():
    step = {"a": {"prompt": "p.md"}}
    quick = {"name": "quick", "remove": ["spec"]}
    task = {"name": "task", "steps": ["plan"], "step": step}
    profile = _profile(flows=(("quick", quick), ("task", task)))
    edits = profile.task_edits
    edits["steps"].append("x")
    edits["verify"] = False
    shown = profile.as_document()["workflow"]
    shown["quick"]["remove"].append("y")
    shown["task"]["steps"].append("z")
    shown["task"]["colour"] = 1
    assert (quick, task) == ({"name": "quick", "remove": ["spec"]}, {"name": "task", "steps": ["plan"], "step": step})
    assert profile.task_edits == {"name": "task", "steps": ["plan"], "step": step}
    assert profile.as_document()["workflow"] == {"quick": {"remove": ["spec"]}, "task": {"steps": ["plan"], "step": step}}
    assert (profile.task_edits["step"] is step, profile.as_document()["workflow"]["task"]["step"] is step) == (True, True)


def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]


def test_the_key_catalogue_is_this_table():
    assert KEYS == (
        Key("version", "integer", "1", "exactly 1", "the version of the profile format"),
        Key("run.base_branch", "string", "the repository's default branch", "a non-empty string",
            "the branch stories are based on and merged into"),
        Key("run.max_concurrent", "integer", "4", "1 or more", "how many stories run at once"),
        Key("run.isolation", "string", "auto", "one of auto, bwrap, unshare, none", "how a story's commands are isolated"),
        Key("verify.commands", "list of strings", "[]", "a list of non-empty strings", "the commands that gate a story"),
        Key("harness.timeout", "integer", "the engine's default", "an integer from 60 to 86400",
            "seconds a harness phase may run"),
        Key("harness.timeouts.<phase>", "integer per phase name", "unset",
            "an integer from 60 to 86400, under one of the phases "
            "explore, spec, validate_spec, plan, validate_plan, implement, review, resolve",
            "seconds one named phase may run, overriding harness.timeout"),
        Key("docs.specs", "string", "docs/superpowers/specs", "a non-empty relative path", "the folder holding specs"),
        Key("docs.plans", "string", "docs/superpowers/plans", "a non-empty relative path", "the folder holding plans"),
        Key("check.commands", "list of strings", "[]", "a list of non-empty strings",
            "the checker commands; none means no checker"),
        Key("check.max_fixes", "integer", "2", "an integer from 1 to 5",
            "how many times the fixer may run for one subtask"),
        Key("check.protected", "list of strings", "[]", "a list of non-empty relative paths with no `..` part",
            "what the fixer may not change"),
        Key("workflow.<flow>.steps", "list of strings",
            "[explore, spec, validate_spec, plan, validate_plan, implement, review]", "a list of non-empty strings",
            "the steps that do the work of a flow, in order"),
        Key("workflow.<flow>.remove", "list of strings", "[]", "a list of non-empty strings",
            "the built-in steps a flow does not run"),
        Key("workflow.<flow>.verify", "boolean", "true", "a boolean",
            "whether the verification suite runs on a flow's subtasks"),
        Key("workflow.<flow>.step", "table of tables", "{}", "a table of tables",
            "what a flow's own steps are, and what changes of its built-in ones"),
    )
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/domain/test_published.py`
Expected: FAIL, for these reasons and no others:
- every test that builds `Profile(flows=...)` or reads `profile.flows`: `TypeError: Profile.__init__() got an unexpected keyword argument 'flows'` / `AttributeError: 'Profile' object has no attribute 'flows'`;
- the new accepted-document tests and most new refusal rows: `ProfileInvalid` with `workflow.quick` / `is not a key of the profile` or `workflow.task.steps` (`verify`, `step`) / `is not a key of the profile`, or the old messages;
- `test_every_key_is_listed_once`, `test_the_key_catalogue_is_this_table`: the old two `workflow.task.*` keys;
- `test_a_refusal_says_exactly_what_the_catalogue_accepts[workflow.task.add]`: `KeyError: <class '...TableList'>` in `_refused`.

Every test outside `workflow` (the `check`, `harness`, `run` rows, `test_workflow_not_a_table_comes_after_check`, `test_as_document_has_every_key`) still passes.

- [ ] **Step 6: Change the settings**

Replace the whole of `unlit/modules/profile/domain/settings.py` with:

```python
from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

PHASES = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review", "resolve")


def _is_text(value: object) -> bool:
    return isinstance(value, str) and value != ""


@dataclass(frozen=True)
class Whole:
    low: int
    high: int | None = None
    type = "integer"

    @property
    def accepts(self) -> str:
        if self.low == self.high:
            return f"exactly {self.low}"
        if self.high is None:
            return f"{self.low} or more"
        return f"an integer from {self.low} to {self.high}"

    def holds(self, value: object) -> bool:
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and value >= self.low
            and (self.high is None or value <= self.high)
        )


@dataclass(frozen=True)
class Text:
    type = "string"
    accepts = "a non-empty string"

    def holds(self, value: object) -> bool:
        return _is_text(value)


@dataclass(frozen=True)
class OneOf:
    options: tuple[str, ...]
    type = "string"

    @property
    def accepts(self) -> str:
        return "one of " + ", ".join(self.options)

    def holds(self, value: object) -> bool:
        return value in self.options


@dataclass(frozen=True)
class TextList:
    type = "list of strings"
    accepts = "a list of non-empty strings"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(_is_text(item) for item in value)


@dataclass(frozen=True)
class Flag:
    type = "boolean"
    accepts = "a boolean"

    def holds(self, value: object) -> bool:
        return isinstance(value, bool)


@dataclass(frozen=True)
class TableOfTables:
    type = "table of tables"
    accepts = "a table of tables"

    def holds(self, value: object) -> bool:
        return isinstance(value, Mapping) and all(isinstance(item, Mapping) for item in value.values())


@dataclass(frozen=True)
class RelativePath:
    type = "string"
    accepts = "a non-empty relative path"

    def holds(self, value: object) -> bool:
        return _is_text(value) and not str(value).startswith("/")


def _is_relative_path(value: object) -> bool:
    return _is_text(value) and not str(value).startswith("/") and ".." not in str(value).split("/")


@dataclass(frozen=True)
class RelativePathList:
    type = "list of strings"
    accepts = "a list of non-empty relative paths with no `..` part"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(_is_relative_path(item) for item in value)


Rule = Whole | Text | OneOf | TextList | Flag | TableOfTables | RelativePath | RelativePathList


@dataclass(frozen=True)
class Setting:
    name: str
    rule: Rule
    meaning: str
    default: object = None
    unset: str = "unset"
    per: tuple[str, ...] = ()

    @property
    def type(self) -> str:
        return self.rule.type + (" per phase name" if self.per else "")

    @property
    def accepts(self) -> str:
        return self.rule.accepts + (f", under one of the phases {', '.join(self.per)}" if self.per else "")

    @property
    def shown_default(self) -> str:
        if self.default is None:
            return self.unset
        if isinstance(self.default, bool):
            return "true" if self.default else "false"
        if isinstance(self.default, tuple):
            return "[" + ", ".join(self.default) + "]"
        if isinstance(self.default, Mapping):
            return "{}"
        return str(self.default)


_TIMEOUT = Whole(60, 86400)
_BUILT_IN_STEPS = ("explore", "spec", "validate_spec", "plan", "validate_plan", "implement", "review")


SETTINGS: tuple[Setting, ...] = (
    Setting("version", Whole(1, 1), "the version of the profile format", default=1),
    Setting("run.base_branch", Text(), "the branch stories are based on and merged into",
            unset="the repository's default branch"),
    Setting("run.max_concurrent", Whole(1), "how many stories run at once", default=4),
    Setting("run.isolation", OneOf(("auto", "bwrap", "unshare", "none")), "how a story's commands are isolated",
            default="auto"),
    Setting("verify.commands", TextList(), "the commands that gate a story", default=()),
    Setting("harness.timeout", _TIMEOUT, "seconds a harness phase may run", unset="the engine's default"),
    Setting("harness.timeouts.<phase>", _TIMEOUT, "seconds one named phase may run, overriding harness.timeout",
            per=PHASES),
    Setting("docs.specs", RelativePath(), "the folder holding specs", default="docs/superpowers/specs"),
    Setting("docs.plans", RelativePath(), "the folder holding plans", default="docs/superpowers/plans"),
    Setting("check.commands", TextList(), "the checker commands; none means no checker", default=()),
    Setting("check.max_fixes", Whole(1, 5), "how many times the fixer may run for one subtask", default=2),
    Setting("check.protected", RelativePathList(), "what the fixer may not change", default=()),
    Setting("workflow.<flow>.steps", TextList(), "the steps that do the work of a flow, in order",
            default=_BUILT_IN_STEPS),
    Setting("workflow.<flow>.remove", TextList(), "the built-in steps a flow does not run", default=()),
    Setting("workflow.<flow>.verify", Flag(), "whether the verification suite runs on a flow's subtasks", default=True),
    Setting("workflow.<flow>.step", TableOfTables(), "what a flow's own steps are, and what changes of its built-in ones",
            default=MappingProxyType({})),
)
```

`TableList` is gone. `shown_default` checks `bool` before the final `str()` (so `True` shows `true`) and `Mapping` after `tuple`; every existing shown default is unchanged (`1`, `4`, `auto`, `[]`, `2`, the folder names, `unset` texts).

- [ ] **Step 7: Change `Profile`**

Replace the whole of `unlit/modules/profile/domain/published.py` with:

```python
from collections.abc import Mapping
from dataclasses import dataclass

from unlit.modules.profile.domain.settings import PHASES as PHASES
from unlit.modules.profile.domain.settings import SETTINGS

PHASE_KEY = next(setting.name for setting in SETTINGS if setting.per)

_COPIED = ("steps", "remove")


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


def _wrote(flow: Mapping[str, object]) -> bool:
    return any(key != "name" for key in flow)


def _fresh(flow: Mapping[str, object]) -> dict[str, object]:
    return {key: list(value) if key in _COPIED and isinstance(value, list) else value for key, value in flow.items()}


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
    flows: tuple[tuple[str, Mapping[str, object]], ...] = ()

    @property
    def task_edits(self) -> dict[str, object] | None:
        """The document of the flow `task`, `{"name": "task"}` followed by the keys the file wrote, as a new dict whose
        `steps` and `remove` lists are new lists and whose `step` table is the one the profile holds; `None` when the
        profile has no flow `task` or that flow wrote no key."""
        return next((_fresh(flow) for name, flow in self.flows if name == "task" and _wrote(flow)), None)

    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `workflow` table comes after `check`
        only when a flow wrote a key, holding `{<flow>: <the keys it wrote>}` for each such flow in the order of
        `flows`, with new `steps` and `remove` lists and the step tables the profile holds."""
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
        written = {
            name: {key: value for key, value in _fresh(flow).items() if key != "name"}
            for name, flow in self.flows
            if _wrote(flow)
        }
        if written:
            document["workflow"] = written
        return document
```

- [ ] **Step 8: Change `read_profile`**

Replace the whole of `unlit/modules/profile/application/logic/read_profile.py` with:

```python
from collections.abc import Mapping

from unlit.modules.profile.application.logic.prompt_paths import prompt_path_problem
from unlit.modules.profile.domain.errors import ProfileInvalid
from unlit.modules.profile.domain.published import PHASE_KEY, Problem, Profile
from unlit.modules.profile.domain.settings import PHASES, SETTINGS, Setting

_BY_NAME = {setting.name: setting for setting in SETTINGS}
_PHASE_PREFIX = PHASE_KEY.removesuffix("<phase>")
_TOP = tuple(dict.fromkeys(name.split(".")[0] for name in _BY_NAME))
_FLOW_PREFIX = "workflow.<flow>."
_FLOW_KEYS = tuple(name.removeprefix(_FLOW_PREFIX) for name in _BY_NAME if name.startswith(_FLOW_PREFIX))
_ENGINE_FLOWS = ("integrate", "repair")
_FIRST_CHARACTERS = "abcdefghijklmnopqrstuvwxyz"
_NAME_CHARACTERS = _FIRST_CHARACTERS + "0123456789_"
_NOT_A_FLOW_NAME = "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"

_Found = tuple[object, tuple[Problem, ...]]
_Table = tuple[Mapping[str, object], tuple[Problem, ...]]
_Flow = tuple[str, Mapping[str, object]]


def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default. Refuses with `ProfileInvalid`, naming
    every problem at once, when the document holds a key the profile does not have, a table that is not one, a value its
    setting does not accept, a time limit under a name that is not a phase, a flow under a name that is not a flow name
    or is the engine's own workflow, a flow that writes both steps and remove, or a step's prompt that is not a path or
    not a relative path with no '..' part. The problems come in this order: the unknown top-level keys, in the
    document's order; then, for each of the tables run, verify, harness, docs, check in that order, that it is not a
    table or its unknown keys, in the document's order; then that workflow is not a table, or, for each flow in the
    document's order, that its name is refused, that it is not a table or its unknown keys, a table refused being
    neither read nor reported further; then the values, in the order of the keys of the profile, those of
    harness.timeouts being first the names that are not phases and then the values of the phases, both in the
    document's order; then, flow by flow in the document's order, the values of steps, remove, verify and step, that
    steps and remove are both written, and the prompts of its step tables in their order. Each flow is handed on as
    `{"name": <flow>}` followed by the keys the file wrote, each the value it held; nothing of a step table but its
    prompt is judged."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
    flows, flows_table = _workflow(document)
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
    read = tuple(_flow(name, table) for name, table in flows)
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *flows_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems,
        *(problem for _, flow_problems in read for problem in flow_problems),
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
        flows=tuple(flow for flow, _ in read),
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


def _is_flow_name(name: object) -> bool:
    return (
        isinstance(name, str)
        and 1 <= len(name) <= 40
        and name[0] in _FIRST_CHARACTERS
        and all(character in _NAME_CHARACTERS for character in name)
    )


def _workflow(document: Mapping[str, object]) -> tuple[tuple[_Flow, ...], tuple[Problem, ...]]:
    value = document.get("workflow", {})
    if not isinstance(value, Mapping):
        return (), (Problem("workflow", "must be a table"),)
    flows: list[_Flow] = []
    problems: list[Problem] = []
    for name, table in value.items():
        key = f"workflow.{name}"
        if not _is_flow_name(name):
            problems.append(Problem(key, _NOT_A_FLOW_NAME))
        elif name in _ENGINE_FLOWS:
            problems.append(Problem(key, "is the engine's own workflow"))
        elif not isinstance(table, Mapping):
            problems.append(Problem(key, "must be a table"))
        else:
            flows.append((name, table))
            problems.extend(_unknown(table, _FLOW_KEYS, key + "."))
    return tuple(flows), tuple(problems)


def _flow(name: str, table: Mapping[str, object]) -> tuple[_Flow, tuple[Problem, ...]]:
    prefix = f"workflow.{name}."
    values = tuple(
        problem
        for key in _FLOW_KEYS
        for problem in _read(table, key, prefix + key, _BY_NAME[_FLOW_PREFIX + key])[1]
    )
    combined = (Problem(prefix + "steps", "cannot be combined with remove"),) if "steps" in table and "remove" in table else ()
    return (name, {"name": name, **table}), (*values, *combined, *_prompts(prefix, table.get("step")))


def _prompts(prefix: str, steps: object) -> tuple[Problem, ...]:
    if not isinstance(steps, Mapping) or not _BY_NAME[_FLOW_PREFIX + "step"].rule.holds(steps):
        return ()
    found = ((step, prompt_path_problem(table["prompt"])) for step, table in steps.items() if "prompt" in table)
    return tuple(Problem(f"{prefix}step.{step}.prompt", message) for step, message in found if message is not None)
```

Why the pieces are shaped this way:
- `_FLOW_KEYS` is `("steps", "remove", "verify", "step")`, taken from `SETTINGS` order, so a flow's value problems always come in that order whatever the file's order (spec 3.4 point 5), while its unknown keys come in the file's order (point 4).
- `_read` is the existing helper: it reports `must be <accepts>` only for a key that is written.
- `{"name": name, **table}`: a valid flow has no `name` key (it would be an unknown key), so nothing is overwritten; every value is the object the file held, nothing is added (Global Constraints).
- Name characters are checked against an explicit `a-z0-9_` set, not `str.isalnum`, which would let `â` through.

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile/application/logic/ tests/modules/profile/domain/test_published.py`
Expected: PASS (every test of those files).

- [ ] **Step 9: Turn the remaining pins**

`tests/modules/profile/domain/test_settings.py`:

1. Remove `TableList,` from the import block.
2. Remove the row `pytest.param(TableList(), "list of tables", "a list of tables", id="a list of tables"),` from `test_a_rule_says_its_type_and_what_it_accepts`.
3. Delete the whole of `test_table_list` (its `@pytest.mark.parametrize` block and the function).
4. Replace `test_the_settings_are_these_fourteen_in_order` with:

```python
def test_the_settings_are_these_sixteen_in_order():
    assert [s.name for s in SETTINGS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]
```

5. Append at the end of the file:

```python
@pytest.mark.parametrize("setting, shown", [
    pytest.param(next(s for s in SETTINGS if s.name == "workflow.<flow>.verify"), "true", id="verify is shown true"),
    pytest.param(next(s for s in SETTINGS if s.name == "workflow.<flow>.step"), "{}", id="step is shown as a table"),
    pytest.param(Setting("x", Flag(), "a flag that is off", default=False), "false", id="a false flag is shown false"),
])
def test_a_flag_and_a_table_default_are_shown_as_toml(setting: Setting, shown: str):
    assert setting.shown_default == shown


def test_the_default_step_table_of_a_flow_cannot_be_changed():
    default = next(s for s in SETTINGS if s.name == "workflow.<flow>.step").default
    with pytest.raises(TypeError):
        default["x"] = {}
```

`tests/modules/profile/application/test_explain.py`: replace lines 8-10 (`ALL = ...`) with

```python
ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
       "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step")
```

and the row of line 31 with

```python
    pytest.param("workflow", ["workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify",
                              "workflow.<flow>.step"], id="the workflow table explains its four keys"),
```

`tests/acceptance/test_profile.py`:

1. Replace lines 11-17 (`REMOVED`, `BAD_REMOVAL`, `EDITED`, `INLINE_ADD`) with:

```python
FLOWS = (
    'version = 1\n\n[workflow.quick]\nremove = ["spec", "validate_spec", "plan", "validate_plan"]\n\n'
    '[workflow.task]\nverify = false\n\n'
    '[workflow.task.step.changelog]\nafter = "review"\nprompt = ".unlit/prompts/changelog.md"\nblocks = false\n'
)
ENGINE_FLOW = 'version = 1\n\n[workflow.integrate]\nverify = false\n'
BAD_FLOW_NAME = 'version = 1\n\n[workflow.quick-fix]\nverify = false\n'
BAD_PROMPT = 'version = 1\n\n[workflow.task.step.changelog]\nafter = "review"\nprompt = "../x.md"\n'
EMPTY_TASK = 'version = 1\n\n[workflow.task]\n'
```

2. Replace the four rows `a removal is printed under the workflow table`, `a removal not in a list fails the check`, `an array of tables is printed as written`, `one inline add table is refused` (lines 85-100) with:

```python
    pytest.param(FLOWS, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"workflow": {
                     "quick": {"remove": ["spec", "validate_spec", "plan", "validate_plan"]},
                     "task": {"verify": False, "step": {"changelog": {
                         "after": "review", "prompt": ".unlit/prompts/changelog.md", "blocks": False}}}}}}},
                 id="two flows are printed under the workflow table"),
    pytest.param(ENGINE_FLOW, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.integrate", "message": "is the engine's own workflow"}]}},
                 id="the engine's own workflow is refused"),
    pytest.param(BAD_FLOW_NAME, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.quick-fix",
                      "message": "is not a flow name: 1 to 40 characters of a-z, 0-9 and _, starting with a letter"}]}},
                 id="a flow name with a hyphen is refused"),
    pytest.param(BAD_PROMPT, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "workflow.task.step.changelog.prompt",
                      "message": "must be a relative path with no '..' part"}]}},
                 id="a prompt out of the repository is refused"),
```

3. Replace the row `explaining workflow lists and explains its two keys` (lines 101-108) with:

```python
    pytest.param(VALID, ["profile", "explain", "workflow"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "workflow.<flow>.steps", "type": "list of strings",
                      "default": "[explore, spec, validate_spec, plan, validate_plan, implement, review]",
                      "accepts": "a list of non-empty strings", "meaning": "the steps that do the work of a flow, in order"},
                     {"name": "workflow.<flow>.remove", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the built-in steps a flow does not run"},
                     {"name": "workflow.<flow>.verify", "type": "boolean", "default": "true",
                      "accepts": "a boolean", "meaning": "whether the verification suite runs on a flow's subtasks"},
                     {"name": "workflow.<flow>.step", "type": "table of tables", "default": "{}",
                      "accepts": "a table of tables",
                      "meaning": "what a flow's own steps are, and what changes of its built-in ones"},
                 ]}},
                 id="explaining workflow lists and explains its four keys"),
```

4. In `test_explaining_every_key_lists_the_keys`, replace the `[-5:]` list with:

```python
    assert [key["name"] for key in document["data"]["keys"]][-5:] == [
        "check.protected", "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify",
        "workflow.<flow>.step",
    ]
```

5. Leave `test_a_profile_without_a_workflow_table_prints_none` as it is, and add right after it:

```python
def test_a_flow_with_no_key_prints_no_workflow(client, tmp_path: Path):
    (tmp_path / "unlit.toml").write_text(EMPTY_TASK, encoding="utf-8")
    (tmp_path / "plain.toml").write_text("version = 1\n", encoding="utf-8")
    result = client(["profile", "check", str(tmp_path / "unlit.toml")])
    plain = client(["profile", "check", str(tmp_path / "plain.toml")])
    assert (result.exit_code, json.loads(result.stdout)["data"]["profile"]) == (0, json.loads(plain.stdout)["data"]["profile"])
```

Run: `export TMPDIR=/home/mtts/.cache/ur-tmp; uv run pytest -q tests/modules/profile tests/acceptance/test_profile.py`
Expected: PASS.

- [ ] **Step 10: Run the three gates**

Run:

```bash
export TMPDIR=/home/mtts/.cache/ur-tmp
timeout 1800 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all green. If any test outside the pins of spec 5.2 is red, stop and report it (spec 5.2: "Any other test that turns red is a defect of this card"). If `ruff` reports line length (`E501`) on a line of this plan's code, wrap it in the file's existing style; never add a `# noqa`. If `xarch check --strict` reports a finding, follow its `fix:` line; do not move code to escape a rule.

Also confirm nothing outside the module changed: `git status --short` lists only the ten files of the File Structure table.

- [ ] **Step 11: Commit**

The `Plan-Hash` value is the trailer of the run's docs commit of this plan; read it with:

```bash
git log -1 --format='%(trailers:key=Plan-Hash,valueonly)' -- docs/superpowers/plans/07-2-4-profile-a-table-eea06457.md
```

Then:

```bash
git add unlit/modules/profile/domain/settings.py unlit/modules/profile/domain/published.py \
  unlit/modules/profile/application/logic/prompt_paths.py unlit/modules/profile/application/logic/read_profile.py \
  tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/logic/test_prompt_paths.py \
  tests/modules/profile/application/logic/test_read_profile.py \
  tests/modules/profile/application/test_explain.py tests/acceptance/test_profile.py
git commit -m "profile: a table of flows" -m "Plan-Hash: <the value read above>"
```

---

## Self-review against the spec

- **3.1 rules**: `Flag`, `TableOfTables` (Step 3, tests Step 1); `TableList` deleted and out of `Rule` (Step 6, its tests Step 9).
- **3.2 settings**: four settings, order, defaults, meanings (Step 6); `shown_default` for `bool` and `Mapping` (Step 6, `test_a_flag_and_a_table_default_are_shown_as_toml`); immutable `step` default (`test_the_default_step_table_of_a_flow_cannot_be_changed`); no `per` (`test_only_the_per_phase_setting_names_phases` untouched); `KEYS` and `explain` (Steps 5, 9).
- **3.3 `Profile`**: `flows` last, `task_edits`, `as_document` (Step 7; `test_published.py` Step 5).
- **3.4 `read_profile`**: points 1-4, 5-7, order of problems, nothing added, docstring (Step 8; rows Step 5).
- **3.5 `prompt_paths`**: both functions, every listed row (Step 4).
- **3.6 no difference**: `test_a_profile_with_no_flow_has_no_workflow_in_its_document`, `test_a_flow_with_no_key_prints_no_workflow`, `test_a_profile_without_a_workflow_table_prints_none` untouched, `test_as_document_has_every_key` untouched.
- **4 error paths**: acceptance rows (Step 9).
- **5.1 / 5.2**: every named test is written; every turned pin is listed in Steps 5 and 9 and nothing else is changed.
- **6 out of scope**: no prompt file is read, no flow meaning is judged, `lookup.py` is unchanged.
<!-- task-pipeline: validated -->
