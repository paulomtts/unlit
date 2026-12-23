STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.

# Spec (prepended verbatim from `docs/superpowers/specs/a6-planning-the-metrics-7289410b.md`)

## A6 planning: the metrics, in cards: design

Card `7289410b` (milestone M10 `unlit plan` v2, story S "sharing and coverage"). It is the parent plan's Task 6 (A6),
blocked by A5 (`df7dfdfb`, the rule COVERAGE, already in this worktree at `4ed46812`). It consumes `in_order` from A4
(`application/logic/reach.py:20`), `Proposal` and `CardDraft` from story A (`domain/proposal.py`) and the builders of
`tests/modules/planning/builders.py`. Parent spec: `docs/superpowers/specs/2026-12-16-unlit-plan-v2-design.md`, called
**PV2** below. Parent plan: `docs/superpowers/plans/2026-12-16-unlit-plan-v2.md`, called **PP** below. Neither file is
in this checkout's tree; read them with `git show docs/unlit-plan-v2-spec:<path>`. Line numbers below are of those
files at that branch head.

### 0. Step limit (read first)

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

### 1. Goal

PV2 **V9** (line 52): "the metrics, in cards: the critical path and the lanes (section 7)." Deliverable (PP Task 6,
lines 315-320): the frozen type `PlanMetrics`, and three pure functions over a `Proposal`:

- `critical_path(proposal: Proposal) -> tuple[str, ...]` in `application/logic/critical_path.py`;
- `story_levels(proposal: Proposal) -> tuple[tuple[str, ...], ...]` and `lanes(proposal: Proposal) -> tuple[str, ...]`
  in `application/logic/story_lanes.py`.

Nothing calls them yet: `judge_proposal` (Task 7) builds a `PlanMetrics` from them, and `unlit plan check` (Task 8)
prints it.

### 2. Inherited constraints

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

### 3. Behavior

#### 3.1 The files and where they live

| File | `uv run xarch where` answer |
|---|---|
| `unlit/modules/planning/application/logic/critical_path.py` (new) | `application/logic/ in module 'planning'`: pure functions over the module's domain objects; may import its own module's `application/logic/` and `domain/`, `kernel/`, `kernel/logic/`; no libraries; no clock and no I/O; unit tier, `tests/modules/planning/application/logic/test_critical_path.py` |
| `unlit/modules/planning/application/logic/story_lanes.py` (new) | same part and rules; unit tier, `tests/modules/planning/application/logic/test_story_lanes.py` |
| `unlit/modules/planning/domain/published.py` (exists) | `domain/ in module 'planning'`: entities and values, invariants only; unit tier |

The implementer runs `uv run xarch where <path>` before creating each new file and confirms that answer.
`critical_path.py` imports `Proposal` (and `CardDraft` if a helper needs it) from `domain/proposal.py` and `in_order`
from `application/logic/reach.py`. `story_lanes.py` imports `Proposal` only. Neither imports `PlanMetrics`.

#### 3.2 `PlanMetrics`

Added to `domain/published.py`, after `Finding`:

- `@dataclass(frozen=True) class PlanMetrics` with two fields, in this order: `critical_path: tuple[str, ...]` (subtask
  keys) and `lanes: tuple[str, ...]` (story keys). No defaults, no methods.
- Docstring, contract only: the metrics of a proposal, counted in cards: `critical_path` is the subtask keys of the
  heaviest chain of stories, first to last; `lanes` is the story keys of the widest dependency level.
- Value equality and hashing come from the frozen dataclass; assigning a field raises `FrozenInstanceError`.

#### 3.3 Terms used by both files

- The **stories** are `proposal.stories` (cards whose level is `"story"`, in file order).
- The **story blockers** of a story `s` are the entries of `s.blocked_by` that are the key of a story, in the order
  written. An entry naming a subtask, the milestone or no card is ignored, as `topological_levels` ignores ids outside
  its list (`runs/application/logic/story_levels.py:12`).
- A **chain** is a sequence of stories `s1, ..., sn` (n >= 1) where each `s(i)` is a story blocker of `s(i+1)`.
- The **weight** of a story is `len(proposal.children(story.key))`; a story with no children weighs 0. The weight of a
  chain is the sum of its stories' weights.

