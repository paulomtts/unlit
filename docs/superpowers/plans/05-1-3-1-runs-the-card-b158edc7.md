# 05.1.3.1 runs: the card-shape check — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add `CardShapeError(ValueError)` to `runs/domain/errors.py` and the pure function `assert_card_shape(milestone, only=None)` that judges a milestone's stories with the depth rule and then the chain rule and raises one `CardShapeError` naming every problem; nothing calls it yet.

**Architecture:** `assert_card_shape` lives in `unlit/modules/runs/application/logic/assert_card_shape.py` and only composes the two existing rules, `misplaced_cards(story)` and `unchained_subtasks(story)`, over `milestone.children` in list order (filtered by `only`), joining their problems into one fixed message. `CardShapeError` is a plain `ValueError` subclass with no `__init__`, like `MilestoneBlockersError`. Both are proved by unit tests: one standalone test in `test_errors.py`, and two tables plus three standalone tests in a new `test_assert_card_shape.py`.

**Tech Stack:** Python 3.13, pydantic `CardNode`, pytest, ruff, xarch. Run everything with `uv run`.

**Spec:** `docs/superpowers/specs/05-1-3-1-runs-the-card-b158edc7.md` (prepended in full below, after Review Focus, under "The spec").

## Global Constraints

- Only four files change: `unlit/modules/runs/domain/errors.py` (modify), `unlit/modules/runs/application/logic/assert_card_shape.py` (new), `tests/modules/runs/application/logic/test_assert_card_shape.py` (new), `tests/modules/runs/domain/test_errors.py` (modify).
- Do not edit `misplaced_cards`, `unchained_subtasks`, `order_siblings`, `card_status`, `story_doneness`, `flatten_milestone`, `CardNode` or `tests/modules/runs/builders.py`. Test helpers live in the new test file.
- No caller is wired: no change to `MilestonePreflightService`, `StoryCensusService`, `BoardPreflightService`, `DryRunService`, `run`, `resume`, `runs/contract/`, `unlit/cli/`, `reported_errors.py`, `README.md`, `docs/project/engine-deviations.md`, the test map or `tests/scenario/`.
- The message, exactly: `card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again` (both dashes U+2014 EM DASH with one space each side; `problem(s)` literal for every `n`; problems joined by `; `; one line, no trailing punctuation; title and id unescaped).
- A cycle among a judged story's live subtasks stays `CensusOrderError`, propagated unchanged; it wins over any problems found before it.
- `xarch where`: the source is `application/logic/` of `runs` (pure; may import only `runs`' `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no library, clock or I/O); both tests are unit tier (no fakes, test code from `tests/modules/runs/` only).
- Tables: one test named for the rule, rows `pytest.param(..., id="<the outcome>")`, columns named for the rule's inputs and answer, no `if`/`for`/`while`/`match`/`try` in the body; a case of another shape stands alone, named for its outcome.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion.
- Ruff (`ruff.toml`): line length 140; `parametrize` names one comma-separated string, values a list, rows `pytest.param`; imports sorted (`import pytest`, blank line, then `tests...` and `unlit...` together, alphabetical).
- `an_id(n)`/`a_card_node(n, ...)` from `tests/modules/runs/builders.py` take single-digit `n` (1–9) only: `created_at` is `2026-01-0{n}`. Every id in one tree must be distinct.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never `git commit` anything but the files of the task; never use `pkill`/`killall`; bound slow runs with `timeout 300 uv run pytest ...`.

## Review Focus

1. **An empty-string `only` (`""`).** It is not `None`, so it names no story and must raise nothing; an implementation testing `if not only` would judge every story. Pinned by Table A row "an empty only names no story and raises nothing" (Task 2).
2. **Out-of-play statuses in another case (`"Canceled"`, `"ARCHIVED"`).** `card_status` reads statuses in any case; the function must add no case-sensitive status test of its own. Pinned by Table A row "out-of-play stories are skipped whatever the case of their status" (Task 2).
3. **A cycle in a story that `only` does not name.** Spec 4.2 says it raises nothing; an implementation that runs `unchained_subtasks` on every story and filters afterwards would raise `CensusOrderError`. Pinned by Table A row "a cycle in a story that only does not name raises nothing" (Task 2).
4. **An `only` that names an out-of-play story.** The story is judged, both rules answer `[]`, nothing is raised — not `StoryNotFoundError` and not a refusal. Pinned by Table A row "an only that names an out-of-play story raises nothing" (Task 2).
5. **An open card under a finished story.** The depth rule judges a deep card whatever the story's status; a function that skipped finished stories itself would hide it. Pinned by Table B row "an open card under a finished story's subtask is still reported" (Task 2).

---

## The spec

### Spec: 05.1.3.1 runs: the card-shape check

Card `b158edc7`, the first subtask of story S3 ("The refusal", `2bedc329`) of milestone M05.1 ("card-shape rules a run
checks before it starts"). The parent design is `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`,
cited below as "design l. N". Where this card and the design disagree, the design wins (card). No disagreement was
found; section 4.4 names the points the design leaves open and how this spec settles them.

This card adds one error class, one pure function and their unit tests. Nothing calls the function yet (05.1.3.2 does).

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| A card is **out of play** when its status is `canceled` or `archived`, **finished** when `done` or `merged`, **open** otherwise, any case, as `card_status` decides | design l. 38-39 |
| A **story** is a child of the milestone card; an out-of-play story is never judged, and nothing under it | design l. 40-41 |
| Not judged: the milestone card's own status; a milestone with no story; a root card with no children | design l. 88-89 |
| One new error, `CardShapeError(ValueError)`, in `runs/domain/errors.py` | design l. 93 |
| One pure function, `assert_card_shape(milestone, only=None)`: judges the milestone's stories **in the tree's order**, only the story whose id is `only` when given, each with the depth rule and then the chain rule, and raises when there is any problem | design l. 93-95 |
| The message, exactly: `card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again` | design l. 97-99 |
| Every problem of the milestone is in the one message; `CardShapeError` is the only new name a caller sees | design l. 101 |
| A cycle among a story's subtasks stays `CensusOrderError`, raised as today | design l. 60 |
| The depth rule is `misplaced_cards(story) -> list[str]`, the chain rule `unchained_subtasks(story) -> list[str]`, both in `runs/application/logic/`; reused, not edited | card; design l. 183-187 |
| Unit tests: `tests/modules/runs/application/logic/test_assert_card_shape.py` and `tests/modules/runs/domain/test_errors.py`: the message; story order; `only`; nothing raised for a well-shaped tree | design l. 167 |
| A rule's test is written before the rule | design l. 173 |
| Frozen: the envelope, exit codes 0/1/3, the event line and its ten kinds; no new result variant, exit code, event, flag or help text | card; design l. 121-127 |
| Placement (`uv run xarch where`, run on all three paths): the source in `application/logic/` of `runs` (pure; may import only its module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no library, clock or I/O); both tests in the unit tier (no fakes, test code from `tests/modules/runs/` only) | `AGENTS.md` |
| Tables: one test named for the rule, rows `pytest.param(..., id="<the outcome>")`, columns named for the rule's inputs and answer, no `if`/`for`/`try` in the body; a case of another shape (an invariant that raises, an unchanged input) stands alone, named for its outcome | `docs/project/testing.md` l. 188-198, l. 231-238, l. 341-355 |
| No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | `CLAUDE.md`; card |
| Gates, all green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |

## 2. Scope

In scope:

1. `unlit/modules/runs/domain/errors.py` (modify): add `CardShapeError`.
2. `unlit/modules/runs/application/logic/assert_card_shape.py` (new): `assert_card_shape`.
3. `tests/modules/runs/application/logic/test_assert_card_shape.py` (new): section 5.2.
4. `tests/modules/runs/domain/test_errors.py` (modify): one test, section 5.1, and `CardShapeError` added to the sorted
   import list.

Out of scope:

- Any caller: `MilestonePreflightService`, `StoryCensusService`, `BoardPreflightService`, `DryRunService`, `run`,
  `resume` (card 05.1.3.2, and 05.1.3.3 for the milestone dry run; design l. 103-119).
- `docs/project/engine-deviations.md`, the replay's expectation and seam, the test map, acceptance tests (05.1.3.2 and
  05.1.3.3; design l. 134-159). Nothing a caller sees changes on this card.
- `README.md` (05.1.3.4; design l. 197-198).
- Any edit to `misplaced_cards`, `unchained_subtasks`, `order_siblings`, `card_status`, `story_doneness`,
  `flatten_milestone`, `CardNode` or `tests/modules/runs/builders.py`. If a test needs a helper, it lives in the new
  test file.
- `runs/contract/`, `unlit/cli/`, `application/logic/reported_errors.py` (it already reports any `ValueError`).
- Everything in design section 9 (l. 206-216): `run --card`, a cross-story blocker refused for itself, rules that need
  judgement, a check command, a check at `add` or `block` time.

## 3. The error

```
class CardShapeError(ValueError)
```

In `unlit/modules/runs/domain/errors.py`, beside the other census refusals (after `DependencyCycleError` is a good
place). A plain subclass, like `MilestoneBlockersError`: it adds no attribute and no `__init__`; its message is the
one its raiser gives, and `str(error)` is exactly that message. Docstring, contract only: a milestone whose cards have
a shape a run would plan wrongly (a story's subtasks not one chain, or work at the wrong depth); the message is the
caller's and names every problem.

## 4. The function

```
assert_card_shape(milestone: CardNode, only: str | None = None) -> None
```

In `unlit/modules/runs/application/logic/assert_card_shape.py`. Returns `None` when the judged stories have no problem,
raises `CardShapeError` otherwise. Reads nothing but its arguments, changes nothing it is given.

### 4.1 Which stories

1. The stories are `milestone.children`, **in list order as given**. They are not re-sorted: no `order_siblings`, no
   `created_at` sort, no `blocked_by` among stories. So `blocked_by` edges among the stories, a cycle included, change
   nothing here (that is `CensusOrderError` / `DependencyCycleError` elsewhere, design l. 27-28).
2. When `only` is not `None`, only the child whose `id == only` is judged. An `only` that matches no child (an unknown
   id, the milestone's own id, a subtask's id) judges nothing and raises nothing.
3. The milestone's own status is not read: a `done`, `canceled` or any other milestone is judged the same way
   (design l. 88). Which milestones to judge is the caller's choice (design l. 110).
4. Out-of-play stories are not filtered here: both rules already answer `[]` for one (design l. 41), so the function
   adds no status test of its own.
5. Grandchildren of the milestone are never stories; only what the two rules read of each story is judged.

### 4.2 The problems

For each judged story, in that order: `misplaced_cards(story)`, then `unchained_subtasks(story)`. Their lists are
concatenated, story after story, preserving each rule's own order. So one story's depth problems come before its chain
problems, and every problem of an earlier story comes before every problem of a later one.

`unchained_subtasks` raises `CensusOrderError` for a cycle among a judged story's live subtasks (when that story is
open and has an open live subtask). That error propagates unchanged and unwrapped, whatever problems earlier stories or
the same story's depth rule had found: no `CardShapeError` is raised in that case. A cycle in a story that is not judged
(out of play, finished, all live subtasks finished, or not `only`) raises nothing.

### 4.3 The message

When the list has `n >= 1` problems, raise `CardShapeError` with exactly:

```
card shape: milestone "<title>" (<id>) has <n> problem(s) — <p1>; <p2>; ... — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again
```

- `<title>` and `<id>` are `milestone.title` and `milestone.id`, unescaped, as the node carries them.
- `<n>` is the decimal count of all problems; the literal text `problem(s)` stays for every `n`, 1 included.
- The problems are joined by `; ` (semicolon, space), with no trailing separator.
- The two dashes are U+2014 EM DASH, each with one space on either side. One line, no trailing punctuation.

### 4.4 Points the design leaves open, settled here

- **Cycle versus shape problems in one call.** The design wants every problem in one message (l. 101) and a cycle to
  stay `CensusOrderError` (l. 60). Settled: the cycle wins, as in 4.2. In every wired place the cycle refusals run first
  anyway (design l. 108-111), so a caller never sees the difference.
- **The milestone's status.** "Not judged" (l. 88) is read as "does not change the answer": the stories of a finished
  milestone are judged like any other.
- **`only` naming nothing.** Raises nothing; `StoryNotFoundError` is the caller's (design l. 109).

## 5. Tests

Both files are **unit tier**: `assert_card_shape` is a pure function from `logic/` and `CardShapeError` a domain value,
proved by calling or building them with no port, clock or fake (`xarch where`; `docs/project/testing.md` section 5.3).

### 5.1 `tests/modules/runs/domain/test_errors.py`

Add `CardShapeError` to the sorted import list, and one standalone test, in the shape of
`test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message`:

```python
def test_a_card_shape_refusal_is_a_value_error_carrying_its_message():
    error = CardShapeError('card shape: milestone "M" (m1) has 1 problem(s) — story "S" (s1) has no subtask — ...')
    assert (str(error), isinstance(error, ValueError)) == ('card shape: ... (the same text)', True)
```

(the engineer writes one literal string in full and uses it on both sides).

### 5.2 `tests/modules/runs/application/logic/test_assert_card_shape.py`

Builders: `a_card_node(n, title, **extra)` and `an_id(n)` from `tests/modules/runs/builders.py`, single-digit `n`
(`created_at` derives from it), so subtasks can carry `blocked_by` and a creation order. Local helpers in the test file
build a milestone, a story and the expected problem strings; each expected message in a row is written out through a
helper that only joins literal problem strings (`f'card shape: milestone "{title}" ({id}) has {n} problem(s) — ' +
"; ".join(problems) + " — a run drives ... run again"`), and the suffix and prefix of that helper are literal text from
design l. 98, so the row pins the text. At least one row also spells out its whole message as one literal string, so a
mistake shared by helper and code cannot hide.

#### Table A: `test_assert_card_shape_raises_nothing(milestone, only)`

Body: `assert assert_card_shape(milestone, only) is None`.

| # | Milestone | `only` | Row id |
|---|---|---|---|
| A1 | one story, three subtasks chained 1←2←3, one finished | `None` | a well-shaped milestone raises nothing |
| A2 | two stories, each well shaped (one with one subtask, one chained) | `None` | a milestone of well-shaped stories raises nothing |
| A3 | milestone with `children=[]` | `None` | a milestone with no story raises nothing |
| A4 | a root card (status `todo`, no `blocked_by`) with no children, built differently from A3 (e.g. `a_card_node` with a non-milestone title) | `None` | a root with no children raises nothing |
| A5 | story 1 well shaped; story 2 has no subtask | `id of story 1` | only the named story is judged, a misshapen sibling raises nothing |
| A6 | story 1 has no subtask | an id that is no card's | an only that names no story raises nothing |
| A7 | story 1 has no subtask | the milestone's own id | an only that names the milestone raises nothing |
| A8 | story 1 with two unchained open subtasks | the id of one of those subtasks | an only that names a subtask raises nothing |
| A9 | story 1 `canceled` with no subtask; story 2 `archived` with two unchained open subtasks and an open card under one of them | `None` | out-of-play stories are skipped |
| A10 | story `done`, two unchained `done` subtasks | `None` | a finished story's unchained subtasks raise nothing |
| A11 | two well-shaped stories blocking each other (a cycle among the stories) | `None` | a cycle among the stories raises nothing here |
| A12 | one story whose two subtasks block each other, story `canceled` | `None` | a cycle in an out-of-play story raises nothing |
| A13 | milestone `done`, one well-shaped story | `None` | a finished milestone of well-shaped stories raises nothing |

#### Table B: `test_assert_card_shape_refuses(milestone, only, message)`

Body:

```python
with pytest.raises(CardShapeError) as refused:
    assert_card_shape(milestone, only)
assert str(refused.value) == message
```

| # | Milestone | `only` | Problems in the message, in order | Row id |
|---|---|---|---|---|
| B1 | one story with no subtask | `None` | 1: that story's `has no subtask` (whole message written as one literal) | one problem gives the whole message with a count of 1 |
| B2 | one story, subtasks 1, 2, 3 open with no edges | `None` | 2: 2 not blocked by 1; 3 not blocked by 2 | two unchained subtasks are counted and joined |
| B3 | one story: subtasks 1 and 2 open, unlinked; an open card `x` under subtask 1 | `None` | 2: `x` sits under subtask 1; then 2 not blocked by 1 | a story's depth problems come before its chain problems |
| B4 | story A (created later, listed first) with no subtask; story B (listed second) with two unchained subtasks; B blocked by A | `None` | 2: A's; then B's | problems follow the stories' tree order |
| B5 | story A listed first, story B second, where `A.blocked_by=[B.id]` and B's `created_at` is earlier (so any sort would put B first); both misshapen | `None` | A's, then B's | the stories are not reordered by their blocked_by or creation |
| B6 | three stories: 1 misshapen (depth), 2 well shaped, 3 misshapen (depth and chain) | `None` | 3: story 1's, story 3's depth, story 3's chain | every problem of the milestone is in the one message |
| B7 | story 1 misshapen, story 2 misshapen | `id of story 2` | story 2's only | only the named story's problems are reported |
| B8 | milestone `canceled`, one story with no subtask | `None` | that story's | the milestone's own status is not read |
| B9 | story 1 `canceled` and misshapen; story 2 with no subtask | `None` | story 2's only, count 1 | an out-of-play story adds nothing to the count |
| B10 | milestone title `CSV "export"` (with double quotes), one story with no subtask | `None` | that story's; title unescaped in the message | the milestone's title is quoted as given |

Problem strings in the rows are the design's texts (design l. 65, l. 81-82) written as literals or with the test's own
helpers that format a node's title and id into those fixed literals; never by calling `misplaced_cards` or
`unchained_subtasks`.

#### Standalone tests

- `test_a_cycle_among_a_storys_subtasks_raises_census_order_error`: one open story whose two open subtasks block each
  other; `pytest.raises(CensusOrderError) as refused`, then `assert refused.type is CensusOrderError` (not wrapped,
  not a `CardShapeError`). It stands alone: it is an invariant that raises a different error.
- `test_a_cycle_wins_over_the_problems_of_an_earlier_story`: story 1 with no subtask, then story 2 with a cycle;
  `pytest.raises(CensusOrderError) as refused`, `assert refused.type is CensusOrderError`. Pins section 4.2.
- `test_the_milestone_given_is_not_changed`: a milestone with depth and chain problems over two stories, children
  listed out of creation order; `before = milestone.model_copy(deep=True)`; call it under
  `pytest.raises(CardShapeError)`; assert `milestone == before` and the children's id order is unchanged.

### 5.3 Order of work

1. Write the `test_errors.py` test; run it; it fails on the import of `CardShapeError`. Add the class; it passes.
2. Write `test_assert_card_shape.py`; run it; it fails on the import of `assert_card_shape`. Write the function; the
   file passes.
3. Run the three gates.

## 6. Error paths

| Input | Outcome |
|---|---|
| Any judged story with a problem | `CardShapeError`, the message of 4.3 |
| A judged story whose live subtasks cycle (and that `unchained_subtasks` judges) | `CensusOrderError` from `order_siblings`, unchanged |
| No problem, no story, no matching `only` | returns `None` |

Nothing else is raised for a valid `CardNode`: statuses are classified by `card_status` (unknown is open), and a tree
has no node cycles.

## 7. Done when

- The four files of section 2 are the only source and test files changed (this spec and its plan aside).
- Every row and standalone test of section 5 passes and was seen failing first.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
- No `#` comment; the two docstrings state the contracts of sections 3 and 4 only.

---

### Task 1: `CardShapeError`

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py:36-37` (insert the new class right after `DependencyCycleError`)
- Test: `tests/modules/runs/domain/test_errors.py` (import list at l. 7-39; new test after `test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message`, l. 77-82)

**Interfaces:**
- Consumes: nothing.
- Produces: `class CardShapeError(ValueError)` in `unlit.modules.runs.domain.errors`; constructed as `CardShapeError(message: str)`; `str(error) == message`; no extra attributes.

- [ ] **Step 1: Write the failing test**

In `tests/modules/runs/domain/test_errors.py`, add `CardShapeError,` to the sorted import list from `unlit.modules.runs.domain.errors`, between `BoardLogExistsError,` and `CardStatusError,`:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BaseFailed,
    BoardError,
    BoardLockError,
    BoardLogExistsError,
    CardShapeError,
    CardStatusError,
    CensusOrderError,
```

(the rest of the list is unchanged). Then, directly after `test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message` (ends at l. 82), add, separated by two blank lines on each side:

```python
def test_a_card_shape_refusal_is_a_value_error_carrying_its_message():
    error = CardShapeError(
        'card shape: milestone "M" (m1) has 1 problem(s) — story "S" (s1) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again"
    )

    assert (str(error), isinstance(error, ValueError)) == (
        'card shape: milestone "M" (m1) has 1 problem(s) — story "S" (s1) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        True,
    )
```

The `—` characters are U+2014 EM DASH.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: collection ERROR, `ImportError: cannot import name 'CardShapeError' from 'unlit.modules.runs.domain.errors'`.

- [ ] **Step 3: Write the minimal implementation**

In `unlit/modules/runs/domain/errors.py`, after

```python
class DependencyCycleError(ValueError):
    """The `blocked_by` edges among stories, or among milestone roots, form a cycle, so no order exists."""
```

insert (two blank lines before, two after, before `class BoardError`):

```python
class CardShapeError(ValueError):
    """A milestone whose cards have a shape a run would plan wrongly: a story's subtasks are not one chain, or work sits
    at the wrong depth. The message is the caller's and names every problem; `str(error)` is exactly that message."""
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runs/domain/test_errors.py -q`
Expected: all tests PASS (the new one included).

Run: `uv run ruff check unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py`
Expected: `All checks passed!`

- [ ] **Step 5: Commit**

```bash
git add unlit/modules/runs/domain/errors.py tests/modules/runs/domain/test_errors.py
git commit -m "runs: CardShapeError, the card-shape refusal"
```

---

### Task 2: `assert_card_shape`

**Files:**
- Create: `unlit/modules/runs/application/logic/assert_card_shape.py`
- Test: `tests/modules/runs/application/logic/test_assert_card_shape.py` (new)

**Interfaces:**
- Consumes:
  - `CardShapeError(message: str)` from `unlit.modules.runs.domain.errors` (Task 1).
  - `CensusOrderError` from `unlit.modules.runs.domain.errors` (exists).
  - `misplaced_cards(story: CardNode) -> list[str]` from `unlit.modules.runs.application.logic.misplaced_cards` (exists; texts `story "<title>" (<id>) has no subtask` and `card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)`; `[]` for an out-of-play story).
  - `unchained_subtasks(story: CardNode) -> list[str]` from `unlit.modules.runs.application.logic.unchained_subtasks` (exists; text `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id before>), the subtask before it`; `[]` for an out-of-play or finished story or one whose live subtasks are all finished; raises `CensusOrderError` on a cycle among a judged story's live subtasks).
  - `CardNode` from `unlit.modules.runs.domain.published` (fields `id`, `title`, `status`, `blocked_by`, `created_at`, `children`).
  - Test builders from `tests.modules.runs.builders`: `an_id(n: int) -> str` (`an_id(1) == "10000000-0000-4000-8000-000000000000"`), `a_card_node(n: int, title: str, **extra) -> CardNode` (status `todo`, `blocked_by=[]`, `created_at=f"2026-01-0{n}T00:00:00Z"`, `children=[]`, overridden by `extra`), `a_card(id: str, status="todo", children=None) -> CardNode` (title `card <id>`).
- Produces: `assert_card_shape(milestone: CardNode, only: str | None = None) -> None` in `unlit.modules.runs.application.logic.assert_card_shape` (05.1.3.2 calls it).

- [ ] **Step 1: Write the failing test file**

Create `tests/modules/runs/application/logic/test_assert_card_shape.py` with exactly:

```python
import pytest

from tests.modules.runs.builders import a_card, a_card_node, an_id
from unlit.modules.runs.application.logic.assert_card_shape import assert_card_shape
from unlit.modules.runs.domain.errors import CardShapeError, CensusOrderError
from unlit.modules.runs.domain.published import CardNode

MILESTONE_TITLE = "Milestone: card shape"


def a_milestone(*stories: CardNode, status: str = "todo", title: str = MILESTONE_TITLE) -> CardNode:
    return a_card_node(1, title, status=status, children=list(stories))


def a_story(n: int, *subtasks: CardNode, **extra: object) -> CardNode:
    return a_card_node(n, f"story {n}", children=list(subtasks), **extra)


def a_subtask(n: int, **extra: object) -> CardNode:
    return a_card_node(n, f"subtask {n}", **extra)


def a_deep_card(n: int, **extra: object) -> CardNode:
    return a_card_node(n, f"card {n}", **extra)


def no_subtask(story: int) -> str:
    return f'story "story {story}" ({an_id(story)}) has no subtask'


def sits_under(card: int, subtask: int) -> str:
    return f'card "card {card}" ({an_id(card)}) sits under subtask "subtask {subtask}" ({an_id(subtask)})'


def unchained(subtask: int, before: int, story: int) -> str:
    return (
        f'subtask "subtask {subtask}" ({an_id(subtask)}) of story "story {story}" ({an_id(story)}) '
        f'is not blocked by "subtask {before}" ({an_id(before)}), the subtask before it'
    )


def refusal(*problems: str) -> str:
    return (
        f'card shape: milestone "{MILESTONE_TITLE}" ({an_id(1)}) has {len(problems)} problem(s) — '
        + "; ".join(problems)
        + " — a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
    )


@pytest.mark.parametrize("milestone, only", [
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done"), a_subtask(4, blocked_by=[an_id(3)]), a_subtask(5, blocked_by=[an_id(4)]))),
        None,
        id="a well-shaped milestone raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), a_story(4, a_subtask(5), a_subtask(6, blocked_by=[an_id(5)]))),
        None,
        id="a milestone of well-shaped stories raises nothing",
    ),
    pytest.param(
        a_milestone(),
        None,
        id="a milestone with no story raises nothing",
    ),
    pytest.param(
        a_card("r"),
        None,
        id="a root with no children raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), a_story(4)),
        an_id(2),
        id="only the named story is judged, a misshapen sibling raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        an_id(9),
        id="an only that names no story raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        an_id(1),
        id="an only that names the milestone raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4))),
        an_id(4),
        id="an only that names a subtask raises nothing",
    ),
    pytest.param(
        a_milestone(
            a_story(2, status="canceled"),
            a_story(3, a_subtask(4, children=[a_deep_card(6)]), a_subtask(5), status="archived"),
        ),
        None,
        id="out-of-play stories are skipped",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done"), a_subtask(4, status="done"), status="done")),
        None,
        id="a finished story's unchained subtasks raise nothing",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3), blocked_by=[an_id(4)]),
            a_story(4, a_subtask(5), blocked_by=[an_id(2)]),
        ),
        None,
        id="a cycle among the stories raises nothing here",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3, blocked_by=[an_id(4)]), a_subtask(4, blocked_by=[an_id(3)]), status="canceled"),
        ),
        None,
        id="a cycle in an out-of-play story raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3)), status="done"),
        None,
        id="a finished milestone of well-shaped stories raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2)),
        "",
        id="an empty only names no story and raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, status="Canceled"), a_story(3, a_subtask(4), a_subtask(5), status="ARCHIVED")),
        None,
        id="out-of-play stories are skipped whatever the case of their status",
    ),
    pytest.param(
        a_milestone(
            a_story(2, a_subtask(3)),
            a_story(4, a_subtask(5, blocked_by=[an_id(6)]), a_subtask(6, blocked_by=[an_id(5)])),
        ),
        an_id(2),
        id="a cycle in a story that only does not name raises nothing",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), status="canceled"), a_story(5, a_subtask(6))),
        an_id(2),
        id="an only that names an out-of-play story raises nothing",
    ),
])
def test_assert_card_shape_raises_nothing(milestone, only):
    assert assert_card_shape(milestone, only) is None


@pytest.mark.parametrize("milestone, only, message", [
    pytest.param(
        a_milestone(a_story(2)),
        None,
        'card shape: milestone "Milestone: card shape" (10000000-0000-4000-8000-000000000000) has 1 problem(s) — '
        'story "story 2" (20000000-0000-4000-8000-000000000000) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        id="one problem gives the whole message with a count of 1",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), a_subtask(5))),
        None,
        refusal(unchained(4, 3, 2), unchained(5, 4, 2)),
        id="two unchained subtasks are counted and joined",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, children=[a_deep_card(5)]), a_subtask(4))),
        None,
        refusal(sits_under(5, 3), unchained(4, 3, 2)),
        id="a story's depth problems come before its chain problems",
    ),
    pytest.param(
        a_milestone(a_story(5), a_story(2, a_subtask(3), a_subtask(4), blocked_by=[an_id(5)])),
        None,
        refusal(no_subtask(5), unchained(4, 3, 2)),
        id="problems follow the stories' tree order",
    ),
    pytest.param(
        a_milestone(a_story(5, blocked_by=[an_id(2)]), a_story(2, a_subtask(3), a_subtask(4))),
        None,
        refusal(no_subtask(5), unchained(4, 3, 2)),
        id="the stories are not reordered by their blocked_by or creation",
    ),
    pytest.param(
        a_milestone(
            a_story(2),
            a_story(3, a_subtask(4)),
            a_story(5, a_subtask(6, children=[a_deep_card(8)]), a_subtask(7)),
        ),
        None,
        refusal(no_subtask(2), sits_under(8, 6), unchained(7, 6, 5)),
        id="every problem of the milestone is in the one message",
    ),
    pytest.param(
        a_milestone(a_story(2), a_story(3, a_subtask(4), a_subtask(5))),
        an_id(3),
        refusal(unchained(5, 4, 3)),
        id="only the named story's problems are reported",
    ),
    pytest.param(
        a_milestone(a_story(2), status="canceled"),
        None,
        refusal(no_subtask(2)),
        id="the milestone's own status is not read",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3), a_subtask(4), status="canceled"), a_story(5)),
        None,
        refusal(no_subtask(5)),
        id="an out-of-play story adds nothing to the count",
    ),
    pytest.param(
        a_milestone(a_story(2), title='CSV "export"'),
        None,
        'card shape: milestone "CSV "export"" (10000000-0000-4000-8000-000000000000) has 1 problem(s) — '
        'story "story 2" (20000000-0000-4000-8000-000000000000) has no subtask — a run drives the subtasks of a story, '
        "in the one order their blocked_by edges give; fix the board and run again",
        id="the milestone's title is quoted as given",
    ),
    pytest.param(
        a_milestone(a_story(2, a_subtask(3, status="done", children=[a_deep_card(4)]), status="done")),
        None,
        refusal(sits_under(4, 3)),
        id="an open card under a finished story's subtask is still reported",
    ),
])
def test_assert_card_shape_refuses(milestone, only, message):
    with pytest.raises(CardShapeError) as refused:
        assert_card_shape(milestone, only)
    assert str(refused.value) == message


def test_a_cycle_among_a_storys_subtasks_raises_census_order_error():
    milestone = a_milestone(a_story(2, a_subtask(3, blocked_by=[an_id(4)]), a_subtask(4, blocked_by=[an_id(3)])))
    with pytest.raises(CensusOrderError) as refused:
        assert_card_shape(milestone)
    assert refused.type is CensusOrderError


def test_a_cycle_wins_over_the_problems_of_an_earlier_story():
    milestone = a_milestone(
        a_story(2),
        a_story(3, a_subtask(4, blocked_by=[an_id(5)]), a_subtask(5, blocked_by=[an_id(4)])),
    )
    with pytest.raises(CensusOrderError) as refused:
        assert_card_shape(milestone)
    assert refused.type is CensusOrderError


def test_the_milestone_given_is_not_changed():
    milestone = a_milestone(
        a_story(5, a_subtask(6, children=[a_deep_card(8)]), a_subtask(7)),
        a_story(2),
    )
    before = milestone.model_copy(deep=True)
    with pytest.raises(CardShapeError):
        assert_card_shape(milestone)
    assert milestone == before
    assert [story.id for story in milestone.children] == [an_id(5), an_id(2)]
```

Notes for the engineer:
- Every `—` in the file is U+2014 EM DASH; copy them, do not type a hyphen.
- The expected problem strings come from the test's own helpers (`no_subtask`, `sits_under`, `unchained`), which format a node's number into the fixed texts of the two rules. Never compute an expected string by calling `misplaced_cards` or `unchained_subtasks`.
- The two rows written as one literal string ("one problem gives the whole message with a count of 1" and "the milestone's title is quoted as given") pin the whole text independently of `refusal`, so a mistake shared by the helper and the code cannot hide.
- All ids in one tree are distinct single digits; `an_id(9)` is used only as an id that is no card's.
- Why some rows are built the way they are: in "problems follow the stories' tree order" and "the stories are not reordered by their blocked_by or creation", story 5 is listed first but created later than story 2 (and in the second row also blocked by story 2), so any sort by `created_at` or by `blocked_by` would put story 2's problem first and fail the row.

- [ ] **Step 2: Run the test file to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_assert_card_shape.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.assert_card_shape'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/assert_card_shape.py` with exactly:

```python
from unlit.modules.runs.application.logic.misplaced_cards import misplaced_cards
from unlit.modules.runs.application.logic.unchained_subtasks import unchained_subtasks
from unlit.modules.runs.domain.errors import CardShapeError
from unlit.modules.runs.domain.published import CardNode


def assert_card_shape(milestone: CardNode, only: str | None = None) -> None:
    """Refuse a milestone whose stories have a shape a run would plan wrongly.

    The stories are `milestone.children` in the order given; when `only` is not `None`, only the child whose id is
    `only` is judged, and an `only` that names no child judges nothing. Each judged story answers its depth-rule
    problems (`misplaced_cards`) and then its chain-rule problems (`unchained_subtasks`), story after story. When there
    is at least one, `CardShapeError` is raised with exactly
    `card shape: milestone "<title>" (<id>) has <n> problem(s) — <problem>; <problem> — a run drives the subtasks of a
    story, in the one order their blocked_by edges give; fix the board and run again`, on one line, the title and id
    as the milestone carries them and `<n>` the count of all problems. Returns `None` otherwise. The milestone's own
    status is not read.

    A cycle among the live subtasks of a judged story raises `CensusOrderError` unchanged, whatever problems were found
    before it. The milestone and the nodes under it are not changed.
    """
    problems: list[str] = []
    for story in milestone.children:
        if only is None or story.id == only:
            problems.extend(misplaced_cards(story))
            problems.extend(unchained_subtasks(story))
    if problems:
        joined = "; ".join(problems)
        raise CardShapeError(
            f'card shape: milestone "{milestone.title}" ({milestone.id}) has {len(problems)} problem(s) — {joined} — '
            "a run drives the subtasks of a story, in the one order their blocked_by edges give; fix the board and run again"
        )
```

Why the loop is written this way: `only is None` (not `not only`) keeps an empty-string `only` from judging every story; `unchained_subtasks` is called only for a judged story, so a cycle in a story `only` does not name raises nothing; the rules run story by story, so a cycle propagates as soon as its story is reached, unwrapped.

- [ ] **Step 4: Run the test file to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_assert_card_shape.py -q`
Expected: `31 passed` (17 rows of Table A, 11 rows of Table B, 3 standalone tests).

- [ ] **Step 5: Run the three gates**

Run: `timeout 600 uv run pytest -q`
Expected: all pass, none skipped or xfailed that were not before.

Run: `uv run ruff check`
Expected: `All checks passed!`

Run: `uv run xarch check --strict`
Expected: no violation and no `strict:` finding. If it reports anything, fix the code by its `fix:` line; never loosen the profile.

Run: `grep -n "#" unlit/modules/runs/application/logic/assert_card_shape.py tests/modules/runs/application/logic/test_assert_card_shape.py`
Expected: no output (no `#` comments).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/assert_card_shape.py tests/modules/runs/application/logic/test_assert_card_shape.py
git commit -m "runs: assert_card_shape, the card-shape check over a milestone's stories"
```

---

## Self-review against the spec

| Spec | Where |
|---|---|
| §3 `CardShapeError(ValueError)`, plain subclass after `DependencyCycleError`, contract docstring | Task 1 |
| §4 signature, returns `None`, raises `CardShapeError`, pure | Task 2 Step 3 |
| §4.1.1 stories in list order, not re-sorted | Table B "problems follow the stories' tree order", "the stories are not reordered by their blocked_by or creation"; Table A "a cycle among the stories raises nothing here" |
| §4.1.2 `only`: named story only; unknown id, milestone id, subtask id judge nothing | Table A rows 5–8, "an empty only …"; Table B "only the named story's problems are reported" |
| §4.1.3 milestone status not read | Table A "a finished milestone …"; Table B "the milestone's own status is not read" |
| §4.1.4 out-of-play stories not filtered here, rules answer `[]` | Table A "out-of-play stories are skipped" (and the any-case row); Table B "an out-of-play story adds nothing to the count" |
| §4.2 depth before chain, story after story | Table B "a story's depth problems come before its chain problems", "every problem of the milestone is in the one message" |
| §4.2 cycle propagates unwrapped, wins over earlier problems; unjudged cycle raises nothing | the two cycle standalone tests; Table A "a cycle in an out-of-play story …", "a cycle in a story that only does not name …" |
| §4.3 exact message, `problem(s)` at n=1, `; ` join, em dashes, title unescaped | Table B rows 1 and 10 (whole literals), the `refusal` rows |
| §5.1 test in `test_errors.py`, sorted import | Task 1 Step 1 |
| §5.2 Table A (A1–A13), Table B (B1–B10), three standalone tests | Task 2 Step 1 (A1–A13 are the first 13 rows of Table A, B1–B10 the first 10 of Table B; the extra rows are the Review Focus) |
| §5.3 order of work, RED before GREEN | Task 1 Steps 1–4, Task 2 Steps 1–4 |
| §7 only four files; gates green; no `#` comments | Global Constraints; Task 2 Step 5 |

<!-- task-pipeline: validated -->
