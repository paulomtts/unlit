# 1.5 runs: which finished cards must be looked up in git

Card `3177906a`, plan key `live-board-2/stack-links`, plan task A3 (its `StackLink` and `links_to_check` half;
`built_work_problems` is the sibling card 1.4, `a7b44652`, on `HEAD`). Blocked by card `a7b44652`.

## Goal

One frozen value and one pure function:

```
@dataclass(frozen=True)
class StackLink:                      # unlit/modules/runs/domain/census.py
    card: SubtaskPlan
    before: tuple[SubtaskPlan, ...]
    needed: bool

links_to_check(census: Census, recorded: RecordedWork) -> list[StackLink]
                                      # unlit/modules/runs/application/logic/stack_links.py (new)
```

`links_to_check` names every finished card of the plan `census` that the run whose rows gave `recorded` did not build,
with the cards before it in its story and whether a missing branch for it must refuse the plan. It reads no board, run
store, git or clock, raises nothing of its own, and changes none of its arguments.

## Inherited constraints

Parent spec: `docs/superpowers/specs/2026-12-27-live-board-2-design.md` on the local branch `docs/live-board-2-spec`
(read with `git show docs/live-board-2-spec:<path>`). Parent plan: `docs/superpowers/plans/2026-12-27-live-board-2.md`
on the same branch. Line numbers are of those files on that branch.

| Constraint | Source |
| --- | --- |
| Every finished card this run did not build is looked up; a missing branch is refused when an unbuilt card would stack on it, or when it is the last card of a story this run has a row for; else it is left to Integrate (`R-LINK`). | spec requirements table, line 100 |
| Every such card is looked up, not only the last one (two cards built elsewhere, one on `main`, the next on it: a look at the last alone loses work). | D12, lines 406-408 |
| The branch-missing rule: refused when the next subtask of its story is not finished, or when it is the last subtask of a story this run has a row for. | D12, lines 399-401 |
| `StackLink(card, before, needed)`: a card D12 looks up, the cards before it, nearest first, and whether its missing branch is refused. Lives in `domain/census.py`. | spec §6.1, lines 446-447; plan Task A3, line 179 |
| `links_to_check(census, recorded) -> list[StackLink]` in `L/stack_links.py`. | spec §6.1, lines 459-460; plan Task A3, lines 180-182 |
| The seven test names, verbatim. | plan Task A3, lines 189-191; the card |
| Gates `uv run pytest -q -n 4`, `uv run ruff check`, `uv run xarch check --strict`; ≤300 changed lines; no `#` comments; contract-only docstrings; a new `logic/` file has its unit test in the same card; no edit of `domain/models.py`, `runstore/domain/` or the four named board services; no event kind, status, command or exit code. | plan "Global constraints", lines 32-57; repository `CLAUDE.md` |

Where this card differs from the parent spec or plan, this card is right.

## Words

- **Finished**: status `done` or `merged`, in any case: `is_finished` of
  `unlit/modules/runs/application/logic/card_status.py`. This card reuses it; it does not define its own set.
- **Built by this run**: the subtask's id is a key of `recorded.branches` (its row in this run is `done`).
- **Next subtask**: the subtask right after it in its story's `subtasks` list. The census is flattened from
  `built_tree`, so canceled and archived cards are already gone, and a canceled card this run keeps reads `done`
  (spec §6.1, lines 454-455; `flatten_milestone` drops out-of-play cards). The function takes the census as it is; it does not filter it again.

## Behaviour

1. Stories are walked in the order of `census.stories`; inside each story, subtasks in the order of `subtasks`. The
   answer keeps that order.
2. A subtask yields exactly one `StackLink` when it is finished and its id is not a key of `recorded.branches`. No
   other subtask yields one: not an open one, not one this run built. Every qualifying subtask yields its link, the
   last of a run of finished cards and every one before it alike.
3. `card` is the census's own `SubtaskPlan` for that subtask (equal to it, `branch` included).
4. `before` holds every subtask before it in the same story, nearest first: the one right before it, then the one
   before that, down to the first. It includes subtasks this run built and subtasks that are not finished (the git
   look-up of card 1.8 picks the nearest one whose branch exists). It is `()` for the first subtask of a story. It
   never holds a subtask of another story.
