STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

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

---

# 8.7 profile: the `[resources]` keys of `unlit.toml` Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** `unlit.toml` accepts a `[resources]` table with `agents_max`, `gates_max` (integers 1 to 64) and
`gate_nice` (integer 0 to 19); the profile reads, checks, explains and shows them, and nothing uses them yet.

**Architecture:** Three new `Setting` rows in the catalogue `SETTINGS` (`unlit/modules/profile/domain/settings.py`)
drive `KEYS`, `unlit profile explain`, the known top-level tables and the refusal messages with no other code. The
reader `read_profile` reads the `resources` table and its three values the way it reads `check`, in the problem order
of spec 3.1. `Profile` gains three keyword fields defaulting to `None`; `Profile.as_document` shows a `resources` table
after `check` only when one of the three is set.

**Tech Stack:** Python 3.13, pytest, `uv`, ruff, xarch.

**Spec:** `docs/superpowers/specs/8-7-profile-the-2c31d0f3.md` (copied in full above).

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
- The only test command of this card (or a subset of its files / `::test` ids):
  `uv run pytest -q tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/application/test_explain.py tests/cli/commands/test_profile.py tests/acceptance/test_profile.py`
  plus `uv run ruff check` and `uv run xarch check --strict`.
- At most about 300 changed lines of code and tests; the card is green on its own.
- No `#` comments in `unlit/` or `tests/` (tool directives stay). Docstrings state the contract only; the docstrings of
  `read_profile` and `Profile.as_document` are updated to the new contract.
- Tests run real code; no new `Fake*` class; `architecture/unlit/unlit.yaml`, the guards and `tests/architecture/` are
  not edited.
- Nothing under `tests/scenario/`, `unlit/modules/workflow/` or `unlit/bootstrap/`; no workflow digest change;
  `SCHEMA_VERSION` stays 1; this repository's own `unlit.toml` is not changed.
- Temporary files only through `tempfile`, `tmp_path` or the sandbox of `tests/fakes/edges.py`. No test asserts on the
  wall clock.
- No file is created or moved. One test is renamed (`test_the_settings_are_these_sixteen_in_order` →
  `test_the_settings_are_these_nineteen_in_order`); no row of `docs/project/engine-test-map/` names it (checked with
  `grep -rn test_the_settings_are docs/project/engine-test-map/`: no hit), so the map does not change.
- Never loosen an existing test: every edited assertion is the old one extended with the three new keys.
- Commit message: `feat(profile): a repository can lower the governor's ceilings and set the gate niceness`, with
  the `Plan-Hash` trailer the card branch needs and the `Co-Authored-By` trailer.

## Review Focus

1. `gate_nice = 0` is a real value, not "unset": a falsy-check (`if self.gate_nice`, `any(values)`) would drop the
   `resources` table from the document or read 0 as unset. Pinned by the `test_published.py` row
   `a niceness of zero is set and shows the table` and the `test_read_profile.py` row `gate_nice = 0 is accepted`
   (Task 1).
2. A boolean or float written where an integer belongs (`gates_max = true`, `gates_max = 2.0`) must be refused, not
   read as 1 or 2. Pinned by the refusal rows `a boolean gates_max is refused` and `a float agents_max is refused`
   (Task 1).
3. `mode = "auto"` (a machine-file key) copied into the profile's `[resources]` must be named as unknown, and an
   unknown key must come before a bad value of the same table. Pinned by the rows `an unknown key of resources is
   refused` and `an unknown key of resources comes before its bad values` (Task 1).
4. `resources` written as something other than a table (`3`, `[]`) must give one problem and no value problems, and
   must come after `check`'s and before `workflow`'s table problem. Pinned by the rows `resources that is not a table
   is refused`, `a list is not the resources table`, and `test_resources_not_a_table_comes_between_check_and_workflow`
   (Task 1).