#### 3.4 `critical_path(proposal) -> tuple[str, ...]`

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

#### 3.5 `story_levels(proposal) -> tuple[tuple[str, ...], ...]`

- Level 0 holds every story with no story blocker; level k+1 holds every story not yet placed whose story blockers are
  all in levels 0..k. Each level lists story keys in file order. Empty levels never appear.
- Every story key appears in exactly one level. No stories: `()`.
- Never raises and always ends. On a cycle among stories the stories that can never be placed form **one last level**,
  in file order (where `topological_levels` raises `DependencyCycleError`, this one does not: STRUCTURE already refused
  the cycle).
- Docstring: the levels, the "ignored blocker" rule, file order within a level, the last level on a cycle, "It never
  raises".

#### 3.6 `lanes(proposal) -> tuple[str, ...]`

- The longest level of `story_levels(proposal)`; among levels of equal length, the first one. No stories: `()`.
- Never raises. Docstring: the widest dependency level, the first on a tie, `()` without stories.

#### 3.7 The guard `no-duplicates`

`story_levels` answers keys from a `Proposal` and raises nothing; `topological_levels` takes `StoryPlan` objects and
raises on a cycle (PP lines 322-324). If `no-duplicates` or `no-twins` still reports `story_levels` (or any new
function) as a copy of one in another module: **STOP AND ESCALATE**. Its `fix:` would move a function of `runs`, which
this card may not touch. Never rename, pad or move code to pass a guard.

### 4. Tests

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

#### 4.1 `tests/modules/planning/application/logic/test_critical_path.py`

| Test | Given | Then (proves) |
|---|---|---|
| `test_the_critical_path_is_the_chain_with_the_most_subtasks` | the diamond | `("a1", "a2", "a3", "c1", "c2", "d1")`, and the `PlanMetrics` assertion above (3.4 heaviest chain, 3.2) |
| `test_one_story_is_its_own_path` | `milestone()`, story `s`, subtasks `s1`, `s2` (blocked by `s1`) | `("s1", "s2")` (3.4, n = 1) |
| `test_a_tie_keeps_the_first_chain_in_file_order` | stories in file order `y`, `x`, `z` (blocked by `x` and `y`), then one subtask each (`y1`, `x1`, `z1`) | `("y1", "z1")`: `y,z` and `x,z` both weigh 2; of `z`'s equally heavy blockers, `y` comes first in file order (not first in `blocked_by` order, not first by name) (3.4 tie) |
| `test_subtasks_come_in_chain_order_whatever_the_file_order` | story `c` (blocked by `a`) written **before** story `a`; under `a`, subtask `a2` (blocked by `a1`) written before `a1`; under `c`, `c1` | `("a1", "a2", "c1")`: stories in chain order, subtasks in `blocked_by` order, not file order (3.4) |

#### 4.2 `tests/modules/planning/application/logic/test_story_lanes.py`

| Test | Given | Then (proves) |
|---|---|---|
| `test_levels_place_a_story_after_all_its_blockers` | the diamond | `story_levels` gives `(("a", "b"), ("c",), ("d",))` (3.5) |
| `test_the_lanes_are_the_widest_level` | the diamond | `lanes` gives `("a", "b")`, and the `PlanMetrics` assertion above (3.6, 3.2) |
| `test_unrelated_stories_are_one_level` | `milestone()`, stories `a`, `b`, `c` with no `blocked_by`, one subtask each | `story_levels` gives `(("a", "b", "c"),)` and `lanes` gives `("a", "b", "c")` (3.5, 3.6) |

Before Step 3 (implement), both files fail on the import of the missing modules (and `PlanMetrics`). After it, the
seven tests pass with the command of section 0.

### 5. Review focus for the planner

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

### 6. Size

About 180 lines (PP line 309): roughly 50-60 lines of code (two logic files and the dataclass) and 110-130 lines of
tests. If the count clearly passes 300 lines, or a step nears 30 minutes, **stop and escalate**; the split point is
between the two logic files (critical path with `PlanMetrics`; story levels and lanes), each green on its own. Do not
take in work of another card.

