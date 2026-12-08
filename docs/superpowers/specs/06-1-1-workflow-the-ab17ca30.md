# 06.1.1 workflow: the findings document

Card `ab17ca30`, the first subtask of story S1 ("The loop in the workflow", card `4dbd9e76`) of milestone M06, the
checker loop. The parent design is `docs/superpowers/specs/2026-12-08-phase-06-checker-loop-design.md` and its plan is
`docs/superpowers/plans/2026-12-08-phase-06-checker-loop.md`; neither is in this checkout's tree, both are on the local
branch `m06-spec` (`git show m06-spec:<path>`). Citations below are "design §n, l. a-b" and "plan l. a-b", line numbers
of those files at `m06-spec`.

This card adds two pure modules and their unit tests. Nothing calls the modules yet: card 06.1.3 does (design §5.1,
l. 150-153).

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| A checker prints one JSON object on stdout; `findings` is a required list; each entry an object with a non-blank string `message`; `file`, `line` (an integer of 1 or more), `rule`, `fix`, `hint` optional, `null` means absent | design §3, l. 55-66 |
| Every other key, at the top and in an entry, is ignored | design §3, l. 67 |
| Anything else is not a findings document | design §3, l. 68-69 |
| The report is exactly `clean`, `count`, `findings`, `detail`, `protected`, in that order; a row is `{"command", "message", "file", "line", "rule", "fix", "hint"}`, an absent value `None`; `detail` is `""` when clean | design §3.1, l. 90-97 |
| The brief's text, its line forms, `FINDINGS_SHOWN = 20`, the `... and <n> more.` line, the last line only with an attempt folder | design §3.1, l. 99-111 |
| `findings.py` reads the document and builds the rows and the brief; `check_gates.py` holds `check_is_clean(check)` and `no_findings_gate(result)`; the gate answers `None` when `result["clean"]` is `True`, else `{"blocked": "check", "detail": <the report's detail>}`; a non-mapping is blocked | design §5.1, l. 150-153 |
| `read_findings` raises `ValueError` whose message is the `<reason>` that card 06.1.3 wraps in `<command> printed no findings document (one JSON object with a "findings" list): <reason>` | design §3, l. 78; plan l. 46-47 |
| Unit tests in `tests/modules/workflow/application/logic/test_findings.py` and `test_check_gates.py`, written first | design §10, l. 339; plan l. 52-57 |
| No checker, no difference: nothing existing changes behavior | design §9, l. 320-322; card |
| The engine names no checker: no `xarch` under `unlit/` | card |
| `unlit` owns the findings document (settled) | design §12, row 1, l. 381 |
| No I/O, no clock; logic files hold functions and constants only; no `#` comments; contract-only docstrings | card; `CLAUDE.md`; `AGENTS.md` |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` stay green | card; `CLAUDE.md` |

Where the card and the design differ: the card says the design "pins every text". It does not pin the `<reason>` of
each refusal (design §3, l. 78 shows only the wrapper) nor the detail of `no_findings_gate` for a result that is not a
mapping (design §5.1, l. 153 says only "blocked"). This spec pins them (sections 3.3 and 5).

Where the design and the code differ: none found. `application/logic/` has no `findings.py` or `check_gates.py` today,
and `uv run xarch where` places both, and both test files, in module `workflow`, tier unit.

## 2. Files

| File | Holds |
|---|---|
| `unlit/modules/workflow/application/logic/findings.py` | `FINDINGS_SHOWN`, `read_findings`, `finding_rows`, `findings_brief`, `check_report` |
| `unlit/modules/workflow/application/logic/check_gates.py` | `check_is_clean`, `no_findings_gate` |
| `tests/modules/workflow/application/logic/test_findings.py` | unit tests of `findings.py` |
| `tests/modules/workflow/application/logic/test_check_gates.py` | unit tests of `check_gates.py` |

Both modules import only the standard library (`json`, `collections.abc`). No other file changes.

## 3. `read_findings(stdout: str) -> list[dict[str, object]]`

### 3.1 What it accepts

`stdout` parsed with `json.loads` (surrounding whitespace is allowed, as `json.loads` allows it) is a findings
document when:

- it is a JSON object;
- it has the key `findings`, whose value is a list (an empty list is a document with no finding);
- every entry of that list is an object with:
  - `message`: a string that is not empty after stripping whitespace;
  - `file`, `rule`, `fix`, `hint`: each absent, `null`, or a string (any string, the empty one included);
  - `line`: absent, `null`, or an integer of 1 or more. `true` and `false` are not integers; `12.0` is not an integer.

Unknown keys, at the top and in an entry, are ignored and never appear in a row.

### 3.2 What it answers

One row per entry, in document order, each a new `dict` with exactly the keys `message`, `file`, `line`, `rule`, `fix`,
`hint`, in that order. A key that is absent or `null` is `None`; every other value is the one printed, unchanged (a
message is not stripped). A document with an empty `findings` answers `[]`.

### 3.3 What it refuses

Anything else raises `ValueError`, whose message is exactly one reason below, the first that applies, checked in this
order. `<i>` is the entry's position in `findings`, counted from 1; the first bad entry decides, and within an entry the
keys are checked in the order `message`, `file`, `line`, `rule`, `fix`, `hint`. `<type>` is the JSON name of the value's
type: `object`, `array`, `string`, `number`, `boolean`, `null`.

| Case | Reason |
|---|---|
| `stdout` is empty or only whitespace | `the output is empty` |
| `stdout` is not JSON, or JSON the parser cannot read (nesting too deep, an integer too long) | `the output is not JSON: <msg>` where `<msg>` is `str()` of the parser's error |
| the value is not an object | `the output is <a/an> <type>, not an object` |
| no `findings` key | `it has no "findings" key` |
| `findings` is not a list (`null` included) | `"findings" is <a/an> <type>, not a list` |
| an entry is not an object | `finding <i> is <a/an> <type>, not an object` |
| `message` absent or `null` | `finding <i> has no "message"` |
| `message` not a string | `finding <i>: "message" is <a/an> <type>, not a string` |
| `message` blank | `finding <i>: "message" is blank` |
| `file`, `rule`, `fix` or `hint` not a string (and not `null`) | `finding <i>: "<key>" is <a/an> <type>, not a string` |
| `line` not an integer (and not `null`) | `finding <i>: "line" is <a/an> <type>, not an integer` |
| `line` an integer below 1 | `finding <i>: "line" is <n>, not 1 or more` |

`<a/an>` is `an` before `object` and `array`, `a` before every other type name; for `null` the text reads `is null`
(no article): e.g. `"findings" is null, not a list`. A JSON number of any kind (`1`, `1.5`, `1e3`, `NaN`) is `number`.

`stdout` that is not a `str` is outside the contract.

## 4. The rows, the brief, the report

### 4.1 `finding_rows(command: str, findings: Iterable[Mapping[str, object]]) -> list[dict[str, object]]`

One new `dict` per finding, in the order given, with exactly the keys `command`, `message`, `file`, `line`, `rule`,
`fix`, `hint`, in that order: `command` is the argument, the others are the finding's values, `None` for a key the
finding lacks. Empty `findings` answers `[]`. The inputs are not mutated.

### 4.2 `findings_brief(rows: Sequence[Mapping[str, object]], where: str | None = None) -> str`

Lines joined with `"\n"`, no trailing newline:

1. `<count> finding(s) from the check:` where `<count>` is `len(rows)`; `finding(s)` is literal for every count.
2. One line per row for the first `FINDINGS_SHOWN` rows: `- ` then the location, then `<message>`, then
   ` [<rule>]` when the rule is given, then ` Fix: <fix>` when the fix is given. The location is `<file>:<line>: `
   with a file and a line, `<file>: ` with a file and no line, and nothing without a file, even when a line is given.
   A value is *given* when it is not `None` and not blank after stripping; a given value is printed unchanged.
3. `... and <n> more.` when `len(rows) > FINDINGS_SHOWN`, `<n>` being `len(rows) - FINDINGS_SHOWN`; absent otherwise.
4. `All of them: <where>/findings.json` when `where` is given (not `None`, not blank); absent otherwise. `where` is
   printed as given with trailing `/` removed, so `a/b/` and `a/b` both give `All of them: a/b/findings.json`.

`FINDINGS_SHOWN = 20` is a module constant. With no rows the brief is the first line (and the last, when `where` is
given); no caller in this milestone asks for it.

### 4.3 `check_report(rows: Sequence[Mapping[str, object]], protected: Mapping[str, str], where: str | None = None) -> dict[str, object]`

A new `dict` with exactly these keys in this order:

- `clean`: `True` when `rows` is empty, else `False`;
- `count`: `len(rows)`;
- `findings`: a `list` of the rows, in the order given;
- `detail`: `""` when clean, else `findings_brief(rows, where)`;
- `protected`: a `dict` equal to `protected` (the fingerprint of design §6.2, passed through; this card does not compute
  it).

## 5. `check_gates.py`

- `check_is_clean(check: object) -> bool`: `True` exactly when `check` is a `Mapping` and `check.get("clean") is True`.
  `1`, `"true"`, a missing `clean`, `None` and any non-mapping are `False`. The parameter is named `check` because
  card 06.1.5 binds the `check` step's result under that name (binding is by parameter name,
  `application/logic/binding.py`).
- `no_findings_gate(result: object) -> dict[str, str] | None`:
  - `None` when `check_is_clean(result)`;
  - for a `Mapping` that is not clean: `{"blocked": "check", "detail": <detail>}` where `<detail>` is
    `result["detail"]` when it is a string that is not blank, unchanged; otherwise
    `the check was not clean and reported no detail`;
  - for anything that is not a `Mapping`: `{"blocked": "check", "detail": "the check step returned no report mapping,
    so nothing established that the checker found nothing"}`.

  The parameter is named `result`, the name gates bind a step's result under (`application/logic/binding.py`,
  `gate_values`).

