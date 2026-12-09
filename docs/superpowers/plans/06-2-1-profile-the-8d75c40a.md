# 06.2.1 profile: the check table

Card `8d75c40a`, the first subtask of story S2 ("The profile and the run's settings", `ed6f3b7a`) of milestone M06, the
checker loop. The parent design is `docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` on the local
branch `m06-spec` (cited below as "design l. N"); the plan is `docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`
on the same branch (cited as "plan l. N"; this card is its section `06.2.1`, plan l. 178-190).

This card adds the table `[check]` to the repository profile: one new rule, three new settings, three new fields of
`Profile`, one new table of the checked document, and the reading of the table in `read_profile`. Nothing reads the new
values yet: card 06.2.2 carries them into `runs`.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The table `[check]` has `commands`, `max_fixes`, `protected`, with the accepts and defaults of the table at design l. 259-263 | design l. 250-263 |
| `check` is read after `docs`, and its problems come last, so every existing problem order holds | design l. 265-266; card |
| `Profile` gains `check_commands`, `check_max_fixes`, `check_protected`; `as_document` gains the `check` table; `unlit profile explain` lists the three keys | design l. 266-268 |
| There is no flag of `run` or `resume` | design l. 268; design l. 385 (question 5) |
| A `check.protected` entry is a path relative to the repository root, a file or a folder; a trailing `/` changes nothing; there are no patterns | design l. 217-218; design l. 391 (question 11) |
| `max_fixes`: default 2, from 1 to 5 | design l. 262; design l. 384 (question 4) |
| No checker, no difference: every field this milestone adds defaults to "no checker" | design l. 320-322; card |
| The tests this milestone may turn include "the pins of the profile's keys and document under `tests/modules/profile/` and `tests/acceptance/test_profile.py`"; any other red test means something is wrong | design l. 326-331 |
| Tier of the profile's tests: unit and integration under `tests/modules/profile/` | design l. 346 |
| S2 touches `profile`, `runs` and the `run` command, and shares no file with S1 | design l. 430-431 |
| This repository's `unlit.toml` gets no `[check]` table; the starter text does not change | design l. 382 (question 2), l. 401; card; plan l. 190 |
| Frozen: the envelope, the exit codes, every existing refusal's text, every existing help text; no new command, flag, exit code or event kind | card; design l. 323 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; nothing under `tests/scenario/` or `unlit/bootstrap/` changes; `xarch` is not written under `unlit/` | card; `CLAUDE.md` |
| Run `uv run xarch where <path>` before creating any file. This card creates no file | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green when the card ends | card; `CLAUDE.md` |

### 1.1 Where the card and the design disagree

The card's rule is that the design wins where the two disagree.

- **The meanings of two keys.** The card gives `check.commands` the meaning "the commands that check a subtask's work
  and print findings" and `check.protected` the meaning "the paths the fixer may not change". The design's table
  (design l. 261, 263) gives "the checker commands; none means no checker" and "what the fixer may not change". **This
  spec takes the design's texts.** `check.max_fixes` has the same meaning in both: "how many times the fixer may run for
  one subtask".
- **"`max_fixes` and `protected` are read only when `commands` is not empty"** (design l. 265). The card asks for a
  refusal of `max_fixes` 0, 6 and `true` and of a bad `protected` list, each on its own, and for every problem of
  `check` in the problem order. Taken together these mean the profile always checks all three keys; the design's
  sentence describes how a run uses them (card 06.2.2: an empty `commands` gives no checker at all, plan l. 200).
  **`read_profile` checks and reads all three keys whether `commands` is empty or not.** This does not contradict the
  design: a run still ignores `max_fixes` and `protected` when no command is named.

### 1.2 Where the design and the code disagree

None found. Everything the design assumes about the profile module exists as it says: `SETTINGS`, `KEYS` derived from
it, `_TOP` and `_known` derived from it, `Setting.shown_default` showing a tuple default as `[]`.

## 2. Scope

In scope, three source files of module `profile`, and their tests:

1. `unlit/modules/profile/domain/settings.py`: the rule `RelativePathList` and the three settings.
2. `unlit/modules/profile/domain/published.py`: three fields of `Profile`, each with a default, and the `check` table of
   `as_document`.
3. `unlit/modules/profile/application/logic/read_profile.py`: the table read, its problems placed, the three values
   passed to `Profile`, the docstring updated.

Tests that change (section 6 names each): `tests/modules/profile/domain/test_settings.py`,
`tests/modules/profile/domain/test_published.py`, `tests/modules/profile/application/logic/test_read_profile.py`,
`tests/modules/profile/application/logic/test_lookup.py`, `tests/modules/profile/application/test_explain.py`,
`tests/acceptance/test_profile.py`.

Out of scope:

- `runs`, every run setting, `CheckConfig`, `ProfileValues.check`, `RecordedSettings.check`: card 06.2.2 (plan
  l. 192-206). `RunConfig.check`, `StartRun.checks`, `unlit/cli/commands/run.py`: card 06.2.3 (plan l. 208-226).
- What a protected entry protects (a file or the folder under it, `unlit.toml` always) and the fingerprint: card 06.1.3,
  `protected_paths.py` (design l. 215-228). This card only checks the shape of the list.