### 7. Guards and order of work

- Order: write `test_critical_path.py` and `test_story_lanes.py`, run them and see them fail on the import, add
  `PlanMetrics` to `published.py`, write `critical_path.py` and `story_lanes.py`, run the two test files,
  `uv run ruff check`, `uv run xarch check --strict`. One commit for the card, line:
  `planning: the critical path and the lanes of a proposal, in cards` (with the `Plan-Hash` trailer the workflow
  asks for on card branches).
- `dead-code` (strict): each new file is reached by its unit test; `PlanMetrics` by both. No port, no service, no wiring
  in `bootstrap/`.
- `no-duplicates` / `no-twins`: section 3.7.
- `no-comments`: no `#` comments in the new files. Docstrings state the contracts of section 3 only.

### 8. Out of scope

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

# A6 planning: the metrics, in cards Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add the frozen value `PlanMetrics` and three pure functions over a `Proposal`: `critical_path` (the heaviest
chain of stories, as subtask keys) and `story_levels` / `lanes` (the dependency levels of the stories and the widest
one), all counted in cards.

**Architecture:** Two new files in `unlit/modules/planning/application/logic/` (`critical_path.py`, `story_lanes.py`)
and one dataclass added to `unlit/modules/planning/domain/published.py`. `critical_path` walks the stories in the order
`in_order` (from `reach.py`) gives, keeping for each story the heaviest chain that ends at it; `story_levels` peels off
the stories whose story blockers are all placed, and puts whatever is left on a cycle into one last level. No port, no
service, no wiring: `judge_proposal` (Task 7, another card) will call them. Two unit-tier test files build proposals in
memory with `tests/modules/planning/builders.py`.

**Tech Stack:** Python 3 standard library only (`dataclasses`), pytest, ruff, xarch.

**Spec:** `docs/superpowers/specs/a6-planning-the-metrics-7289410b.md` (prepended above).

## Global Constraints

- STEP LIMIT: never run the whole suite or whole folders in implement or review; run only the named tests, ruff and xarch; the verify step runs the gate.
- The only test command: `uv run pytest -q tests/modules/planning/application/logic/test_critical_path.py tests/modules/planning/application/logic/test_story_lanes.py`; plus `uv run ruff check` and `uv run xarch check --strict`.
- No Pydantic in `unlit/modules/planning/`.
- No `#` comments in `unlit/` or `tests/` (tool directives `# noqa`, `# type: ignore`, `# pragma:` stay).
- Docstrings state the contract only (what a caller can rely on), not history or implementation.
- No test asserts on the wall clock; no temporary files are needed.
- `domain/published.py` changes only by adding `PlanMetrics` after `Finding`. Do not change `tests/modules/planning/builders.py`, any `__init__.py`, `domain/proposal.py`, `domain/errors.py`, `application/logic/read_proposal.py`, `reach.py`, the rule files and their tests, the modules `runs` (including `runs/application/logic/story_levels.py`), `runstore`, `workflow`, `kernel`, the profile, `tests/architecture/` or the `am` recordings.
- Minutes, slots and `est_lines` are out of scope: the weight of a story is `len(proposal.children(story.key))`.
- Ruff line length is 140.
- If `no-duplicates` / `no-twins` reports `story_levels` (or any new function) as a copy of one in another module: STOP AND ESCALATE. Never rename, pad or move code to pass a guard.
- If the change clearly passes 300 lines or a step nears 30 minutes: stop and escalate (split point: critical path with `PlanMetrics`; story levels and lanes).
- One commit for the card, line: `planning: the critical path and the lanes of a proposal, in cards`.

## Review Focus

