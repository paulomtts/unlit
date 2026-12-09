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
| `stdout` is not JSON | `the output is not JSON: <msg>` where `<msg>` is `str()` of the `json.JSONDecodeError` |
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

---

# 06.1.1 The Findings Document Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add two pure modules to `workflow`'s `application/logic/`: `findings.py` (read a checker's findings document; build its rows, its brief and the check report) and `check_gates.py` (`check_is_clean`, `no_findings_gate`), each with its unit tests.

**Architecture:** Both files are pure functions and constants over plain `dict`s, standard library only (`json`, `collections.abc`). `read_findings` refuses anything that is not a findings document with a `ValueError` whose message is the exact reason of spec §3.3; `check_report` produces the report dict that `no_findings_gate` judges. Nothing calls either module yet (card 06.1.3 will).

**Tech Stack:** Python 3.13, pytest (parametrized tables of `pytest.param(..., id=...)`), ruff, `xarch` (architecture checker), `uv`.

**Spec:** `docs/superpowers/specs/06-1-1-workflow-the-ab17ca30.md` (prepended above).

## Global Constraints

- No `#` comments in `unlit/` or `tests/`; tool directives stay.
- Docstrings state the contract only.
- Do not write `xarch` anywhere under `unlit/`.
- No I/O, no clock in `application/logic/`; functions and constants only, no class.
- Run `uv run xarch where <path>` before creating each of the four files.
- A verdict's or refusal's test is written before its code and fails for the right reason first.
- No test reaches a private name, is skipped, or asserts on the wall clock.
- Nothing under `tests/scenario/` is touched; no file outside the four of section 2 is changed.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.

Tooling notes for the engineer:

- `ruff.toml` sets `line-length = 140` and the pytest style: `parametrize` names as one comma-separated string, values as a list, rows as tuples. `PT011` refuses a bare `pytest.raises(ValueError)`: pass `match=`.
- A table test's body has no `if`, `match`, `try`, `for` or `while` (`docs/project/testing.md` §5.2-5.3); every row is a `pytest.param` with an `id` stating the outcome, unique within its table.
- Tests import only public names. Helpers in the test file (`document`, `expected_row`, ...) are plain module functions, not fixtures.

## Review Focus

1. `line: true` or `false` (a `bool` is an `int` in Python) must be refused, not read as 1 or 0. Pinned in Task 1 by rows `a line of true is refused, not read as one` and `a line of false is refused, not read as zero` of `test_what_is_not_a_document_is_refused`.
2. Blank `file`, `rule` or `fix` must not print `: `, ` []` or ` Fix: ` in the brief. Pinned in Task 1 by row `a blank file, rule and fix are not given` of `test_a_brief_line`.
3. `findings: null` and a top-level `null` or array must be refused with a reason, not crash with `TypeError`. Pinned in Task 1 by rows `null findings are refused`, `a top-level null is refused without an article`, `a top-level array is refused`.
4. A `where` with a trailing `/` must not print `//findings.json`. Pinned in Task 1 by row `a trailing slash is not doubled` of `test_the_brief_names_the_folder_only_when_given`.
5. `{"clean": 1}` or `{"clean": "true"}` must not pass the gate. Pinned in Task 2 by rows `clean one is blocked` and `clean as text is blocked with the fallback` of `test_no_findings_gate`, and the matching rows of the other two tables.

## File Structure

| File | Responsibility |
|---|---|
| `unlit/modules/workflow/application/logic/findings.py` (create) | `FINDINGS_SHOWN`, `FINDING_KEYS`, `read_findings`, `finding_rows`, `findings_brief`, `check_report` |
| `tests/modules/workflow/application/logic/test_findings.py` (create) | unit tests of `findings.py` |
| `unlit/modules/workflow/application/logic/check_gates.py` (create) | `check_is_clean`, `no_findings_gate` |
| `tests/modules/workflow/application/logic/test_check_gates.py` (create) | unit tests of `check_gates.py` |

No other file changes. Both test folders already exist with an `__init__.py`.

---

### Task 1: `findings.py`, the findings document, its rows, brief and report

