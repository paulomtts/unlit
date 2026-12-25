# E1 workflow: the note declaration and the review gates — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A card may declare `Output: note <path>` in its description, and the two review gates then pass a clean branch with zero commits as a warn when the note evidence (`note_file`) shows a file that is not empty, and block it at `implement` otherwise.

**Architecture:** One new pure function `note_path(card_details) -> str | None` in `unlit/modules/workflow/application/logic/note_card.py`. `review_gate` and `review_commits_gate` in `unlit/modules/workflow/application/logic/gates.py` gain `card_details: object = None, note_file: object = None`; both route their zero-commit outcome through one new helper `_zero_commits`, which uses `note_path` and a new `_note_present`. The dirty-tree and unusable-count verdicts are judged first, unchanged.

**Tech Stack:** Python 3, `re`, `math`, pytest (unit tier), `uv`, `ruff`, `xarch`.

**Spec:** `docs/superpowers/specs/e1-workflow-the-note-c79dda5b.md` (copied in full in the section "The spec" below).

## The spec (copied verbatim from `docs/superpowers/specs/e1-workflow-the-note-c79dda5b.md`, headings one level down)

## E1: workflow: the note declaration and the review gates

Date: 2026-12-25. Card `c79dda5b`, plan task E1 (Milestone 1, Story E, the note card).

Parent design, read with git (not on `dev`):

