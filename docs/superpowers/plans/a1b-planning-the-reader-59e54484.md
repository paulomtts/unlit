STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec (prepended verbatim from `docs/superpowers/specs/a1b-planning-the-reader-59e54484.md`)

## A1b planning: the reader of a proposal file: design

Card `59e54484` (milestone M10 `unlit plan` v2, story A "types"). It is the second half of the parent plan's Task 1
(A1); card A1a (`71e535c0`, commit `fc9b00a8`) made the module skeleton, `domain/proposal.py` and
`tests/modules/planning/builders.py`, which this card consumes and does not change. Parent spec:
`docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch head.

### 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute
limit, and the whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were
killed for this. Run only the test file this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_read_proposal.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22) or PP Task 1 Step 3 / Step 5 (PP lines 166, 168: `uv run pytest -q
tests/modules/planning`, "Gates") say to run more than that, this section wins.

### 1. Goal

A pure function turns the text of a proposal file into the A1a types, or refuses it with every problem at once, each
with the path of the field at fault. With it come the two value types the rest of the module hands out
(`ProposalProblem`, `Finding`) and the error of a malformed proposal. Requirement served: PV2 **V2** (PV2 lines 44-45):
"the proposal has the shape of section 5 and is read strictly: text that is not JSON, an unknown key, a missing key or
a wrong type is a problem, reported with the path of the field, all problems at once."

### 2. Inherited constraints

- PV2 section 4, lines 99-100, and PP "Global Constraints" line 37: no Pydantic in `unlit/modules/planning/`; frozen
  dataclasses; "the reader is a pure function".
- PV2 section 5, lines 104-121: one JSON file, UTF-8; the shape of the document (top keys `slug`, `spec`,
  `requirements`, `cards`; card keys `key`, `title`, `description`, `parent`, `blocked_by`; subtask keys `files`,
  `est_lines`, `kind`, `spec_refs`).
- PV2 section 5, lines 132-133: `key` is `[a-z][a-z0-9-]*`, at most 40 characters; `slug` has the same form.
- PV2 section 5, lines 134-137: `kind` is `behavior`, `docs`, `config` or `refactor` (`KINDS` of A1a); the reader
  does not decide which level carries the four subtask fields: that is rule STRUCTURE (PV2 line 158, Task 2).
- PV2 section 5, lines 141-142: a later field is added as an optional key; old files stay valid. (So the optional
  subtask keys may be absent on any card.)
- PV2 section 5, lines 145-147: a problem of the reader is a `ProposalProblem(path, message)`; paths look like
  `cards[2].files[0]`, `requirements[1]`, `slug`, and `$` for the whole document.
- PV2 section 6, lines 151-152: a rule returns a list of `Finding(rule, path, message)`; this card only defines the
  type.
- PV2 section 8, line 206: "not a proposal" is the type `ProposalMalformed` with `problems: [{"path", "message"}]`;
  this card defines the exception, the command that renders it is Task 7/8.
- PV2 section 10, lines 246-248: every file is reached by a test of its tier; `domain/` and `application/logic/` are
  unit tier.
- PP Task 1 "Interfaces (produces)", lines 133-142: the signatures of section 3 below. Where PP Task 1 lists A1a's
  files, tests, split point or commit line, this card wins.
- PP Task 1 "Guard wiring", lines 148-149: no port, no service; `published.py` and `errors.py` are reached by
  `test_read_proposal.py` through `read_proposal.py`.
- PP "Global Constraints", lines 23-39, and the card's M10 constraints: at most about 300 changed lines; `xarch where`
  before each new file; never loosen the profile, a guard, a gate or an existing test; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; table rows are `pytest.param` with an `id`; a
  table test has no `if`, `match`, `try`, `for` or `while`; temporary files only through `tmp_path`/`tempfile` (this
  card needs none); no test asserts on the wall clock.

### 3. Behavior

#### 3.1 The files and where they live

`uv run xarch where` answers (confirmed in exploration):

| File | Place | Tier and test |
|---|---|---|
| `unlit/modules/planning/domain/published.py` | `domain/` in module `planning` (values handed out as they are) | unit, reached through the reader's test |
| `unlit/modules/planning/domain/errors.py` | `domain/` in module `planning` (errors named for the module's thing) | unit, reached through the reader's test |
| `unlit/modules/planning/application/logic/read_proposal.py` | `application/logic/` (pure functions, no I/O, may import the planning domain; libraries: none beyond the standard library) | unit, `tests/modules/planning/application/logic/test_read_proposal.py` |

#### 3.2 The values and the error

- `ProposalProblem(path: str, message: str)`: a frozen dataclass; equal when both fields are equal.
- `Finding(rule: str, path: str, message: str)`: a frozen dataclass; nothing in this card produces one.
- `ProposalMalformed(Exception)`: built from `problems: tuple[ProposalProblem, ...]`; keeps them in `.problems` in the
  order the reader found them, and passes them to `Exception.__init__` (the convention of
  `unlit/modules/profile/domain/errors.py:4-7`). It is only raised with at least one problem.

#### 3.3 `read_proposal(text: str) -> Proposal`

Pure: no I/O, no clock, no global state. It either returns a `Proposal` or raises `ProposalMalformed`; it raises
nothing else for any `str` input (`json.loads` is called inside a `try` that catches `ValueError` and `RecursionError`).

**Paths.** `$` is the whole document; a top key is its name (`slug`); a card is `cards[<i>]` where `<i>` is its place
in `cards` from 0 (the same text as `CardDraft.path`); a card field is `cards[<i>].<name>`; a list entry appends
`[<j>]` (`requirements[1]`, `cards[2].files[0]`, `cards[0].blocked_by[1]`). An unknown key's path is where it sits
(`extra`, `cards[3].extra`).

**Refusals at the root** (one problem, nothing else is checked):

| Input | Problem |
|---|---|
| text `json.loads` cannot parse | `ProposalProblem("$", "not JSON: <str(error)>")`, e.g. for `{`: `not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)`; for `{"a": 1,}`: `not JSON: Illegal trailing comma before end of object: line 1 column 8 (char 7)` |
| `NaN`, `Infinity` or `-Infinity` anywhere in the text (Python accepts them; RFC 8259 JSON does not) | `ProposalProblem("$", "not JSON: <token> is not a JSON value")`, e.g. `not JSON: NaN is not a JSON value` |
| text so deeply nested that `json.loads` raises `RecursionError` (e.g. `"[" * 100000`); a number with more than 4300 digits raises `ValueError`, which the first row already covers | `ProposalProblem("$", "not JSON: nested too deeply")` for the `RecursionError`; the `ValueError` message as in the first row |
| a document that is not a JSON object (`[]`, `3`, `null`, `"x"`, `true`) | `ProposalProblem("$", "must be an object")` |

**The document object.** Every problem below is collected; the reader raises once, at the end, with all of them.

| Condition | Path | Message |
|---|---|---|
| a key other than `slug`, `spec`, `requirements`, `cards` | the key | `unknown key` |
| one of those four keys absent | the key | `missing` |
| `slug` or `spec` not a string | the key | `must be a string` |
| `slug` a string not matching `[a-z][a-z0-9-]{0,39}` in full | `slug` | `must match [a-z][a-z0-9-]{0,39}` |
| `requirements` or `cards` not a list | the key | `must be a list` |
| an entry of `requirements` not a string | `requirements[<j>]` | `must be a string` |
| an entry of `cards` not an object | `cards[<i>]` | `must be an object` |

**A card object.** Required keys: `key`, `title`, `description`, `parent`, `blocked_by`. Optional keys: `files`,
`est_lines`, `kind`, `spec_refs`. An optional key that is absent takes the `CardDraft` default (`()`, `None`, `None`,
`()`); an optional key that is present must have its type (an explicit `null` for `est_lines` or `kind` is a wrong
type, not an absence).

| Condition | Path | Message |
|---|---|---|
| a key not in the nine above | `cards[<i>].<key>` | `unknown key` |
| a required key absent | `cards[<i>].<key>` | `missing` |
| `key`, `title`, `description` or `kind` not a string | `cards[<i>].<key>` | `must be a string` |
| `key` a string not matching `[a-z][a-z0-9-]{0,39}` in full | `cards[<i>].key` | `must match [a-z][a-z0-9-]{0,39}` |
| `title` a string that is empty or only whitespace (`str.strip() == ""`) | `cards[<i>].title` | `must not be blank` |
| `parent` neither a string nor `null` | `cards[<i>].parent` | `must be a string or null` |
| `blocked_by`, `files` or `spec_refs` not a list | `cards[<i>].<key>` | `must be a list` |
| an entry of one of those lists not a string | `cards[<i>].<key>[<j>]` | `must be a string` |
| `est_lines` not an integer; `true`/`false` are not integers, nor is `1.0` | `cards[<i>].est_lines` | `must be an integer` |
| `est_lines` an integer below 0 (0 is allowed) | `cards[<i>].est_lines` | `must not be negative` |
| `kind` a string not in `KINDS` | `cards[<i>].kind` | `must be one of behavior, docs, config, refactor` (`", ".join(KINDS)`) |

A field with a type problem gets no further problem (a `title` of `3` is `must be a string`, not also blank; an
`est_lines` of `true` is `must be an integer` only). A `cards` that is not a list gets no card problems.

**What the reader does not judge.** It does not check that keys are unique, that `parent` or a `blocked_by` entry
names a card, that only subtasks carry the four subtask fields, the levels, a blank `description` or `spec`, the form
of a `parent` or `blocked_by` entry, or any limit: those are the rules (Tasks 2 to 5). It does not read files.

**Success.** With no problem it returns `Proposal(slug, spec, requirements, cards)` where every JSON list became a
`tuple` (`requirements`, and per card `blocked_by`, `files`, `spec_refs`), each `CardDraft.index` is the card's place
in `cards`, `parent` is `None` for JSON `null`, and strings are kept exactly as written (no stripping, Unicode kept).
For every `p` the A1a builders can make, `read_proposal(text(p)) == p`.

**Problem order.** The order is deterministic for a given text; no test and no caller relies on a particular order.

### 4. Tests

All in `tests/modules/planning/application/logic/test_read_proposal.py`, **unit tier**: `read_proposal` is a pure
function in `application/logic/`, so `xarch where` places its test there and that one file also reaches
`published.py` and `errors.py` (PP lines 148-149). No fake, no mock, no file system: the tests pass text in. Test code
imports only `tests.modules.planning.builders` (`milestone`, `story`, `subtask`, `proposal`, `text`), `json`,
`pytest` and `unlit.modules.planning.*`. A refusal is asserted with `pytest.raises(ProposalMalformed)` and the
`.problems` of the raised error; `with` is not one of the banned constructs of a table test.

| Test | Shape | Proves |
|---|---|---|
| `test_a_whole_file_reads_into_the_types` | one case: a proposal with `requirements=("V1", "V2")`, a milestone, two stories (`b` blocked by `a`), subtasks with two files, `spec_refs`, `est_lines=0`, a `kind` other than `behavior`, a key of exactly 40 characters and a non-ASCII title | `read_proposal(text(p)) == p`: tuples, indexes, `None` parent, defaults of omitted keys, the 40-character upper bound, `est_lines` 0 allowed |
| `test_text_that_is_not_json_is_one_problem_at_the_root` | table: `""`, `"{"`, a trailing comma, `NaN` as a value, `"[" * 100000` | `.problems == (ProposalProblem("$", "not JSON: …"),)` with the exact message of section 3.3 per row |
| `test_a_document_that_is_no_object_is_refused` | table: `[]`, `3`, `null`, `"x"` | `.problems == (ProposalProblem("$", "must be an object"),)` |
| `test_every_problem_is_reported_with_its_path` | one case, from `text()` of a valid four-card proposal loaded with `json.loads`, changed, dumped: an unknown top key `extra`, `cards[1].kind` `"chore"`, `cards[2].est_lines` `true`, `cards[0].title` removed | one raise; `len(.problems) == 4`; the set of problems is exactly `extra: unknown key`, `cards[1].kind: must be one of behavior, docs, config, refactor`, `cards[2].est_lines: must be an integer`, `cards[0].title: missing` |
| `test_a_key_or_slug_of_the_wrong_form_is_reported` | table: slug `"Rules"`, card key `"1a"`, card key of 41 characters (`"a" * 41`) | `.problems == (ProposalProblem(<path>, "must match [a-z][a-z0-9-]{0,39}"),)` with path `slug` or `cards[<i>].key` |
| `test_a_field_of_the_wrong_type_is_reported` | table, one change per row to a valid document: `slug` `3`; `requirements` `"V1"`; `requirements[1]` `2`; `cards` `{}`; `cards[1]` `"x"`; `cards[0].parent` `3`; `cards[1].blocked_by[0]` `1`; `cards[2].files` `"a.py"`; `cards[2].est_lines` `1.5`; `cards[2].est_lines` `-1`; `cards[2].kind` `null`; `cards[1].title` `"  "`; `cards[1].extra` present | exactly one problem with the path and message of section 3.3 per row |
| `test_the_subtask_fields_are_optional` | one case: a hand-written JSON document whose cards carry only the five required keys | the read cards have `files == ()`, `est_lines is None`, `kind is None`, `spec_refs == ()` |

The first six names are the card's; `test_a_field_of_the_wrong_type_is_reported` is this spec's addition: V2 names
"a wrong type" and the card's list has only two wrong-type cases (`bool` as `int`, a bad `kind`). It is one table and
is the first thing cut **only** if the measured count clearly passes 300 lines, by escalation, not by the implementer.

### 5. Size

Estimate: reader about 110 lines, `published.py` and `errors.py` about 25, the test file about 150. About 285, at the
limit of about 300 (CLAUDE.md "Cutting cards"). No split point is left (the card): the reader, its two value files and
its test are green only together. If the count clearly passes 300, escalate with the measured numbers; do not trim
tests or docstrings to get under it.

### 6. Guards and order of work

- No port, no service, no controller change, no `bootstrap/` change.
- Run `uv run xarch check --strict` once, after `read_proposal.py` and `test_read_proposal.py` both exist (the
  plan's Task 2 Step 6 in the card's numbering), not between files: before the reader exists, `--strict` reports
  `published.py` and `errors.py` as reached by no test, which is expected mid-card and not to be fixed.
- `no-twins` / `no-duplicates`: if a guard reports `ProposalProblem` or `ProposalMalformed` as a copy of a type in
  another module (for instance `profile`'s problems), do not rename it; stop and escalate. Likewise for any guard whose
  `fix:` line asks for a change outside this card.
- Commit line: `planning: the finding type, the error and the reader of a proposal file`.

### 7. Out of scope

- Any rule (`STRUCTURE`, `FILES`, `SIZE`, `OVERLAP`, `DOCS-AFTER-CODE`, `COVERAGE`), `judge_proposal`, the metrics
  (PP Tasks 2 to 6).
- `domain/limits.py` (PP Task 3); the reader names no limit: the 40 of the key form is the key's shape (PV2 line 132),
  not a size limit.
- Ports (`ProposalFiles`, `PlanBoard`), adapters, services, the controller, the contract, `ProposalUnreadable`, the
  CLI (PP Tasks 7 onward).
- Changing `domain/proposal.py` or `tests/modules/planning/builders.py` (A1a).
- Duplicate keys inside one JSON object (`{"slug": "a", "slug": "b"}`): `json.loads` keeps the last; this card does
  not detect it (V2 does not name it). Noted for review, not built.
- `docs/project/engine-test-map/` rows (PP Task 13).

---

# A1b planning: the reader of a proposal file Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A pure function `read_proposal(text) -> Proposal` that turns a proposal file's text into A1a's types or
raises `ProposalMalformed` with every problem at once, each with the path of its field; plus the value types
`ProposalProblem` and `Finding`.

**Architecture:** Two small domain files in `unlit/modules/planning/domain/` (`published.py`: two frozen dataclasses;
`errors.py`: one exception) and one pure function in `unlit/modules/planning/application/logic/read_proposal.py`. The
reader parses with `json.loads` (refusing `NaN`/`Infinity` through `parse_constant`), then collects problems with a
table of per-field check functions (`(value, path) -> list[ProposalProblem]`), and only when no problem was found
builds the `Proposal` from the already-checked document. One unit-tier test file passes text in; no fake, no mock, no
file system.

**Tech Stack:** Python 3.13, `json`, `re`, frozen `dataclasses`, pytest, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/a1b-planning-the-reader-59e54484.md` (prepended above; card `59e54484`; parent spec
and plan on branch `docs/unlit-plan-v2-spec`, read with `git show docs/unlit-plan-v2-spec:<path>`).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, never run a whole folder (`tests/`, `tests/modules/`,
  `tests/modules/planning/`). Run only
  `uv run pytest -q tests/modules/planning/application/logic/test_read_proposal.py`, `uv run ruff check` and
  `uv run xarch check --strict`. This wins over any "run the gates" line elsewhere, PP's included.