**Files:**
- Create: `unlit/modules/workflow/application/logic/findings.py`
- Test: `tests/modules/workflow/application/logic/test_findings.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces (Task 2's tests use `check_report`; cards 06.1.3-06.1.5 use the rest):
  - `FINDINGS_SHOWN: int = 20`
  - `FINDING_KEYS: tuple[str, ...] = ("message", "file", "line", "rule", "fix", "hint")`
  - `read_findings(stdout: str) -> list[dict[str, object]]`, raises `ValueError(<reason>)`
  - `finding_rows(command: str, findings: Iterable[Mapping[str, object]]) -> list[dict[str, object]]`
  - `findings_brief(rows: Sequence[Mapping[str, object]], where: str | None = None) -> str`
  - `check_report(rows: Sequence[Mapping[str, object]], protected: Mapping[str, str], where: str | None = None) -> dict[str, object]`

- [ ] **Step 1: Confirm where the two files go**

Run:
```bash
uv run xarch where unlit/modules/workflow/application/logic/findings.py
uv run xarch where tests/modules/workflow/application/logic/test_findings.py
```
Expected: the first prints `part: application/logic/ in module 'workflow'` and `tested by: unit tier: tests/modules/workflow/application/logic/test_findings.py`; the second prints `kind: test, unit tier`. If either says something else, stop and report it.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_findings.py` with exactly:

