# D1: workflow: the card-text digest (logic)

**Card:** `276c1c93` (plan task D1, Milestone 1, Story D "stale plan and spec files").

**Parent design:** `docs/superpowers/specs/2026-12-26-live-board-design.md` on the local branch `docs/live-board-spec`
(read it with `git show docs/live-board-spec:<path>`; it is not in the working tree). Parent plan:
`docs/superpowers/plans/2026-12-26-live-board.md` on the same branch, "Task D1" (plan lines 177-185).

## 1. Goal

Pure helpers in `unlit/modules/workflow/application/logic/plan_check.py` that bind a validated plan to the text of
the card it was written for. They let a later card (D2) write a card-text line when a plan is signed off, and tell a
plan signed for this card's text from a plan signed for another text.

Inherited constraints:

- The line format is `<!-- task-pipeline: card-text <8 hex> -->`, and the hex is the digest of the card's title and
  description (parent spec §4 rule 1, lines 73-74).
- A plan is kept when it is validated and its digest is the card's, **or it has no digest line** (signed before this
  feature) (parent spec §4 rule 3, lines 79-80; open question 3, lines 178-179: "Keep").
- A draft that was never validated is not current (parent spec §9 open question 2, lines 176-177).
- `marker_suffix(text)` keeps its existing contract: "the existing rows keep their values" (parent plan Task D1,
  line 181). The parent plan's global constraints (lines 19-38) apply: no existing test deleted or loosened; no `#`
  comments in `unlit/` or `tests/`; docstrings state the contract only; at most about 300 lines and ten files.

## 2. Behavior

### 2.1 The line format

A card-text line is exactly `<!-- task-pipeline: card-text ` + 8 lowercase hex digits + ` -->`, with no other text on
the line. Tests build it literally (for example `"<!-- task-pipeline: card-text 493748e0 -->"`), so the format is
pinned by the tests, not derived from the code under test. The line written by `marker_suffix` and the line read by
`card_text_of` are the same format.

### 2.2 `card_text_digest(card_details: object) -> str`

- Returns the first 8 lowercase hex digits of the SHA-256 of the UTF-8 bytes of `title + "\0" + description`.
- `title` and `description` are read as the key of that name when `card_details` is a `Mapping`, else as the attribute
  of that name (the workflow's `Card` is a pydantic model with `title` and `description` attributes; a mapping is
  accepted the way `card_short_id` accepts one).
- A missing or `None` value reads as `""` (so a `None` description hashes as `""`). Any other value reads as
  `str(value)`. Nothing is stripped: a trailing space in the title changes the digest.
- The separator is NUL (`"\0"`), so moving text across the title/description boundary changes the digest. (A newline
  separator would make title `"a"`, description `"b\nc"` collide with title `"a\nb"`, description `"c"`.)
- It never raises for `None`, a mapping, or an object without those attributes; each reads as empty text.

Pinned values (computed with `hashlib.sha256((title + "\0" + description).encode()).hexdigest()[:8]`):

| title | description | digest |
|---|---|---|
| `"Fix the parser"` | `"Rows keep order."` | `493748e0` |
| `"Fix the parser"` | `None` | `778b90d1` |
| `"Fix the parser"` | `""` | `778b90d1` |
| `"Fix the parser"` | `"Rows keep order!"` | `ca4f8554` |
| `"Fix the parser "` | `"Rows keep order."` | `55ea166d` |
| `"Fix the parse"` | `"rRows keep order."` | `f316a22e` |
| `"a"` | `"b\nc"` | `214df3f6` |
| `"a\nb"` | `"c"` | `896144d1` |
| (no title, no description; `None`) | | `6e340b9c` |

### 2.3 `card_text_of(text: str) -> str | None`

- Returns the 8 hex digits of the **last** line of `text` that, stripped of surrounding whitespace, is exactly a
  card-text line; `None` when no line is.
- A line that only contains the marker inside other prose (for example quoted in backticks) is not a card-text line.
- A marker whose hex is not exactly 8 lowercase hex digits (uppercase, 7 or 9 digits, non-hex) is not a card-text line.
- `\r\n` line ends read the same as `\n`.