5. Every existing profile (no `[resources]`) must read and print exactly as before: no `resources` key in the document
   and three `None` values. Pinned by the row `a profile with no resources table has none in its document`, the row
   `no resources table leaves the three unset`, and the CLI test
   `test_check_of_a_profile_with_no_resources_prints_no_resources_table` (Task 1).

---

### Task 1: the `[resources]` table: catalogue, `Profile`, reader and document

One task: the catalogue, the value, the reader and the document change together, and a reviewer could not approve one
without the others (the catalogue alone would let `[resources]` through unread).

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py:159` (add three `Setting` rows after `check.protected`)
- Modify: `unlit/modules/profile/domain/published.py:241-242` (three `Profile` fields), `:265-287` (`as_document`)
- Modify: `unlit/modules/profile/application/logic/read_profile.py:23-72` (`read_profile`)
- Test: `tests/modules/profile/domain/test_settings.py:156-161`, `:182-188`
- Test: `tests/modules/profile/domain/test_published.py:92-131` and new tests after `:69`
- Test: `tests/modules/profile/application/logic/test_read_profile.py:196-211`, `:369-404`, new tests after `:366`
- Test: `tests/modules/profile/application/test_explain.py:8-36`
- Test: `tests/cli/commands/test_profile.py:33-40` and a new test at the end of the file's check tests
- Test: `tests/acceptance/test_profile.py:139-142`

**Interfaces:**
- Consumes: `Whole(low, high)` and `Setting(name, rule, meaning, default=None, unset=...)` from
  `unlit/modules/profile/domain/settings.py` (exist).
- Produces (Task 8.8, a sibling card, reads these):
  - `Profile.agents_max: int | None = None`, `Profile.gates_max: int | None = None`, `Profile.gate_nice: int | None = None`
    in `unlit/modules/profile/domain/published.py`, re-exported unchanged through `unlit.modules.profile.contract.Profile`.
  - Setting names `resources.agents_max`, `resources.gates_max`, `resources.gate_nice` in `SETTINGS` / `KEYS`.

#### Part A: the catalogue

- [ ] **Step 1: Write the failing catalogue tests**

In `tests/modules/profile/domain/test_settings.py`, replace `test_the_settings_are_these_sixteen_in_order` (lines
156-161) with:

```python
def test_the_settings_are_these_nineteen_in_order():
    assert [s.name for s in SETTINGS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "resources.agents_max", "resources.gates_max", "resources.gate_nice",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]
```

In the same file, replace `test_a_setting_without_a_default_says_what_is_shown_instead` (lines 182-188) with:

```python
def test_a_setting_without_a_default_says_what_is_shown_instead():
    shown = {s.name: s.shown_default for s in SETTINGS if s.default is None}
    assert shown == {
        "run.base_branch": "the repository's default branch",
        "harness.timeout": "the engine's default",
        "harness.timeouts.<phase>": "unset",
        "resources.agents_max": "the machine's limit",
        "resources.gates_max": "the machine's limit",
        "resources.gate_nice": "the machine's value",
    }
```

In `tests/modules/profile/domain/test_published.py`, replace `test_every_key_is_listed_once` (lines 92-97) with:

```python
def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
        "resources.agents_max", "resources.gates_max", "resources.gate_nice",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]
```

In `test_the_key_catalogue_is_this_table` (same file), insert these three rows right after the `check.protected` row
(after line 121, before the `workflow.<flow>.steps` row):

```python
        Key("resources.agents_max", "integer", "the machine's limit", "an integer from 1 to 64",
            "the most agent steps one run of this repository runs at once"),
        Key("resources.gates_max", "integer", "the machine's limit", "an integer from 1 to 64",
            "the most verification suites one run of this repository runs at once"),
        Key("resources.gate_nice", "integer", "the machine's value", "an integer from 0 to 19",
            "the niceness verification commands run at"),
```

In `tests/modules/profile/application/test_explain.py`, replace `ALL` (lines 8-10) with:

```python
ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
       "resources.agents_max", "resources.gates_max", "resources.gate_nice",
       "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step")