- `application/logic/starter.py` and `tests/modules/profile/application/logic/test_starter.py`: unchanged. The starter
  holds no `[check]` table, and it still reads as the defaults.
- This repository's `unlit.toml`, `README.md` (card 06.3.4), `docs/roadmap.html`.
- `unlit/cli/commands/profile.py`, `lookup.py`, `explain`, `check` and `new` services: no code change; they derive what
  they show from `KEYS`, `SETTINGS` and `Profile.as_document`.
- A `--check` flag, patterns in `check.protected`, a time limit for `fix` in the profile, a rule limiting how many
  checker commands there are (design l. 393-394, 398-404).

## 3. The new rule

`RelativePathList` in `domain/settings.py`, a frozen dataclass in the style of `TextList` and `RelativePath`, added to
the `Rule` union.

| Attribute | Value |
|---|---|
| `type` | `list of strings` |
| `accepts` | `` a list of non-empty relative paths with no `..` part `` (the backticks are part of the text) |

`holds(value)` is true exactly when `value` is a `list` (a tuple is not) and each item:

- is a `str` that is not empty;
- does not start with `/`;
- has no part, when split on `/`, equal to `..`.

| Value | Holds |
|---|---|
| `[]` | yes |
| `["architecture/", "tests/architecture/", "pyproject.toml"]` | yes |
| `["a/"]` (a trailing `/`) | yes |
| `["..x", "x..y"]` (`..` inside a name, not a part) | yes |
| `"architecture/"` (not a list) | no |
| `("a",)` (a tuple) | no |
| `["a", ""]` (an empty string) | no |
| `["a", 1]` (a number in the list) | no |
| `["/etc"]` (absolute) | no |
| `[".."]`, `["../x"]`, `["a/../b"]`, `["a/.."]` (a `..` part) | no |

## 4. The three settings

Appended to `SETTINGS` after `docs.plans`, in this order:

| `name` | `rule` | `meaning` | `default` | `type` shown | `default` shown | `accepts` shown |
|---|---|---|---|---|---|---|
| `check.commands` | `TextList()` | `the checker commands; none means no checker` | `()` | `list of strings` | `[]` | `a list of non-empty strings` |
| `check.max_fixes` | `Whole(1, 5)` | `how many times the fixer may run for one subtask` | `2` | `integer` | `2` | `an integer from 1 to 5` |
| `check.protected` | `RelativePathList()` | `what the fixer may not change` | `()` | `list of strings` | `[]` | `` a list of non-empty relative paths with no `..` part `` |

`KEYS` grows by three `Key` rows built from these, in this order, after `docs.plans`. `SETTINGS` and `KEYS` change in no
other row.

## 5. Observable behavior

### 5.1 `Profile` and its document

`Profile` gains three fields after `plans_dir`, each with a default so every existing `Profile(...)` call stays valid:

- `check_commands: tuple[str, ...] = ()`
- `check_max_fixes: int = 2`
- `check_protected: tuple[str, ...] = ()`

`Profile.as_document()` gains one entry after `"docs"`:

```python
"check": {"commands": list(self.check_commands), "max_fixes": self.check_max_fixes, "protected": list(self.check_protected)}
```

The keys of the document are, in order, `version`, `run`, `verify`, `harness`, `docs`, `check`. No other entry changes.

### 5.2 `read_profile`

- A document with no `check` key reads as `check_commands=()`, `check_max_fixes=2`, `check_protected=()`.
- `{"check": {"commands": ["c --findings"], "max_fixes": 5, "protected": ["architecture/", "unlit.toml"]}}` reads as
  `check_commands=("c --findings",)`, `check_max_fixes=5`, `check_protected=("architecture/", "unlit.toml")`. The lists
  become tuples in the document's order.
- `max_fixes` 1 and 5 are accepted; `protected` is read whether `commands` is empty or not (section 1.1).
- `check` is now a known top-level key: a document holding `check` is no longer refused with "is not a key of the
  profile".

Refusals: `ProfileInvalid` naming every problem at once, each a `Problem(key, message)`; no new error type and no new
message form.

| Document | Problem key | Message |
|---|---|---|
| `{"check": 3}` | `check` | `must be a table` |
| `{"check": {"colour": 1}}` | `check.colour` | `is not a key of the profile` |
| `{"check": {"commands": "c"}}` | `check.commands` | `must be a list of non-empty strings` |
| `{"check": {"commands": ["c", ""]}}` | `check.commands` | `must be a list of non-empty strings` |
| `{"check": {"max_fixes": 0}}` | `check.max_fixes` | `must be an integer from 1 to 5` |
| `{"check": {"max_fixes": 6}}` | `check.max_fixes` | `must be an integer from 1 to 5` |
| `{"check": {"max_fixes": True}}` | `check.max_fixes` | `must be an integer from 1 to 5` |
| `{"check": {"protected": "architecture/"}}` | `check.protected` | `` must be a list of non-empty relative paths with no `..` part `` |
| `{"check": {"protected": ["a", ""]}}` | `check.protected` | `` must be a list of non-empty relative paths with no `..` part `` |
| `{"check": {"protected": ["/etc"]}}` | `check.protected` | `` must be a list of non-empty relative paths with no `..` part `` |
| `{"check": {"protected": ["../x"]}}` | `check.protected` | `` must be a list of non-empty relative paths with no `..` part `` |

A refused value gives one problem for the key, not one per item.

