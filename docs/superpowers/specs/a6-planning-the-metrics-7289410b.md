# A6 planning: the metrics, in cards: design

Card `7289410b` (milestone M10 `unlit plan` v2, story S "sharing and coverage"). It is the parent plan's Task 6 (A6),
blocked by A5 (`df7dfdfb`, the rule COVERAGE, already in this worktree at `4ed46812`). It consumes `in_order` from A4
(`application/logic/reach.py:20`), `Proposal` and `CardDraft` from story A (`domain/proposal.py`) and the builders of
`tests/modules/planning/builders.py`. Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called
**PV2** below. Parent plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is
in this checkout's tree; read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those
files at that branch head.

## 0. Step limit (read first)

In every step of this card (spec, plan, implement, review) **never run the whole suite** (no `uv run pytest -q -n 4`)
and never a whole folder such as `tests/`, `tests/modules/`, `tests/modules/planning/` or
`tests/modules/planning/application/logic/`. A step has a 30-minute limit, and the whole suite with the run's temp
folder on disk does not fit in it; steps of two earlier milestones were killed for this. Run only the two test files
this card names:

```
uv run pytest -q tests/modules/planning/application/logic/test_critical_path.py tests/modules/planning/application/logic/test_story_lanes.py
```

plus `uv run ruff check` and `uv run xarch check --strict`. The run's own verify step runs the full gate after review.
The reviewer does not run the suite either.

The plan written from this spec must open with this exact first line:

```
STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
```

Where PP's "Global Constraints" (PP lines 21-22, "Gates, all green after every task") or PP Task 6 Step 4 (PP line
333, "Gates") say to run more than that, this section wins.

## 1. Goal

PV2 **V9** (line 52): "the metrics, in cards: the critical path and the lanes (section 7)." Deliverable (PP Task 6,
lines 315-320): the frozen type `PlanMetrics`, and three pure functions over a `Proposal`:

- `critical_path(proposal: Proposal) -> tuple[str, ...]` in `application/logic/critical_path.py`;
- `story_levels(proposal: Proposal) -> tuple[tuple[str, ...], ...]` and `lanes(proposal: Proposal) -> tuple[str, ...]`
  in `application/logic/story_lanes.py`.

Nothing calls them yet: `judge_proposal` (Task 7) builds a `PlanMetrics` from them, and `unlit plan check` (Task 8)
prints it.

## 2. Inherited constraints

- PV2 section 7, line 188: "In cards, not minutes. Both are pure functions over a proposal that STRUCTURE accepted."
- PV2 section 7, lines 190-192 (critical path): "A story weighs its number of subtasks; the path is the heaviest chain
  of stories over `blocked_by`, written as the subtask keys from first to last. A tie keeps the chain found first in
  file order."
- PV2 section 7, lines 193-195 (lanes): "the widest dependency level, where a story is in the first level in which all
  its blockers are placed. These are the levels `unlit run` dispatches (`runs/application/logic/story_levels.py`).
  Written as the story keys of that level."
- PV2 section 12, Q6, lines 290-291: lanes are the widest level, not the largest set of stories with no path between
  them, "because that is what a run dispatches at once".
- PV2 section 6, lines 152-154: when STRUCTURE reports, there are no metrics; so in use the functions only see
  proposals with unique keys, one milestone, story edges only between stories, no cycle among stories, every story
  with at least one subtask, and each story's subtasks one chain (PV2 line 158). They must still answer, without
  raising and without looping forever, on any `Proposal` value (the `Proposal` docstring in `domain/proposal.py`:
  "every method answers for such a proposal without raising").
- PV2 section 11, line 265: minutes and slots are out of scope; "the metrics here count cards, so minutes replace the
  weight of a story and nothing else changes".
- PV2 section 10, lines 246-248: every file is reached by a test of its tier; `domain/` and `application/logic/` are
  unit tier. Lines 254-255: a function `no-twins` or `no-duplicates` reports as a copy of one in another module is not
  renamed to pass; the card stops and escalates.
- PP "Global Constraints", lines 19-40: no Pydantic in `unlit/modules/planning/`; no `#` comments in `unlit/` or
  `tests/` (tool directives stay); docstrings state the contract only; no test asserts on the wall clock; temporary
  files only under `tmp_path` or the sandbox (none needed here).
- Card text: do not change `tests/modules/planning/builders.py` or a package file (`__init__.py`). `domain/published.py`
  is the only story-A file this card changes, and only by adding `PlanMetrics`.