### 2.4 `marker_suffix(text: str, digest: str | None = None) -> str`

What to append to a plan holding `text` to sign it off.

- `digest is None`: exactly the existing contract, unchanged: `""` when `text` holds `VALIDATED_MARKER`, else the
  marker as a line of its own, preceded by `"\n"` when `text` is not empty and does not end with one. The four
  existing rows of `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line` stay as
  they are and pass.
- `digest` given: the suffix is the marker line (only when `text` does not hold `VALIDATED_MARKER`) followed by the
  card-text line for `digest` (only when `card_text_of(text) != digest`). Each appended line ends with `"\n"`; one
  `"\n"` is put before the first appended line when `text` is not empty and does not end with one. So `text +
  marker_suffix(text, digest)` always holds the marker, `card_text_of` of it is `digest`, and applying the suffix a
  second time appends nothing (idempotent).
- A plan that holds a card-text line of another digest gains a new line for `digest`; since `card_text_of` reads the
  last line, the new digest is the one read.
- `digest` not exactly 8 lowercase hex digits: `ValueError` whose message starts `plan_check.marker_suffix needs an
  8-hex digest` and names the value with `repr`. Nothing is returned, so a line `card_text_of` cannot read is never
  written.

### 2.5 `is_current(text: str, digest: str) -> bool`

True exactly when `VALIDATED_MARKER in text` and (`card_text_of(text) is None` or `card_text_of(text) == digest`).
It never raises for any `str` `text` and `str` `digest`.

## 3. Tests

All in `tests/modules/workflow/application/logic/test_plan_check.py`, **unit tier**: the functions are pure logic
under `application/logic/` with no port, no I/O and no wiring, so a direct call with literal inputs is the whole
contract; no `wired`/`bootstrap` is needed. Each is a `pytest.mark.parametrize` table with `pytest.param(..., id=...)`
in the file's existing style. Import the new names in the existing import block.

1. `test_card_text_digest` — rows (each with an `id`): the pinned table of §2.2, using a mapping and an object (a small
   class or `types.SimpleNamespace`) for card details; a `None` description equals an empty one; a changed description
   changes the digest; a trailing space in the title changes it; the boundary-moving pair differs; `None` card details
   give `6e340b9c`; a mapping with no keys gives `6e340b9c`. Each row asserts the exact 8-hex value.
2. `test_card_text_of` — rows: no line → `None`; one line → its hex; two lines → the last one's hex; a line with
   surrounding whitespace → its hex; `\r\n` ends → its hex; the marker quoted in prose → `None`; uppercase hex →
   `None`; 7 digits → `None`; 9 digits → `None`; empty text → `None`.
3. `test_is_current` — rows with exactly these ids: `validated_same_digest` (marker + line of `digest` → `True`),
   `validated_no_digest` (marker, no card-text line → `True`), `validated_other_digest` (marker + line of another
   digest → `False`), `not_validated` (no marker, line of the same digest → `False`). Add one more:
   `validated_last_digest_wins` (marker + an old other-digest line then a line of `digest` → `True`).
4. New rows for `marker_suffix` — a sibling table `test_the_suffix_with_a_digest_adds_the_card_text_line_once` with
   `(text, digest, suffix)`: empty text; text ending in `"\n"`; text without a trailing newline; text already marked
   with no card-text line (gains only the card-text line); text marked and holding this digest (gains `""`); text
   marked and holding another digest (gains the new line); text marked without a trailing newline (gains `"\n"` then
   the card-text line). Plus one test that `text + marker_suffix(text, d)` fed back gives `""` and `card_text_of` of
   it is `d`, and one table of refused digests (`"ABCDEF12"`, `"1234567"`, `"123456789"`, `"zzzzzzzz"`, `""`) asserting
   the `ValueError` message.
5. Carried: `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line` is not changed and
   must still pass (it pins `digest=None`).