- spec: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md`, §5 "A note card"
  (lines 89-102), open questions 4 and 5 (lines 180-181);
- plan: `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md`, "Global constraints"
  (lines 19-39) and "Task E1" (lines 237-250).

### 1. Goal

A card may declare a note as its output. The two review gates accept a branch with zero commits only when the card
declares a note and the evidence for that note (`note_file`, filled by E2) shows a file that is not empty. Every other
verdict of the two gates is unchanged.

This card is pure logic: one new function and two widened gate signatures. Nothing in this card reads a file or
passes `note_file` to the gates; until E2 lands, every real caller passes neither argument, so the engine behaves
exactly as today.

### 2. Inherited constraints

| Constraint | Source |
| --- | --- |
| The declaration is one description line, exactly `Output: note <path>`, `<path>` relative and inside the worktree. | spec §5, line 95 |
| The gates pass zero commits only when the card declares a note, the file exists and is not empty, and the tree is clean; they then warn `note card: no commit, note at <path>`. | spec §5, lines 96-98 |
| A missing or empty note blocks at `implement`. A dirty tree blocks, and a card with commits is judged as any card. | spec §5, lines 98-99 |
| The declaration is a description line, not a board tag. | spec open question 5, line 181 |
| `note_path(card_details) -> str \| None`; `None` for no line, an absolute path, a `..` segment. Gate parameters `card_details: object = None`, `note_file: object = None` (`{"path", "size"}`); the exact warn and blocked texts. | plan Task E1, lines 239-245 |
| The test rows named in §5 of this spec. | plan Task E1, lines 246-249 |
| No existing test deleted or weakened; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; `xarch where` before creating a file; about 300 lines and ten files at most. | plan "Global constraints", lines 21-30 |

### 3. Behavior

#### 3.1 `note_path(card_details) -> str | None`

New pure function in `unlit/modules/workflow/application/logic/note_card.py` (placed by `uv run xarch where`:
`application/logic`, unit tier, no I/O).

1. **The description.** The `description` key when `card_details` is a `Mapping`, else the `description` attribute
   (`getattr(..., None)`). A missing or `None` description reads as `""`; any other value reads as `str(value)`. This
   is the reading of `_text_field` in `logic/plan_check.py:51-53`; `card_details=None` therefore has no description.
2. **A declaration line.** The description is split into lines (`str.splitlines`, so `\n`, `\r\n` and `\r` all end a
   line). A line is a declaration when, with its leading and trailing whitespace stripped, it matches in full
   `Output: note <path>`: the literal `Output: note`, case-sensitive, one or more spaces, then `<path>`, a run of one
   or more characters that are not whitespace. A line where this text sits inside a sentence
   (`See Output: note a.md`), carries a word after the path, or spells it differently (`output: note a.md`,
   `Output:note a.md`) is not a declaration.
3. **The one line.** Exactly one declaration line names the note. No declaration line answers `None`. Two or more
   declaration lines answer `None` too, even when they name the same path: the spec allows one line, and an ambiguous
   card must not dodge the zero-commit block.
4. **The path is refused** (answer `None`) when it is absolute (it starts with `/`) or when any of its `/`-separated
   segments is exactly `..`. A segment that merely contains dots (`a..b.md`, `.notes/n.md`, `./n.md`) is allowed.
5. **The answer** is `<path>` exactly as written in the line, not normalized.
6. It never raises, whatever `card_details` is.

#### 3.2 The note rule in `review_gate` and `review_commits_gate`

Both gates in `logic/gates.py` gain two keyword parameters with defaults:
`card_details: object = None, note_file: object = None`. The existing positional parameters
(`review, branch, base_branch`) keep their order and meaning, so every existing caller and the by-name binding of the
declared workflows (a parameter with a default and no context value is left out) keep working.

The order of judgment is unchanged; the note rule changes only the zero-commit outcome:

1. A dirty tree (`porcelain` not empty as JS text, stripped) is today's blocked `tests` verdict, whatever the card
   declares.
2. Unusable counts are today's `warn` verdict (each gate's own text), whatever the card declares.
3. **Zero commits** (`commit_count` is 0):
   - `note_path(card_details)` is `None`: today's no-commit verdict, blocked `implement`
     (`branch <branch> has no commits on top of <base> — implementation produced nothing to ship.`).
   - `note_path(card_details)` is `<path>` and the note is **present**: `{"warn": "note card: no commit, note at <path>"}`.
   - `note_path(card_details)` is `<path>` and the note is **not present**:
     `{"blocked": "implement", "detail": "the card declares a note at <path>, but it is missing or empty"}`.
4. Commits on the branch: today's verdict. In `review_gate` fewer tagged commits than commits is still blocked
   `implement` (the trailer verdict); in `review_commits_gate` any positive count is still `None`. A declared note
   neither helps nor hurts a card with commits.

**The note is present** exactly when `note_file` is a `Mapping` whose `size` is an `int` or a `float`, not a `bool`,
finite, and greater than 0. Every other `note_file` is not present: `None`, not a mapping, no `size` key, a `size` of
`None` (E2's answer for a path that is not a file), `0`, a negative number, `nan`, `inf`, `True`, or numeric text such
as `"12"`.

`<path>` in both texts is the declared path from `note_path`, never `note_file["path"]`; the gates do not compare the
two (E2 builds `note_file` from the declared path).

Both gates share the note rule through one helper in `gates.py` so that, given the same `review`, `card_details` and
`note_file`, they agree on a dirty tree and on zero commits, as `test_review_commits_and_review_agree_...` already pins
for plain cards.

Neither gate raises for any `card_details` or `note_file`.

### 4. Out of scope

- **E2 (sibling card):** reading the note in the card's worktree through `Files`, building `note_file`, passing
  `card_details` and `note_file` into the gates from the service that assembles the `review` gate values, a link that
  leaves the worktree counting as missing, and the done comment naming the note's absolute path.
- Keeping the note on the board (spec open question 4: not now).
- A board tag instead of the description line (spec open question 5: the line).
- Any change to `unlit/modules/workflow/application/ports/files.py` (Story D and E2 own it), to the declared workflow
  definitions, or to `registry_names.py`.
- Story D and Story A, and `docs/project/engine-deviations.md` (F1 writes the docs).

### 5. Tests

All tests are **unit tier** (`tests/modules/workflow/application/logic/`): both functions are pure logic in
`application/logic`, which `xarch where` maps to the unit tier; there is no port, no wiring and no edge to fake, so a
higher tier would add nothing. Each table is one `pytest.mark.parametrize` with a `pytest.param(..., id=...)` per row,
in the style of `test_gates.py`.

#### 5.1 `tests/modules/workflow/application/logic/test_note_card.py` (new)

Table `test_note_path(card_details, path)`:

| id | card_details | answer |
| --- | --- | --- |
| `exact_line` | `{"description": "Output: note notes/e1.md"}` | `"notes/e1.md"` |
| `among_other_lines` | description `"Goal: write it down.\n  Output: note docs/n.md  \r\nMore text."` | `"docs/n.md"` |
| `inside_a_sentence_is_not` | `{"description": "See Output: note notes/e1.md for it"}` | `None` |
| `absolute_is_not` | `{"description": "Output: note /tmp/n.md"}` | `None` |
| `parent_segment_is_not` | `{"description": "Output: note notes/../../n.md"}` | `None` |
| `no_description` | `{"title": "t"}` | `None` |

Rows the planner adds to the same table, for the edges §3.1 fixes (Review Focus):

| id | card_details | answer |
| --- | --- | --- |
| `two_lines_are_not_one` | description with two declaration lines | `None` |
| `dots_inside_a_name_are_allowed` | `"Output: note a..b/.n.md"` | `"a..b/.n.md"` |
| `a_word_after_the_path_is_not` | `"Output: note n.md please"` | `None` |
| `lower_case_is_not` | `"output: note n.md"` | `None` |
| `an_attribute_description_is_read` | an object with a `description` attribute | its path |
| `none_card_details` | `None` | `None` |

#### 5.2 `tests/modules/workflow/application/logic/test_gates.py` (modified)

No existing row or test changes: every existing call passes three arguments and keeps its verdict. A new table runs
each row through **both** gates (parametrized over `review_gate` and `review_commits_gate`), calling
`gate(review, BRANCH, BASE, card_details=..., note_file=...)`, with `NOTE = {"description": "Output: note notes/e1.md"}`
and the existing helpers `NO_COMMITS`, `dirty`, `untagged`:

| id | review | card_details | note_file | `review_gate` | `review_commits_gate` |
| --- | --- | --- | --- | --- | --- |
| `note_present_no_commit_clean` | clean, 0 commits, 0 tagged | `NOTE` | `{"path": "notes/e1.md", "size": 120}` | warn `note card: no commit, note at notes/e1.md` | same |
| `note_declared_but_missing` | clean, 0/0 | `NOTE` | `{"path": "notes/e1.md", "size": None}` | blocked `implement`, `the card declares a note at notes/e1.md, but it is missing or empty` | same |
| `note_declared_but_empty` | clean, 0/0 | `NOTE` | `{"path": "notes/e1.md", "size": 0}` | same blocked | same |
| `note_dirty_tree` | porcelain `?? notes/e1.md`, 0/0 | `NOTE` | size 120 | `dirty("?? notes/e1.md")` (blocked `tests`) | same |
| `note_with_untagged_commits` | clean, 3 commits, 2 tagged | `NOTE` | size 120 | `untagged(2, 3)` (blocked `implement`) | `None` (it never reads trailers) |
| `plain_card_no_commit` | clean, 0/0 | `{"description": "no note here"}` | size 120 | `NO_COMMITS` | `NO_COMMITS` |

Rows the planner adds to the same table (Review Focus):

| id | why |
| --- | --- |
| `note_file_omitted` | a declared note with no `note_file` argument at all is blocked `implement` with the note text (the state of every caller until E2) |
| `a_true_size_is_not_a_size` | `size: True` is blocked, not a warn |
| `a_text_size_is_not_a_size` | `size: "120"` is blocked |
| `a_nan_size_is_not_a_size` | `size: math.nan` is blocked |
| `a_note_file_that_is_not_a_mapping` | `note_file=120` is blocked |
| `unusable_count_with_a_note_still_warns` | `commit_count: None` with a present note gives each gate's existing unusable-count warn |

### 6. Review focus (for the planner)

The edges §3 fixes that the card's named rows do not exercise, most likely to bite first; each has a row in §5:

1. Every caller passes no `note_file` until E2: a declared note must then block (`note_file_omitted`), never warn.
2. A `size` that only looks positive (`True`, `"120"`, `nan`) must not count as present.
3. Two declaration lines: ambiguous, so not a note card.
4. A dotted name that is not `..` (`a..b`, `.n.md`) must still be accepted.
5. Unusable counts keep their warn whatever the card declares; the note rule never masks them.

### 7. Size and gates

About 170 lines: `note_card.py` about 30, `gates.py` about 30, `test_note_card.py` about 40, `test_gates.py` about
70. Four files. In steps run only
`uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py tests/modules/workflow/application/logic/test_gates.py`,
`uv run ruff check` and `uv run xarch check --strict`; the verify step runs the full gate.

---

## Global Constraints

- The declaration is one description line, exactly `Output: note <path>`, `<path>` relative and inside the worktree.
- The gates pass zero commits only when the card declares a note, the file exists and is not empty, and the tree is clean; they then warn `note card: no commit, note at <path>`.
- A missing or empty note blocks at `implement` with detail `the card declares a note at <path>, but it is missing or empty`. A dirty tree blocks, and a card with commits is judged as any card.
- Gate parameters `card_details: object = None`, `note_file: object = None` (`{"path", "size"}`); existing positional parameters `review, branch, base_branch` keep order and meaning.
- No existing test deleted or weakened; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; `xarch where` before creating a file; about 300 lines and ten files at most.
- Tests write temporary files only through `tmp_path` / `tempfile` (this card writes none).
- In steps run only `uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py tests/modules/workflow/application/logic/test_gates.py`, `uv run ruff check` and `uv run xarch check --strict`; the verify step runs the full gate.

## Review Focus

1. Every caller passes no `note_file` until E2: a declared note must then block (`note_file_omitted`), never warn. Note: the walk already binds the context key `card_details` (the subtask's `Card`, see `unlit/modules/workflow/application/logic/subtask_context.py:29`) into every gate by name, so from this card on a real note card with zero commits is blocked with the note text instead of the old no-commit text. Both are `blocked: implement`; that is the intended pre-E2 state, and the spec's "nothing passes `card_details`" is wrong only in that detail. → Task 2, row `note_file_omitted`; Task 1, row `a_board_card_description_is_read` (the real `Card` type).
2. A `size` that only looks positive (`True`, `"120"`, `nan`, `inf`, a negative) must not count as present; a very large `int` (`10**400`, which `math.isfinite` cannot take) must count as present without raising. → Task 2, rows `a_true_size_is_not_a_size`, `a_text_size_is_not_a_size`, `a_nan_size_is_not_a_size`, `an_infinite_size_is_not_a_size`, `a_negative_size_is_not_a_size`, `a_huge_int_size_is_present`.
3. Two declaration lines: ambiguous, so not a note card. → Task 1, row `two_lines_are_not_one`.
4. A dotted name that is not `..` (`a..b`, `.n.md`, `./n.md`) must still be accepted. → Task 1, rows `dots_inside_a_name_are_allowed`, `a_dot_slash_is_allowed`.
5. Unusable counts keep their warn whatever the card declares; the note rule never masks them. → Task 2, row `unusable_count_with_a_note_still_warns`.

## File structure

| File | Change | Responsibility |
| --- | --- | --- |
| `unlit/modules/workflow/application/logic/note_card.py` | create (~35 lines) | `note_path`: read the one `Output: note <path>` line of a card's description |
| `tests/modules/workflow/application/logic/test_note_card.py` | create (~45 lines) | unit table for `note_path` |
| `unlit/modules/workflow/application/logic/gates.py` | modify (~35 lines) | `_note_present`, `_zero_commits`, the widened `review_gate` and `review_commits_gate` |
| `tests/modules/workflow/application/logic/test_gates.py` | modify (append ~60 lines) | one table run through both gates |

`uv run xarch where unlit/modules/workflow/application/logic/note_card.py` answers: `application/logic/` in module `workflow`, pure functions, may import its own module's `application/logic/` and `domain/`, tested by the unit tier at `tests/modules/workflow/application/logic/test_note_card.py`.

---

### Task 1: `note_path` reads the note declaration

**Files:**
- Create: `unlit/modules/workflow/application/logic/note_card.py`
- Test: `tests/modules/workflow/application/logic/test_note_card.py` (new)

**Interfaces:**
- Consumes: `unlit.modules.workflow.domain.board.Card` (test only: a pydantic model with `id: str`, `title: str`, `status: str`, `description: str | None = None`).
- Produces: `note_path(card_details: object) -> str | None` in `unlit.modules.workflow.application.logic.note_card`. Task 2 imports it.

- [ ] **Step 1: Confirm the placement**

Run: `uv run xarch where unlit/modules/workflow/application/logic/note_card.py`
Expected: `part: application/logic/ in module 'workflow'` and `tested by: unit tier: tests/modules/workflow/application/logic/test_note_card.py`.

- [ ] **Step 2: Write the failing test**

Create `tests/modules/workflow/application/logic/test_note_card.py`:

```python
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.note_card import note_path
from unlit.modules.workflow.domain.board import Card


