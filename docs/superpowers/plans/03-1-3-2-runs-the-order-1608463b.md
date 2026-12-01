# 03.1.3.2 runs: the order of stories and subtasks — spec

Card `1608463b`, milestone 1 (inner rings) of phase 03, blocked by card `18f9fc75` (the census, done at `bb12db9`,
its test map at `e989a84`). Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as
*design*, by line). Source: `am` at `74cc2a0`, the read-only checkout `/home/mtts/Code/agent-manager-pin`, cited as
`am:<path>:<line>` with paths under `src/agent_manager/` and `tests/`. Never edit, import or install it.

## Intent

`am:dag.py` (418 lines) comes over with its 101 test functions (`am:tests/test_dag.py`). Built on the census
(`StoryPlan`, `SubtaskPlan`, `is_finished`, `is_out_of_play`, `CardNode`), it answers, without touching anything
outside the process:

- what a card's derived names are: `short_id`, `slugify`, `task_stem`, `task_branch`;
- what work is left: `is_subtask_done`, `is_story_closed`, `remaining_subtasks`;
- in what levels stories run: `topological_levels`, `compute_levels` (dispatch), `compute_integrate_levels`
  (integrate), with `DependencyCycleError` on a cycle;
- whether the stories' blocker edges cycle at all: `assert_no_blocker_cycles`;
- which milestone roots are open and in what levels they stand: `milestone_is_open`, `board_levels`;
- where each story's stack roots and ends, and what each subtask's branch stacks on: `RootPlan`, `subtask_branch`,
  `base_branch_name`, `story_tip`, `story_root`, `stack_bases`.

The behaviour stays exactly that of `am`, every message byte for byte. Only the layout changes, along the profile's
parts: `am`'s one file becomes one file per rule. The layout below was confirmed with `uv run xarch where` and by a
trial in this worktree (since removed): every file below, each reached by a test file, left `uv run xarch check
--strict` and `uv run ruff check` green, with no `strict:` finding and no no-twins finding (the board's own
`BlockCycle`, `unlit/modules/board/domain/errors.py:60`, is not a twin of `DependencyCycleError`). The trial also
showed that a logic file with no test file that imports it is a `weak` finding (`guards.dead-code.untested`), so
every new logic file gets its own test file.

## Inherited constraints

| Constraint | Source |
|---|---|
| Pure code goes to `domain/` or `application/logic/`; code that touches the outside goes behind a port | design l. 138-140; card |
| `dag` belongs to the `runs` module, the only home of `grafo`; `dag` itself does not import `grafo`, and must not here | design l. 147; card |
| `dag` is one of milestone 1's pure parts ("planning and ordering"), proved by reshaped tests with the test map | design l. 171; card |
| A move may change layout, never behaviour | design l. 161-162; card |
| No `#` comments, contract-only docstrings, every guard on | design l. 60; card |
| The engine speaks as `unlit`: where `am` writes `am`/`brd`/`AM_`/`am-key:` in text a person, an agent or a repository sees, write `unlit`/`UNLIT_`/`unlit-key:`. No other word changes | design l. 112-119; card |
| `pydantic` only where the profile allows it (never in `application/logic/`); `pygents` and `grafo` not used | design l. 57-59, 152-154; card |
| Tests are reshaped into this repository's tiers and shapes: no private names, no exemption, no new tier | design l. 89-93, 177-181; card |
| The test map: every `am` test listed against the `unlit` test that proves the same thing, or `left` with the reason; a behaviour no `unlit` test proves is a finding | design l. 186-191; card |
| `tests/scenario/` (milestone 0's recordings) is frozen | design l. 192; card |
| No command is added; nothing is wired into `unlit/cli/` or `unlit/bootstrap/` | card |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of this card | design l. 54-56; card |

## Placement (verified with `uv run xarch where` and the trial)

| `am` name (`am:dag.py` line) | Goes to | Why |
|---|---|---|
| `DependencyCycleError` (135) | `unlit/modules/runs/domain/errors.py`, appended after `CensusOrderError` | The domain litmus: "the errors the module's rules raise, each named for the module's thing". A direct `ValueError` subclass, as in `am`. |
| `RootPlan` (304) | `unlit/modules/runs/domain/stack.py` (new) | A value the module's rules return. A frozen stdlib `dataclass` with a `Literal` kind, as in `am` (not pydantic), like `domain/census.py`. Only `runs` names it, so it is not published. |
| `_HEX32`, `short_id` (42-52) | `unlit/modules/runs/application/logic/short_id.py` (new) | One file per rule. `_HEX32` stays private. |
| `_NON_SLUG`, `slugify` (55-68) | `unlit/modules/runs/application/logic/slugify.py` (new) | One file per rule. Not `kernel/logic/`: no other module needs it yet. |
| `_field`, `task_stem`, `task_branch` (71-87) | `unlit/modules/runs/application/logic/task_branch.py` (new) | One rule, a card's task name; `_field` stays private there. |
| `is_subtask_done`, `is_story_closed`, `remaining_subtasks` (95-126) | `unlit/modules/runs/application/logic/story_doneness.py` (new) | One rule, what is left of a story. The level rules import the two public names they need. |
| `topological_levels`, `compute_levels`, `compute_integrate_levels` (144-196) | `unlit/modules/runs/application/logic/story_levels.py` (new) | One rule, the stories' dependency levels; the two entry points share the engine. |
| `_has_open_descendant`, `milestone_is_open` (199-224) | `unlit/modules/runs/application/logic/milestone_is_open.py` (new) | One rule; `_has_open_descendant` stays private there. |
| `board_levels` (227-256) | `unlit/modules/runs/application/logic/board_levels.py` (new) | One rule; imports `milestone_is_open`. It keeps its own loop over `CardNode`, as in `am`, rather than reuse `topological_levels` (a layout change only would be allowed, but its message differs and its records differ: keep it as it is). |
| `assert_no_blocker_cycles` (263-295) | `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` (new) | One rule; its inner `walk` stays a nested function. |
| `subtask_branch`, `base_branch_name`, `story_tip`, `story_root`, `stack_bases` (322-418) | `unlit/modules/runs/application/logic/stack_geometry.py` (new) | One rule, the stack geometry. `story_tip` and `story_root` call each other, so they share one file; `stack_bases` and the two branch namers belong to the same geometry. |

`unlit/modules/runs/application/logic/__init__.py` exists (empty) and stays as it is. `tests/modules/runs/application/`
and `tests/modules/runs/application/logic/` already have their `__init__.py`.

### Files

| File | Action |
|---|---|
| `unlit/modules/runs/domain/errors.py` | append `DependencyCycleError` |
| `unlit/modules/runs/domain/stack.py` | new |
| `unlit/modules/runs/application/logic/short_id.py` | new |
| `unlit/modules/runs/application/logic/slugify.py` | new |
| `unlit/modules/runs/application/logic/task_branch.py` | new |
| `unlit/modules/runs/application/logic/story_doneness.py` | new |
| `unlit/modules/runs/application/logic/story_levels.py` | new |
| `unlit/modules/runs/application/logic/milestone_is_open.py` | new |
| `unlit/modules/runs/application/logic/board_levels.py` | new |
| `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` | new |
| `unlit/modules/runs/application/logic/stack_geometry.py` | new |
| `tests/modules/runs/builders.py` | add builders (existing ones untouched) |
| `tests/modules/runs/domain/test_errors.py` | add one test (existing tests untouched) |
| `tests/modules/runs/domain/test_stack.py` | new, unit |
| `tests/modules/runs/application/logic/test_short_id.py` | new, unit |
| `tests/modules/runs/application/logic/test_slugify.py` | new, unit |
| `tests/modules/runs/application/logic/test_task_branch.py` | new, unit |
| `tests/modules/runs/application/logic/test_story_doneness.py` | new, unit |
| `tests/modules/runs/application/logic/test_story_levels.py` | new, unit |
| `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py` | new, unit |
| `tests/modules/runs/application/logic/test_stack_geometry.py` | new, unit |
| `tests/modules/runs/application/logic/test_board_levels.py` | new, unit |
| `tests/modules/runs/application/logic/test_milestone_is_open.py` | new, unit |
| `docs/project/engine-test-map/test_dag.md` | new |

Imports: `StoryPlan`, `SubtaskPlan` from `unlit.modules.runs.domain.census`; `CardNode` from
`unlit.modules.runs.domain.published`; `DependencyCycleError` from `unlit.modules.runs.domain.errors`; `RootPlan` from
`unlit.modules.runs.domain.stack`; `is_finished`, `is_out_of_play` from
`unlit.modules.runs.application.logic.card_status`; each sibling rule by its full path under
`unlit.modules.runs.application.logic`. Who imports whom:

- `task_branch.py` ← `short_id.py`, `slugify.py`
- `story_doneness.py` ← `card_status.py`
- `story_levels.py` ← `card_status.py` (`is_out_of_play`), `story_doneness.py` (`is_story_closed`, `remaining_subtasks`)
- `milestone_is_open.py` ← `card_status.py`
- `board_levels.py` ← `milestone_is_open.py`
- `stack_geometry.py` ← `short_id.py`, `task_branch.py`, `domain/stack.py`

No new file imports `re` other than `short_id.py` and `slugify.py`, nor `pydantic`, `grafo`, `pygents`, or anything
in `uses.never`.

## Behaviour

Unless a line below says otherwise, each function behaves exactly as `am:dag.py` at the cited line, with the same
signature, the same parameter names (`slugify`'s `max` included) and the same defaults. Every message keeps its
`dag: ` prefix and its em dash (`—`, U+2014) where it has one.

### B1. `short_id(card_id: object) -> str` (`am:dag.py:42-52`)

- Not a `str`: `ValueError(f"not a card id: {card_id!r}")`.
- Every `-` is removed; the rest must be exactly 32 hex digits, either case (`^[0-9a-fA-F]{32}$`), else the same
  `ValueError`. So a dashless UUID and a UUID with dashes anywhere both pass; an 8-hex or 16-hex string fails.
- Returns the first 8 hex digits, lowercased.

### B2. `slugify(title: object, max: int = 24) -> str` (`am:dag.py:55-68`)

- `None` reads as `""`; anything else as `str(title)`. Lowercased; every run of characters outside `a-z0-9`
  (non-ASCII letters included) becomes one `-`; leading and trailing `-` stripped.
- No longer than `max`: returned whole.
- Longer: cut to `max`, then back to the last `-` in the cut when that `-` is past position 0; with no such `-`, the
  hard cut stands. Trailing `-` stripped. The result is never longer than `max` and never ends in `-`.

### B3. `task_stem(card: object) -> str`, `task_branch(prefix: str, card: object) -> str` (`am:dag.py:71-87`)

- A card is read as a `Mapping` (`card.get(name)`) or else by attribute (`getattr(card, name, None)`); a missing
  field reads as `None`.
- `task_stem`: `f"{slugify(title)}-{short_id(id)}"`, or `short_id(id)` alone when the slug is empty. A missing or bad
  id raises `short_id`'s `ValueError`.
- `task_branch`: `f"{prefix}/task-{task_stem(card)}"`.

### B4. Doneness, `story_doneness.py` (`am:dag.py:95-126`)

- `is_subtask_done(subtask: SubtaskPlan) -> bool` and `is_story_closed(story: StoryPlan) -> bool`: `is_finished` of
  the record's `status` (`done` or `merged`, any case; `None` is `False`).
- `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]`: `[]` when the story is closed; else its subtasks, in
  the given order, that are neither finished nor out of play. Never re-sorted. The same `SubtaskPlan` objects.

### B5. Story levels, `story_levels.py` (`am:dag.py:144-196`)

- `topological_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]`: a story is ready once each of its
  `blocked_by` ids (`None` reads as none) is outside `stories` or already placed. Each round, every ready story, in
  input order, forms the next level. The same objects come back; the input list is not touched. `[]` gives `[]`.
  When a round finds no ready story: `DependencyCycleError(f"dag: dependency cycle among stories {listed}")`,
  `listed` being `#<id>` for each still-unplaced story, in input order, joined by `", "`. A self-block is such a
  cycle.
- `compute_levels(stories)`: `topological_levels` of the stories that are not closed, not out of play, and have
  `remaining_subtasks`. A dropped story's id is then outside the set, so what it blocked is not held back by it.
- `compute_integrate_levels(stories)`: `topological_levels(stories)`, every story.

### B6. `assert_no_blocker_cycles(stories: list[StoryPlan]) -> None` (`am:dag.py:263-295`)

Depth-first from each story in input order, following only blocker ids that are stories in `stories` (in
`blocked_by` order, `None` as none), marking each `visiting` then `done`. Meeting a `visiting` story raises
`DependencyCycleError(f"dag: dependency cycle among stories {joined} — no stack can be rooted until it is broken")`,
`joined` being `#<id>` for the trail from that story's first appearance in the current path, then that story again,
joined by `" -> "`. So a two-cycle found from `a` reads `#a -> #b -> #a`, a self-block `#a -> #a`, and a story that
only leads into a cycle is not named. A finished story's edges count. Returns `None` when there is no cycle.

### B7. Open milestones, `milestone_is_open.py` and `board_levels.py` (`am:dag.py:199-256`)

- `milestone_is_open(root: CardNode) -> bool`: the root is not finished, not out of play, and some card under it, at
  any depth, is in play and not finished. An out-of-play card's whole subtree is skipped (an open card under a
  canceled one does not count). A finished card with an open card below it counts through that card.
- `board_levels(roots: list[CardNode]) -> list[list[CardNode]]`: the roots `milestone_is_open` keeps, levelled as in
  B5 by their `blocked_by` among the kept roots (a dropped root's id releases what it blocked; a duplicated blocker
  id counts once in effect). Same objects, input untouched, `[]` for `[]`. A cycle:
  `DependencyCycleError(f"dag: dependency cycle among milestones {listed}")`, `listed` as in B5.

### B8. Stack geometry, `stack_geometry.py` and `domain/stack.py` (`am:dag.py:304-418`)

- `RootPlan(kind: Literal["base", "tip", "merged"], branch: str, blockers: tuple[str, ...])`: a frozen dataclass,
  equal by value; assigning a field raises `dataclasses.FrozenInstanceError`.
- `subtask_branch(prefix, subtask) -> str`: exactly `task_branch(prefix, subtask)`, its `ValueError` included.
- `base_branch_name(prefix, story) -> str`: `f"{prefix}/base-{short_id(story.id)}"`; a story id that is not a card
  id raises `short_id`'s `ValueError`.
- `story_root(story, stories_by_id, prefix, base_branch, seen=None) -> RootPlan`: a fresh `set()` when `seen` is
  `None`. A story already in `seen`: `DependencyCycleError(f"dag: dependency cycle reached story #{story.id} while
  computing its stack root")`. Otherwise the story is added to `seen`; its blockers are its `blocked_by` ids
  (`None` as none), de-duplicated keeping first position, kept only when they are keys of `stories_by_id`. None:
  `RootPlan("base", base_branch, ())`. Two or more: `RootPlan("merged", base_branch_name(prefix, story),
  blockers)`. Exactly one: `RootPlan("tip", story_tip(<that blocker>, ..., seen), blockers)`. A blocker's status
  never matters.
- `story_tip(story, stories_by_id, prefix, base_branch, seen=None) -> str`: the `subtask_branch` of the story's last
  subtask, whatever its status; for a story with no subtasks, `story_root(...).branch` with the same `seen`.
- `stack_bases(story, stories_by_id, prefix, base_branch) -> dict[str, str]`: the root is computed first, even for a
  story with no subtasks (so its errors surface); then each subtask id, in subtask order, maps to the root branch
  (the first) or to the `subtask_branch` of the subtask just before it in the full list, whatever its status. A
  malformed subtask id raises `short_id`'s `ValueError`.
- `DependencyCycleError` is a direct `ValueError` subclass.

### B9. Text and docstrings

- No module docstrings (`am:dag.py:1-32` goes). No `#` comments, no section banners ("Port of orchestrator.js",
  "doneness", "Cut at a word boundary", the `state` comment, "Only blockers inside this milestone"). No
  `# type: ignore`.
- Public names keep `am`'s docstrings cut to the contract. Drop: `orchestrator.js`, the 2026-08-17 outage story,
  `cli.HANDLED`, `CLAUDE.md`, "Internal state, so a dataclass", "an earlier orchestrator ...", and every mention of
  `orchestrate.milestone_bases` or why a design was chosen. Where a docstring says `brd status` or `brd`, write "board
  status" or "the board" (no text in `dag.py` that a person, agent or repository sees says `am`, `brd` or `AM_`, so
  no message changes). Keep the "run `assert_no_blocker_cycles` first" precondition in `story_tip`, `story_root` and
  `stack_bases`: it is contract.