The gate never raises. Both functions have no side effect.

## 6. Tests

All unit tier: the code under test is pure, in `application/logic/`, and `tests/modules/workflow/application/logic/`
mirrors it (`docs/project/testing.md`; the folder is the unit tier). Parametrized tables with `pytest.param(..., id=...)`
as in `test_gates.py`, each id stating an outcome; no fakes, no private names, no clock, nothing skipped. Every test
is written before the code it covers and fails first for the missing name.

`tests/modules/workflow/application/logic/test_findings.py`:

| Test | Proves |
|---|---|
| `test_a_document_is_read` (table) | every key given → a row with every value; only `message` → the other five `None`; `null` for each optional key → `None`; unknown keys at the top and in an entry → ignored and absent from the row; `{"findings": []}` → `[]`; whitespace around the object → read; two entries → two rows in document order; a message with surrounding spaces is kept unchanged; an empty-string `file` is kept as `""` |
| `test_a_row_has_the_keys_in_order` | `list(row)` is `["message", "file", "line", "rule", "fix", "hint"]` |
| `test_what_is_not_a_document_is_refused` (table) | one row per line of the table in section 3.3, each asserting the exact `ValueError` message (for "not JSON", the exact text for `"{"`); plus `line: true`, `line: 1.5`, `line: "3"`, `line: 0`, `line: -2`, `findings: null`, `message: ""`, `message: "  "`, `message: 3`, `hint: 1`, and an entry that is an array; and the first bad entry deciding when entries 1 and 2 are both bad |
| `test_finding_rows_puts_the_command_first` | keys `command, message, file, line, rule, fix, hint` in order, values carried, order of findings kept, empty in → empty out |
| `test_a_brief_line` (table) | file and line; file only; line without file (no location); neither; with a rule; with a fix; with rule and fix; a blank rule, fix and file read as not given |
| `test_the_brief_shows_twenty` | exactly 20 rows → 21 lines, no `... and` line |
| `test_the_brief_says_how_many_more` | 21 rows → 20 row lines then `... and 1 more.`; 45 rows → `... and 25 more.` |
| `test_the_brief_names_the_folder_only_when_given` (table) | `where=None` → no last line; `""` → none; `"a/b"` and `"a/b/"` → `All of them: a/b/findings.json` as the last line |
| `test_the_brief_head_counts_every_row` | the first line is `<n> finding(s) from the check:` for 1 and for 21 |
| `test_a_clean_report` | `check_report([], {"unlit.toml": "ab"}, "d")` equals `{"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": "ab"}}` and its keys are in that order |
| `test_a_report_with_findings` | keys in order; `clean` False; `count`; `findings` equal to the rows; `detail` equals `findings_brief(rows, where)` |