Problem order. The order the docstring states today holds, with `check` added in two places:

1. the unknown top-level keys, in the document's order;
2. for each of the tables run, verify, harness, docs **and check**, in that order, that it is not a table or its unknown
   keys, in the document's order;
3. the values in the order of the keys of the profile (`harness.timeouts` as today), so **`check.commands`,
   `check.max_fixes`, `check.protected` come after `docs.plans`**.

Every existing problem keeps its place relative to every other existing problem. The docstring of `read_profile` says
"for each of the tables run, verify, harness, docs and check in that order" and is otherwise unchanged in what it
promises.

### 5.3 Through the command line

- `unlit profile explain` lists twelve keys; the last three are `check.commands`, `check.max_fixes`, `check.protected`,
  each with the `type`, `default`, `accepts` and `meaning` of section 4.
- `unlit profile explain check` lists exactly those three keys, in that order (the table finds its keys, as `docs`
  does today).
- `unlit profile explain colour` fails with `UnknownKey`; its list of known keys now ends with the three.
- `unlit profile check <file>` on a file with a `[check]` table answers `ok` with `data.profile.check` holding the
  three values; on a file without one, `data.profile.check` is `{"commands": [], "max_fixes": 2, "protected": []}`.
- `unlit profile check <file>` on a file whose `[check]` holds `max_fixes = 0` fails with exit 1, error type
  `ProfileInvalid`, and the problem `{"key": "check.max_fixes", "message": "must be an integer from 1 to 5"}`.
- `unlit profile new` writes the same text as today.

The envelope, exit codes and every existing refusal and help text are unchanged.

## 6. Tests

Every new or grown test is written first and fails for the right reason (a missing name, a missing key, or a list that
lacks the new rows) before the code exists. Every assertion that exists today stays; the pins below grow by the `check`
entries and by nothing else (design l. 326-331).

### 6.1 Unit tier: `tests/modules/profile/domain/test_settings.py`

Why unit: a rule and the catalogue are pure values asked directly, no port (`uv run xarch where` gives this folder the
unit tier).

- `test_a_rule_says_its_type_and_what_it_accepts`: one new row, `RelativePathList()`, `"list of strings"`,
  `` "a list of non-empty relative paths with no `..` part" ``.
- `test_relative_path_list` (new, a table): each row of section 3's table, with an id stating the outcome.
- `test_the_settings_are_these_nine_in_order`: renamed `test_the_settings_are_these_twelve_in_order`, and its list grows
  by `"check.commands", "check.max_fixes", "check.protected"` at its end. The name changes because the name states the
  count; the assertion only grows.
- `test_a_default_satisfies_its_own_rule`: no edit; it gains three cases from `SETTINGS`.
- `test_a_setting_without_a_default_says_what_is_shown_instead`: no edit; the three new settings have defaults.

### 6.2 Unit tier: `tests/modules/profile/domain/test_published.py`

Why unit: `Profile.as_document` and `KEYS` are pure.

- `test_as_document_has_every_key`: the expected document grows by
  `"check": {"commands": [], "max_fixes": 2, "protected": []}` after `"docs"`; the `Profile(...)` call is unchanged, so
  the test also proves the three defaults.
- `test_as_document_shows_the_check_table` (new): a `Profile` with `check_commands=("a", "b")`, `check_max_fixes=3`,
  `check_protected=("x/",)` gives `{"commands": ["a", "b"], "max_fixes": 3, "protected": ["x/"]}` under `"check"`, and
  `list(document)` equals `["version", "run", "verify", "harness", "docs", "check"]`.
- `test_every_key_is_listed_once`: the list grows by the three names at its end.
- `test_the_key_catalogue_is_this_table`: three `Key` rows at its end, exactly the shown columns of section 4.

### 6.3 Unit tier: `tests/modules/profile/application/logic/test_read_profile.py`

Why unit: `read_profile` is a pure rule in `application/logic/`, called directly.

- `FULL` gains `"check": {"commands": ["c --findings"], "max_fixes": 5, "protected": ["architecture/", "unlit.toml"]}`;
  `test_every_key_is_read` expects the three values of section 5.2.
- `test_an_empty_document_is_the_defaults`: the expected `Profile` names the three defaults explicitly
  (`check_commands=(), check_max_fixes=2, check_protected=()`), so the defaults are pinned here too.
- `test_the_check_table_is_read` (new, a table): `max_fixes` 1 and 5 are accepted; `protected` with an empty `commands`
  is read; an empty `check` table is the defaults.
- `test_read_profile_refuses`: one row per refusal of section 5.2's table, plus a row
  `{"check": {"commands": ["c"], "max_fixes": 0, "zzz": 1}}` giving `["check.zzz", "check.max_fixes"]`.
- `test_a_check_refusal_says_what_is_accepted` (new, a table): for each row of section 5.2's refusals, the exact
  `(key, message)` list.
- `_refused`: gains `RelativePathList: ["/abs"]`, so `test_a_refusal_says_exactly_what_the_catalogue_accepts` covers the
  three new settings (without it, that parametrised test raises `KeyError`).