- At most about 300 changed lines (measured on a dry run while planning: 284). If the count clearly passes 300, stop
  and escalate with the measured numbers; do not trim tests or docstrings.
- Run `uv run xarch where <path>` before creating each new file (answers are copied in Task 1).
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` stay). Docstrings state the contract only.
- No Pydantic in `unlit/modules/planning/`; the values are frozen dataclasses. The reader imports only the standard
  library and `unlit.modules.planning.domain.*` (`application/logic/` may use no third-party library).
- The reader is pure: no I/O, no clock, no global state; it raises only `ProposalMalformed`, for any `str`.
- A table test's rows are `pytest.param` with an `id`; a table test body has no `if`/`match`/`try`/`for`/`while`
  (`with pytest.raises(...)` is allowed). Ruff's `PT` rules want the parametrize names as one comma-separated string
  and the rows as a list.
- Test code imports only `tests.modules.planning.builders`, `json`, `pytest` and `unlit.modules.planning.*`. No fakes. No temporary files (this card writes none). No test asserts on the wall clock.
- Do not change `unlit/modules/planning/domain/proposal.py` or `tests/modules/planning/builders.py` (A1a's), nor
  anything outside the four files of this card. Never edit `tests/recordings/` or
  `/home/mtts/Code/agent-manager-pin`.
- The reader names no limit: no `domain/limits.py`, no `300`/`10` constants. The `{0,39}` of the key form is the key's
  shape, not a limit.
- Messages are exact strings: `unknown key`, `missing`, `must be a string`, `must be a list`, `must be an object`,
  `must be a string or null`, `must be an integer`, `must not be negative`, `must not be blank`,
  `must match [a-z][a-z0-9-]{0,39}`, `must be one of behavior, docs, config, refactor`, `not JSON: <reason>`,
  `not JSON: <token> is not a JSON value`, `not JSON: nested too deeply`.
- Run `uv run xarch check --strict` only once both `read_proposal.py` and `test_read_proposal.py` exist (Step 7
  below, the spec's "Task 2 Step 6"): before that, `published.py` and `errors.py` are reached by no test, which is
  expected mid-card. If `no-twins`/`no-duplicates` names `ProposalProblem` or `ProposalMalformed` as a copy of another
  module's type, or any guard's `fix:` line asks for a change outside this card: **stop and escalate**; do not rename.
- Commit line: `planning: the finding type, the error and the reader of a proposal file`.

## Review Focus

1. **A file saved with a UTF-8 byte-order mark** (`"﻿{...}"`, as some editors write it): one problem at `$`,
   `not JSON: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)`, not a crash. Pinned by the
   row `byte-order-mark` of `test_text_that_is_not_json_is_one_problem_at_the_root` (Task 1, Step 2).
2. **A key or slug with a trailing newline** (`"a\n"`): refused, because the form is checked with `re.fullmatch`
   (a `re.match` with `$` would accept it). Pinned by the row `key-with-a-trailing-newline` of
   `test_a_key_or_slug_of_the_wrong_form_is_reported` (Task 1, Step 2).
3. **`Infinity` / `-Infinity`**, not only `NaN`: refused as not JSON. Pinned by the row `minus-infinity` (Task 1,
   Step 2).
4. **A number with more than 4300 digits**: Python raises `ValueError` from `json.loads`; it becomes one problem at
   `$` with Python's message, not an escaped exception. Pinned by the row `too-many-digits` (Task 1, Step 2).
5. **An empty `cards` list** (and empty `spec`): read into a `Proposal` with no cards, since the reader judges no
   rule. Pinned by the last assertion of `test_a_whole_file_reads_into_the_types` (Task 1, Step 2).

Noted, not built (spec section 7): duplicate keys inside one JSON object; `json.loads` keeps the last.

---

### Task 1: The finding type, the error and the reader of a proposal file

**Files:**
- Create: `unlit/modules/planning/domain/published.py`
- Create: `unlit/modules/planning/domain/errors.py`
- Create: `unlit/modules/planning/application/logic/read_proposal.py`
- Test: `tests/modules/planning/application/logic/test_read_proposal.py`

The folders `unlit/modules/planning/application/logic/` and `tests/modules/planning/application/logic/` and their
`__init__.py` files already exist (A1a, commit `fc9b00a8`).

`xarch where` answers (verified while planning):
- `unlit/modules/planning/domain/published.py` and `unlit/modules/planning/domain/errors.py`: part
  `domain/ in module 'planning'`; may import its own module's `domain/`, `kernel/`, `kernel/logic/`; never uses the
  clock or I/O. `where` names `tests/modules/planning/domain/test_published.py` / `test_errors.py` as their test;
  per the spec (PP lines 148-149) they get no test file of their own and are reached by `test_read_proposal.py`,
  which imports `ProposalProblem` and `ProposalMalformed` directly. A dry run of this plan gave
  `xarch check --strict`: `OK: no violations`.
- `unlit/modules/planning/application/logic/read_proposal.py`: part `application/logic/ in module 'planning'`; may
  import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; libraries: none; tested by
  the unit tier `tests/modules/planning/application/logic/test_read_proposal.py`.
- `tests/modules/planning/application/logic/test_read_proposal.py`: test, unit tier; test code from
  `tests/modules/planning/` only; may not import fakes.

**Interfaces:**
- Consumes (A1a, unchanged):
  - `unlit.modules.planning.domain.proposal.KINDS == ("behavior", "docs", "config", "refactor")`
  - `unlit.modules.planning.domain.proposal.CardDraft(index: int, key: str, title: str, description: str,
    parent: str | None, blocked_by: tuple[str, ...], files: tuple[str, ...] = (), est_lines: int | None = None,
    kind: str | None = None, spec_refs: tuple[str, ...] = ())`, frozen, property `path -> "cards[<index>]"`.
  - `unlit.modules.planning.domain.proposal.Proposal(slug: str, spec: str, requirements: tuple[str, ...],
    cards: tuple[CardDraft, ...])`, frozen.
  - `tests.modules.planning.builders`: `milestone(key="m")`, `story(key, blocked_by=(), parent="m")`,
    `subtask(key, parent, blocked_by=(), **changes)` (defaults `files=(f"unlit/{key}.py",)`, `est_lines=100`,
    `kind="behavior"`, `spec_refs=()`), `proposal(*cards, requirements=(), slug="x", spec="docs/spec.md")` (sets each
    `index` by position), `text(proposal) -> str` (JSON; omits subtask fields equal to their defaults; never writes
    `index`).
- Produces (later cards A2-A6 and B rely on these exact names):
  - `unlit.modules.planning.domain.published.ProposalProblem(path: str, message: str)`, frozen dataclass.
  - `unlit.modules.planning.domain.published.Finding(rule: str, path: str, message: str)`, frozen dataclass.
  - `unlit.modules.planning.domain.errors.ProposalMalformed(Exception)`, `__init__(self, problems:
    tuple[ProposalProblem, ...])`, attribute `.problems`.
  - `unlit.modules.planning.application.logic.read_proposal.read_proposal(text: str) -> Proposal`.

- [ ] **Step 1: Confirm where the files go**

Run:
```bash
uv run xarch where unlit/modules/planning/domain/published.py
uv run xarch where unlit/modules/planning/domain/errors.py
uv run xarch where unlit/modules/planning/application/logic/read_proposal.py
uv run xarch where tests/modules/planning/application/logic/test_read_proposal.py
```
Expected: the answers copied above. If any part or tier differs, stop and escalate.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/planning/application/logic/test_read_proposal.py` with exactly:

```python
import json

import pytest

from tests.modules.planning.builders import milestone, proposal, story, subtask, text
from unlit.modules.planning.application.logic.read_proposal import read_proposal
from unlit.modules.planning.domain.errors import ProposalMalformed
from unlit.modules.planning.domain.published import ProposalProblem

_VALID = proposal(milestone(), story("b", blocked_by=("a",)), subtask("t", "a"), story("a"), requirements=("V1", "V2"))


def _with(keys: tuple[str | int, ...], value: object) -> str:
    document = json.loads(text(_VALID))
    holder = document
    for key in keys[:-1]:
        holder = holder[key]
    holder[keys[-1]] = value
    return json.dumps(document)


def test_a_whole_file_reads_into_the_types():
    long_key = "k" + "-" * 38 + "9"
    given = proposal(
        milestone("m"), story("a"), story("b", blocked_by=("a",)),
        subtask(long_key, "a", files=("unlit/one.py", "tests/test_one.py"), spec_refs=("3.1", "V2"), est_lines=0,
                kind="docs", title="Café ✓ — leia-me"),
        subtask("t", "b"),
        requirements=("V1", "V2"), slug="m10-plan",
    )

    assert len(long_key) == 40
    assert read_proposal(text(given)) == given
    assert read_proposal('{"slug": "x", "spec": "", "requirements": [], "cards": []}') == proposal(spec="")


@pytest.mark.parametrize("given, message", [
    pytest.param("", "not JSON: Expecting value: line 1 column 1 (char 0)", id="empty"),
    pytest.param("{", "not JSON: Expecting property name enclosed in double quotes: line 1 column 2 (char 1)",
                 id="cut-short"),
    pytest.param('{"a": 1,}', "not JSON: Illegal trailing comma before end of object: line 1 column 8 (char 7)",
                 id="trailing-comma"),
    pytest.param('{"slug": NaN}', "not JSON: NaN is not a JSON value", id="nan"),
    pytest.param('{"slug": [-Infinity]}', "not JSON: -Infinity is not a JSON value", id="minus-infinity"),
    pytest.param("[" * 100000, "not JSON: nested too deeply", id="nested-too-deeply"),
    pytest.param("﻿{}", "not JSON: Unexpected UTF-8 BOM (decode using utf-8-sig): line 1 column 1 (char 0)",
                 id="byte-order-mark"),
    pytest.param("1" * 4301, "not JSON: Exceeds the limit (4300 digits) for integer string conversion: value has 4301 "
                 "digits; use sys.set_int_max_str_digits() to increase the limit", id="too-many-digits"),
])
def test_text_that_is_not_json_is_one_problem_at_the_root(given, message):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(given)

    assert raised.value.problems == (ProposalProblem("$", message),)


@pytest.mark.parametrize("given", [
    pytest.param("[]", id="list"),
    pytest.param("3", id="number"),
    pytest.param("null", id="null"),
    pytest.param('"x"', id="string"),
])
def test_a_document_that_is_no_object_is_refused(given):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(given)

    assert raised.value.problems == (ProposalProblem("$", "must be an object"),)


def test_every_problem_is_reported_with_its_path():
    document = json.loads(text(_VALID))
    document["extra"] = 1
    document["cards"][1]["kind"] = "chore"
    document["cards"][2]["est_lines"] = True
    del document["cards"][0]["title"]

    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(json.dumps(document))

    assert len(raised.value.problems) == 4
    assert set(raised.value.problems) == {
        ProposalProblem("extra", "unknown key"),
        ProposalProblem("cards[1].kind", "must be one of behavior, docs, config, refactor"),
        ProposalProblem("cards[2].est_lines", "must be an integer"),
        ProposalProblem("cards[0].title", "missing"),
    }


@pytest.mark.parametrize("keys, value, path", [
    pytest.param(("slug",), "Rules", "slug", id="slug-with-a-capital"),
    pytest.param(("cards", 1, "key"), "1a", "cards[1].key", id="key-starting-with-a-digit"),
    pytest.param(("cards", 2, "key"), "a" * 41, "cards[2].key", id="key-of-41-characters"),
    pytest.param(("cards", 3, "key"), "a\n", "cards[3].key", id="key-with-a-trailing-newline"),
])
def test_a_key_or_slug_of_the_wrong_form_is_reported(keys, value, path):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(_with(keys, value))

    assert raised.value.problems == (ProposalProblem(path, "must match [a-z][a-z0-9-]{0,39}"),)


@pytest.mark.parametrize("keys, value, path, message", [
    pytest.param(("slug",), 3, "slug", "must be a string", id="slug-a-number"),
    pytest.param(("requirements",), "V1", "requirements", "must be a list", id="requirements-a-string"),
    pytest.param(("requirements", 1), 2, "requirements[1]", "must be a string", id="requirement-a-number"),
    pytest.param(("cards",), {}, "cards", "must be a list", id="cards-an-object"),
    pytest.param(("cards", 1), "x", "cards[1]", "must be an object", id="card-a-string"),
    pytest.param(("cards", 0, "parent"), 3, "cards[0].parent", "must be a string or null", id="parent-a-number"),
    pytest.param(("cards", 1, "blocked_by", 0), 1, "cards[1].blocked_by[0]", "must be a string",
                 id="blocker-a-number"),
    pytest.param(("cards", 2, "files"), "a.py", "cards[2].files", "must be a list", id="files-a-string"),
    pytest.param(("cards", 2, "est_lines"), 1.5, "cards[2].est_lines", "must be an integer", id="est-lines-a-float"),
    pytest.param(("cards", 2, "est_lines"), -1, "cards[2].est_lines", "must not be negative",
                 id="est-lines-negative"),
    pytest.param(("cards", 2, "kind"), None, "cards[2].kind", "must be a string", id="kind-null"),
    pytest.param(("cards", 1, "title"), "  ", "cards[1].title", "must not be blank", id="title-blank"),
    pytest.param(("cards", 1, "extra"), "x", "cards[1].extra", "unknown key", id="card-unknown-key"),
])
def test_a_field_of_the_wrong_type_is_reported(keys, value, path, message):
    with pytest.raises(ProposalMalformed) as raised:
        read_proposal(_with(keys, value))

    assert raised.value.problems == (ProposalProblem(path, message),)


def test_the_subtask_fields_are_optional():
    given = json.dumps({"slug": "x", "spec": "docs/spec.md", "requirements": [], "cards": [
        {"key": "m", "title": "M", "description": "", "parent": None, "blocked_by": []},
        {"key": "s", "title": "S", "description": "", "parent": "m", "blocked_by": []},
        {"key": "t", "title": "T", "description": "", "parent": "s", "blocked_by": ["s"]},
    ]})

    read = read_proposal(given)

    assert {(each.files, each.est_lines, each.kind, each.spec_refs) for each in read.cards} == {((), None, None, ())}
    assert read.cards[2].blocked_by == ("s",)
```

