# A1b planning: the reader of a proposal file: design

Card `59e54484` (milestone M10 `unlit plan` v2, story A "types"). It is the second half of the parent plan's Task 1
(A1); card A1a (`71e535c0`, commit `fc9b00a8`) made the module skeleton, `domain/proposal.py` and
`tests/modules/planning/builders.py`, which this card consumes and does not change. Parent spec:
`docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called **PV2** below. Parent plan:
`docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is in this checkout's tree;
read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those files at that branch head.

## 0. Step limit (read first)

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

## 1. Goal

A pure function turns the text of a proposal file into the A1a types, or refuses it with every problem at once, each
with the path of the field at fault. With it come the two value types the rest of the module hands out
(`ProposalProblem`, `Finding`) and the error of a malformed proposal. Requirement served: PV2 **V2** (PV2 lines 44-45):
"the proposal has the shape of section 5 and is read strictly: text that is not JSON, an unknown key, a missing key or
a wrong type is a problem, reported with the path of the field, all problems at once."

## 2. Inherited constraints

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

## 3. Behavior

### 3.1 The files and where they live

`uv run xarch where` answers (confirmed in exploration):

| File | Place | Tier and test |
|---|---|---|
| `unlit/modules/planning/domain/published.py` | `domain/` in module `planning` (values handed out as they are) | unit, reached through the reader's test |
| `unlit/modules/planning/domain/errors.py` | `domain/` in module `planning` (errors named for the module's thing) | unit, reached through the reader's test |
| `unlit/modules/planning/application/logic/read_proposal.py` | `application/logic/` (pure functions, no I/O, may import the planning domain; libraries: none beyond the standard library) | unit, `tests/modules/planning/application/logic/test_read_proposal.py` |

### 3.2 The values and the error

- `ProposalProblem(path: str, message: str)`: a frozen dataclass; equal when both fields are equal.
- `Finding(rule: str, path: str, message: str)`: a frozen dataclass; nothing in this card produces one.
- `ProposalMalformed(Exception)`: built from `problems: tuple[ProposalProblem, ...]`; keeps them in `.problems` in the
  order the reader found them, and passes them to `Exception.__init__` (the convention of
  `unlit/modules/profile/domain/errors.py:4-7`). It is only raised with at least one problem.

### 3.3 `read_proposal(text: str) -> Proposal`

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

## 4. Tests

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

## 5. Size

Estimate: reader about 110 lines, `published.py` and `errors.py` about 25, the test file about 150. About 285, at the
limit of about 300 (CLAUDE.md "Cutting cards"). No split point is left (the card): the reader, its two value files and
its test are green only together. If the count clearly passes 300, escalate with the measured numbers; do not trim
tests or docstrings to get under it.

## 6. Guards and order of work

- No port, no service, no controller change, no `bootstrap/` change.
- Run `uv run xarch check --strict` once, after `read_proposal.py` and `test_read_proposal.py` both exist (the
  plan's Task 2 Step 6 in the card's numbering), not between files: before the reader exists, `--strict` reports
  `published.py` and `errors.py` as reached by no test, which is expected mid-card and not to be fixed.
- `no-twins` / `no-duplicates`: if a guard reports `ProposalProblem` or `ProposalMalformed` as a copy of a type in
  another module (for instance `profile`'s problems), do not rename it; stop and escalate. Likewise for any guard whose
  `fix:` line asks for a change outside this card.
- Commit line: `planning: the finding type, the error and the reader of a proposal file`.

## 7. Out of scope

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
