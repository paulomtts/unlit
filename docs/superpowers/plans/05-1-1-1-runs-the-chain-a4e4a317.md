# runs: the chain rule

Card `a4e4a317` (05.1.1.1), the only subtask of story S1 "The chain rule" (`df81bd8b`) of milestone M05.1.
Parent design: `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md` (below, "the design"). Its
section 3.1 (lines 43-66) is the authority for every case here; where this spec and the design disagree, the design
wins. The card and the design agree: no disagreement was found.

## 1. What it delivers

One pure function, called by nothing yet (card 05.1.3.1 calls it):

```
unchained_subtasks(story: CardNode) -> list[str]
```

in `unlit/modules/runs/application/logic/unchained_subtasks.py`. Given one story's node of the board's tree, it answers
the story's problems under the chain rule, each as the one line the design pins, in chain order; `[]` when there is
none. It reads nothing, writes nothing, reads no clock and changes nothing it is given.

## 2. Inherited constraints

- Words: **out of play** is `canceled` or `archived`, **finished** is `done` or `merged`, **open** is anything else,
  in any case; a story's **live** subtasks are its children that are not out of play (design §3, lines 38-41). The
  existing `is_out_of_play` and `is_finished` (`runs/application/logic/card_status.py`) decide these; they are reused,
  not redone. So `todo`, `blocked`, `in_progress` and any unknown status are open.
- The rule is a pure function of the story's node (design §3, lines 40-41). An out-of-play story is never judged, and
  nothing under it (line 41).
- Order is `order_siblings`' order (design §3.1, line 46), and `order_siblings` is reused unchanged
  (`runs/application/logic/order_siblings.py:5`). A cycle stays `CensusOrderError`, raised as `order_siblings` raises
  it (line 60).
- The problem text is pinned (design §3.1, lines 62-66).
- The test is in the unit tier at `tests/modules/runs/application/logic/test_unchained_subtasks.py`, every bullet of
  §3.1 a row, the text pinned (design §7, line 165).
- `CardNode` (`runs/domain/published.py:54`) is the input type; it is not changed.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (`CLAUDE.md`, "Rules for every card").
- Placement by the profile: `uv run xarch where <path>` before each new file. Explored: `application/logic/` of
  `runs` allows imports of its own `logic/` and `domain/` and the kernel, no I/O, no clock, functions only.
- Tests follow `docs/project/testing.md`: tables are `pytest.param` rows with an `id` sentence stating the outcome and a
  body with no `if`, `match`, `try`, `for` or `while` (§5.2, lines 188-205); a standalone test is named for its outcome
  (§8.2, lines 341-350); no private names, nothing skipped or xfailed, no wall clock.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone.

## 3. Behavior

### 3.1 When a story is judged

The story is judged only when **all** of these hold (design §3.1, lines 45 and 58-59):

1. the story is not out of play;
2. the story is not finished;
3. at least one of its live subtasks is open.

