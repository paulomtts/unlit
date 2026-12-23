# 8.7 profile: the `[resources]` keys of `unlit.toml`: design

Card `2c31d0f3`, Task 8.7 of the M08 re-cut plan. Parent design:
`docs/superpowers/specs/2026-12-16-m08-run-ergonomics-recut-design.md` on the branch `docs/m08-recut-spec`
(read it with `git show docs/m08-recut-spec:<path>`), sections 8.2 ("The settings", lines 201-250) and 13
question 7 (line 557). Parent plan: `docs/superpowers/plans/2026-12-16-m08-run-ergonomics-recut.md` on the same
branch, "Global Constraints" (lines 20-42) and "Task 8.7" (lines 965-987).

## 0. Step limit (read first)

In EVERY step of this card (spec, plan, implement, review), never run the whole suite (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/` or `tests/modules/`. A step has a 30-minute limit, and the whole suite with
the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the
test files this card names (section 6), plus `uv run ruff check` and `uv run xarch check --strict`. The run's own
verify step runs the full gate after review. The reviewer does not run the suite either.

The plan written from this spec MUST open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Implement and review obey that line even where a methodology text says to run the project's whole suite.

## 1. What it delivers

A repository's profile, `unlit.toml`, accepts a `[resources]` table with three keys that can only lower what the
machine allows (parent 8.2, lines 215-222):

```toml
[resources]
gates_max = 2         # an integer from 1 to 64
agents_max = 4        # an integer from 1 to 64
gate_nice = 15        # an integer from 0 to 19
```

This card only makes the profile read, check, explain and show these keys. Nothing uses them yet: the walk reads
them in Task 8.8 (sibling card).

## 2. The three settings

Three new entries of the settings catalogue (`SETTINGS` in `unlit/modules/profile/domain/settings.py`), each with no
default (`default=None`):

| Name | Rule | Accepts (as `unlit profile explain` shows it) | Meaning | Shown default |
|---|---|---|---|---|
| `resources.agents_max` | `Whole(1, 64)` | `an integer from 1 to 64` | `the most agent steps one run of this repository runs at once` | `the machine's limit` |
| `resources.gates_max` | `Whole(1, 64)` | `an integer from 1 to 64` | `the most verification suites one run of this repository runs at once` | `the machine's limit` |
| `resources.gate_nice` | `Whole(0, 19)` | `an integer from 0 to 19` | `the niceness verification commands run at` | `the machine's value` |

The type of each is `integer`. The values and texts are verbatim from the card and plan Task 8.7 (plan lines
974-977). The ranges are the parent's (8.2, lines 210-212 and 219-221).

**Order of the keys.** The three come, in the order `agents_max`, `gates_max`, `gate_nice`, after `check.protected`
and before `workflow.<flow>.steps`. So the full catalogue is nineteen keys:

```
version, run.base_branch, run.max_concurrent, run.isolation, verify.commands, harness.timeout,
harness.timeouts.<phase>, docs.specs, docs.plans, check.commands, check.max_fixes, check.protected,
resources.agents_max, resources.gates_max, resources.gate_nice,
workflow.<flow>.steps, workflow.<flow>.remove, workflow.<flow>.verify, workflow.<flow>.step
```

This order is what `unlit profile explain` lists, what an unknown key's message lists as the known keys, and the
order in which values are checked. The acceptance test `tests/acceptance/test_profile.py`
`test_explaining_every_key_lists_the_keys` asserts the last five names, from `check.protected`; with the three new keys
before the workflow keys the last five become `resources.gate_nice` and the four workflow keys, so that test fails
and is edited in this card (see section 6, test 15).

## 3. Observable behavior

### 3.1 Reading (`read_profile`)

- No `[resources]` table: the profile's three values are `None` (unset). Every existing profile reads as before.
- `[resources]` with `gates_max = 2`: the profile's `gates_max` is `2`; the other two stay `None`. The same for
  each key alone and for all three together, each read as written.
- A value outside its rule is refused with `ProfileInvalid`, the problem being
  `Problem("resources.<key>", "must be " + <accepts>)`:
  - `gates_max = 0` → `Problem("resources.gates_max", "must be an integer from 1 to 64")`;
  - `gates_max = 65`, `agents_max = 0`, `agents_max = 65` → the same message under their keys;
  - `gate_nice = 20` → `Problem("resources.gate_nice", "must be an integer from 0 to 19")`;
  - `gate_nice = -1` → the same; `gate_nice = 0` and `gate_nice = 19` are accepted (the bounds are inclusive);
  - a non-integer (`"two"`, `2.0`, `true`) → the same message as an out-of-range integer (the `Whole` rule refuses
    booleans and floats).
- An unknown key of the table, for example `[resources] mode = "fixed"`, is refused with
  `Problem("resources.mode", "is not a key of the profile")`. (`mode` is a key of the machine file, parent 8.2 line
  209, not of the profile: the profile has exactly three resources keys.)
- `resources = 3` (not a table) is refused with `Problem("resources", "must be a table")`.
- Before this card, `[resources]` as a whole is refused as `Problem("resources", "is not a key of the profile")`.
  That is the failure the new tests see first ("Fails with: unknown key resources.gates_max", plan line 985).

**Problem order** (extends the contract stated in `read_profile`'s docstring; all problems come at once):

1. unknown top-level keys, in the document's order;
2. for each of the tables run, verify, harness, docs, check, **resources**, in that order: that it is not a table,
   or its unknown keys in the document's order;
3. that workflow is not a table, or each flow's name and table problems (unchanged);
4. the values, in the order of the keys of the catalogue (section 2), so the three resources values come after
   `check.protected` and before any flow's values;
5. the flows' values (unchanged).

`read_profile`'s docstring is updated to say this, naming resources in both lists.

### 3.2 The profile value (`Profile`)

`Profile` in `unlit/modules/profile/domain/published.py` gains three defaulted fields:
`agents_max: int | None = None`, `gates_max: int | None = None`, `gate_nice: int | None = None`. Every existing
`Profile(...)` construction, all by keyword, keeps working unchanged.

### 3.3 The document (`Profile.as_document`, shown by `unlit profile check`)

- When all three are `None`: the document has no `resources` key at all. The document of every existing profile is
  unchanged, key for key and in order.
- When at least one is set: the document has a `resources` table after `check` and before `workflow` (if any),
  holding all three keys in the order `agents_max`, `gates_max`, `gate_nice`, an unset one shown as `None`
  (JSON `null`), the way `harness.timeout` is shown when unset. Example: `gates_max=2` alone gives
  `"resources": {"agents_max": None, "gates_max": 2, "gate_nice": None}`.
- `as_document`'s docstring is updated to state this contract.

### 3.4 Explaining (`unlit profile explain`)

- No key: lists the nineteen keys of section 2, in that order.
- `explain resources`: lists `resources.agents_max`, `resources.gates_max`, `resources.gate_nice` (the table explains
  its keys, as `explain check` does today).
- `explain resources.gates_max`: that key alone, with the type, shown default, accepts and meaning of section 2.
- An unknown key lists the nineteen known keys.

These follow from the catalogue; `explain`'s code is not expected to change.

## 4. Error paths

All refusals are `ProfileInvalid` carrying `Problem`s, as for every other key; the CLI already prints them as an
invalid profile. No new error type, no new message shape. Section 3.1 lists every message.

## 5. Out of scope

- The machine file (`config.toml`) and its `[resources]` keys, `mode` and `"auto"`: other cards of M08 (Story 6).
- Using the keys: the project ceiling and the gate niceness a walk applies, the port `ProjectCaps` and its adapter:
  Task 8.8 (sibling card). This card touches nothing under `unlit/modules/workflow/` or `unlit/bootstrap/`.
- Recording the keys in the run: not done; the profile is read live (parent 13 question 7, line 557; 8.2 lines
  243-245).
- The warning when a profile cannot be read at claim time (8.2 line 245): Task 8.8.
- `architecture/unlit/unlit.yaml` (the xarch profile) is not edited (parent 14, lines 574-575).
- This repository's own `unlit.toml` is not changed.
- `README.md` documentation of the table: optional, not required by this card.
- Guards, `tests/architecture/`, `tests/scenario/`, workflow digests, `SCHEMA_VERSION`: not touched.

## 6. Tests

Every test runs real profile code; nothing is faked (the profile has no edges here). The plan's steps run only
these files:

```
uv run pytest -q tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/application/test_explain.py \
  tests/cli/commands/test_profile.py tests/acceptance/test_profile.py
```

`tests/acceptance/test_profile.py` is run and edited by test 15 only.

| # | Test (file :: name / row id) | Tier | Why this tier | Asserts |
|---|---|---|---|---|
| 1 | `tests/modules/profile/domain/test_settings.py` :: rename `test_the_settings_are_these_sixteen_in_order` to `test_the_settings_are_these_nineteen_in_order` | unit (domain) | the catalogue is a pure domain value | the list of section 2, in order |
| 2 | `tests/modules/profile/domain/test_published.py` :: `test_the_key_catalogue_is_this_table` (existing, extended) | unit (domain) | `KEYS` is derived in the domain | three new `Key` rows exactly as section 2 (type `integer`) |
| 3 | `test_published.py` :: new `a profile with no resources table has none in its document` (or `test_as_document_has_every_key` kept as is and its name left) | unit (domain) | `as_document` is a pure method | a profile with the three unset has no `resources` key; key order unchanged |
| 4 | `test_published.py` :: new row `a profile with gates_max set shows a resources table` | unit (domain) | same | `document["resources"] == {"agents_max": None, "gates_max": 2, "gate_nice": None}` and `list(document)` ends `..., "check", "resources"`; with a flow written, `resources` comes before `workflow` |
| 5 | `tests/modules/profile/application/logic/test_read_profile.py` :: row `gates_max = 2 is read` | unit (application logic) | `read_profile` is a pure function of a document | `read_profile({"resources": {"gates_max": 2}})` equals the default profile with `gates_max=2` |
| 6 | `test_read_profile.py` :: row all three read (`agents_max = 4`, `gates_max = 2`, `gate_nice = 15`) and bounds `gate_nice = 0`, `gate_nice = 19`, `agents_max = 64` accepted | unit (application logic) | same | each value read as written |
| 7 | `test_read_profile.py` :: refusal rows `gates_max = 0 is refused`, `gate_nice = 20 is refused`, plus `agents_max = 65`, `gate_nice = -1`, `gates_max = "two"` | unit (application logic) | same | the exact `Problem` of section 3.1 |
| 8 | `test_read_profile.py` :: row `an unknown key of resources is refused` | unit (application logic) | same | `{"resources": {"mode": "fixed"}}` → `[Problem("resources.mode", "is not a key of the profile")]` |
| 9 | `test_read_profile.py` :: row `resources that is not a table is refused` | unit (application logic) | same | `{"resources": 3}` → `[Problem("resources", "must be a table")]` |
| 10 | `test_read_profile.py` :: `test_the_problems_come_in_the_order_of_the_document_walk` (existing, extended) | unit (application logic) | pins the order contract of 3.1 | `_MANY_MISTAKES` gains `resources = {"zz": 1, "gate_nice": 20}`; `("resources.zz", "is not a key of the profile")` comes right after `check.yy` and before the workflow table problems; `("resources.gate_nice", "must be an integer from 0 to 19")` comes right after `check.protected` and before the flows' values |
| 11 | `test_read_profile.py` :: `test_a_refusal_says_exactly_what_the_catalogue_accepts` (existing, parametrized over `SETTINGS`) | unit (application logic) | already iterates the catalogue | gains three cases with no edit; must pass |
| 12 | `tests/modules/profile/application/test_explain.py` :: the `ALL` tuple gains the three names (section 2 order); new row `the resources table explains its keys` | application (through `wired.controller`) | explain is a use case of the controller | `explain()` lists nineteen; `explain("resources")` lists the three |
| 13 | `tests/cli/commands/test_profile.py` :: new row in `test_check`: `Checked(replace(_DEFAULTS, gates_max=2), True)` shows `"resources": {"agents_max": null, "gates_max": 2, "gate_nice": null}` (one-line JSON form) | CLI | `unlit profile check` prints `as_document`; the card names this file for "unlit profile shows the three" | the printed JSON holds the resources table |
| 14 | `tests/cli/commands/test_profile.py` :: new row: `Checked(_DEFAULTS, True)` output does not contain `"resources"` | CLI | same | an unset table is not printed |
| 15 | `tests/acceptance/test_profile.py` :: `test_explaining_every_key_lists_the_keys` (existing, edited) | acceptance | the whole CLI path lists the catalogue | the slice `[-5:]` becomes `[-8:]` and the expected list becomes `check.protected`, `resources.agents_max`, `resources.gates_max`, `resources.gate_nice`, then the four workflow keys; the assertion is made stricter, never looser |

Test 3 may reuse the existing `test_as_document_has_every_key` by adding the row id named by the card; if a test is
renamed or removed, every row of `docs/project/engine-test-map/` naming it is updated in this card (none names
`test_the_settings_are_these_sixteen_in_order` today).

## 7. Constraints inherited

From the parent plan's Global Constraints (lines 20-42) and the card:

- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; each touched
  docstring (`read_profile`, `Profile.as_document`) is updated to the new contract.
- Tests run real code; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/`
  are not edited.
- Nothing under `tests/scenario/`; no workflow digest change; `SCHEMA_VERSION` stays 1.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`.
- No test asserts on the wall clock.
- Before creating or moving a file: `uv run xarch where <path>` (no file is created by this card).
- Gates before the commit, within the step limit of section 0: the named tests, `uv run ruff check`,
  `uv run xarch check --strict`. Fix the code, never the check.
- Commit message: `feat(profile): a repository can lower the governor's ceilings and set the gate niceness`, with
  the `Plan-Hash` trailer the card branch needs and the `Co-Authored-By` trailer.

## 8. Files

- Modify: `unlit/modules/profile/domain/settings.py` (three `Setting` entries), `unlit/modules/profile/domain/published.py`
  (three `Profile` fields, `as_document`), `unlit/modules/profile/application/logic/read_profile.py` (read the table
  and the three values, pass them on, docstring).
- Test: `tests/modules/profile/domain/test_settings.py`, `tests/modules/profile/domain/test_published.py`,
  `tests/modules/profile/application/logic/test_read_profile.py`, `tests/modules/profile/application/test_explain.py`,
  `tests/cli/commands/test_profile.py`.
- Also edit: `tests/acceptance/test_profile.py` (test 15 only).