## 3. Behavior

### 3.1 The files and where they live

| File | `uv run xarch where` answer |
|---|---|
| `unlit/modules/planning/application/logic/critical_path.py` (new) | `application/logic/ in module 'planning'`: pure functions over the module's domain objects; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock and no I/O; unit tier, `tests/modules/planning/application/logic/test_critical_path.py` |
| `unlit/modules/planning/application/logic/story_lanes.py` (new) | same part and rules; unit tier, `tests/modules/planning/application/logic/test_story_lanes.py` |
| `unlit/modules/planning/domain/published.py` (exists) | `domain/ in module 'planning'`: entities and values, invariants only; unit tier |

The implementer runs `uv run xarch where <path>` before creating each new file and confirms that answer.
`critical_path.py` imports `Proposal` (and `CardDraft` if a helper needs it) from `domain/proposal.py` and `in_order`
from `application/logic/reach.py`. `story_lanes.py` imports `Proposal` only. Neither imports `PlanMetrics`.

### 3.2 `PlanMetrics`

Added to `domain/published.py`, after `Finding`:

- `@dataclass(frozen=True) class PlanMetrics` with two fields, in this order: `critical_path: tuple[str, ...]` (subtask
  keys) and `lanes: tuple[str, ...]` (story keys). No defaults, no methods.
- Docstring, contract only: the metrics of a proposal, counted in cards: `critical_path` is the subtask keys of the
  heaviest chain of stories, first to last; `lanes` is the story keys of the widest dependency level.
- Value equality and hashing come from the frozen dataclass; assigning a field raises `FrozenInstanceError`.

### 3.3 Terms used by both files

- The **stories** are `proposal.stories` (cards whose level is `"story"`, in file order).
- The **story blockers** of a story `s` are the entries of `s.blocked_by` that are the key of a story, in the order
  written. An entry naming a subtask, the milestone or no card is ignored, as `topological_levels` ignores ids outside
  its list (`runs/application/logic/story_levels.py:12`).
- A **chain** is a sequence of stories `s1, ..., sn` (n >= 1) where each `s(i)` is a story blocker of `s(i+1)`.
- The **weight** of a story is `len(proposal.children(story.key))`; a story with no children weighs 0. The weight of a
  chain is the sum of its stories' weights.

### 3.4 `critical_path(proposal) -> tuple[str, ...]`

- Answers the keys of the **heaviest chain**: for each story of the chain, first to last, the keys of
  `in_order(proposal, proposal.children(story.key))`. So within a story the subtasks come in their `blocked_by` order,
  whatever their order in the file (`in_order` puts a card after every card it reaches, lower `index` first otherwise).
- Length: the weight of the chain (every child of every story on it, once).
- **Tie** between chains of equal weight, deterministic and "the first in file order": the chain whose last story comes
  first in file order wins; walking back from a story, the predecessor is its heaviest-ending story blocker, and among
  equally heavy ones the one first in file order. Equivalently: compute for each story the best weight of a chain ending
  at it, comparing with strict `>` while scanning blockers and stories in file order.
- A chain through a weight-0 story still counts its other stories; the weight-0 story contributes no key.
- No stories (an empty `cards`, only a milestone): `()`.
- Pure and total: it reads nothing, writes nothing, takes no port, clock or disk, never raises and always ends on any
  `Proposal` value. On a cycle among stories (which STRUCTURE refuses before the metrics run) the answer is some tuple of
  subtask keys of the proposal; which one is not part of the contract, but the call returns.

Docstring: the heaviest chain of stories over `blocked_by`, each story weighing its number of subtasks, as the subtask
keys first to last, each story's subtasks in `blocked_by` order; the tie rule; `()` without stories; "It never raises".

### 3.5 `story_levels(proposal) -> tuple[tuple[str, ...], ...]`

- Level 0 holds every story with no story blocker; level k+1 holds every story not yet placed whose story blockers are
  all in levels 0..k. Each level lists story keys in file order. Empty levels never appear.
- Every story key appears in exactly one level. No stories: `()`.
- Never raises and always ends. On a cycle among stories the stories that can never be placed form **one last level**,
  in file order (where `topological_levels` raises `DependencyCycleError`, this one does not: STRUCTURE already refused
  the cycle).
- Docstring: the levels, the "ignored blocker" rule, file order within a level, the last level on a cycle, "It never
  raises".

### 3.6 `lanes(proposal) -> tuple[str, ...]`