```

In the same file, add this row to `test_explain`'s parameters, after the `harness.timeouts.implement` row:

```python
    pytest.param({}, ExplainProfile("resources.gates_max"), Explained((KEYS[13],)),
                 id="a resources key is explained"),
```

and add this test at the end of the file, so `KEYS[13]` cannot silently point at another key:

```python
def test_the_fourteenth_key_is_gates_max():
    assert KEYS[13].name == "resources.gates_max"
```

and add these two rows to `test_the_keys_asked_for_are_explained`'s parameters, after the `check` row:

```python
    pytest.param("resources", ["resources.agents_max", "resources.gates_max", "resources.gate_nice"],
                 id="the resources table explains its keys"),
    pytest.param("resources.gates_max", ["resources.gates_max"], id="a resources key explains itself"),
```

In `tests/acceptance/test_profile.py`, replace the last assertion of `test_explaining_every_key_lists_the_keys`
(lines 139-142) with:

```python
    assert [key["name"] for key in document["data"]["keys"]][-8:] == [
        "check.protected", "resources.agents_max", "resources.gates_max", "resources.gate_nice",
        "workflow.<flow>.steps", "workflow.<flow>.remove", "workflow.<flow>.verify", "workflow.<flow>.step",
    ]
```

- [ ] **Step 2: Run the catalogue tests to verify they fail**

Run: `uv run pytest -q tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py tests/modules/profile/application/test_explain.py tests/acceptance/test_profile.py`
Expected: FAIL — `test_the_settings_are_these_nineteen_in_order`, `test_a_setting_without_a_default_says_what_is_shown_instead`,
`test_every_key_is_listed_once`, `test_the_key_catalogue_is_this_table`, `test_explain` (rows `a resources key is
explained`, `an unknown key lists the known ones`, `a misspelled phase is unknown`), `test_the_fourteenth_key_is_gates_max`,
`test_the_keys_asked_for_are_explained` (rows `no key explains them all`, `the resources table explains its keys`,
`a resources key explains itself`) and `test_explaining_every_key_lists_the_keys` fail with list mismatches (the
three `resources.*` names missing).

- [ ] **Step 3: Add the three settings**

In `unlit/modules/profile/domain/settings.py`, inside `SETTINGS`, insert right after the `check.protected` row
(line 159) and before the `workflow.<flow>.steps` row:

```python
    Setting("resources.agents_max", Whole(1, 64), "the most agent steps one run of this repository runs at once",
            unset="the machine's limit"),
    Setting("resources.gates_max", Whole(1, 64), "the most verification suites one run of this repository runs at once",
            unset="the machine's limit"),
    Setting("resources.gate_nice", Whole(0, 19), "the niceness verification commands run at", unset="the machine's value"),
```

Do not touch `read_profile.py` yet. Note that `_TOP` in `read_profile.py` is derived from `SETTINGS`, so from this step
on a `[resources]` table is no longer an unknown top-level key; Part B makes the reader read it.

- [ ] **Step 4: Run the catalogue tests to verify they pass**

Run: `uv run pytest -q tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py tests/modules/profile/application/test_explain.py tests/acceptance/test_profile.py`
Expected: PASS (all). `test_a_default_satisfies_its_own_rule` skips the three (no default); that is intended.

#### Part B: the value and its document

- [ ] **Step 5: Write the failing document tests**

In `tests/modules/profile/domain/test_published.py`, add after
`test_a_profile_without_a_written_flow_has_no_task_edits_and_no_workflow` (after line 69):

```python
_TABLES = ["version", "run", "verify", "harness", "docs", "check"]