Notes for the implementer:
- `_VALID` has four cards: `cards[0]` the milestone `m`, `cards[1]` story `b` blocked by `a` (so
  `cards[1].blocked_by[0]` exists), `cards[2]` subtask `t` (carries `files`, `est_lines`, `kind`), `cards[3]` story
  `a`. The reader does not judge that `b`'s blocker comes later or that a story carries `kind`: that is the rules'.
- `_with` walks the decoded document down `keys` and sets the last one. Its loop sits in a helper, not in a table
  test's body, so the table tests stay free of loops and branches.
- `long_key` is `k`, 38 hyphens, `9`: exactly 40 characters, the upper bound of the form.
- `proposal(spec="")` is `Proposal("x", "", (), ())`, the expected read of the empty-cards document.

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_read_proposal.py`
Expected: FAIL at collection with
`ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.read_proposal'`.

- [ ] **Step 4: Create the value types**

Create `unlit/modules/planning/domain/published.py` with exactly:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class ProposalProblem:
    """One reason a proposal file's text is not a proposal: `path` names the field at fault (`$` for the whole
    document, `slug`, `requirements[1]`, `cards[2].files[0]`), `message` says what is wrong with it."""

    path: str
    message: str


@dataclass(frozen=True)
class Finding:
    """One breach of a rule by a read proposal: the rule's name, the path of the field at fault and a message."""

    rule: str
    path: str
    message: str