Otherwise the answer is `[]`, and it is decided **before** any ordering: a story that is not judged answers `[]`
however its subtasks are linked, a cycle among them included. A story with no children, or with only out-of-play
children, answers `[]` (that shape is the depth rule's, card 05.1.2.1; design §3.1, line 50).

### 3.2 The rule

For a judged story:

1. Take its live subtasks (finished ones included; out-of-play ones dropped) and order them with `order_siblings`.
   A `CensusOrderError` from it propagates unchanged; nothing is caught or rewrapped.
2. For each subtask after the first, compare it with the one just before it in that order. If the one before's id is
   not in the subtask's `blocked_by`, that subtask is one problem.
3. Problems come in chain order, one line each.

Consequences the tests pin (design §3.1, lines 50-57):

- One live subtask: `[]`. A chain (each blocked by the one before): `[]`.
- An extra edge does not matter: the third blocked by the first and the second is still `[]`.
- Two live subtasks with no edge: one problem, naming the later one (by `order_siblings`, so by `created_at` then id)
  and the one before it. Four independent subtasks: three problems, for the second, third and fourth.
- A finished subtask takes part: a `done` first subtask that the open second does not name makes the second a problem.
- Only a live sibling is a link. A blocker outside the story (another story's card, an unknown id) or an out-of-play
  sibling counts for nothing: a subtask blocked only by such a card is a problem unless it is first.
- A chain whose middle card is canceled: the card after the canceled one is a problem, naming the card before the
  canceled one, until it is blocked by that card.

### 3.3 The text

Exactly, with full ids and titles as the nodes give them, no trailing punctuation:

```
subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id before>), the subtask before it
```

### 3.4 What it does not do

- It does not change the story: its fields, its `children` list and the order of that list, and every child's fields
  (`blocked_by` included) are the same after the call.
- It raises nothing of its own. The only error that leaves it is `order_siblings`' `CensusOrderError`.

## 4. Error paths

| Input | Outcome |
|---|---|
| A judged story whose live subtasks form a cycle (two blocking each other, or one blocking itself) | `CensusOrderError`, the error `order_siblings` raises (its message starts `census:` and says `could not be ordered`) |
| The same cycle in a story that is out of play, finished, or whose live subtasks are all finished | `[]`, no error |
| A cycle that passes through an out-of-play sibling only | no error: that sibling is dropped before ordering, so the cycle is gone; the rest is judged as usual |

## 5. Tests

All in `tests/modules/runs/application/logic/test_unchained_subtasks.py`, **unit tier**: the subject is a pure rule
with no I/O and no ports, so it is tested by calling it on hand-built `CardNode` trees, with no fakes (testing.md, §5.3;
design §7, line 165). Builders: `a_card_node(n, title, **extra)` and `an_id(n)` from `tests/modules/runs/builders.py`
(their `created_at` is `2026-01-0<n>`, so `n` stays in 1-9 or `created_at` is passed).

One table, `test_unchained_subtasks(story, then)`, `then` the whole list of strings compared with `==`. Rows (ids are
the outcome sentences, wording may be tightened):

| Row id | Story | `then` |
|---|---|---|
| a canceled story is not judged | `canceled` story, two unlinked open subtasks | `[]` |
| an archived story is not judged | `archived` story, two unlinked open subtasks | `[]` |
| a finished story is not judged | `done` story, two unlinked subtasks | `[]` |
| a story whose live subtasks are all finished is not judged | open story, two unlinked subtasks (`done`, `merged`) and one unlinked `canceled` one | `[]` |
| a story with no subtask answers nothing here | open story, no children | `[]` |
| a story with only out-of-play subtasks answers nothing here | open story, two unlinked `canceled` subtasks | `[]` |
| one subtask alone passes | one open subtask | `[]` |
| a chain passes | three, each blocked by the one before | `[]` |
| an extra edge is fine | third blocked by the first and the second | `[]` |
| two unlinked subtasks name the later and the one before it | two open, no edge | one problem for the second |
| the order is order_siblings', not the list's | two unlinked, listed newest first | one problem naming the later-created as unchained |
| four independent subtasks give three problems in order | four open, no edges | three problems: 2nd, 3rd, 4th |
| a done first subtask still takes part | first `done`, second open and not blocked by it | one problem for the second |
| a blocker outside the story is not a link | second blocked only by an id not in the story | one problem for the second |
| a canceled sibling is not a link | three children; the open one blocked only by a canceled sibling, after a live first | one problem for the open one, naming the live first |
| a first subtask blocked from outside is fine | the first (in order) blocked by an outside id, the second blocked by the first | `[]` |
| canceling the middle of a chain unchains the card after it | a→b→c, b `canceled` | one problem: c, naming a |
| the card after a canceled middle passes once it names the card before | as above, c also blocked by a | `[]` |
| a cycle in a story that is not judged raises nothing | `done` story whose two subtasks block each other | `[]` |
| a cycle through a canceled sibling only raises nothing | open story; a blocked by canceled x, x blocked by a; b blocked by a | `[]` |
| statuses are read in any case | story `Done`, two unlinked subtasks | `[]` |

At least one row pins a full string literally (titles and ids written out), not only through a helper, so the exact
text of design §3.1, line 65, is visible in the test file.

Standalone tests beside the table (testing.md §5.2, line 205; §8.2), each named for its outcome:

- `test_a_cycle_among_live_subtasks_raises_census_order_error`: two open subtasks blocking each other;
  `pytest.raises(CensusOrderError, match="could not be ordered")`.
- `test_a_self_blocked_subtask_raises_census_order_error` (may be a second case of the one above if it stays
  branch-free).
- `test_the_story_given_is_not_changed`: an unchained story whose children are listed out of chain order; a deep copy
  is taken before (`story.model_copy(deep=True)`); after the call the story equals the copy and its `children` ids are
  in the same order as before.

Written first, run, seen to fail on the missing module (an `ImportError`/`ModuleNotFoundError` for
`unlit.modules.runs.application.logic.unchained_subtasks`), then the function is written and the file passes.

## 6. Out of scope

- The depth rule (`misplaced_cards`), card 05.1.2.1: a story with no subtask, a card below a subtask. Here such a story
  is simply `[]`, and grandchildren are not looked at.
- `CardShapeError`, `assert_card_shape`, the message that joins problems, story selection with `only`, card 05.1.3.1.
- Any service, preflight, dry run, replay, deviation section or doc, cards 05.1.3.2 to 05.1.3.4.
- Cross-story blockers refused for themselves, `run --card`, any check at `add` or `block` time, a `check` command
  (design §9, lines 206-216).
- No existing file changes: no edit to `order_siblings`, `card_status`, `CardNode`, the builders, `__init__` files,
  the profile, or any other test. No change to the envelope, exit codes, events or store.

## 7. Files

| Action | Path | Responsibility |
|---|---|---|
| Create | `unlit/modules/runs/application/logic/unchained_subtasks.py` | the function, one docstring stating sections 3.1-3.4 as a contract |
| Create | `tests/modules/runs/application/logic/test_unchained_subtasks.py` | the table and the standalone tests of section 5 |

One task for the planner: test file first (red), then the module (green), then the three gates. `xarch check --strict`
does not flag the function as dead code: the profile's `dead-code` rule needs only that it is tested
(`architecture/unlit/unlit.yaml:387`, `untested: true`), which the unit test satisfies.

## 8. Review focus

The cases most likely to be got wrong, each pinned by a row above:

1. Ordering before the "is it judged" check, so a finished story with a cycle raises instead of answering `[]`.
2. Ordering all children instead of the live ones, so a canceled sibling becomes a link or a cycle through it raises.
3. Dropping finished subtasks from the chain, so a `done` first subtask that is not named goes unreported.
4. Comparing with list order or any earlier subtask instead of the one immediately before in `order_siblings`' order.
5. A text that differs by a quote, a comma, a short id or the story's id in place of the subtask's.

---

# runs: the chain rule (`unchained_subtasks`) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure function `unchained_subtasks(story: CardNode) -> list[str]` that reports, in chain order, every live subtask of a judged story that is not blocked by the subtask just before it.

**Architecture:** One new file in `unlit/modules/runs/application/logic/` (pure functions, no I/O, no clock) that reuses `is_out_of_play` / `is_finished` from `card_status.py` and `order_siblings` from `order_siblings.py` unchanged. One new unit-tier test file holding one `pytest.param` table plus three standalone tests. Nothing else changes.

**Tech Stack:** Python 3.13, pydantic (`CardNode`), pytest, ruff, xarch; run everything through `uv run`.

**Spec:** `docs/superpowers/specs/05-1-1-1-runs-the-chain-a4e4a317.md` (reproduced in full above this line). Parent design: `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md` §3.1.

## Global Constraints

- The function lives at `unlit/modules/runs/application/logic/unchained_subtasks.py`, signature exactly `unchained_subtasks(story: CardNode) -> list[str]`.
- The test lives at `tests/modules/runs/application/logic/test_unchained_subtasks.py`, unit tier, no fakes, no ports.
- Problem text, exactly, no trailing punctuation: `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id before>), the subtask before it`
- Reuse `is_out_of_play`, `is_finished` (`unlit/modules/runs/application/logic/card_status.py`) and `order_siblings` (`unlit/modules/runs/application/logic/order_siblings.py`); do not edit them.
- `CensusOrderError` from `order_siblings` propagates unchanged; the function raises nothing of its own.
- The "is it judged" decision is made before any ordering.
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` excepted). Docstrings state the contract only.
- Table rows are `pytest.param(..., id="<outcome sentence>")`; test bodies have no `if`, `match`, `try`, `for`, `while`. Standalone tests are named for their outcome. No private names, nothing skipped or xfailed, no wall clock.
- No existing file changes: not `order_siblings`, `card_status`, `CardNode`, `tests/modules/runs/builders.py`, any `__init__.py`, the profile, or any other test.
- Gates, all green: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Never loosen a gate, guard or test.

## Review Focus

Inputs the spec implies but does not list as rows; each gets an extra row in Task 1's table:

1. A subtask blocked by an earlier subtask but not by the one immediately before it (a→b, c blocked only by a): c must be reported naming b, not passed because some earlier card is named.
2. A story or subtask with a status outside the known vocabulary (`in_review`, `someday`): it is open, so the story is judged and problems are reported.
3. A subtask with no `created_at`: `order_siblings` puts it first (`""` sorts first), and the problem names follow that order, not list order.
4. A subtask whose `blocked_by` repeats the blocker id: still a link, answer `[]`.
5. A subtask that itself has children (a grandchild): grandchildren are not looked at, so an unlinked grandchild produces no problem (that shape is the depth rule's, card 05.1.2.1).

---

## File Structure

| Action | Path | Responsibility |
|---|---|---|
| Create | `unlit/modules/runs/application/logic/unchained_subtasks.py` | the rule, one function, docstring = spec §3.1-§3.4 as contract |
| Create | `tests/modules/runs/application/logic/test_unchained_subtasks.py` | the table of spec §5 (plus Review Focus rows) and three standalone tests |

Placement was checked with `uv run xarch where` for both paths: `application/logic/` of `runs` may import its own `application/logic/` and `domain/` and the kernel; the test is unit tier and may import from `tests/modules/runs/` only for test code.

---

### Task 1: `unchained_subtasks`, test first

**Files:**
- Create: `tests/modules/runs/application/logic/test_unchained_subtasks.py`
- Create: `unlit/modules/runs/application/logic/unchained_subtasks.py`

**Interfaces:**
- Consumes (existing, unchanged):
  - `unlit.modules.runs.application.logic.card_status.is_finished(status: str | None) -> bool` — `done`/`merged`, any case.
  - `unlit.modules.runs.application.logic.card_status.is_out_of_play(status: str | None) -> bool` — `canceled`/`archived`, any case.
  - `unlit.modules.runs.application.logic.order_siblings.order_siblings(cards: list[CardNode] | None) -> list[CardNode]` — Kahn order by in-set `blocked_by` edges, ties by `created_at or ""` then id; raises `CensusOrderError` on a cycle (message contains `could not be ordered`).
  - `unlit.modules.runs.domain.published.CardNode` — fields `id`, `title`, `status`, `description`, `blocked_by: list[str]`, `created_at: str | None`, `children: list[CardNode]`.
  - `unlit.modules.runs.domain.errors.CensusOrderError(ValueError)`.
  - `tests.modules.runs.builders.an_id(n: int) -> str` — `f"{n}0000000-0000-4000-8000-000000000000"`, e.g. `an_id(2) == "20000000-0000-4000-8000-000000000000"`.
  - `tests.modules.runs.builders.a_card_node(n: int, title: str, **extra) -> CardNode` — id `an_id(n)`, status `todo`, `created_at` `2026-01-0{n}T00:00:00Z`, no blockers, no children; `extra` overrides any field.
- Produces: `unlit.modules.runs.application.logic.unchained_subtasks.unchained_subtasks(story: CardNode) -> list[str]` (card 05.1.3.1 will call it).

- [ ] **Step 1: Check placement of both new files**

Run:
```bash
uv run xarch where unlit/modules/runs/application/logic/unchained_subtasks.py
uv run xarch where tests/modules/runs/application/logic/test_unchained_subtasks.py
```
Expected: the first reports `part: application/logic/ in module 'runs'`, the second `kind: test, unit tier`.

- [ ] **Step 2: Write the failing test file**

Create `tests/modules/runs/application/logic/test_unchained_subtasks.py` with exactly this content:

```python
import pytest

from tests.modules.runs.builders import a_card_node, an_id
from unlit.modules.runs.application.logic.unchained_subtasks import unchained_subtasks
from unlit.modules.runs.domain.errors import CensusOrderError
from unlit.modules.runs.domain.published import CardNode

STORY_TITLE = "Story: chain"
TITLES = {1: "read the rows", 2: "write the rows", 3: "quote the fields", 4: "document it"}


def a_story(*children: CardNode, status: str = "todo") -> CardNode:
    return a_card_node(9, STORY_TITLE, status=status, children=list(children))


def a_subtask(n: int, **extra: object) -> CardNode:
    return a_card_node(n, TITLES[n], **extra)


def unchained(n: int, before: int) -> str:
    return (
        f'subtask "{TITLES[n]}" ({an_id(n)}) of story "{STORY_TITLE}" ({an_id(9)}) '
        f'is not blocked by "{TITLES[before]}" ({an_id(before)}), the subtask before it'
    )


@pytest.mark.parametrize("story, then", [
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="canceled"),
        [],
        id="a canceled story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="archived"),
        [],
        id="an archived story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="done"),
        [],
        id="a finished story is not judged",
    ),
    pytest.param(
        a_story(a_subtask(1, status="done"), a_subtask(2, status="merged"), a_subtask(3, status="canceled")),
        [],
        id="a story whose live subtasks are all finished is not judged",
    ),
    pytest.param(
        a_story(),
        [],
        id="a story with no subtask answers nothing here",
    ),
    pytest.param(
        a_story(a_subtask(1, status="canceled"), a_subtask(2, status="canceled")),
        [],
        id="a story with only out-of-play subtasks answers nothing here",
    ),
    pytest.param(
        a_story(a_subtask(1)),
        [],
        id="one subtask alone passes",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(2)])),
        [],
        id="a chain passes",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(1), an_id(2)])),
        [],
        id="an extra edge is fine",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2)),
        [
            'subtask "write the rows" (20000000-0000-4000-8000-000000000000) of story "Story: chain" '
            '(90000000-0000-4000-8000-000000000000) is not blocked by "read the rows" '
            '(10000000-0000-4000-8000-000000000000), the subtask before it',
        ],
        id="two unlinked subtasks name the later and the one before it",
    ),
    pytest.param(
        a_story(a_subtask(2), a_subtask(1)),
        [unchained(2, 1)],
        id="the order is order_siblings', not the list's",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), a_subtask(3), a_subtask(4)),
        [unchained(2, 1), unchained(3, 2), unchained(4, 3)],
        id="four independent subtasks give three problems in order",
    ),
    pytest.param(
        a_story(a_subtask(1, status="done"), a_subtask(2)),
        [unchained(2, 1)],
        id="a done first subtask still takes part",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(7)])),
        [unchained(2, 1)],
        id="a blocker outside the story is not a link",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, status="canceled"), a_subtask(3, blocked_by=[an_id(2)])),
        [unchained(3, 1)],
        id="a canceled sibling is not a link",
    ),
    pytest.param(
        a_story(a_subtask(1, blocked_by=[an_id(7)]), a_subtask(2, blocked_by=[an_id(1)])),
        [],
        id="a first subtask blocked from outside is fine",
    ),
    pytest.param(
        a_story(
            a_subtask(1),
            a_subtask(2, status="canceled", blocked_by=[an_id(1)]),
            a_subtask(3, blocked_by=[an_id(2)]),
        ),
        [unchained(3, 1)],
        id="canceling the middle of a chain unchains the card after it",
    ),
    pytest.param(
        a_story(
            a_subtask(1),
            a_subtask(2, status="canceled", blocked_by=[an_id(1)]),
            a_subtask(3, blocked_by=[an_id(2), an_id(1)]),
        ),
        [],
        id="the card after a canceled middle passes once it names the card before",
    ),
    pytest.param(
        a_story(a_subtask(1, blocked_by=[an_id(2)]), a_subtask(2, blocked_by=[an_id(1)]), status="done"),
        [],
        id="a cycle in a story that is not judged raises nothing",
    ),
    pytest.param(
        a_story(
            a_subtask(1, blocked_by=[an_id(3)]),
            a_subtask(2, blocked_by=[an_id(1)]),
            a_subtask(3, status="canceled", blocked_by=[an_id(1)]),
        ),
        [],
        id="a cycle through a canceled sibling only raises nothing",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2), status="Done"),
        [],
        id="statuses are read in any case",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1)]), a_subtask(3, blocked_by=[an_id(1)])),
        [unchained(3, 2)],
        id="a subtask blocked by an earlier one but not the one just before is unchained",
    ),
    pytest.param(
        a_story(a_subtask(1, status="someday"), a_subtask(2, status="someday"), status="in_review"),
        [unchained(2, 1)],
        id="an unknown status is open so the story is judged",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, created_at=None)),
        [unchained(1, 2)],
        id="a subtask with no created_at comes first in the chain",
    ),
    pytest.param(
        a_story(a_subtask(1), a_subtask(2, blocked_by=[an_id(1), an_id(1)])),
        [],
        id="a repeated blocker id is still a link",
    ),
    pytest.param(
        a_story(
            a_subtask(1, children=[a_card_node(5, "a grandchild"), a_card_node(6, "another grandchild")]),
            a_subtask(2, blocked_by=[an_id(1)]),
        ),
        [],
        id="grandchildren are not looked at",
    ),
])
def test_unchained_subtasks(story, then):
    assert unchained_subtasks(story) == then