- The longest level of `story_levels(proposal)`; among levels of equal length, the first one. No stories: `()`.
- Never raises. Docstring: the widest dependency level, the first on a tie, `()` without stories.

### 3.7 The guard `no-duplicates`

`story_levels` answers keys from a `Proposal` and raises nothing; `topological_levels` takes `StoryPlan` objects and
raises on a cycle (PP lines 322-324). If `no-duplicates` or `no-twins` still reports `story_levels` (or any new
function) as a copy of one in another module: **STOP AND ESCALATE**. Its `fix:` would move a function of `runs`, which
this card may not touch. Never rename, pad or move code to pass a guard.

## 4. Tests

Both files are **unit tier** (PV2 lines 246-248; `xarch where` in 3.1): they test pure functions of
`application/logic/` on proposals built in memory with `tests/modules/planning/builders.py` (`milestone()`,
`story(key, blocked_by)`, `subtask(key, parent, blocked_by)`, `proposal(*cards)`). No port, no `wired_app`, no fake,
no mock, no temporary file: the functions have no edge. They are not use-case tables (there is no `Result` union), so
plain `test_` functions are used, as in `test_overlap_rule.py`; no `if`/`for`/`while`/`match`/`try` in a test body. Each
test asserts the whole answer with `==` on the full tuple, so order is pinned.

`PlanMetrics` (domain, unit tier) is reached through these unit tests (card text, "Guard wiring"): the diamond test of
each file also asserts `PlanMetrics(critical_path=critical_path(given), lanes=lanes(given)) == PlanMetrics(
critical_path=(<six keys>), lanes=("a", "b"))`. No `tests/modules/planning/domain/test_published.py` is created, unless
`xarch check --strict` (`dead-code`) asks for it; then the plan adds it with one test that builds a `PlanMetrics` and
checks it is frozen, and the size still stays under 300.

**The diamond** (card text), shared by both files as a module-level constant built with the builders:
`milestone()`; stories `a`, `b`, `c` (blocked by `a` and `b`), `d` (blocked by `c`); subtasks `a1`, `a2` (blocked by
`a1`), `a3` (blocked by `a2`) under `a`; `b1` under `b`; `c1`, `c2` (blocked by `c1`) under `c`; `d1` under `d`.
Chains: `a,c,d` weighs 6; `b,c,d` weighs 4.

### 4.1 `tests/modules/planning/application/logic/test_critical_path.py`

| Test | Given | Then (proves) |
|---|---|---|
| `test_the_critical_path_is_the_chain_with_the_most_subtasks` | the diamond | `("a1", "a2", "a3", "c1", "c2", "d1")`, and the `PlanMetrics` assertion above (3.4 heaviest chain, 3.2) |
| `test_one_story_is_its_own_path` | `milestone()`, story `s`, subtasks `s1`, `s2` (blocked by `s1`) | `("s1", "s2")` (3.4, n = 1) |
| `test_a_tie_keeps_the_first_chain_in_file_order` | stories in file order `y`, `x`, `z` (blocked by `x` and `y`), then one subtask each (`y1`, `x1`, `z1`) | `("y1", "z1")`: `y,z` and `x,z` both weigh 2; of `z`'s equally heavy blockers, `y` comes first in file order (not first in `blocked_by` order, not first by name) (3.4 tie) |
| `test_subtasks_come_in_chain_order_whatever_the_file_order` | story `c` (blocked by `a`) written **before** story `a`; under `a`, subtask `a2` (blocked by `a1`) written before `a1`; under `c`, `c1` | `("a1", "a2", "c1")`: stories in chain order, subtasks in `blocked_by` order, not file order (3.4) |

### 4.2 `tests/modules/planning/application/logic/test_story_lanes.py`

| Test | Given | Then (proves) |
|---|---|---|
| `test_levels_place_a_story_after_all_its_blockers` | the diamond | `story_levels` gives `(("a", "b"), ("c",), ("d",))` (3.5) |
| `test_the_lanes_are_the_widest_level` | the diamond | `lanes` gives `("a", "b")`, and the `PlanMetrics` assertion above (3.6, 3.2) |
| `test_unrelated_stories_are_one_level` | `milestone()`, stories `a`, `b`, `c` with no `blocked_by`, one subtask each | `story_levels` gives `(("a", "b", "c"),)` and `lanes` gives `("a", "b", "c")` (3.5, 3.6) |