5. `needed` is `True` when either holds:
   - it has a next subtask and that subtask is not finished (an unbuilt card would stack on it);
   - it is the last subtask of its story and the story's id is in `recorded.stories`.

   Otherwise `needed` is `False`: its next subtask is finished, or it is last in a story the run has no row for. A
   missing branch is then left to Integrate.
6. A census with no stories, a story with no subtasks, or a census whose finished subtasks were all built by this run
   gives `[]`.
7. Keys of `recorded.branches` or ids in `recorded.stories` that the census does not hold are ignored. `recorded.kept`
   is not read.
8. The function raises nothing of its own and changes neither argument.

`StackLink` is a frozen dataclass: assigning a field raises `AttributeError`; two links with equal fields are equal.
Its docstring states what each field means, in the style of the other classes in `census.py`. The docstring of
`links_to_check` states rules 1 to 5.

## Error paths

There are none of its own. The function takes well-formed `Census` and `RecordedWork` values; a status that is neither
finished nor known is simply "not finished". No refusal text is built here.

## Tests

| Test | Tier | Why this tier |
| --- | --- | --- |
| `tests/modules/runs/application/logic/test_stack_links.py`: one `pytest.mark.parametrize` table over `(census, recorded, expected)`, ids below | unit (`TL`) | `links_to_check` is a pure rule over values; nothing to wire, no edge to fake. The plan puts every `L/` rule under a unit table. |
| `tests/modules/runs/domain/test_census.py`: a `StackLink` is frozen and holds its values | unit (`TD`) | A domain value class; the file already checks every other census value this way, and it makes `StackLink` reached by a test of its own module. |

Table ids (each `expected` is the full list, compared by equality, so order and every field are checked). Builders
`a_plan_id`, `a_plan_subtask`, `a_plan_story` from `tests/modules/runs/builders.py`; `RecordedWork` built directly,
`kept=frozenset()`:

- `every_finished_card_was_built_by_this_run`: a story of two `done` cards, both keys of `branches`, then a `todo`
  card; story in `stories` → `[]`.
- `a_finished_card_before_an_open_one_is_needed`: story `[done 11, todo 12]`, nothing built, story not in `stories` →
  one link for 11, `before=()`, `needed=True`.
- `the_last_card_of_a_story_the_run_has_a_row_for_is_needed`: story `[done 11 (built), done 12]`, story in `stories` →
  one link for 12, `before=(11,)`, `needed=True`.
- `the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed`: the same story, not in `stories`, 11 not built →
  links for 11 (`needed=False`, its next is finished) and 12 (`needed=False`).
- `a_first_card_has_none_before_it`: story `[merged 11, todo 12]` (also proves `merged` counts as finished) → link for
  11 with `before=()`.
- `a_finished_card_between_two_finished_ones_is_looked_up_and_not_needed`: story `[done 11 (built), done 12, done 13 (built), todo 14]`
  → one link for 12, `before=(11,)`, `needed=False`; 11 and 13 yield nothing.
- `the_cards_before_are_nearest_first`: story `[done 11 (built), todo 12, DONE 13, todo 14]` plus a second story whose
  cards must not appear in `before` → link for 13 with `before=(12, 11)`, `needed=True`; the upper-case status proves
  the comparison is in any case.

The card's case that every finished card is listed, not only the last, is held by
`the_last_card_of_a_story_the_run_has_no_row_for_is_not_needed` (two links from one run of finished cards); the
planner may add one more id, `two_stories_keep_their_order`, if a row in the table does not already span two stories
with links in both.

## Out of scope

- Any git: whether a branch exists or holds another (card 1.8, `StoryCensusService.unlinked`, plan line 225).
- Any refusal or its text, and wiring `links_to_check` into the preflight or replan (card 1.9, plan lines 248-250).
- `built_work_problems` (card 1.4, done), `recorded_work`, `built_tree` (earlier cards).
- No edit of `SubtaskPlan`, `RecordedWork`, `card_status.py`, `domain/models.py` or the board services.

## Stop condition

Stop and say so if the rule turns out to need a git answer: it must stay pure. Stop if the change would pass 300
changed lines (`git diff -M --numstat`); the estimate is about 160.