@pytest.mark.parametrize("card_details, path", [
    pytest.param({"description": "Output: note notes/e1.md"}, "notes/e1.md", id="exact_line"),
    pytest.param({"description": "Goal: write it down.\n  Output: note docs/n.md  \r\nMore text."}, "docs/n.md",
                 id="among_other_lines"),
    pytest.param({"description": "See Output: note notes/e1.md for it"}, None, id="inside_a_sentence_is_not"),
    pytest.param({"description": "Output: note /tmp/n.md"}, None, id="absolute_is_not"),
    pytest.param({"description": "Output: note notes/../../n.md"}, None, id="parent_segment_is_not"),
    pytest.param({"title": "t"}, None, id="no_description"),
    pytest.param({"description": "Output: note a.md\nOutput: note a.md"}, None, id="two_lines_are_not_one"),
    pytest.param({"description": "Output: note a..b/.n.md"}, "a..b/.n.md", id="dots_inside_a_name_are_allowed"),
    pytest.param({"description": "Output: note ./n.md"}, "./n.md", id="a_dot_slash_is_allowed"),
    pytest.param({"description": "Output: note n.md please"}, None, id="a_word_after_the_path_is_not"),
    pytest.param({"description": "output: note n.md"}, None, id="lower_case_is_not"),
    pytest.param({"description": "Output:note n.md"}, None, id="no_space_after_the_colon_is_not"),
    pytest.param({"description": "Output: note   n.md"}, "n.md", id="several_spaces_before_the_path"),
    pytest.param({"description": "Output: note"}, None, id="no_path_is_not"),
    pytest.param({"description": "intro\rOutput: note n.md"}, "n.md", id="a_lone_carriage_return_ends_a_line"),
    pytest.param({"description": None}, None, id="a_none_description"),
    pytest.param(SimpleNamespace(description="Output: note n.md"), "n.md", id="an_attribute_description_is_read"),
    pytest.param(Card(id="c79dda5b", title="t", status="todo", description="Output: note notes/e1.md"), "notes/e1.md",
                 id="a_board_card_description_is_read"),
    pytest.param(None, None, id="none_card_details"),
    pytest.param("Output: note n.md", None, id="text_card_details_have_no_description"),
])
def test_note_path(card_details, path):
    assert note_path(card_details) == path