Run in steps: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`, then `uv run ruff
check` and `uv run xarch check --strict`. The verify step runs the gate `uv run pytest -q -n 4`.

## 4. Out of scope

- `mark_validated` writing the card-text line, and `plan_check`/`current_plan` discarding stale plans and specs, the
  `Files.remove` port (D2).
- `docs_commit` staging the deletions (D3).
- Dropping a checkpoint saved for another card text (D4).
- Any caller of the new helpers: `services/plan_check_service.py` is not modified; its single call
  `marker_suffix(text)` keeps working because `digest` defaults to `None`.
- No new files; only `plan_check.py` and `test_plan_check.py` change (about 150 lines).

## 5. Review focus (for the planner)

1. A plan whose prose quotes the card-text marker (not on a line of its own) must not be read as a digest.
2. Signing off twice with the same digest must not stack a second line (`marker_suffix` idempotent).
3. A plan re-signed for a new text must read the new digest (`card_text_of` takes the last line).
4. `card_details` as a mapping (a decoded context) and as a `Card` object must give the same digest.
5. A malformed digest must be refused rather than written as an unreadable line.

---

# D1: workflow: the card-text digest (logic) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure helpers `card_text_digest`, `card_text_of`, `is_current` and a `digest` argument to `marker_suffix` in `unlit/modules/workflow/application/logic/plan_check.py`, so a validated plan can be bound to the text of its card.

**Architecture:** Everything stays in the one logic file `plan_check.py` (part `application/logic/` of module `workflow`: pure functions, no port, no I/O; `hashlib` and `re` are standard library and allowed). Two module-level regexes pin the formats: `_DIGEST` (exactly 8 lowercase hex) and `_CARD_TEXT_LINE` (the whole card-text line). `marker_suffix(text)` keeps its existing output for `digest=None`. No caller changes: `services/plan_check_service.py` keeps calling `marker_suffix(text)`.

**Tech Stack:** Python 3.13, `hashlib`, `re`, pytest (unit tier, `pytest.mark.parametrize` tables with `pytest.param(..., id=...)`), ruff (line length 140), `xarch check --strict`.

**Spec:** `docs/superpowers/specs/d1-workflow-the-card-276c1c93.md` (prepended above).

## Global Constraints

- Only two files change: `unlit/modules/workflow/application/logic/plan_check.py` and `tests/modules/workflow/application/logic/test_plan_check.py`. No new files.
- At most about 300 lines changed in all (spec estimate: about 150).
- No `#` comments in `unlit/` or `tests/` (tool directives such as `# noqa` excepted). The `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: what a caller can rely on, never history or implementation.
- No existing test is deleted, changed or loosened. `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line` stays byte-for-byte as it is and passes.
- The card-text line is exactly `<!-- task-pipeline: card-text ` + 8 lowercase hex digits + ` -->`. Tests write it literally; they do not build it from the code under test.
- The digest is `hashlib.sha256((title + "\0" + description).encode()).hexdigest()[:8]`, a missing or `None` field reading as `""`, any other value as `str(value)`, nothing stripped.
- The refusal message starts `plan_check.marker_suffix needs an 8-hex digest` and names the value with `repr`.
- Tests write temporary files only through `tmp_path`/`tempfile` (these tests write none).
- Gates, all green at the end of every task: `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`.
- Never signal a process by name or pattern; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

1. A plan whose prose quotes the card-text marker (in backticks, not on a line of its own) must not be read as a digest: `card_text_of` row `the marker quoted in prose is not a line` (Task 2) and `is_current` follows from it.
2. Signing off twice with the same digest must not stack a second line: the round-trip test `test_the_suffix_with_a_digest_is_applied_once` (Task 3) feeds `text + suffix` back and expects `""`.
3. A plan re-signed for a new text must read the new digest: `card_text_of` row `two lines give the last one` (Task 2), `is_current` row `validated_last_digest_wins` (Task 2), and `marker_suffix` row `a plan marked with another digest gains the new line` (Task 3).
4. `card_details` as a mapping (a decoded context) and as a `Card`-like object must give the same digest: `test_a_mapping_and_an_object_give_the_same_digest` (Task 1).
5. A malformed digest must be refused rather than written as an unreadable line, even when the text is already marked (so the early-return path is not a way around the check): `test_a_digest_that_is_not_eight_lowercase_hex_is_refused` (Task 3) uses an already-marked text.

---

### Task 1: `card_text_digest`

