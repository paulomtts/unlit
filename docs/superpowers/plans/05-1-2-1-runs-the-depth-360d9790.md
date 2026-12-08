# 05.1.2.1 runs: the depth rule — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the pure function `misplaced_cards(story: CardNode) -> list[str]` that lists one story's problems under the depth rule, with its unit-tier table test.

**Architecture:** One new file in `unlit/modules/runs/application/logic/` (pure, imports only `card_status` and `CardNode`) and one new unit test in `tests/modules/runs/application/logic/`. A top-level check for the story's own problem, then a depth-first pre-order walk under each live subtask that skips out-of-play subtrees and reports open cards against their own parent. No existing file changes.

**Tech Stack:** Python 3, pydantic (`CardNode`, already defined), pytest, ruff, xarch; run with `uv run`.

**Spec:** `docs/superpowers/specs/05-1-2-1-runs-the-depth-360d9790.md` (prepended in full below). The parent design is `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`.

## Global Constraints

- The function is `misplaced_cards(story: CardNode) -> list[str]` in `unlit/modules/runs/application/logic/misplaced_cards.py`; nothing calls it yet.
- The test is `tests/modules/runs/application/logic/test_misplaced_cards.py`, unit tier, no fakes.
- `application/logic/` may import only its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no library, no clock, no I/O.
- Reuse, do not edit: `card_status` (`is_finished`, `is_out_of_play`), `CardNode` (`unlit/modules/runs/domain/published.py`), `tests/modules/runs/builders.py`.
- Texts exactly: `story "<title>" (<id>) has no subtask` and `card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)`; titles unescaped, full ids.
- Order: the story's own problem first, then deep cards in depth-first pre-order of `children` as given; never re-sorted.
- No `#` comments in `unlit/` or `tests/` (tool directives aside); docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion.
- Table test: one function named for the rule, rows `pytest.param(..., id="<a sentence stating the outcome>")`, columns named for the rule's input and answer (`story, problems`), no `if`/`for`/`while`/`match`/`try` in the body.
- Every expected string is written out in full in its row (no helper building it from the node).
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No other source or test file changes; never edit `tests/scenario/`.

## Review Focus

1. **A status the board vocabulary does not list** (e.g. `review`) — it counts as open: a story with that status and no child has no subtask, and a card with it under a subtask is reported. Pinned by rows 24 and 25 in Task 1.
2. **A title holding double quotes** — it is printed as is, unescaped, inside the quotes. Pinned by row 26.
3. **A card three or more levels below a subtask** — it names its own parent card and the word stays `subtask`. Pinned by row 27.
4. **An out-of-play card below a finished deep card** — the finished card is walked into, the out-of-play one still hides its subtree. Pinned by row 28.
5. **An open story with one out-of-play child and one live child** — it has a subtask, so no "has no subtask" problem, and the live child's open card is still reported. Pinned by row 29.

---

## The spec (verbatim)

