# 05.1.3.1 runs: the card-shape check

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