**Files:**
- Modify: `unlit/modules/workflow/application/logic/plan_check.py` (imports at lines 1-5; new function after `card_short_id`, which ends at line 46)
- Test: `tests/modules/workflow/application/logic/test_plan_check.py` (import block lines 5-14; new tests at the end of the file)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces: `card_text_digest(card_details: object) -> str` — 8 lowercase hex digits. Private helper `_text_field(card_details: object, name: str) -> str`.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/workflow/application/logic/test_plan_check.py`, replace the import block at the top of the file:

```python
from pathlib import Path

import pytest

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    has_validated_plan,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
```

with:

```python
from pathlib import Path
from types import SimpleNamespace

import pytest

from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    card_text_digest,
    has_validated_plan,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
```

Append at the end of the file:

```python


@pytest.mark.parametrize("card_details, digest", [
    pytest.param({"title": "Fix the parser", "description": "Rows keep order."}, "493748e0", id="a mapping is read by its keys"),
    pytest.param(
        SimpleNamespace(title="Fix the parser", description="Rows keep order."), "493748e0", id="an object is read by its attributes"
    ),
    pytest.param({"title": "Fix the parser", "description": None}, "778b90d1", id="a none description reads as empty"),
    pytest.param({"title": "Fix the parser", "description": ""}, "778b90d1", id="an empty description"),
    pytest.param({"title": "Fix the parser"}, "778b90d1", id="a missing description reads as empty"),
    pytest.param(
        SimpleNamespace(title="Fix the parser", description=None), "778b90d1", id="a none description attribute reads as empty"
    ),
    pytest.param({"title": "Fix the parser", "description": "Rows keep order!"}, "ca4f8554", id="a changed description changes it"),
    pytest.param({"title": "Fix the parser ", "description": "Rows keep order."}, "55ea166d", id="a trailing title space changes it"),
    pytest.param({"title": "Fix the parse", "description": "rRows keep order."}, "f316a22e", id="moving a letter across changes it"),
    pytest.param({"title": "a", "description": "b\nc"}, "214df3f6", id="a newline in the description"),
    pytest.param({"title": "a\nb", "description": "c"}, "896144d1", id="the same newline moved into the title differs"),
    pytest.param(None, "6e340b9c", id="none card details read as empty text"),
    pytest.param({}, "6e340b9c", id="a mapping with no keys reads as empty text"),
    pytest.param(object(), "6e340b9c", id="an object without the attributes reads as empty text"),
])
def test_card_text_digest(card_details, digest):
    assert card_text_digest(card_details) == digest


def test_a_mapping_and_an_object_give_the_same_digest():
    as_mapping = {"title": "Fix the parser", "description": "Rows keep order."}
    as_object = SimpleNamespace(title="Fix the parser", description="Rows keep order.")

    assert card_text_digest(as_mapping) == card_text_digest(as_object) == "493748e0"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: collection ERROR, `ImportError: cannot import name 'card_text_digest'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/workflow/application/logic/plan_check.py`, replace the imports at the top:

```python
import re
from collections.abc import Mapping
from pathlib import Path
```

with:

```python
import hashlib
import re
from collections.abc import Mapping
from pathlib import Path
```

Then insert right after the end of `card_short_id` (after the line `    return short_id(raw)`) and before `def plans_directory(`:

```python


def _text_field(card_details: object, name: str) -> str:
    raw = card_details.get(name) if isinstance(card_details, Mapping) else getattr(card_details, name, None)
    return "" if raw is None else str(raw)


def card_text_digest(card_details: object) -> str:
    """The first eight lowercase hex digits of the SHA-256 of the UTF-8 bytes of the card's title, a NUL, and its
    description. Each is the mapping key of that name when `card_details` is a mapping, else the attribute of that name;
    a missing or `None` value reads as `""`, any other as `str(value)`, nothing stripped."""
    text = f"{_text_field(card_details, 'title')}\0{_text_field(card_details, 'description')}"
    return hashlib.sha256(text.encode()).hexdigest()[:8]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: all PASS (the old tests too).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean. If ruff reports a line over 140 characters in the test table, wrap that `pytest.param(...)` across lines the way the object rows above are wrapped.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/plan_check.py tests/modules/workflow/application/logic/test_plan_check.py
git commit -m "feat(workflow): plan_check.card_text_digest digests a card's title and description"
```