> # 05.1.2.1 runs: the depth rule
>
> Card `360d9790`, the only subtask of story S2 ("The depth rule", `01efb7b5`) of milestone M05.1 ("card-shape rules a
> run checks before it starts"). The parent design is `docs/superpowers/specs/2026-12-07-m051-card-shape-rules-design.md`,
> cited below as "design l. N". Where this card and the design disagree, the design wins (card); one place where the
> card asks for a case the design makes impossible is section 4.3.
>
> This card adds one pure function and its unit tests. It changes no existing file.
>
> ## 1. Inherited constraints
>
> | Constraint | Source |
> |---|---|
> | A card is **out of play** when its status is `canceled` or `archived`, **finished** when `done` or `merged`, **open** otherwise, as `card_status` already decides (case-insensitive) | design l. 38-39; `unlit/modules/runs/application/logic/card_status.py` |
> | A story's **live** subtasks are its children that are not out of play | design l. 39-40 |
> | The rule judges one story and is a pure function of that story's node of the board's tree; an out-of-play story is never judged, and nothing under it is | design l. 40-41 |
> | A story with no subtask: the story is open and has no live subtask; a finished story with no subtask is not judged | design l. 72-73 |
> | A card below a subtask: an open card whose parent is a live subtask of the story, or any card below one, with no out-of-play card in between; judged whatever the status of the story and the subtask above it; a finished card down there is ignored; an out-of-play one hides what is under it | design l. 74-76 |
> | The texts, and their order: the story's own first, then the deep cards in tree order | design l. 78-83 |
> | For a card deeper than one level below a subtask, `<parent ...>` is its own parent card and the word stays `subtask` | design l. 85-86 |
> | The unit test is `tests/modules/runs/application/logic/test_misplaced_cards.py`: every case of 3.2 a row, the texts pinned | design l. 166 |
> | A story's own test of a rule is written before the rule | design l. 173 |
> | The function is `misplaced_cards(story: CardNode) -> list[str]` in `unlit/modules/runs/application/logic/misplaced_cards.py`; nothing calls it yet (05.1.3.1 does) | card; design l. 183-187 |
> | `uv run xarch where` places the source in `application/logic/` of `runs` (pure, may import only its module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`, no library, no clock, no I/O) and the test in the unit tier (same imports, test code from `tests/modules/runs/` only, no fakes) | `AGENTS.md`; run on both paths |
> | A table test: one function named for the rule, rows are `pytest.param(..., id="<a sentence stating the outcome>")`, columns named for the rule's input and answer, no branch or loop in the body; a case that does not share the shape is a standalone test named for its outcome | `docs/project/testing.md` l. 188-198, l. 231-238, l. 341-355 |
> | Reuse, do not edit: `card_status` (`is_finished`, `is_out_of_play`), `CardNode` (`unlit/modules/runs/domain/published.py` l. 54-69) | card |
> | No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no test reaches a private name; nothing skipped or xfail; no wall-clock assertion | `CLAUDE.md`; card |
> | Gates, all green when the card ends: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` | `CLAUDE.md`; card |
>
> ## 2. Scope
>
> In scope:
>
> 1. `unlit/modules/runs/application/logic/misplaced_cards.py` (new): `misplaced_cards`.
> 2. `tests/modules/runs/application/logic/test_misplaced_cards.py` (new): its unit tests (section 5).
>
> Out of scope:
>
> - The chain rule (`unchained_subtasks`, card 05.1.1.1, sibling story S1). This card does not create, read or depend on
>   it.
> - `CardShapeError`, `assert_card_shape` and the message that joins the problems (card 05.1.3.1, design l. 93-101).
> - Any service, preflight, dry run, controller, CLI or replay change (cards 05.1.3.2 and 05.1.3.3, design l. 103-119,
>   l. 148-159).
> - `docs/project/engine-deviations.md`, `README.md` and the test map: nothing a caller sees changes on this card
>   (05.1.3.2 and 05.1.3.4, design l. 136-139, l. 197-198).
> - Judging the milestone card, a milestone with no story, or a root with no children (design l. 88-89): the function is
>   given a story; which nodes are stories is 05.1.3.1's choice.
> - Everything in design section 9 (l. 206-216).
> - No edit to `order_siblings`, `card_status`, `story_doneness`, `flatten_milestone`, `CardNode` or `builders.py`.
>
> ## 3. The function
>
> ```
> misplaced_cards(story: CardNode) -> list[str]
> ```
>
> `story` is a node of the board's tree taken to be a story (a child of the milestone card). The answer lists every
> problem of that story under the depth rule, each one string, and is `[]` when there is none. The function reads nothing
> but `story`, raises nothing for a well-formed `CardNode`, and does not change `story` or any node under it.
>
> Its docstring states that contract: one story's problems under the depth rule, the story's own first, then the cards
> below a subtask in tree order; `[]` when the story is out of play or has none; the story is not changed.
>
> ## 4. Behavior
>
> ### 4.1 Which problems
>
> Words as in section 1. "Under" means the `children` lists, as given.
>
> 1. **Out-of-play story.** The answer is `[]`, whatever is under it.
> 2. **The story's own problem.** The story is open (neither finished nor out of play) and none of its children is live
>    (it has no child, or every child is out of play). One problem: `story "<title>" (<id>) has no subtask`. A finished
>    story in the same position answers nothing for itself.
> 3. **Deep cards.** For each live child of the story (a subtask, whatever its own status, open or finished), every card
>    below it is visited, except that an out-of-play card is not reported and nothing below it is visited. A visited card
>    that is open is a problem: `card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)`, where the
>    parent is the card's own parent node (the subtask itself for a grandchild of the story, an intermediate card for
>    anything deeper), and the word stays `subtask` at any depth. A visited card that is finished is not reported, and
>    the cards below it are still visited. An open card is also visited into: an open card below an open deep card is a
>    problem of its own.
> 4. The story's status (open or finished) and the subtask's status (open or finished) do not change step 3.
> 5. `blocked_by` plays no part: a story whose live children have no children answers `[]` whatever their `blocked_by`.
> 6. Out-of-play children of the story are not subtasks: nothing under them is visited (they hide their subtree like any
>    out-of-play card).
>
> ### 4.2 The texts and their order
>
> Exactly, with the full ids as the nodes carry them and the titles in double quotes, unescaped:
>
> ```
> story "<title>" (<id>) has no subtask
> card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)
> ```
>
> Order: the story's own problem first, when it has one; then the deep cards in tree order, which is a depth-first,
> pre-order walk of the `children` lists as given: a card before the cards below it, and the subtree of an earlier sibling
> before a later sibling. The lists are not re-sorted (no `order_siblings`, no `created_at` sort); design 3.2 asks for
> tree order only.
>
> ### 4.3 Where the card asks for an unreachable case
>
> The card's row "two deep cards answer in tree order, after the story's own problem when it has one" cannot be built in
> full: the story's own problem needs no live child, and a deep card needs a live child (design l. 72-76). The two never
> occur together, so "the story's own first" holds with no input that shows it. The row is kept as "two deep cards answer
> in tree order"; no test invents a case that combines the two. This is not a disagreement with the design, only a case
> it rules out.
>
> ## 5. Tests
>
> All in `tests/modules/runs/application/logic/test_misplaced_cards.py`, **unit tier**: the function is pure, takes a
> `CardNode` and returns strings, with no port, clock or I/O, so the tier that proves a pure rule by calling it is the
> unit tier (`xarch where` gives it; `docs/project/testing.md` section 3.1). No fakes.
>
> Builders, from `tests/modules/runs/builders.py`, unchanged: `a_card(id, status="todo", children=None)` (title
> `card <id>`), so a story built as `a_card("s", ...)` gives `story "card s" (s) has no subtask` and a card `x` under
> `s1` gives `card "card x" (x) sits under subtask "card s1" (s1)`. The `blocked_by` row uses `a_card_node(n, title,
> blocked_by=[...], children=[...])` with `an_id(n)`, which takes `blocked_by`.
>
> ### 5.1 The table: `test_misplaced_cards(story, problems)`
>
> `@pytest.mark.parametrize("story, problems", [...])`, body `assert misplaced_cards(story) == problems`. One row each
> (ids are the outcome sentences; wording may be polished, not the outcome):
>
> | # | Story | Answer | Row id |
> |---|---|---|---|
> | 1 | `s` canceled, no child | `[]` | a canceled story with no subtask answers nothing |
> | 2 | `s` canceled, child `s1` todo with child `x` todo | `[]` | a canceled story answers nothing whatever is under it |
> | 3 | `s` archived, child `s1` todo with child `x` todo | `[]` | an archived story answers nothing whatever is under it |
> | 4 | `s` todo, no child | `[story "card s" (s) has no subtask]` | an open story with no child has no subtask |
> | 5 | `s` in_progress, children `s1` canceled, `s2` archived | `[story ... (s) has no subtask]` | an open story whose children are all out of play has no subtask |
> | 6 | `s` blocked, no child | `[story ... (s) has no subtask]` | a blocked story is open and with no child has no subtask |
> | 7 | `s` done, no child | `[]` | a done story with no subtask answers nothing |
> | 8 | `s` merged, children `s1` canceled | `[]` | a merged story whose children are all out of play answers nothing |
> | 9 | `s` todo, `s1` todo, `x` todo under `s1` | `[card "card x" (x) sits under subtask "card s1" (s1)]` | an open card under an open subtask of an open story sits under it |
> | 10 | `s` todo, `s1` done, `x` todo under `s1` | `[card x ... subtask ... (s1)]` | an open card under a finished subtask sits under it |
> | 11 | `s` done, `s1` done, `x` in_progress under `s1` | `[card x ... subtask ... (s1)]` | an open card under a finished story's finished subtask sits under it |
> | 12 | `s` todo, `s1` todo, `x` done under `s1` | `[]` | a finished card under a subtask is ignored |
> | 13 | `s` todo, `s1` todo, `x` merged under `s1`, `y` todo under `x` | `[card "card y" (y) sits under subtask "card x" (x)]` | an open card under a finished deep card sits under its own parent |
> | 14 | `s` todo, `s1` todo, `x` todo under `s1`, `y` todo under `x` | `[card x ... (s1), card y ... (x)]` | an open card under an open deep card is reported after its parent, naming it |
> | 15 | `s` todo, `s1` todo, `x` canceled under `s1`, `y` todo under `x` | `[]` | an out-of-play card under a subtask hides what is under it |
> | 16 | `s` todo, `s1` todo, `x` archived under `s1`, `y` todo under `x` | `[]` | an archived card under a subtask hides what is under it |
> | 17 | `s` todo, `s1` todo; `s2` canceled with `x` todo under it | `[]` | an out-of-play subtask hides what is under it |
> | 18 | `s` todo; `s1` todo with `b` todo; `s2` todo with `a` todo; in that list order, and `b`'s id sorts after `a`'s | `[card b ... (s1), card a ... (s2)]` | two deep cards answer in tree order, not sorted |
> | 19 | `s` todo; `s1` todo with children `x` todo (with `y` todo under it) then `z` todo | `[card x ... (s1), card y ... (x), card z ... (s1)]` | a deep card's subtree answers before its later sibling |
> | 20 | `s` todo; `s1` DONE (upper case) with `x` Canceled (mixed case) holding `y` todo | `[]` | statuses are read in any case |
> | 21 | story built with `a_card_node`: three live subtasks, todo / done / todo, no children, `blocked_by` crossing and empty | `[]` | a story of well-placed subtasks answers nothing whatever their blocked_by |
> | 22 | `s` todo, `s1` todo with no children, `s2` done with no children | `[]` | a story whose subtasks have no children answers nothing |
> | 23 | `s` done, `s1` todo, `x` todo under `s1` | `[card x ... subtask ... (s1)]` | an open card under a finished story's open subtask sits under it |
>
> Each expected string is written out in full in the row (no helper that builds the expected text from the node, so the
> row pins the text of design l. 81-82).
>
> ### 5.2 Standalone: `test_misplaced_cards_leaves_the_story_unchanged`
>
> Build a story that answers problems (row 14's shape plus an out-of-play subtask and a finished card), take
> `before = story.model_copy(deep=True)`, call `misplaced_cards(story)`, assert `story == before`. It is standalone because
> its outcome is not the answer (`docs/project/testing.md` l. 205).
>
> ### 5.3 Order of work
>
> The test file is written first and run: it fails on the import of `misplaced_cards` (the module does not exist). Then the
> function is written and the file passes. Then the three gates.
>
> ## 6. Error paths
>
> None the function raises: a `CardNode` is already validated (non-empty `id` and `status`, `children` a list), and every
> status string is classified by `card_status`, with an unknown status counting as open (design l. 38-39). A cycle is not
> possible in a tree. The function never raises for a valid `CardNode`, and the tests need no `pytest.raises` row.
>
> ## 7. Done when
>
> - The two files exist where `xarch where` placed them, and no other source or test file changed (this spec and its plan
>   aside).
> - Every row of section 5.1 and the test of 5.2 pass; the test was seen failing first.
> - `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` are green.
> - No `#` comment; the docstring states the contract of section 3 only.

---

## File Structure

| File | Status | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/misplaced_cards.py` | create | `misplaced_cards`: one story's depth-rule problems as strings |
| `tests/modules/runs/application/logic/test_misplaced_cards.py` | create | the unit table (rows 1-29) and the standalone no-mutation test |

Files read, never edited: `unlit/modules/runs/application/logic/card_status.py` (`is_finished(status: str | None) -> bool`, `is_out_of_play(status: str | None) -> bool`, both case-insensitive), `unlit/modules/runs/domain/published.py` (`CardNode` with `id`, `title`, `status`, `blocked_by`, `children`), `tests/modules/runs/builders.py` (`a_card(id, status="todo", children=None)` giving title `card <id>`; `a_card_node(n, title, **extra)` giving id `an_id(n)`; `an_id(n)`).

`uv run xarch where unlit/modules/runs/application/logic/misplaced_cards.py` already confirms: part `application/logic/` in module `runs`, tested by the unit tier at `tests/modules/runs/application/logic/test_misplaced_cards.py`.

One task: the two files are one deliverable (a rule and its table); a reviewer cannot meaningfully accept one without the other.

---

### Task 1: The depth rule `misplaced_cards` and its table

**Files:**
- Create: `tests/modules/runs/application/logic/test_misplaced_cards.py`
- Create: `unlit/modules/runs/application/logic/misplaced_cards.py`

**Interfaces:**
- Consumes: `is_finished`, `is_out_of_play` from `unlit.modules.runs.application.logic.card_status`; `CardNode` from `unlit.modules.runs.domain.published`; test builders `a_card`, `a_card_node`, `an_id` from `tests.modules.runs.builders`.
- Produces: `misplaced_cards(story: CardNode) -> list[str]` in `unlit.modules.runs.application.logic.misplaced_cards` (card 05.1.3.1 will call it; nothing calls it on this card).

- [ ] **Step 1: Write the failing test file**

Create `tests/modules/runs/application/logic/test_misplaced_cards.py` with exactly this content (no `#` comments anywhere):

```python
import pytest

from tests.modules.runs.builders import a_card, a_card_node, an_id
from unlit.modules.runs.application.logic.misplaced_cards import misplaced_cards
from unlit.modules.runs.domain.published import CardNode


@pytest.mark.parametrize("story, problems", [
    pytest.param(
        a_card("s", "canceled"),
        [],
        id="a canceled story with no subtask answers nothing",
    ),
    pytest.param(
        a_card("s", "canceled", [a_card("s1", "todo", [a_card("x", "todo")])]),
        [],
        id="a canceled story answers nothing whatever is under it",
    ),
    pytest.param(
        a_card("s", "archived", [a_card("s1", "todo", [a_card("x", "todo")])]),
        [],
        id="an archived story answers nothing whatever is under it",
    ),
    pytest.param(
        a_card("s", "todo"),
        ['story "card s" (s) has no subtask'],
        id="an open story with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "in_progress", [a_card("s1", "canceled"), a_card("s2", "archived")]),
        ['story "card s" (s) has no subtask'],
        id="an open story whose children are all out of play has no subtask",
    ),
    pytest.param(
        a_card("s", "blocked"),
        ['story "card s" (s) has no subtask'],
        id="a blocked story is open and with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "done"),
        [],
        id="a done story with no subtask answers nothing",
    ),
    pytest.param(
        a_card("s", "merged", [a_card("s1", "canceled")]),
        [],
        id="a merged story whose children are all out of play answers nothing",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under an open subtask of an open story sits under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "done", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished subtask sits under it",
    ),
    pytest.param(
        a_card("s", "done", [a_card("s1", "done", [a_card("x", "in_progress")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished story's finished subtask sits under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "done")])]),
        [],
        id="a finished card under a subtask is ignored",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "merged", [a_card("y", "todo")])])]),
        ['card "card y" (y) sits under subtask "card x" (x)'],
        id="an open card under a finished deep card sits under its own parent",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")])])]),
        [
            'card "card x" (x) sits under subtask "card s1" (s1)',
            'card "card y" (y) sits under subtask "card x" (x)',
        ],
        id="an open card under an open deep card is reported after its parent, naming it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "canceled", [a_card("y", "todo")])])]),
        [],
        id="an out-of-play card under a subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "archived", [a_card("y", "todo")])])]),
        [],
        id="an archived card under a subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo"), a_card("s2", "canceled", [a_card("x", "todo")])]),
        [],
        id="an out-of-play subtask hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("b", "todo")]),
            a_card("s2", "todo", [a_card("a", "todo")]),
        ]),
        [
            'card "card b" (b) sits under subtask "card s1" (s1)',
            'card "card a" (a) sits under subtask "card s2" (s2)',
        ],
        id="two deep cards answer in tree order, not sorted",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")]), a_card("z", "todo")]),
        ]),
        [
            'card "card x" (x) sits under subtask "card s1" (s1)',
            'card "card y" (y) sits under subtask "card x" (x)',
            'card "card z" (z) sits under subtask "card s1" (s1)',
        ],
        id="a deep card's subtree answers before its later sibling",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "DONE", [a_card("x", "Canceled", [a_card("y", "todo")])])]),
        [],
        id="statuses are read in any case",
    ),
    pytest.param(
        a_card_node(1, "story", children=[
            a_card_node(2, "subtask two", blocked_by=[an_id(4)]),
            a_card_node(3, "subtask three", status="done", blocked_by=[an_id(2)]),
            a_card_node(4, "subtask four", blocked_by=[]),
        ]),
        [],
        id="a story of well-placed subtasks answers nothing whatever their blocked_by",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo"), a_card("s2", "done")]),
        [],
        id="a story whose subtasks have no children answers nothing",
    ),
    pytest.param(
        a_card("s", "done", [a_card("s1", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="an open card under a finished story's open subtask sits under it",
    ),
    pytest.param(
        a_card("s", "review"),
        ['story "card s" (s) has no subtask'],
        id="a story of a status the board does not list is open and with no child has no subtask",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "todo", [a_card("x", "review")])]),
        ['card "card x" (x) sits under subtask "card s1" (s1)'],
        id="a card of a status the board does not list is open and sits under its subtask",
    ),
    pytest.param(
        CardNode(id="s", title='say "hi"', status="todo", children=[
            CardNode(id="s1", title='the "real" work', status="todo", children=[
                CardNode(id="x", title='a "deep" card', status="todo"),
            ]),
        ]),
        ['card "a "deep" card" (x) sits under subtask "the "real" work" (s1)'],
        id="titles holding double quotes are printed unescaped",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "done", [a_card("x", "done", [a_card("y", "merged", [a_card("w", "todo")])])]),
        ]),
        ['card "card w" (w) sits under subtask "card y" (y)'],
        id="a card three levels below a subtask names its own parent and still says subtask",
    ),
    pytest.param(
        a_card("s", "todo", [
            a_card("s1", "todo", [a_card("x", "done", [a_card("y", "archived", [a_card("w", "todo")])])]),
        ]),
        [],
        id="an out-of-play card below a finished deep card hides what is under it",
    ),
    pytest.param(
        a_card("s", "todo", [a_card("s1", "canceled"), a_card("s2", "todo", [a_card("x", "todo")])]),
        ['card "card x" (x) sits under subtask "card s2" (s2)'],
        id="an open story with one live child among out-of-play ones has a subtask",
    ),
])
def test_misplaced_cards(story, problems):
    assert misplaced_cards(story) == problems


def test_misplaced_cards_leaves_the_story_unchanged():
    story = a_card("s", "todo", [
        a_card("s1", "todo", [a_card("x", "todo", [a_card("y", "todo")]), a_card("f", "done")]),
        a_card("s2", "canceled", [a_card("z", "todo")]),
    ])
    before = story.model_copy(deep=True)
    misplaced_cards(story)
    assert story == before
```

Notes for the engineer:
- Rows 1-23 are the spec's section 5.1 table in order; rows 24-29 are the plan's Review Focus cases.
- Row 21 uses `a_card_node`: ids are `an_id(1)` .. `an_id(4)`; `blocked_by` crosses (2 waits on 4, 3 waits on 2) and one is empty. Its answer is `[]`, so the long ids never appear in an expected string.
- Row 26 builds `CardNode` directly because `a_card` fixes the title to `card <id>`.
- The spec's 4.3 explains why no row combines the story's own problem with a deep card: that input cannot exist.

- [ ] **Step 2: Run the test to verify it fails**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_misplaced_cards.py -q`
Expected: collection ERROR, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.misplaced_cards'`.

- [ ] **Step 3: Write the implementation**

Create `unlit/modules/runs/application/logic/misplaced_cards.py` with exactly this content:

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def misplaced_cards(story: CardNode) -> list[str]:
    """One story's problems under the depth rule, one string each.

    The story's own problem comes first: an open story with no live (not `canceled`/`archived`) child answers
    `story "<title>" (<id>) has no subtask`. Then, in tree order (depth first, a card before the cards below it, the
    `children` lists as given), every open card below a live child of the story answers
    `card "<title>" (<id>) sits under subtask "<parent title>" (<parent id>)`, naming its own parent node. A finished
    (`done`/`merged`) card below a subtask is not reported but the cards below it are; an out-of-play card hides itself
    and everything below it. Statuses are read in any case and an unknown status is open. `[]` when the story is out of
    play or has no problem. The story and the nodes under it are not changed.
    """
    if is_out_of_play(story.status):
        return []
    subtasks = [child for child in story.children if not is_out_of_play(child.status)]
    problems: list[str] = []
    if not subtasks and not is_finished(story.status):
        problems.append(f'story "{story.title}" ({story.id}) has no subtask')
    for subtask in subtasks:
        problems.extend(_cards_below(subtask))
    return problems


def _cards_below(parent: CardNode) -> list[str]:
    problems: list[str] = []
    for card in parent.children:
        if is_out_of_play(card.status):
            continue
        if not is_finished(card.status):
            problems.append(f'card "{card.title}" ({card.id}) sits under subtask "{parent.title}" ({parent.id})')
        problems.extend(_cards_below(card))
    return problems
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `timeout 300 uv run pytest tests/modules/runs/application/logic/test_misplaced_cards.py -q`
Expected: `30 passed` (29 rows + 1 standalone).

If row 26 fails on the expected text, check that the f-string interpolates the title as is (no `repr`, no `!r`, no escaping).

- [ ] **Step 5: Run the three gates**

Run each; all must be green:

```bash
timeout 600 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: pytest all passed (no failures, no errors); `ruff check` prints `All checks passed!`; `xarch check --strict` reports no violation and no `strict:` finding. If `ruff` reports a line over the length limit in the test file, wrap that `pytest.param(...)` across lines as the other rows are; do not add a `# noqa`. If `xarch` reports anything, follow its `fix:` and `hint:` lines; do not touch the profile, a guard or another test.

Then confirm nothing else changed:

```bash
git status --porcelain
```

Expected: only the two new files above (plus the spec and this plan under `docs/superpowers/`, which the workflow commits).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/misplaced_cards.py tests/modules/runs/application/logic/test_misplaced_cards.py
git commit -m "runs: the depth rule, misplaced_cards, with its unit table"
```

---

## Self-review (done against the spec)

- **Spec coverage.** Section 3 (signature, docstring contract): Step 3. Section 4.1 items 1-6: rows 1-3 (1), 4-8, 24, 29 (2), 9-16, 19, 25, 27, 28 (3), 10, 11, 23 (4), 21 (5), 17 (6). Section 4.2 texts and order: every row pins full strings; order by rows 14, 18, 19. Section 4.3: no combining row, noted in Step 1. Section 5.1 rows 1-23: rows 1-23 in order. Section 5.2: the standalone test. Section 5.3 order of work: Steps 1-5. Section 6: no `pytest.raises`. Section 7: Step 5's gates and `git status`.
- **Placeholders.** None: every step carries its full code or command.
- **Type consistency.** `misplaced_cards(story: CardNode) -> list[str]` in Interfaces, test import and implementation; builders' signatures match `tests/modules/runs/builders.py` (`a_card(id, status, children)` positional; `a_card_node(n, title, **extra)`).
- **Review Focus.** Five lines, each with its row (24-29) in Task 1.
<!-- task-pipeline: validated -->