```

- [ ] **Step 3: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.workflow.application.logic.note_card'`.

- [ ] **Step 4: Write the implementation**

Create `unlit/modules/workflow/application/logic/note_card.py`:

```python
"""Whether a card declares a note as its output: one description line `Output: note <path>`."""

import re
from collections.abc import Mapping

_DECLARATION = re.compile(r"Output: note +(\S+)")


def _description(card_details: object) -> str:
    """The card's description as text: the `description` key of a mapping, else the attribute; `""` when missing or
    `None`, else `str(value)`."""
    raw = card_details.get("description") if isinstance(card_details, Mapping) else getattr(card_details, "description", None)
    return "" if raw is None else str(raw)


def note_path(card_details: object) -> str | None:
    """The note path the card declares, exactly as written, or `None`.

    The description is the `description` key when `card_details` is a mapping, else its `description` attribute; a
    missing or `None` one reads as `""`, any other as `str(value)`. A declaration is a line (`str.splitlines`) that,
    stripped, is in full the case-sensitive `Output: note`, one or more spaces, and a path of one or more characters
    that are not whitespace. Exactly one declaration line names the note: none or several answer `None`, as does a path
    that starts with `/` or has a `/`-separated segment that is exactly `..`.
    """
    found = [
        match.group(1)
        for line in _description(card_details).splitlines()
        if (match := _DECLARATION.fullmatch(line.strip())) is not None
    ]
    if len(found) != 1:
        return None
    path = found[0]
    if path.startswith("/") or ".." in path.split("/"):
        return None
    return path
```

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py`
Expected: `20 passed`.

- [ ] **Step 6: Run the lint and architecture checks**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If `ruff` reports a long line, wrap it; do not add a `# noqa`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/workflow/application/logic/note_card.py tests/modules/workflow/application/logic/test_note_card.py
git commit -m "feat(workflow): note_path reads the one Output: note line of a card"
```

---

### Task 2: the review gates pass a present note in place of commits

**Files:**
- Modify: `unlit/modules/workflow/application/logic/gates.py` (imports at lines 1-6; `_no_commits` at lines 129-135; `review_gate` at lines 138-167; `review_commits_gate` at lines 170-192)
- Test: `tests/modules/workflow/application/logic/test_gates.py` (append after the last test, `test_review_commits_and_review_agree_on_a_dirty_tree_and_on_no_commits`, at the end of the file)

**Interfaces:**
- Consumes: `note_path(card_details: object) -> str | None` from Task 1; the existing test helpers in `test_gates.py`: `BRANCH = "task-42"`, `BASE = "main"`, `NO_COMMITS`, `untagged(tagged, commits)`, `unusable(text)`, `dirty(text)`, `unusable_count(text)`.
- Produces: `review_gate(review, branch, base_branch, card_details: object = None, note_file: object = None) -> dict[str, str] | None` and `review_commits_gate(review, branch, base_branch, card_details: object = None, note_file: object = None) -> dict[str, str] | None`. E2 will pass `note_file` as `{"path": <declared path>, "size": int | None}`.

- [ ] **Step 1: Write the failing test**

Append to the end of `tests/modules/workflow/application/logic/test_gates.py` (`math` and `pytest` are already imported at the top; `review_gate` and `review_commits_gate` are already imported):

```python
NOTE = {"description": "Output: note notes/e1.md"}
NOTE_WARN = {"warn": "note card: no commit, note at notes/e1.md"}
NOTE_MISSING = {"blocked": "implement", "detail": "the card declares a note at notes/e1.md, but it is missing or empty"}
NO_COMMIT_REVIEW = {"porcelain": "", "commit_count": 0, "tagged_count": 0}
OMITTED = object()