def test_a_cycle_among_live_subtasks_raises_census_order_error():
    story = a_story(a_subtask(1, blocked_by=[an_id(2)]), a_subtask(2, blocked_by=[an_id(1)]))
    with pytest.raises(CensusOrderError, match="could not be ordered"):
        unchained_subtasks(story)


def test_a_self_blocked_subtask_raises_census_order_error():
    story = a_story(a_subtask(1, blocked_by=[an_id(1)]))
    with pytest.raises(CensusOrderError, match="could not be ordered"):
        unchained_subtasks(story)


def test_the_story_given_is_not_changed():
    story = a_story(a_subtask(3), a_subtask(1), a_subtask(2, blocked_by=[an_id(7)]))
    before = story.model_copy(deep=True)
    problems = unchained_subtasks(story)
    assert problems == [unchained(2, 1), unchained(3, 2)]
    assert story == before
    assert [child.id for child in story.children] == [an_id(3), an_id(1), an_id(2)]
```

Notes for the engineer, so the rows are not "fixed" by mistake:
- The story is always `a_card_node(9, ...)`, so its id is `90000000-0000-4000-8000-000000000000`; `an_id(7)` is used only as an id outside the story.
- `a_card_node(n, ...)` sets `created_at` to `2026-01-0{n}`, so subtask `n` sorts before subtask `n+1` unless edges or `created_at=None` say otherwise.
- In "a cycle through a canceled sibling only raises nothing", subtask 3 is canceled and dropped before ordering, so subtask 1's blocker is outside the live set and 1 → 2 is a chain.
- In "a subtask with no created_at comes first in the chain", `created_at=None` sorts as `""`, so the chain is 2 then 1 and subtask 1 is the one reported, naming 2.
- In `test_the_story_given_is_not_changed`, the comprehension in the last line is an expression, not a `for` statement; the body has no branch or loop statement.

- [ ] **Step 3: Run the test file to see it fail**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_unchained_subtasks.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.unchained_subtasks'`.