`tests/modules/workflow/application/logic/test_check_gates.py`:

| Test | Proves |
|---|---|
| `test_check_is_clean` (table) | `{"clean": True}` → True; `{"clean": False}`, `{"clean": 1}`, `{"clean": "true"}`, `{}`, `None`, `[]`, `"clean"` → False |
| `test_no_findings_gate` (table) | a clean report → `None`; a report with findings → blocked `check` with the report's detail exactly; a mapping with `clean: False` and no or blank detail → the fallback text; `None`, a list and a string → blocked with the non-mapping text |
| `test_the_gate_passes_exactly_when_the_check_is_clean` (table, one row per input of the two tables above, no loop in the body: `docs/project/testing.md` §5.2-5.3) | `no_findings_gate(x) is None` equals `check_is_clean(x)` |

## 7. Out of scope

- Running a command, the exit code's meaning, the "broken" rows of design §3 (l. 77-79), `CheckError`, `CheckService`,
  `findings.json` and the suite logs: card 06.1.3.
- The protected paths and the fingerprint (design §6): card 06.1.3, `protected_paths.py`. This card passes
  `protected` through.
- `Step.on_fail` and looping: card 06.1.2. The fixer and its inputs: 06.1.4. Wiring `check_is_clean` and
  `no_findings_gate` into a workflow: 06.1.5.