---

### Task 2: `card_text_of` and `is_current`

**Files:**
- Modify: `unlit/modules/workflow/application/logic/plan_check.py` (module constants after `_SHORT_ID` at line 16; new functions after `card_text_digest` from Task 1)
- Test: `tests/modules/workflow/application/logic/test_plan_check.py` (import block; new tests at the end)

**Interfaces:**
- Consumes: `VALIDATED_MARKER` (existing constant).
- Produces: `card_text_of(text: str) -> str | None`; `is_current(text: str, digest: str) -> bool`; private regex `_CARD_TEXT_LINE` (group 1 is the 8 hex digits), used by Task 3 through `card_text_of`.

- [ ] **Step 1: Write the failing tests**

In the import block of `tests/modules/workflow/application/logic/test_plan_check.py`, add `card_text_of` after `card_text_digest` and `is_current` after `has_validated_plan`, so the block reads:

```python
from unlit.modules.workflow.application.logic.plan_check import (
    VALIDATED_MARKER,
    card_short_id,
    card_text_digest,
    card_text_of,
    has_validated_plan,
    is_current,
    marker_suffix,
    matches_card,
    pick_plan,
    plans_directory,
    resolved_plan_path,
)
```

Append at the end of the file:

```python


@pytest.mark.parametrize("text, digest", [
    pytest.param("# plan\nno line here\n", None, id="no line gives none"),
    pytest.param("# plan\n<!-- task-pipeline: card-text 493748e0 -->\n", "493748e0", id="one line gives its hex"),
    pytest.param(
        "<!-- task-pipeline: card-text ca4f8554 -->\n# plan\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        id="two lines give the last one",
    ),
    pytest.param("# plan\n  \t<!-- task-pipeline: card-text 493748e0 -->  \n", "493748e0", id="surrounding whitespace is stripped"),
    pytest.param("# plan\r\n<!-- task-pipeline: card-text 493748e0 -->\r\nend\r\n", "493748e0", id="crlf line ends read as lf"),
    pytest.param("<!-- task-pipeline: card-text 493748e0 -->", "493748e0", id="a line with no trailing newline"),
    pytest.param(
        "the plan writes `<!-- task-pipeline: card-text 493748e0 -->` when signed\n", None, id="the marker quoted in prose is not a line"
    ),
    pytest.param("<!-- task-pipeline: card-text 493748E0 -->\n", None, id="uppercase hex is not a line"),
    pytest.param("<!-- task-pipeline: card-text 493748e -->\n", None, id="seven digits are not a line"),
    pytest.param("<!-- task-pipeline: card-text 493748e01 -->\n", None, id="nine digits are not a line"),
    pytest.param("<!-- task-pipeline: card-text 4937zze0 -->\n", None, id="non hex digits are not a line"),
    pytest.param("", None, id="empty text gives none"),
])
def test_card_text_of(text, digest):
    assert card_text_of(text) == digest


@pytest.mark.parametrize("text, digest, current", [
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        True,
        id="validated_same_digest",
    ),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n", "493748e0", True, id="validated_no_digest"),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n",
        "493748e0",
        False,
        id="validated_other_digest",
    ),
    pytest.param("# plan\n<!-- task-pipeline: card-text 493748e0 -->\n", "493748e0", False, id="not_validated"),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n"
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        True,
        id="validated_last_digest_wins",
    ),
    pytest.param("", "493748e0", False, id="an empty plan is not current"),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n", "", True, id="any digest string never raises"),
])
def test_is_current(text, digest, current):
    assert is_current(text, digest) is current
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: collection ERROR, `ImportError: cannot import name 'card_text_of'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/workflow/application/logic/plan_check.py`, replace:

```python
_MD = ".md"
_SHORT_ID = re.compile(r"[0-9a-f]{8}")
```

with:

```python
_MD = ".md"
_SHORT_ID = re.compile(r"[0-9a-f]{8}")
_CARD_TEXT_LINE = re.compile(r"<!-- task-pipeline: card-text ([0-9a-f]{8}) -->")
```

Then insert right after the end of `card_text_digest` (after the line `    return hashlib.sha256(text.encode()).hexdigest()[:8]`):

```python