- Suggested docstrings: `DependencyCycleError`: "The `blocked_by` edges among stories, or among milestone roots,
  form a cycle, so no order exists."; `RootPlan`: `am`'s text at l. 306-314 without its last sentence.
- Private helpers (`_field`, `_has_open_descendant`) and the nested `walk` carry no docstring.

### Error paths

| Refusal | Raised by | Type | Message |
|---|---|---|---|
| a card id that is not a `str`, or not 32 hex digits once dashes are removed | `short_id`, and through it `task_stem`, `task_branch`, `subtask_branch`, `base_branch_name`, `story_tip`, `story_root`, `stack_bases` | `ValueError` | `not a card id: <repr>` |
| a cycle among the stories being levelled | `topological_levels`, `compute_levels`, `compute_integrate_levels` | `DependencyCycleError` (a `ValueError`) | B5 |
| a cycle among the stories' in-milestone blockers | `assert_no_blocker_cycles` | `DependencyCycleError` | B6 |
| a cycle among open milestone roots | `board_levels` | `DependencyCycleError` | B7 |
| the stack-root walk meets a story twice | `story_root`, `story_tip`, `stack_bases` | `DependencyCycleError` | B8 |

Nothing else raises. The doneness predicates and `milestone_is_open` never raise.

## Tests

Every test is **unit tier**: each lives under `tests/modules/runs/application/logic/` or `tests/modules/runs/domain/`,
which `xarch where` gives the unit tier. Each builds records in memory and calls a pure function, with no I/O, no
clock and no fakes (`docs/project/testing.md` §1, §3.1). A logic test imports only `runs`' `application/logic/` and
`domain/`, `kernel/`, `pytest`, `dataclasses` and `tests/modules/runs/builders.py`; a domain test the same without
`application/logic/`.

### Reshaping rules

- Every `#` comment, section banner, docstring of a test or helper (`_story`, `_gsub`, `_story_id`, `_root`,
  `_CardObject`, the two test docstrings at l. 484 and 842) and every `# type: ignore[misc]` of `am`'s file is
  dropped.
- `from agent_manager... import X` becomes a direct import of `X` from its new file.
- Every `am` test keeps its name and every assertion it makes, unless a rule below says how it changes.
- A loop over cases in a test body becomes a `parametrize` table. Every row of every table, `am`'s existing tables
  included, is a `pytest.param(..., id="<a sentence stating the outcome>")` (`testing.md` §5.2, §5.3). `am`'s
  `FINISHED` and `OUT_OF_PLAY` lists become rows written out in each table (`done`, `merged`, `MERGED`, `Done`;
  `canceled`, `archived`, `CANCELED`, `Archived`), each with an id such as `"a merged story is closed"`.
  - `test_slugify_never_exceeds_max_and_never_ends_in_a_dash:93`: a table over `(title, limit)`, the 9 pairs of
    `am`'s two loops.
  - `test_repeated_top_level_calls_each_get_a_fresh_seen:473`: the `for _ in range(2)` is unrolled into the two
    calls of each assertion, written twice in sequence.
  - `test_milestone_is_open:837`: `am`'s 11 rows, each id rewritten as a sentence (for example
    `"a todo root with an open child is open"`, `"a root whose only open card sits under a canceled card is not
    open"`).
- The tests that assert through `[id(x) for ...]` (l. 249, 661) keep that assertion: it compares object identities,
  in order.

### Builders, `tests/modules/runs/builders.py`

Added beside the existing `an_id`, `a_card_node`, `a_milestone_tree` (untouched), each argument defaulted
(`testing.md` §8.1):

- `a_card_uuid(hex8: str) -> str`: `f"{hex8}-0000-4000-8000-000000000000"`. `am`'s `_story_id(n)` becomes
  `a_card_uuid(f"{n:08x}")`.
- `a_subtask_plan(id: str, status: str = "todo", title: str | None = None) -> SubtaskPlan`: `title` defaults to
  `f"subtask {id}"` (`am`'s `_sub`). `am`'s `_gsub(title, hex8, status)` becomes
  `a_subtask_plan(a_card_uuid(hex8), status, title)`.
- `a_story_plan(id: str, blocked_by: list[str] | None = None, status: str = "todo", subtasks: list[SubtaskPlan] |
  None = None) -> StoryPlan`: `am`'s `_story`: title `f"story {id}"`, `blocked_by` a new list, subtasks
  `[a_subtask_plan(f"{id}1")]` when `None`.
- `a_diamond() -> list[StoryPlan]`: `am`'s `_diamond` (a; b, c blocked by a; d blocked by b and c), used by both
  `test_story_levels.py` and `test_assert_no_blocker_cycles.py`.
- `a_milestone_root(id: str, blocked_by: list[str] | None = None, status: str = "todo", children: list[CardNode] |
  None = None) -> CardNode`: `am`'s `_root`: title `f"milestone {id}"`, one todo child `CardNode(id=f"{id}-story",
  title="story", status="todo")` when `children` is `None`.
- `a_card(id: str, status: str = "todo", children: list[CardNode] | None = None) -> CardNode`: `am`'s `_card`, title
  `f"card {id}"`.

Local helpers stay in their test file as plain functions or constants: `ids(levels)` in `test_story_levels.py`;
`node_ids(levels)` in `test_board_levels.py`; `PREFIX = "m3"`, `BASE = "main"`, `by_id(*stories)` in
`test_stack_geometry.py`; `CARD` (`am` l. 30) in `test_task_branch.py` (`test_short_id.py` writes its id as a literal); in
`test_task_branch.py`, `am`'s `_CardObject` becomes a local `@dataclass class ACard` with `id: str` and
`title: str | None`, built positionally as before.

### Where each `am` test goes

All 101 `am` test functions move. Unless a rule above says otherwise, each keeps its name and assertions.

- `tests/modules/runs/application/logic/test_short_id.py`: l. 33, 37, 54.
- `tests/modules/runs/application/logic/test_slugify.py`: l. 59, 63, 67, 71, 75, 79, 83, 89, 93.
- `tests/modules/runs/application/logic/test_task_branch.py`: l. 101, 105, 109, 121, 127, 132.
- `tests/modules/runs/application/logic/test_story_doneness.py`: l. 166, 171, 177, 182, 746, 753 (753 also asserts
  `compute_levels([only]) == []`; it imports `compute_levels` for that).
- `tests/modules/runs/application/logic/test_story_levels.py`: l. 201, 206, 210, 215, 219, 225, 234, 239, 244, 249,
  257, 263, 269, 275, 284, 762, 768, 774.
- `tests/modules/runs/domain/test_errors.py`: l. 289, as `test_a_dependency_cycle_error_is_a_value_error`, a new
  standalone test (the existing table `test_a_census_refusal_is_a_value_error` is not touched).
- `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py`: l. 293, 300, 306, 315, 320, 326, 331.
- `tests/modules/runs/domain/test_stack.py`: l. 375.
- `tests/modules/runs/application/logic/test_stack_geometry.py`: l. 364, 370, 382, 387, 392, 397, 402, 409, 414,
  422, 430, 441, 452, 457, 467, 473, 483, 493, 502, 509, 520, 528, 542, 552, 557, 567, 578, 587 (587 also calls
  `assert_no_blocker_cycles`).
- `tests/modules/runs/application/logic/test_board_levels.py`: l. 637, 641, 646, 651, 656, 661, 669, 673, 679, 688,
  697, 702, 710, 715, 720, 729, 734, 780, 789, 801, 841 (841 also imports `milestone_is_open`).
- `tests/modules/runs/application/logic/test_milestone_is_open.py`: l. 837.

Count: 3 + 9 + 6 + 6 + 18 + 1 + 7 + 1 + 28 + 21 + 1 = 101.

`test_a_missing_blocked_by_is_read_as_no_blockers:402` and `test_doneness_treats_a_missing_status_as_not_done:171`
build `StoryPlan`/`SubtaskPlan` directly with `None`, as `am` does (the records are plain dataclasses, so `None`
passes).

### Added tests (Review Focus, below)

`am` matches every message with `match=` or `in`, so the `dag: ` prefix and the exact text are not pinned; and some
inputs are not exercised. Added, each standalone unless it says table:

- `test_short_id.py::test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars`:
  `short_id("A32AF74515EF45CDB52C64C19AE82C17") == "a32af745"`.
- `test_short_id.py::test_short_id_names_the_refused_value_in_its_message`: a table `(bad, message)`, rows `"nope"`
  → `"not a card id: 'nope'"` and `None` → `"not a card id: None"`, asserting `str(error) == message`.
- `test_story_levels.py::test_a_duplicated_blocker_does_not_hold_a_story_back`:
  `topological_levels([a_story_plan("a"), a_story_plan("b", ["a", "a"])])` gives ids `[["a"], ["b"]]`.
- `test_story_levels.py::test_a_level_cycle_message_is_exact`: `str(error) == "dag: dependency cycle among stories
  #a, #b"` for `[a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]`.
- `test_assert_no_blocker_cycles.py::test_a_three_story_cycle_is_reported_as_its_full_trail`: stories `a` blocked
  by `c`, `b` by `a`, `c` by `b`, in that order; `str(error) == "dag: dependency cycle among stories #a -> #c -> #b
  -> #a — no stack can be rooted until it is broken"`.
- `test_board_levels.py::test_a_milestone_cycle_message_is_exact`: `str(error) == "dag: dependency cycle among
  milestones #a, #b"` for `[a_milestone_root("a", ["b"]), a_milestone_root("b", ["a"])]`.
- `test_stack_geometry.py::test_the_stack_root_cycle_message_is_exact`: subtask-less `a` blocked by `b` and `b` by
  `a`; `story_root(a, ...)` raises with `str(error) == "dag: dependency cycle reached story #a while computing its
  stack root"`.
- `test_stack_geometry.py::test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base`: `a` and
  `b` each with one subtask; `c` (id `a_card_uuid("0000000c")`) blocked by `a` and `b`, no subtasks; `d` blocked by
  `c` with subtask `d1` (`a_subtask_plan(a_card_uuid("dddd0001"), title="d1")`). Then `story_root(d, ...) ==
  RootPlan("tip", "m3/base-0000000c", (c.id,))` and `stack_bases(d, ...) == {d1.id: "m3/base-0000000c"}`.

## The test map, `docs/project/engine-test-map/test_dag.md`

The shape of `docs/project/engine-test-map/test_census.md`:

1. Title `# Test map: \`am\` \`tests/test_dag.py\``, and a source line: `am` at `74cc2a0`, `tests/test_dag.py`,
   which tests `src/agent_manager/dag.py`; card `1608463b`.
2. `## Findings` at the top, holding exactly this finding: "`am`'s `DependencyCycleError` docstring
   (`am:dag.py:135-141`) says a command turns it into an `ok: false` envelope through `cli.HANDLED`. No `am` test
   proves that (`am:tests/test_dag.py:289` asserts only that it is a `ValueError`), and no command is added in this
   milestone, so no `unlit` test proves it either. Milestone 5 (the `run` command, design l. 175) must prove the
   envelope."
3. `## Where each name went`: the Placement table above.
4. `## Tests`: columns `am` test (`name:line`), verdict (`moved` / `added` / `left`), `unlit` test (`path::name`,
   full path from the repository root), note. One row for each of the 101 `am` test functions in `am`'s order, then
   one row per added test (8). A note says what changed when a test was reshaped (a loop became a table, a loop was
   unrolled, a list became rows, a test moved to a different file than its neighbours).

Row counts: 101 `am` rows, all `moved`, none `left`; then 8 `added` rows. `test_a_dependency_cycle_error_is_a_value_error`
in `test_errors.py` is where l. 289 moved, not an added row.

## Out of scope

- Every caller of `dag`: `orchestrate` (`milestone_bases`, dispatch and integrate loops), `bases`, `integration`,
  the `run` command, and the board read that yields `CardNode` roots (milestone 5; the board interface and its fake
  are roadmap item 3.7, a sibling card).
- Building any branch, worktree or merged base: this card only names them (git work is milestone 4/5).
- The census itself and `card_status.py` (card `18f9fc75`, done): used as they are, not changed.
- Publishing any name through `domain/published.py` or `contract/`: no other module needs one yet.
- `grafo`: `am`'s `dag.py` does not use it, and this card does not introduce it.
- Anything in `unlit/cli/`, `unlit/bootstrap/`, `tests/scenario/`, the profile, the guard test, and every existing
  test (the two existing test-side files touched, `tests/modules/runs/builders.py` and
  `tests/modules/runs/domain/test_errors.py`, only gain code).

## Calls flagged for the maintainer

1. **`short_id` and `slugify` stay in `runs`.** They are naming rules with little business meaning, which the kernel
   litmus might admit, but no other module needs them yet. If `workflow` (milestone 4, `steps/worktree`) needs them,
   they move to `kernel/logic/` then.
2. **`board_levels` keeps its own levelling loop** rather than reusing `topological_levels`: as in `am`, the two
   differ in record type and message, and the card forbids changing behaviour.
3. **`RootPlan` lives in `runs/domain/stack.py`**, a value the stack rules return, beside but not inside
   `domain/census.py`, which holds the census's own records.
4. **The doneness predicates and the levels sit in two files** (`story_doneness.py`, `story_levels.py`), not one:
   "what is left of a story" and "in what order stories run" are two rules, and `compute_levels` imports the first.

## Review Focus