def note_of(size: object) -> dict[str, object]:
    return {"path": "notes/e1.md", "size": size}


def both(verdict: dict[str, str] | None) -> dict[str, dict[str, str] | None]:
    return {"review_gate": verdict, "review_commits_gate": verdict}


@pytest.mark.parametrize("gate", [
    pytest.param(review_gate, id="review_gate"),
    pytest.param(review_commits_gate, id="review_commits_gate"),
])
@pytest.mark.parametrize("review, card_details, note_file, verdicts", [
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(120), both(NOTE_WARN), id="note_present_no_commit_clean"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(None), both(NOTE_MISSING), id="note_declared_but_missing"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(0), both(NOTE_MISSING), id="note_declared_but_empty"),
    pytest.param({"porcelain": "?? notes/e1.md", "commit_count": 0, "tagged_count": 0}, NOTE, note_of(120),
                 both(dirty("?? notes/e1.md")), id="note_dirty_tree"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 2}, NOTE, note_of(120),
                 {"review_gate": untagged(2, 3), "review_commits_gate": None}, id="note_with_untagged_commits"),
    pytest.param({"porcelain": "", "commit_count": 3, "tagged_count": 3}, NOTE, note_of(120), both(None),
                 id="note_with_tagged_commits_proceeds"),
    pytest.param(NO_COMMIT_REVIEW, {"description": "no note here"}, note_of(120), both(NO_COMMITS), id="plain_card_no_commit"),
    pytest.param(NO_COMMIT_REVIEW, None, note_of(120), both(NO_COMMITS), id="no_card_details_no_commit"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, OMITTED, both(NOTE_MISSING), id="note_file_omitted"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(True), both(NOTE_MISSING), id="a_true_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of("120"), both(NOTE_MISSING), id="a_text_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(math.nan), both(NOTE_MISSING), id="a_nan_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(math.inf), both(NOTE_MISSING), id="an_infinite_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(-5), both(NOTE_MISSING), id="a_negative_size_is_not_a_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, {"path": "notes/e1.md"}, both(NOTE_MISSING), id="a_note_file_with_no_size"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, 120, both(NOTE_MISSING), id="a_note_file_that_is_not_a_mapping"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(0.5), both(NOTE_WARN), id="a_fractional_size_is_present"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, note_of(10**400), both(NOTE_WARN), id="a_huge_int_size_is_present"),
    pytest.param(NO_COMMIT_REVIEW, NOTE, {"path": "elsewhere.md", "size": 120}, both(NOTE_WARN),
                 id="the_texts_name_the_declared_path"),
    pytest.param({"porcelain": "", "commit_count": None, "tagged_count": 0}, NOTE, note_of(120),
                 {"review_gate": unusable("null/0"), "review_commits_gate": unusable_count("null")},
                 id="unusable_count_with_a_note_still_warns"),
])
def test_the_note_rule_in_both_review_gates(gate, review, card_details, note_file, verdicts):
    extra = {} if note_file is OMITTED else {"note_file": note_file}

    assert gate(review, BRANCH, BASE, card_details=card_details, **extra) == verdicts[gate.__name__]
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_gates.py::test_the_note_rule_in_both_review_gates`
Expected: FAIL, every row with `TypeError: review_gate() got an unexpected keyword argument 'card_details'` (or the same for `review_commits_gate`).

- [ ] **Step 3: Import `note_path` in `gates.py`**

In `unlit/modules/workflow/application/logic/gates.py`, the imports become:

```python
import json
import math
import re
from collections.abc import Iterable, Mapping

