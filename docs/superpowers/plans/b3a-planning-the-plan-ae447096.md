STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# B3a planning: the plan key and the steps of an apply: design spec

Card `ae447096` (M10, plan Task 9, part a). Parent design spec:
`docs/unlit-plan-v2-spec:docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md` (below "the design"). Parent plan:
`docs/unlit-plan-v2-spec:docs/superpowers/plans/2026-12-16-unlit-plan-v2.md` (below "the plan"), Task 9, part a,
lines 445-495.

## 0. Step limit (read first)

In every step of this card (plan, implement, review) **never run the whole suite** (`uv run pytest -q -n 4`) and never
a whole folder such as `tests/`, `tests/modules/` or `tests/modules/planning/`. A step has a 30-minute limit, and the
whole suite with the run's temp folder on disk does not fit in it; steps of two earlier milestones were killed for
this. Run only:

- `uv run pytest -q tests/modules/planning/application/logic/test_plan_key.py`
- `uv run pytest -q tests/modules/planning/application/logic/test_card_text.py`
- `uv run pytest -q tests/modules/planning/application/logic/test_apply_plan.py`
- `uv run pytest -q tests/modules/planning/application/logic/test_reach.py` (sanity: `in_order` is consumed, not
  changed)
- `uv run ruff check`
- `uv run xarch check --strict`

The run's own verify step runs the full gate after review. This rule wins over any methodology text or "Global
Constraints" line (the plan, line 21) that says to run the gates after every task. A reviewer does not run the suite
either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

## 1. Goal

Three pure pieces that the apply (Tasks 9b and 10) is built on, implementing the planning half of **V11** and the data
behind **V13** (the design, section 3, lines 55-60; section 9, lines 222-240):

1. the `Plan-Key` trailer: write it, read it, key board cards by it;
2. the text of a card as the board will hold it;
3. the function that turns a proposal and the keyed board cards into the ordered steps of an apply.

No I/O, no port, no board access, no wiring in `bootstrap/` or `contract/`.

## 2. What already exists (consumed, not changed)

- `CardDraft(index, key, title, description, parent, blocked_by, files, est_lines, kind, spec_refs)` and
  `Proposal(slug, spec, requirements, cards)` with `.card(key)`, `.children(key)`, `.level(card)` (`"milestone"`,
  `"story"`, `"subtask"` or `None`), `.stories`, `.subtasks`, in `unlit/modules/planning/domain/proposal.py`.
- `in_order(proposal, cards) -> tuple[CardDraft, ...]` in `unlit/modules/planning/application/logic/reach.py:17`
  (Task 4): each card once, blockers first (through cards outside `cards` too), lower `index` where that does not
  decide, a cycle last.
- `unlit/modules/planning/domain/published.py`: frozen dataclasses `ProposalProblem`, `Finding`, `PlanMetrics` with
  contract-only docstrings. This card appends three types to it.
- Test builders in `tests/modules/planning/builders.py`: `milestone(key="m")`, `story(key, blocked_by=(),
  parent="m")`, `subtask(key, parent, blocked_by=(), **changes)` (defaults `files=("unlit/<key>.py",)`,
  `est_lines=100`, `kind="behavior"`, `spec_refs=()`), `proposal(*cards, requirements=(), slug="x",
  spec="docs/spec.md")` (assigns indexes in argument order). Not changed by this card.

## 3. New types

All frozen dataclasses, no Pydantic (the plan, Global Constraints, line 37).

- `unlit/modules/planning/domain/board_card.py`: `BoardCard(card_id: str, description: str | None, blocked_by:
  tuple[str, ...])`. One card as the board holds it, reduced to what an apply needs; `blocked_by` holds the board ids
  of the card's blockers.
- `unlit/modules/planning/domain/published.py` gains:
  - `PlannedCard(key: str, title: str, text: str, parent: str | None, blocked_by: tuple[str, ...])`: a card the apply
    will create. `key`, `parent` and every entry of `blocked_by` are **proposal keys** (not plan keys, not board
    ids); `parent` is `None` for the milestone; `text` is the card's full description (section 5).
  - `PlannedEdge(key: str, by: str)`: a blocker edge the apply will add to an existing card: the card with proposal
    key `key` is blocked by the card with proposal key `by`.
  - `ApplyPlan(steps: tuple[PlannedCard | PlannedEdge, ...], kept: tuple[str, ...], unplanned: tuple[str, ...])`:
    `kept` and `unplanned` hold **full plan keys** (`<slug>/<key>`).

## 4. The key (`application/logic/plan_key.py`)

The design, section 9, line 224: each card's description ends with a blank line and `Plan-Key: <slug>/<key>`, the
milestone's too.

- `TRAILER = "Plan-Key"`.
- `plan_key(slug, key) -> str`: `f"{slug}/{key}"`.
- `with_plan_key(text, key) -> str`: `text` with its trailing blank lines removed (a line that is empty or holds only
  whitespace), then a blank line, then `Plan-Key: <key>`. So `with_plan_key("Do it.\n\n", "x/a")` is
  `"Do it.\n\nPlan-Key: x/a"`. When `text` has no non-blank line, the result is `"Plan-Key: <key>"` alone. No trailing
  newline is added. `key` is written as given (the caller passes a full plan key).
- `plan_key_of(description: str | None) -> str | None`: the value of the **last** line of `description` that is
  exactly a trailer, else `None`. A line is a trailer when it is `Plan-Key: ` (the name, a colon, one space) followed
  by a non-empty value with no whitespace in it, nothing before the name and nothing after the value. Lines are split
  with `str.splitlines()`, so `\r\n` endings read the same as `\n`. `None` and `""` give `None`. Not trailers (each
  gives `None` on its own): `see Plan-Key: x/a in the text`, `  Plan-Key: x/a` (indented), `Plan-Key:x/a` (no
  space), `Plan-Key: ` (no value), `plan-key: x/a` (case differs).