```

- [ ] **Step 5: Create the error**

Create `unlit/modules/planning/domain/errors.py` with exactly:

```python
from unlit.modules.planning.domain.published import ProposalProblem


class ProposalMalformed(Exception):
    """A proposal file's text is not a proposal; `problems` holds at least one problem, in the order they were found."""

    def __init__(self, problems: tuple[ProposalProblem, ...]) -> None:
        super().__init__(problems)
        self.problems = problems
```

(Same shape as `ProfileInvalid` in `unlit/modules/profile/domain/errors.py:4-7`.)

- [ ] **Step 6: Write the reader**

Create `unlit/modules/planning/application/logic/read_proposal.py` with exactly:

```python
import json
import re
from collections.abc import Callable

from unlit.modules.planning.domain.errors import ProposalMalformed
from unlit.modules.planning.domain.proposal import KINDS, CardDraft, Proposal
from unlit.modules.planning.domain.published import ProposalProblem

_FORM = re.compile(r"[a-z][a-z0-9-]{0,39}")

type _Check = Callable[[object, str], list[ProposalProblem]]


def read_proposal(text: str) -> Proposal:
    """The proposal that `text`, the content of a proposal file, holds.

    Raises `ProposalMalformed` with every problem found, each with the path of its field, when the text is not JSON,
    not an object, or has an unknown key, a missing key, a value of the wrong type or of the wrong form. It raises
    nothing else for any text. Lists become tuples, a card's `index` is its place in `cards`, an absent subtask field
    takes the `CardDraft` default, and strings are kept as written.
    """
    document = _parse(text)
    problems = _object_problems(document, "", _TOP, {})
    if problems:
        raise ProposalMalformed(tuple(problems))
    return Proposal(slug=document["slug"], spec=document["spec"], requirements=tuple(document["requirements"]),
                    cards=tuple(_draft(index, card) for index, card in enumerate(document["cards"])))