@pytest.mark.parametrize("edits, resources", [
    pytest.param({}, None, id="a profile with no resources table has none in its document"),
    pytest.param({"gates_max": 2}, {"agents_max": None, "gates_max": 2, "gate_nice": None},
                 id="a profile with gates_max set shows a resources table"),
    pytest.param({"gate_nice": 15, "gates_max": 2, "agents_max": 4}, {"agents_max": 4, "gates_max": 2, "gate_nice": 15},
                 id="all three are shown in the catalogue's order"),
    pytest.param({"gate_nice": 0}, {"agents_max": None, "gates_max": None, "gate_nice": 0},
                 id="a niceness of zero is set and shows the table"),
])
def test_the_resources_table_is_shown_only_when_a_key_is_set(edits, resources):
    document = _profile(**edits).as_document()
    shown = document.get("resources")
    assert (shown, list(shown or {})) == (resources, list(resources or {}))
    assert list(document) == _TABLES + (["resources"] if resources is not None else [])


def test_the_resources_table_comes_before_the_workflow_table():
    document = _profile(gates_max=2, flows=(("quick", {"name": "quick", "remove": ["spec"]}),)).as_document()
    assert list(document) == [*_TABLES, "resources", "workflow"]
```

`_profile` is the module's existing helper (line 36); it passes keyword edits to `Profile`.

- [ ] **Step 6: Run the document tests to verify they fail**

Run: `uv run pytest -q tests/modules/profile/domain/test_published.py`
Expected: FAIL — every row except `a profile with no resources table has none in its document` fails with
`TypeError: Profile.__init__() got an unexpected keyword argument 'gates_max'` (or `'gate_nice'`), and
`test_the_resources_table_comes_before_the_workflow_table` fails the same way.

- [ ] **Step 7: Add the fields and the table to `Profile`**

In `unlit/modules/profile/domain/published.py`, add the three fields between `check_protected` and `flows`
(lines 241-242 become):

```python
    check_protected: tuple[str, ...] = ()
    agents_max: int | None = None
    gates_max: int | None = None
    gate_nice: int | None = None
    flows: tuple[tuple[str, Mapping[str, object]], ...] = ()
```

Replace `as_document` (lines 265-287) with:

```python
    def as_document(self) -> dict[str, object]:
        """The profile as a new document, one table per table of the profile; a `resources` table comes after `check`
        only when at least one of `agents_max`, `gates_max`, `gate_nice` is set, holding all three in that order, an
        unset one being `None`; a `workflow` table comes after `check` and `resources` only when a flow wrote a key,
        holding `{<flow>: <the keys it wrote>}` for each such flow in the order of `flows`, with new `steps` and
        `remove` lists. A step table whose prompt is loaded is shown as a new table, same keys in the same order, its
        `prompt` being `{"path", "sha256", "bytes"}` of the text encoded as UTF-8, inside a new `step` table; every
        other step table and `step` table is the one the profile holds. The text of a prompt is never shown."""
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
        resources = {"agents_max": self.agents_max, "gates_max": self.gates_max, "gate_nice": self.gate_nice}
        if any(value is not None for value in resources.values()):
            document["resources"] = resources
        written = {name: _shown_flow(flow) for name, flow in self.flows if _wrote(flow)}
        if written:
            document["workflow"] = written
        return document
```

The test `is not None` (never a truthiness test) keeps `gate_nice = 0` shown.

- [ ] **Step 8: Run the document tests to verify they pass**

Run: `uv run pytest -q tests/modules/profile/domain/test_published.py`
Expected: PASS (all, including the existing `test_as_document_has_every_key`, unchanged: an unset table adds no key).

#### Part C: the reader

- [ ] **Step 9: Write the failing reader tests**

In `tests/modules/profile/application/logic/test_read_profile.py`:

1. Add `from dataclasses import replace` to the imports, right after `import datetime` (keep ruff's import order:
   `import datetime`, `from dataclasses import replace`, blank line, `import pytest`).

2. In `_MANY_MISTAKES` (line 196), insert as the first entry, before `"workflow"`:

```python
    "resources": {"zz": 1, "gate_nice": 20},