- `_MANY_MISTAKES` gains, **before** `"docs"` in the dict (so the document's order does not place it last by
  accident), `"check": {"protected": ["../x"], "max_fixes": 0, "commands": [""], "yy": 1}`.
  `test_the_problems_come_in_the_order_of_the_document_walk` then expects `("check.yy", "is not a key of the profile")`
  right after `("docs.zzz", ...)`, and `("check.commands", "must be a list of non-empty strings")`,
  `("check.max_fixes", "must be an integer from 1 to 5")`,
  `` ("check.protected", "must be a list of non-empty relative paths with no `..` part") `` after `("docs.plans", ...)`,
  in that order. Every existing row of the expected list stays in its place.
- `test_check_not_a_table_comes_after_docs` (new): `{"check": 1, "docs": 2}` gives problems `[("docs", "must be a
  table"), ("check", "must be a table")]`, in that order.

### 6.4 Unit tier: `tests/modules/profile/application/logic/test_lookup.py`

Why unit: `keys_named` is pure.

- `test_keys_named`: one row, `"check"` finds `["check.commands", "check.max_fixes", "check.protected"]`, id "the check
  table finds its keys".

### 6.5 Integration tier: `tests/modules/profile/application/test_explain.py`

Why integration: the use case runs through the controller over a fake profile file (its folder's tier).

- `ALL` grows by the three names at its end; the rows that use it (`Unknown(..., ALL)`, "no key explains them all")
  follow.
- `test_the_keys_asked_for_are_explained`: one row, `"check"` gives the three names.

### 6.6 Acceptance tier: `tests/acceptance/test_profile.py`

Why acceptance: the behavior a user sees through `unlit profile` and the real wiring (the `client` fixture).

`test_profile` gains rows (the file's `_holds` checks a subset of each dict and the exact length of each list):

- `["profile", "explain", "check"]`, exit 0:
  `{"ok": True, "data": {"keys": [{"name": "check.commands", ...}, {"name": "check.max_fixes", ...}, {"name": "check.protected", ...}]}}`,
  each with its `type`, `default`, `accepts` and `meaning` of section 4. Id: "explaining check lists and explains its
  three keys".
- A file `version = 1\n\n[check]\ncommands = ["c --findings"]\nmax_fixes = 3\nprotected = ["architecture/"]\n`,
  `["profile", "check", "{tmp}/unlit.toml"]`, exit 0:
  `{"ok": True, "data": {"profile": {"check": {"commands": ["c --findings"], "max_fixes": 3, "protected": ["architecture/"]}}}}`.
  Id: "a checked file shows its check table".
- `VALID` with `["profile", "check", "{tmp}/unlit.toml"]`, exit 0:
  `{"ok": True, "data": {"profile": {"check": {"commands": [], "max_fixes": 2, "protected": []}}}}`. Id: "a file
  without a check table shows its defaults".
- A file with `[check]\nmax_fixes = 0\n`, exit 1:
  `{"ok": False, "error": {"type": "ProfileInvalid", "problems": [{"key": "check.max_fixes", "message": "must be an integer from 1 to 5"}]}}`.
  Id: "a check table out of range fails the check".

`test_explaining_every_key_lists_the_keys` gains an assertion that the last three names are the three `check` keys.

### 6.7 Unchanged, and why they stay green

- `tests/modules/profile/application/logic/test_starter.py`: the starter has no `[check]`, and reads as the defaults.
- `tests/modules/profile/application/test_check.py`, `tests/cli/commands/test_profile.py`,
  `tests/modules/runs/adapters/test_profile_run_settings.py`: they build `Profile(...)` without the new fields, which
  have defaults. None of them is edited.
- `tests/architecture/` and every gate: no file is added, no guard touched.

Any other test that turns red is read, not edited, and the card stops and says so.

## 7. Plan hand-off

The planner follows the writing-plans format of the brief. One task suffices or three may be drawn (rule, then
`Profile`, then `read_profile` with the command-line rows); each task writes its tests of section 6 first, runs them to
see them fail, then writes the code. Files the plan touches are those of section 2 and nothing else. The plan's Global
Constraints copy section 1's rows; its Review Focus should consider at least: a `protected` entry with a `..` part in
the middle (`a/../b`), a `..` inside a name (`..x`, held), `max_fixes` given as a float `2.0` (refused by `Whole`), a
`check` table that is a list (`check = []`, refused as "must be a table"), and a `check` key appearing before `docs` in
the document (the problem order is by table, not by the document).

---

# 06.2.1 profile: the check table Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the table `[check]` (`commands`, `max_fixes`, `protected`) to the repository profile: a new rule
`RelativePathList`, three settings, three `Profile` fields, the `check` entry of `as_document`, and its reading in
`read_profile`.

**Architecture:** Module `profile` derives everything it shows (`KEYS`, `_TOP`, `_known`, `profile explain`, `profile
check`) from `SETTINGS` and `Profile.as_document`. So the code change is three source files; the rest is tests that pin
the catalogue growing by three rows at its end, and the problem order growing by `check` after `docs`.

**Tech Stack:** Python 3.13, frozen dataclasses, pytest (parametrised tables with ids), typer CLI (`client` fixture in
`tests/acceptance/`), `uv run` for every command.

**Spec:** `docs/superpowers/specs/06-2-1-profile-the-8d75c40a.md` (prepended in full above this plan).

## Global Constraints

- The table `[check]` has `commands`, `max_fixes`, `protected`, with the accepts and defaults of spec section 4.
- `check` is read after `docs`, and its problems come last, so every existing problem order holds.
- `Profile` gains `check_commands`, `check_max_fixes`, `check_protected`; `as_document` gains the `check` table; `unlit profile explain` lists the three keys.
- There is no flag of `run` or `resume`.
- A `check.protected` entry is a path relative to the repository root, a file or a folder; a trailing `/` changes nothing; there are no patterns.
- `max_fixes`: default 2, from 1 to 5.
- No checker, no difference: every field this milestone adds defaults to "no checker".
- The only tests this card may turn are the pins of the profile's keys and document under `tests/modules/profile/` and `tests/acceptance/test_profile.py`; any other red test means something is wrong — stop and say so, do not edit it.
- Tier of the profile's tests: unit and integration under `tests/modules/profile/`.
- This repository's `unlit.toml` gets no `[check]` table; the starter text (`application/logic/starter.py`) does not change.
- Frozen: the envelope, the exit codes, every existing refusal's text, every existing help text; no new command, flag, exit code or event kind.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; nothing under `tests/scenario/` or `unlit/bootstrap/` changes; `xarch` is not written under `unlit/`.
- This card creates no file. Files touched: the three source files of spec section 2 and the six test files of spec section 2, nothing else.
- Gates, all green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Ruff line length is 140.

## Review Focus

1. A `protected` entry with a `..` part in the middle (`a/../b`) or at the end (`a/..`) — must be refused. Pinned in Task 1 (`test_relative_path_list`).
2. A `..` inside a name (`..x`, `x..y`) — must be held, it is not a parent reference. Pinned in Task 1.
3. `max_fixes` written as a float (`2.0`) — must be refused with `must be an integer from 1 to 5`, not silently accepted. Pinned in Task 3 (`test_a_check_refusal_says_what_is_accepted`).
4. A `check` table written as a list (`check = []`) — must be refused as `check` / `must be a table`. Pinned in Task 3 (`test_a_check_refusal_says_what_is_accepted`).
5. A `check` key appearing before `docs` in the document — the problem order is by table (docs before check), not by the document. Pinned in Task 3 (`test_check_not_a_table_comes_after_docs` and `_MANY_MISTAKES`).

---

## File map

| File | Responsibility | Task |
|---|---|---|
| `unlit/modules/profile/domain/settings.py` | the rule `RelativePathList` (Task 1); the three settings (Task 3) | 1, 3 |
| `unlit/modules/profile/domain/published.py` | three `Profile` fields and the `check` entry of `as_document` | 2 |
| `unlit/modules/profile/application/logic/read_profile.py` | read the `check` table, place its problems, pass the values to `Profile` | 3 |
| `tests/modules/profile/domain/test_settings.py` | the rule (Task 1); the settings list (Task 3) | 1, 3 |
| `tests/modules/profile/domain/test_published.py` | the document (Task 2); `KEYS` (Task 3) | 2, 3 |
| `tests/modules/profile/application/logic/test_read_profile.py` | reading and refusing `check` | 3 |
| `tests/modules/profile/application/logic/test_lookup.py` | `keys_named(KEYS, "check")` | 3 |
| `tests/modules/profile/application/test_explain.py` | the use case lists the three keys | 3 |
| `tests/acceptance/test_profile.py` | `unlit profile explain check`, `unlit profile check` with and without `[check]` | 3 |

Why three tasks: Task 1 (a pure rule) and Task 2 (`Profile` fields with defaults) each stand alone and keep the suite
green. Adding the three settings (Task 3) instantly makes `check` a known top-level key (`_TOP` derives from
`SETTINGS`), grows `KEYS`, and makes the parametrised `test_a_refusal_says_exactly_what_the_catalogue_accepts` ask
`read_profile` to refuse `check.*` values; so the settings, `read_profile`, and every pin of the catalogue must move
together in one task.

---

### Task 1: The rule `RelativePathList`

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py` (after class `RelativePath`, and the `Rule` union line)
- Test: `tests/modules/profile/domain/test_settings.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: `class RelativePathList` in `unlit.modules.profile.domain.settings`, a frozen dataclass with no fields,
  class attributes `type = "list of strings"` and ``accepts = "a list of non-empty relative paths with no `..` part"``,
  and `holds(self, value: object) -> bool`. `Rule = Whole | Text | OneOf | TextList | RelativePath | RelativePathList`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/profile/domain/test_settings.py`, change the import block to:

```python
from unlit.modules.profile.domain.settings import (
    PHASES,
    SETTINGS,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    Text,
    TextList,
    Whole,
)
```

In `test_a_rule_says_its_type_and_what_it_accepts`, add one row after the `id="a path"` row:

```python
    pytest.param(RelativePathList(), "list of strings", "a list of non-empty relative paths with no `..` part",
                 id="a list of paths"),
```

After `test_relative_path`, add:

```python
@pytest.mark.parametrize("value, held", [
    pytest.param([], True, id="an empty list is held"),
    pytest.param(["architecture/", "tests/architecture/", "pyproject.toml"], True, id="folders and files are held"),
    pytest.param(["a/"], True, id="a trailing slash is held"),
    pytest.param(["..x", "x..y"], True, id="two dots inside a name are held"),
    pytest.param("architecture/", False, id="one path not in a list is refused"),
    pytest.param(("a",), False, id="a tuple is not a list"),
    pytest.param(["a", ""], False, id="an empty path is refused"),
    pytest.param(["a", 1], False, id="a number among them is refused"),
    pytest.param(["/etc"], False, id="an absolute path is refused"),
    pytest.param([".."], False, id="the parent alone is refused"),
    pytest.param(["../x"], False, id="a leading parent part is refused"),
    pytest.param(["a/../b"], False, id="a parent part in the middle is refused"),
    pytest.param(["a/.."], False, id="a trailing parent part is refused"),
])
def test_relative_path_list(value, held):
    assert RelativePathList().holds(value) is held
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/profile/domain/test_settings.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'RelativePathList'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/profile/domain/settings.py`, after class `RelativePath` and before the `Rule = ...` line, add:

```python
def _is_relative_path(value: object) -> bool:
    return _is_text(value) and not str(value).startswith("/") and ".." not in str(value).split("/")


@dataclass(frozen=True)
class RelativePathList:
    type = "list of strings"
    accepts = "a list of non-empty relative paths with no `..` part"

    def holds(self, value: object) -> bool:
        return isinstance(value, list) and all(_is_relative_path(item) for item in value)
```

Replace the line

```python
Rule = Whole | Text | OneOf | TextList | RelativePath
```

with

```python
Rule = Whole | Text | OneOf | TextList | RelativePath | RelativePathList
```

Do not touch `SETTINGS` in this task.

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/profile/domain/test_settings.py -q`
Expected: all PASS.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (If `xarch check --strict` reports a `weak` finding for the new class, follow its `fix:` line; the
class is reached by `test_relative_path_list`, so none is expected.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/profile/domain/settings.py tests/modules/profile/domain/test_settings.py
git commit -m "profile: the rule RelativePathList"
```

---

### Task 2: `Profile` holds the check values, and its document shows them

**Files:**
- Modify: `unlit/modules/profile/domain/published.py` (class `Profile`, its fields and `as_document`)
- Test: `tests/modules/profile/domain/test_published.py`

**Interfaces:**
- Consumes: nothing from Task 1.
- Produces: `Profile` gains, after `plans_dir`, `check_commands: tuple[str, ...] = ()`, `check_max_fixes: int = 2`,
  `check_protected: tuple[str, ...] = ()`. `Profile.as_document()` returns keys `version, run, verify, harness, docs,
  check` in that order, with `"check": {"commands": list[str], "max_fixes": int, "protected": list[str]}`. Every
  existing `Profile(...)` call (which passes none of the new fields) stays valid.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/profile/domain/test_published.py`, replace `test_as_document_has_every_key` with (the `Profile(...)`
call is unchanged; only the expected dict grows):

```python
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
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/profile/domain/test_published.py -q`
Expected: `test_as_document_has_every_key` FAILS (the actual dict lacks `"check"`); `test_as_document_shows_the_check_table`
FAILS with `TypeError: Profile.__init__() got an unexpected keyword argument 'check_commands'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/profile/domain/published.py`, replace class `Profile` with:

```python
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

    def as_document(self) -> dict[str, object]:
        return {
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
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/profile/domain/test_published.py -q`
Expected: all PASS.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `tests/cli/commands/test_profile.py`, `tests/modules/profile/application/test_check.py` and
`tests/modules/runs/adapters/test_profile_run_settings.py` build `Profile(...)` without the new fields and stay green
unedited. If any other test turns red, read it, do not edit it, and stop and report.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/profile/domain/published.py tests/modules/profile/domain/test_published.py
git commit -m "profile: Profile holds the check values and shows the check table"
```

---

### Task 3: The three `check` settings, read by `read_profile`, shown by `unlit profile`

**Files:**
- Modify: `unlit/modules/profile/domain/settings.py` (the tuple `SETTINGS`, three rows after `docs.plans`)
- Modify: `unlit/modules/profile/application/logic/read_profile.py` (`read_profile` and its docstring)
- Test: `tests/modules/profile/domain/test_settings.py`
- Test: `tests/modules/profile/domain/test_published.py`
- Test: `tests/modules/profile/application/logic/test_read_profile.py`
- Test: `tests/modules/profile/application/logic/test_lookup.py`
- Test: `tests/modules/profile/application/test_explain.py`
- Test: `tests/acceptance/test_profile.py`

**Interfaces:**
- Consumes: `RelativePathList` (Task 1, `unlit.modules.profile.domain.settings`); `Profile(..., check_commands:
  tuple[str, ...], check_max_fixes: int, check_protected: tuple[str, ...])` and the `check` entry of `as_document`
  (Task 2).
- Produces: `SETTINGS` and `KEYS` end with `check.commands`, `check.max_fixes`, `check.protected`. `read_profile(document)`
  returns a `Profile` whose `check_*` fields hold the document's `[check]` values (lists as tuples) or the defaults, and
  refuses bad `check` values with `ProfileInvalid`. Card 06.2.2 reads these fields.

- [ ] **Step 1: Write the failing catalogue tests (`test_settings.py`)**

In `tests/modules/profile/domain/test_settings.py`, replace `test_the_settings_are_these_nine_in_order` with:

```python
def test_the_settings_are_these_twelve_in_order():
    assert [s.name for s in SETTINGS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
    ]
```

Leave `test_a_default_satisfies_its_own_rule` and `test_a_setting_without_a_default_says_what_is_shown_instead`
unedited.

- [ ] **Step 2: Write the failing key-catalogue tests (`test_published.py`)**

In `tests/modules/profile/domain/test_published.py`, replace `test_every_key_is_listed_once` with:

```python
def test_every_key_is_listed_once():
    assert [k.name for k in KEYS] == [
        "version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
        "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected",
    ]
```

and replace `test_the_key_catalogue_is_this_table` with:

```python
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
    )
```

- [ ] **Step 3: Write the failing lookup and explain tests**

In `tests/modules/profile/application/logic/test_lookup.py`, add one row to `test_keys_named`'s table, after the
`id="a table finds its keys"` row:

```python
    pytest.param("check", ["check.commands", "check.max_fixes", "check.protected"], id="the check table finds its keys"),
```

In `tests/modules/profile/application/test_explain.py`, replace `ALL` with:

```python
ALL = ("version", "run.base_branch", "run.max_concurrent", "run.isolation", "verify.commands", "harness.timeout",
       "harness.timeouts.<phase>", "docs.specs", "docs.plans", "check.commands", "check.max_fixes", "check.protected")
```

and add one row to `test_the_keys_asked_for_are_explained`'s table, after the `id="the per-phase table explains its one key"` row:

```python
    pytest.param("check", ["check.commands", "check.max_fixes", "check.protected"], id="the check table explains its keys"),
```

- [ ] **Step 4: Write the failing `read_profile` tests (`test_read_profile.py`)**

In `tests/modules/profile/application/logic/test_read_profile.py`:

Change the settings import to:

```python
from unlit.modules.profile.domain.settings import (
    SETTINGS,
    OneOf,
    RelativePath,
    RelativePathList,
    Setting,
    Text,
    TextList,
    Whole,
)
```

Replace `FULL` with:

```python
FULL = {
    "version": 1,
    "run": {"base_branch": "main", "max_concurrent": 2, "isolation": "bwrap"},
    "verify": {"commands": ["uv run pytest", "uv run ruff check"]},
    "harness": {"timeout": 1800, "timeouts": {"review": 600, "implement": 5400}},
    "docs": {"specs": "specs", "plans": "plans"},
    "check": {"commands": ["c --findings"], "max_fixes": 5, "protected": ["architecture/", "unlit.toml"]},
}
```

Replace `test_an_empty_document_is_the_defaults` and `test_every_key_is_read` with:

```python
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
```

In `test_read_profile_refuses`'s table, add these rows after the `id="an empty docs folder is refused"` row:

```python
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
```

After `test_the_boundaries_of_a_timeout_are_accepted`, add:

```python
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
```

Replace `_MANY_MISTAKES` with (the `check` entry is placed **first**, before `docs`, so only the table order can put
its problems after `docs`'):

```python
_MANY_MISTAKES = {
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

Replace `test_the_problems_come_in_the_order_of_the_document_walk` with (every existing row keeps its place; four rows
are added):

```python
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
    ]
```

Replace `_refused` with:

```python
def _refused(setting: Setting) -> object:
    return {Whole: "x", Text: 5, OneOf: 5, TextList: "x", RelativePath: "/abs", RelativePathList: ["/abs"]}[type(setting.rule)]
```

- [ ] **Step 5: Write the failing acceptance tests (`tests/acceptance/test_profile.py`)**

After `BROKEN = ...`, add:

```python
CHECKED = 'version = 1\n\n[check]\ncommands = ["c --findings"]\nmax_fixes = 3\nprotected = ["architecture/"]\n'
OUT_OF_RANGE = 'version = 1\n\n[check]\nmax_fixes = 0\n'
```

In `test_profile`'s table, add these rows after the `id="a new profile into a missing folder fails"` row:

```python
    pytest.param(VALID, ["profile", "explain", "check"], 0,
                 {"ok": True, "data": {"keys": [
                     {"name": "check.commands", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty strings", "meaning": "the checker commands; none means no checker"},
                     {"name": "check.max_fixes", "type": "integer", "default": "2",
                      "accepts": "an integer from 1 to 5", "meaning": "how many times the fixer may run for one subtask"},
                     {"name": "check.protected", "type": "list of strings", "default": "[]",
                      "accepts": "a list of non-empty relative paths with no `..` part",
                      "meaning": "what the fixer may not change"},
                 ]}},
                 id="explaining check lists and explains its three keys"),
    pytest.param(CHECKED, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"check": {
                     "commands": ["c --findings"], "max_fixes": 3, "protected": ["architecture/"]}}}},
                 id="a checked file shows its check table"),
    pytest.param(VALID, ["profile", "check", "{tmp}/unlit.toml"], 0,
                 {"ok": True, "data": {"profile": {"check": {"commands": [], "max_fixes": 2, "protected": []}}}},
                 id="a file without a check table shows its defaults"),
    pytest.param(OUT_OF_RANGE, ["profile", "check", "{tmp}/unlit.toml"], 1,
                 {"ok": False, "error": {"type": "ProfileInvalid", "problems": [
                     {"key": "check.max_fixes", "message": "must be an integer from 1 to 5"}]}},
                 id="a check table out of range fails the check"),
```

Replace `test_explaining_every_key_lists_the_keys` with:

```python
def test_explaining_every_key_lists_the_keys(client):
    result = client(["profile", "explain"])
    document = json.loads(result.stdout)
    assert (result.exit_code, document["ok"]) == (0, True)
    assert document["data"]["keys"] and all(key["name"] for key in document["data"]["keys"])
    assert [key["name"] for key in document["data"]["keys"]][-3:] == ["check.commands", "check.max_fixes", "check.protected"]
```

The JSON object of a key has exactly the fields `name`, `type`, `default`, `accepts`, `meaning` (checked with
`uv run unlit profile explain run.isolation`).

- [ ] **Step 6: Run the new tests to verify they fail**

Run: `uv run pytest tests/modules/profile tests/acceptance/test_profile.py -q`
Expected: collection succeeds (`RelativePathList` exists since Task 1), and these FAIL, each for the right reason:
- `test_the_settings_are_these_twelve_in_order`, `test_every_key_is_listed_once`, `test_the_key_catalogue_is_this_table`:
  the lists lack the three `check` rows;
- `test_keys_named[the check table finds its keys]`, `test_the_keys_asked_for_are_explained[the check table explains its keys]`,
  `test_explain[...]` rows using `ALL`: missing keys;
- `test_every_key_is_read`, `test_the_check_table_is_read`: values read as defaults or refused with
  `check is not a key of the profile`;
- `test_read_profile_refuses` and `test_a_check_refusal_says_what_is_accepted` `check` rows: refused with
  `check is not a key of the profile` or not refused at all;
- `test_the_problems_come_in_the_order_of_the_document_walk`, `test_check_not_a_table_comes_after_docs`: `check`
  reported as an unknown top-level key;
- the four new acceptance rows and `test_explaining_every_key_lists_the_keys`.
`test_an_empty_document_is_the_defaults` already passes (Task 2 gave the defaults): that is expected.

- [ ] **Step 7: Add the three settings**

In `unlit/modules/profile/domain/settings.py`, replace the tuple `SETTINGS` with:

```python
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
)
```

- [ ] **Step 8: Read the `check` table in `read_profile`**

In `unlit/modules/profile/application/logic/read_profile.py`, replace the whole function `read_profile` with:

```python
def read_profile(document: Mapping[str, object]) -> Profile:
    """The profile `document` states, every key it leaves out taking its default. Refuses with `ProfileInvalid`, naming
    every problem at once, when the document holds a key the profile does not have, a table that is not one, a value its
    setting does not accept, or a time limit under a name that is not a phase. The problems come in this order: the
    unknown top-level keys, in the document's order; then, for each of the tables run, verify, harness, docs and check
    in that order, that it is not a table or its unknown keys, in the document's order; then the values, in the order
    of the keys of the profile, those of harness.timeouts being first the names that are not phases and then the values
    of the phases, both in the document's order."""
    run, run_table = _table(document, "run")
    verify, verify_table = _table(document, "verify")
    harness, harness_table = _table(document, "harness")
    docs, docs_table = _table(document, "docs")
    check, check_table = _table(document, "check")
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
    problems = (
        *_unknown(document, _TOP, ""), *run_table, *verify_table, *harness_table, *docs_table, *check_table,
        *version_problems, *base_branch_problems, *max_concurrent_problems, *isolation_problems, *commands_problems,
        *timeout_problems, *timeouts_problems, *specs_problems, *plans_problems, *checkers_problems,
        *max_fixes_problems, *protected_problems,
    )
    if problems:
        raise ProfileInvalid(problems)
    return Profile(
        version=version, base_branch=base_branch, max_concurrent=max_concurrent, isolation=isolation,
        verify_commands=tuple(commands), harness_timeout=timeout, harness_timeouts=timeouts, specs_dir=specs, plans_dir=plans,
        check_commands=tuple(checkers), check_max_fixes=max_fixes, check_protected=tuple(protected),
    )
```

Nothing else in the file changes: `_TOP` and `_known("check")` already derive `check` and its three keys from
`SETTINGS`. The docstring's only change is "run, verify, harness, docs and check".

- [ ] **Step 9: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/profile tests/acceptance/test_profile.py -q`
Expected: all PASS, including the three new parametrised cases of `test_a_refusal_says_exactly_what_the_catalogue_accepts`
(`check.commands`, `check.max_fixes`, `check.protected`) and of `test_a_default_satisfies_its_own_rule`.

- [ ] **Step 10: Confirm the starter and the repository's own profile are untouched**

Run: `git diff --stat -- unlit/modules/profile/application/logic/starter.py unlit.toml tests/scenario unlit/bootstrap`
Expected: no output.
Run: `uv run unlit profile check unlit.toml`
Expected: `"ok": true` and `"check": {"commands": [], "max_fixes": 2, "protected": []}` under `data.profile`.

- [ ] **Step 11: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If a test outside the files of this plan turns red, read it, do not edit it, and stop and report.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/profile/domain/settings.py unlit/modules/profile/application/logic/read_profile.py \
  tests/modules/profile/domain/test_settings.py tests/modules/profile/domain/test_published.py \
  tests/modules/profile/application/logic/test_read_profile.py tests/modules/profile/application/logic/test_lookup.py \
  tests/modules/profile/application/test_explain.py tests/acceptance/test_profile.py
git commit -m "profile: the check table, its three settings, read by read_profile"
```
<!-- task-pipeline: validated -->