- `keyed(cards: Sequence[BoardCard]) -> dict[str, BoardCard]`: each card that has a plan key (`plan_key_of` of its
  description), by that key, in the order of `cards`. A card without a key is left out. When two cards carry the same
  key the first in `cards` is kept (the design, section 9, line 231). Whatever a card's status, it counts (the design,
  Q7, line 292): `BoardCard` carries no status.

Round trip: for every `text` and every key with no whitespace, `plan_key_of(with_plan_key(text, key)) == key`, even
when `text` itself holds a `Plan-Key:` line (the appended one is last).

## 5. The text of a card (`application/logic/card_text.py`)

The design, section 9, lines 227-229. `card_text(proposal: Proposal, card: CardDraft) -> str`:

- For a card whose `proposal.level(card)` is not `"subtask"` (the milestone, a story): `with_plan_key(card.description,
  plan_key(proposal.slug, card.key))`.
- For a subtask: the description with its trailing blank lines removed, a blank line, then these lines in this order,
  then the trailer as `with_plan_key` writes it:

  ```
  Kind: <kind>
  Files:
  <path 1>
  <path 2>
  Est-Lines: <est_lines>
  Spec: <spec> (<id 1>, <id 2>)
  ```

  `Files:` is alone on its line, each path of `card.files` follows on its own line as written, in file order, with no
  prefix. The ids are `card.spec_refs` in file order joined by `", "`. When `spec_refs` is empty the line is
  `Spec: <spec>` with no parentheses. `<spec>` is `proposal.spec`.

Example (`proposal(milestone(), story("s"), subtask("a1", "s", files=("unlit/a.py", "tests/test_a.py"),
spec_refs=("V2", "V3")))`):

```
The subtask a1.

Kind: behavior
Files:
unlit/a.py
tests/test_a.py
Est-Lines: 100
Spec: docs/spec.md (V2, V3)

Plan-Key: x/a1
```

`card_text` never raises for any `CardDraft` of `proposal` (a field that an accepted proposal always has but a broken
one lacks is written with `str()`); only accepted proposals reach it in practice.

## 6. The steps of an apply (`application/logic/apply_plan.py`)

The design, section 9, lines 232-238 ("Planning", "Never"). `apply_plan(proposal: Proposal, existing: Mapping[str,
BoardCard]) -> ApplyPlan`, where `existing` is keyed by full plan key (what `keyed` returns).

**Order of the cards.** First the milestone (the cards whose level is `"milestone"`, in file order; an accepted file
has one). Then the stories, `in_order(proposal, proposal.stories)`. Then, for each story in that story order, its
subtasks `in_order(proposal, proposal.children(story.key))`. A card whose level is `None` is not visited (an
accepted proposal has none).

**Each visited card**, with `full = plan_key(proposal.slug, card.key)`:

- `full` not in `existing`: the step `PlannedCard(key=card.key, title=card.title, text=card_text(proposal, card),
  parent=card.parent, blocked_by=card.blocked_by)`. All of the file's blockers are listed, as proposal keys, in file
  order.
- `full` in `existing`: the card is **kept**: `full` is appended to `kept`, and no `PlannedCard` is made for it,
  whatever its board title or text (V11, line 57: the apply never updates a card). Then for each blocker `b` of
  `card.blocked_by`, in file order, the step `PlannedEdge(key=card.key, by=b)` when the kept card lacks it: it lacks
  `b` when `plan_key(slug, b)` is not in `existing` (the blocker is itself new), or when
  `existing[plan_key(slug, b)].card_id` is not in `existing[full].blocked_by`. A kept card's edge steps sit at the
  kept card's place in the order, so a blocker created by a `PlannedCard` step always comes before an edge that names
  it.

Board edges that the file does not have are left alone (the apply deletes nothing).

**`steps`** is the steps above in that order. **`kept`** is the kept plan keys in the same order.

**`unplanned`**: each key of `existing`, in the mapping's order, that starts with `f"{proposal.slug}/"` and whose rest
is not the key of any card of `proposal.cards` (the design, section 9, line 237). A key of another slug is ignored,
including a slug that merely starts with this one (`xy/a` for slug `x`). `existing` keys that this proposal visits
are never `unplanned`.

`apply_plan` reads only its arguments, writes nothing, never raises, and is the same answer for the same arguments.

## 7. Error paths

All three files are pure; there is no error result. Inputs that are not well formed answer without raising:
`plan_key_of(None)` and `plan_key_of("")` give `None`; a board card with `description=None` is left out by `keyed`;
an empty `existing` plans every card; a proposal with no stories plans only the milestone.

## 8. Tests

All in the **unit tier**: `application/logic/` and `domain/` files are unit tier (the design, section 10, line 247;
the plan, File Structure, lines 74-81). Pure functions called directly with values from `builders.py`; no
`wired_app`, no fake, no mock, no temporary file. Plain pytest functions (the Given/When/Then table rule binds use-case
tests only; none here is one). No test reads the clock.

`tests/modules/planning/application/logic/test_plan_key.py`:

- `test_a_key_written_is_the_key_read`: `plan_key_of(with_plan_key(text, plan_key("x", "a1")))` is `"x/a1"` for a
  plain text, a text with trailing blank lines, and a text that itself holds a `Plan-Key: x/old` line; and
  `with_plan_key("Do it.\n\n", "x/a1") == "Do it.\n\nPlan-Key: x/a1"`.
- `test_a_description_without_a_trailer_has_no_key`: `None`, `""` and a text with no trailer line give `None`.
- `test_a_trailer_inside_the_text_is_not_the_key`: `see Plan-Key: x/a in the text`, `  Plan-Key: x/a`,
  `Plan-Key:x/a`, `Plan-Key: ` each give `None`.
- `test_the_last_trailer_wins`: a description with `Plan-Key: x/a` then later `Plan-Key: x/b` gives `"x/b"`; with
  `\r\n` line endings too.