def card_text_of(text: str) -> str | None:
    """The eight hex digits of the last line of `text` that, stripped of surrounding whitespace, is exactly
    `<!-- task-pipeline: card-text <8 lowercase hex> -->`; `None` when no line is. `\\r\\n` line ends read as `\\n`."""
    found = None
    for line in text.splitlines():
        match = _CARD_TEXT_LINE.fullmatch(line.strip())
        if match:
            found = match.group(1)
    return found


def is_current(text: str, digest: str) -> bool:
    """Whether a plan holding `text` is signed off for the card text of `digest`: it holds `VALIDATED_MARKER` and either
    has no card-text line or its `card_text_of` is `digest`."""
    return VALIDATED_MARKER in text and card_text_of(text) in (None, digest)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: all PASS.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/workflow/application/logic/plan_check.py tests/modules/workflow/application/logic/test_plan_check.py
git commit -m "feat(workflow): plan_check reads a plan's card-text line and tells a current plan"
```

---

### Task 3: `marker_suffix` with a digest

**Files:**
- Modify: `unlit/modules/workflow/application/logic/plan_check.py` (constant `_DIGEST` next to `_CARD_TEXT_LINE`; replace `marker_suffix`, the last function of the file)
- Test: `tests/modules/workflow/application/logic/test_plan_check.py` (new tests at the end; the existing `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line` is NOT touched)

**Interfaces:**
- Consumes: `card_text_of(text: str) -> str | None` from Task 2; `VALIDATED_MARKER`.
- Produces: `marker_suffix(text: str, digest: str | None = None) -> str`. With `digest=None` its output is exactly as before, so `services/plan_check_service.py` (`marker_suffix(self._files.read_text(path))`) is unchanged. D2 will call it with a digest from `card_text_digest`.

- [ ] **Step 1: Write the failing tests**

Append at the end of `tests/modules/workflow/application/logic/test_plan_check.py` (the import block already holds `card_text_of` and `marker_suffix`):

```python


@pytest.mark.parametrize("text, digest, suffix", [
    pytest.param(
        "",
        "493748e0",
        "<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="an empty plan gains the marker and the card-text line",
    ),
    pytest.param(
        "# plan\n",
        "493748e0",
        "<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan ending with a newline gains both lines",
    ),
    pytest.param(
        "# plan",
        "493748e0",
        "\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan with no trailing newline gains one before both lines",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n",
        "493748e0",
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a marked plan with no card-text line gains only the card-text line",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text 493748e0 -->\n",
        "493748e0",
        "",
        id="a plan marked with this digest gains nothing",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n",
        "493748e0",
        "<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a plan marked with another digest gains the new line",
    ),
    pytest.param(
        "# plan\n<!-- task-pipeline: validated -->",
        "493748e0",
        "\n<!-- task-pipeline: card-text 493748e0 -->\n",
        id="a marked plan with no trailing newline gains one before the card-text line",
    ),
])
def test_the_suffix_with_a_digest_adds_the_card_text_line_once(text, digest, suffix):
    assert marker_suffix(text, digest) == suffix


@pytest.mark.parametrize("text", [
    pytest.param("", id="empty"),
    pytest.param("# plan", id="no trailing newline"),
    pytest.param("# plan\n<!-- task-pipeline: validated -->\n<!-- task-pipeline: card-text ca4f8554 -->\n", id="another digest"),
])
def test_the_suffix_with_a_digest_is_applied_once(text):
    signed = text + marker_suffix(text, "493748e0")

    assert marker_suffix(signed, "493748e0") == ""
    assert card_text_of(signed) == "493748e0"
    assert VALIDATED_MARKER in signed