1. A story that depends on a subtask-less story with two blockers must root on that story's merged base, not on the
   milestone base. Proved by the added
   `test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base`.
2. The cycle messages are what a person reads when a run refuses: each must be exact, `dag: ` prefix and em dash
   included. Proved by the four added exact-message tests (levels, three-story trail, milestones, stack root).
3. A card id stored without dashes must still give the same short id, and a refused value must be named in the
   message. Proved by the two added `short_id` tests.
4. A story listing the same blocker twice must not be held back a level. Proved by the added
   `test_a_duplicated_blocker_does_not_hold_a_story_back` (and, for roots, `test_a_duplicated_blocker_in_a_merged_root_is_listed_once`
   and `test_a_blocker_listed_twice_counts_once`).
5. A done story's tip must still be what its dependant stacks on (done is not landed), and a done first subtask must
   still anchor the second. Proved by the moved `test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed`
   and `test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask`.

## Verification

```
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

All three must pass, with no `strict:` finding (no logic file without a test file that reaches it, no no-twins
finding). In the test map, the `Tests` table must have exactly 101 rows whose first column names an `am` test, one per
`am` test function, plus 8 `added` rows, and every `unlit` test it names must exist (`uv run pytest -q
<path>::<name> --collect-only` collects it).

---

# 03.1.3.2 runs: the order of stories and subtasks — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Port `am:dag.py` (derived names, doneness, story and milestone levels, the blocker-cycle check, the stack
geometry) and its 101 tests into the `runs` module, one file per rule, with the test map, behaviour and messages byte
for byte unchanged.

**Architecture:** Two domain additions (`DependencyCycleError` in `runs/domain/errors.py`, `RootPlan` in the new
`runs/domain/stack.py`) and nine pure rule files under `unlit/modules/runs/application/logic/`, each with its own unit
test file under `tests/modules/runs/application/logic/`. They build on the census already in place
(`StoryPlan`, `SubtaskPlan` in `runs/domain/census.py`, `CardNode` in `runs/domain/published.py`, `is_finished` and
`is_out_of_play` in `runs/application/logic/card_status.py`). Shared test records come from new builders in
`tests/modules/runs/builders.py`.

**Tech Stack:** Python 3.13, stdlib only in the new code (`re`, `collections.abc`, `dataclasses`, `typing`), pytest,
ruff, `xarch` (run through `uv run`).

**Spec:** `docs/superpowers/specs/03-1-3-2-runs-the-order-1608463b.md` (prepended above).

## Global Constraints

- Behaviour is exactly that of `am:dag.py` at `74cc2a0` (`/home/mtts/Code/agent-manager-pin`, read-only: never edit,
  import or install it). Same signatures, parameter names (`slugify`'s `max` included) and defaults.
- Every message keeps its `dag: ` prefix and its em dash (`—`, U+2014) where it has one. `short_id`'s message is
  `not a card id: <repr>`.
- Pure code only: no I/O, no clock, no subprocess. No new file imports `re` other than `short_id.py` and `slugify.py`;
  none imports `pydantic`, `grafo`, `pygents`, or anything in `uses.never`.
- No module docstrings, no `#` comments, no section banners, no `# type: ignore`. Public names carry contract-only
  docstrings in single backticks; private helpers (`_field`, `_has_open_descendant`) and the nested `walk` carry none.
  No docstring says `am`, `brd`, `orchestrator.js`, `cli.HANDLED` or `CLAUDE.md`; where `am` says `brd`, write "the
  board"/"board status". Keep "Run `assert_no_blocker_cycles` first" in `story_tip`, `story_root`, `stack_bases`.
- Tests are unit tier only, no private names imported, no skip/xfail, no exemption, no new tier. Every table row is
  `pytest.param(..., id="<a sentence stating the outcome>")`; `parametrize` names are one comma-separated string, rows
  a list (ruff `PT` config in `ruff.toml`). A test body has no `for`/`while`/`if` statement.
- `pytest.raises(ValueError, ...)` always carries `match=` (ruff `PT011` refuses a bare `ValueError`).
- Ruff line length is 140.
- Nothing is published through `domain/published.py` or `contract/`; nothing touches `unlit/cli/`,
  `unlit/bootstrap/`, `tests/scenario/`, the profile, or `tests/architecture/test_rules.py`. Existing tests are
  untouched; `tests/modules/runs/builders.py` and `tests/modules/runs/domain/test_errors.py` only gain code.
- `unlit/modules/runs/application/logic/__init__.py` exists (empty) and is not touched; the test packages already have
  their `__init__.py`.
- Gates, all green at the end: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (no `strict:`
  finding). If `xarch check --strict` reports anything, fix it by its `fix:` line without changing behaviour; if the
  only fix would change behaviour or loosen the profile, stop and report it.

## Review Focus

1. A story that depends on a subtask-less story with two blockers must root on that story's merged base, not on the
   milestone base — pinned in Task 6 (`test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base`).
2. The cycle messages a person reads when a run refuses must be exact, `dag: ` prefix and em dash included — pinned
   in Task 3 (`test_a_level_cycle_message_is_exact`), Task 4 (`test_a_three_story_cycle_is_reported_as_its_full_trail`),
   Task 5 (`test_a_milestone_cycle_message_is_exact`), Task 6 (`test_the_stack_root_cycle_message_is_exact`).
3. A card id stored without dashes gives the same short id, and a refused value is named in the message — pinned in
   Task 2 (`test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars`,
   `test_short_id_names_the_refused_value_in_its_message`).
4. A story listing the same blocker twice is not held back a level — pinned in Task 3
   (`test_a_duplicated_blocker_does_not_hold_a_story_back`), and for roots in Task 6 (the moved
   `test_a_duplicated_blocker_in_a_merged_root_is_listed_once`, `test_a_blocker_listed_twice_counts_once`).
5. A done story's tip is still what its dependant stacks on, and a done first subtask still anchors the second —
   pinned in Task 6 (the moved `test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed`,
   `test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask`).

## File Structure

| File | Action | Responsibility |
|---|---|---|
| `unlit/modules/runs/domain/errors.py` | modify (append) | `DependencyCycleError` |
| `unlit/modules/runs/domain/stack.py` | create | `RootPlan` |
| `unlit/modules/runs/application/logic/short_id.py` | create | `short_id` (+ private `_HEX32`) |
| `unlit/modules/runs/application/logic/slugify.py` | create | `slugify` (+ private `_NON_SLUG`) |
| `unlit/modules/runs/application/logic/task_branch.py` | create | `task_stem`, `task_branch` (+ private `_field`) |
| `unlit/modules/runs/application/logic/story_doneness.py` | create | `is_subtask_done`, `is_story_closed`, `remaining_subtasks` |
| `unlit/modules/runs/application/logic/story_levels.py` | create | `topological_levels`, `compute_levels`, `compute_integrate_levels` |
| `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` | create | `assert_no_blocker_cycles` |
| `unlit/modules/runs/application/logic/milestone_is_open.py` | create | `milestone_is_open` (+ private `_has_open_descendant`) |
| `unlit/modules/runs/application/logic/board_levels.py` | create | `board_levels` |
| `unlit/modules/runs/application/logic/stack_geometry.py` | create | `subtask_branch`, `base_branch_name`, `story_tip`, `story_root`, `stack_bases` |
| `tests/modules/runs/builders.py` | modify (one import line, append builders) | `a_card_uuid`, `a_subtask_plan`, `a_story_plan`, `a_diamond`, `a_milestone_root`, `a_card` |
| `tests/modules/runs/domain/test_errors.py` | modify (import, append one test) | unit |
| `tests/modules/runs/domain/test_stack.py` | create | unit |
| `tests/modules/runs/application/logic/test_short_id.py` | create | unit |
| `tests/modules/runs/application/logic/test_slugify.py` | create | unit |
| `tests/modules/runs/application/logic/test_task_branch.py` | create | unit |
| `tests/modules/runs/application/logic/test_story_doneness.py` | create | unit |
| `tests/modules/runs/application/logic/test_story_levels.py` | create | unit |
| `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py` | create | unit |
| `tests/modules/runs/application/logic/test_milestone_is_open.py` | create | unit |
| `tests/modules/runs/application/logic/test_board_levels.py` | create | unit |
| `tests/modules/runs/application/logic/test_stack_geometry.py` | create | unit |
| `docs/project/engine-test-map/test_dag.md` | create | the test map |

Every code block below was run in a trial of this plan in this worktree (since removed): with all of them in place,
`uv run pytest -q` passed (3817 tests), `uv run ruff check` and `uv run xarch check --strict` were clean.

---

### Task 1: The cycle refusal, the root plan, and the plan builders

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (append after `CensusOrderError`, the last class, line 29)
- Create: `unlit/modules/runs/domain/stack.py`
- Modify: `tests/modules/runs/builders.py` (line 1 import; append)
- Modify: `tests/modules/runs/domain/test_errors.py` (line 3 import; append one test)
- Test: `tests/modules/runs/domain/test_stack.py`

**Interfaces:**
- Consumes: `StoryPlan(id, title, status, blocked_by: list[str], subtasks: list[SubtaskPlan])` and
  `SubtaskPlan(id, title, status)` from `unlit.modules.runs.domain.census` (frozen dataclasses); `CardNode` from
  `unlit.modules.runs.domain.published` (pydantic; `id`, `title`, `status`, `blocked_by: list[str] = []`,
  `children: list[CardNode] = []`).
- Produces:
  - `unlit.modules.runs.domain.errors.DependencyCycleError(ValueError)`.
  - `unlit.modules.runs.domain.stack.RootPlan(kind: Literal["base", "tip", "merged"], branch: str, blockers: tuple[str, ...])`,
    frozen dataclass.
  - `tests.modules.runs.builders`: `a_card_uuid(hex8: str) -> str`;
    `a_subtask_plan(id: str, status: str = "todo", title: str | None = None) -> SubtaskPlan`;
    `a_story_plan(id: str, blocked_by: list[str] | None = None, status: str = "todo", subtasks: list[SubtaskPlan] | None = None) -> StoryPlan`;
    `a_diamond() -> list[StoryPlan]`;
    `a_milestone_root(id: str, blocked_by: list[str] | None = None, status: str = "todo", children: list[CardNode] | None = None) -> CardNode`;
    `a_card(id: str, status: str = "todo", children: list[CardNode] | None = None) -> CardNode`.

- [ ] **Step 1: Add the builders**

In `tests/modules/runs/builders.py`, replace line 1:

```python
from unlit.modules.runs.domain.published import CardNode
```

with:

```python
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.published import CardNode
```

and append, after `a_milestone_tree` (untouched) with two blank lines before, exactly this:

```python
def a_card_uuid(hex8: str) -> str:
    return f"{hex8}-0000-4000-8000-000000000000"


def a_subtask_plan(id: str, status: str = "todo", title: str | None = None) -> SubtaskPlan:
    return SubtaskPlan(id=id, title=f"subtask {id}" if title is None else title, status=status)


def a_story_plan(
    id: str,
    blocked_by: list[str] | None = None,
    status: str = "todo",
    subtasks: list[SubtaskPlan] | None = None,
) -> StoryPlan:
    return StoryPlan(
        id=id,
        title=f"story {id}",
        status=status,
        blocked_by=list(blocked_by or []),
        subtasks=[a_subtask_plan(f"{id}1")] if subtasks is None else subtasks,
    )


def a_diamond() -> list[StoryPlan]:
    return [a_story_plan("a"), a_story_plan("b", ["a"]), a_story_plan("c", ["a"]), a_story_plan("d", ["b", "c"])]


def a_milestone_root(
    id: str,
    blocked_by: list[str] | None = None,
    status: str = "todo",
    children: list[CardNode] | None = None,
) -> CardNode:
    return CardNode(
        id=id,
        title=f"milestone {id}",
        status=status,
        blocked_by=list(blocked_by or []),
        children=[CardNode(id=f"{id}-story", title="story", status="todo")] if children is None else children,
    )


def a_card(id: str, status: str = "todo", children: list[CardNode] | None = None) -> CardNode:
    return CardNode(id=id, title=f"card {id}", status=status, children=list(children or []))
```

- [ ] **Step 2: Write the failing tests**

In `tests/modules/runs/domain/test_errors.py`, replace line 3:

```python
from unlit.modules.runs.domain.errors import CensusOrderError, MilestoneNotFoundError, StoryBlockedError, StoryNotFoundError
```