Before Step 3 (implement), both files fail on the import of the missing modules (and `PlanMetrics`). After it, the
seven tests pass with the command of section 0.

## 5. Review focus for the planner

Inputs the spec implies and the seven tests above do not pin by themselves. The plan adds each as one more test
function in the file that owns the code (names below), in the same style:

1. **No stories.** A proposal of only `milestone()`, and `proposal()` with no cards: `critical_path` gives `()`,
   `story_levels` gives `()`, `lanes` gives `()`. Tests `test_critical_path.py::test_no_stories_is_an_empty_path`,
   `test_story_lanes.py::test_no_stories_is_no_level_and_no_lane`.
2. **A tie between two levels of equal width.** Stories `a`, `b`; `c` and `d` both blocked by `a`: levels
   `(("a", "b"), ("c", "d"))`, lanes `("a", "b")`. Test `test_story_lanes.py::test_a_tie_keeps_the_first_widest_level`.
3. **A cycle among stories** (STRUCTURE refuses it, but the function must not hang or raise): stories `a` (blocked by
   `b`), `b` (blocked by `a`), `c`; one subtask each. `story_levels` gives `(("c",), ("a", "b"))`; `critical_path`
   returns (assert only that it is a tuple whose keys are subtask keys of the proposal, by comparing `set(...)` with a
   subset check). Tests `test_story_lanes.py::test_stories_in_a_cycle_form_the_last_level`,
   `test_critical_path.py::test_a_cycle_among_stories_still_returns`.
4. **A blocker that is not a story.** Story `b` blocked by `"a1"` (a subtask of story `a`) and by `"nope"` (no card):
   both ignored, so `story_levels` gives `(("a", "b"),)`. Test
   `test_story_lanes.py::test_a_blocker_that_is_not_a_story_is_ignored`.
5. **A story with no subtask on the chain.** Stories `a` (one subtask `a1`), `e` (blocked by `a`, no subtask), `f`
   (blocked by `e`, one subtask `f1`): `critical_path` gives `("a1", "f1")`. Test
   `test_critical_path.py::test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain`.

These five extra tests keep the card well under 300 lines.

## 6. Size

About 180 lines (PP line 309): roughly 50-60 lines of code (two logic files and the dataclass) and 110-130 lines of
tests. If the count clearly passes 300 lines, or a step nears 30 minutes, **stop and escalate**; the split point is
between the two logic files (critical path with `PlanMetrics`; story levels and lanes), each green on its own. Do not
take in work of another card.

## 7. Guards and order of work

- Order: write `test_critical_path.py` and `test_story_lanes.py`, run them and see them fail on the import, add
  `PlanMetrics` to `published.py`, write `critical_path.py` and `story_lanes.py`, run the two test files,
  `uv run ruff check`, `uv run xarch check --strict`. One commit for the card, line:
  `planning: the critical path and the lanes of a proposal, in cards` (with the `Plan-Hash` trailer the workflow
  asks for on card branches).
- `dead-code` (strict): each new file is reached by its unit test; `PlanMetrics` by both. No port, no service, no wiring
  in `bootstrap/`.
- `no-duplicates` / `no-twins`: section 3.7.
- `no-comments`: no `#` comments in the new files. Docstrings state the contracts of section 3 only.

## 8. Out of scope

- Minutes, slots, the estimator and calibration (PV2 section 11, lines 264-265): the weight of a story is its number of
  subtasks, nothing else; `est_lines` is not read.
- Lanes as the largest antichain of stories (PV2 Q6, line 290): not computed.
- Printing the metrics, the JSON keys `critical_path`, `critical_cards`, `lanes`, `lane_count` (PV2 line 197): Task 8.
  Building a `PlanMetrics` from the two functions and skipping the metrics when STRUCTURE reports: `judge_proposal`,
  Task 7.
- The rules (STRUCTURE, FILES, SIZE of story R; OVERLAP, DOCS-AFTER-CODE of A4; COVERAGE of A5), every use case, port,
  service, adapter, command and contract (Tasks 7 to 12), the documentation (Task 13).
- Any change to `tests/modules/planning/builders.py`, a package file (`__init__.py`), the other story-A files
  (`domain/proposal.py`, `domain/errors.py`, `application/logic/read_proposal.py`), `reach.py` and the rule files and
  their tests, the modules `runs` (including `runs/application/logic/story_levels.py`), `runstore`, `workflow`,
  `kernel`, the profile, `tests/architecture/`, or the `am` recordings.
