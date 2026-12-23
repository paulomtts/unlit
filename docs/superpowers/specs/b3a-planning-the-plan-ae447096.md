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