from unlit.modules.workflow.application.logic.note_card import note_path
```

- [ ] **Step 4: Add `_note_present` and `_zero_commits` after `_no_commits`**

Directly after the existing `_no_commits` function (which stays unchanged), insert:

```python
def _note_present(note_file: object) -> bool:
    """``True`` exactly when ``note_file`` is a mapping whose ``size`` is an ``int`` or ``float``, not a ``bool``,
    finite, and greater than 0."""
    size = _field(note_file, "size")
    if isinstance(size, bool) or not isinstance(size, (int, float)):
        return False
    if isinstance(size, float) and not math.isfinite(size):
        return False
    return size > 0


def _zero_commits(branch: object, base_branch: object, card_details: object, note_file: object) -> dict[str, str]:
    """The verdict of a clean branch with no commits on top of its base: ``_no_commits`` when the card declares no note
    (``note_path``), ``{"warn": "note card: no commit, note at <path>"}`` when the declared note is present, else
    blocked at ``implement`` naming the declared path."""
    path = note_path(card_details)
    if path is None:
        return _no_commits(branch, base_branch)
    if _note_present(note_file):
        return {"warn": f"note card: no commit, note at {path}"}
    return {"blocked": "implement", "detail": f"the card declares a note at {path}, but it is missing or empty"}