with (one line would be 146 characters, so it wraps as ruff's isort wants it):

```python
from unlit.modules.runs.domain.errors import (
    CensusOrderError,
    DependencyCycleError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
)
```

and append at the end of the file (two blank lines before), leaving every existing test untouched:

```python
def test_a_dependency_cycle_error_is_a_value_error():
    assert issubclass(DependencyCycleError, ValueError)
```

Create `tests/modules/runs/domain/test_stack.py`:

```python
import dataclasses

import pytest

from unlit.modules.runs.domain.stack import RootPlan


def test_a_root_plan_is_frozen_and_compares_by_value():
    root = RootPlan(kind="base", branch="main", blockers=())
    assert root == RootPlan("base", "main", ())
    with pytest.raises(dataclasses.FrozenInstanceError):
        root.branch = "other"
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_stack.py -q`
Expected: FAIL — collection errors `ImportError: cannot import name 'DependencyCycleError'` and
`ModuleNotFoundError: No module named 'unlit.modules.runs.domain.stack'`.

- [ ] **Step 4: Add the error**

Append to `unlit/modules/runs/domain/errors.py`, after `CensusOrderError` (two blank lines before):

```python
class DependencyCycleError(ValueError):
    """The `blocked_by` edges among stories, or among milestone roots, form a cycle, so no order exists."""
```

- [ ] **Step 5: Create the root plan**

Create `unlit/modules/runs/domain/stack.py`:

```python
from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class RootPlan:
    """Where a story's stack starts, and why.

    `kind` is `"base"` when the story has no in-milestone blocker (`branch` is the milestone's base branch), `"tip"`
    when it has exactly one (`branch` is that blocker's tip), and `"merged"` when it has two or more (`branch` is the
    story's own `base_branch_name`, which a later card builds by merging the blockers' tips). `blockers` are the
    in-milestone blockers, de-duplicated, in the order the story's `blocked_by` lists them.
    """

    kind: Literal["base", "tip", "merged"]
    branch: str
    blockers: tuple[str, ...]
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_stack.py -q`
Expected: PASS, `7 passed` (the 5 existing rows and tests of `test_errors.py` plus the 2 new tests).

- [ ] **Step 7: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/domain/errors.py unlit/modules/runs/domain/stack.py tests/modules/runs/builders.py \
  tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_stack.py
git commit -m "runs: DependencyCycleError and RootPlan, with the plan builders"
```

---

### Task 2: Derived names — `short_id`, `slugify`, `task_stem`, `task_branch`

**Files:**
- Create: `unlit/modules/runs/application/logic/short_id.py`
- Create: `unlit/modules/runs/application/logic/slugify.py`
- Create: `unlit/modules/runs/application/logic/task_branch.py`
- Test: `tests/modules/runs/application/logic/test_short_id.py`
- Test: `tests/modules/runs/application/logic/test_slugify.py`
- Test: `tests/modules/runs/application/logic/test_task_branch.py`

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:
  - `unlit.modules.runs.application.logic.short_id.short_id(card_id: object) -> str`
  - `unlit.modules.runs.application.logic.slugify.slugify(title: object, max: int = 24) -> str`
  - `unlit.modules.runs.application.logic.task_branch.task_stem(card: object) -> str`,
    `task_branch(prefix: str, card: object) -> str` (a card is a `Mapping` or any object with `id`/`title`).

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_short_id.py`:

```python
import pytest

from unlit.modules.runs.application.logic.short_id import short_id


def test_short_id_is_first_eight_hex_chars_dashes_ignored():
    assert short_id("a32af745-15ef-45cd-b52c-64c19ae82c17") == "a32af745"


def test_short_id_lowercases_an_uppercase_uuid():
    assert short_id("A32AF745-15EF-45CD-B52C-64C19AE82C17") == "a32af745"


@pytest.mark.parametrize("bad", [
    pytest.param("", id="an empty string is not a card id"),
    pytest.param(None, id="none is not a card id"),
    pytest.param("nope", id="a word is not a card id"),
    pytest.param(12345678, id="an eight-digit int is not a card id"),
    pytest.param(1234567890123456, id="a sixteen-digit int is not a card id"),
    pytest.param("a32af745", id="eight hex digits are not a card id"),
    pytest.param("deadbeefdeadbeef", id="sixteen hex digits are not a card id"),
    pytest.param({}, id="a dict is not a card id"),
])
def test_short_id_rejects_anything_that_is_not_a_card_id(bad):
    with pytest.raises(ValueError, match="not a card id"):
        short_id(bad)


def test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars():
    assert short_id("A32AF74515EF45CDB52C64C19AE82C17") == "a32af745"


@pytest.mark.parametrize("bad, message", [
    pytest.param("nope", "not a card id: 'nope'", id="a refused string is named by its repr"),
    pytest.param(None, "not a card id: None", id="a refused none is named as None"),
])
def test_short_id_names_the_refused_value_in_its_message(bad, message):
    with pytest.raises(ValueError, match="not a card id") as caught:
        short_id(bad)
    assert str(caught.value) == message
```

Create `tests/modules/runs/application/logic/test_slugify.py`:

```python
import pytest

from unlit.modules.runs.application.logic.slugify import slugify


def test_slugify_lowercases_and_collapses_punctuation_to_single_dashes():
    assert slugify("40.1 feat: write rows") == "40-1-feat-write-rows"


def test_slugify_trims_surrounding_whitespace_and_inner_runs():
    assert slugify("  Hello,   World!  ") == "hello-world"


def test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash():
    assert slugify("abcdefghij klmnopqrst uvwxyz", 24) == "abcdefghij-klmnopqrst"


def test_slugify_keeps_a_slug_exactly_max_long_whole():
    assert slugify("abcdefghij klmnopqrst", 21) == "abcdefghij-klmnopqrst"


def test_slugify_defaults_to_a_max_of_twenty_four():
    assert slugify("abcdefghij klmnopqrst uvwxyz") == "abcdefghij-klmnopqrst"


def test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to():
    assert slugify("a" * 30, 24) == "a" * 24


def test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug():
    result = slugify("Café ☕ résumé")
    assert result == "caf-r-sum"
    assert result.isascii()


def test_slugify_treats_none_as_the_empty_string_not_the_word_none():
    assert slugify(None) == ""


@pytest.mark.parametrize("title, limit", [
    pytest.param("40.1 feat: write rows", 4, id="a numbered title cut to four stays within four and ends in no dash"),
    pytest.param("40.1 feat: write rows", 8, id="a numbered title cut to eight stays within eight and ends in no dash"),
    pytest.param("40.1 feat: write rows", 24, id="a numbered title under twenty-four stays within it and ends in no dash"),
    pytest.param("a" * 30, 4, id="one long word cut to four stays within four and ends in no dash"),
    pytest.param("a" * 30, 8, id="one long word cut to eight stays within eight and ends in no dash"),
    pytest.param("a" * 30, 24, id="one long word cut to twenty-four stays within it and ends in no dash"),
    pytest.param("one two three four five six", 4, id="six words cut to four stay within four and end in no dash"),
    pytest.param("one two three four five six", 8, id="six words cut to eight stay within eight and end in no dash"),
    pytest.param("one two three four five six", 24, id="six words cut to twenty-four stay within it and end in no dash"),
])
def test_slugify_never_exceeds_max_and_never_ends_in_a_dash(title, limit):
    result = slugify(title, limit)
    assert len(result) <= limit
    assert not result.endswith("-")
```

Create `tests/modules/runs/application/logic/test_task_branch.py`:

```python
from dataclasses import dataclass

import pytest

from unlit.modules.runs.application.logic.task_branch import task_branch, task_stem

CARD = {"id": "a32af745-15ef-45cd-b52c-64c19ae82c17", "title": "40.1 feat: write rows"}


@dataclass
class ACard:
    id: str
    title: str | None


def test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix():
    assert task_stem(CARD) == "40-1-feat-write-rows-a32af745"


def test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id():
    assert task_stem({"id": CARD["id"], "title": "???"}) == "a32af745"


def test_task_branch_prefixes_the_stem():
    assert task_branch("m12", CARD) == "m12/task-40-1-feat-write-rows-a32af745"


def test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping():
    obj = ACard(CARD["id"], CARD["title"])
    assert task_stem(obj) == task_stem(CARD) == "40-1-feat-write-rows-a32af745"
    assert task_branch("m12", obj) == "m12/task-40-1-feat-write-rows-a32af745"


def test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id():
    assert task_stem({"id": CARD["id"]}) == "a32af745"
    assert task_stem(ACard(CARD["id"], None)) == "a32af745"


def test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id():
    with pytest.raises(ValueError, match="not a card id"):
        task_stem({"title": "no id here"})
    with pytest.raises(ValueError, match="not a card id"):
        task_branch("m12", {"id": "nope", "title": "bad id"})
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_short_id.py tests/modules/runs/application/logic/test_slugify.py tests/modules/runs/application/logic/test_task_branch.py -q`
Expected: FAIL — three collection errors, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.short_id'`
(and `.slugify`, `.task_branch`).

- [ ] **Step 3: Implement `short_id`**

Create `unlit/modules/runs/application/logic/short_id.py`:

```python
import re

_HEX32 = re.compile(r"^[0-9a-fA-F]{32}$")


def short_id(card_id: object) -> str:
    """First eight hex characters of a card UUID, dashes stripped, lowercased.

    Anything that is not a `str` of 32 hex digits once every `-` is removed raises `ValueError("not a card id: ...")`.
    """
    if not isinstance(card_id, str):
        raise ValueError(f"not a card id: {card_id!r}")
    hex_only = card_id.replace("-", "")
    if not _HEX32.match(hex_only):
        raise ValueError(f"not a card id: {card_id!r}")
    return hex_only[:8].lower()
```

- [ ] **Step 4: Implement `slugify`**

Create `unlit/modules/runs/application/logic/slugify.py`:

```python
import re

_NON_SLUG = re.compile(r"[^a-z0-9]+")


def slugify(title: object, max: int = 24) -> str:
    """Lowercase dash-joined slug of a title, at most `max` long, cut at a word boundary, never ending in `-`.

    `None` reads as the empty string. A slug longer than `max` is cut back to its last `-` within `max`, or hard cut
    when there is none.
    """
    flat = _NON_SLUG.sub("-", str("" if title is None else title).lower()).strip("-")
    if len(flat) <= max:
        return flat
    cut = flat[:max]
    last_dash = cut.rfind("-")
    kept = cut[:last_dash] if last_dash > 0 else cut
    return kept.rstrip("-")
```

- [ ] **Step 5: Implement `task_stem` and `task_branch`**

Create `unlit/modules/runs/application/logic/task_branch.py`:

```python
from collections.abc import Mapping

from unlit.modules.runs.application.logic.short_id import short_id
from unlit.modules.runs.application.logic.slugify import slugify


def _field(card: object, name: str) -> object:
    if isinstance(card, Mapping):
        return card.get(name)
    return getattr(card, name, None)


def task_stem(card: object) -> str:
    """Readable slug plus the short id, or the short id alone when the title gives no slug.

    `card` is read as a mapping or by attribute; a missing `title` reads as `None`, a missing or bad `id` raises
    `short_id`'s `ValueError`.
    """
    slug = slugify(_field(card, "title"))
    card_short_id = short_id(_field(card, "id"))
    return f"{slug}-{card_short_id}" if slug else card_short_id


def task_branch(prefix: str, card: object) -> str:
    """Branch name for one card's task worktree: `<prefix>/task-<task_stem(card)>`."""
    return f"{prefix}/task-{task_stem(card)}"
```

- [ ] **Step 6: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_short_id.py tests/modules/runs/application/logic/test_slugify.py tests/modules/runs/application/logic/test_task_branch.py -q`
Expected: PASS, `36 passed` (`test_short_id.py` 13, `test_slugify.py` 17, `test_task_branch.py` 6, table rows counted).

- [ ] **Step 7: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add unlit/modules/runs/application/logic/short_id.py unlit/modules/runs/application/logic/slugify.py \
  unlit/modules/runs/application/logic/task_branch.py tests/modules/runs/application/logic/test_short_id.py \
  tests/modules/runs/application/logic/test_slugify.py tests/modules/runs/application/logic/test_task_branch.py
git commit -m "runs: short_id, slugify and task_branch, the names derived from a card"
```

---

### Task 3: What is left of a story, and the story levels

**Files:**
- Create: `unlit/modules/runs/application/logic/story_doneness.py`
- Create: `unlit/modules/runs/application/logic/story_levels.py`
- Test: `tests/modules/runs/application/logic/test_story_doneness.py`
- Test: `tests/modules/runs/application/logic/test_story_levels.py`

**Interfaces:**
- Consumes: Task 1's `DependencyCycleError`, `a_story_plan`, `a_subtask_plan`, `a_diamond`; `is_finished`,
  `is_out_of_play` from `unlit.modules.runs.application.logic.card_status` (`(status: str | None) -> bool`).
- Produces:
  - `unlit.modules.runs.application.logic.story_doneness`: `is_subtask_done(subtask: SubtaskPlan) -> bool`,
    `is_story_closed(story: StoryPlan) -> bool`, `remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]`.
  - `unlit.modules.runs.application.logic.story_levels`: `topological_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]`,
    `compute_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]`,
    `compute_integrate_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]`.

`test_story_doneness.py` imports `compute_levels` (`am`'s l. 753 asserts it), so both rules land in this task.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_story_doneness.py`:

```python
import pytest

from tests.modules.runs.builders import a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, is_subtask_done, remaining_subtasks
from unlit.modules.runs.application.logic.story_levels import compute_levels
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan


@pytest.mark.parametrize("status, expected", [
    pytest.param("done", True, id="done is done"),
    pytest.param("DONE", True, id="upper-case done is done"),
    pytest.param("Done", True, id="mixed-case done is done"),
    pytest.param("todo", False, id="todo is not done"),
    pytest.param("in_progress", False, id="in progress is not done"),
])
def test_doneness_is_case_insensitive_for_subtasks_and_stories(status, expected):
    assert is_subtask_done(a_subtask_plan("s", status)) is expected
    assert is_story_closed(a_story_plan("a", status=status)) is expected


def test_doneness_treats_a_missing_status_as_not_done():
    assert is_subtask_done(SubtaskPlan(id="s", title="s", status=None)) is False
    story = StoryPlan(id="a", title="a", status=None, blocked_by=[], subtasks=[])
    assert is_story_closed(story) is False


def test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo():
    story = a_story_plan("a", status="done", subtasks=[a_subtask_plan("a1"), a_subtask_plan("a2", "in_progress")])
    assert remaining_subtasks(story) == []


def test_an_open_story_keeps_its_not_done_subtasks_in_order():
    a1, a2 = a_subtask_plan("a1", "done"), a_subtask_plan("a2")
    a3, a4 = a_subtask_plan("a3", "DONE"), a_subtask_plan("a4", "in_progress")
    story = a_story_plan("a", subtasks=[a1, a2, a3, a4])
    assert remaining_subtasks(story) == [a2, a4]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="done finishes a subtask and closes a story"),
    pytest.param("merged", id="merged finishes a subtask and closes a story"),
    pytest.param("MERGED", id="upper-case merged finishes a subtask and closes a story"),
    pytest.param("Done", id="mixed-case done finishes a subtask and closes a story"),
])
def test_finished_statuses_are_done_for_subtasks_and_stories(status):
    assert is_subtask_done(a_subtask_plan("s", status)) is True
    assert is_story_closed(a_story_plan("a", status=status)) is True
    assert remaining_subtasks(a_story_plan("a", status=status)) == []


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a canceled subtask is not remaining work"),
    pytest.param("archived", id="an archived subtask is not remaining work"),
    pytest.param("CANCELED", id="an upper-case canceled subtask is not remaining work"),
    pytest.param("Archived", id="a mixed-case archived subtask is not remaining work"),
])
def test_out_of_play_subtasks_are_not_remaining_work(status):
    story = a_story_plan("a", subtasks=[a_subtask_plan("a1", status), a_subtask_plan("a2")])
    assert [s.id for s in remaining_subtasks(story)] == ["a2"]
    only = a_story_plan("b", subtasks=[a_subtask_plan("b1", status)])
    assert remaining_subtasks(only) == []
    assert compute_levels([only]) == []
```

Create `tests/modules/runs/application/logic/test_story_levels.py`:

```python
import pytest

from tests.modules.runs.builders import a_diamond, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.story_levels import compute_integrate_levels, compute_levels, topological_levels
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def ids(levels: list[list[StoryPlan]]) -> list[list[str]]:
    return [[story.id for story in level] for level in levels]


def test_linear_chain_is_one_story_per_level():
    stories = [a_story_plan("a"), a_story_plan("b", ["a"]), a_story_plan("c", ["b"])]
    assert ids(compute_levels(stories)) == [["a"], ["b"], ["c"]]


def test_diamond_groups_the_two_middle_stories_in_input_order():
    assert ids(compute_levels(a_diamond())) == [["a"], ["b", "c"], ["d"]]


def test_diamond_keeps_census_order_not_id_order_in_a_shared_level():
    stories = [a_story_plan("a"), a_story_plan("c", ["a"]), a_story_plan("b", ["a"]), a_story_plan("d", ["b", "c"])]
    assert ids(compute_levels(stories)) == [["a"], ["c", "b"], ["d"]]


def test_independent_roots_share_level_zero_in_input_order():
    assert ids(compute_levels([a_story_plan("y"), a_story_plan("x")])) == [["y", "x"]]


def test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate():
    stories = [a_story_plan("a", status="done"), a_story_plan("b", ["a"])]
    assert ids(compute_levels(stories)) == [["b"]]
    assert ids(compute_integrate_levels(stories)) == [["a"], ["b"]]


def test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch():
    stories = [
        a_story_plan("a", subtasks=[a_subtask_plan("a1", "done"), a_subtask_plan("a2", "DONE")]),
        a_story_plan("b", ["a"]),
    ]
    assert ids(compute_levels(stories)) == [["b"]]
    assert ids(compute_integrate_levels(stories)) == [["a"], ["b"]]


def test_an_open_story_with_no_subtasks_is_dropped_from_dispatch():
    stories = [a_story_plan("a", subtasks=[]), a_story_plan("b")]
    assert ids(compute_levels(stories)) == [["b"]]


def test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero():
    stories = [a_story_plan("a", status="done"), a_story_plan("b", ["a", "outside"])]
    assert ids(compute_levels(stories)) == [["b"]]


def test_an_external_blocker_is_ignored_by_the_level_engine():
    stories = [a_story_plan("a", ["not-in-this-milestone"]), a_story_plan("b", ["a"])]
    assert ids(topological_levels(stories)) == [["a"], ["b"]]


def test_levels_return_the_same_objects_and_leave_the_input_list_alone():
    stories = a_diamond()
    before = list(stories)
    levels = topological_levels(stories)
    assert stories == before
    assert [id(story) for level in levels for story in level] == [id(s) for s in stories]


def test_empty_input_has_no_levels():
    assert topological_levels([]) == []
    assert compute_levels([]) == []
    assert compute_integrate_levels([]) == []


def test_a_two_story_cycle_stops_the_level_engine_naming_both():
    stories = [a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among stories #a, #b"):
        topological_levels(stories)


def test_the_level_engine_lists_a_cycle_in_input_order_not_id_order():
    stories = [a_story_plan("b", ["a"]), a_story_plan("a", ["b"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among stories #b, #a"):
        topological_levels(stories)


def test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle():
    stories = [a_story_plan("root"), a_story_plan("a", ["root", "b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        compute_integrate_levels(stories)
    message = str(caught.value)
    assert "#a, #b" in message
    assert "#root" not in message


def test_a_self_blocking_story_stops_the_level_engine():
    with pytest.raises(DependencyCycleError, match="#a"):
        topological_levels([a_story_plan("a", ["a"])])


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a canceled story is never dispatched"),
    pytest.param("archived", id="an archived story is never dispatched"),
    pytest.param("CANCELED", id="an upper-case canceled story is never dispatched"),
    pytest.param("Archived", id="a mixed-case archived story is never dispatched"),
])
def test_an_out_of_play_story_is_never_dispatched(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b")]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a story blocked by a done story lands in level zero"),
    pytest.param("merged", id="a story blocked by a merged story lands in level zero"),
    pytest.param("MERGED", id="a story blocked by an upper-case merged story lands in level zero"),
    pytest.param("Done", id="a story blocked by a mixed-case done story lands in level zero"),
])
def test_a_story_blocked_by_a_finished_story_lands_in_level_zero(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b", ["a"])]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="a blocker on a canceled story is ignored"),
    pytest.param("archived", id="a blocker on an archived story is ignored"),
    pytest.param("CANCELED", id="a blocker on an upper-case canceled story is ignored"),
    pytest.param("Archived", id="a blocker on a mixed-case archived story is ignored"),
])
def test_a_blocker_on_an_out_of_play_story_is_ignored(status):
    stories = [a_story_plan("a", status=status), a_story_plan("b", ["a"]), a_story_plan("c")]
    assert [[s.id for s in lvl] for lvl in compute_levels(stories)] == [["b", "c"]]


def test_a_duplicated_blocker_does_not_hold_a_story_back():
    assert ids(topological_levels([a_story_plan("a"), a_story_plan("b", ["a", "a"])])) == [["a"], ["b"]]


def test_a_level_cycle_message_is_exact():
    with pytest.raises(DependencyCycleError) as caught:
        topological_levels([a_story_plan("a", ["b"]), a_story_plan("b", ["a"])])
    assert str(caught.value) == "dag: dependency cycle among stories #a, #b"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_story_doneness.py tests/modules/runs/application/logic/test_story_levels.py -q`
Expected: FAIL — collection errors `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.story_doneness'`
and `... .story_levels'`.

- [ ] **Step 3: Implement the doneness rule**

Create `unlit/modules/runs/application/logic/story_doneness.py`:

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan


def is_subtask_done(subtask: SubtaskPlan) -> bool:
    """True when the subtask's board status is finished (`done`/`merged`, any case)."""
    return is_finished(subtask.status)


def is_story_closed(story: StoryPlan) -> bool:
    """True when the story's own board status is finished (`done`/`merged`, any case).

    A closed story is finished: its subtasks are never re-dispatched.
    """
    return is_finished(story.status)


def remaining_subtasks(story: StoryPlan) -> list[SubtaskPlan]:
    """The story's not-finished, in-play subtasks in census order; none if the story is closed.

    `canceled`/`archived` subtasks are out of play and never remaining work. Nothing is re-sorted.
    """
    if is_story_closed(story):
        return []
    return [
        subtask
        for subtask in story.subtasks
        if not is_subtask_done(subtask) and not is_out_of_play(subtask.status)
    ]
```

- [ ] **Step 4: Implement the levels rule**

Create `unlit/modules/runs/application/logic/story_levels.py`:

```python
from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def topological_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """`stories` grouped into dependency levels, each level in input order.

    A story is ready once every blocker is either outside `stories` (ignored) or already placed. The same `StoryPlan`
    objects come back; the input list is not touched. A cycle raises `DependencyCycleError` naming every unplaced
    story in input order.
    """
    ids = {story.id for story in stories}
    placed: set[str] = set()
    levels: list[list[StoryPlan]] = []
    rest = list(stories)
    while rest:
        ready = [
            story
            for story in rest
            if all(dep not in ids or dep in placed for dep in story.blocked_by or [])
        ]
        if not ready:
            listed = ", ".join(f"#{story.id}" for story in rest)
            raise DependencyCycleError(f"dag: dependency cycle among stories {listed}")
        levels.append(ready)
        placed.update(story.id for story in ready)
        rest = [story for story in rest if story.id not in placed]
    return levels


def compute_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """Dispatch levels: only stories that still have subtasks to run, in census order.

    A closed or out-of-play story, or one with no remaining subtasks, is dropped. Its id then sits outside the pending
    set, so a story it blocked is not held back by it.
    """
    pending = [
        story
        for story in stories
        if not is_story_closed(story)
        and not is_out_of_play(story.status)
        and remaining_subtasks(story)
    ]
    return topological_levels(pending)


def compute_integrate_levels(stories: list[StoryPlan]) -> list[list[StoryPlan]]:
    """Integrate levels: every story, finished or not."""
    return topological_levels(stories)
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_story_doneness.py tests/modules/runs/application/logic/test_story_levels.py -q`
Expected: PASS, `45 passed` (6 + 20 test functions, table rows counted).

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/story_doneness.py unlit/modules/runs/application/logic/story_levels.py \
  tests/modules/runs/application/logic/test_story_doneness.py tests/modules/runs/application/logic/test_story_levels.py
git commit -m "runs: story doneness and the stories' dependency levels"
```

---

### Task 4: The blocker-cycle check

**Files:**
- Create: `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py`
- Test: `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py`

**Interfaces:**
- Consumes: Task 1's `DependencyCycleError`, `a_story_plan`, `a_diamond`.
- Produces: `unlit.modules.runs.application.logic.assert_no_blocker_cycles.assert_no_blocker_cycles(stories: list[StoryPlan]) -> None`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py`:

```python
import pytest

from tests.modules.runs.builders import a_diamond, a_story_plan
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.domain.errors import DependencyCycleError


def test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked():
    stories = [a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    assert "dependency cycle among stories #a -> #b -> #a" in str(caught.value)


def test_the_cycle_trail_follows_input_order_for_where_it_starts():
    stories = [a_story_plan("b", ["a"]), a_story_plan("a", ["b"])]
    with pytest.raises(DependencyCycleError, match="#b -> #a -> #b"):
        assert_no_blocker_cycles(stories)


def test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it():
    stories = [a_story_plan("c", ["a"]), a_story_plan("a", ["b"]), a_story_plan("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    message = str(caught.value)
    assert "dependency cycle among stories #a -> #b -> #a" in message
    assert "#c" not in message


def test_a_self_blocking_story_is_a_one_story_cycle():
    with pytest.raises(DependencyCycleError, match="#a -> #a"):
        assert_no_blocker_cycles([a_story_plan("a", ["a"])])


def test_a_cycle_between_finished_stories_is_still_caught():
    stories = [a_story_plan("a", ["b"], status="done"), a_story_plan("b", ["a"], status="done")]
    with pytest.raises(DependencyCycleError, match="#a -> #b -> #a"):
        assert_no_blocker_cycles(stories)


def test_an_external_blocker_does_not_trip_the_cycle_check():
    stories = [a_story_plan("a", ["not-in-this-milestone"]), a_story_plan("b", ["a"])]
    assert assert_no_blocker_cycles(stories) is None


def test_an_acyclic_milestone_passes_the_cycle_check():
    assert assert_no_blocker_cycles(a_diamond()) is None
    assert assert_no_blocker_cycles([]) is None


def test_a_three_story_cycle_is_reported_as_its_full_trail():
    stories = [a_story_plan("a", ["c"]), a_story_plan("b", ["a"]), a_story_plan("c", ["b"])]
    with pytest.raises(DependencyCycleError) as caught:
        assert_no_blocker_cycles(stories)
    assert str(caught.value) == "dag: dependency cycle among stories #a -> #c -> #b -> #a — no stack can be rooted until it is broken"
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.assert_no_blocker_cycles'`.

- [ ] **Step 3: Implement the check**

Create `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` (the em dash in the message is U+2014):

```python
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.errors import DependencyCycleError


def assert_no_blocker_cycles(stories: list[StoryPlan]) -> None:
    """Raise `DependencyCycleError` if the stories' `blocked_by` edges cycle; run it before any stack geometry.

    Depth-first from each story in input order; only blockers that are stories in `stories` are followed, finished
    or not. The message names the cycle's trail, from the first story of the cycle walked back to itself.
    """
    by_id = {story.id: story for story in stories}
    state: dict[str, str] = {}

    def walk(story_id: str, trail: list[str]) -> None:
        if state.get(story_id) == "done":
            return
        if state.get(story_id) == "visiting":
            cycle = trail[trail.index(story_id):] + [story_id]
            joined = " -> ".join(f"#{node}" for node in cycle)
            raise DependencyCycleError(
                f"dag: dependency cycle among stories {joined}"
                " — no stack can be rooted until it is broken"
            )
        state[story_id] = "visiting"
        for dep in by_id[story_id].blocked_by or []:
            if dep in by_id:
                walk(dep, [*trail, story_id])
        state[story_id] = "done"

    for story in stories:
        walk(story.id, [])
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py -q`
Expected: PASS, `8 passed`.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/assert_no_blocker_cycles.py \
  tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py
git commit -m "runs: assert_no_blocker_cycles, the stories' blocker-cycle check"
```

---

### Task 5: Open milestones and the board levels

**Files:**
- Create: `unlit/modules/runs/application/logic/milestone_is_open.py`
- Create: `unlit/modules/runs/application/logic/board_levels.py`
- Test: `tests/modules/runs/application/logic/test_milestone_is_open.py`
- Test: `tests/modules/runs/application/logic/test_board_levels.py`

**Interfaces:**
- Consumes: Task 1's `DependencyCycleError`, `a_milestone_root`, `a_card`; `is_finished`, `is_out_of_play` from
  `card_status.py`; `CardNode`.
- Produces: `unlit.modules.runs.application.logic.milestone_is_open.milestone_is_open(root: CardNode) -> bool`;
  `unlit.modules.runs.application.logic.board_levels.board_levels(roots: list[CardNode]) -> list[list[CardNode]]`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_milestone_is_open.py`:

```python
import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open


@pytest.mark.parametrize("root, is_open", [
    pytest.param(a_milestone_root("a"), True, id="a todo root with an open child is open"),
    pytest.param(
        a_milestone_root("a", status="in_progress", children=[a_card("a1", "done", [a_card("a1x", "todo")])]),
        True,
        id="an in-progress root whose only open card is a grandchild is open",
    ),
    pytest.param(a_milestone_root("a", status="done"), False, id="a done root is not open"),
    pytest.param(a_milestone_root("a", status="Done"), False, id="a done root in any case is not open"),
    pytest.param(a_milestone_root("a", status="merged"), False, id="a merged root is not open"),
    pytest.param(a_milestone_root("a", status="MERGED"), False, id="a merged root in any case is not open"),
    pytest.param(a_milestone_root("a", status="canceled"), False, id="a canceled root with an open child is not open"),
    pytest.param(a_milestone_root("a", status="archived"), False, id="an archived root with an open child is not open"),
    pytest.param(
        a_milestone_root("a", children=[a_card("a1", "done"), a_card("a2", "merged")]),
        False,
        id="a todo root whose children are all finished is not open",
    ),
    pytest.param(
        a_milestone_root("a", children=[a_card("a1", "canceled", [a_card("a1x", "todo")])]),
        False,
        id="a root whose only open card sits under a canceled card is not open",
    ),
    pytest.param(a_milestone_root("a", children=[]), False, id="a todo root with no children is not open"),
])
def test_milestone_is_open(root, is_open):
    assert milestone_is_open(root) is is_open
```

Create `tests/modules/runs/application/logic/test_board_levels.py`:

```python
import pytest

from tests.modules.runs.builders import a_card, a_milestone_root
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.published import CardNode


def node_ids(levels: list[list[CardNode]]) -> list[list[str]]:
    return [[node.id for node in level] for level in levels]


def test_independent_milestones_share_level_zero_in_input_order():
    assert node_ids(board_levels([a_milestone_root("y"), a_milestone_root("x")])) == [["y", "x"]]


def test_a_milestone_chain_is_one_milestone_per_level():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a"]), a_milestone_root("c", ["b"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"], ["c"]]


def test_board_levels_keeps_input_order_not_id_order_in_a_shared_level():
    roots = [a_milestone_root("a"), a_milestone_root("c", ["a"]), a_milestone_root("b", ["a"]), a_milestone_root("d", ["b", "c"])]
    assert node_ids(board_levels(roots)) == [["a"], ["c", "b"], ["d"]]


def test_an_external_blocker_is_ignored_by_board_levels():
    roots = [a_milestone_root("a", ["not-on-this-board"]), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"]]


def test_a_duplicated_blocker_does_not_hold_a_milestone_back():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a", "a"])]
    assert node_ids(board_levels(roots)) == [["a"], ["b"]]


def test_board_levels_returns_the_same_objects_and_leaves_the_input_alone():
    roots = [a_milestone_root("a"), a_milestone_root("b", ["a"]), a_milestone_root("c", ["a"])]
    before = list(roots)
    levels = board_levels(roots)
    assert roots == before
    assert [id(node) for level in levels for node in level] == [id(r) for r in roots]


def test_board_levels_of_no_roots_is_empty():
    assert board_levels([]) == []


def test_a_two_milestone_cycle_stops_board_levels_naming_both():
    roots = [a_milestone_root("a", ["b"]), a_milestone_root("b", ["a"])]
    with pytest.raises(DependencyCycleError, match="dependency cycle among milestones #a, #b"):
        board_levels(roots)


def test_board_levels_names_only_the_unplaced_milestones_of_a_cycle():
    roots = [a_milestone_root("root"), a_milestone_root("a", ["root", "b"]), a_milestone_root("b", ["a"])]
    with pytest.raises(DependencyCycleError) as caught:
        board_levels(roots)
    message = str(caught.value)
    assert "#a, #b" in message
    assert "#root" not in message


def test_a_self_blocking_milestone_stops_board_levels():
    with pytest.raises(DependencyCycleError, match="milestones #a"):
        board_levels([a_milestone_root("a", ["a"])])


def test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero():
    roots = [a_milestone_root("a", status="done"), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_an_open_milestone_with_only_done_descendants_is_dropped():
    roots = [
        a_milestone_root("a", children=[a_card("a1", "done", [a_card("a1x", "done")]), a_card("a2", "done")]),
        a_milestone_root("b", ["a"]),
    ]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_an_open_milestone_with_no_children_is_dropped():
    roots = [a_milestone_root("a", children=[]), a_milestone_root("b")]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild():
    roots = [a_milestone_root("a", children=[a_card("a1", "done", [a_card("a1x", "todo")])])]
    assert node_ids(board_levels(roots)) == [["a"]]


def test_board_levels_reads_done_case_insensitively():
    roots = [
        a_milestone_root("a", status="DONE"),
        a_milestone_root("b", children=[a_card("b1", "Done")]),
        a_milestone_root("c", ["a", "b"]),
    ]
    assert node_ids(board_levels(roots)) == [["c"]]


def test_board_levels_of_only_finished_milestones_is_empty():
    roots = [a_milestone_root("a", status="done"), a_milestone_root("b", children=[])]
    assert board_levels(roots) == []


def test_a_cycle_through_a_done_milestone_does_not_stop_board_levels():
    roots = [a_milestone_root("a", ["b"], status="done"), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a done root and a done tree are dropped"),
    pytest.param("merged", id="a merged root and a merged tree are dropped"),
    pytest.param("MERGED", id="an upper-case merged root and tree are dropped"),
    pytest.param("Done", id="a mixed-case done root and tree are dropped"),
])
def test_board_levels_drops_a_finished_root_and_a_finished_tree(status):
    done_child = CardNode(id="k", title="s", status=status)
    assert board_levels([a_milestone_root("a", status=status)]) == []
    assert board_levels([a_milestone_root("a", children=[done_child])]) == []
    nested = CardNode(id="s", title="s", status="done", children=[done_child])
    assert board_levels([a_milestone_root("a", children=[nested])]) == []


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled cards are ignored"),
    pytest.param("archived", id="archived cards are ignored"),
    pytest.param("CANCELED", id="upper-case canceled cards are ignored"),
    pytest.param("Archived", id="mixed-case archived cards are ignored"),
])
def test_board_levels_ignores_out_of_play_cards(status):
    dead = CardNode(id="k", title="s", status=status)
    dead_subtree = CardNode(id="d", title="s", status=status, children=[CardNode(id="t", title="t", status="todo")])
    assert board_levels([a_milestone_root("a", status=status)]) == []
    assert board_levels([a_milestone_root("a", children=[dead, dead_subtree])]) == []
    roots = [a_milestone_root("a", status=status), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


@pytest.mark.parametrize("status", [
    pytest.param("done", id="a done milestone releases what it blocked"),
    pytest.param("merged", id="a merged milestone releases what it blocked"),
    pytest.param("MERGED", id="an upper-case merged milestone releases what it blocked"),
    pytest.param("Done", id="a mixed-case done milestone releases what it blocked"),
])
def test_board_levels_blocker_released_by_a_finished_milestone(status):
    roots = [a_milestone_root("a", status=status), a_milestone_root("b", ["a"])]
    assert node_ids(board_levels(roots)) == [["b"]]


def test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps():
    roots = [
        a_milestone_root("a"),
        a_milestone_root("b", status="done"),
        a_milestone_root("c", status="merged"),
        a_milestone_root("d", status="canceled"),
        a_milestone_root("e", children=[a_card("e1", "done")]),
        a_milestone_root("f", children=[a_card("f1", "canceled", [a_card("f1x", "todo")])]),
        a_milestone_root("g", ["a"]),
    ]
    kept = [node.id for level in board_levels(roots) for node in level]
    assert kept == [root.id for root in roots if milestone_is_open(root)]


def test_a_milestone_cycle_message_is_exact():
    with pytest.raises(DependencyCycleError) as caught:
        board_levels([a_milestone_root("a", ["b"]), a_milestone_root("b", ["a"])])
    assert str(caught.value) == "dag: dependency cycle among milestones #a, #b"
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/modules/runs/application/logic/test_milestone_is_open.py tests/modules/runs/application/logic/test_board_levels.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.milestone_is_open'` (and
`... .board_levels'`).

- [ ] **Step 3: Implement `milestone_is_open`**

Create `unlit/modules/runs/application/logic/milestone_is_open.py`:

```python
from unlit.modules.runs.application.logic.card_status import is_finished, is_out_of_play
from unlit.modules.runs.domain.published import CardNode


def _has_open_descendant(node: CardNode) -> bool:
    return any(
        not is_finished(child.status) or _has_open_descendant(child)
        for child in node.children
        if not is_out_of_play(child.status)
    )


def milestone_is_open(root: CardNode) -> bool:
    """True when the milestone `root` still has work a board run would dispatch.

    A root is open when it is neither finished nor out of play and some in-play card under it, at any depth, is not
    finished. An out-of-play card and its whole subtree are skipped.
    """
    return (
        not is_finished(root.status)
        and not is_out_of_play(root.status)
        and _has_open_descendant(root)
    )
```

- [ ] **Step 4: Implement `board_levels`**

Create `unlit/modules/runs/application/logic/board_levels.py` (its own loop, as in `am`: do not route it through
`topological_levels`, whose message says "stories"):

```python
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.published import CardNode


def board_levels(roots: list[CardNode]) -> list[list[CardNode]]:
    """Open milestone roots grouped into dependency levels, each in input order.

    A root `milestone_is_open` refuses is dropped first, so its id sits outside the set and a root it blocked is not
    held back by it. A kept root is ready once every blocker is either outside the kept set (ignored) or already
    placed. The same `CardNode` objects come back; the input list is not touched. A cycle raises
    `DependencyCycleError` naming every unplaced root in input order.
    """
    pending = [root for root in roots if milestone_is_open(root)]
    ids = {root.id for root in pending}
    placed: set[str] = set()
    levels: list[list[CardNode]] = []
    rest = list(pending)
    while rest:
        ready = [
            root
            for root in rest
            if all(dep not in ids or dep in placed for dep in root.blocked_by or [])
        ]
        if not ready:
            listed = ", ".join(f"#{root.id}" for root in rest)
            raise DependencyCycleError(f"dag: dependency cycle among milestones {listed}")
        levels.append(ready)
        placed.update(root.id for root in ready)
        rest = [root for root in rest if root.id not in placed]
    return levels
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `uv run pytest tests/modules/runs/application/logic/test_milestone_is_open.py tests/modules/runs/application/logic/test_board_levels.py -q`
Expected: PASS, `42 passed` (1 + 22 test functions, table rows counted).

- [ ] **Step 6: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/logic/milestone_is_open.py unlit/modules/runs/application/logic/board_levels.py \
  tests/modules/runs/application/logic/test_milestone_is_open.py tests/modules/runs/application/logic/test_board_levels.py
git commit -m "runs: milestone_is_open and board_levels, the open milestones in order"
```

---

### Task 6: The stack geometry

**Files:**
- Create: `unlit/modules/runs/application/logic/stack_geometry.py`
- Test: `tests/modules/runs/application/logic/test_stack_geometry.py`

**Interfaces:**
- Consumes: Task 1's `RootPlan`, `DependencyCycleError`, `a_card_uuid`, `a_story_plan`, `a_subtask_plan`; Task 2's
  `short_id`, `task_branch`; Task 4's `assert_no_blocker_cycles` (test only).
- Produces (`unlit.modules.runs.application.logic.stack_geometry`):
  `subtask_branch(prefix: str, subtask: SubtaskPlan) -> str`; `base_branch_name(prefix: str, story: StoryPlan) -> str`;
  `story_tip(story, stories_by_id: Mapping[str, StoryPlan], prefix: str, base_branch: str, seen: set[str] | None = None) -> str`;
  `story_root(story, stories_by_id, prefix, base_branch, seen=None) -> RootPlan`;
  `stack_bases(story, stories_by_id, prefix, base_branch) -> dict[str, str]`.

- [ ] **Step 1: Write the failing test**

Create `tests/modules/runs/application/logic/test_stack_geometry.py`:

```python
import pytest

from tests.modules.runs.builders import a_card_uuid, a_story_plan, a_subtask_plan
from unlit.modules.runs.application.logic.assert_no_blocker_cycles import assert_no_blocker_cycles
from unlit.modules.runs.application.logic.short_id import short_id
from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, stack_bases, story_root, story_tip, subtask_branch
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.stack import RootPlan

PREFIX = "m3"
BASE = "main"


def by_id(*stories: StoryPlan) -> dict[str, StoryPlan]:
    return {story.id: story for story in stories}


def test_base_branch_name_is_the_prefix_then_base_then_the_short_id():
    c = a_story_plan(a_card_uuid("0000000c"), subtasks=[])
    assert base_branch_name(PREFIX, c) == "m3/base-0000000c"
    assert base_branch_name(PREFIX, c) == f"{PREFIX}/base-{short_id(c.id)}"


def test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id():
    with pytest.raises(ValueError, match="not a card id"):
        base_branch_name(PREFIX, a_story_plan("c", subtasks=[]))


def test_subtask_branch_is_task_branch_so_names_have_one_source():
    sub = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    assert subtask_branch(PREFIX, sub) == task_branch(PREFIX, sub) == "m3/task-a1-aaaa0001"


def test_subtask_branch_passes_task_branchs_bad_id_error_through():
    with pytest.raises(ValueError, match="not a card id"):
        subtask_branch(PREFIX, SubtaskPlan(id="nope", title="bad", status="todo"))


def test_a_story_with_no_blockers_roots_on_the_base_branch():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch():
    a = a_story_plan("a", ["not-in-this-milestone"], subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_missing_blocked_by_is_read_as_no_blockers():
    a = StoryPlan(id="a", title="a", status="todo", blocked_by=None, subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    assert story_root(a, by_id(a), PREFIX, BASE) == RootPlan("base", "main", ())


def test_a_story_tip_is_the_branch_of_its_last_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    assert story_tip(a, by_id(a), PREFIX, BASE) == "m3/task-a2-aaaa0002"


def test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a2-aaaa0002", ("a",))


def test_external_blockers_beside_one_in_milestone_blocker_are_ignored():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["outside-1", "a", "outside-2"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a1-aaaa0001", ("a",))


def test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2")
    a = a_story_plan("a", status="done", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_tip(a, by_id(a, b), PREFIX, BASE) == "m3/task-a2-aaaa0002"
    assert story_root(b, by_id(a, b), PREFIX, BASE).branch == "m3/task-a2-aaaa0002"


def test_a_subtask_less_blocker_falls_through_to_its_own_root():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a = a_story_plan("a", subtasks=[a1, a2])
    b = a_story_plan("b", ["a"], subtasks=[])
    c = a_story_plan("c", ["b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    stories = by_id(a, b, c)
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a2-aaaa0002"
    assert story_root(c, stories, PREFIX, BASE) == RootPlan("tip", "m3/task-a2-aaaa0002", ("b",))


def test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip():
    d = a_story_plan("d", subtasks=[])
    assert story_tip(d, by_id(d), PREFIX, BASE) == "main"


def test_the_seen_guard_stops_a_cycle_between_subtask_less_stories():
    a = a_story_plan("a", ["b"], subtasks=[])
    b = a_story_plan("b", ["a"], subtasks=[])
    with pytest.raises(DependencyCycleError, match="dependency cycle reached story #a while computing its stack root"):
        story_root(a, by_id(a, b), PREFIX, BASE)


def test_a_pre_populated_seen_containing_the_story_raises():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    with pytest.raises(DependencyCycleError, match="#a"):
        story_root(a, by_id(a), PREFIX, BASE, seen={"a"})


def test_repeated_top_level_calls_each_get_a_fresh_seen():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["a"], subtasks=[])
    c = a_story_plan("c", ["b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    stories = by_id(a, b, c)
    assert story_root(c, stories, PREFIX, BASE).branch == "m3/task-a1-aaaa0001"
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a1-aaaa0001"
    assert story_root(c, stories, PREFIX, BASE).branch == "m3/task-a1-aaaa0001"
    assert story_tip(b, stories, PREFIX, BASE) == "m3/task-a1-aaaa0001"


def test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["b", "outside", "a"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    root = story_root(c, by_id(a, b, c), PREFIX, BASE)
    assert root == RootPlan("merged", "m3/base-0000000c", ("b", "a"))


def test_two_blockers_give_a_merged_root():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "outside", "b"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, c), PREFIX, BASE) == RootPlan(
        kind="merged", branch=f"{PREFIX}/base-{short_id(c.id)}", blockers=("a", "b")
    )


def test_a_duplicated_blocker_in_a_merged_root_is_listed_once():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b", "a"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, c), PREFIX, BASE).blockers == ("a", "b")


def test_three_blockers_one_done_all_count_toward_the_merged_root():
    a = a_story_plan("a", status="done", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    d = a_story_plan("d", subtasks=[a_subtask_plan(a_card_uuid("dddd0001"), title="d1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b", "d"], subtasks=[a_subtask_plan(a_card_uuid("cccc0001"), title="c1")])
    assert story_root(c, by_id(a, b, d, c), PREFIX, BASE) == RootPlan("merged", "m3/base-0000000c", ("a", "b", "d"))


def test_a_blocker_listed_twice_counts_once():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", ["a", "a"], subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    assert story_root(b, by_id(a, b), PREFIX, BASE) == RootPlan("tip", "m3/task-a1-aaaa0001", ("a",))


def test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")
    a3 = a_subtask_plan(a_card_uuid("aaaa0003"), title="a3")
    a = a_story_plan("a", subtasks=[a1, a2, a3])
    bases = stack_bases(a, by_id(a), PREFIX, BASE)
    assert bases == {
        a1.id: "main",
        a2.id: "m3/task-a1-aaaa0001",
        a3.id: "m3/task-a2-aaaa0002",
    }
    assert list(bases) == [a1.id, a2.id, a3.id]


def test_stack_bases_of_a_closed_story_still_maps_every_subtask():
    a1 = a_subtask_plan(a_card_uuid("aaaa0001"), "done", "a1")
    a2 = a_subtask_plan(a_card_uuid("aaaa0002"), "done", "a2")
    a = a_story_plan("a", status="done", subtasks=[a1, a2])
    assert stack_bases(a, by_id(a), PREFIX, BASE) == {
        a1.id: "main",
        a2.id: "m3/task-a1-aaaa0001",
    }


def test_stack_bases_of_a_story_with_no_subtasks_is_empty():
    a = a_story_plan("a", subtasks=[])
    assert stack_bases(a, by_id(a), PREFIX, BASE) == {}


def test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[])
    stories = by_id(a, b, c)
    assert stack_bases(c, stories, PREFIX, BASE) == {}
    assert story_root(c, stories, PREFIX, BASE).kind == "merged"
    assert story_tip(c, stories, PREFIX, BASE) == "m3/base-0000000c"


def test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c1 = a_subtask_plan(a_card_uuid("cccc0001"), title="c1")
    c2 = a_subtask_plan(a_card_uuid("cccc0002"), title="c2")
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[c1, c2])
    assert stack_bases(c, by_id(a, b, c), PREFIX, BASE) == {
        c1.id: "m3/base-0000000c",
        c2.id: "m3/task-c1-cccc0001",
    }


def test_stack_bases_surfaces_a_malformed_subtask_id():
    a = a_story_plan(
        "a",
        subtasks=[SubtaskPlan(id="nope", title="bad", status="todo"), a_subtask_plan(a_card_uuid("aaaa0002"), title="a2")],
    )
    with pytest.raises(ValueError, match="not a card id"):
        stack_bases(a, by_id(a), PREFIX, BASE)


def test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip():
    s1a = a_subtask_plan(a_card_uuid("11110001"), title="s1a")
    s1b = a_subtask_plan(a_card_uuid("11110002"), title="s1b")
    s2a = a_subtask_plan(a_card_uuid("22220001"), title="s2a")
    s2b = a_subtask_plan(a_card_uuid("22220002"), title="s2b")
    s2c = a_subtask_plan(a_card_uuid("22220003"), title="s2c")
    s3a = a_subtask_plan(a_card_uuid("33330001"), title="s3a")
    s3b = a_subtask_plan(a_card_uuid("33330002"), title="s3b")
    s1 = a_story_plan("s1", subtasks=[s1a, s1b])
    s2 = a_story_plan("s2", ["s1"], subtasks=[s2a, s2b, s2c])
    s3 = a_story_plan("s3", ["s2"], subtasks=[s3a, s3b])
    stories = by_id(s1, s2, s3)
    assert_no_blocker_cycles([s1, s2, s3])

    assert stack_bases(s1, stories, PREFIX, BASE) == {
        s1a.id: "main",
        s1b.id: "m3/task-s1a-11110001",
    }
    assert stack_bases(s2, stories, PREFIX, BASE) == {
        s2a.id: "m3/task-s1b-11110002",
        s2b.id: "m3/task-s2a-22220001",
        s2c.id: "m3/task-s2b-22220002",
    }
    assert stack_bases(s3, stories, PREFIX, BASE) == {
        s3a.id: "m3/task-s2c-22220003",
        s3b.id: "m3/task-s3a-33330001",
    }


def test_the_stack_root_cycle_message_is_exact():
    a = a_story_plan("a", ["b"], subtasks=[])
    b = a_story_plan("b", ["a"], subtasks=[])
    with pytest.raises(DependencyCycleError) as caught:
        story_root(a, by_id(a, b), PREFIX, BASE)
    assert str(caught.value) == "dag: dependency cycle reached story #a while computing its stack root"


def test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base():
    a = a_story_plan("a", subtasks=[a_subtask_plan(a_card_uuid("aaaa0001"), title="a1")])
    b = a_story_plan("b", subtasks=[a_subtask_plan(a_card_uuid("bbbb0001"), title="b1")])
    c = a_story_plan(a_card_uuid("0000000c"), ["a", "b"], subtasks=[])
    d1 = a_subtask_plan(a_card_uuid("dddd0001"), title="d1")
    d = a_story_plan("d", [c.id], subtasks=[d1])
    stories = by_id(a, b, c, d)
    assert story_root(d, stories, PREFIX, BASE) == RootPlan("tip", "m3/base-0000000c", (c.id,))
    assert stack_bases(d, stories, PREFIX, BASE) == {d1.id: "m3/base-0000000c"}
```

- [ ] **Step 2: Run the test to verify it fails**

Run: `uv run pytest tests/modules/runs/application/logic/test_stack_geometry.py -q`
Expected: FAIL — `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.stack_geometry'`.

- [ ] **Step 3: Implement the geometry**

Create `unlit/modules/runs/application/logic/stack_geometry.py` (`story_tip` and `story_root` call each other; both
live here):

```python
from collections.abc import Mapping

from unlit.modules.runs.application.logic.short_id import short_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.stack import RootPlan


def subtask_branch(prefix: str, subtask: SubtaskPlan) -> str:
    """The branch a subtask's work lives on: exactly `task_branch`, derived, never looked up."""
    return task_branch(prefix, subtask)


def base_branch_name(prefix: str, story: StoryPlan) -> str:
    """The branch a multi-blocker story's merged base lives on: `<prefix>/base-<short_id(story.id)>`.

    `short_id` refuses a story id that is not a card id.
    """
    return f"{prefix}/base-{short_id(story.id)}"


def story_tip(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
    seen: set[str] | None = None,
) -> str:
    """The branch a story's stack ends on, what a dependent story roots from.

    The last subtask of the full ordered list, whatever its status. A story with no subtasks falls through to its own
    root with the same `seen`. Run `assert_no_blocker_cycles` first.
    """
    if story.subtasks:
        return subtask_branch(prefix, story.subtasks[-1])
    return story_root(story, stories_by_id, prefix, base_branch, seen).branch


def story_root(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
    seen: set[str] | None = None,
) -> RootPlan:
    """Where a story's stack starts: the base, one blocker's tip, or a merged base.

    No in-milestone blocker roots on `base_branch`; exactly one roots on that blocker's tip; two or more root on the
    story's own `base_branch_name`. A blocker's status never matters. Run `assert_no_blocker_cycles` first; meeting a
    story already in `seen` raises `DependencyCycleError`.
    """
    seen = set() if seen is None else seen
    if story.id in seen:
        raise DependencyCycleError(
            f"dag: dependency cycle reached story #{story.id} while computing its stack root"
        )
    seen.add(story.id)
    blockers = tuple(
        dep for dep in dict.fromkeys(story.blocked_by or []) if dep in stories_by_id
    )
    if not blockers:
        return RootPlan("base", base_branch, ())
    if len(blockers) > 1:
        return RootPlan("merged", base_branch_name(prefix, story), blockers)
    tip = story_tip(stories_by_id[blockers[0]], stories_by_id, prefix, base_branch, seen)
    return RootPlan("tip", tip, blockers)


def stack_bases(
    story: StoryPlan,
    stories_by_id: Mapping[str, StoryPlan],
    prefix: str,
    base_branch: str,
) -> dict[str, str]:
    """Each subtask id mapped to the branch it stacks on, in census order.

    The first subtask stacks on the story's root; every other one on the previous subtask in the full list, whatever
    its status. The root is computed even for a story with no subtasks, so its errors surface. Run
    `assert_no_blocker_cycles` first.
    """
    root = story_root(story, stories_by_id, prefix, base_branch).branch
    ordered = story.subtasks
    return {
        subtask.id: root if index == 0 else subtask_branch(prefix, ordered[index - 1])
        for index, subtask in enumerate(ordered)
    }
```

- [ ] **Step 4: Run the test to verify it passes**

Run: `uv run pytest tests/modules/runs/application/logic/test_stack_geometry.py -q`
Expected: PASS, `30 passed`.

- [ ] **Step 5: Run the lint and architecture gates**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/stack_geometry.py tests/modules/runs/application/logic/test_stack_geometry.py
git commit -m "runs: the stack geometry, where each story's stack roots and ends"
```

---

### Task 7: The test map, and the whole-card verification

**Files:**
- Create: `docs/project/engine-test-map/test_dag.md`

**Interfaces:**
- Consumes: every test named in Tasks 1-6.
- Produces: the test map, the shape of `docs/project/engine-test-map/test_census.md`.

- [ ] **Step 1: Write the test map**

Create `docs/project/engine-test-map/test_dag.md` with exactly this content:

````markdown
# Test map: `am` `tests/test_dag.py`

Source: `am` at `74cc2a0`, `tests/test_dag.py`, which tests `src/agent_manager/dag.py`. Card `1608463b`.

## Findings

- `am`'s `DependencyCycleError` docstring (`am:dag.py:135-141`) says a command turns it into an `ok: false` envelope
  through `cli.HANDLED`. No `am` test proves that (`am:tests/test_dag.py:289` asserts only that it is a `ValueError`),
  and no command is added in this milestone, so no `unlit` test proves it either. Milestone 5 (the `run` command,
  design l. 175) must prove the envelope.

## Where each name went

| `am` name (`am:dag.py` line) | `unlit` place | Why |
|---|---|---|
| `DependencyCycleError` (135) | `unlit/modules/runs/domain/errors.py`, after `CensusOrderError` | the errors the module's rules raise, each named for the module's thing; a direct `ValueError` subclass, as in `am` |
| `RootPlan` (304) | `unlit/modules/runs/domain/stack.py` | a value the module's rules return; a frozen stdlib `dataclass` with a `Literal` kind, as in `am`; not published |
| `_HEX32`, `short_id` (42-52) | `unlit/modules/runs/application/logic/short_id.py` | one file per rule; `_HEX32` stays private |
| `_NON_SLUG`, `slugify` (55-68) | `unlit/modules/runs/application/logic/slugify.py` | one file per rule; not `kernel/logic/`: no other module needs it yet |
| `_field`, `task_stem`, `task_branch` (71-87) | `unlit/modules/runs/application/logic/task_branch.py` | one rule, a card's task name; `_field` stays private there |
| `is_subtask_done`, `is_story_closed`, `remaining_subtasks` (95-126) | `unlit/modules/runs/application/logic/story_doneness.py` | one rule, what is left of a story |
| `topological_levels`, `compute_levels`, `compute_integrate_levels` (144-196) | `unlit/modules/runs/application/logic/story_levels.py` | one rule, the stories' dependency levels; the two entry points share the engine |
| `_has_open_descendant`, `milestone_is_open` (199-224) | `unlit/modules/runs/application/logic/milestone_is_open.py` | one rule; `_has_open_descendant` stays private there |
| `board_levels` (227-256) | `unlit/modules/runs/application/logic/board_levels.py` | one rule; keeps its own levelling loop, as in `am`: its record type and message differ from `topological_levels` |
| `assert_no_blocker_cycles` (263-295) | `unlit/modules/runs/application/logic/assert_no_blocker_cycles.py` | one rule; its inner `walk` stays a nested function |
| `subtask_branch`, `base_branch_name`, `story_tip`, `story_root`, `stack_bases` (322-418) | `unlit/modules/runs/application/logic/stack_geometry.py` | one rule, the stack geometry; `story_tip` and `story_root` call each other |

## Tests

| `am` test | verdict | `unlit` test | note |
|---|---|---|---|
| `test_short_id_is_first_eight_hex_chars_dashes_ignored:33` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_is_first_eight_hex_chars_dashes_ignored` |  |
| `test_short_id_lowercases_an_uppercase_uuid:37` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_lowercases_an_uppercase_uuid` |  |
| `test_short_id_rejects_anything_that_is_not_a_card_id:54` | moved | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_rejects_anything_that_is_not_a_card_id` | `am`'s table; each of its 8 rows is now a `pytest.param` with an id |
| `test_slugify_lowercases_and_collapses_punctuation_to_single_dashes:59` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_lowercases_and_collapses_punctuation_to_single_dashes` |  |
| `test_slugify_trims_surrounding_whitespace_and_inner_runs:63` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_trims_surrounding_whitespace_and_inner_runs` |  |
| `test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash:67` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_truncates_at_a_word_boundary_without_a_trailing_dash` |  |
| `test_slugify_keeps_a_slug_exactly_max_long_whole:71` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_keeps_a_slug_exactly_max_long_whole` |  |
| `test_slugify_defaults_to_a_max_of_twenty_four:75` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_defaults_to_a_max_of_twenty_four` |  |
| `test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to:79` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_hard_cuts_a_single_long_word_with_no_dash_to_fall_back_to` |  |
| `test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug:83` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_strips_non_ascii_to_dashes_leaving_a_branch_safe_slug` |  |
| `test_slugify_treats_none_as_the_empty_string_not_the_word_none:89` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_treats_none_as_the_empty_string_not_the_word_none` |  |
| `test_slugify_never_exceeds_max_and_never_ends_in_a_dash:93` | moved | `tests/modules/runs/application/logic/test_slugify.py::test_slugify_never_exceeds_max_and_never_ends_in_a_dash` | its two loops became a table over `(title, limit)`, 9 rows |
| `test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix:101` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_is_slug_then_short_id_so_the_id_is_a_stable_suffix` |  |
| `test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id:105` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_of_an_unslugifiable_title_is_the_bare_short_id` |  |
| `test_task_branch_prefixes_the_stem:109` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_branch_prefixes_the_stem` |  |
| `test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping:121` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_accepts_an_attribute_bearing_card_as_well_as_a_mapping` |  |
| `test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id:127` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_of_a_card_with_no_title_field_at_all_is_the_bare_short_id` |  |
| `test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id:132` | moved | `tests/modules/runs/application/logic/test_task_branch.py::test_task_stem_propagates_the_short_id_error_for_a_missing_or_bad_id` |  |
| `test_doneness_is_case_insensitive_for_subtasks_and_stories:166` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_doneness_is_case_insensitive_for_subtasks_and_stories` | `am`'s table; each of its 5 rows is now a `pytest.param` with an id |
| `test_doneness_treats_a_missing_status_as_not_done:171` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_doneness_treats_a_missing_status_as_not_done` |  |
| `test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo:177` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_a_closed_story_has_no_remaining_subtasks_even_if_they_are_todo` |  |
| `test_an_open_story_keeps_its_not_done_subtasks_in_order:182` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_an_open_story_keeps_its_not_done_subtasks_in_order` |  |
| `test_linear_chain_is_one_story_per_level:201` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_linear_chain_is_one_story_per_level` |  |
| `test_diamond_groups_the_two_middle_stories_in_input_order:206` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_diamond_groups_the_two_middle_stories_in_input_order` |  |
| `test_diamond_keeps_census_order_not_id_order_in_a_shared_level:210` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_diamond_keeps_census_order_not_id_order_in_a_shared_level` |  |
| `test_independent_roots_share_level_zero_in_input_order:215` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_independent_roots_share_level_zero_in_input_order` |  |
| `test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate:219` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_done_story_is_dropped_from_dispatch_but_kept_for_integrate` |  |
| `test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch:225` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_open_story_whose_subtasks_are_all_done_is_dropped_from_dispatch` |  |
| `test_an_open_story_with_no_subtasks_is_dropped_from_dispatch:234` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_open_story_with_no_subtasks_is_dropped_from_dispatch` |  |
| `test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero:239` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_blocked_by_a_finished_story_and_an_external_id_lands_in_level_zero` |  |
| `test_an_external_blocker_is_ignored_by_the_level_engine:244` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_external_blocker_is_ignored_by_the_level_engine` |  |
| `test_levels_return_the_same_objects_and_leave_the_input_list_alone:249` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_levels_return_the_same_objects_and_leave_the_input_list_alone` |  |
| `test_empty_input_has_no_levels:257` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_empty_input_has_no_levels` |  |
| `test_a_two_story_cycle_stops_the_level_engine_naming_both:263` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_two_story_cycle_stops_the_level_engine_naming_both` |  |
| `test_the_level_engine_lists_a_cycle_in_input_order_not_id_order:269` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_the_level_engine_lists_a_cycle_in_input_order_not_id_order` |  |
| `test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle:275` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_the_level_engine_names_only_the_unplaced_stories_of_a_cycle` |  |
| `test_a_self_blocking_story_stops_the_level_engine:284` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_self_blocking_story_stops_the_level_engine` |  |
| `test_a_dependency_cycle_error_is_a_value_error:289` | moved | `tests/modules/runs/domain/test_errors.py::test_a_dependency_cycle_error_is_a_value_error` | in the domain errors file, away from its `am` neighbours |
| `test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked:293` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_two_story_cycle_is_reported_as_a_trail_from_the_first_story_walked` |  |
| `test_the_cycle_trail_follows_input_order_for_where_it_starts:300` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_the_cycle_trail_follows_input_order_for_where_it_starts` |  |
| `test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it:306` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_the_cycle_trail_omits_a_non_cyclic_story_that_led_into_it` |  |
| `test_a_self_blocking_story_is_a_one_story_cycle:315` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_self_blocking_story_is_a_one_story_cycle` |  |
| `test_a_cycle_between_finished_stories_is_still_caught:320` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_cycle_between_finished_stories_is_still_caught` |  |
| `test_an_external_blocker_does_not_trip_the_cycle_check:326` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_an_external_blocker_does_not_trip_the_cycle_check` |  |
| `test_an_acyclic_milestone_passes_the_cycle_check:331` | moved | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_an_acyclic_milestone_passes_the_cycle_check` |  |
| `test_base_branch_name_is_the_prefix_then_base_then_the_short_id:364` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_base_branch_name_is_the_prefix_then_base_then_the_short_id` |  |
| `test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id:370` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_base_branch_name_refuses_a_story_whose_id_is_not_a_card_id` |  |
| `test_a_root_plan_is_frozen_and_compares_by_value:375` | moved | `tests/modules/runs/domain/test_stack.py::test_a_root_plan_is_frozen_and_compares_by_value` | in the domain stack file, away from its `am` neighbours |
| `test_subtask_branch_is_task_branch_so_names_have_one_source:382` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_subtask_branch_is_task_branch_so_names_have_one_source` |  |
| `test_subtask_branch_passes_task_branchs_bad_id_error_through:387` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_subtask_branch_passes_task_branchs_bad_id_error_through` |  |
| `test_a_story_with_no_blockers_roots_on_the_base_branch:392` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_with_no_blockers_roots_on_the_base_branch` |  |
| `test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch:397` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_blocked_only_outside_the_milestone_roots_on_the_base_branch` |  |
| `test_a_missing_blocked_by_is_read_as_no_blockers:402` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_missing_blocked_by_is_read_as_no_blockers` |  |
| `test_a_story_tip_is_the_branch_of_its_last_subtask:409` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_tip_is_the_branch_of_its_last_subtask` |  |
| `test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask:414` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_one_in_milestone_blocker_roots_on_that_blockers_last_subtask` |  |
| `test_external_blockers_beside_one_in_milestone_blocker_are_ignored:422` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_external_blockers_beside_one_in_milestone_blocker_are_ignored` |  |
| `test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed:430` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_done_blocker_still_yields_its_tip_because_done_is_not_landed` |  |
| `test_a_subtask_less_blocker_falls_through_to_its_own_root:441` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_blocker_falls_through_to_its_own_root` |  |
| `test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip:452` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_story_with_no_blockers_has_the_base_as_its_tip` |  |
| `test_the_seen_guard_stops_a_cycle_between_subtask_less_stories:457` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_seen_guard_stops_a_cycle_between_subtask_less_stories` |  |
| `test_a_pre_populated_seen_containing_the_story_raises:467` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_pre_populated_seen_containing_the_story_raises` |  |
| `test_repeated_top_level_calls_each_get_a_fresh_seen:473` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_repeated_top_level_calls_each_get_a_fresh_seen` | the `for _ in range(2)` loop was unrolled: each assertion written twice in sequence |
| `test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order:483` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_two_in_milestone_blockers_root_on_a_merged_base_in_blocked_by_order` |  |
| `test_two_blockers_give_a_merged_root:493` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_two_blockers_give_a_merged_root` |  |
| `test_a_duplicated_blocker_in_a_merged_root_is_listed_once:502` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_duplicated_blocker_in_a_merged_root_is_listed_once` |  |
| `test_three_blockers_one_done_all_count_toward_the_merged_root:509` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_three_blockers_one_done_all_count_toward_the_merged_root` |  |
| `test_a_blocker_listed_twice_counts_once:520` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_blocker_listed_twice_counts_once` |  |
| `test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask:528` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_anchor_on_the_full_list_even_past_a_done_first_subtask` |  |
| `test_stack_bases_of_a_closed_story_still_maps_every_subtask:542` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_closed_story_still_maps_every_subtask` |  |
| `test_stack_bases_of_a_story_with_no_subtasks_is_empty:552` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_story_with_no_subtasks_is_empty` |  |
| `test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip:557` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_subtask_less_story_on_two_blockers_has_no_bases_and_its_merged_base_as_tip` |  |
| `test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base:567` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_of_a_two_blocker_story_root_its_first_subtask_on_the_merged_base` |  |
| `test_stack_bases_surfaces_a_malformed_subtask_id:578` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_stack_bases_surfaces_a_malformed_subtask_id` |  |
| `test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip:587` | moved | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_milestone_two_board_stacks_each_story_on_the_previous_ones_tip` | also calls `assert_no_blocker_cycles` |
| `test_independent_milestones_share_level_zero_in_input_order:637` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_independent_milestones_share_level_zero_in_input_order` |  |
| `test_a_milestone_chain_is_one_milestone_per_level:641` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_milestone_chain_is_one_milestone_per_level` |  |
| `test_board_levels_keeps_input_order_not_id_order_in_a_shared_level:646` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_input_order_not_id_order_in_a_shared_level` |  |
| `test_an_external_blocker_is_ignored_by_board_levels:651` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_external_blocker_is_ignored_by_board_levels` |  |
| `test_a_duplicated_blocker_does_not_hold_a_milestone_back:656` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_duplicated_blocker_does_not_hold_a_milestone_back` |  |
| `test_board_levels_returns_the_same_objects_and_leaves_the_input_alone:661` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_returns_the_same_objects_and_leaves_the_input_alone` |  |
| `test_board_levels_of_no_roots_is_empty:669` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_of_no_roots_is_empty` |  |
| `test_a_two_milestone_cycle_stops_board_levels_naming_both:673` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_two_milestone_cycle_stops_board_levels_naming_both` |  |
| `test_board_levels_names_only_the_unplaced_milestones_of_a_cycle:679` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_names_only_the_unplaced_milestones_of_a_cycle` |  |
| `test_a_self_blocking_milestone_stops_board_levels:688` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_self_blocking_milestone_stops_board_levels` |  |
| `test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero:697` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_done_milestone_is_dropped_and_what_it_blocked_moves_to_level_zero` |  |
| `test_an_open_milestone_with_only_done_descendants_is_dropped:702` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_open_milestone_with_only_done_descendants_is_dropped` |  |
| `test_an_open_milestone_with_no_children_is_dropped:710` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_an_open_milestone_with_no_children_is_dropped` |  |
| `test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild:715` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_a_root_whose_only_open_work_is_a_grandchild` |  |
| `test_board_levels_reads_done_case_insensitively:720` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_reads_done_case_insensitively` |  |
| `test_board_levels_of_only_finished_milestones_is_empty:729` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_of_only_finished_milestones_is_empty` |  |
| `test_a_cycle_through_a_done_milestone_does_not_stop_board_levels:734` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_a_cycle_through_a_done_milestone_does_not_stop_board_levels` |  |
| `test_finished_statuses_are_done_for_subtasks_and_stories:746` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_finished_statuses_are_done_for_subtasks_and_stories` | the `FINISHED` list became 4 rows; in the doneness file, away from its `am` neighbours |
| `test_out_of_play_subtasks_are_not_remaining_work:753` | moved | `tests/modules/runs/application/logic/test_story_doneness.py::test_out_of_play_subtasks_are_not_remaining_work` | the `OUT_OF_PLAY` list became 4 rows; in the doneness file, away from its `am` neighbours; also asserts `compute_levels([only]) == []` |
| `test_an_out_of_play_story_is_never_dispatched:762` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_an_out_of_play_story_is_never_dispatched` | the `OUT_OF_PLAY` list became 4 rows |
| `test_a_story_blocked_by_a_finished_story_lands_in_level_zero:768` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_story_blocked_by_a_finished_story_lands_in_level_zero` | the `FINISHED` list became 4 rows |
| `test_a_blocker_on_an_out_of_play_story_is_ignored:774` | moved | `tests/modules/runs/application/logic/test_story_levels.py::test_a_blocker_on_an_out_of_play_story_is_ignored` | the `OUT_OF_PLAY` list became 4 rows |
| `test_board_levels_drops_a_finished_root_and_a_finished_tree:780` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_drops_a_finished_root_and_a_finished_tree` | the `FINISHED` list became 4 rows |
| `test_board_levels_ignores_out_of_play_cards:789` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_ignores_out_of_play_cards` | the `OUT_OF_PLAY` list became 4 rows |
| `test_board_levels_blocker_released_by_a_finished_milestone:801` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_blocker_released_by_a_finished_milestone` | the `FINISHED` list became 4 rows |
| `test_milestone_is_open:837` | moved | `tests/modules/runs/application/logic/test_milestone_is_open.py::test_milestone_is_open` | `am`'s 11 rows, each id rewritten as a sentence; in its own file, away from its `am` neighbours |
| `test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps:841` | moved | `tests/modules/runs/application/logic/test_board_levels.py::test_board_levels_keeps_exactly_the_milestones_milestone_is_open_keeps` | also imports `milestone_is_open` |
| — | added | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_of_a_dashless_uuid_is_its_first_eight_hex_chars` | a card id stored without dashes gives the same short id |
| — | added | `tests/modules/runs/application/logic/test_short_id.py::test_short_id_names_the_refused_value_in_its_message` | a table: the refused value's `repr` is in the exact message |
| — | added | `tests/modules/runs/application/logic/test_story_levels.py::test_a_duplicated_blocker_does_not_hold_a_story_back` | a story listing the same blocker twice is not held back a level |
| — | added | `tests/modules/runs/application/logic/test_story_levels.py::test_a_level_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_assert_no_blocker_cycles.py::test_a_three_story_cycle_is_reported_as_its_full_trail` | pins the whole message, em dash included, for a three-story trail |
| — | added | `tests/modules/runs/application/logic/test_board_levels.py::test_a_milestone_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_stack_geometry.py::test_the_stack_root_cycle_message_is_exact` | pins the whole message, `dag: ` prefix included |
| — | added | `tests/modules/runs/application/logic/test_stack_geometry.py::test_a_story_blocked_by_a_subtask_less_merged_story_roots_on_that_merged_base` | a dependant of a subtask-less two-blocker story roots on that story's merged base |
````

- [ ] **Step 2: Check every `am` test function is in the map, once, in order**

Run:

```bash
diff <(grep -o '^def test_[a-z_]*' /home/mtts/Code/agent-manager-pin/tests/test_dag.py | sed 's/^def //') \
     <(grep -o '^| `test_[a-z_]*' docs/project/engine-test-map/test_dag.md | sed 's/^| `//')
grep -c '^| `test_' docs/project/engine-test-map/test_dag.md
grep -c '| added |' docs/project/engine-test-map/test_dag.md
```

Expected: no diff output, then `101`, then `8`.

- [ ] **Step 3: Check every `unlit` test the map names exists**

Run:

```bash
uv run pytest -q --collect-only $(grep -o '`tests/[^`]*::[a-z_]*`' docs/project/engine-test-map/test_dag.md | tr -d '`' | sort -u) | tail -1
```

Expected: `163 tests collected` (109 distinct test functions, tables expanded), no `ERROR` and no `not found`.

- [ ] **Step 4: Run the full gates**

Run:

```bash
timeout 900 uv run pytest -q
uv run ruff check
uv run xarch check --strict
```

Expected: all tests pass (the trial ran 3817), `All checks passed!`, `OK: no violations` with no `strict:` finding.

- [ ] **Step 5: Commit**

```bash
git add docs/project/engine-test-map/test_dag.md
git commit -m "docs: the test map for am's test_dag.py"
```

---

## Self-review against the spec

- **Placement and Files:** every row of the spec's Files table is a task's file: errors/stack/builders/test_errors/
  test_stack (Task 1); short_id, slugify, task_branch (Task 2); story_doneness, story_levels (Task 3);
  assert_no_blocker_cycles (Task 4); milestone_is_open, board_levels (Task 5); stack_geometry (Task 6); the map
  (Task 7). Imports follow the spec's who-imports-whom list; only `short_id.py` and `slugify.py` import `re`.
- **Behaviour B1-B9:** each function's body is `am`'s, line for line, with `am`'s comments and banners dropped and
  docstrings cut to the contract (B9). Messages are unchanged, `dag: ` prefix and em dash included.
- **Tests:** all 101 `am` test functions are placed per the spec's list (3 + 9 + 6 + 6 + 18 + 1 + 7 + 1 + 28 + 21 + 1),
  plus the 8 added ones; the trial's per-file counts were 5, 9, 6, 6, 20, 1 (`test_errors.py` gain), 8, 1, 30, 22, 1.
  Loops became tables (l. 93) or were unrolled (l. 473); `FINISHED`/`OUT_OF_PLAY` became written-out rows with
  sentence ids; `am`'s `_sub`, `_story`, `_diamond`, `_root`, `_card`, `_story_id`, `_gsub` became the builders;
  `_ids`, `_node_ids`, `_by_id`, `_CardObject` became `ids`, `node_ids`, `by_id`, `ACard`.
- **Test map:** 101 `moved` rows in `am`'s order, none `left`, 8 `added`; the one finding as worded in the spec.
- **Review Focus:** each of the five lines is pinned by a named test in its owning task.
- **Placeholder scan:** none; every step carries its code or command.
- **Type consistency:** builder and rule signatures in the Interfaces blocks match the code blocks.
<!-- task-pipeline: validated -->
