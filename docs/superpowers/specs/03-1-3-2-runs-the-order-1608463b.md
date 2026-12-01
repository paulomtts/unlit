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