```

   (It is first in the document on purpose: its problems must still come after `check`'s, proving the walk order.)

3. In `test_the_problems_come_in_the_order_of_the_document_walk`, insert
   `("resources.zz", "is not a key of the profile"),` right after `("check.yy", "is not a key of the profile"),`
   and insert `("resources.gate_nice", "must be an integer from 0 to 19"),` right after
   `("check.protected", "must be a list of non-empty relative paths with no `..` part"),`. The full expected list
   becomes:

```python
    assert [(p.key, p.message) for p in caught.value.problems] == [
        ("top", "is not a key of the profile"),
        ("alpha", "is not a key of the profile"),
        ("run.w", "is not a key of the profile"),
        ("verify.x", "is not a key of the profile"),
        ("harness.q", "is not a key of the profile"),
        ("docs.zzz", "is not a key of the profile"),
        ("check.yy", "is not a key of the profile"),
        ("resources.zz", "is not a key of the profile"),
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
        ("resources.gate_nice", "must be an integer from 0 to 19"),
        ("workflow.task.steps", "must be a list of non-empty strings"),
        ("workflow.task.remove", "must be a list of non-empty strings"),
        ("workflow.task.verify", "must be a boolean"),
        ("workflow.task.step", "must be a table of tables"),
        ("workflow.task.steps", "cannot be combined with remove"),
        ("workflow.quick.step.a.prompt", "must be a relative path with no '..' part"),
    ]
```

4. Add, right after `test_workflow_not_a_table_comes_after_check` (after line 366):

```python
@pytest.mark.parametrize("document, read", [
    pytest.param({}, (None, None, None), id="no resources table leaves the three unset"),
    pytest.param({"resources": {}}, (None, None, None), id="an empty resources table leaves the three unset"),
    pytest.param({"resources": {"gates_max": 2}}, (None, 2, None), id="gates_max = 2 is read"),
    pytest.param({"resources": {"agents_max": 4}}, (4, None, None), id="agents_max alone is read"),
    pytest.param({"resources": {"gate_nice": 15}}, (None, None, 15), id="gate_nice alone is read"),
    pytest.param({"resources": {"agents_max": 4, "gates_max": 2, "gate_nice": 15}}, (4, 2, 15), id="all three are read"),
    pytest.param({"resources": {"gate_nice": 0}}, (None, None, 0), id="gate_nice = 0 is accepted"),
    pytest.param({"resources": {"gate_nice": 19}}, (None, None, 19), id="gate_nice = 19 is accepted"),
    pytest.param({"resources": {"agents_max": 64}}, (64, None, None), id="agents_max = 64 is accepted"),
    pytest.param({"resources": {"gates_max": 1}}, (None, 1, None), id="gates_max = 1 is accepted"),
])
def test_the_resources_table_is_read(document, read):
    profile = read_profile(document)
    assert (profile.agents_max, profile.gates_max, profile.gate_nice) == read


def test_gates_max_alone_changes_nothing_else():
    assert read_profile({"resources": {"gates_max": 2}}) == replace(read_profile({}), gates_max=2)


_ONE_TO_64 = "must be an integer from 1 to 64"
_NICENESS = "must be an integer from 0 to 19"