```python
import json
import re

import pytest

from unlit.modules.workflow.application.logic.findings import (
    FINDINGS_SHOWN,
    check_report,
    finding_rows,
    findings_brief,
    read_findings,
)

COMMAND = "uv run lint --json"
PROTECTED = {"unlit.toml": "ab"}
REPORT_KEYS = ["clean", "count", "findings", "detail", "protected"]


def document(*entries):
    return json.dumps({"findings": list(entries)})


def expected_row(message, **values):
    return {"message": message, "file": None, "line": None, "rule": None, "fix": None, "hint": None} | values


def brief_row(message, **values):
    return {"command": COMMAND} | expected_row(message, **values)


def numbered_rows(count):
    return [brief_row(f"finding {number}") for number in range(1, count + 1)]


@pytest.mark.parametrize("stdout, rows", [
    pytest.param(document({"message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": "remove it",
                           "hint": "see the docs"}),
                 [{"message": "unused import", "file": "a.py", "line": 3, "rule": "F401", "fix": "remove it",
                   "hint": "see the docs"}],
                 id="every key given is read into the row"),
    pytest.param(document({"message": "unused import"}), [expected_row("unused import")],
                 id="a message alone leaves the other five none"),
    pytest.param(document({"message": "unused import", "file": None, "line": None, "rule": None, "fix": None, "hint": None}),
                 [expected_row("unused import")], id="null for each optional key is none"),
    pytest.param(json.dumps({"tool": "lint", "findings": [{"message": "unused import", "severity": "high"}]}),
                 [expected_row("unused import")], id="unknown keys at the top and in an entry are ignored"),
    pytest.param('{"findings": []}', [], id="an empty findings list reads as no rows"),
    pytest.param(' \n{"findings": [{"message": "unused import"}]}\n\t', [expected_row("unused import")],
                 id="whitespace around the object is allowed"),
    pytest.param(document({"message": "first"}, {"message": "second"}), [expected_row("first"), expected_row("second")],
                 id="two entries are two rows in document order"),
    pytest.param(document({"message": "  unused import  "}), [expected_row("  unused import  ")],
                 id="a message with surrounding spaces is kept unchanged"),
    pytest.param(document({"message": "unused import", "file": ""}), [expected_row("unused import", file="")],
                 id="an empty file is kept as the empty string"),
    pytest.param(document({"message": "unused import", "line": 1}), [expected_row("unused import", line=1)],
                 id="line one is the lowest line read"),
])
def test_a_document_is_read(stdout, rows):
    assert read_findings(stdout) == rows


def test_a_row_has_the_keys_in_order():
    rows = read_findings(document({"hint": "h", "line": 2, "message": "unused import", "file": "a.py"}))
    assert list(rows[0]) == ["message", "file", "line", "rule", "fix", "hint"]


@pytest.mark.parametrize("stdout, reason", [
    pytest.param("", "the output is empty", id="empty output is refused as empty"),
    pytest.param(" \n\t", "the output is empty", id="whitespace only is refused as empty"),
    pytest.param("{", "the output is not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)",
                 id="output that is not JSON is refused with the parser's message"),
    pytest.param("[]", "the output is an array, not an object", id="a top-level array is refused"),
    pytest.param('"text"', "the output is a string, not an object", id="a top-level string is refused"),
    pytest.param("3", "the output is a number, not an object", id="a top-level number is refused"),
    pytest.param("true", "the output is a boolean, not an object", id="a top-level boolean is refused"),
    pytest.param("null", "the output is null, not an object", id="a top-level null is refused without an article"),
    pytest.param('{"result": []}', 'it has no "findings" key', id="an object without findings is refused"),
    pytest.param('{"findings": null}', '"findings" is null, not a list', id="null findings are refused"),
    pytest.param('{"findings": {}}', '"findings" is an object, not a list', id="findings that are an object are refused"),
    pytest.param('{"findings": "none"}', '"findings" is a string, not a list', id="findings that are a string are refused"),
    pytest.param(document("unused import"), "finding 1 is a string, not an object", id="an entry that is a string is refused"),
    pytest.param(document(["unused import"]), "finding 1 is an array, not an object", id="an entry that is an array is refused"),
    pytest.param(document({}), 'finding 1 has no "message"', id="an entry without a message is refused"),
    pytest.param(document({"message": None}), 'finding 1 has no "message"', id="a null message is refused as missing"),
    pytest.param(document({"message": 3}), 'finding 1: "message" is a number, not a string',
                 id="a message that is a number is refused"),
    pytest.param(document({"message": ""}), 'finding 1: "message" is blank', id="an empty message is refused as blank"),
    pytest.param(document({"message": "  "}), 'finding 1: "message" is blank', id="a message of spaces is refused as blank"),
    pytest.param(document({"message": "m", "file": 3}), 'finding 1: "file" is a number, not a string',
                 id="a file that is a number is refused"),
    pytest.param(document({"message": "m", "rule": []}), 'finding 1: "rule" is an array, not a string',
                 id="a rule that is an array is refused"),
    pytest.param(document({"message": "m", "fix": {}}), 'finding 1: "fix" is an object, not a string',
                 id="a fix that is an object is refused"),
    pytest.param(document({"message": "m", "hint": 1}), 'finding 1: "hint" is a number, not a string',
                 id="a hint that is a number is refused"),
    pytest.param(document({"message": "m", "hint": False}), 'finding 1: "hint" is a boolean, not a string',
                 id="a hint that is a boolean is refused"),
    pytest.param(document({"message": "m", "line": True}), 'finding 1: "line" is a boolean, not an integer',
                 id="a line of true is refused, not read as one"),
    pytest.param(document({"message": "m", "line": False}), 'finding 1: "line" is a boolean, not an integer',
                 id="a line of false is refused, not read as zero"),
    pytest.param(document({"message": "m", "line": 1.5}), 'finding 1: "line" is a number, not an integer',
                 id="a fractional line is refused"),
    pytest.param(document({"message": "m", "line": 12.0}), 'finding 1: "line" is a number, not an integer',
                 id="a line written with a decimal point is refused"),
    pytest.param('{"findings": [{"message": "m", "line": NaN}]}', 'finding 1: "line" is a number, not an integer',
                 id="a line of NaN is refused"),
    pytest.param(document({"message": "m", "line": "3"}), 'finding 1: "line" is a string, not an integer',
                 id="a line that is a string is refused"),
    pytest.param(document({"message": "m", "line": 0}), 'finding 1: "line" is 0, not 1 or more', id="line zero is refused"),
    pytest.param(document({"message": "m", "line": -2}), 'finding 1: "line" is -2, not 1 or more',
                 id="a negative line is refused"),
    pytest.param(document({}, {"message": 3}), 'finding 1 has no "message"', id="the first bad entry decides"),
    pytest.param(document({"message": "m"}, {"message": "m", "line": 0}), 'finding 2: "line" is 0, not 1 or more',
                 id="a bad second entry is named by its position"),
    pytest.param(document({"message": "m", "hint": 1, "line": 0, "file": 2}), 'finding 1: "file" is a number, not a string',
                 id="within an entry the file is checked before the line and the hint"),
    pytest.param(document({"line": 0}), 'finding 1 has no "message"', id="within an entry the message is checked first"),
])
def test_what_is_not_a_document_is_refused(stdout, reason):
    with pytest.raises(ValueError, match=rf"\A{re.escape(reason)}\Z"):
        read_findings(stdout)


def test_finding_rows_puts_the_command_first():
    findings = [expected_row("first", file="a.py", line=3), {"message": "second", "rule": "F401"}]
    rows = finding_rows(COMMAND, findings)
    assert rows == [
        {"command": COMMAND, "message": "first", "file": "a.py", "line": 3, "rule": None, "fix": None, "hint": None},
        {"command": COMMAND, "message": "second", "file": None, "line": None, "rule": "F401", "fix": None, "hint": None},
    ]
    assert list(rows[1]) == ["command", "message", "file", "line", "rule", "fix", "hint"]
    assert findings == [expected_row("first", file="a.py", line=3), {"message": "second", "rule": "F401"}]
    assert finding_rows(COMMAND, []) == []


@pytest.mark.parametrize("row, line", [
    pytest.param(brief_row("unused import", file="a.py", line=3), "- a.py:3: unused import", id="a file and a line lead the line"),
    pytest.param(brief_row("unused import", file="a.py"), "- a.py: unused import", id="a file alone leads the line"),
    pytest.param(brief_row("unused import", line=3), "- unused import", id="a line without a file prints no location"),
    pytest.param(brief_row("unused import"), "- unused import", id="neither file nor line prints the message alone"),
    pytest.param(brief_row("unused import", file="a.py", line=3, rule="F401"), "- a.py:3: unused import [F401]",
                 id="a rule follows the message in brackets"),
    pytest.param(brief_row("unused import", fix="remove it"), "- unused import Fix: remove it", id="a fix follows the message"),
    pytest.param(brief_row("unused import", file="a.py", line=3, rule="F401", fix="remove it"),
                 "- a.py:3: unused import [F401] Fix: remove it", id="a rule comes before a fix"),
    pytest.param(brief_row("unused import", file="  ", line=3, rule="", fix=" "), "- unused import",
                 id="a blank file, rule and fix are not given"),
    pytest.param(brief_row("unused import", rule=" F401 "), "- unused import [ F401 ]", id="a given value is printed unchanged"),
    pytest.param(brief_row("unused import", hint="see the docs"), "- unused import", id="the hint is not printed"),
])
def test_a_brief_line(row, line):
    assert findings_brief([row]).split("\n")[1] == line


def test_the_brief_shows_twenty():
    lines = findings_brief(numbered_rows(20)).split("\n")
    assert FINDINGS_SHOWN == 20
    assert (len(lines), lines[1], lines[-1]) == (21, "- finding 1", "- finding 20")


@pytest.mark.parametrize("count, more", [
    pytest.param(21, "... and 1 more.", id="one row past twenty is one more"),
    pytest.param(45, "... and 25 more.", id="forty-five rows are twenty-five more"),
])
def test_the_brief_says_how_many_more(count, more):
    lines = findings_brief(numbered_rows(count)).split("\n")
    assert (len(lines), lines[-2], lines[-1]) == (22, "- finding 20", more)


@pytest.mark.parametrize("where, last", [
    pytest.param(None, "- finding 1", id="no folder prints no last line"),
    pytest.param("", "- finding 1", id="an empty folder prints no last line"),
    pytest.param("  ", "- finding 1", id="a blank folder prints no last line"),
    pytest.param("a/b", "All of them: a/b/findings.json", id="a folder is named as the last line"),
    pytest.param("a/b/", "All of them: a/b/findings.json", id="a trailing slash is not doubled"),
])
def test_the_brief_names_the_folder_only_when_given(where, last):
    assert findings_brief(numbered_rows(1), where).split("\n")[-1] == last


def test_the_folder_comes_after_how_many_more():
    lines = findings_brief(numbered_rows(21), "a/b").split("\n")
    assert lines[-2:] == ["... and 1 more.", "All of them: a/b/findings.json"]


@pytest.mark.parametrize("count, head", [
    pytest.param(1, "1 finding(s) from the check:", id="one row is counted"),
    pytest.param(21, "21 finding(s) from the check:", id="rows past twenty are counted too"),
])
def test_the_brief_head_counts_every_row(count, head):
    assert findings_brief(numbered_rows(count)).split("\n")[0] == head


def test_a_clean_report():
    report = check_report([], PROTECTED, "d")
    assert report == {"clean": True, "count": 0, "findings": [], "detail": "", "protected": {"unlit.toml": "ab"}}
    assert list(report) == REPORT_KEYS


def test_a_report_with_findings():
    rows = (brief_row("unused import", file="a.py", line=3, rule="F401"), brief_row("line too long"))
    report = check_report(rows, PROTECTED, "runs/x/check.1")
    assert list(report) == REPORT_KEYS
    assert report == {
        "clean": False,
        "count": 2,
        "findings": list(rows),
        "detail": findings_brief(rows, "runs/x/check.1"),
        "protected": {"unlit.toml": "ab"},
    }
    assert report["detail"] == (
        "2 finding(s) from the check:\n- a.py:3: unused import [F401]\n- line too long\nAll of them: runs/x/check.1/findings.json"
    )
```