```

- [ ] **Step 5: Widen `review_gate`**

Replace the whole `review_gate` function with:

```python
def review_gate(
    review: object,
    branch: object,
    base_branch: object,
    card_details: object = None,
    note_file: object = None,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the counts are unusable or a present note
    stands in for commits.

    A dirty tree blocks first, then unusable counts warn, whatever the card declares. Zero commits are blocked at
    ``implement`` unless ``card_details`` declares a note (``note_path``) and ``note_file`` is a mapping whose ``size``
    is a finite number above 0, which is ``{"warn": "note card: no commit, note at <path>"}``; a declared note that is
    not present is blocked at ``implement`` naming ``<path>``. Commits are judged by their trailers whatever the card
    declares. It never raises."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty

    raw_commit = _either_field(review, "commit_count", "commitCount")
    raw_tagged = _either_field(review, "tagged_count", "taggedCount")
    commit_count = count_of(raw_commit)
    tagged_count = count_of(raw_tagged)
    if not _is_integer(commit_count) or not _is_integer(tagged_count):
        return {
            "warn": "review did not report usable commit/trailer counts "
            f"({_js_text(raw_commit)}/{_js_text(raw_tagged)}) — Plan-Hash gate skipped"
        }
    if commit_count == 0:
        return _zero_commits(branch, base_branch, card_details, note_file)
    if tagged_count < commit_count:
        return {
            "blocked": "implement",
            "detail": f"only {_js_text(tagged_count)} of {_js_text(commit_count)} "
            f"commits on {branch} carry their Plan-Hash trailer, so a future run "
            "would read this branch as stale and hard-reset it. Nothing was pushed. "
            "Do NOT re-run this subtask until the trailers are added "
            "(interactively, by a human) or the work is otherwise preserved.",
        }
    return None
```

- [ ] **Step 6: Widen `review_commits_gate`**

Replace the whole `review_commits_gate` function with:

```python
def review_commits_gate(
    review: object,
    branch: object,
    base_branch: object,
    card_details: object = None,
    note_file: object = None,
) -> dict[str, str] | None:
    """``None`` to proceed, a blocked verdict to stop, or a ``warn`` dict when the commit count is unusable or a present
    note stands in for commits; the trailer count is never read.

    A ``porcelain`` that is not empty once read as text and stripped is ``review_gate``'s dirty-tree verdict, whatever the
    count. Else a ``commit_count`` (or, when that is missing or ``None``, ``commitCount``) that is not a whole number is
    ``{"warn": "review did not report a usable commit count (<value>)"}``, ``<value>`` the raw field as JS text; a count
    of 0 is ``review_gate``'s zero-commit verdict for ``branch``, ``base_branch``, ``card_details`` and ``note_file``;
    any other count is ``None``. A ``review`` that is not a mapping has no porcelain and no count. It never raises."""
    dirty = _dirty_tree(review)
    if dirty is not None:
        return dirty
    raw_commit = _either_field(review, "commit_count", "commitCount")
    commit_count = count_of(raw_commit)
    if not _is_integer(commit_count):
        return {"warn": f"review did not report a usable commit count ({_js_text(raw_commit)})"}
    if commit_count == 0:
        return _zero_commits(branch, base_branch, card_details, note_file)
    return None
```

- [ ] **Step 7: Run the new and the existing tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py tests/modules/workflow/application/logic/test_gates.py`
Expected: all pass, `0 failed`; the new table adds 40 cases (20 rows × 2 gates) and every existing row, including `test_review_gate`, `test_review_commits_gate` and `test_review_commits_and_review_agree_on_a_dirty_tree_and_on_no_commits`, is unchanged and green.

- [ ] **Step 8: Run the lint and architecture checks**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. `gates.py` importing `note_card` is allowed (`application/logic` may import its own module's `application/logic/`).

- [ ] **Step 9: Commit**

```bash
git add unlit/modules/workflow/application/logic/gates.py tests/modules/workflow/application/logic/test_gates.py
git commit -m "feat(workflow): the review gates pass a present note in place of commits"
```

---

## Self-review

- **Spec coverage.** §3.1 rules 1-6 → Task 1 (`_description`, `_DECLARATION` with `fullmatch` on the stripped line, the one-line count, the `/` and `..` refusal, the path as written, no raising path). §3.2 signatures, order of judgment, zero-commit outcomes, "present" definition, `<path>` from `note_path` not `note_file["path"]` (row `the_texts_name_the_declared_path`), one shared helper (`_zero_commits`) → Task 2. §5.1 and §5.2 rows: every named and planner row appears with the spec's id. §4 out of scope: no change to `files.py`, workflow definitions, `registry_names.py` or the deviations doc.
- **Placeholder scan.** None: every code step carries the full code.
- **Type consistency.** `note_path(card_details: object) -> str | None` is defined in Task 1 and used under that name in Task 2; the gate parameters are named `card_details` and `note_file` in both gates and in the tests.
- **Review Focus.** Each of the five lines has its rows in Task 1 or Task 2, named in the line.
- **Size.** About 175 lines across four files.
<!-- task-pipeline: validated -->