1. No stories (`proposal(milestone())` and `proposal()`): every function answers `()` (pinned by `test_critical_path.py::test_no_stories_is_an_empty_path` and `test_story_lanes.py::test_no_stories_is_no_level_and_no_lane`).
2. Two levels of equal width: `lanes` keeps the first (pinned by `test_story_lanes.py::test_a_tie_keeps_the_first_widest_level`).
3. A cycle among stories: `story_levels` puts the stuck stories in one last level and returns; `critical_path` returns subtask keys of the proposal (pinned by `test_story_lanes.py::test_stories_in_a_cycle_form_the_last_level` and `test_critical_path.py::test_a_cycle_among_stories_still_returns`).
4. A `blocked_by` entry naming a subtask or no card: ignored when levelling stories (pinned by `test_story_lanes.py::test_a_blocker_that_is_not_a_story_is_ignored`).
5. A story with no subtask on the heaviest chain: it adds no key but the chain goes on through it (pinned by `test_critical_path.py::test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain`).

---

### Task 1: the critical path and the lanes of a proposal

**Files:**
- Modify: `unlit/modules/planning/domain/published.py` (append `PlanMetrics` after `Finding`, end of file)
- Create: `unlit/modules/planning/application/logic/critical_path.py`
- Create: `unlit/modules/planning/application/logic/story_lanes.py`
- Test (create): `tests/modules/planning/application/logic/test_critical_path.py`
- Test (create): `tests/modules/planning/application/logic/test_story_lanes.py`

**Interfaces:**
- Consumes (exist already, do not change):
  - `unlit.modules.planning.domain.proposal.Proposal` — frozen dataclass; `cards: tuple[CardDraft, ...]`; property `stories -> tuple[CardDraft, ...]` (cards whose level is `"story"`, in file order); method `children(key: str) -> tuple[CardDraft, ...]` (cards whose parent is `key`, in file order). None of them raises.
  - `unlit.modules.planning.domain.proposal.CardDraft` — fields `index: int` (place in `cards`), `key: str`, `parent: str | None`, `blocked_by: tuple[str, ...]`.
  - `unlit.modules.planning.application.logic.reach.in_order(proposal: Proposal, cards: Sequence[CardDraft]) -> tuple[CardDraft, ...]` — the same card objects, each once, every card after each card of `cards` it reaches over `blocked_by`, lower `index` first otherwise; cards on a cycle come last by `index`. Never raises.
  - Test builders in `tests/modules/planning/builders.py`: `milestone(key="m")`, `story(key, blocked_by=(), parent="m")`, `subtask(key, parent, blocked_by=(), **changes)`, `proposal(*cards)` (sets each card's `index` to its position).
- Produces (Task 7 `judge_proposal` and Task 8 `unlit plan check`, other cards, import them by these names):
  - `unlit.modules.planning.domain.published.PlanMetrics(critical_path: tuple[str, ...], lanes: tuple[str, ...])` — frozen dataclass.
  - `unlit.modules.planning.application.logic.critical_path.critical_path(proposal: Proposal) -> tuple[str, ...]`
  - `unlit.modules.planning.application.logic.story_lanes.story_levels(proposal: Proposal) -> tuple[tuple[str, ...], ...]`
  - `unlit.modules.planning.application.logic.story_lanes.lanes(proposal: Proposal) -> tuple[str, ...]`

- [ ] **Step 1: Confirm where the new files live**

Run:
```
uv run xarch where unlit/modules/planning/application/logic/critical_path.py
uv run xarch where unlit/modules/planning/application/logic/story_lanes.py
```
Expected for each: `part: application/logic/ in module 'planning'`, `libraries: none`, and `tested by: unit tier:
tests/modules/planning/application/logic/test_critical_path.py` (resp. `test_story_lanes.py`). If the answer differs,
stop and escalate.

- [ ] **Step 2: Write the failing test file for the critical path**

Create `tests/modules/planning/application/logic/test_critical_path.py` with exactly this content. The first four
tests are the ones the spec names (4.1); the last three pin Review Focus items 1, 3 and 5. Test bodies hold no
`if`/`for`/`while`/`match`/`try`; each asserts the whole answer with `==` on the full tuple, except the cycle test,
whose answer the contract leaves open.

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.story_lanes import lanes
from unlit.modules.planning.domain.published import PlanMetrics

_DIAMOND = proposal(
    milestone(), story("a"), story("b"), story("c", blocked_by=("a", "b")), story("d", blocked_by=("c",)),
    subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)), subtask("a3", "a", blocked_by=("a2",)), subtask("b1", "b"),
    subtask("c1", "c"), subtask("c2", "c", blocked_by=("c1",)), subtask("d1", "d"),
)