Notes on what the tables pin (spec §3-§4): the refusal table has one row per line of the §3.3 table plus the extra inputs §6 asks for; the `"{"` row's reason is `str()` of the `json.JSONDecodeError` Python raises for `json.loads("{")`; `match=rf"\A{re.escape(reason)}\Z"` makes the match exact.

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_findings.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.findings'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/findings.py` with exactly:

```python
"""Read a checker's findings document, and turn its findings into rows, a brief and a check report."""

import json
from collections.abc import Iterable, Mapping, Sequence

FINDINGS_SHOWN = 20
FINDING_KEYS = ("message", "file", "line", "rule", "fix", "hint")


def _json_type(value: object) -> str:
    """The JSON name of a parsed value's type."""
    if value is None:
        return "null"
    if isinstance(value, bool):
        return "boolean"
    if isinstance(value, dict):
        return "object"
    if isinstance(value, list):
        return "array"
    if isinstance(value, str):
        return "string"
    return "number"


def _described(value: object) -> str:
    """The value's JSON type with its article: ``an object``, ``a string``, or ``null`` alone."""
    kind = _json_type(value)
    if kind == "null":
        return "null"
    article = "an" if kind in ("object", "array") else "a"
    return f"{article} {kind}"


def _text(position: int, entry: Mapping[str, object], key: str) -> str | None:
    """The entry's optional string under ``key``, ``None`` when absent or null."""
    value = entry.get(key)
    if value is None or isinstance(value, str):
        return value
    raise ValueError(f'finding {position}: "{key}" is {_described(value)}, not a string')


def _line(position: int, entry: Mapping[str, object]) -> int | None:
    """The entry's optional line, an integer of 1 or more, ``None`` when absent or null."""
    value = entry.get("line")
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f'finding {position}: "line" is {_described(value)}, not an integer')
    if value < 1:
        raise ValueError(f'finding {position}: "line" is {value}, not 1 or more')
    return value


def _message(position: int, entry: Mapping[str, object]) -> str:
    """The entry's required message, a string that is not blank."""
    value = entry.get("message")
    if value is None:
        raise ValueError(f'finding {position} has no "message"')
    if not isinstance(value, str):
        raise ValueError(f'finding {position}: "message" is {_described(value)}, not a string')
    if not value.strip():
        raise ValueError(f'finding {position}: "message" is blank')
    return value


def _row(position: int, entry: object) -> dict[str, object]:
    """One finding as a row of the six finding keys, checked in the order they are listed."""
    if not isinstance(entry, dict):
        raise ValueError(f"finding {position} is {_described(entry)}, not an object")
    return {
        "message": _message(position, entry),
        "file": _text(position, entry, "file"),
        "line": _line(position, entry),
        "rule": _text(position, entry, "rule"),
        "fix": _text(position, entry, "fix"),
        "hint": _text(position, entry, "hint"),
    }


def read_findings(stdout: str) -> list[dict[str, object]]:
    """The findings of a findings document, one row of ``FINDING_KEYS`` per entry in order.

    Raises ``ValueError`` whose message is the reason ``stdout`` is not a findings document.
    """
    if not stdout.strip():
        raise ValueError("the output is empty")
    try:
        document = json.loads(stdout)
    except json.JSONDecodeError as error:
        raise ValueError(f"the output is not JSON: {error}") from None
    if not isinstance(document, dict):
        raise ValueError(f"the output is {_described(document)}, not an object")
    if "findings" not in document:
        raise ValueError('it has no "findings" key')
    findings = document["findings"]
    if not isinstance(findings, list):
        raise ValueError(f'"findings" is {_described(findings)}, not a list')
    return [_row(position, entry) for position, entry in enumerate(findings, start=1)]


def finding_rows(command: str, findings: Iterable[Mapping[str, object]]) -> list[dict[str, object]]:
    """One new row per finding, in order: ``command`` first, then ``FINDING_KEYS``, ``None`` for a key it lacks."""
    return [{"command": command, **{key: finding.get(key) for key in FINDING_KEYS}} for finding in findings]


def _given(value: object) -> bool:
    """Whether ``value`` is neither ``None`` nor blank."""
    return value is not None and str(value).strip() != ""


def _brief_line(row: Mapping[str, object]) -> str:
    """One row as a line of the brief: location, message, rule, fix."""
    file, line = row.get("file"), row.get("line")
    location = ""
    if _given(file):
        location = f"{file}:{line}: " if _given(line) else f"{file}: "
    text = f"- {location}{row.get('message')}"
    rule, fix = row.get("rule"), row.get("fix")
    if _given(rule):
        text += f" [{rule}]"
    if _given(fix):
        text += f" Fix: {fix}"
    return text


def findings_brief(rows: Sequence[Mapping[str, object]], where: str | None = None) -> str:
    """The brief of ``rows``: a count, the first ``FINDINGS_SHOWN`` rows, how many more, and the folder that holds all."""
    lines = [f"{len(rows)} finding(s) from the check:"]
    lines.extend(_brief_line(row) for row in rows[:FINDINGS_SHOWN])
    if len(rows) > FINDINGS_SHOWN:
        lines.append(f"... and {len(rows) - FINDINGS_SHOWN} more.")
    if where is not None and where.strip():
        lines.append(f"All of them: {where.rstrip('/')}/findings.json")
    return "\n".join(lines)


def check_report(
    rows: Sequence[Mapping[str, object]],
    protected: Mapping[str, str],
    where: str | None = None,
) -> dict[str, object]:
    """A new report of ``clean``, ``count``, ``findings``, ``detail``, ``protected``: clean exactly when ``rows`` is empty,
    the brief as detail otherwise."""
    clean = len(rows) == 0
    return {
        "clean": clean,
        "count": len(rows),
        "findings": list(rows),
        "detail": "" if clean else findings_brief(rows, where),
        "protected": dict(protected),
    }
```

