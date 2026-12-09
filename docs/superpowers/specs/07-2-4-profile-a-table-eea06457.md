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
