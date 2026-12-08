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