Why the pieces are shaped this way:
- `_row` builds its dict literal in the order `message, file, line, rule, fix, hint`; Python evaluates a dict literal left to right, so the first bad key in that order decides (spec §3.3).
- `_line` tests `isinstance(value, bool)` before `int`, because `True` is an `int` in Python (Review Focus 1).
- `_json_type` only has to name what `json.loads` produces: `None`, `bool`, `dict`, `list`, `str`, and `int`/`float` (NaN included) as `number`.
- `FINDING_KEYS` is one public constant beyond spec §2's list: it names the row keys once for `finding_rows`.
- `raise ... from None` keeps the reason as the whole story; the message itself carries the parser's text.

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_findings.py`
Expected: all pass (`71 passed`).

- [ ] **Step 6: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: pytest all green, ruff `All checks passed!`, xarch `OK: no violations`. Also `grep -rn xarch unlit/modules/workflow/application/logic/findings.py` prints nothing.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/findings.py tests/modules/workflow/application/logic/test_findings.py
git commit -m "workflow: read a checker's findings document into rows, a brief and a report" -m "Plan-Hash: <hash>"
```

Replace `<hash>` with the exact value of the `## plan_hash` section of your brief (never compute it). It must stay the last line of the message, so put any other trailer in the same last `-m` block, above it.