- `test_cards_are_keyed_and_the_first_of_two_wins`: three `BoardCard`s, two with the key `x/a` (ids `c1`, `c2`) and
  one without a trailer: `keyed` is `{"x/a": <the c1 card>}`.

`tests/modules/planning/application/logic/test_card_text.py`:

- `test_a_subtask_s_text_stands_alone`: the example of section 5, compared as the whole string; its lines include
  the description, `Kind: behavior`, each file on its line, `Est-Lines: 100`, `Spec: docs/spec.md (V2, V3)`, and the
  last line is `Plan-Key: x/a1`.
- `test_a_story_s_text_is_its_description_and_the_trailer`: a story's text is `"The story s.\n\nPlan-Key: x/s"`; the
  milestone's is `"The milestone m.\n\nPlan-Key: x/m"`.

`tests/modules/planning/application/logic/test_apply_plan.py` (reaches `board_card.py` and the three new types of
`published.py`). The proposal used, unless a test says otherwise: milestone `m`; stories `s1` and `s2` written in the
file as `s2` (blocked by `s1`) before `s1`; subtasks `a1`, `a2` (blocked by `a1`) under `s1`, written `a2` before
`a1`; subtask `b1` under `s2`. A board card is built as `BoardCard(card_id, with_plan_key("...", "x/<key>"),
blocked_by)`.

- `test_an_empty_board_gets_every_card_blockers_first`: `apply_plan(p, {})` gives `PlannedCard` steps with keys `m,
  s1, s2, a1, a2, b1` in that order, each with the file's title, `card_text`, parent and `blocked_by`; `kept == ()`,
  `unplanned == ()`.