def test_the_critical_path_is_the_chain_with_the_most_subtasks():
    given = _DIAMOND

    assert critical_path(given) == ("a1", "a2", "a3", "c1", "c2", "d1")
    assert PlanMetrics(critical_path=critical_path(given), lanes=lanes(given)) == PlanMetrics(
        critical_path=("a1", "a2", "a3", "c1", "c2", "d1"), lanes=("a", "b"))


def test_one_story_is_its_own_path():
    given = proposal(milestone(), story("s"), subtask("s1", "s"), subtask("s2", "s", blocked_by=("s1",)))

    assert critical_path(given) == ("s1", "s2")


def test_a_tie_keeps_the_first_chain_in_file_order():
    given = proposal(milestone(), story("y"), story("x"), story("z", blocked_by=("x", "y")),
                     subtask("y1", "y"), subtask("x1", "x"), subtask("z1", "z"))

    assert critical_path(given) == ("y1", "z1")


def test_subtasks_come_in_chain_order_whatever_the_file_order():
    given = proposal(milestone(), story("c", blocked_by=("a",)), story("a"), subtask("a2", "a", blocked_by=("a1",)),
                     subtask("a1", "a"), subtask("c1", "c"))

    assert critical_path(given) == ("a1", "a2", "c1")


def test_no_stories_is_an_empty_path():
    assert critical_path(proposal(milestone())) == ()
    assert critical_path(proposal()) == ()


def test_a_cycle_among_stories_still_returns():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)), story("c"),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    path = critical_path(given)

    assert isinstance(path, tuple)
    assert set(path) <= {"a1", "b1", "c1"}


def test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain():
    given = proposal(milestone(), story("a"), story("e", blocked_by=("a",)), story("f", blocked_by=("e",)),
                     subtask("a1", "a"), subtask("f1", "f"))

    assert critical_path(given) == ("a1", "f1")
```

Why each expected value holds:
- Diamond: chain `a,c,d` weighs 3 + 2 + 1 = 6, chain `b,c,d` weighs 1 + 2 + 1 = 4; within `a` the subtasks follow
  `a1 <- a2 <- a3`.
- Tie: `y,z` and `x,z` both weigh 2. Of `z`'s blockers, written `("x", "y")`, `y` comes first in the file (`cards[1]`
  vs `cards[2]`), so `y` wins: file order, not `blocked_by` order, not name order.
- Chain order: story `c` is written before `a` but is blocked by it, and `a2` is written before `a1` but is blocked by
  it; the answer follows `blocked_by`, not the file.
- Weight 0: `a,e,f` weighs 1 + 0 + 1 = 2 and beats `a` or `f` alone; `e` contributes no key.

- [ ] **Step 3: Write the failing test file for the levels and the lanes**

Create `tests/modules/planning/application/logic/test_story_lanes.py` with exactly this content. The first three tests
are the ones the spec names (4.2); the last four pin Review Focus items 1 to 4.

```python
from tests.modules.planning.builders import milestone, proposal, story, subtask
from unlit.modules.planning.application.logic.critical_path import critical_path
from unlit.modules.planning.application.logic.story_lanes import lanes, story_levels
from unlit.modules.planning.domain.published import PlanMetrics

_DIAMOND = proposal(
    milestone(), story("a"), story("b"), story("c", blocked_by=("a", "b")), story("d", blocked_by=("c",)),
    subtask("a1", "a"), subtask("a2", "a", blocked_by=("a1",)), subtask("a3", "a", blocked_by=("a2",)), subtask("b1", "b"),
    subtask("c1", "c"), subtask("c2", "c", blocked_by=("c1",)), subtask("d1", "d"),
)


def test_levels_place_a_story_after_all_its_blockers():
    assert story_levels(_DIAMOND) == (("a", "b"), ("c",), ("d",))


def test_the_lanes_are_the_widest_level():
    given = _DIAMOND

    assert lanes(given) == ("a", "b")
    assert PlanMetrics(critical_path=critical_path(given), lanes=lanes(given)) == PlanMetrics(
        critical_path=("a1", "a2", "a3", "c1", "c2", "d1"), lanes=("a", "b"))