---

### Task 2: `check_gates.py`, whether the check is clean and the gate that stops otherwise

**Files:**
- Create: `unlit/modules/workflow/application/logic/check_gates.py`
- Test: `tests/modules/workflow/application/logic/test_check_gates.py`

**Interfaces:**
- Consumes (tests only): `check_report(rows, protected, where=None) -> dict[str, object]` from Task 1's `unlit.modules.workflow.application.logic.findings`. `check_gates.py` itself imports nothing from `findings.py`.
- Produces (card 06.1.5 wires them into a workflow; binding is by parameter name, `application/logic/binding.py`):
  - `check_is_clean(check: object) -> bool`: the parameter must be named `check`.
  - `no_findings_gate(result: object) -> dict[str, str] | None`: the parameter must be named `result`.

- [ ] **Step 1: Confirm where the two files go**

Run:
```bash
uv run xarch where unlit/modules/workflow/application/logic/check_gates.py
uv run xarch where tests/modules/workflow/application/logic/test_check_gates.py
```
Expected: `part: application/logic/ in module 'workflow'`, tested by the unit tier at the second path; the second prints `kind: test, unit tier`.

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/workflow/application/logic/test_check_gates.py` with exactly:

```python
from types import MappingProxyType

import pytest

from unlit.modules.workflow.application.logic.check_gates import check_is_clean, no_findings_gate
from unlit.modules.workflow.application.logic.findings import check_report