@pytest.mark.parametrize("document, problems", [
    pytest.param({"resources": {"gates_max": 0}}, [("resources.gates_max", _ONE_TO_64)], id="gates_max = 0 is refused"),
    pytest.param({"resources": {"gates_max": 65}}, [("resources.gates_max", _ONE_TO_64)], id="gates_max = 65 is refused"),
    pytest.param({"resources": {"agents_max": 0}}, [("resources.agents_max", _ONE_TO_64)], id="agents_max = 0 is refused"),
    pytest.param({"resources": {"agents_max": 65}}, [("resources.agents_max", _ONE_TO_64)],
                 id="agents_max = 65 is refused"),
    pytest.param({"resources": {"gate_nice": 20}}, [("resources.gate_nice", _NICENESS)], id="gate_nice = 20 is refused"),
    pytest.param({"resources": {"gate_nice": -1}}, [("resources.gate_nice", _NICENESS)], id="gate_nice = -1 is refused"),
    pytest.param({"resources": {"gates_max": "two"}}, [("resources.gates_max", _ONE_TO_64)],
                 id="a word for gates_max is refused"),
    pytest.param({"resources": {"gates_max": True}}, [("resources.gates_max", _ONE_TO_64)],
                 id="a boolean gates_max is refused"),
    pytest.param({"resources": {"agents_max": 2.0}}, [("resources.agents_max", _ONE_TO_64)],
                 id="a float agents_max is refused"),
    pytest.param({"resources": {"gate_nice": False}}, [("resources.gate_nice", _NICENESS)],
                 id="a boolean gate_nice is refused"),
    pytest.param({"resources": {"mode": "fixed"}}, [("resources.mode", _NOT_A_KEY)],
                 id="an unknown key of resources is refused"),
    pytest.param({"resources": {"gates_max": 0, "mode": "auto"}},
                 [("resources.mode", _NOT_A_KEY), ("resources.gates_max", _ONE_TO_64)],
                 id="an unknown key of resources comes before its bad values"),
    pytest.param({"resources": {"gate_nice": 20, "gates_max": 0, "agents_max": 0}},
                 [("resources.agents_max", _ONE_TO_64), ("resources.gates_max", _ONE_TO_64),
                  ("resources.gate_nice", _NICENESS)],
                 id="the resources values come in the catalogue's order"),
    pytest.param({"resources": 3}, [("resources", "must be a table")], id="resources that is not a table is refused"),
    pytest.param({"resources": [{"gates_max": 0}]}, [("resources", "must be a table")],
                 id="a list is not the resources table"),
])
def test_a_resources_refusal_says_what_is_accepted(document, problems):
    with pytest.raises(ProfileInvalid) as caught:
        read_profile(document)
    assert [(p.key, p.message) for p in caught.value.problems] == problems


def test_resources_not_a_table_comes_between_check_and_workflow():
    with pytest.raises(ProfileInvalid) as caught:
        read_profile({"workflow": 1, "resources": 2, "check": 3})
    assert [(p.key, p.message) for p in caught.value.problems] == [
        ("check", "must be a table"), ("resources", "must be a table"), ("workflow", "must be a table"),
    ]
```

`test_a_refusal_says_exactly_what_the_catalogue_accepts` (parametrized over `SETTINGS`) gains the three cases
`resources.agents_max`, `resources.gates_max`, `resources.gate_nice` with no edit.

- [ ] **Step 10: Run the reader tests to verify they fail**

Run: `uv run pytest -q tests/modules/profile/application/logic/test_read_profile.py`
Expected: FAIL. With Part A in place, `[resources]` is a known top-level key but nothing reads it, so:
`test_the_resources_table_is_read` fails on every row but the two unset rows with mismatches such as
`(None, None, None) != (None, 2, None)`; `test_gates_max_alone_changes_nothing_else` fails the equality;
every row of `test_a_resources_refusal_says_what_is_accepted` fails with `DID NOT RAISE ProfileInvalid`;
`test_resources_not_a_table_comes_between_check_and_workflow` lacks `("resources", "must be a table")`;
`test_the_problems_come_in_the_order_of_the_document_walk` lacks the two `resources.*` problems; and the three
`resources.*` cases of `test_a_refusal_says_exactly_what_the_catalogue_accepts` fail with `DID NOT RAISE`.
(Without Part A the first failure would be `Problem("resources", "is not a key of the profile")`, the plan's
"unknown key resources" failure.)

- [ ] **Step 11: Read the table and its values in `read_profile`**

In `unlit/modules/profile/application/logic/read_profile.py`, replace the whole `read_profile` function (lines 23-72)
with:

```python
def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default, the three keys of resources being
    `None` when left out. Refuses with `ProfileInvalid`, naming every problem at once, when the document holds a key
    the profile does not have, a table that is not one, a value its setting does not accept, a time limit under a name
    that is not a phase, a flow under a name that is not a flow name or is the engine's own workflow, a flow that writes
    both steps and remove, or a step's prompt that is not a path or not a relative path with no '..' part. The problems
    come in this order: the unknown top-level keys, in the document's order; then, for each of the tables run, verify,
    harness, docs, check, resources in that order, that it is not a table or its unknown keys, in the document's order;
    then that workflow is not a table, or, for each flow in the document's order, that its name is refused, that it is
    not a table or its unknown keys, a table refused being neither read nor reported further; then the values, in the
    order of the keys of the profile, so those of resources after check.protected, those of harness.timeouts being
    first the names that are not phases and then the values of the phases, both in the document's order; then, flow by
    flow in the document's order, the values of steps, remove, verify and step, that steps and remove are both
    written, and the prompts of its step tables in their order. Each flow is handed on as `{"name": <flow>}` followed
    by the keys the file wrote, each the value it held; nothing of a step table but its prompt is judged."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
    resources, resources_table = _table(document, "resources")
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
    agents_max, agents_max_problems = _value(resources, "resources.agents_max")
    gates_max, gates_max_problems = _value(resources, "resources.gates_max")
    gate_nice, gate_nice_problems = _value(resources, "resources.gate_nice")
    read = tuple(_flow(name, table) for name, table in flows)
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *resources_table, *flows_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems, *agents_max_problems, *gates_max_problems, *gate_nice_problems,
        *(problem for _, flow_problems in read for problem in flow_problems),
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
        agents_max=agents_max, gates_max=gates_max, gate_nice=gate_nice,
        flows=tuple(flow for flow, _ in read),
    )