- [ ] **Step 4: Write the module**

Create `unlit/modules/runs/application/logic/unchained_subtasks.py` with exactly this content:

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.application.logic.order_siblings import order_siblings
from unlit.modules.runs.domain.published import CardNode


def unchained_subtasks(story: CardNode) -> list[str]:
    """The story's problems under the chain rule, one line each, in chain order; `[]` when there is none.

    A subtask is live when its status is not out of play (`canceled`/`archived`, any case). The story is judged only
    when it is neither out of play nor finished (`done`/`merged`, any case) and at least one live subtask is open;
    otherwise the answer is `[]`, decided before any ordering, however the subtasks are linked, a cycle included.

    A judged story's live subtasks, finished ones included, are put in `order_siblings` order. Each subtask after the
    first whose `blocked_by` does not hold the id of the subtask just before it is one problem, written exactly as
    `subtask "<title>" (<id>) of story "<story title>" (<story id>) is not blocked by "<title before>" (<id before>),
    the subtask before it`, on one line with no trailing punctuation. Only a live sibling is a link: a blocker outside
    the story or an out-of-play sibling counts for nothing. Grandchildren are not looked at.

    The story and its children are not changed. The only error raised is `order_siblings`' `CensusOrderError`, when
    the live subtasks of a judged story form a cycle.
    """
    if is_out_of_play(story.status) or is_finished(story.status):
        return []
    live = [child for child in story.children if not is_out_of_play(child.status)]
    if all(is_finished(child.status) for child in live):
        return []
    chain = order_siblings(live)
    return [
        f'subtask "{card.title}" ({card.id}) of story "{story.title}" ({story.id}) '
        f'is not blocked by "{before.title}" ({before.id}), the subtask before it'
        for before, card in zip(chain, chain[1:])
        if before.id not in card.blocked_by
    ]