ROWS = [{"command": "uv run lint --json", "message": "unused import", "file": "a.py", "line": 3, "rule": None, "fix": None,
         "hint": None}]
CLEAN = check_report([], {"unlit.toml": "ab"}, "runs/x/check.1")
FOUND = check_report(ROWS, {"unlit.toml": "ab"}, "runs/x/check.1")
FOUND_DETAIL = "1 finding(s) from the check:\n- a.py:3: unused import\nAll of them: runs/x/check.1/findings.json"
NO_DETAIL = {"blocked": "check", "detail": "the check was not clean and reported no detail"}
NO_REPORT = {
    "blocked": "check",
    "detail": "the check step returned no report mapping, so nothing established that the checker found nothing",
}


@pytest.mark.parametrize("check, clean", [
    pytest.param({"clean": True}, True, id="clean true is clean"),
    pytest.param(CLEAN, True, id="a report with no findings is clean"),
    pytest.param(MappingProxyType({"clean": True}), True, id="any mapping with clean true is clean"),
    pytest.param({"clean": False}, False, id="clean false is not clean"),
    pytest.param(FOUND, False, id="a report with findings is not clean"),
    pytest.param({"clean": 1}, False, id="clean one is not clean"),
    pytest.param({"clean": "true"}, False, id="clean as text is not clean"),
    pytest.param({}, False, id="a mapping without clean is not clean"),
    pytest.param(None, False, id="none is not clean"),
    pytest.param([], False, id="a list is not clean"),
    pytest.param("clean", False, id="a string is not clean"),
])
def test_check_is_clean(check, clean):
    assert check_is_clean(check) is clean


