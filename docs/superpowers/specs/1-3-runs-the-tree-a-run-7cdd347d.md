# 1.3 runs: the tree a run with rows plans from

Card `7cdd347d`, plan key `live-board-2/built-tree`, plan task A2 (its `built_tree` and `reopened_stories` half; the
`RecordedWork` and `recorded_work` half is already on `HEAD`, commit `86bd8bd2`).

## Goal

Two pure functions in a new `unlit/modules/runs/application/logic/built_tree.py`:

- `built_tree(root: CardNode, recorded: RecordedWork) -> CardNode` turns the board's milestone tree into the tree a run
  that has rows plans from.
- `reopened_stories(root: CardNode, plan: Census) -> list[str]` names the stories whose `done` card must be opened
  again.

Neither reads or writes the board, the run store, git or the clock.

## Inherited constraints

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
(read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
on the same branch.

| Constraint | Source |
| --- | --- |
| A card this run built is not built again because the board missed its `done` mark (`R-ONCE`). | spec requirements table, line 95; D5 rule 1, lines 271-273 |
| A card canceled or archived while it was built stays a link of its story's stack in every later plan (`R-KEPT`). | spec line 96; D5 rule 1, lines 268-271 |
| A card added under a `done` story is run, whoever closed the story (`R-REOPEN`). | spec line 98; D5 rule 3, lines 275-278 |
| A person who wants a built card built again sets it to `todo`. | D5 rule 1, line 273 |
| `built_tree` gives a new tree; the board's tree is not changed. | spec §6.1, line 454; plan Task A2, lines 146-150 |
| The "not kept when another `done` row of its story records the same base" exception is already folded into `RecordedWork.kept`. | D5 rule 1, lines 269-271; `unlit/modules/runs/domain/census.py` `RecordedWork` docstring |
| Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card. | plan "Global constraints", lines 32-60; repository `CLAUDE.md` |

Where this card differs from the parent spec or plan, this card is right (the card says so). Two such differences:

1. `reopened_stories` takes a second argument, `plan: Census`, the census of the built tree. The parent spec (line 456)
   and plan (line 151) give it the tree alone. Reason: a `done` story whose only open-looking subtask is a built card
   with a missed mark (rule 2 below) has nothing to build; it must not be opened, because no lane would close it again.
2. The parent spec §6.1 line 454 names "rules 1 and 3 of D5"; the card's rule 2 (the missed `done` mark) is the second
   sentence of D5 rule 1 (lines 271-273). Both are in scope.

## Status words

From `unlit/modules/runs/application/logic/card_status.py`, all compared in any case:

- **out of play**: `canceled` or `archived` (`is_out_of_play`);
- **finished**: `done` or `merged` (`is_finished`);
- **open**: neither finished nor out of play.

The words `done` and `in_progress` in the rules below are also compared in any case. A status this card writes is the
lower-case word `done` or `in_progress`.

## Behaviour

### Shape walked

`root` is the milestone card. Its `children` are the stories; each story's `children` are its subtasks. Only these two
levels are read by the rules. The root's own status, and any node below a subtask, is copied unchanged.

### `built_tree(root, recorded) -> CardNode`

Answers a new tree with the same nodes, in the same order, with the same fields, except the statuses the rules below
set. Rules 1 and 2 are applied to every subtask first; rule 3 reads the subtasks as rules 1 and 2 left them.

1. **Kept.** A subtask whose id is in `recorded.kept` and whose status is out of play reads `done`. Its work is in the
   stack, so it stays a link.
2. **Missed mark.** A subtask whose id is a key of `recorded.branches` and whose status is `in_progress` reads `done`.
   The board missed its mark; without this the card is built a second time.
3. **Reopened.** A story whose status is `done` (not `merged`) and that has at least one open subtask reads
   `in_progress`. It does so whatever any row says (the story's id may or may not be in `recorded.stories`) and
   whoever closed it. No rule reads a story's own row.

Everything else is unchanged, in particular:

- a built subtask (key of `recorded.branches`, in `kept` or not) set back to `todo` stays `todo`: a person wants it
  built again;
- a subtask in `in_progress` whose id is not a key of `recorded.branches` stays `in_progress`;
- an out-of-play subtask whose id is not in `recorded.kept` stays out of play (whether or not it is a key of
  `recorded.branches`);
- a `merged` story stays `merged`, whatever its subtasks;
- a `done` story whose subtasks are all finished or out of play (after rules 1 and 2) stays `done`;
- a story with no subtasks keeps its status;
- an id of `recorded` that matches no subtask (a story, the root, a card not on the tree) changes nothing.

**Purity.** `root`, every node under it, every `children` and `blocked_by` list, and `recorded` are unchanged after
the call, and the answer shares no node or list with `root`: changing the answer later does not change `root`.

### `reopened_stories(root, plan) -> list[str]`

`root` is the board's own tree (not the built one); `plan` is the census of the built tree, as
`flatten_milestone(built_tree(root, recorded), ...)` makes it.

Answers the ids of the stories in `root.children` whose status in `root` is `done` (not `merged`) and whose
`StoryPlan` in `plan` (matched by id) has status `in_progress`, in the order of `root.children`. A story with no
`StoryPlan` in `plan` is not answered. No story: an empty list. Neither argument is changed.

### Error paths

None of its own: both functions are total over a well-formed `CardNode` and `RecordedWork`/`Census`. They raise
nothing; invalid nodes cannot be built (pydantic refuses an empty `id` or `status`).

## Tests

One new file, `tests/modules/runs/application/logic/test_built_tree.py`, **unit tier**: both functions are pure logic
under `application/logic/`, so `xarch where` puts their test beside the other `logic/` unit tests; no wiring, store,
git or clock is involved. Tables are `pytest.mark.parametrize` with `pytest.param(..., id=<name>)`, as in
`tests/modules/runs/application/logic/test_recorded_work.py`. Trees are built with `a_card(id, status, children)` from
`tests/modules/runs/builders.py`; `RecordedWork(...)` is built directly. Nothing is added to `tests/fakes/`.

### `built_tree` table (one test, ids exactly as below)

Each row gives a milestone tree, a `RecordedWork`, and the expected `{card id: status}` of the answer for every story
and subtask.

| id | given | expected |
| --- | --- | --- |
| `a_kept_card_canceled_since_reads_done` | subtask `canceled`, id in `kept` and `branches`; story `in_progress` | subtask `done` |
| `archived_too` | subtask `archived` (mixed case, e.g. `Archived`), id in `kept` | subtask `done` |
| `a_built_card_set_back_to_todo_stays_todo` | subtask `todo`, id in `kept` and `branches` | subtask `todo` |
| `a_built_card_whose_done_mark_was_missed_reads_done` | subtask `in_progress`, id a key of `branches`, not in `kept` | subtask `done` |
| `a_card_in_progress_with_no_done_row_stays_so` | subtask `in_progress`, `recorded` empty | subtask `in_progress` |
| `a_canceled_card_that_is_not_kept_stays_out` | subtask `canceled`, id a key of `branches` but not in `kept` | subtask `canceled` |
| `a_done_story_with_a_new_card_reads_in_progress` | story `done`, one `done` subtask and one `todo` subtask, story id in `stories` | story `in_progress` |
| `whatever_closed_it` | story `done`, a `todo` subtask, `recorded` empty (no row for the story) | story `in_progress` |
| `a_merged_story_stays_merged` | story `merged`, a `todo` subtask | story `merged` |
| `a_done_story_with_only_canceled_cards_open_stays_done` | story `done`, one `done` subtask, one `canceled` subtask not in `kept` | story `done`, subtask `canceled` |

### `the_given_tree_is_not_changed` (own test)

A tree where every rule fires (a kept canceled subtask, a missed-mark subtask, a `done` story with a `todo` subtask).
After `built_tree`, `root` equals a deep copy taken before the call; and setting a status on a node of the answer
leaves `root` equal to that copy.

### `reopened_stories` table (one test, ids exactly as below)

Each row gives a board tree and a `RecordedWork`; the census is `flatten_milestone(built_tree(root, recorded),
recorded.branches)`, real code, so the census is the one a run would plan from.

| id | given | expected |
| --- | --- | --- |
| `none` | every story `todo` or `in_progress`, or `done` with all subtasks finished | `[]` |
| `two_in_board_order` | three stories, the first and third `done` with a `todo` subtask, the second `done` and finished | `[first, third]`, in `root.children` order |
| `a_done_story_whose_one_card_missed_its_mark_is_not_opened` | story `done`, its only open-looking subtask `in_progress` with id a key of `branches` | `[]` |

### Review focus (inputs the tables do not pin; the planner adds a row for each to the owning table)

1. Mixed-case `Done`/`IN_PROGRESS` on a story or subtask: rules match in any case; a row `a_done_story_in_mixed_case_reads_in_progress`.
2. A `done` story with a `blocked` subtask: `blocked` is open, so the story reads `in_progress`.
3. A subtask in `kept` whose status is `done` already: stays `done` (no-op).
4. A story or root id placed in `recorded.kept`: the story or root status is unchanged.
5. A `done` story in `root` missing from `plan` (`reopened_stories`): not answered.

## Out of scope

- Writing any status on the board, including the `in_progress` write on a reopened story (card 1.11).
- The preflight and the shape check that read the built tree (card 1.6).
- `RecordedWork` and `recorded_work` (already on `HEAD`, card 1.2); `flatten_milestone` and `SubtaskPlan.branch`
  (already on `HEAD`, an earlier card).
- D11 built-work problems and D12 stack links (`built_work.py`, `stack_links.py`): sibling cards.
- Any edit to `unlit/modules/runs/domain/models.py`, `unlit/modules/runstore/domain/`, `live_board_service.py`,
  `board_preflight_service.py`, `board_milestone_service.py`, `board_run_service.py`; any new event kind, run status,
  command or exit code.

## Stop conditions

- A rule here needs the story's own row: none does, so the card proceeds.
- The change passes 300 changed lines (`git diff -M --numstat`), or an existing test fails: stop and report.

## For the planner

- Files: create `unlit/modules/runs/application/logic/built_tree.py` and
  `tests/modules/runs/application/logic/test_built_tree.py`; nothing else. Estimate about 180 lines.
- One task: both functions and the test file together (a new `logic/` file without its test fails
  `guards.dead-code.untested`).
- Build the answer with `CardNode.model_copy(update={...})` over copied children lists, never by assigning to `root`'s
  nodes. Reuse `is_finished` and `is_out_of_play` from `card_status.py`; do not copy their sets.
- Import only from `unlit/modules/runs/domain/` and `unlit/modules/runs/application/logic/` (run
  `uv run xarch where unlit/modules/runs/application/logic/built_tree.py` first).
- Follow the plan format of the writing-plans methodology (header, Global Constraints copied from the table above,
  Review Focus with the five lines above, TDD steps).