```

Nothing else in the file changes: `_TOP` already holds `resources` (derived from `SETTINGS`, between `check` and
`workflow`), and `_table(document, "resources")` finds the known keys `agents_max`, `gates_max`, `gate_nice` through
`_known`.

- [ ] **Step 12: Run the reader tests to verify they pass**

Run: `uv run pytest -q tests/modules/profile/application/logic/test_read_profile.py`
Expected: PASS (all).

#### Part D: the CLI shows the table

- [ ] **Step 13: Write the CLI tests**

In `tests/cli/commands/test_profile.py`, add this row to `test_check`'s parameters, right after the row
`a checked profile shows its values` (line 35):

```python
    pytest.param(Checked(replace(_DEFAULTS, gates_max=2), True),
                 '"resources": {"agents_max": null, "gates_max": 2, "gate_nice": null}',
                 id="a profile with gates_max set shows its resources table"),
```

and add this test right after `test_check_prints_accepted_flows_with_the_profile` (the end of that function):

```python
def test_check_of_a_profile_with_no_resources_prints_no_resources_table(client):
    assert '"resources"' not in client(_checked(_DEFAULTS))(["profile", "check"]).output
```

(`replace` is already imported from `dataclasses` at the top of the file; `_checked` and `_DEFAULTS` exist.)

- [ ] **Step 14: Run the CLI tests**

Run: `uv run pytest -q tests/cli/commands/test_profile.py`
Expected: PASS. These tests pin the CLI path over code already written in Part B (the command prints
`as_document()` as one JSON line). To confirm the new row bites, temporarily change
`if any(value is not None for value in resources.values()):` in `published.py` to `if False:`, run the file, see
`a profile with gates_max set shows its resources table` FAIL, and restore the line. Leave no trace of the change.

#### Part E: gates and commit

- [ ] **Step 15: Run every test file of the card**

Run: `uv run pytest -q tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/application/test_explain.py tests/cli/commands/test_profile.py tests/acceptance/test_profile.py`
Expected: PASS (all). Do not run the whole suite or a whole folder (STEP LIMIT).

- [ ] **Step 16: Run ruff and xarch**

Run: `uv run ruff check`
Expected: `All checks passed!` (line length is 140; if a new line is longer, wrap it, never add a `noqa`).

Run: `uv run xarch check --strict`
Expected: no violations. If the `no-comments` guard or a docstring rule fires, fix the file it names; never edit a
guard.

- [ ] **Step 17: Check the size**

Run: `git diff --stat`
Expected: seven files, roughly 150-200 lines changed in total (well under about 300).

- [ ] **Step 18: Commit**

```bash
git add unlit/modules/profile/domain/settings.py unlit/modules/profile/domain/published.py \
  unlit/modules/profile/application/logic/read_profile.py \
  tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/application/test_explain.py \
  tests/cli/commands/test_profile.py tests/acceptance/test_profile.py