- The profile, runs, Integrate, acceptance and the docs (`engine-deviations.md` included): S2, S3.
- Any change to `xarch`, a `[check]` table in this repository's `unlit.toml`, severities, a warn-only checker
  (design §12, §13).

## 8. Hand-off to the planner

Global constraints (one line each, verbatim from the card and `CLAUDE.md`):

- No `#` comments in `unlit/` or `tests/`; tool directives stay.
- Docstrings state the contract only.
- Do not write `xarch` anywhere under `unlit/`.
- No I/O, no clock in `application/logic/`; functions and constants only, no class.
- Run `uv run xarch where <path>` before creating each of the four files.
- A verdict's or refusal's test is written before its code and fails for the right reason first.
- No test reaches a private name, is skipped, or asserts on the wall clock.
- Nothing under `tests/scenario/` is touched; no file outside the four of section 2 is changed.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

Task cut: two tasks, each with its own test cycle. Task 1, `findings.py` and `test_findings.py` (sections 3, 4).
Task 2, `check_gates.py` and `test_check_gates.py` (section 5); it imports nothing from `findings.py` but its tests
may build a report with `check_report` to assert the gate passes the report's detail through.

Review focus (inputs no row of the design names, most likely to bite first):

1. `line: true` or `false` (a `bool` is an `int` in Python) must be refused, not read as 1 or 0.
2. Blank `file`, `rule` or `fix` must not print `: `, ` []` or ` Fix: ` in the brief.
3. `findings: null` and a top-level `null` or array must be refused with a reason, not crash with `TypeError`.
4. A `where` with a trailing `/` must not print `//findings.json`.
5. `{"clean": 1}` or `{"clean": "true"}` must not pass the gate.