def test_unrelated_stories_are_one_level():
    given = proposal(milestone(), story("a"), story("b"), story("c"), subtask("a1", "a"), subtask("b1", "b"),
                     subtask("c1", "c"))

    assert story_levels(given) == (("a", "b", "c"),)
    assert lanes(given) == ("a", "b", "c")


def test_no_stories_is_no_level_and_no_lane():
    assert story_levels(proposal(milestone())) == ()
    assert lanes(proposal(milestone())) == ()
    assert story_levels(proposal()) == ()
    assert lanes(proposal()) == ()


def test_a_tie_keeps_the_first_widest_level():
    given = proposal(milestone(), story("a"), story("b"), story("c", blocked_by=("a",)), story("d", blocked_by=("a",)),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"), subtask("d1", "d"))

    assert story_levels(given) == (("a", "b"), ("c", "d"))
    assert lanes(given) == ("a", "b")


def test_stories_in_a_cycle_form_the_last_level():
    given = proposal(milestone(), story("a", blocked_by=("b",)), story("b", blocked_by=("a",)), story("c"),
                     subtask("a1", "a"), subtask("b1", "b"), subtask("c1", "c"))

    assert story_levels(given) == (("c",), ("a", "b"))
    assert lanes(given) == ("a", "b")


def test_a_blocker_that_is_not_a_story_is_ignored():
    given = proposal(milestone(), story("a"), story("b", blocked_by=("a1", "nope")), subtask("a1", "a"),
                     subtask("b1", "b"))

    assert story_levels(given) == (("a", "b"),)
```

- [ ] **Step 4: Run both test files to verify they fail**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_critical_path.py tests/modules/planning/application/logic/test_story_lanes.py`
Expected: `2 errors` during collection, each `ModuleNotFoundError: No module named
'unlit.modules.planning.application.logic.critical_path'` (the first missing import of both files).

- [ ] **Step 5: Add `PlanMetrics` to `domain/published.py`**

Append to the end of `unlit/modules/planning/domain/published.py`, after the class `Finding` (two blank lines before
it, as between the existing classes). Change nothing else in the file.

```python


@dataclass(frozen=True)
class PlanMetrics:
    """The metrics of a proposal, counted in cards: `critical_path` is the subtask keys of the heaviest chain of
    stories, first to last; `lanes` is the story keys of the widest dependency level."""

    critical_path: tuple[str, ...]
    lanes: tuple[str, ...]
```

- [ ] **Step 6: Write `critical_path.py`**

Create `unlit/modules/planning/application/logic/critical_path.py` with exactly this content:

```python
from unlit.modules.planning.application.logic.reach import in_order
from unlit.modules.planning.domain.proposal import Proposal

_Chain = tuple[int, tuple[str, ...]]


def critical_path(proposal: Proposal) -> tuple[str, ...]:
    """The heaviest chain of stories over `blocked_by`, each story weighing its number of subtasks, as the subtask keys
    from the first story to the last, each story's subtasks in `blocked_by` order.

    Only `blocked_by` entries that name a story link stories; a story without subtasks weighs nothing and adds no key.
    On a tie the chain whose last story comes first in the file wins, and walking back each story keeps its heaviest
    story blocker that comes first in the file. `()` when the proposal has no story. It never raises and always ends.
    """
    stories = proposal.stories
    place: dict[str, int] = {}
    for story in stories:
        place.setdefault(story.key, story.index)
    best: dict[str, _Chain] = {}
    for story in in_order(proposal, stories):
        blockers = sorted((key for key in set(story.blocked_by) if key in best), key=place.__getitem__)
        weight, chain = max((best[key] for key in blockers), key=_weight, default=(0, ()))
        best[story.key] = (weight + len(proposal.children(story.key)), (*chain, story.key))
    _, heaviest = max((best[story.key] for story in stories), key=_weight, default=(0, ()))
    return tuple(card.key for key in heaviest for card in in_order(proposal, proposal.children(key)))


def _weight(chain: _Chain) -> int:
    return chain[0]
```

How it meets the contract (for the implementer and reviewer, not for the docstring):
- `in_order(proposal, stories)` visits every story after each story it is blocked by, so a story's blockers already
  have their best chain in `best` when it is visited. Stories on a cycle come last; a blocker not yet in `best` is
  skipped, so the loop visits each story once and ends.
- `key in best` keeps only story keys: an entry naming a subtask, the milestone or no card is never in `best`.
- `max` returns the first of equally heavy items. Blockers are sorted by their place in the file, so a tie goes to the
  blocker first in the file; the final `max` scans stories in file order, so a tie goes to the chain whose last story
  comes first. `default=(0, ())` gives `()` when there is no story.
- The answer lists `in_order(proposal, proposal.children(key))` for each story of the chain, so subtasks come in their
  `blocked_by` order.

- [ ] **Step 7: Write `story_lanes.py`**

Create `unlit/modules/planning/application/logic/story_lanes.py` with exactly this content:

```python
from unlit.modules.planning.domain.proposal import Proposal


def story_levels(proposal: Proposal) -> tuple[tuple[str, ...], ...]:
    """The story keys in dependency levels: the first level holds every story with no story blocker, and each next
    level every story not yet placed whose story blockers are all in earlier levels.

    A `blocked_by` entry that names a subtask, the milestone or no card is ignored. Each level lists its keys in file
    order and no level is empty; `()` when the proposal has no story. Stories on a cycle, which never become ready, form
    one last level in file order. It never raises.
    """
    rest = proposal.stories
    keys = {story.key for story in rest}
    placed: set[str] = set()
    levels: list[tuple[str, ...]] = []
    while rest:
        ready = tuple(story for story in rest if keys.intersection(story.blocked_by) <= placed) or rest
        levels.append(tuple(story.key for story in ready))
        placed.update(story.key for story in ready)
        rest = tuple(story for story in rest if story not in ready)
    return tuple(levels)


def lanes(proposal: Proposal) -> tuple[str, ...]:
    """The story keys of the widest level of `story_levels`, the first of the widest on a tie; `()` when the proposal
    has no story. It never raises."""
    return max(story_levels(proposal), key=len, default=())
```

How it meets the contract:
- `keys.intersection(story.blocked_by)` is the set of the story's story blockers, so other entries are ignored.
- `or rest`: when no story is ready (a cycle), every story left forms one last level, `rest` becomes empty and the loop
  ends. Each pass otherwise removes at least one story, so the loop always ends.
- `max(..., key=len, default=())` keeps the first of the longest levels and gives `()` without stories.

- [ ] **Step 8: Run both test files to verify they pass**

Run: `uv run pytest -q tests/modules/planning/application/logic/test_critical_path.py tests/modules/planning/application/logic/test_story_lanes.py`
Expected: `14 passed`.

- [ ] **Step 9: Run ruff**

Run: `uv run ruff check`
Expected: `All checks passed!` The test files' import order (`tests.` before `unlit.`, one block) matches
`test_overlap_rule.py`; ruff accepts it once `critical_path.py` and `story_lanes.py` exist (before Steps 6-7 it reads
the two missing modules as third-party and reports `I001`). If `I001` still shows, run
`uv run ruff check --fix tests/modules/planning/application/logic/test_critical_path.py tests/modules/planning/application/logic/test_story_lanes.py`
and re-run `uv run ruff check`.

- [ ] **Step 10: Run xarch**

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.
- If `dead-code` asks for a test of `PlanMetrics` in `tests/modules/planning/domain/`, create
  `tests/modules/planning/domain/test_published.py` with exactly:

  ```python
  import dataclasses

  import pytest

  from unlit.modules.planning.domain.published import PlanMetrics


  def test_plan_metrics_are_frozen():
      metrics = PlanMetrics(critical_path=("a1",), lanes=("a",))

      with pytest.raises(dataclasses.FrozenInstanceError):
          metrics.lanes = ()  # type: ignore[misc]
  ```

  then run `uv run pytest -q tests/modules/planning/domain/test_published.py` (expected `1 passed`) and re-run Steps 9
  and 10. If `tests/modules/planning/domain/test_published.py` already exists, add only the test function to it.
- If `no-duplicates` / `no-twins` reports `story_levels`, `critical_path`, `lanes` or `_weight` as a copy of a function
  in another module: STOP AND ESCALATE. Do not rename, pad, reshape or move code to pass the guard.

- [ ] **Step 11: Commit**

```bash
git add unlit/modules/planning/domain/published.py \
  unlit/modules/planning/application/logic/critical_path.py \
  unlit/modules/planning/application/logic/story_lanes.py \
  tests/modules/planning/application/logic/test_critical_path.py \
  tests/modules/planning/application/logic/test_story_lanes.py
git commit -m "planning: the critical path and the lanes of a proposal, in cards"
```

Add `tests/modules/planning/domain/test_published.py` to the `git add` only if Step 10 created it. The commit message
ends with the attribution trailer and the `Plan-Hash` trailer the run supplies for card branches.

---

## Self-review against the spec

- 0 (step limit): first line of the plan; Global Constraints; Steps 4, 8-10 run only the two named files, ruff and xarch.
- 1 (goal: `PlanMetrics`, `critical_path`, `story_levels`, `lanes`, exact signatures and files): Steps 5-7; Interfaces.
- 2 (inherited constraints: cards not minutes, pure and total, no Pydantic, no comments, contract docstrings, files not
  to change): Global Constraints; Steps 5-7.
- 3.1 (files, `xarch where`, imports: `critical_path.py` imports `Proposal` and `in_order`, `story_lanes.py` only
  `Proposal`, neither imports `PlanMetrics`): Steps 1, 6, 7.
- 3.2 (`PlanMetrics` frozen, two fields in order, no defaults, contract docstring, after `Finding`): Step 5; reached by
  the two diamond tests; optional frozen test in Step 10.
- 3.3 (story blockers ignore non-story entries; weight = number of children): Steps 6 and 7; pinned by
  `test_a_blocker_that_is_not_a_story_is_ignored`, `test_a_story_without_subtasks_adds_no_key_but_keeps_the_chain`.
- 3.4 heaviest chain: `test_the_critical_path_is_the_chain_with_the_most_subtasks`; n = 1: `test_one_story_is_its_own_path`;
  tie by file order: `test_a_tie_keeps_the_first_chain_in_file_order`; `blocked_by` order within and between stories:
  `test_subtasks_come_in_chain_order_whatever_the_file_order`; weight-0 story: review-focus test 5; `()`:
  `test_no_stories_is_an_empty_path`; total on a cycle: `test_a_cycle_among_stories_still_returns`.
- 3.5 levels: `test_levels_place_a_story_after_all_its_blockers`, `test_unrelated_stories_are_one_level`; `()`:
  `test_no_stories_is_no_level_and_no_lane`; cycle as one last level: `test_stories_in_a_cycle_form_the_last_level`;
  ignored blockers: `test_a_blocker_that_is_not_a_story_is_ignored`.
- 3.6 lanes widest, first on a tie, `()`: `test_the_lanes_are_the_widest_level`, `test_a_tie_keeps_the_first_widest_level`,
  `test_no_stories_is_no_level_and_no_lane`.
- 3.7 (`no-duplicates` / `no-twins`: stop and escalate): Global Constraints; Step 10. `story_levels` is written over
  keys and a `Proposal` and never raises, unlike `topological_levels`.
- 4 (unit tier, builders, plain `test_` functions, no control flow in test bodies, whole-tuple `==`, the diamond as a
  module-level constant in each file, `PlanMetrics` assertion in each diamond test, 7 named tests): Steps 2 and 3.
- 5 (review focus): five extra tests with the names the spec gives, in Steps 2 and 3; listed in Review Focus.
- 6 (size): about 45 lines of code and about 130 lines of tests, about 175 in all.
- 7 (order of work, guards, one commit and its line): Steps 1-11.
- 8 (out of scope): Global Constraints list the files not to change; no port, service, wiring, printing or docs.
- Every expected value in Steps 2-3 was checked by running the Step 6-7 code against the same proposals while writing
  this plan.
<!-- task-pipeline: validated -->