- `test_a_board_that_has_every_card_gets_no_step`: every card on the board with every edge (each `blocked_by` the
  board ids of the file's blockers): `steps == ()`, `kept` is the six plan keys in visit order, `unplanned == ()`.
- `test_only_the_missing_cards_are_planned`: the board has `m`, `s1`, `a1` with their edges: the steps are
  `PlannedCard`s for `s2`, `a2`, `b1` only, in that order; `kept == ("x/m", "x/s1", "x/a1")`.
- `test_a_kept_card_missing_an_edge_gets_the_edge`: every card on the board, but `s2` has `blocked_by=()` and `a2`'s
  blocker `a1` is not on the board: the steps are `PlannedEdge("s2", "s1")`, `PlannedCard` for `a1`, then
  `PlannedEdge("a2", "a1")`, in that order.
- `test_a_kept_card_is_never_planned_again_whatever_its_title`: every card on the board with every edge, the board
  text of `s1` being `with_plan_key("Another title and text.", "x/s1")`: `steps == ()`, `"x/s1"` in `kept`.
- `test_a_card_the_file_no_longer_has_is_unplanned`: the board also has `x/gone`: `unplanned == ("x/gone",)`, no step
  names `gone`.
- `test_another_proposal_s_cards_are_ignored`: the board has `y/a1` and `xy/a1` beside nothing of slug `x`: every card
  is planned (as on an empty board), `kept == ()`, `unplanned == ()`.

## 9. Guards and wiring

- No port, no service, no adapter, no `contract/` change: nothing for `dead-code` (port) or `scenario-coverage`.
- `xarch where` (the plan, lines 74-81, and the explore step): `domain/board_card.py` is `domain/` in module
  `planning`, unit tier; `application/logic/{plan_key,card_text,apply_plan}.py` are `application/logic/`, unit tier,
  tested by `tests/modules/planning/application/logic/test_<file>.py`. `board_card.py` has no own test file; it is
  reached by `test_apply_plan.py` and `test_plan_key.py` (the card, "Guard wiring").
- `no-twins` / `no-duplicates` (the design, section 10, line 254): `PlannedCard` may be compared with the board's
  `AddCard` (`unlit/modules/board/contract/commands.py:6`) and `BoardCard` with a card type of `runs` or `workflow`;
  the field names differ. **If a guard reports one, stop and escalate**; do not rename, pad or move a field.
- No `#` comments; docstrings state the contract only; no Pydantic in `unlit/modules/planning/`.
- Size: about 240 changed lines (code about 110, tests about 130). If the count clearly passes 300, stop and
  escalate; the split point is between `plan_key.py` + `card_text.py` with their tests, and `board_card.py` +
  `apply_plan.py` + the `published.py` types with `test_apply_plan.py`.

## 10. Out of scope

- Reading the board (`PlanBoard`, `BoardPlanBoard`, `ShowTree`), the preview use case, `PreviewApply`/`Previewed`,
  `contract/__init__.py` exports, bootstrap wiring: **Task 9 part b** (sibling card).
- Performing the steps, remembering created board ids, refusal half-way: **Task 10 (B4)**.
- The command `unlit plan apply` and `--dry-run` output: **Task 11 (B5)**.
- Updating or deleting cards, adopting a hand-made milestone, a board key field, a board lock: the design, section 11,
  line 269.
- A kept card whose parent differs from the file's (for example a renamed milestone key): the apply never updates a
  card, so it is not moved; not handled here.
- Duplicate keys inside one proposal: refused by STRUCTURE before an apply (Task 2); `apply_plan` answers without
  raising but its answer for such a file is not specified.

## 11. Commit

`planning: the plan key of a card and the steps of an apply` (by the engineer who executes the plan, with the
`Plan-Hash` trailer).

---

# B3a planning: the plan key and the steps of an apply Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Three pure pieces of the `planning` module that the apply is built on: the `Plan-Key` trailer (write, read, key board cards by it), the text of a card as the board will hold it, and `apply_plan`, which turns a proposal and the keyed board cards into the ordered steps of an apply.

**Architecture:** One new domain value `BoardCard` (`domain/board_card.py`), three new published values `PlannedCard`, `PlannedEdge`, `ApplyPlan` appended to `domain/published.py`, and three pure files in `application/logic/`: `plan_key.py`, `card_text.py` (uses `plan_key.py`), `apply_plan.py` (uses both, and `reach.in_order`). No port, no service, no adapter, no `contract/` or `bootstrap/` change.

**Tech Stack:** Python 3 (frozen `dataclasses`, no Pydantic), pytest (unit tier, plain functions), ruff (line length 140), xarch.

**Spec:** `docs/superpowers/specs/b3a-planning-the-plan-ae447096.md` (copied in full above this plan, as the brief asks).

## Global Constraints

- STEP LIMIT: never run `uv run pytest -q -n 4`, and never a whole folder (`tests/`, `tests/modules/`, `tests/modules/planning/`). Run only `uv run pytest -q tests/modules/planning/application/logic/test_plan_key.py`, `.../test_card_text.py`, `.../test_apply_plan.py`, `.../test_reach.py`, `uv run ruff check`, `uv run xarch check --strict`. A reviewer does not run the suite either.
- All new types are frozen dataclasses; no Pydantic anywhere in `unlit/modules/planning/`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only (what a caller can rely on).
- Unit tier only: pure functions called directly with values from `tests/modules/planning/builders.py`; no `wired_app`, no fake, no mock, no temporary file, no clock. Plain pytest functions (no Given/When/Then table: none of these is a use-case test).
- Consumed, not changed: `unlit/modules/planning/domain/proposal.py`, `unlit/modules/planning/application/logic/reach.py`, `tests/modules/planning/builders.py`.
- `BoardCard` has no test file of its own (`xarch where` names `tests/modules/planning/domain/test_board_card.py`, but the spec, section 9, says it is reached by `test_plan_key.py` and `test_apply_plan.py`; `xarch check --strict` is clean that way, checked when this plan was written).
- If `no-twins` / `no-duplicates` reports `PlannedCard` against the board's `AddCard`, or `BoardCard` against a card type of `runs` or `workflow`: **stop and escalate**; do not rename, pad or move a field.
- Size: the code below, measured with ruff and xarch clean, is about 350 changed lines (code about 170, tests about 180), above the spec's estimate of 240. The planner flagged this in its result; it is the planned size, not a reason for the implementer to stop. Stop and escalate only if the diff grows clearly past about 380 lines. If the run splits the card, the split point is between Tasks 2 and 3 (the spec, section 9).
- Commit line of the card: `planning: the plan key of a card and the steps of an apply` (Task 3). Tasks 1 and 2 commit with their own lines, given in their steps. The `Plan-Hash` trailer is added by the run's tooling; do not invent one.

## Review Focus

1. A board description whose trailer is followed by blank lines or uses `\r\n` endings (a board or editor that adds a final newline): the key is still read. Pinned in Task 1, `test_the_last_trailer_wins` (second assertion).
2. A trailer line with something after the value (`Plan-Key: x/a ` with a trailing space, `Plan-Key: x/a more`) or in another case (`plan-key: x/a`): not a key. Pinned in Task 1, `test_a_trailer_inside_the_text_is_not_the_key` (the three extra lines).
3. A text with no line to keep (`""`, `"\n"`, only whitespace) gets the trailer alone, and a text with `\r\n` endings keeps its inner endings while its trailing blank lines go. Pinned in Task 1, `test_a_text_with_no_line_to_keep_is_the_trailer_alone`.
4. A subtask with no `spec_refs`, an empty description, no files, or missing `kind` / `est_lines` (a broken proposal): written without raising, `Spec:` without parentheses, `None` for a missing field. Pinned in Task 2, `test_a_subtask_without_spec_refs_or_fields_is_still_written`.
5. A kept card whose board edge points at the wrong card id (a stale or hand-edited edge) gets the edge; an extra board edge the file does not have is left alone and planned nothing for; a proposal with no stories plans only its milestone. Pinned in Task 3, `test_an_edge_to_another_card_is_not_the_edge_and_an_extra_edge_is_left_alone` and `test_a_proposal_without_stories_plans_only_its_milestone`.

---

## File Structure

- **Create** `unlit/modules/planning/domain/board_card.py`: `BoardCard`, one card as the board holds it, reduced to what an apply needs.
- **Create** `unlit/modules/planning/application/logic/plan_key.py`: `TRAILER`, `plan_key`, `trimmed`, `with_plan_key`, `plan_key_of`, `keyed`.
- **Create** `unlit/modules/planning/application/logic/card_text.py`: `card_text`.
- **Modify** `unlit/modules/planning/domain/published.py` (append after `PlanMetrics`, line 28): `PlannedCard`, `PlannedEdge`, `ApplyPlan`.
- **Create** `unlit/modules/planning/application/logic/apply_plan.py`: `apply_plan`.
- **Create** `tests/modules/planning/application/logic/test_plan_key.py`, `test_card_text.py`, `test_apply_plan.py`.

`trimmed` is public in `plan_key.py` because `card_text.py` needs the same "trailing blank lines removed" rule for a subtask's description (spec section 5); one rule, one function.

---

### Task 1: The `Plan-Key` trailer and `BoardCard`

**Files:**
- Create: `unlit/modules/planning/domain/board_card.py`
- Create: `unlit/modules/planning/application/logic/plan_key.py`
- Test: `tests/modules/planning/application/logic/test_plan_key.py`

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces:
  - `BoardCard(card_id: str, description: str | None, blocked_by: tuple[str, ...])` in `unlit.modules.planning.domain.board_card`.
  - In `unlit.modules.planning.application.logic.plan_key`: `TRAILER = "Plan-Key"`; `plan_key(slug: str, key: str) -> str`; `trimmed(text: str) -> str`; `with_plan_key(text: str, key: str) -> str`; `plan_key_of(description: str | None) -> str | None`; `keyed(cards: Sequence[BoardCard]) -> dict[str, BoardCard]`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/planning/application/logic/test_plan_key.py`:

```python
from unlit.modules.planning.application.logic.plan_key import keyed, plan_key, plan_key_of, with_plan_key
from unlit.modules.planning.domain.board_card import BoardCard


def test_a_key_written_is_the_key_read():
    texts = ("Do it.", "Do it.\n\n  \n", "Do it.\nPlan-Key: x/old\nThen more.")

    assert [plan_key_of(with_plan_key(text, plan_key("x", "a1"))) for text in texts] == ["x/a1", "x/a1", "x/a1"]
    assert with_plan_key("Do it.\n\n", "x/a1") == "Do it.\n\nPlan-Key: x/a1"


def test_a_text_with_no_line_to_keep_is_the_trailer_alone():
    assert [with_plan_key(text, "x/a1") for text in ("", "\n", " \t\n\n")] == ["Plan-Key: x/a1"] * 3
    assert with_plan_key("Do it.\r\nNow.\r\n\t\r\n", "x/a1") == "Do it.\r\nNow.\n\nPlan-Key: x/a1"


def test_a_description_without_a_trailer_has_no_key():
    assert [plan_key_of(each) for each in (None, "", "Do it.\nThen more.")] == [None, None, None]


def test_a_trailer_inside_the_text_is_not_the_key():
    lines = ("see Plan-Key: x/a in the text", "  Plan-Key: x/a", "Plan-Key:x/a", "Plan-Key: ", "Plan-Key: x/a ",
             "Plan-Key: x/a more", "plan-key: x/a")

    assert [plan_key_of(f"Do it.\n\n{line}") for line in lines] == [None] * 7


def test_the_last_trailer_wins():
    assert plan_key_of("Plan-Key: x/a\nDo it.\n\nPlan-Key: x/b") == "x/b"
    assert plan_key_of("Plan-Key: x/a\r\nDo it.\r\n\r\nPlan-Key: x/b\r\n\r\n  \r\n") == "x/b"


def test_cards_are_keyed_and_the_first_of_two_wins():
    first = BoardCard("c1", with_plan_key("One.", "x/a"), ())
    second = BoardCard("c2", with_plan_key("Two.", "x/a"), ("c1",))
    bare = BoardCard("c3", "No trailer here.", ())
    empty = BoardCard("c4", None, ())

    assert keyed([bare, first, empty, second]) == {"x/a": first}
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_plan_key.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.plan_key'`.

- [ ] **Step 3: Write `BoardCard`**

Create `unlit/modules/planning/domain/board_card.py`:

```python
from dataclasses import dataclass


@dataclass(frozen=True)
class BoardCard:
    """One card as the board holds it, reduced to what an apply needs: its board id, its description (`None` when it
    has none) and the board ids of the cards that block it."""

    card_id: str
    description: str | None
    blocked_by: tuple[str, ...]
```

- [ ] **Step 4: Write `plan_key.py`**

Create `unlit/modules/planning/application/logic/plan_key.py`:

```python
from collections.abc import Sequence

from unlit.modules.planning.domain.board_card import BoardCard

TRAILER = "Plan-Key"
"""The name of the trailer that ends the description of every card an apply creates."""

_PREFIX = f"{TRAILER}: "


def plan_key(slug: str, key: str) -> str:
    """`<slug>/<key>`: the plan key of the card `key` of the proposal whose slug is `slug`."""
    return f"{slug}/{key}"


def trimmed(text: str) -> str:
    """`text` without its trailing blank lines (empty or only whitespace) and without the line ending of its last
    line; `""` when `text` has no non-blank line."""
    lines = text.splitlines(keepends=True)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return ""
    return "".join((*lines[:-1], lines[-1].splitlines()[0]))


def with_plan_key(text: str, key: str) -> str:
    """`trimmed(text)`, a blank line, then `Plan-Key: <key>`; `Plan-Key: <key>` alone when `text` has no non-blank
    line. `key` is written as given, and no line ending follows it."""
    trailer = f"{_PREFIX}{key}"
    body = trimmed(text)
    return f"{body}\n\n{trailer}" if body else trailer


def plan_key_of(description: str | None) -> str | None:
    """The value of the last line of `description` that is exactly `Plan-Key: <value>`, with a non-empty value that
    holds no whitespace; `None` when no line is, and for `None` or `""`. Lines are split as `str.splitlines` splits
    them."""
    values = [_value(line) for line in (description or "").splitlines()]
    return next((value for value in reversed(values) if value is not None), None)


def keyed(cards: Sequence[BoardCard]) -> dict[str, BoardCard]:
    """Each card of `cards` whose description has a plan key, by that key, in the order of `cards`; a card without
    one is left out, and of two cards with the same key the first is kept."""
    found: dict[str, BoardCard] = {}
    for card in cards:
        key = plan_key_of(card.description)
        if key is not None:
            found.setdefault(key, card)
    return found


def _value(line: str) -> str | None:
    value = line.removeprefix(_PREFIX)
    return value if value != line and value and not any(char.isspace() for char in value) else None
```

Notes for the implementer: `value != line` is how `_value` knows the line started with `Plan-Key: ` (exact case, nothing before it); `str.splitlines()` drops `\r\n`, so a `\r\n` description reads like a `\n` one; `trimmed` keeps the inner line endings of `text` as they are and drops only the ending of the last kept line.

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_plan_key.py`
Expected: PASS, `6 passed`.

- [ ] **Step 6: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/planning/domain/board_card.py unlit/modules/planning/application/logic/plan_key.py tests/modules/planning/application/logic/test_plan_key.py
git commit -m "planning: the plan key of a card"
```

---

### Task 2: The text of a card

**Files:**
- Create: `unlit/modules/planning/application/logic/card_text.py`
- Test: `tests/modules/planning/application/logic/test_card_text.py`

**Interfaces:**
- Consumes (Task 1): `plan_key(slug: str, key: str) -> str`, `trimmed(text: str) -> str`, `with_plan_key(text: str, key: str) -> str` from `unlit.modules.planning.application.logic.plan_key`. From existing code: `CardDraft`, `Proposal` (with `.level(card) -> str | None`, `.slug`, `.spec`) from `unlit.modules.planning.domain.proposal`.
- Produces: `card_text(proposal: Proposal, card: CardDraft) -> str` in `unlit.modules.planning.application.logic.card_text`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/planning/application/logic/test_card_text.py`:

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.card_text import card_text


def test_a_subtask_s_text_stands_alone():
    given = proposal(milestone(), story("s"),
                     subtask("a1", "s", files=("unlit/a.py", "tests/test_a.py"), spec_refs=("V2", "V3")))

    assert card_text(given, given.card("a1")) == (
        "The subtask a1.\n"
        "\n"
        "Kind: behavior\n"
        "Files:\n"
        "unlit/a.py\n"
        "tests/test_a.py\n"
        "Est-Lines: 100\n"
        "Spec: docs/spec.md (V2, V3)\n"
        "\n"
        "Plan-Key: x/a1"
    )


def test_a_story_s_text_is_its_description_and_the_trailer():
    given = proposal(milestone(), story("s"), subtask("a1", "s"))

    assert card_text(given, given.card("s")) == "The story s.\n\nPlan-Key: x/s"
    assert card_text(given, given.card("m")) == "The milestone m.\n\nPlan-Key: x/m"


def test_a_subtask_without_spec_refs_or_fields_is_still_written():
    given = proposal(milestone(), story("s"), subtask("a1", "s", description="Do it.\n\n"),
                     subtask("a2", "s", description="", files=(), kind=None, est_lines=None))

    assert card_text(given, given.card("a1")) == (
        "Do it.\n\nKind: behavior\nFiles:\nunlit/a1.py\nEst-Lines: 100\nSpec: docs/spec.md\n\nPlan-Key: x/a1"
    )
    assert card_text(given, given.card("a2")) == "Kind: None\nFiles:\nEst-Lines: None\nSpec: docs/spec.md\n\nPlan-Key: x/a2"
```

(`subtask(...)` accepts `description=`, `files=`, `kind=`, `est_lines=`, `spec_refs=` as keyword changes through `dataclasses.replace`; the default `files` of subtask `a1` is `("unlit/a1.py",)`.)

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_card_text.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.card_text'`.

- [ ] **Step 3: Write `card_text.py`**

Create `unlit/modules/planning/application/logic/card_text.py`:

```python
from unlit.modules.planning.application.logic.plan_key import plan_key, trimmed, with_plan_key
from unlit.modules.planning.domain.proposal import CardDraft, Proposal


def card_text(proposal: Proposal, card: CardDraft) -> str:
    """The description the board will hold for `card` of `proposal`, ending with its `Plan-Key` trailer.

    A milestone or a story keeps its description. A subtask's description is followed by a blank line and the lines
    `Kind:`, `Files:` with one path per line after it, `Est-Lines:` and `Spec:` (the proposal's spec, then its
    `spec_refs` in parentheses when it has any). A missing field is written as `str` writes it; it never raises.
    """
    key = plan_key(proposal.slug, card.key)
    if proposal.level(card) != "subtask":
        return with_plan_key(card.description, key)
    refs = ", ".join(str(each) for each in card.spec_refs)
    spec = f"{proposal.spec} ({refs})" if refs else f"{proposal.spec}"
    facts = (f"Kind: {card.kind}", "Files:", *(str(each) for each in card.files), f"Est-Lines: {card.est_lines}",
             f"Spec: {spec}")
    body = trimmed(card.description)
    head = (body, "") if body else ()
    return with_plan_key("\n".join((*head, *facts)), key)
```

Notes for the implementer: a subtask whose description has no non-blank line starts directly at `Kind:` (no leading blank line); f-strings write a missing `kind` or `est_lines` as `None`; `str(each)` keeps `", ".join` from raising on a broken entry.

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_card_text.py`
Expected: PASS, `3 passed`.

- [ ] **Step 5: Run ruff and xarch**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/planning/application/logic/card_text.py tests/modules/planning/application/logic/test_card_text.py
git commit -m "planning: the text of a card as the board holds it"
```

---

### Task 3: The steps of an apply

**Files:**
- Modify: `unlit/modules/planning/domain/published.py` (append after `PlanMetrics`, which ends at line 28)
- Create: `unlit/modules/planning/application/logic/apply_plan.py`
- Test: `tests/modules/planning/application/logic/test_apply_plan.py`

**Interfaces:**
- Consumes (Task 1): `BoardCard`; `plan_key`, `with_plan_key`, `keyed`. (Task 2): `card_text(proposal, card) -> str`. Existing: `in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]` from `unlit.modules.planning.application.logic.reach`; `Proposal.stories`, `Proposal.children(key)`, `Proposal.level(card)`, `Proposal.card(key)`.
- Produces (for Tasks 9b and 10, sibling cards):
  - In `unlit.modules.planning.domain.published`: `PlannedCard(key: str, title: str, text: str, parent: str | None, blocked_by: tuple[str, ...])`, `PlannedEdge(key: str, by: str)`, `ApplyPlan(steps: tuple[PlannedCard | PlannedEdge, ...], kept: tuple[str, ...], unplanned: tuple[str, ...])`.
  - `apply_plan(proposal: Proposal, existing: Mapping[str, BoardCard]) -> ApplyPlan` in `unlit.modules.planning.application.logic.apply_plan`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/planning/application/logic/test_apply_plan.py`. The proposal `_given()` is the spec's: stories written `s2` (blocked by `s1`) before `s1`; subtasks `a2` (blocked by `a1`) before `a1` under `s1`; `b1` under `s2`. So the visit order is `m, s1, s2, a1, a2, b1`. A board card of key `k` has id `id-k`; `_linked` puts cards on the board with every edge the file has.

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.apply_plan import apply_plan
from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.application.logic.plan_key import keyed, with_plan_key
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.published import PlannedCard, PlannedEdge

ORDER = ("m", "s1", "s2", "a1", "a2", "b1")


def _given():
    return proposal(milestone(), story("s2", blocked_by=("s1",)), story("s1"),
                    subtask("a2", "s1", blocked_by=("a1",)), subtask("a1", "s1"), subtask("b1", "s2"))


def _on_board(key, blocked_by=(), text=None):
    return BoardCard(f"id-{key}", with_plan_key(text or f"The card {key}.", f"x/{key}"),
                     tuple(f"id-{each}" for each in blocked_by))


def _linked(given, *keys):
    return [_on_board(key, given.card(key).blocked_by) for key in keys]


def _planned(given, key):
    card = given.card(key)
    return PlannedCard(key=key, title=card.title, text=card_text(given, card), parent=card.parent,
                       blocked_by=card.blocked_by)


def test_an_empty_board_gets_every_card_blockers_first():
    given = _given()

    result = apply_plan(given, {})

    assert result.steps == tuple(_planned(given, key) for key in ORDER)
    assert result.steps[2] == PlannedCard("s2", "Story s2", "The story s2.\n\nPlan-Key: x/s2", "m", ("s1",))
    assert (result.kept, result.unplanned) == ((), ())


def test_a_board_that_has_every_card_gets_no_step():
    given = _given()

    result = apply_plan(given, keyed(_linked(given, *ORDER)))

    assert (result.steps, result.kept, result.unplanned) == ((), tuple(f"x/{key}" for key in ORDER), ())


def test_only_the_missing_cards_are_planned():
    given = _given()

    result = apply_plan(given, keyed(_linked(given, "m", "s1", "a1")))

    assert result.steps == tuple(_planned(given, key) for key in ("s2", "a2", "b1"))
    assert result.kept == ("x/m", "x/s1", "x/a1")


def test_a_kept_card_missing_an_edge_gets_the_edge():
    given = _given()
    board = [*_linked(given, "m", "s1", "a2", "b1"), _on_board("s2")]

    result = apply_plan(given, keyed(board))

    assert result.steps == (PlannedEdge("s2", "s1"), _planned(given, "a1"), PlannedEdge("a2", "a1"))
    assert result.kept == ("x/m", "x/s1", "x/s2", "x/a2", "x/b1")


def test_an_edge_to_another_card_is_not_the_edge_and_an_extra_edge_is_left_alone():
    given = _given()
    board = [*_linked(given, "m", "a1", "a2", "b1"), _on_board("s1", ("b1",)), _on_board("s2", ("gone",))]

    result = apply_plan(given, keyed(board))

    assert result.steps == (PlannedEdge("s2", "s1"),)


def test_a_kept_card_is_never_planned_again_whatever_its_title():
    given = _given()
    board = [*_linked(given, "m", "s2", "a1", "a2", "b1"), _on_board("s1", text="Another title and text.")]

    result = apply_plan(given, keyed(board))

    assert result.steps == ()
    assert "x/s1" in result.kept


def test_a_card_the_file_no_longer_has_is_unplanned():
    given = _given()

    result = apply_plan(given, keyed([_on_board("gone")]))

    assert result.unplanned == ("x/gone",)
    assert result.steps == tuple(_planned(given, key) for key in ORDER)


def test_another_proposal_s_cards_are_ignored():
    given = _given()
    board = {"y/a1": BoardCard("c1", "Plan-Key: y/a1", ()), "xy/a1": BoardCard("c2", "Plan-Key: xy/a1", ())}

    result = apply_plan(given, board)

    assert result.steps == tuple(_planned(given, key) for key in ORDER)
    assert (result.kept, result.unplanned) == ((), ())


def test_a_proposal_without_stories_plans_only_its_milestone():
    given = proposal(milestone())

    assert apply_plan(given, {}).steps == (_planned(given, "m"),)
```

How each test maps to the spec, section 8: `test_a_kept_card_missing_an_edge_gets_the_edge` has every card but `a1` on the board and `s2` with no edge, so the steps are the edge `s2 <- s1`, the new card `a1`, then the edge `a2 <- a1` (a blocker created by a `PlannedCard` comes before the edge that names it). `test_a_card_the_file_no_longer_has_is_unplanned` puts only `x/gone` on the board, so every card is planned and no step names `gone`.

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_apply_plan.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.planning.application.logic.apply_plan'` (or `ImportError: cannot import name 'PlannedCard'`).

- [ ] **Step 3: Append the three types to `published.py`**

Append to the end of `unlit/modules/planning/domain/published.py` (after `PlanMetrics`; the file already imports `dataclass`):

```python


@dataclass(frozen=True)
class PlannedCard:
    """A card an apply will create: `key`, `parent` (`None` for the milestone) and every entry of `blocked_by` are
    keys of the proposal, `title` is the card's title and `text` its full description, trailer included."""

    key: str
    title: str
    text: str
    parent: str | None
    blocked_by: tuple[str, ...]


@dataclass(frozen=True)
class PlannedEdge:
    """A blocker edge an apply will add to a card already on the board: the card whose proposal key is `key` is
    blocked by the card whose proposal key is `by`."""

    key: str
    by: str


@dataclass(frozen=True)
class ApplyPlan:
    """The steps of an apply, in the order they are taken, every card a step names created before an edge names it;
    `kept` holds the plan keys of the proposal's cards already on the board, in the same order, and `unplanned` the
    plan keys of the slug's cards on the board that the proposal no longer has."""

    steps: tuple[PlannedCard | PlannedEdge, ...]
    kept: tuple[str, ...]
    unplanned: tuple[str, ...]
```

- [ ] **Step 4: Write `apply_plan.py`**

Create `unlit/modules/planning/application/logic/apply_plan.py`:

```python
from collections.abc import Mapping

from unlit.modules.planning.application.logic.card_text import card_text
from unlit.modules.planning.application.logic.plan_key import plan_key
from unlit.modules.planning.application.logic.reach import in_order
from unlit.modules.planning.domain.board_card import BoardCard
from unlit.modules.planning.domain.proposal import CardDraft, Proposal
from unlit.modules.planning.domain.published import ApplyPlan, PlannedCard, PlannedEdge


def apply_plan(proposal: Proposal, existing: Mapping[str, BoardCard]) -> ApplyPlan:
    """The steps that bring the board, whose planned cards `existing` holds by plan key, up to `proposal`.

    The cards are visited milestone first, then the stories blockers first, then each story's subtasks blockers
    first, story by story. A card not in `existing` gets a `PlannedCard`; a card in `existing` is kept, never changed,
    and gets a `PlannedEdge` for each of its blockers, in file order, that its board card lacks. Board edges the
    proposal does not have are left alone. It reads only its arguments and never raises.
    """
    steps: list[PlannedCard | PlannedEdge] = []
    kept: list[str] = []
    for card in _visited(proposal):
        full = plan_key(proposal.slug, card.key)
        board = existing.get(full)
        if board is None:
            steps.append(PlannedCard(key=card.key, title=card.title, text=card_text(proposal, card), parent=card.parent,
                                     blocked_by=card.blocked_by))
            continue
        kept.append(full)
        steps.extend(PlannedEdge(key=card.key, by=by) for by in card.blocked_by
                     if not _blocks(existing.get(plan_key(proposal.slug, by)), board))
    return ApplyPlan(steps=tuple(steps), kept=tuple(kept), unplanned=_unplanned(proposal, existing))


def _visited(proposal: Proposal) -> tuple[CardDraft, ...]:
    milestones = tuple(card for card in proposal.cards if proposal.level(card) == "milestone")
    stories = in_order(proposal, proposal.stories)
    subtasks = tuple(each for story in stories for each in in_order(proposal, proposal.children(story.key)))
    return (*milestones, *stories, *subtasks)


def _blocks(blocker: BoardCard | None, card: BoardCard) -> bool:
    return blocker is not None and blocker.card_id in card.blocked_by


def _unplanned(proposal: Proposal, existing: Mapping[str, BoardCard]) -> tuple[str, ...]:
    prefix = f"{proposal.slug}/"
    keys = {card.key for card in proposal.cards}
    return tuple(each for each in existing if each.startswith(prefix) and each.removeprefix(prefix) not in keys)
```

Notes for the implementer: `_blocks(blocker, card)` is true when the blocker is on the board and its id is among the kept card's board edges; a blocker not on the board (new in this apply) always yields an edge. `_unplanned` compares the whole prefix `"<slug>/"`, so `xy/a1` is not of slug `x`. A card whose level is `None` is never visited (only milestones, `proposal.stories` and their children are).

- [ ] **Step 5: Run the test to verify it passes**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_apply_plan.py`
Expected: PASS, `9 passed`.

- [ ] **Step 6: Run the sibling tests, ruff and xarch**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_plan_key.py tests/modules/planning/application/logic/test_card_text.py tests/modules/planning/application/logic/test_reach.py`
Expected: PASS, `14 passed` (6 + 3 + 5; `reach.py` is consumed, not changed).

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`. If `no-twins` or `no-duplicates` reports `PlannedCard` or `BoardCard`, stop and escalate (Global Constraints).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/planning/domain/published.py unlit/modules/planning/application/logic/apply_plan.py tests/modules/planning/application/logic/test_apply_plan.py
git commit -m "planning: the plan key of a card and the steps of an apply"
```

---

## Self-review against the spec

- §0 step limit: the plan's first line is the exact required line; every run step names only the listed files, ruff and xarch.
- §1 goal: the trailer (Task 1), the card text (Task 2), the steps (Task 3); no I/O, port, `bootstrap/` or `contract/` change.
- §2 consumed: `proposal.py`, `reach.py`, `builders.py` unchanged; `published.py` only gains three types at its end.
- §3 types: `BoardCard(card_id, description, blocked_by)`; `PlannedCard(key, title, text, parent, blocked_by)`; `PlannedEdge(key, by)`; `ApplyPlan(steps, kept, unplanned)`; all frozen dataclasses with the spec's field names and order.
- §4 key: `TRAILER`, `plan_key`, `with_plan_key` (trailing blank lines dropped, trailer alone for a blank text, no final newline), `plan_key_of` (last exact trailer line; the five non-trailers of the spec plus trailing-space, extra-word; `splitlines`), `keyed` (first wins, no key left out, no status). Round trip: `test_a_key_written_is_the_key_read`, including a text that holds `Plan-Key: x/old`.
- §5 card text: milestone and story use `with_plan_key`; subtask lines `Kind`, `Files:` alone then each path, `Est-Lines`, `Spec` with or without parentheses; the spec's example is compared as a whole string; a broken subtask is written with `str()` and never raises.
- §6 steps: visit order milestone, `in_order` stories, then each story's `in_order` subtasks; new card → `PlannedCard` with all file blockers in file order; kept card → in `kept`, no `PlannedCard`, `PlannedEdge` per missing blocker in file order at the kept card's place; extra board edges left alone; `unplanned` by full prefix in mapping order; pure, never raises.
- §7 error paths: `plan_key_of(None)`/`("")` (Task 1); `description=None` left out by `keyed` (Task 1); empty `existing` (Task 3); no stories (Task 3).
- §8 tests: every named test in all three files, with the spec's names; extra tests pin the Review Focus lines.
- §9 guards: no port or `contract/` change; placement checked with `xarch where`; twins rule → escalate; no comments; no Pydantic; size flagged (about 350 lines, measured) with the split point between Tasks 2 and 3.
- §10 out of scope: nothing of Task 9b, 10 or 11 is touched.
- §11 commit: Task 3's commit line is the spec's.
- Placeholder scan: no TBD/TODO; every code step carries the full code. Type consistency: `plan_key`, `with_plan_key`, `trimmed`, `keyed`, `card_text`, `apply_plan`, `PlannedCard`, `PlannedEdge`, `ApplyPlan`, `BoardCard` are spelled the same in every task. The code and tests in this plan were run once when it was written: 6, 3 and 9 passed, ruff and `xarch check --strict` clean.
<!-- task-pipeline: validated -->
