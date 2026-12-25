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