```

Why each line is there (do not put this in the file; no comments are allowed):
- `all(...)` of an empty list is `True`, so a story with no children or only out-of-play children answers `[]` without ordering.
- Both early returns come before `order_siblings`, so a cycle in a story that is not judged never raises.
- `live` drops only out-of-play children; finished ones stay in the chain.
- `zip(chain, chain[1:])` pairs each subtask with the one immediately before it in `order_siblings` order, not list order and not any earlier card.
- `order_siblings` returns a new list and touches nothing; the function only reads fields, so the story is unchanged.

- [ ] **Step 5: Run the test file to see it pass**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_unchained_subtasks.py -q`
Expected: all tests pass (26 table rows + 3 standalone = 29 passed).

- [ ] **Step 6: Run the three gates**

Run:
```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: pytest all green; ruff `All checks passed!`; xarch reports no violation and no `strict:` finding. If ruff reports import order (`I001`), run `uv run ruff check --fix` on the two new files only and re-run. If xarch reports anything, follow its `fix:` and `hint:` lines in the two new files; never edit the profile, a guard, or another test.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/unchained_subtasks.py tests/modules/runs/application/logic/test_unchained_subtasks.py
git commit -m "runs: unchained_subtasks, the chain rule over one story's subtasks

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

- §1 signature and location: Task 1 Step 4. Pure, no I/O, no clock: the module imports only `card_status`, `order_siblings`, `published`.
- §2 reuse of `is_out_of_play`, `is_finished`, `order_siblings` unchanged; `CardNode` unchanged; no comments; docstring is contract: Step 4.
- §3.1 judged only when not out of play, not finished, one open live subtask; decided before ordering: Step 4's two early returns; rows "a canceled/archived/finished story…", "…all finished…", "no subtask", "only out-of-play", "a cycle in a story that is not judged raises nothing".
- §3.2 live subtasks ordered by `order_siblings`; compare with the one just before; error propagates: rows "chain", "extra edge", "two unlinked", "order is order_siblings'", "four independent", "done first", "blocker outside", "canceled sibling", "first blocked from outside", "canceling the middle…", "…passes once it names…", "blocked by an earlier one but not the one just before"; standalone cycle tests.
- §3.3 exact text: the literal row "two unlinked subtasks name the later and the one before it" writes the whole string out.
- §3.4 no mutation, nothing of its own raised: `test_the_story_given_is_not_changed`, cycle tests.
- §4 error table: the three rows map to the two standalone cycle tests, "a cycle in a story that is not judged raises nothing", and "a cycle through a canceled sibling only raises nothing".
- §5 every listed row is present with its id (unchanged wording), plus the five Review Focus rows; three standalone tests with the named names; red step expects `ModuleNotFoundError`.
- §6 out of scope respected: two new files only.
- §8 review focus 1-5: rows "a cycle in a story that is not judged…" (1), "a canceled sibling is not a link" and "a cycle through a canceled sibling only…" (2), "a done first subtask still takes part" (3), "the order is order_siblings'…" and "blocked by an earlier one but not the one just before" (4), the literal-string row (5).
<!-- task-pipeline: validated -->