@pytest.mark.parametrize("digest", [
    pytest.param("ABCDEF12", id="uppercase"),
    pytest.param("1234567", id="seven digits"),
    pytest.param("123456789", id="nine digits"),
    pytest.param("zzzzzzzz", id="non hex"),
    pytest.param("", id="empty"),
])
def test_a_digest_that_is_not_eight_lowercase_hex_is_refused(digest):
    with pytest.raises(ValueError, match="plan_check.marker_suffix needs an 8-hex digest") as raised:
        marker_suffix("# plan\n<!-- task-pipeline: validated -->\n", digest)
    assert str(raised.value).startswith("plan_check.marker_suffix needs an 8-hex digest")
    assert repr(digest) in str(raised.value)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: the new tests FAIL with `TypeError: marker_suffix() takes 1 positional argument but 2 were given`; every older test still passes.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/workflow/application/logic/plan_check.py`, replace:

```python
_CARD_TEXT_LINE = re.compile(r"<!-- task-pipeline: card-text ([0-9a-f]{8}) -->")
```

with:

```python
_CARD_TEXT_LINE = re.compile(r"<!-- task-pipeline: card-text ([0-9a-f]{8}) -->")
_DIGEST = re.compile(r"[0-9a-f]{8}")
```

Then replace the whole existing `marker_suffix` at the end of the file:

```python
def marker_suffix(text: str) -> str:
    """What to append to a plan holding `text` to sign it off: nothing when `text` already holds `VALIDATED_MARKER`,
    else the marker as a line of its own, preceded by a line break when `text` is not empty and does not end with one."""
    if VALIDATED_MARKER in text:
        return ""
    separator = "\n" if text and not text.endswith("\n") else ""
    return f"{separator}{VALIDATED_MARKER}\n"
```

with:

```python
def marker_suffix(text: str, digest: str | None = None) -> str:
    """What to append to a plan holding `text` to sign it off: the `VALIDATED_MARKER` line unless `text` already holds the
    marker, then, when `digest` is given and `card_text_of(text)` is not `digest`, the line
    `<!-- task-pipeline: card-text <digest> -->`. Each appended line ends with a line break, and one line break goes
    before the first when `text` is not empty and does not end with one; `""` when nothing is appended. Appending the
    suffix and asking again gives `""`. A `ValueError` when `digest` is given and is not exactly eight lowercase hex
    digits."""
    if digest is not None and not (isinstance(digest, str) and _DIGEST.fullmatch(digest)):
        raise ValueError(f"plan_check.marker_suffix needs an 8-hex digest, got {digest!r}")
    lines = []
    if VALIDATED_MARKER not in text:
        lines.append(VALIDATED_MARKER)
    if digest is not None and card_text_of(text) != digest:
        lines.append(f"<!-- task-pipeline: card-text {digest} -->")
    if not lines:
        return ""
    separator = "\n" if text and not text.endswith("\n") else ""
    return separator + "".join(f"{line}\n" for line in lines)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest -q tests/modules/workflow/application/logic/test_plan_check.py`
Expected: all PASS, including the unchanged `test_the_suffix_is_empty_for_a_marked_text_and_ends_every_other_with_the_marker_line`.

- [ ] **Step 5: Run every gate**

Run: `timeout 900 uv run pytest -q -n 4`
Expected: all pass.

Run: `uv run ruff check && uv run xarch check --strict`
Expected: both clean.

Run: `git diff --stat HEAD~3 -- unlit tests`
Expected: exactly the two files, together well under 300 lines.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/workflow/application/logic/plan_check.py tests/modules/workflow/application/logic/test_plan_check.py
git commit -m "feat(workflow): plan_check.marker_suffix signs a plan for a card-text digest once"
```

---

## Self-review

- Spec §2.1 line format: `_CARD_TEXT_LINE` (Task 2) and the literal written in `marker_suffix` (Task 3); tests write the line literally.
- §2.2 `card_text_digest`: Task 1, every pinned value, mapping/object/None/empty-mapping/attribute-less object rows.
- §2.3 `card_text_of`: Task 2, all listed rows plus non-hex and no-trailing-newline.
- §2.4 `marker_suffix`: Task 3; `digest=None` path is byte-identical to the old output (existing four rows untouched); seven required rows, the round trip, the refused table.
- §2.5 `is_current`: Task 2 with the five required ids, plus empty-text and empty-digest rows.
- §3 item 5: the carried test is not edited in any task.
- §4: no caller changes, no new files.
- Pinned digests were checked by running the spec's formula; the implementation was prototyped and gives the expected suffixes and round trips.