@pytest.mark.parametrize("result, verdict", [
    pytest.param(CLEAN, None, id="a clean report passes"),
    pytest.param(FOUND, {"blocked": "check", "detail": FOUND_DETAIL}, id="a report with findings is blocked with its detail"),
    pytest.param({"clean": False, "detail": " lint found 2 "}, {"blocked": "check", "detail": " lint found 2 "},
                 id="the detail is passed through unchanged"),
    pytest.param({"clean": 1, "detail": "lint found 2"}, {"blocked": "check", "detail": "lint found 2"},
                 id="clean one is blocked"),
    pytest.param({"clean": False}, NO_DETAIL, id="no detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": ""}, NO_DETAIL, id="an empty detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": "  "}, NO_DETAIL, id="a blank detail is blocked with the fallback"),
    pytest.param({"clean": False, "detail": 3}, NO_DETAIL, id="a detail that is not text is blocked with the fallback"),
    pytest.param({"clean": "true"}, NO_DETAIL, id="clean as text is blocked with the fallback"),
    pytest.param({}, NO_DETAIL, id="a mapping without clean is blocked with the fallback"),
    pytest.param(None, NO_REPORT, id="none is blocked as no report"),
    pytest.param([], NO_REPORT, id="a list is blocked as no report"),
    pytest.param("clean", NO_REPORT, id="a string is blocked as no report"),
])
def test_no_findings_gate(result, verdict):
    assert no_findings_gate(result) == verdict


@pytest.mark.parametrize("value", [
    pytest.param({"clean": True}, id="clean true agrees"),
    pytest.param(CLEAN, id="a clean report agrees"),
    pytest.param(MappingProxyType({"clean": True}), id="a mapping proxy with clean true agrees"),
    pytest.param({"clean": False}, id="clean false agrees"),
    pytest.param(FOUND, id="a report with findings agrees"),
    pytest.param({"clean": 1}, id="clean one agrees"),
    pytest.param({"clean": "true"}, id="clean as text agrees"),
    pytest.param({}, id="a mapping without clean agrees"),
    pytest.param({"clean": False, "detail": " lint found 2 "}, id="a mapping with a detail agrees"),
    pytest.param({"clean": False, "detail": "  "}, id="a blank detail agrees"),
    pytest.param({"clean": False, "detail": 3}, id="a detail that is not text agrees"),
    pytest.param(None, id="none agrees"),
    pytest.param([], id="a list agrees"),
    pytest.param("clean", id="a string agrees"),
])
def test_the_gate_passes_exactly_when_the_check_is_clean(value):
    assert (no_findings_gate(value) is None) == check_is_clean(value)
```

The third table repeats every distinct input of the first two, one row each, so its body needs no loop (`docs/project/testing.md` §5.2-5.3).

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_check_gates.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.check_gates'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/check_gates.py` with exactly:

```python
"""The verdicts over a check step's report: whether it is clean, and the gate that stops on anything but clean."""

from collections.abc import Mapping


def check_is_clean(check: object) -> bool:
    """``True`` exactly when ``check`` is a mapping whose ``clean`` is ``True`` itself."""
    return isinstance(check, Mapping) and check.get("clean") is True


def no_findings_gate(result: object) -> dict[str, str] | None:
    """``None`` when the report is clean, else a verdict blocked on ``check`` carrying the report's detail."""
    if check_is_clean(result):
        return None
    if not isinstance(result, Mapping):
        return {
            "blocked": "check",
            "detail": "the check step returned no report mapping, so nothing established that the checker found nothing",
        }
    detail = result.get("detail")
    if isinstance(detail, str) and detail.strip():
        return {"blocked": "check", "detail": detail}
    return {"blocked": "check", "detail": "the check was not clean and reported no detail"}
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/workflow/application/logic/test_check_gates.py`
Expected: all pass (`38 passed`).

- [ ] **Step 6: Run the gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
git status --short
```
Expected: pytest all green, ruff `All checks passed!`, xarch `OK: no violations`; `git status --short` lists only the two new files of this task (Task 1's are committed), nothing under `tests/scenario/`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/check_gates.py tests/modules/workflow/application/logic/test_check_gates.py
git commit -m "workflow: the check-is-clean verdict and the no-findings gate" -m "Plan-Hash: <hash>"
```

Replace `<hash>` with the exact value of the `## plan_hash` section of your brief (never compute it). It must stay the last line of the message, so put any other trailer in the same last `-m` block, above it.
<!-- task-pipeline: validated -->