def _parse(text: str) -> dict:
    try:
        document = json.loads(text, parse_constant=_refuse_constant)
    except RecursionError:
        raise ProposalMalformed((ProposalProblem("$", "not JSON: nested too deeply"),)) from None
    except ValueError as error:
        raise ProposalMalformed((ProposalProblem("$", f"not JSON: {error}"),)) from None
    if not isinstance(document, dict):
        raise ProposalMalformed((ProposalProblem("$", "must be an object"),))
    return document


def _refuse_constant(token: str) -> object:
    raise ValueError(f"{token} is not a JSON value")


def _draft(index: int, card: dict) -> CardDraft:
    return CardDraft(index=index, key=card["key"], title=card["title"], description=card["description"],
                     parent=card["parent"], blocked_by=tuple(card["blocked_by"]), files=tuple(card.get("files", ())),
                     est_lines=card.get("est_lines"), kind=card.get("kind"), spec_refs=tuple(card.get("spec_refs", ())))


def _object_problems(source: dict, prefix: str, required: dict[str, _Check],
                     optional: dict[str, _Check]) -> list[ProposalProblem]:
    found = [ProposalProblem(_at(prefix, key), "unknown key") for key in source if key not in required | optional]
    found += [ProposalProblem(_at(prefix, key), "missing") for key in required if key not in source]
    for name, check in (required | optional).items():
        if name in source:
            found += check(source[name], _at(prefix, name))
    return found