git commit -m "$(cat <<'EOF'
feat(profile): a repository can lower the governor's ceilings and set the gate niceness

Plan-Hash: <the Plan-Hash value the card branch's docs commit carries>
Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>
EOF
)"
```

Take the `Plan-Hash` value from the docs commit of this card: `git log -1 --format=%B -- docs/superpowers/plans/8-7-profile-the-2c31d0f3.md | grep Plan-Hash`.

---

## Self-review

1. **Spec coverage.**
   - Section 2 (three settings, rules, accepts, meanings, shown defaults, type `integer`, order after
     `check.protected`): Step 3; pinned by Step 1 (`test_the_settings_are_these_nineteen_in_order`,
     `test_the_key_catalogue_is_this_table`, `test_a_setting_without_a_default_says_what_is_shown_instead`,
     `test_every_key_is_listed_once`).
   - 3.1 reading: unset when absent (row `no resources table leaves the three unset`), each alone and all three
     (rows of `test_the_resources_table_is_read`), every listed refusal including `"two"`, `2.0`, `true` (rows of
     `test_a_resources_refusal_says_what_is_accepted`), `mode` unknown, `resources = 3`, the problem order 1-5
     (`_MANY_MISTAKES` extension, `test_resources_not_a_table_comes_between_check_and_workflow`, row `the resources
     values come in the catalogue's order`), the docstring naming resources in both lists: Steps 9 and 11.
   - 3.2 `Profile` fields: Step 7. 3.3 document: Step 7, pinned by Step 5; docstring updated in Step 7.
   - 3.4 explain (nineteen, `resources`, `resources.gates_max`, unknown lists nineteen): Step 1, no explain code
     change.
   - Section 6 tests 1-15: 1 → Step 1 rename; 2 → catalogue rows; 3, 4 → `test_the_resources_table_is_shown_only_when_a_key_is_set`
     and `test_the_resources_table_comes_before_the_workflow_table`; 5 → `test_gates_max_alone_changes_nothing_else`
     and row `gates_max = 2 is read`; 6, 7, 8, 9 → Step 9 parametrized tests; 10 → `_MANY_MISTAKES`; 11 → unchanged,
     runs in Step 12; 12 → Step 1 `test_explain.py` edits; 13, 14 → Step 13; 15 → Step 1 acceptance edit.
   - Two tests the spec does not list must change because they list the catalogue:
     `test_every_key_is_listed_once` (`test_published.py`) and `test_a_setting_without_a_default_says_what_is_shown_instead`
     (`test_settings.py`); both are extended, not loosened.
   - Section 5 out of scope: nothing under `workflow/` or `bootstrap/`, no README, no `unlit.toml`, no guards.
2. **Placeholder scan.** Every code step carries its full code. The only angle-bracket value is the `Plan-Hash`
   trailer, whose value the engineer reads from the docs commit with the command given.
3. **Type consistency.** Field names `agents_max`, `gates_max`, `gate_nice` (all `int | None = None`) are the same in
   `Profile`, `read_profile`'s constructor call, `as_document`'s keys, and every test; setting names
   `resources.agents_max`, `resources.gates_max`, `resources.gate_nice` match `_value` calls and test expectations;
   messages `must be an integer from 1 to 64` and `must be an integer from 0 to 19` match `Whole(1, 64).accepts` and
   `Whole(0, 19).accepts`.
4. **Review Focus.** Five lines, each with its test in Task 1: zero niceness (Steps 5, 9), booleans and floats
   (Step 9), the machine-file key `mode` and key-before-value order (Step 9), a non-table `resources` and its place
   between `check` and `workflow` (Step 9), and existing profiles unchanged (Steps 5, 9, 13).
<!-- task-pipeline: validated -->
