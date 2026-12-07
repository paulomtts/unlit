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
