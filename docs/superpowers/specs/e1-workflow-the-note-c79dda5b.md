# E1: workflow: the note declaration and the review gates

Date: 2026-12-25. Card `c79dda5b`, plan task E1 (Milestone 1, Story E, the note card).

Parent design, read with git (not on `dev`):

- spec: `git show docs/live-board-spec:docs/superpowers/specs/2026-12-26-live-board-design.md`, §5 "A note card"
  (lines 89-102), open questions 4 and 5 (lines 180-181);
- plan: `git show docs/live-board-spec:docs/superpowers/plans/2026-12-26-live-board.md`, "Global constraints"
  (lines 19-39) and "Task E1" (lines 237-250).

## 1. Goal

A card may declare a note as its output. The two review gates accept a branch with zero commits only when the card
declares a note and the evidence for that note (`note_file`, filled by E2) shows a file that is not empty. Every other
verdict of the two gates is unchanged.

This card is pure logic: one new function and two widened gate signatures. Nothing in this card reads a file or
passes `note_file` to the gates; until E2 lands, every real caller passes neither argument, so the engine behaves
exactly as today.

## 2. Inherited constraints

| Constraint | Source |
| --- | --- |
| The declaration is one description line, exactly `Output: note <path>`, `<path>` relative and inside the worktree. | spec §5, line 95 |
| The gates pass zero commits only when the card declares a note, the file exists and is not empty, and the tree is clean; they then warn `note card: no commit, note at <path>`. | spec §5, lines 96-98 |
| A missing or empty note blocks at `implement`. A dirty tree blocks, and a card with commits is judged as any card. | spec §5, lines 98-99 |
| The declaration is a description line, not a board tag. | spec open question 5, line 181 |
| `note_path(card_details) -> str \| None`; `None` for no line, an absolute path, a `..` segment. Gate parameters `card_details: object = None`, `note_file: object = None` (`{"path", "size"}`); the exact warn and blocked texts. | plan Task E1, lines 239-245 |
| The test rows named in §5 of this spec. | plan Task E1, lines 246-249 |
| No existing test deleted or weakened; no `#` comments in `unlit/` or `tests/`; docstrings state the contract only; `xarch where` before creating a file; about 300 lines and ten files at most. | plan "Global constraints", lines 21-30 |

## 3. Behavior

### 3.1 `note_path(card_details) -> str | None`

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

### 3.2 The note rule in `review_gate` and `review_commits_gate`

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

## 4. Out of scope

- **E2 (sibling card):** reading the note in the card's worktree through `Files`, building `note_file`, passing
  `card_details` and `note_file` into the gates from the service that assembles the `review` gate values, a link that
  leaves the worktree counting as missing, and the done comment naming the note's absolute path.
- Keeping the note on the board (spec open question 4: not now).
- A board tag instead of the description line (spec open question 5: the line).
- Any change to `unlit/modules/workflow/application/ports/files.py` (Story D and E2 own it), to the declared workflow
  definitions, or to `registry_names.py`.
- Story D and Story A, and `docs/project/engine-deviations.md` (F1 writes the docs).

## 5. Tests

All tests are **unit tier** (`tests/modules/workflow/application/logic/`): both functions are pure logic in
`application/logic`, which `xarch where` maps to the unit tier; there is no port, no wiring and no edge to fake, so a
higher tier would add nothing. Each table is one `pytest.mark.parametrize` with a `pytest.param(..., id=...)` per row,
in the style of `test_gates.py`.

### 5.1 `tests/modules/workflow/application/logic/test_note_card.py` (new)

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

### 5.2 `tests/modules/workflow/application/logic/test_gates.py` (modified)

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

## 6. Review focus (for the planner)

The edges §3 fixes that the card's named rows do not exercise, most likely to bite first; each has a row in §5:

1. Every caller passes no `note_file` until E2: a declared note must then block (`note_file_omitted`), never warn.
2. A `size` that only looks positive (`True`, `"120"`, `nan`) must not count as present.
3. Two declaration lines: ambiguous, so not a note card.
4. A dotted name that is not `..` (`a..b`, `.n.md`) must still be accepted.
5. Unusable counts keep their warn whatever the card declares; the note rule never masks them.

## 7. Size and gates

About 170 lines: `note_card.py` about 30, `gates.py` about 30, `test_note_card.py` about 40, `test_gates.py` about
70. Four files. In steps run only
`uv run pytest -q tests/modules/workflow/application/logic/test_note_card.py tests/modules/workflow/application/logic/test_gates.py`,
`uv run ruff check` and `uv run xarch check --strict`; the verify step runs the full gate.