def _at(prefix: str, name: str) -> str:
    return f"{prefix}.{name}" if prefix else name


def _a_string(value: object, path: str) -> list[ProposalProblem]:
    return [] if isinstance(value, str) else [ProposalProblem(path, "must be a string")]


def _a_key(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if _FORM.fullmatch(value) else [ProposalProblem(path, "must match [a-z][a-z0-9-]{0,39}")]


def _a_title(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if value.strip() else [ProposalProblem(path, "must not be blank")]


def _a_parent(value: object, path: str) -> list[ProposalProblem]:
    return [] if value is None or isinstance(value, str) else [ProposalProblem(path, "must be a string or null")]


def _a_kind(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, str):
        return _a_string(value, path)
    return [] if value in KINDS else [ProposalProblem(path, f"must be one of {', '.join(KINDS)}")]


def _a_count(value: object, path: str) -> list[ProposalProblem]:
    if isinstance(value, bool) or not isinstance(value, int):
        return [ProposalProblem(path, "must be an integer")]
    return [] if value >= 0 else [ProposalProblem(path, "must not be negative")]


def _strings(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, list):
        return [ProposalProblem(path, "must be a list")]
    return [ProposalProblem(f"{path}[{place}]", "must be a string")
            for place, each in enumerate(value) if not isinstance(each, str)]


def _cards(value: object, path: str) -> list[ProposalProblem]:
    if not isinstance(value, list):
        return [ProposalProblem(path, "must be a list")]
    found: list[ProposalProblem] = []
    for index, card in enumerate(value):
        where = f"{path}[{index}]"
        found += (_object_problems(card, where, _CARD, _SUBTASK) if isinstance(card, dict)
                  else [ProposalProblem(where, "must be an object")])
    return found


_TOP: dict[str, _Check] = {"slug": _a_key, "spec": _a_string, "requirements": _strings, "cards": _cards}
_CARD: dict[str, _Check] = {"key": _a_key, "title": _a_title, "description": _a_string, "parent": _a_parent,
                            "blocked_by": _strings}
_SUBTASK: dict[str, _Check] = {"files": _strings, "est_lines": _a_count, "kind": _a_kind, "spec_refs": _strings}
```

How it meets the spec (for the implementer and the reviewer):
- `json.loads` calls `parse_constant` for `NaN`, `Infinity` and `-Infinity`; the `ValueError` it raises takes the same
  `except ValueError` path as a `JSONDecodeError` (a `ValueError` subclass) and the over-4300-digit `ValueError`.
  `RecursionError` is a `RuntimeError`, caught on its own. `from None` keeps the cause off the traceback.
- Every check returns only problems; a field with a type problem returns that one problem and stops (no "blank" after
  "must be a string"); a `cards` that is not a list returns one problem and checks no card.
- `bool` is a subclass of `int`, so `_a_count` refuses it first; `1.5` is no `int`.
- The `Proposal` is built only when no problem was found, so `_draft` reads an already-checked card; `card.get` gives
  the `CardDraft` defaults for absent optional keys.
- `_TOP`, `_CARD` and `_SUBTASK` sit at the end of the module because they name the functions above them; `_cards`
  reads `_CARD` and `_SUBTASK` only when called.

- [ ] **Step 7: Run the test, ruff and xarch**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_read_proposal.py`
Expected: `32 passed` (1 + 8 + 4 + 1 + 4 + 13 + 1).

Run: `uv run ruff check`
Expected: `All checks passed!` If only import order is reported, run `uv run ruff check --fix` and re-run.

Run: `uv run xarch check --strict`
Expected: `OK: no violations` (this is the first xarch run of the card; both the reader and its test now exist). A
`no-twins` or `no-duplicates` finding on `ProposalProblem` or `ProposalMalformed`, or a `fix:` line that asks for a
change outside these four files: stop and escalate, do not rename.

- [ ] **Step 8: Measure the size**

Run: `git add -N unlit/modules/planning tests/modules/planning && git diff --stat`
Expected: about 284 changed lines (dry run while planning: `read_proposal.py` 119, `published.py` 19, `errors.py` 9,
`test_read_proposal.py` 137). If clearly over 300, stop and escalate with the numbers.

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/planning/domain/published.py unlit/modules/planning/domain/errors.py \
  unlit/modules/planning/application/logic/read_proposal.py \
  tests/modules/planning/application/logic/test_read_proposal.py
git commit -m "planning: the finding type, the error and the reader of a proposal file" -m "Plan-Hash: <the hash your brief gives>"
```

Do not run `uv run pytest -q -n 4` or any whole folder: the run's verify step runs the full gate.

---

## Self-review against the spec

- §0 step limit: first line of this plan, Global Constraints, Steps 3, 7 and 9.
- §1 goal: Steps 4-6. §2 constraints: Global Constraints (no Pydantic, frozen dataclasses, pure reader, comments,
  tables, no limit constants, A1a files unchanged, escalation rules).
- §3.1 files and places: Step 1 with the copied `xarch where` answers; no test file for `published.py`/`errors.py`,
  reached through the reader's test as PP lines 148-149 say.
- §3.2 values and error: Steps 4-5; `.problems` and `Exception.__init__(problems)` as `ProfileInvalid`; raised only
  with at least one problem (`if problems:` and the three one-problem raises in `_parse`).
- §3.3 paths: `_at` and the `[<j>]`/`[<i>]` suffixes; root refusals: `_parse` (four rows of the spec, each pinned by
  a row of the not-JSON or not-an-object table); document and card tables: `_TOP`, `_CARD`, `_SUBTASK` and the check
  functions, each condition pinned by a row of the form or wrong-type table or by the all-problems test; "a field with
  a type problem gets no further problem": the early returns, pinned by `kind-null` and the `est_lines` `true` case;
  optional keys and explicit `null`: `test_the_subtask_fields_are_optional` and `kind-null`; success (tuples,
  indexes, `None` parent, Unicode kept, 40-character key, `est_lines` 0): `test_a_whole_file_reads_into_the_types`.
- §3.3 "raises nothing else": `json.loads` inside `try` for `ValueError` and `RecursionError`; every check guards its
  type before using the value.
- §4 tests: all seven names, with the spec's rows; added rows `minus-infinity`, `byte-order-mark`, `too-many-digits`,
  `key-with-a-trailing-newline` and the empty-cards assertion (Review Focus). Imports limited to the list in §4.
- §5 size: Step 8 (284 measured on a dry run). §6 guards and order: xarch run only at Step 7; commit line at Step 9.
- §7 out of scope: no rule, no `limits.py`, no port or service, no change to A1a's files, duplicate JSON keys noted in
  Review Focus.
<!-- task-pipeline: validated -->
