# 03.5.4.5 runs: the board preflight Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring over stage 1 of a board run: four pure `logic/` rules (`board_prefixes`, `milestone_bases`,
`board_claims`, `milestone_status`), three domain values (`BoardStatus`, `MilestoneBlockersError`, `BoardPreflight`) and
the service `BoardPreflightService.preflight`, which reads the board once and makes every refusal of a board run before
anything is started or written; then replace this card's 66 `left | card 03.5.4.5` rows of
`docs/project/engine-test-map/test_orchestrate.md`.

**Architecture:** Values go in `unlit/modules/runs/domain/` (`models.py`, `errors.py`, `preflight.py`). Each rule is one
file of `unlit/modules/runs/application/logic/`, pure, tested in the unit tier with `CardNode`s built directly. `logic/`
may take no callback (the `no-callbacks` guard), so the two rules whose `am` form calls one come in two steps with the
caller asking in between, the shape `story_blockers.py` already has: `prefix_cards` then `board_prefixes`, and
`bases_lookups` then `milestone_bases`. The service in `unlit/modules/runs/application/services/board_preflight_service.py` sequences three existing ports
(`RunsBoard.roots`, `WorkflowSteps.ref_exists`, `RunRecords.live_claim`) and the clock; it adds no port and writes
nothing, and is tested in the integration tier over `FakeRunsBoard`/`FakeBoardPort`, `FakeWorkflowSteps`,
`FakeRunRecords` and `FakeClock`.

**Tech Stack:** Python 3.13, pydantic (`CardNode`), dataclasses, pytest, ruff, `xarch` (architecture checks), `uv`.

**Spec:** `docs/superpowers/specs/03-5-4-5-runs-the-board-321468e4.md`, reproduced verbatim in "The spec" below, before
Task 1. Executors read both.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore[...]`) stay.
- Docstrings state the contract only: no `am`, `brd`, `AM_`, `am-key:`, no history, no card ids, no comparison with `am`.
- `runs` imports nothing from `runstore`, `workflow`, `board` or `harness` inside `unlit/`; `unlit.kernel.logic.canceled`
  (`CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES`) may be imported by `logic/` and `domain/`.
- `logic/` imports only its own `logic/`, `domain/`, `kernel/`, `kernel/logic/`; no clock, no I/O.
- The service may not call `Path.resolve`, `.expanduser()`, `os.getcwd`, `Path.cwd`, `.absolute()`; it takes an absolute
  `root` and refuses a relative one with `ValueError(f"preflight needs an absolute root, got {root!r}")`.
- No port and no port method is added; no fake changes.
- Stage 1 starts nothing and writes nothing: no write through any port, no `refresh_repository`, the clock unread except
  `ClaimedError`'s one read.
- Refusal texts, verbatim:
  - `f"max_concurrent must be at least 1, got {max_concurrent}"`
  - `"a board run needs a base branch"`
  - `f"preflight needs an absolute root, got {root!r}"`
  - `f"milestone {card.id} has no branch prefix (got {prefix!r})"`
  - `f"milestones {first_id} and {card.id} share the branch prefix {prefix!r}"`
  - `f"milestone {milestone_id}'s blocker {blocker_id} has no branch prefix (got {prefix!r})"`
  - `f"milestone {card.id} is blocked by {n} milestones that are not landed ({listed}); a milestone stacks on at most one: chain them (A <- B <- C)"`,
    followed when any candidate is unlanded by `f", or mark {unlanded} merged if that work has already landed"`.
- `BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]`.
- `MilestoneBlockersError(ValueError)`, no custom `__init__`, the class name kept.
- `BoardPreflight` field order: `root`, `base_branch`, `max_concurrent`, `levels`, `milestones`, `prefixes`, `bases`,
  `levels_payload`.
- Tests: unit tests import no fakes and touch nothing; integration tests use fakes only from `tests/fakes/` and test
  helpers only from `tests/modules/runs/` (`builders.py`); no private names (`_blocker_branch` is reached only through
  `milestone_bases`); nothing skipped or xfailed; no wall clock (`FakeClock`, `clock.reads`).
- The prefix function of the tests is `f"p{short_id(card.id)}"` (`unlit.kernel.logic.short_id.short_id`), so milestone
  `a_plan_id(1)` has the prefix `p00000001`.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited; `docs/project/engine-deviations.md`
  and `docs/project/engine-test-map/README.md` are not touched.
- Never loosen the profile, a guard, a gate or an existing test. If `xarch check --strict` refuses a `logic/` rule that
  only tests use (`milestone_status`), stop and say so; do not work around it.
- `logic/` takes no callback (`guards.no-callbacks` of `xarch check`): no `logic/` function calls a parameter. The
  service derives the prefixes and looks up the branches; the rules take the answers.
- Every `pytest.raises(ValueError)` carries `match=` (ruff `PT011`).
- Never use `pkill -f`, `pkill` by name, `killall` or `kill` with a pattern; stop a stuck test with `timeout`.

## Where this plan departs from the spec

The spec's §4.4 gives `board_prefixes` a `branch_prefix_of` callable and `milestone_bases` a `branch_exists` callable.
`uv run xarch check --strict` refuses both (`guards.no-callbacks`: "logic/ of modules/runs takes no callback"; fix: "have
the caller call ... first and pass ... the answer as a value"); a dry run of the spec's signatures showed it. Following
that `fix:` line, as `AGENTS.md` asks:

- `prefix_cards(milestones, roots=()) -> list[CardNode]` lists the cards whose prefix is derived (the given milestones,
  then their direct blocker roots, each once); `board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]`
  checks the `(card id, prefix)` pairs with the spec's two refusal texts. Both are in `logic/board_prefixes.py`.
- `bases_lookups(milestones, prefixes) -> list[str]` lists the integrate branches to look up (each unlanded, not open
  direct blocker's, each once) and raises the spec's no-prefix `ValueError`; `milestone_bases(milestones, prefixes,
  local_branches, base_branch)` decides the bases from the local ones. Both are in `logic/milestone_bases.py`.
- The service composes them exactly as `StoryCensusService` composes `blocker_tips` and `restricted_stories`.

Every answer and every refusal text stays the spec's. Two orders change, and only when a call fails: every prefix is
derived before any is checked, and every needed branch is looked up, each once, before any milestone's blockers are
judged. The test map records this as Finding 27 (`None, by design`); `docs/project/engine-deviations.md` stays untouched,
since it lists fixes of `am` defects. The spec's other sections hold as written; where §6 names a test by the
callback form, the plan's test proves the same through the two steps.

## Review Focus

1. A milestone whose `blocked_by` names a story card id (not a root): `board_prefixes`, `board_levels` and
   `milestone_bases` ignore it, so it stacks on the base with no lookup. Pinned by
   `BF::test_a_blocker_that_is_a_story_card_is_ignored` (Task 6).
2. A done blocker whose prefix derivation raises: it is a direct blocker, so the derivation is asked and its exception
   propagates unchanged, before any lookup or claim. Pinned by
   `BF::test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim` (Task 6).
3. A negative `max_concurrent`, not only zero, is refused with the same text; and the refusals among the arguments come
   in their order (`max_concurrent`, then the base branch, then the root). Pinned by the rows `a negative
   max_concurrent`, `max_concurrent before the base branch` and `the base branch before the root` of
   `BF::test_bad_arguments_are_refused_before_the_board_is_read` (Task 6).
4. A payload with only the legacy cancel key `True` and `done` absent reads `canceled`, never `cancelled`. Pinned by
   `MS::test_the_legacy_spelling_is_never_returned` and the `the legacy key` row of
   `MS::test_either_cancel_key_reads_as_canceled` (Task 5).
5. The only open milestone is blocked by a landed milestone whose integrate branch is still there (stale): it stacks on
   the base with no lookup. Pinned by `MB::test_a_landed_blocker_is_ignored_without_a_lookup` (Task 3, its branch in
   the local set given) and `BF::test_a_landed_blocker_is_never_looked_up` (Task 6, the ref scripted
   present).

## Notes checked while planning

- `FakeBoardPort.roots` lists roots by `created_at`, which `add_card` stamps one microsecond apart in insertion order:
  seeding C, then B, then A lists them C, B, A. `add_card` does not check that a `blocked_by` id exists, so C may name B
  before B is seeded.
- A root seeded `todo` whose blocker is not released (`done`, `merged`, `canceled`, `archived`, or every child released)
  reads `blocked`; `milestone_is_open` counts `blocked` as open when an in-play card under it is unfinished.
- `FakeWorkflowSteps.ref_exists` journals `("ref_exists", repo, ref)` before it answers, and an unscripted ref raises
  `LookupError`; so a lookup the test did not allow fails the test.
- `FakeRunRecords.live_claim` journals nothing; it answers the first key, in the order asked, that a holder of `claims`
  holds. "Not reached" is shown by a holder on every card and the earlier refusal still raised.
- `FakeRunsBoard.down = True` raises `BoardError("the board is down")` before the board is reached.
- `milestone_claims(id, stories, prefix)` is `[card:<id>, card:<each remaining subtask>, branch:<prefix>-integrate]`;
  a milestone always claims its own card first.
- `tests/architecture/test_map_rows_name_real_tests.py` resolves `XX::test_name` by the abbreviation table (`` `XX` is
  `tests/...py` ``) and checks the function exists; `tests/architecture/test_findings_name_their_closing.py` wants each
  Findings entry to end with `Closed by card \`<8 hex>\`.` (or a deviations link, or `None, by design`).
- `ruff.toml`: line length 140; `PT` style wants `parametrize("a, b", [...])` with tuple rows; tests are not asked for
  return annotations, `unlit/` public functions are (`ANN201`).
- `uv run xarch where` was run for `logic/milestone_status.py` (unit tier, `tests/modules/runs/application/logic/`) and
  `tests/modules/runs/application/services/test_board_preflight_service.py` (integration tier, fakes allowed).

## File map

| File | Change | Task |
|---|---|---|
| `unlit/modules/runs/domain/errors.py` | add `MilestoneBlockersError` after `DependencyCycleError` | 1 |
| `unlit/modules/runs/domain/preflight.py` | add `BoardPreflight` after `CardPreflight` | 1 |
| `tests/modules/runs/domain/test_errors.py` | add one test | 1 |
| `tests/modules/runs/domain/test_preflight.py` | add one test | 1 |
| `tests/modules/runs/builders.py` | add `a_board_milestone`, `a_board_prefix` | 2 |
| `unlit/modules/runs/application/logic/board_prefixes.py` | new | 2 |
| `tests/modules/runs/application/logic/test_board_prefixes.py` | new | 2 |
| `unlit/modules/runs/application/logic/milestone_bases.py` | new | 3 |
| `tests/modules/runs/application/logic/test_milestone_bases.py` | new | 3 |
| `unlit/modules/runs/application/logic/board_claims.py` | new | 4 |
| `tests/modules/runs/application/logic/test_board_claims.py` | new | 4 |
| `unlit/modules/runs/domain/models.py` | add `BoardStatus` after `Launcher` | 5 |
| `unlit/modules/runs/application/logic/milestone_status.py` | new | 5 |
| `tests/modules/runs/application/logic/test_milestone_status.py` | new | 5 |
| `unlit/modules/runs/application/services/board_preflight_service.py` | new | 6 |
| `tests/modules/runs/application/services/test_board_preflight_service.py` | new | 6 |
| `docs/project/engine-test-map/test_orchestrate.md` | abbreviations, Findings 6 and 23-27, names, 66 rows, Added | 7 |

## The spec (verbatim, headings shifted two levels)

### 03.5.4.5 runs: the board preflight

Card `321468e4`, story S4 ("Planning and preflight") of milestone 5, after card `8d0b27ae` (the story and card
preflight, done). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as
**M5**), and the phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections
5, 6 and 7. The sibling specs `docs/superpowers/specs/03-5-4-3-runs-the-977475a8.md` (**S43**) and
`docs/superpowers/specs/03-5-4-4-runs-the-story-8d0b27ae.md` (**S44**) built the ports, fakes and preflight shape this
card stands on. Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py`
l. 2710-2984 (`BoardStatus`, `board_prefixes`, `MilestoneBlockersError`, `_blocker_branch`, `milestone_bases`,
`board_claims`, `milestone_status`, `_local_branch_exists`, `BoardPreflight`, `preflight_board`); tests
`tests/test_orchestrate.py` (read only, never imported). `orch:N` is a line of that `orchestrate.py`, `t:N` the line of a
`def test_` in `test_orchestrate.py`.

#### 1. Goal

Bring over stage 1 of a board run: the pure rules that key every milestone to its branch prefix, choose the branch each
open milestone stacks on, union the board's claim keys and read a milestone run's payload as a board status; the
`BoardPreflight` value; and the service that reads the board once and makes every refusal of a board run before anything
is started or written. Replace this card's `left` rows of `docs/project/engine-test-map/test_orchestrate.md`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `BoardStatus` (`orch:2710`) | how one milestone of a board run ended | `runs/domain/models.py`: `BoardStatus` |
| `board_prefixes` (`orch:2715`) | each milestone's prefix, then its direct blocker roots' | `logic/board_prefixes.py`: `board_prefixes` |
| `MilestoneBlockersError` (`orch:2766`) | a milestone that would stack on two branches | `runs/domain/errors.py`: `MilestoneBlockersError` |
| `_blocker_branch` (`orch:2776`) | a needed blocker's `<prefix>-integrate` | private helper of `logic/milestone_bases.py` (not exported, not tested by name) |
| `milestone_bases` (`orch:2792`) | the branch each open milestone stacks on | `logic/milestone_bases.py`: `milestone_bases` |
| `board_claims` (`orch:2848`) | every open milestone's claim keys, deduplicated | `logic/board_claims.py`: `board_claims` |
| `milestone_status` (`orch:2864`) | a milestone run's payload read as a board status | `logic/milestone_status.py`: `milestone_status` |
| `_local_branch_exists` (`orch:2884`) | is `<branch>` a local branch of `root` | **not a function**: the existing `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")` (§4.6, Finding B1) |
| `BoardPreflight` (`orch:2918`) | what stage 1 of a board run read and decided | `runs/domain/preflight.py`: `BoardPreflight` |
| `preflight_board` (`orch:2941`) | stage 1 of a board run | `services/board_preflight_service.py`: `BoardPreflightService.preflight` |

`logic/` is `unlit/modules/runs/application/logic/`, `services/` is `unlit/modules/runs/application/services/`,
`ports/` is `unlit/modules/runs/application/ports/` throughout.

#### 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 56-60): pure rules go to `domain/` or `application/logic/`, one rule per file
  in `logic/` (the profile's role text: "pure functions over the module's domain objects, one file per rule"); the
  sequence that calls ports is a service (M5 §3 l. 81-84). Services may not call `Path.resolve`, `.expanduser()` or
  `os.getcwd` (`xarch where`), so `am`'s `runs.resolve_repo_dir(repo_dir)` cannot run in the service: it takes an
  absolute `root` and refuses a relative one with `ValueError`, as the milestone and story preflights do
  (`test_orchestrate.md` Findings 18 and 22).
- **Ports named for what `runs` needs** (M5 §3 l. 61-78). This card uses three existing ports and adds none: `RunsBoard`
  (`roots`), `RunRecords` (`live_claim`) and `WorkflowSteps` (`ref_exists`). `runs` reaches git only through `workflow`
  (M5 §10 Call 2, l. 205-206): the branch lookup is `WorkflowSteps.ref_exists`, already used by `StoryCensusService`
  for the same `refs/heads/<branch>` question, so no git port and no new `workflow` use case is needed.
- **A port lands in the card whose own code first uses it** (M5 §3 l. 79-80). No port and no port method is added, so
  the dead-code guard on ports is not at risk. `milestone_status` and `BoardStatus` have no non-test caller until the
  board run (card `87bdacd7`); `logic/controlled_payload.py` and `logic/bases_payload.py` are the precedent that
  `xarch check --strict` accepts a `logic/` rule used only by tests. If the guard refuses it anyway, the executor stops
  and says so (the card's rules); it does not work around it.
- **Other modules only through their `contract/`** (M5 §3 l. 62-63; P3 §6): `runs` imports nothing from `runstore`,
  `workflow`, `board` or `harness` inside `unlit/`. `unlit.kernel.logic.canceled` (`CANCELED`, `LEGACY_CANCELED`,
  `CANCELED_STATUSES`) is the kernel's and may be imported by `logic/` and `domain/`.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; Call 8, l. 218-219), except an obvious defect, fixed and
  recorded in `docs/project/engine-deviations.md` (`CLAUDE.md`). This card finds none to fix (§8).
- **The engine speaks as `unlit`** (P3 §5; M5 §4 l. 95-97). No refusal text of this card holds `am`, `brd`, `AM_` or
  `am-key:`, so every message is carried byte for byte; in particular `MilestoneBlockersError`'s message, which the
  frozen recording `tests/scenario/recordings/board_two_blockers_refused.json` holds. The claim refusal's text is
  `ClaimedError`'s, already `unlit`'s.
- **Stage 1 starts nothing and writes nothing** (`orch:2955-2957`): no write through any port, no git refresh, no store
  opened, no event loop. Its only reads are the board (once), the branch lookups and the claims.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): each in the tier its folder gives it and in that tier's shape;
  unit tests import no fakes and touch nothing; integration tests use only `tests/fakes/`; no private names (the
  `_blocker_branch` helper is reached only through `milestone_bases`); nothing skipped or xfailed; no wall clock
  (`FakeClock`, `clock.reads` counted). `am`'s monkeypatched seams (`board.roots`, `cli.refuse_claimed`,
  `_local_branch_exists`, `_run_milestone_async`) become `FakeRunsBoard` over `FakeBoardPort`, `FakeRunRecords(claims=...)`
  and `FakeWorkflowSteps(refs=...)`.
- **The test map** (M5 §6 l. 129-132): this card replaces every `left | card 03.5.4.5` row of `test_orchestrate.md`;
  every Findings entry it adds ends with a closing the meta-test accepts.
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no history, no card ids); never
  loosen a guard, gate or test; nothing under `tests/scenario/` changes; the `am` pin is read, never edited.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

#### 3. Placement (checked with `uv run xarch where`)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/domain/models.py` (add `BoardStatus`) | `domain/` | through `MS` |
| `unlit/modules/runs/domain/errors.py` (add `MilestoneBlockersError`) | `domain/` | `tests/modules/runs/domain/test_errors.py` (unit) |
| `unlit/modules/runs/domain/preflight.py` (add `BoardPreflight`) | `domain/` | `tests/modules/runs/domain/test_preflight.py` (unit) |
| `unlit/modules/runs/application/logic/board_prefixes.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_board_prefixes.py` (unit) |
| `unlit/modules/runs/application/logic/milestone_bases.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_milestone_bases.py` (unit) |
| `unlit/modules/runs/application/logic/board_claims.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_board_claims.py` (unit) |
| `unlit/modules/runs/application/logic/milestone_status.py` (new) | `application/logic/` | `tests/modules/runs/application/logic/test_milestone_status.py` (unit) |
| `unlit/modules/runs/application/services/board_preflight_service.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_board_preflight_service.py` (integration) |
| `docs/project/engine-test-map/test_orchestrate.md` | docs | the three meta-tests |

`xarch where` was run for `logic/board_prefixes.py`, its test, the service and its test; the executor runs it once more
for each new file before creating it and follows its answer if it differs from this table. Imports allowed: `logic/` its
own `logic/`, `domain/`, `kernel/`, `kernel/logic/`; services those plus `application/services/`, `application/ports/`,
`contract/`; `domain/` its own `domain/`, `kernel/`, `pydantic`. Unit tests may not import fakes; integration tests may.

#### 4. Observable behaviour

##### 4.1 `BoardStatus` (`runs/domain/models.py`, after `Launcher`)

`BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]`, docstring "How one milestone of a board
run ended: its own run's outcome, or `blocked` when a blocker did not finish `done` and it was never dispatched." It
holds `CANCELED` (`"canceled"`) and never `LEGACY_CANCELED` (`"cancelled"`).

##### 4.2 `MilestoneBlockersError` (`runs/domain/errors.py`, after `DependencyCycleError`)

`MilestoneBlockersError(ValueError)`, no custom `__init__`, the message the caller's. Docstring (contract only): "A
milestone would have to stack on two or more blockers at once: its base is one branch, so the blockers must be chained
instead." A `ValueError`, so the command's envelope treats it as a refusal (exit 3), as `DependencyCycleError`. The class
name is kept: the envelope's `type` is the class name.

##### 4.3 `BoardPreflight` (`runs/domain/preflight.py`, after `CardPreflight`)

Frozen dataclass, equal by value. Fields, in this order: `root: Path`, `base_branch: str`, `max_concurrent: int`,
`levels: list[list[CardNode]]`, `milestones: list[CardNode]`, `prefixes: dict[str, str]`, `bases: dict[str, str]`,
`levels_payload: list[dict[str, Any]]` (`CardNode` from `runs/domain/published.py`). Docstring (contract only): what
stage 1 of a board run read and decided, everything the engine reads afterwards so it never reads the board again;
`milestones` is `levels` flattened in level order; `levels_payload` is the run's `levels` value; a board run has no run
id.

##### 4.4 The rules (`logic/`)

**`board_prefixes(milestones: Sequence[CardNode], branch_prefix_of: Callable[[CardNode], str], *, roots:
Sequence[CardNode] = ()) -> dict[str, str]`** (`orch:2715-2763`, behaviour and docstring contract carried):

- Keys each of `milestones`, in input order, then each card of `roots`, in `roots` order, that one of `milestones` lists
  in `blocked_by`, has no key yet, whatever its status. Only direct blockers; a `roots` card nobody given blocks on is
  never passed to `branch_prefix_of`; a `blocked_by` id not in `roots` is ignored; a blocker named twice (by one
  milestone, by two, or listed twice in `roots`) is derived once. With no `roots`, the result is the given milestones'
  alone, and with `roots` holding only open milestones already given it is the same mapping, in the same order, each card
  derived once.
- `branch_prefix_of(card)` returning anything but a non-blank `str` (`""`, `"   "`, `None`) → `ValueError(f"milestone
  {card.id} has no branch prefix (got {prefix!r})")`, for a given milestone and a blocker root alike.
- Two keyed cards sharing a prefix → `ValueError(f"milestones {first_id} and {card.id} share the branch prefix
  {prefix!r}")`, `first_id` the card that took it first; a blocker root sharing a given milestone's prefix included.
- An exception `branch_prefix_of` raises propagates unchanged.

**`milestone_bases(milestones: Sequence[CardNode], prefixes: Mapping[str, str], branch_exists: Callable[[str], bool],
base_branch: str) -> dict[str, str]`** (`orch:2776-2845`):

- Keys exactly the `milestone_is_open` cards of `milestones`, in input order (a card given twice keyed once, from its
  first occurrence); so the keys equal the ids `board_levels(milestones)` dispatches, as a set.
- For each, the distinct ids of `blocked_by` in order (`dict.fromkeys`); an id that is not a card of `milestones` is
  ignored. Each blocker is exactly one of: open (`milestone_is_open`) → a candidate on `<prefix>-integrate`
  (`integration_branch`), `branch_exists` not asked; landed (`is_landed`: `merged`, `canceled`, `archived`, any case) →
  ignored, `branch_exists` not asked, no prefix needed; otherwise (unlanded: `done` in any case, or in play with nothing
  open under it, e.g. `todo` with every child done) → a candidate only when `branch_exists("<prefix>-integrate")` is
  `True`, asked once per (milestone, blocker) pair.
- A needed blocker (open, or unlanded so its branch must be named) with no prefix in `prefixes`, or a prefix that is not a
  non-blank `str` → `ValueError(f"milestone {milestone_id}'s blocker {blocker_id} has no branch prefix (got
  {prefix!r})")`, never `MilestoneBlockersError`.
- No candidate → `base_branch`; one → its branch; two or more → `MilestoneBlockersError` for the first such milestone in
  input order, with exactly the message
  `milestone <id> is blocked by <n> milestones that are not landed (<ids, ", "-joined, in blocked_by order>); a milestone
  stacks on at most one: chain them (A <- B <- C)`, followed, when any candidate is unlanded, by `, or mark <unlanded
  ids, ", "-joined> merged if that work has already landed`. An open blocker is never in the "mark merged" list.
- Classification does not depend on input order (a chain given C, B, A gets the same bases, keyed C, B, A). Neither
  input is mutated. A blocker cycle is not this rule's to refuse.

**`board_claims(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]`** (`orch:2848-2861`): for
each card in order, `milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id])`, concatenated, each
key's first occurrence kept in place (`list(dict.fromkeys(...))`). A card given twice adds nothing the second time.

**`milestone_status(payload: Mapping[str, Any]) -> BoardStatus`** (`orch:2864-2881`): `payload["done"] is True` →
`"done"`; else any of `CANCELED_STATUSES` (`canceled`, `cancelled`) whose value `is True` → `CANCELED` (`"canceled"`,
never the legacy spelling); else `escalated is True` → `"escalated"` (a paused escalation included); else `paused is
True` → `"stopped"`; any other shape (a truthy non-`True` value such as `"yes"` included) → `"escalated"`.

##### 4.5 `BoardPreflightService` (`services/board_preflight_service.py`)

```python
class BoardPreflightService:
    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock) -> None: ...

    def preflight(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight: ...
```

`Clock` is `unlit.kernel.time.Clock`. In this order; an earlier refusal wins, and every refusal leaves nothing behind:
nothing written through any port, no `refresh_repository`, the clock unread (except `ClaimedError`'s one read):

1. `max_concurrent < 1` → `ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")`.
2. `base_branch` `None` or `""` → `ValueError("a board run needs a base branch")`.
3. `root` relative → `ValueError(f"preflight needs an absolute root, got {root!r}")`.
   Steps 1-3 run before the board is read (`board.board.calls == []`).
4. `all_roots = board.roots(repo_dir=root)`, read once (`BoardError` propagates).
5. `levels = board_levels(all_roots)` (`DependencyCycleError` for a cycle among open milestones);
   `milestones = [card for level in levels for card in level]`.
6. `prefixes = board_prefixes(milestones, branch_prefix_of, roots=all_roots)` (`ValueError`).
7. `bases = milestone_bases(all_roots, prefixes, branch_exists, base_branch)` where `branch_exists(branch)` is
   `steps.ref_exists(root, f"refs/heads/{branch}")` (`MilestoneBlockersError`, the no-prefix `ValueError`, or a
   `WorkflowStepError` from the lookup, which is never read as "absent").
8. `levels_payload = [{"level": i, "milestones": [card.id for card in level]} for i, level in enumerate(levels)]`.
9. Only when `milestones` is non-empty: `holder = records.live_claim(board_claims(milestones, prefixes),
   excluding=None)`; a holder → `ClaimedError(holder, clock.now())`. With nothing open, `live_claim` is not asked.
10. Answer `BoardPreflight(root, base_branch, max_concurrent, levels, milestones, prefixes, bases, levels_payload)`.

So, observably: every lookup the steps' journal holds is `("ref_exists", root, "refs/heads/<prefix>-integrate")` of an
unlanded, not-open direct blocker of an open milestone, each once; an open or landed blocker is never looked up; the
claim keys are the open milestones' in level order (not board order); `bases` is keyed in board order.

##### 4.6 The local-branch lookup

There is no `_local_branch_exists`. The service asks `WorkflowSteps.ref_exists` with the fully qualified
`refs/heads/<branch>`, so a tag or a remote-tracking ref with the same short name is not a local branch, and git's exit 1
is `False` while any other git failure is `WorkflowStepError` (the port's contract, `ports/workflow_steps.py:16-21`;
`workflow`'s `CheckRef` adapter, `repository_git_service.py:24-37`, proved by
`tests/modules/workflow/application/test_check_ref.py`). That the real git answers only for local branches is not
provable in `uv run pytest -q` (no tier there runs git): Finding B1.

#### 5. Fakes

None changes. `FakeBoardPort` (seed root milestones with `add_card(title, card_id=..., status=..., blocked_by=...)`, a
story and a subtask under each; a root blocked by an open root reads `blocked`, which `milestone_is_open` counts as open)
behind `FakeRunsBoard` (`down=True` for a board that is down); `FakeRunRecords(claims=[ClaimHolder(...)])`;
`FakeWorkflowSteps(refs={"refs/heads/<b>": bool | Exception})`, whose unscripted ref raises `LookupError`, so a test
scripts exactly the lookups it allows; `FakeClock`. The executor checks the order `FakeBoardPort.roots` lists roots in
(insertion or `created_at`) and seeds so that "board order is not level order" holds.

`FakeRunRecords.live_claim` journals nothing, so "the claim check was not reached" is proved as S44 did: give it a holder
for every key the board could claim and still get the earlier refusal; "it was reached with these keys" by which holder
wins (`live_claim` answers the first held key in the order asked).

#### 6. Tests

Aliases for `test_orchestrate.md` (all free in that map today): `BX` is
`tests/modules/runs/application/logic/test_board_prefixes.py`, `MB` is
`tests/modules/runs/application/logic/test_milestone_bases.py`, `BC` is
`tests/modules/runs/application/logic/test_board_claims.py`, `MS` is
`tests/modules/runs/application/logic/test_milestone_status.py`, `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py` (`DE` is already defined).

Unit tests build `CardNode`s directly (a local helper in each test file, or `a_milestone_root` of
`tests/modules/runs/builders.py`; a milestone with one story and one subtask, `done_children` setting both `done`), take
`branch_exists` as a plain recording function, and never import a fake. The prefix function of `am`'s tests,
`p<short_id>`, is `f"p{short_id(card.id)}"` with `unlit.kernel.logic.short_id.short_id`.

##### 6.1 Unit: why this tier

The four rules and the two domain values are pure: no port, no I/O, no clock. Their behaviour is a table of inputs to
outputs, which the unit tier proves fastest and most exactly.

- `DE`: `MilestoneBlockersError` is a `ValueError` whose `str` is the message given.
- `DP`: a `BoardPreflight` is frozen and equal by value (one test, as for `CardPreflight`).
- `BX` (one per `am` row): maps each milestone to its caller's prefix in order; refuses a blank prefix (parametrized
  `""`, `"   "`, `None`); refuses two milestones on one prefix (`share the branch prefix 'm14'`); keys a done blocker
  root after the given milestones; keys a blocker root of any non-open status (parametrized `done`, `merged`,
  `canceled`, `archived`, `todo` with done children; each asserted not open first); never derives a root nobody blocks
  on (its derivation would raise, and it is absent from the recorded calls); keys only direct blockers (A done <- B done
  <- C open: keys C, B); ignores a blocker id that is not a root; keys a blocker named twice once (one derivation);
  refuses a blank prefix for a blocker root (`milestone <blocker id> has no branch prefix`); refuses a blocker root
  sharing an open milestone's prefix (`milestones <blocked> and <blocker> share the branch prefix 'm14'`); with roots but
  no non-open blocker, the result is the no-`roots` result, same order, each derived once (parametrized independent /
  open blocker).
- `MB` (one per `am` row, plus `t:7153`): unblocked open milestones on the base in input order, no lookup; no open
  milestones is empty; a landed blocker (`merged`, `canceled`, `archived`) ignored with no lookup even when its branch
  exists; one open blocker stacked on with no lookup; a done blocker whose branch exists stacked on, one lookup; a done
  blocker without its branch treated as landed, one lookup; two open blockers refused (a `ValueError`, names the
  milestone and both blockers, `chain`, no `merged`); an open plus a done-with-branch refused (the done one named twice,
  the open once, `merged` present); one open blocker with the others satisfied (done without branch, merged) stacked on
  it, one lookup of the done one; an open chain stacks in order; a chain whose head is done with its branch; a blocker
  that is not a milestone ignored, no lookup; a duplicated blocker counted once; statuses in any case (`MERGED` landed and
  unasked, `Done` asked); non-open milestones get no key, equal to `board_levels`' ids; a needed blocker with no prefix
  (parametrized open, done) is a `ValueError` and not a `MilestoneBlockersError`, naming both ids and `no branch prefix`;
  a blank prefix for a needed blocker (parametrized `""`, `"   "`, `None`) likewise; no prefix needed for a landed
  blocker; a `todo` blocker with nothing open treated like done (parametrized present / absent, one lookup); a repeated
  milestone checks its blocker once; classification independent of input order; the first offending milestone refused,
  its blockers in `blocked_by` order, the second offender not named; the inputs left alone (deep copies compared); the
  exact message of §4.4 asserted byte for byte for both forms (without and with the `mark ... merged` tail) — the form
  `board_two_blockers_refused` recorded; and `t:7153` reshaped: a blocker keeps its prefix once done (a prefix function
  that reads only the title and id gives the same prefix while open and once done) and `milestone_bases` stacks its
  dependent on `<that prefix>-integrate`.
- `BC`: unions each milestone's claims, first occurrence first (`[one, two, one]` gives exactly the six keys of
  `t:7170`); equals `milestone_claims(id, flatten_milestone(card).stories, prefix)` for one milestone.
- `MS`: reads a milestone payload (the six rows of `t:7206`, `"unlit resume r"` as the paused payload's resume text);
  reads either cancel key (the eight rows of `t:7223`); never returns the legacy spelling (`get_args(BoardStatus)` holds
  `CANCELED` and not `LEGACY_CANCELED`; `{"cancelled": True}` reads `CANCELED`).

##### 6.2 Integration: `BF`, and why this tier

The service is a sequence over three ports; what it must prove is the order of its reads and refusals and that it
leaves nothing behind, which only the fakes' journals and counters show. Each test seeds a `FakeBoardPort` behind
`FakeRunsBoard` in a module-level `Rig` dataclass and factory, as `test_story_preflight_service.py` does (nothing
imported from another test file except `board_seeds` and `builders`). `ROOT = Path("/w/repo")`. "Nothing behind" means
`records.journal == []`, `board.board.writes == []`, no `refresh_repository` in `steps.journal`, `clock.reads == 0`
(`1` for `ClaimedError`).

- returns the state the engine runs on (`t:8186`): a done blocker A (branch present), B <- A, C <- B, listed C, B, A:
  `root`, `base_branch`, `max_concurrent == 2`, `milestones` B, C, `levels` `[[B], [C]]`, `prefixes` keyed B, C, A,
  `bases == {B: "pA-integrate", C: "pB-integrate"}`, `levels_payload` of §4.5 step 8, `steps.journal ==
  [("ref_exists", ROOT, "refs/heads/pA-integrate")]`, nothing behind but no clock read;
- bad arguments refused before the board is read (parametrized `max_concurrent=0`, `max_concurrent=-1`,
  `base_branch=None`, `base_branch=""`, a relative root): `ValueError` with the §4.5 text, `board.board.calls == []`,
  nothing behind;
- each board problem refused before the claim check (parametrized; a holder on every possible key given, the earlier
  refusal still raised, nothing behind): a cycle (`DependencyCycleError`); a shared prefix and a blank prefix
  (`""`, `"   "`, `None`) for an open milestone (`ValueError`, `branch prefix`); a blank prefix for a done blocker root
  (`has no branch prefix`); two open blockers (`MilestoneBlockersError`, `chain them`); an open and an unlanded blocker
  with its branch (`MilestoneBlockersError`, `mark <id> merged`);
- the refusal order: a cycle before two blockers; a shared prefix before two blockers (a `ValueError` that is not a
  `MilestoneBlockersError`); two blockers before the claims check;
- the claim check: a live holder on one key → `ClaimedError` with that `key` and the holder's `run_id`, nothing behind
  but one clock read; the keys asked are `board_claims(milestones, prefixes)` in level order: with B <- A listed B, A
  and holders on both milestone cards, the refusal names A's card;
- the bases through the board: an open blocker's branch, no lookup; a three-milestone chain listed C, B, A stacks each
  on the one before, `milestones` A, B, C; an unlanded done blocker's branch used only when present (parametrized
  present / absent, one lookup with `ROOT` and `refs/heads/...`, `levels_payload == [{"level": 0, "milestones":
  [later]}]`); a landed blocker (parametrized `merged`, `canceled`, `archived`) never looked up even with its ref
  scripted present;
- a `WorkflowStepError` from the lookup propagates (the same object), the lookup asked once, the claim check not
  reached, nothing behind;
- a board with nothing open: empty `milestones`, `levels`, `levels_payload`, `bases`; the claim check skipped (a holder
  on every key, no `ClaimedError`); nothing behind and no clock read;
- writes nothing and starts nothing on success (`t:8332` reshaped): nothing behind but the clock unread, `steps.journal`
  holds only `ref_exists` entries;
- a board that is down → `BoardError`, nothing behind;
- Review focus: a milestone blocked by an id that is a story card, not a root, stacks on the base with no lookup.

#### 7. The test map (`docs/project/engine-test-map/test_orchestrate.md`)

- Add `BX`, `MB`, `BC`, `MS`, `BF`, `DP` to the abbreviations.
- "Where each name went": add `BoardStatus` → `runs/domain/models.py`; `board_prefixes`, `milestone_bases` (with
  `_blocker_branch` inside it), `board_claims`, `milestone_status` → their `logic/` files; `MilestoneBlockersError` →
  `runs/domain/errors.py`; `BoardPreflight` → `runs/domain/preflight.py`; `preflight_board` →
  `BoardPreflightService.preflight`. The `_local_branch_exists` row (l. 139) adds "and by `BoardPreflightService`".
- Replace every `left | card 03.5.4.5` row (`t:732`, `t:6980`-`t:7186` 15 rows, `t:7206`-`t:7227` 3, `t:7252`-`t:7573`
  23, `t:7669`, `t:7687`, `t:7699`, `t:7722`, `t:7745`, `t:7993`-`t:8147` 10, `t:8186`-`t:8332` 7, `t:8478`, `t:8489`)
  with the test of §6 that proves it: `moved`, or `reshaped` with a note: `board_seams` → the fakes;
  `board_seams.claims == []` → a holder on every key and the earlier refusal still raised;
  `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding B2); `cli.refuse_claimed` raising → a
  `FakeRunRecords` holder; `GitError(exit_code=128)` → a scripted `WorkflowStepError`; `cli.board_prefix_of(None)`
  (`t:7153`) → a title-and-id prefix function (Finding B3).
- `t:732`: `reshaped`, naming `CP::test_a_cancel_payload_leads_with_the_canceled_status` and the `MS` cancel-key test;
  the note keeps "the run-end comment is card 03.5.2.1's `compose_run_end`". Finding 6 gains the `MS` test's name.
- The `run_board` rows (`t:7669`-`t:8147`) also assert what was dispatched (`runs.calls == []`, each milestone's
  `base_branch` kwarg, the dispatch order); the preflight half is `BF`'s, the dispatch half Finding B4.
- `t:8478`: `reshaped` to the `BF` test asserting the lookup is `refs/heads/<branch>` and to `test_check_ref` (exit 1
  absent); the real-git half Finding B1. `t:8489`: `reshaped` to `BF`'s lookup-failure test and `test_check_ref`'s
  exit-128 row.
- Add to `## Added` the tests no row names: `DE`'s `MilestoneBlockersError` test, `DP`'s, `MB`'s byte-exact messages,
  `BF`'s board-down, relative-root, `max_concurrent=-1` rows and the Review-focus test.

New Findings. The map's entries are numbered lists (`- ` or `N. `, as `test_findings_name_their_closing.py` reads them),
and the last present is 22: B1-B4 below are this spec's labels, written in the map as 23-26 in that order, and every
row note and Finding that cites "B1".."B4" cites the number instead. Each entry's last sentence must be one of the
closings that meta-test accepts (`Closed by card \`<8 hex>\``, a deviations link, `None, by design`); "the replay" alone
is not one, so a replay closing names the replay's card:

- B1. `_local_branch_exists` is not built: the lookup is `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")`, whose
  adapter is proved over a scripted git (`test_check_ref`); that a real git answers `False` for a same-named tag or
  remote-tracking ref and fails with exit 128 outside a repository is proved by real git only in the board scenarios
  (the replay, card `5ca8f66f`). Closed by card `5ca8f66f`.
- B2. The board preflight takes an absolute root and refuses a relative one, as the milestone and story preflights do;
  resolving `--repo-dir` is the command's (Finding 18). Closed by card `76c49443`.
- B3. `board_prefix_of` (how `run --board` derives each milestone's prefix from `--branch-prefix` and the card) is not
  built: the preflight takes the derivation as `branch_prefix_of`, and its only caller is the command. Closed by card
  `76c49443`.
- B4. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing
  dispatched after a refusal) is the board run's. Closed by card `87bdacd7`.

`docs/project/engine-test-map/README.md` l. 1291 already maps `_local_branch_exists` to `CheckRef`; it is not touched.

#### 8. Deviations

None. The relative-root refusal is the cut of Findings 18 and 22, not a behaviour a recording can see (the command
resolves first). A broken repository during the lookup surfaces as `WorkflowStepError` rather than `GitError`, the
translation `WorkflowSteps` already makes for the story census (`test_orchestrate.md` row `t:9490`); no recording
reaches it. `board_prefixes`' `isinstance(prefix, str)` check is kept: the callable is the caller's and may return
`None`. `docs/project/engine-deviations.md` is not touched.

#### 9. Out of scope

- `run_board`, `_run_board_async`, `run_board_engine`, the board's payload and the board status write and comments that
  consume `milestone_status`: card `87bdacd7` (03.5.6.4). Its rows stay `left | card 03.5.6.4`.
- `board_prefix_of`, `dry_run_board` and the `run --board` command, its flags and envelope: cards `6770729a`,
  `76c49443` (and the dry runs' card of S7).
- The detached board run: card `bfe79a91`.
- The adapters of `RunsBoard`, `RunRecords` (`live_claim`'s liveness) and `WorkflowSteps`: card `67fd98f3`.
- The board scenario replay (`board_*`, `detached_board*`): card `5ca8f66f`. Nothing under `tests/scenario/` is read
  as input or changed here.
- Any change to `workflow`'s contract or controller, to `RunsBoard`, `RunRecords`, `WorkflowSteps` or any fake.

#### 10. Review focus (for the planner)

The inputs this spec implies that the `am` tests do not pin, most likely first; each gets its test in the owning task:

1. A milestone whose `blocked_by` names a story card id (not a root): ignored by `board_prefixes`, `board_levels` and
   `milestone_bases`; stacks on the base, no lookup (`BF`, §6.2 last item).
2. A done blocker whose prefix derivation raises (an underivable title): it is a direct blocker, so the derivation is
   asked and its exception propagates before any lookup or claim (`BX`: a raising `branch_prefix_of` on a blocker root
   propagates unchanged).
3. `max_concurrent` negative, not only zero: refused with the same text (`BF` bad-arguments row).
4. Both cancel keys with only the legacy one `True` and `done` absent: `canceled` (`MS` row already in §6.1).
5. A board whose only open milestone is blocked by a landed milestone with a stale integrate branch: on the base, no
   lookup (`MB` landed row with the branch present; `BF` landed rows with the ref scripted present).

---

### Task 1: The values `MilestoneBlockersError` and `BoardPreflight`

**Files:**
- Modify: `unlit/modules/runs/domain/errors.py` (after `class DependencyCycleError`)
- Modify: `unlit/modules/runs/domain/preflight.py` (imports; after `class CardPreflight`)
- Test: `tests/modules/runs/domain/test_errors.py`, `tests/modules/runs/domain/test_preflight.py`

**Interfaces:**
- Consumes: `CardNode` from `unlit/modules/runs/domain/published.py`.
- Produces: `MilestoneBlockersError(ValueError)` in `unlit.modules.runs.domain.errors` (constructed with one message
  string); `BoardPreflight` in `unlit.modules.runs.domain.preflight`, a frozen dataclass with fields `root: Path`,
  `base_branch: str`, `max_concurrent: int`, `levels: list[list[CardNode]]`, `milestones: list[CardNode]`,
  `prefixes: dict[str, str]`, `bases: dict[str, str]`, `levels_payload: list[dict[str, Any]]`, in that order.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/domain/test_errors.py`, add `MilestoneBlockersError` to the import list from
`unlit.modules.runs.domain.errors`, between `InvalidProfileError` and `MilestoneNotFoundError`:

```python
from unlit.modules.runs.domain.errors import (
    BaseBranchError,
    BoardError,
    CardStatusError,
    CensusOrderError,
    CheckpointMismatchError,
    ClaimedError,
    DependencyCycleError,
    InvalidProfileError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    NotResumableError,
    ParentlessCardError,
    RepositoryBusyError,
    StoryBlockedError,
    StoryNotFoundError,
    UnknownRunError,
    UnreadableProfileError,
    WorkflowStepError,
)
```

and, right after `test_a_dependency_cycle_error_is_a_value_error`, add:

```python
def test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message():
    error = MilestoneBlockersError("milestone m3 is blocked by 2 milestones that are not landed (m1, m2)")

    assert (str(error), isinstance(error, ValueError)) == (
        "milestone m3 is blocked by 2 milestones that are not landed (m1, m2)", True,
    )
```

In `tests/modules/runs/domain/test_preflight.py`, change the preflight import to

```python
from unlit.modules.runs.domain.preflight import BoardPreflight, CardPreflight, MilestonePreflight
```

and append:

```python
def a_board_preflight() -> BoardPreflight:
    milestone = a_card_node(1, "Milestone 3: orchestration")
    return BoardPreflight(
        root=Path("/repo"),
        base_branch="main",
        max_concurrent=2,
        levels=[[milestone]],
        milestones=[milestone],
        prefixes={milestone.id: "m3"},
        bases={milestone.id: "main"},
        levels_payload=[{"level": 0, "milestones": [milestone.id]}],
    )


def test_a_board_preflight_is_frozen_and_equal_by_value():
    preflight = a_board_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.base_branch = "other"  # type: ignore[misc]

    assert (preflight == a_board_preflight(), preflight.base_branch) == (True, "main")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py`
Expected: FAIL at collection with `ImportError: cannot import name 'MilestoneBlockersError'` (and `'BoardPreflight'`).

- [ ] **Step 3: Write the values**

In `unlit/modules/runs/domain/errors.py`, right after `class DependencyCycleError` (and its docstring), add:

```python
class MilestoneBlockersError(ValueError):
    """A milestone would have to stack on two or more blockers at once: its base is one branch, so the blockers must be
    chained instead. The message is the caller's."""
```

In `unlit/modules/runs/domain/preflight.py`, add `from typing import Any` to the imports, so the import block reads:

```python
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card, CardNode
from unlit.modules.runs.domain.supervisor_plan import PlannedStory
```

and append after `class CardPreflight`:

```python
@dataclass(frozen=True)
class BoardPreflight:
    """What stage 1 of a board run read and decided: everything the engine reads afterwards, so it never reads the board
    again.

    `levels` are the open milestones' dependency levels and `milestones` is `levels` flattened in level order. `prefixes`
    holds each open milestone's branch prefix, then each of its direct blocker roots'; `bases` the branch each open
    milestone stacks on. `levels_payload` is the run's `levels` value, one `{"level": i, "milestones": [ids]}` per level.
    A board run has no run id. Equal by value.
    """

    root: Path
    base_branch: str
    max_concurrent: int
    levels: list[list[CardNode]]
    milestones: list[CardNode]
    prefixes: dict[str, str]
    bases: dict[str, str]
    levels_payload: list[dict[str, Any]]
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `BoardPreflight` has a test that reaches it, so the strict "no test reaches" finding does not
appear.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/errors.py unlit/modules/runs/domain/preflight.py tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py
git commit -m "feat(runs): MilestoneBlockersError and BoardPreflight"
```

---

### Task 2: `prefix_cards` and `board_prefixes`

**Files:**
- Modify: `tests/modules/runs/builders.py` (one import; two builders appended)
- Create: `unlit/modules/runs/application/logic/board_prefixes.py`
- Test: `tests/modules/runs/application/logic/test_board_prefixes.py`

**Interfaces:**
- Consumes: `CardNode`; `a_plan_id(n)` of `tests/modules/runs/builders.py` (`f"{n:08x}-0000-4000-8000-000000000000"`);
  `short_id` of `unlit.kernel.logic.short_id`; `milestone_is_open` of `logic/milestone_is_open.py` (tests only).
- Produces, in `unlit.modules.runs.application.logic.board_prefixes` (one rule in two steps, as `story_blockers.py`
  holds `blocker_tips` and `restricted_stories`; `logic/` may not take a callback, so the caller derives in between):
  - `prefix_cards(milestones: Sequence[CardNode], roots: Sequence[CardNode] = ()) -> list[CardNode]`: the cards whose
    prefix is derived, in order;
  - `board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]`: the `(card id, derived prefix)` pairs
    checked and keyed.
  The caller (Task 6) composes them as
  `board_prefixes([(card.id, branch_prefix_of(card)) for card in prefix_cards(milestones, roots)])`.
  Test builders: `a_board_milestone(n: int, *, blocked_by: tuple[int, ...] = (), status: str = "todo", done_children:
  bool = False) -> CardNode` (milestone `a_plan_id(n)` titled `milestone <n>`, one story `a_plan_id(n * 100 + 1)`
  holding one subtask `a_plan_id(n * 100 + 2)`, both `done` when `done_children`, else `todo`; `blocked_by` names
  other milestones by `n`) and `a_board_prefix(card: CardNode) -> str` (`f"p{short_id(card.id)}"`, so `a_plan_id(1)`
  gives `p00000001`).

- [ ] **Step 1: Add the two builders**

In `tests/modules/runs/builders.py`, add the import (it sorts before the `unlit.modules` imports):

```python
from unlit.kernel.logic.short_id import short_id
```

and append at the end of the file:

```python
def a_board_milestone(
    n: int,
    *,
    blocked_by: tuple[int, ...] = (),
    status: str = "todo",
    done_children: bool = False,
) -> CardNode:
    child_status = "done" if done_children else "todo"
    subtask = CardNode(id=a_plan_id(n * 100 + 2), title=f"subtask of milestone {n}", status=child_status)
    story = CardNode(id=a_plan_id(n * 100 + 1), title=f"story of milestone {n}", status=child_status, children=[subtask])
    return CardNode(
        id=a_plan_id(n),
        title=f"milestone {n}",
        status=status,
        blocked_by=[a_plan_id(blocker) for blocker in blocked_by],
        children=[story],
    )


def a_board_prefix(card: CardNode) -> str:
    return f"p{short_id(card.id)}"
```

- [ ] **Step 2: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/logic/test_board_prefixes.py` first; it must say unit tier. Create
`tests/modules/runs/application/logic/test_board_prefixes.py`. `derive` composes the two steps exactly as the service
does, so the derivation calls a test records are the ones the service would make:

```python
import pytest

from tests.modules.runs.builders import a_board_milestone, a_board_prefix, a_plan_id
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.published import CardNode


def derive(milestones, prefix_of, *, roots=()):
    return board_prefixes([(card.id, prefix_of(card)) for card in prefix_cards(milestones, roots)])


def recording(calls: list[str], prefix_of=a_board_prefix):
    def prefix(card: CardNode) -> str:
        calls.append(card.id)
        return prefix_of(card)

    return prefix


def test_each_milestone_maps_to_its_callers_prefix_in_order():
    one, two = a_board_milestone(1), a_board_milestone(2)

    prefixes = derive([one, two], a_board_prefix)

    assert list(prefixes.items()) == [(one.id, "p00000001"), (two.id, "p00000002")]


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_is_refused(prefix):
    milestone = a_board_milestone(1)

    with pytest.raises(ValueError, match="has no branch prefix") as caught:
        derive([milestone], lambda card: prefix)

    assert str(caught.value) == f"milestone {milestone.id} has no branch prefix (got {prefix!r})"


def test_two_milestones_on_one_prefix_are_refused():
    one, two = a_board_milestone(1), a_board_milestone(2)

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        derive([one, two], lambda card: "m14")

    assert str(caught.value) == f"milestones {one.id} and {two.id} share the branch prefix 'm14'"


def test_a_done_blocker_root_is_keyed_after_the_given_milestones():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    prefixes = derive([blocked], a_board_prefix, roots=[blocker, blocked])

    assert list(prefixes.items()) == [(blocked.id, "p00000002"), (blocker.id, "p00000001")]


@pytest.mark.parametrize("status, done_children", [
    pytest.param("done", True, id="done"),
    pytest.param("merged", True, id="merged"),
    pytest.param("canceled", False, id="canceled with open work"),
    pytest.param("archived", False, id="archived with open work"),
    pytest.param("todo", True, id="todo with every child done"),
])
def test_a_blocker_root_of_any_non_open_status_is_keyed(status, done_children):
    blocker = a_board_milestone(1, status=status, done_children=done_children)
    blocked = a_board_milestone(2, blocked_by=(1,))
    assert not milestone_is_open(blocker)

    prefixes = derive([blocked], a_board_prefix, roots=[blocker, blocked])

    assert prefixes[blocker.id] == "p00000001"


def test_a_root_nobody_blocks_on_is_never_derived():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    unrelated = a_board_milestone(3, status="done", done_children=True)
    calls: list[str] = []

    def prefix_of(card: CardNode) -> str:
        calls.append(card.id)
        if card.id == unrelated.id:
            raise ValueError(f"not a card id: {card.id!r}")
        return a_board_prefix(card)

    prefixes = derive([blocked], prefix_of, roots=[blocker, blocked, unrelated])

    assert (list(prefixes), unrelated.id in calls) == ([blocked.id, blocker.id], False)


def test_only_direct_blockers_are_keyed():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,), status="done", done_children=True)
    c = a_board_milestone(3, blocked_by=(2,))

    prefixes = derive([c], a_board_prefix, roots=[a, b, c])

    assert list(prefixes) == [c.id, b.id]


def test_a_blocker_id_that_is_not_a_root_is_ignored():
    blocked = CardNode(id=a_plan_id(2), title="milestone 2", status="todo", blocked_by=[a_plan_id(99)])

    prefixes = derive([blocked], a_board_prefix, roots=[blocked])

    assert prefixes == {blocked.id: "p00000002"}


def test_a_blocker_named_twice_is_keyed_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    two = a_board_milestone(2, blocked_by=(1, 1))
    three = a_board_milestone(3, blocked_by=(1,))
    calls: list[str] = []

    prefixes = derive([two, three], recording(calls), roots=[blocker, two, three, blocker])

    assert (list(prefixes.items()), calls.count(blocker.id)) == (
        [(two.id, "p00000002"), (three.id, "p00000003"), (blocker.id, "p00000001")], 1,
    )


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_for_a_blocker_root_is_refused(prefix):
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    def prefix_of(card: CardNode) -> str:
        return prefix if card.id == blocker.id else a_board_prefix(card)

    with pytest.raises(ValueError, match="has no branch prefix") as caught:
        derive([blocked], prefix_of, roots=[blocker, blocked])

    assert str(caught.value) == f"milestone {blocker.id} has no branch prefix (got {prefix!r})"


def test_a_blocker_root_sharing_an_open_milestones_prefix_is_refused():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        derive([blocked], lambda card: "m14", roots=[blocker, blocked])

    assert str(caught.value) == f"milestones {blocked.id} and {blocker.id} share the branch prefix 'm14'"


@pytest.mark.parametrize("milestones", [
    pytest.param([a_board_milestone(1), a_board_milestone(2)], id="independent"),
    pytest.param([a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))], id="open blocker"),
])
def test_roots_without_a_non_open_blocker_change_nothing(milestones):
    calls: list[str] = []

    without_roots = derive(milestones, a_board_prefix)
    with_roots = derive(milestones, recording(calls), roots=milestones)

    assert (list(with_roots.items()), list(without_roots.items()), calls) == (
        list(without_roots.items()),
        [(milestones[0].id, "p00000001"), (milestones[1].id, "p00000002")],
        [milestones[0].id, milestones[1].id],
    )


def test_prefix_cards_lists_the_milestones_then_their_direct_blocker_roots_each_once():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,), status="done", done_children=True)
    c = a_board_milestone(3, blocked_by=(2, 2, 99))
    unrelated = a_board_milestone(4, status="done", done_children=True)
    roots = [a, b, c, unrelated, b]
    before = [card.model_copy(deep=True) for card in roots]

    cards = prefix_cards([c], roots)

    assert ([card.id for card in cards], prefix_cards([c]), roots) == ([c.id, b.id], [c], before)


def test_the_first_bad_pair_in_order_is_refused():
    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        board_prefixes([("x", "p1"), ("y", "p1"), ("z", "")])

    assert str(caught.value) == "milestones x and y share the branch prefix 'p1'"
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_board_prefixes.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.board_prefixes'`.

- [ ] **Step 4: Write the rule**

Run `uv run xarch where unlit/modules/runs/application/logic/board_prefixes.py` (it must say `application/logic/`).
Create `unlit/modules/runs/application/logic/board_prefixes.py`:

```python
from collections.abc import Sequence

from unlit.modules.runs.domain.published import CardNode


def prefix_cards(milestones: Sequence[CardNode], roots: Sequence[CardNode] = ()) -> list[CardNode]:
    """The cards whose branch prefix a board run derives, in the order `board_prefixes` reads them.

    Each of `milestones` first, in input order. Then each card of `roots`, in `roots` order, that one of `milestones`
    lists in `blocked_by` and that is not listed yet, whatever its status: a blocker that is no longer open keeps the
    prefix it ran under, so the integrate branch it left behind can be named. Only direct blockers are listed: a `roots`
    card no given milestone blocks on is not, a `blocked_by` id that is not in `roots` is ignored, and a blocker named
    twice is listed once. With no `roots` the answer is `milestones` alone. Neither input is changed.
    """
    cards = list(milestones)
    listed = {card.id for card in cards}
    blocker_ids = {blocker_id for card in milestones for blocker_id in card.blocked_by}
    for card in roots:
        if card.id in blocker_ids and card.id not in listed:
            cards.append(card)
            listed.add(card.id)
    return cards


def board_prefixes(derived: Sequence[tuple[str, object]]) -> dict[str, str]:
    """Each card's branch prefix, keyed by card id, in the order given.

    `derived` holds one `(card id, prefix)` pair per card of `prefix_cards`, in its order, the prefix as the caller
    derived it. The first pair, in order, that is wrong is refused: a prefix that is not a non-blank `str` is
    `ValueError("milestone <id> has no branch prefix (got <prefix!r>)")`; a prefix an earlier pair holds is
    `ValueError("milestones <earlier id> and <id> share the branch prefix <prefix!r>")`.
    """
    prefixes: dict[str, str] = {}
    owners: dict[str, str] = {}
    for card_id, prefix in derived:
        if not isinstance(prefix, str) or not prefix.strip():
            raise ValueError(f"milestone {card_id} has no branch prefix (got {prefix!r})")
        if prefix in owners:
            raise ValueError(f"milestones {owners[prefix]} and {card_id} share the branch prefix {prefix!r}")
        owners[prefix] = card_id
        prefixes[card_id] = prefix
    return prefixes
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_board_prefixes.py`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. In particular no `guards.no-callbacks` finding: neither function takes a callable.

- [ ] **Step 7: Commit**

```bash
git add tests/modules/runs/builders.py unlit/modules/runs/application/logic/board_prefixes.py tests/modules/runs/application/logic/test_board_prefixes.py
git commit -m "feat(runs): prefix_cards and board_prefixes, the board's branch prefixes"
```

---

### Task 3: `bases_lookups` and `milestone_bases`

**Files:**
- Create: `unlit/modules/runs/application/logic/milestone_bases.py`
- Test: `tests/modules/runs/application/logic/test_milestone_bases.py`

**Interfaces:**
- Consumes: `MilestoneBlockersError` (Task 1); `prefix_cards`, `board_prefixes` (Task 2, tests only);
  `a_board_milestone`, `a_plan_id` (Task 2 builders); `milestone_is_open(root: CardNode) -> bool`,
  `is_landed(status: str | None) -> bool` of `logic/card_status.py`, `integration_branch(branch_prefix: str) -> str` of
  `logic/integration_order.py`, `board_levels(roots: list[CardNode]) -> list[list[CardNode]]` (tests only); `short_id`
  (tests only).
- Produces, in `unlit.modules.runs.application.logic.milestone_bases` (one rule in two steps, as Task 2):
  - `bases_lookups(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]`: the integrate branches
    whose presence must be looked up, in order, each once;
  - `milestone_bases(milestones: Sequence[CardNode], prefixes: Mapping[str, str], local_branches: Collection[str],
    base_branch: str) -> dict[str, str]`: the bases, given which of those branches are local.
  The caller (Task 6) composes them as `local = {branch for branch in bases_lookups(...) if <branch is local>}` then
  `milestone_bases(..., local, base_branch)`. The helpers `_needed_blockers` and `_blocker_branch` are private and
  never imported by a test.

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/logic/test_milestone_bases.py` (unit tier). Create
`tests/modules/runs/application/logic/test_milestone_bases.py`:

```python
import pytest

from tests.modules.runs.builders import a_board_milestone, a_plan_id
from unlit.kernel.logic.short_id import short_id
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.milestone_bases import bases_lookups, milestone_bases
from unlit.modules.runs.domain.errors import MilestoneBlockersError
from unlit.modules.runs.domain.published import CardNode

CHAIN = "a milestone stacks on at most one: chain them (A <- B <- C)"


def prefixes_of(*ns: int) -> dict[str, str]:
    return {a_plan_id(n): f"p{n}" for n in ns}


def title_prefix(card: CardNode) -> str:
    return f"m{card.title.split()[-1]}-{short_id(card.id)}"


def test_unblocked_open_milestones_stack_on_the_base_in_input_order():
    two, one, done = a_board_milestone(2), a_board_milestone(1), a_board_milestone(3, status="done")
    milestones, prefixes = [two, one, done], prefixes_of(1, 2, 3)

    assert (bases_lookups(milestones, prefixes), list(milestone_bases(milestones, prefixes, set(), "main").items())) == (
        [], [(two.id, "main"), (one.id, "main")],
    )


def test_no_open_milestones_give_no_bases():
    done = [a_board_milestone(1, status="done")]

    assert (
        bases_lookups([], {}), milestone_bases([], {}, set(), "main"),
        bases_lookups(done, prefixes_of(1)), milestone_bases(done, prefixes_of(1), set(), "main"),
    ) == ([], {}, [], {})


@pytest.mark.parametrize("status, done_children", [
    pytest.param("merged", True, id="merged"),
    pytest.param("canceled", False, id="canceled with open work"),
    pytest.param("archived", False, id="archived with open work"),
])
def test_a_landed_blocker_is_ignored_without_a_lookup(status, done_children):
    blocker = a_board_milestone(1, status=status, done_children=done_children)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        [], {blocked.id: "main"},
    )


def test_one_open_blocker_is_stacked_on_without_a_lookup():
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        [], {blocker.id: "main", blocked.id: "p1-integrate"},
    )


def test_a_done_blocker_whose_integrate_branch_exists_is_stacked_on():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {blocked.id: "p1-integrate"},
    )


def test_a_done_blocker_without_its_branch_counts_as_landed():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        ["p1-integrate"], {blocked.id: "main"},
    )


def test_two_open_blockers_are_refused():
    one, two = a_board_milestone(1), a_board_milestone(2)
    blocked = a_board_milestone(3, blocked_by=(1, 2))
    milestones, prefixes = [one, two, blocked], prefixes_of(1, 2, 3)

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases(milestones, prefixes, set(), "main")

    message = str(caught.value)
    assert (
        bases_lookups(milestones, prefixes), isinstance(caught.value, ValueError), blocked.id in message,
        one.id in message, two.id in message, "chain" in message, "merged" in message,
    ) == ([], True, True, True, True, True, False)


def test_an_open_blocker_and_a_done_one_with_its_branch_are_refused():
    one = a_board_milestone(1)
    two = a_board_milestone(2, status="done", done_children=True)
    blocked = a_board_milestone(3, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([one, two, blocked], prefixes_of(1, 2, 3), {"p2-integrate"}, "main")

    message = str(caught.value)
    assert (blocked.id in message, "chain" in message, "merged" in message, message.count(two.id), message.count(one.id)) == (
        True, True, True, 2, 1,
    )


def test_the_one_open_blocker_is_stacked_on_when_the_others_are_satisfied():
    one = a_board_milestone(1)
    two = a_board_milestone(2, status="done", done_children=True)
    three = a_board_milestone(3, status="merged", done_children=True)
    blocked = a_board_milestone(4, blocked_by=(1, 2, 3))
    milestones, prefixes = [one, two, three, blocked], prefixes_of(1, 2, 3, 4)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, set(), "main")) == (
        ["p2-integrate"], {one.id: "main", blocked.id: "p1-integrate"},
    )


def test_an_open_chain_stacks_each_on_the_one_before():
    a = a_board_milestone(1)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([a, b, c], prefixes_of(1, 2, 3), set(), "main")

    assert list(bases.items()) == [(a.id, "main"), (b.id, "p1-integrate"), (c.id, "p2-integrate")]


def test_a_chain_whose_head_is_done_with_its_branch_stacks_on_it():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([a, b, c], prefixes_of(1, 2, 3), {"p1-integrate"}, "main")

    assert list(bases.items()) == [(b.id, "p1-integrate"), (c.id, "p2-integrate")]


def test_a_blocker_that_is_not_a_milestone_is_ignored():
    blocked = a_board_milestone(1, blocked_by=(99,))

    assert (bases_lookups([blocked], prefixes_of(1)), milestone_bases([blocked], prefixes_of(1), set(), "main")) == (
        [], {blocked.id: "main"},
    )


def test_a_duplicated_blocker_counts_once():
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1, 1))

    bases = milestone_bases([blocker, blocked], prefixes_of(1, 2), set(), "main")

    assert bases[blocked.id] == "p1-integrate"


def test_blocker_statuses_are_read_in_any_case():
    merged = a_board_milestone(1, status="MERGED", done_children=True)
    done = a_board_milestone(1, status="Done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    prefixes = prefixes_of(1, 2)

    assert (
        bases_lookups([merged, blocked], prefixes), milestone_bases([merged, blocked], prefixes, {"p1-integrate"}, "main"),
        bases_lookups([done, blocked], prefixes), milestone_bases([done, blocked], prefixes, {"p1-integrate"}, "main"),
    ) == ([], {blocked.id: "main"}, ["p1-integrate"], {blocked.id: "p1-integrate"})


def test_non_open_milestones_get_no_key():
    done = a_board_milestone(1, status="done")
    finished_tree = a_board_milestone(2, done_children=True)
    live = a_board_milestone(3)

    bases = milestone_bases([done, finished_tree, live], prefixes_of(1, 2, 3), set(), "main")

    assert (list(bases), [card.id for level in board_levels([done, finished_tree, live]) for card in level]) == (
        [live.id], [live.id],
    )


@pytest.mark.parametrize("blocker", [
    pytest.param(a_board_milestone(1), id="open"),
    pytest.param(a_board_milestone(1, status="done", done_children=True), id="done"),
])
def test_a_needed_blocker_with_no_prefix_is_a_value_error(blocker):
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones = [blocker, blocked]

    with pytest.raises(ValueError, match="has no branch prefix") as looked_up:
        bases_lookups(milestones, prefixes_of(2))
    with pytest.raises(ValueError, match="has no branch prefix") as based:
        milestone_bases(milestones, prefixes_of(2), set(), "main")

    message = f"milestone {blocked.id}'s blocker {blocker.id} has no branch prefix (got None)"
    assert (str(looked_up.value), str(based.value), isinstance(based.value, MilestoneBlockersError)) == (
        message, message, False,
    )


@pytest.mark.parametrize("prefix", [
    pytest.param("", id="empty"),
    pytest.param("   ", id="blank"),
    pytest.param(None, id="none"),
])
def test_a_blank_prefix_for_a_needed_blocker_is_a_value_error(prefix):
    blocker, blocked = a_board_milestone(1), a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], {blocker.id: prefix, blocked.id: "p2"}

    with pytest.raises(ValueError, match="has no branch prefix") as looked_up:
        bases_lookups(milestones, prefixes)
    with pytest.raises(ValueError, match="has no branch prefix") as based:
        milestone_bases(milestones, prefixes, set(), "main")

    message = f"milestone {blocked.id}'s blocker {blocker.id} has no branch prefix (got {prefix!r})"
    assert (str(looked_up.value), str(based.value), isinstance(based.value, MilestoneBlockersError)) == (
        message, message, False,
    )


def test_a_landed_blocker_needs_no_prefix():
    blocker = a_board_milestone(1, status="merged", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones = [blocker, blocked]

    assert (bases_lookups(milestones, prefixes_of(2)), milestone_bases(milestones, prefixes_of(2), set(), "main")) == (
        [], {blocked.id: "main"},
    )


@pytest.mark.parametrize("local, expected", [
    pytest.param({"p1-integrate"}, "p1-integrate", id="branch present"),
    pytest.param(set(), "main", id="branch absent"),
])
def test_a_todo_blocker_with_nothing_open_counts_as_done(local, expected):
    blocker = a_board_milestone(1, status="todo", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, local, "main")) == (
        ["p1-integrate"], {blocked.id: expected},
    )


def test_a_repeated_milestone_looks_its_blocker_up_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))
    milestones, prefixes = [blocker, blocked, blocked], prefixes_of(1, 2)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {blocked.id: "p1-integrate"},
    )


def test_a_branch_two_milestones_need_is_looked_up_once():
    blocker = a_board_milestone(1, status="done", done_children=True)
    two = a_board_milestone(2, blocked_by=(1,))
    three = a_board_milestone(3, blocked_by=(1,))
    milestones, prefixes = [blocker, two, three], prefixes_of(1, 2, 3)

    assert (bases_lookups(milestones, prefixes), milestone_bases(milestones, prefixes, {"p1-integrate"}, "main")) == (
        ["p1-integrate"], {two.id: "p1-integrate", three.id: "p1-integrate"},
    )


def test_classification_does_not_depend_on_input_order():
    a = a_board_milestone(1)
    b = a_board_milestone(2, blocked_by=(1,))
    c = a_board_milestone(3, blocked_by=(2,))

    bases = milestone_bases([c, b, a], prefixes_of(1, 2, 3), set(), "main")

    assert list(bases.items()) == [(c.id, "p2-integrate"), (b.id, "p1-integrate"), (a.id, "main")]


def test_the_first_offending_milestone_is_refused_naming_its_blockers_in_blocked_by_order():
    one, two = a_board_milestone(1), a_board_milestone(2)
    first = a_board_milestone(3, blocked_by=(2, 1))
    second = a_board_milestone(4, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([one, two, first, second], prefixes_of(1, 2, 3, 4), set(), "main")

    message = str(caught.value)
    assert (first.id in message, second.id in message, message.index(two.id) < message.index(one.id)) == (True, False, True)


def test_the_inputs_are_left_alone():
    a = a_board_milestone(1, status="done", done_children=True)
    b = a_board_milestone(2, blocked_by=(1, 1))
    milestones = [a, b]
    before = [card.model_copy(deep=True) for card in milestones]
    prefixes = prefixes_of(1, 2)
    local = {"p1-integrate"}

    bases_lookups(milestones, prefixes)
    milestone_bases(milestones, prefixes, local, "main")

    assert (milestones, prefixes, local) == (before, prefixes_of(1, 2), {"p1-integrate"})


@pytest.mark.parametrize("second, local, tail", [
    pytest.param(a_board_milestone(2), set(), "", id="two open blockers"),
    pytest.param(
        a_board_milestone(2, status="done", done_children=True), {"p2-integrate"},
        f", or mark {a_plan_id(2)} merged if that work has already landed",
        id="an open blocker and an unlanded one with its branch",
    ),
])
def test_the_refusal_message_is_exact(second, local, tail):
    first = a_board_milestone(1)
    blocked = a_board_milestone(3, blocked_by=(1, 2))

    with pytest.raises(MilestoneBlockersError) as caught:
        milestone_bases([first, second, blocked], prefixes_of(1, 2, 3), local, "main")

    assert str(caught.value) == (
        f"milestone {blocked.id} is blocked by 2 milestones that are not landed ({first.id}, {second.id}); {CHAIN}{tail}"
    )


def test_a_blocker_keeps_its_prefix_once_done_and_its_dependent_stacks_on_it():
    open_blocker = a_board_milestone(1)
    done_blocker = a_board_milestone(1, status="done", done_children=True)
    blocked = a_board_milestone(2, blocked_by=(1,))

    while_open = board_prefixes([(card.id, title_prefix(card)) for card in prefix_cards([open_blocker, blocked])])
    once_done = board_prefixes([(card.id, title_prefix(card)) for card in prefix_cards([blocked], [done_blocker, blocked])])
    lookups = bases_lookups([done_blocker, blocked], once_done)
    bases = milestone_bases([done_blocker, blocked], once_done, set(lookups), "main")

    assert (
        (done_blocker.id, done_blocker.title) == (open_blocker.id, open_blocker.title),
        while_open[open_blocker.id], once_done[done_blocker.id], lookups, bases,
    ) == (True, "m1-00000001", "m1-00000001", ["m1-00000001-integrate"], {blocked.id: "m1-00000001-integrate"})
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_milestone_bases.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.milestone_bases'`.

- [ ] **Step 3: Write the rule**

Run `uv run xarch where unlit/modules/runs/application/logic/milestone_bases.py`. Create
`unlit/modules/runs/application/logic/milestone_bases.py`:

```python
from collections.abc import Collection, Mapping, Sequence

from unlit.modules.runs.application.logic.card_status import is_landed
from unlit.modules.runs.application.logic.integration_order import integration_branch
from unlit.modules.runs.application.logic.milestone_is_open import milestone_is_open
from unlit.modules.runs.domain.errors import MilestoneBlockersError
from unlit.modules.runs.domain.published import CardNode


def bases_lookups(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]:
    """The integrate branches whose presence decides `milestone_bases`, in order, each once.

    For each open milestone of `milestones` (`milestone_is_open`), in input order, a card given twice read once, and
    each distinct id of its `blocked_by`, in order, that names a card of `milestones`: an unlanded blocker, neither open
    nor landed (`merged`, `canceled`, `archived`, in any case), gives its `<prefix>-integrate`; an open or a landed
    blocker gives none, and a landed one needs no prefix. A needed blocker, open or unlanded, whose prefix is missing
    from `prefixes` or is not a non-blank `str` is `ValueError("milestone <id>'s blocker <blocker id> has no branch
    prefix (got <prefix!r>)")`. Neither input is changed.
    """
    lookups: list[str] = []
    for card, blockers in _needed_blockers(milestones):
        for blocker in blockers:
            branch = _blocker_branch(card.id, blocker.id, prefixes)
            if not milestone_is_open(blocker):
                lookups.append(branch)
    return list(dict.fromkeys(lookups))


def milestone_bases(
    milestones: Sequence[CardNode],
    prefixes: Mapping[str, str],
    local_branches: Collection[str],
    base_branch: str,
) -> dict[str, str]:
    """The branch each open milestone of `milestones` stacks on, keyed by card id, in input order.

    Only the cards `milestone_is_open` accepts get a key, a card given twice keyed once. Their blockers are read as
    `bases_lookups` reads them, and each is exactly one of: open, a candidate on its `<prefix>-integrate`; landed,
    ignored; unlanded, a candidate only when its `<prefix>-integrate` is in `local_branches`.

    No candidate stacks on `base_branch`, one on its branch. Two or more raise `MilestoneBlockersError` for the first such
    milestone in input order: `milestone <id> is blocked by <n> milestones that are not landed (<ids>); a milestone
    stacks on at most one: chain them (A <- B <- C)`, the ids in `blocked_by` order, followed, when any candidate is
    unlanded, by `, or mark <unlanded ids> merged if that work has already landed`. A needed blocker with no usable
    prefix is the `ValueError` `bases_lookups` gives, never `MilestoneBlockersError`. No input is changed; a blocker
    cycle is not refused here.
    """
    bases: dict[str, str] = {}
    for card, blockers in _needed_blockers(milestones):
        candidates: list[tuple[str, str]] = []
        unlanded: list[str] = []
        for blocker in blockers:
            branch = _blocker_branch(card.id, blocker.id, prefixes)
            if milestone_is_open(blocker):
                candidates.append((blocker.id, branch))
            elif branch in local_branches:
                candidates.append((blocker.id, branch))
                unlanded.append(blocker.id)
        if len(candidates) > 1:
            listed = ", ".join(blocker_id for blocker_id, _ in candidates)
            message = (
                f"milestone {card.id} is blocked by {len(candidates)} milestones that are not landed ({listed});"
                " a milestone stacks on at most one: chain them (A <- B <- C)"
            )
            if unlanded:
                message += f", or mark {', '.join(unlanded)} merged if that work has already landed"
            raise MilestoneBlockersError(message)
        bases[card.id] = candidates[0][1] if candidates else base_branch
    return bases


def _needed_blockers(milestones: Sequence[CardNode]) -> list[tuple[CardNode, list[CardNode]]]:
    by_id = {card.id: card for card in milestones}
    seen: set[str] = set()
    needed: list[tuple[CardNode, list[CardNode]]] = []
    for card in milestones:
        if card.id in seen or not milestone_is_open(card):
            continue
        seen.add(card.id)
        blockers = [by_id[blocker_id] for blocker_id in dict.fromkeys(card.blocked_by) if blocker_id in by_id]
        needed.append((card, [blocker for blocker in blockers if milestone_is_open(blocker) or not is_landed(blocker.status)]))
    return needed


def _blocker_branch(milestone_id: str, blocker_id: str, prefixes: Mapping[str, str]) -> str:
    prefix = prefixes.get(blocker_id)
    if not isinstance(prefix, str) or not prefix.strip():
        raise ValueError(f"milestone {milestone_id}'s blocker {blocker_id} has no branch prefix (got {prefix!r})")
    return integration_branch(prefix)
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_milestone_bases.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green; no `guards.no-callbacks` finding.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/milestone_bases.py tests/modules/runs/application/logic/test_milestone_bases.py
git commit -m "feat(runs): bases_lookups and milestone_bases, the branch each open milestone stacks on"
```

---

### Task 4: `board_claims`

**Files:**
- Create: `unlit/modules/runs/application/logic/board_claims.py`
- Test: `tests/modules/runs/application/logic/test_board_claims.py`

**Interfaces:**
- Consumes: `milestone_claims(milestone_id: str, stories: Sequence[StoryPlan], branch_prefix: str) -> list[str]` of
  `logic/claim_keys.py`; `flatten_milestone(root: CardNode) -> Census` of `logic/flatten_milestone.py`;
  `a_board_milestone`, `a_plan_id` (Task 2 builders).
- Produces: `board_claims(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]` in
  `unlit.modules.runs.application.logic.board_claims`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/logic/test_board_claims.py`:

```python
from tests.modules.runs.builders import a_board_milestone, a_plan_id
from unlit.modules.runs.application.logic.board_claims import board_claims
from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone


def test_each_milestones_claims_are_unioned_first_occurrence_first():
    one, two = a_board_milestone(1), a_board_milestone(2)

    keys = board_claims([one, two, one], {one.id: "pa", two.id: "pb"})

    assert keys == [
        f"card:{one.id}",
        f"card:{a_plan_id(102)}",
        "branch:pa-integrate",
        f"card:{two.id}",
        f"card:{a_plan_id(202)}",
        "branch:pb-integrate",
    ]


def test_one_milestones_keys_are_its_milestone_claims():
    one = a_board_milestone(1)

    assert board_claims([one], {one.id: "pa"}) == milestone_claims(one.id, flatten_milestone(one).stories, "pa")
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_board_claims.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.board_claims'`.

- [ ] **Step 3: Write the rule**

Create `unlit/modules/runs/application/logic/board_claims.py`:

```python
from collections.abc import Mapping, Sequence

from unlit.modules.runs.application.logic.claim_keys import milestone_claims
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.domain.published import CardNode


def board_claims(milestones: Sequence[CardNode], prefixes: Mapping[str, str]) -> list[str]:
    """Every milestone's `milestone_claims`, in the order given, each over the stories `flatten_milestone` reads and the
    milestone's prefix in `prefixes`, concatenated; a key already listed is not repeated and its first occurrence keeps
    its place, so a milestone given twice adds nothing the second time."""
    keys: list[str] = []
    for card in milestones:
        keys.extend(milestone_claims(card.id, flatten_milestone(card).stories, prefixes[card.id]))
    return list(dict.fromkeys(keys))
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_board_claims.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/logic/board_claims.py tests/modules/runs/application/logic/test_board_claims.py
git commit -m "feat(runs): board_claims, the open milestones' claim keys deduplicated"
```

---

### Task 5: `BoardStatus` and `milestone_status`

**Files:**
- Modify: `unlit/modules/runs/domain/models.py` (after the `Launcher` alias and its docstring)
- Create: `unlit/modules/runs/application/logic/milestone_status.py`
- Test: `tests/modules/runs/application/logic/test_milestone_status.py`

**Interfaces:**
- Consumes: `CANCELED`, `LEGACY_CANCELED`, `CANCELED_STATUSES` of `unlit.kernel.logic.canceled`.
- Produces: `BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]` in
  `unlit.modules.runs.domain.models`; `milestone_status(payload: Mapping[str, Any]) -> BoardStatus` in
  `unlit.modules.runs.application.logic.milestone_status`. Nothing outside tests calls them yet (the board run will).

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/logic/test_milestone_status.py` (unit tier). Create
`tests/modules/runs/application/logic/test_milestone_status.py`:

```python
from typing import get_args

import pytest

from unlit.kernel.logic.canceled import CANCELED, LEGACY_CANCELED
from unlit.modules.runs.application.logic.milestone_status import milestone_status
from unlit.modules.runs.domain.models import BoardStatus


@pytest.mark.parametrize("payload, status", [
    pytest.param({"done": True, "run_id": "r"}, "done", id="done"),
    pytest.param({"escalated": True, "run_id": "r"}, "escalated", id="escalated"),
    pytest.param({"escalated": True, "control": "pause", "run_id": "r"}, "escalated", id="a paused escalation"),
    pytest.param({"paused": True, "run_id": "r", "resume": "unlit resume r"}, "stopped", id="paused"),
    pytest.param({"canceled": True, "run_id": "r"}, "canceled", id="canceled"),
    pytest.param({"run_id": "r"}, "escalated", id="any other shape"),
])
def test_a_milestone_payload_reads_as_its_board_status(payload, status):
    assert milestone_status(payload) == status


@pytest.mark.parametrize("payload, status", [
    pytest.param({"canceled": True, "run_id": "r"}, "canceled", id="the canceled key"),
    pytest.param({"cancelled": True, "run_id": "r"}, "canceled", id="the legacy key"),
    pytest.param({"cancelled": False, "canceled": True, "run_id": "r"}, "canceled", id="the legacy key false, the other true"),
    pytest.param({"canceled": True, "escalated": True, "run_id": "r"}, "canceled", id="a cancel over an escalation"),
    pytest.param({"canceled": True, "paused": True, "run_id": "r"}, "canceled", id="a cancel over a pause"),
    pytest.param({"done": True, "canceled": True, "run_id": "r"}, "done", id="done over a cancel"),
    pytest.param({"canceled": False, "paused": True, "run_id": "r"}, "stopped", id="a false cancel leaves the pause"),
    pytest.param({"canceled": "yes", "run_id": "r"}, "escalated", id="a truthy value that is not True"),
])
def test_either_cancel_key_reads_as_canceled(payload, status):
    assert milestone_status(payload) == status


def test_the_legacy_spelling_is_never_returned():
    statuses = get_args(BoardStatus)

    assert (CANCELED in statuses, LEGACY_CANCELED in statuses, milestone_status({"cancelled": True})) == (True, False, CANCELED)
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_milestone_status.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.milestone_status'`
(or `ImportError: cannot import name 'BoardStatus'`).

- [ ] **Step 3: Write `BoardStatus`**

In `unlit/modules/runs/domain/models.py`, right after

```python
Launcher = Literal["direct", "bwrap", "unshare", "container"]
"""How a harness process is contained when it runs."""
```

add:

```python

BoardStatus = Literal["done", "escalated", "stopped", "canceled", "blocked"]
"""How one milestone of a board run ended: its own run's outcome, or `blocked` when a blocker did not finish `done` and it
was never dispatched."""
```

- [ ] **Step 4: Write the rule**

Run `uv run xarch where unlit/modules/runs/application/logic/milestone_status.py`. Create
`unlit/modules/runs/application/logic/milestone_status.py`:

```python
from collections.abc import Mapping
from typing import Any

from unlit.kernel.logic.canceled import CANCELED, CANCELED_STATUSES
from unlit.modules.runs.domain.models import BoardStatus


def milestone_status(payload: Mapping[str, Any]) -> BoardStatus:
    """A milestone run's payload read as a board status.

    `done` is `True`: `done`. Else either cancel key (`canceled`, `cancelled`) is `True`: `canceled`, never the legacy
    spelling. Else `escalated` is `True`, a paused escalation included: `escalated`. Else `paused` is `True`: `stopped`.
    Any other shape, a truthy value that is not `True` included, is not clean, so it is `escalated`.
    """
    if payload.get("done") is True:
        return "done"
    if any(payload.get(name) is True for name in CANCELED_STATUSES):
        return CANCELED
    if payload.get("escalated") is True:
        return "escalated"
    if payload.get("paused") is True:
        return "stopped"
    return "escalated"
```

- [ ] **Step 5: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/logic/test_milestone_status.py`
Expected: PASS.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. `milestone_status` has no non-test caller; `logic/controlled_payload.py` and
`logic/bases_payload.py` are the precedent the check accepts. If `xarch check --strict` refuses it anyway, stop and
report the finding verbatim; do not change the profile, a guard or the rule's placement to get past it.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/domain/models.py unlit/modules/runs/application/logic/milestone_status.py tests/modules/runs/application/logic/test_milestone_status.py
git commit -m "feat(runs): BoardStatus and milestone_status"
```

---

### Task 6: `BoardPreflightService`, stage 1 of a board run

**Files:**
- Create: `unlit/modules/runs/application/services/board_preflight_service.py`
- Test: `tests/modules/runs/application/services/test_board_preflight_service.py`

**Interfaces:**
- Consumes: `board_levels(roots: list[CardNode]) -> list[list[CardNode]]` (raises `DependencyCycleError`);
  `prefix_cards(milestones, roots)` and `board_prefixes(derived)` (Task 2); `bases_lookups(milestones, prefixes)` and
  `milestone_bases(milestones, prefixes, local_branches, base_branch)` (Task 3); `board_claims` (Task 4); `BoardPreflight`,
  `MilestoneBlockersError` (Task 1); `ClaimedError(holder: ClaimHolder, now: datetime)`; the ports
  `RunsBoard.roots(*, repo_dir)`, `WorkflowSteps.ref_exists(repo: Path, ref: str) -> bool`,
  `RunRecords.live_claim(keys, *, excluding) -> ClaimHolder | None`; `Clock.now()` of `unlit.kernel.time`.
  Tests: `FakeRunsBoard` (its `board` a `FakeBoardPort`, `down`), `FakeRunRecords` (`journal`, `claims`),
  `FakeWorkflowSteps` (`journal`, `refs`), `FakeClock` (`reads`); `a_board_prefix`, `a_plan_id` (Task 2 builders).
- Produces: `BoardPreflightService(records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock)` with
  `preflight(*, root: Path, base_branch: str | None, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int = 1)
  -> BoardPreflight`, in `unlit.modules.runs.application.services.board_preflight_service`. The board run (a later
  card) calls it.

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/modules/runs/application/services/test_board_preflight_service.py` (integration tier,
fakes allowed). Create `tests/modules/runs/application/services/test_board_preflight_service.py`:

```python
import re
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.builders import a_board_prefix, a_plan_id
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    ClaimedError,
    DependencyCycleError,
    MilestoneBlockersError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
NOTHING_BEHIND = ([], [], [], 0)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> BoardPreflightService:
        return BoardPreflightService(self.records, self.board, self.steps, self.clock)

    def run(self, **overrides: object) -> BoardPreflight:
        given: dict[str, object] = {
            "root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2,
        }
        given.update(overrides)
        return self.service().preflight(**given)

    def seed(self, n: int, *, blocked_by: tuple[int, ...] = (), status: str = "todo", done_children: bool = False) -> str:
        child_status = "done" if done_children else "todo"
        board = self.board.board
        milestone = board.add_card(
            f"milestone {n}", card_id=a_plan_id(n), status=status, blocked_by=[a_plan_id(each) for each in blocked_by],
        )
        story = board.add_card(f"story of milestone {n}", parent_id=milestone, card_id=a_plan_id(n * 100 + 1), status=child_status)
        board.add_card(f"subtask of milestone {n}", parent_id=story, card_id=a_plan_id(n * 100 + 2), status=child_status)
        return milestone

    def branch(self, n: int, present: bool | Exception = True) -> None:
        self.steps.refs[f"refs/heads/p{n:08x}-integrate"] = present

    def hold_every_card(self) -> None:
        self.records.claims = tuple(a_holder(f"card:{card_id}") for card_id in self.board.board.cards)

    def behind(self) -> tuple[list[tuple], list[tuple], list[tuple], int]:
        others = [entry for entry in self.steps.journal if entry[0] != "ref_exists"]
        return self.records.journal, self.board.board.writes, others, self.clock.reads

    def lookups(self) -> list[tuple]:
        return [entry for entry in self.steps.journal if entry[0] == "ref_exists"]


def a_rig() -> Rig:
    return Rig(FakeRunsBoard(), FakeRunRecords(), FakeWorkflowSteps(), FakeClock(NOW))


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12))


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def ids(cards: list[CardNode]) -> list[str]:
    return [card.id for card in cards]


def blank_for_the_first(prefix: str | None) -> Callable[[CardNode], str | None]:
    return lambda card: prefix if card.id == a_plan_id(1) else a_board_prefix(card)


def a_cycle(rig: Rig) -> None:
    rig.seed(1, blocked_by=(2,))
    rig.seed(2, blocked_by=(1,))


def two_independent(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(2)


def a_done_blocker_root(rig: Rig) -> None:
    rig.seed(1, status="done", done_children=True)
    rig.seed(2, blocked_by=(1,))


def two_open_blockers(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(2)
    rig.seed(3, blocked_by=(1, 2))


def an_open_and_an_unlanded_blocker(rig: Rig) -> None:
    rig.seed(1)
    rig.seed(4, status="done", done_children=True)
    rig.seed(3, blocked_by=(1, 4))
    rig.branch(4)


def test_the_preflight_returns_the_state_the_engine_runs_on():
    rig = a_rig()
    c = rig.seed(3, blocked_by=(2,))
    b = rig.seed(2, blocked_by=(1,))
    a = rig.seed(1, status="done", done_children=True)
    rig.branch(1)

    pre = rig.run()

    assert (
        pre.root, pre.base_branch, pre.max_concurrent, ids(pre.milestones), [ids(level) for level in pre.levels],
        list(pre.prefixes.items()), list(pre.bases.items()), pre.levels_payload, rig.steps.journal,
        rig.board.board.call_dirs,
    ) == (
        ROOT, "main", 2, [b, c], [[b], [c]],
        [(b, "p00000002"), (c, "p00000003"), (a, "p00000001")],
        [(c, "p00000002-integrate"), (b, "p00000001-integrate")],
        [{"level": 0, "milestones": [b]}, {"level": 1, "milestones": [c]}],
        [lookup("p00000001-integrate")],
        [ROOT],
    )
    assert rig.behind() == NOTHING_BEHIND


@pytest.mark.parametrize("overrides, message", [
    pytest.param({"max_concurrent": 0}, "max_concurrent must be at least 1, got 0", id="a zero max_concurrent"),
    pytest.param({"max_concurrent": -1}, "max_concurrent must be at least 1, got -1", id="a negative max_concurrent"),
    pytest.param({"base_branch": None}, "a board run needs a base branch", id="no base branch"),
    pytest.param({"base_branch": ""}, "a board run needs a base branch", id="an empty base branch"),
    pytest.param({"root": Path("repo")}, f"preflight needs an absolute root, got {Path('repo')!r}", id="a relative root"),
    pytest.param({"max_concurrent": 0, "base_branch": None}, "max_concurrent must be at least 1, got 0",
                 id="max_concurrent before the base branch"),
    pytest.param({"base_branch": None, "root": Path("repo")}, "a board run needs a base branch",
                 id="the base branch before the root"),
])
def test_bad_arguments_are_refused_before_the_board_is_read(overrides, message):
    rig = a_rig()
    rig.seed(1)
    rig.hold_every_card()

    with pytest.raises(ValueError, match=re.escape(message)) as caught:
        rig.run(**overrides)

    assert (str(caught.value), rig.board.board.calls, rig.behind()) == (message, [], NOTHING_BEHIND)


@pytest.mark.parametrize("seed, overrides, error, match", [
    pytest.param(a_cycle, {}, DependencyCycleError, "dependency cycle among milestones", id="a cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, "share the branch prefix 'same'",
                 id="a shared prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: ""}, ValueError, "has no branch prefix",
                 id="an empty prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "   "}, ValueError, "has no branch prefix",
                 id="a blank prefix"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: None}, ValueError, "has no branch prefix",
                 id="no prefix"),
    pytest.param(a_done_blocker_root, {"branch_prefix_of": blank_for_the_first("")}, ValueError,
                 f"milestone {a_plan_id(1)} has no branch prefix", id="an empty prefix for a done blocker root"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two open blockers"),
    pytest.param(an_open_and_an_unlanded_blocker, {}, MilestoneBlockersError, f"mark {a_plan_id(4)} merged",
                 id="an open and an unlanded blocker with its branch"),
])
def test_each_board_problem_is_refused_before_the_claim_check(seed, overrides, error, match):
    rig = a_rig()
    seed(rig)
    rig.hold_every_card()

    with pytest.raises(error, match=match):
        rig.run(**overrides)

    assert rig.behind() == NOTHING_BEHIND


def test_a_cycle_is_refused_before_two_blockers():
    rig = a_rig()
    two_open_blockers(rig)
    rig.seed(4, blocked_by=(5,))
    rig.seed(5, blocked_by=(4,))
    rig.hold_every_card()

    with pytest.raises(DependencyCycleError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_a_shared_prefix_is_refused_before_two_blockers():
    rig = a_rig()
    two_open_blockers(rig)
    rig.hold_every_card()

    with pytest.raises(ValueError, match="share the branch prefix") as caught:
        rig.run(branch_prefix_of=lambda card: "same")

    assert (isinstance(caught.value, MilestoneBlockersError), rig.behind()) == (False, NOTHING_BEHIND)


def test_two_blockers_are_refused_before_the_claim_check():
    rig = a_rig()
    two_open_blockers(rig)
    rig.hold_every_card()

    with pytest.raises(MilestoneBlockersError):
        rig.run()

    assert rig.behind() == NOTHING_BEHIND


def test_a_live_claim_is_refused_with_one_clock_read():
    rig = a_rig()
    rig.seed(1)
    rig.seed(2, blocked_by=(1,))
    holder = a_holder("branch:p00000002-integrate")
    rig.records.claims = (holder,)

    with pytest.raises(ClaimedError) as caught:
        rig.run()

    assert (caught.value.key, caught.value.run_id, str(caught.value), rig.behind()) == (
        "branch:p00000002-integrate", OTHER_RUN, str(ClaimedError(holder, NOW)), ([], [], [], 1),
    )


def test_the_claim_keys_are_asked_in_level_order():
    rig = a_rig()
    later = rig.seed(2, blocked_by=(1,))
    first = rig.seed(1)
    rig.records.claims = (a_holder(f"card:{later}"), a_holder(f"card:{first}"))

    with pytest.raises(ClaimedError) as caught:
        rig.run()

    assert caught.value.key == f"card:{first}"


def test_an_open_blockers_branch_is_stacked_on_without_a_lookup():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(1,))

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == ({first: "main", second: "p00000001-integrate"}, [])


def test_a_chain_listed_backwards_stacks_each_on_the_one_before():
    rig = a_rig()
    c = rig.seed(3, blocked_by=(2,))
    b = rig.seed(2, blocked_by=(1,))
    a = rig.seed(1)

    pre = rig.run()

    assert (list(pre.bases.items()), ids(pre.milestones), rig.lookups()) == (
        [(c, "p00000002-integrate"), (b, "p00000001-integrate"), (a, "main")], [a, b, c], [],
    )


@pytest.mark.parametrize("present, base", [
    pytest.param(True, "p00000001-integrate", id="present"),
    pytest.param(False, "main", id="absent"),
])
def test_an_unlanded_done_blockers_branch_is_used_only_when_present(present, base):
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    later = rig.seed(2, blocked_by=(1,))
    rig.branch(1, present)

    pre = rig.run()

    assert (pre.bases, pre.levels_payload, rig.lookups()) == (
        {later: base}, [{"level": 0, "milestones": [later]}], [lookup("p00000001-integrate")],
    )


@pytest.mark.parametrize("status", [
    pytest.param("merged", id="merged"),
    pytest.param("canceled", id="canceled"),
    pytest.param("archived", id="archived"),
])
def test_a_landed_blocker_is_never_looked_up(status):
    rig = a_rig()
    rig.seed(1, status=status, done_children=True)
    later = rig.seed(2, blocked_by=(1,))
    rig.branch(1)

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == ({later: "main"}, [])


def test_a_lookup_failure_propagates_unchanged():
    rig = a_rig()
    a_done_blocker_root(rig)
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.branch(1, failure)
    rig.hold_every_card()

    with pytest.raises(WorkflowStepError) as caught:
        rig.run()

    assert (caught.value is failure, rig.lookups(), rig.behind()) == (
        True, [lookup("p00000001-integrate")], NOTHING_BEHIND,
    )


def test_a_board_with_nothing_open_skips_the_claim_check():
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    rig.hold_every_card()

    pre = rig.run()

    assert (pre.milestones, pre.levels, pre.levels_payload, pre.prefixes, pre.bases, rig.lookups(), rig.behind()) == (
        [], [], [], {}, {}, [], NOTHING_BEHIND,
    )


def test_a_preflight_writes_nothing_and_starts_nothing():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(1,))
    rig.seed(3, status="done", done_children=True)
    fourth = rig.seed(4, blocked_by=(3,))
    rig.branch(3)

    pre = rig.run()

    assert (ids(pre.milestones), rig.steps.journal, rig.behind()) == (
        [first, fourth, second], [lookup("p00000003-integrate")], NOTHING_BEHIND,
    )


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    rig = a_rig()
    rig.seed(1)
    rig.board.down = True

    with pytest.raises(BoardError) as caught:
        rig.run()

    assert (str(caught.value), rig.board.board.calls, rig.behind()) == ("the board is down", [], NOTHING_BEHIND)


def test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots():
    rig = a_rig()
    blocker = rig.seed(1, status="done", done_children=True)
    blocked = rig.seed(2, blocked_by=(1,))
    unrelated = rig.seed(3, status="done", done_children=True)
    other = rig.seed(4)
    rig.branch(1, False)
    calls: list[str] = []

    def prefix_of(card: CardNode) -> str:
        calls.append(card.id)
        if card.id == unrelated:
            raise LookupError(f"no prefix for {card.id}")
        return a_board_prefix(card)

    pre = rig.run(branch_prefix_of=prefix_of)

    assert (calls, list(pre.prefixes)) == ([blocked, other, blocker], [blocked, other, blocker])


def test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim():
    rig = a_rig()
    a_done_blocker_root(rig)
    rig.branch(1)
    rig.hold_every_card()
    failure = LookupError("no prefix can be derived from this title")

    def prefix_of(card: CardNode) -> str:
        if card.id == a_plan_id(1):
            raise failure
        return a_board_prefix(card)

    with pytest.raises(LookupError) as caught:
        rig.run(branch_prefix_of=prefix_of)

    assert (caught.value is failure, rig.lookups(), rig.behind()) == (True, [], NOTHING_BEHIND)


def test_a_branch_two_milestones_need_is_looked_up_once():
    rig = a_rig()
    rig.seed(1, status="done", done_children=True)
    second = rig.seed(2, blocked_by=(1,))
    third = rig.seed(3, blocked_by=(1,))
    rig.branch(1)

    pre = rig.run()

    assert (pre.bases, rig.lookups()) == (
        {second: "p00000001-integrate", third: "p00000001-integrate"}, [lookup("p00000001-integrate")],
    )


def test_a_blocker_that_is_a_story_card_is_ignored():
    rig = a_rig()
    first = rig.seed(1)
    second = rig.seed(2, blocked_by=(101,))

    pre = rig.run()

    assert ([ids(level) for level in pre.levels], list(pre.prefixes), pre.bases, rig.lookups(), rig.behind()) == (
        [[first, second]], [first, second], {first: "main", second: "main"}, [], NOTHING_BEHIND,
    )
```

Notes for the executor: `a_plan_id(101)` is the story card the `seed(1)` call created (`n * 100 + 1`), not a root.
`FakeWorkflowSteps` raises `LookupError` for a ref no test scripted, so every lookup the service makes beyond the ones a
test allows fails that test. If `FakeBoardPort.roots` does not list the roots in seeding order (check
`children_of`: it sorts by `created_at`, which `add_card` stamps in insertion order), stop and report.

- [ ] **Step 2: Run the tests to verify they fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.board_preflight_service'`.

- [ ] **Step 3: Write the service**

Run `uv run xarch where unlit/modules/runs/application/services/board_preflight_service.py`. Create
`unlit/modules/runs/application/services/board_preflight_service.py`:

```python
from collections.abc import Callable
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.board_claims import board_claims
from unlit.modules.runs.application.logic.board_levels import board_levels
from unlit.modules.runs.application.logic.board_prefixes import board_prefixes, prefix_cards
from unlit.modules.runs.application.logic.milestone_bases import bases_lookups, milestone_bases
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.ports.workflow_steps import WorkflowSteps
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.preflight import BoardPreflight
from unlit.modules.runs.domain.published import CardNode


class BoardPreflightService:
    """Stage 1 of a board run: every read and refusal it makes before anything is started or written. Reads the board
    through `RunsBoard`, each needed blocker's integrate branch through `WorkflowSteps.ref_exists` and the claims through
    `RunRecords`, with time from `Clock`; it writes nothing through any of them and refreshes nothing."""

    def __init__(self, records: RunRecords, board: RunsBoard, steps: WorkflowSteps, clock: Clock) -> None:
        self._records = records
        self._board = board
        self._steps = steps
        self._clock = clock

    def preflight(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight:
        """What stage 1 of a board run of the repository at `root`, an absolute path, read and decided.

        In this order, an earlier refusal winning and each leaving nothing written, no git refresh and the clock unread:
        `ValueError` for a `max_concurrent` below 1, for a `base_branch` that is `None` or empty, and for a relative
        `root`, all before the board is read; `BoardError` from the board, read once; `DependencyCycleError` for a cycle
        among the open milestones; whatever `branch_prefix_of` raises, it being asked once for each open milestone in
        level order and then for each of their direct blocker roots, every one asked before any is checked; then
        `ValueError` for a missing, blank or shared prefix among them; a `WorkflowStepError` of a lookup, each
        unlanded, not open direct blocker's integrate branch being looked up once, as `ref_exists(root,
        "refs/heads/<branch>")`, before any milestone's blockers are judged; `MilestoneBlockersError` for the first
        open milestone left with two or more blockers to stack on; then, only when a milestone is open, `ClaimedError`,
        the clock read once, when another run's live lease holds one of the open milestones' claim keys, asked in level
        order.

        `milestones` holds the open milestones in level order and `levels` their levels; `prefixes` theirs, then their
        direct blocker roots'; `bases` is keyed in board order; `levels_payload` holds one `{"level": i, "milestones":
        [ids]}` per level. With nothing open every collection is empty and the claims are not asked.
        """
        if max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
        if not base_branch:
            raise ValueError("a board run needs a base branch")
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        all_roots = self._board.roots(repo_dir=root)
        levels = board_levels(all_roots)
        milestones = [card for level in levels for card in level]
        prefixes = board_prefixes([(card.id, branch_prefix_of(card)) for card in prefix_cards(milestones, all_roots)])
        lookups = bases_lookups(all_roots, prefixes)
        local = {branch for branch in lookups if self._steps.ref_exists(root, f"refs/heads/{branch}")}
        bases = milestone_bases(all_roots, prefixes, local, base_branch)
        levels_payload = [{"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)]
        if milestones:
            holder = self._records.live_claim(board_claims(milestones, prefixes), excluding=None)
            if holder is not None:
                raise ClaimedError(holder, self._clock.now())
        return BoardPreflight(
            root=root,
            base_branch=base_branch,
            max_concurrent=max_concurrent,
            levels=levels,
            milestones=milestones,
            prefixes=prefixes,
            bases=bases,
            levels_payload=levels_payload,
        )
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: PASS.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch check --strict` reports anything, follow its `fix:` line; do not loosen anything.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/board_preflight_service.py tests/modules/runs/application/services/test_board_preflight_service.py
git commit -m "feat(runs): BoardPreflightService, stage 1 of a board run"
```

---

### Task 7: The test map

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`
  (existing meta-tests; not edited)

**Interfaces:**
- Consumes: every test name of Tasks 1-6, exactly as written there.
- Produces: no code.

- [ ] **Step 1: Confirm the starting point**

Run: `grep -c "| left | — | card 03.5.4.5" docs/project/engine-test-map/test_orchestrate.md`
Expected: `66`.

- [ ] **Step 2: Add the abbreviations**

Replace

```markdown
`tests/modules/runs/application/services/test_story_preflight_service.py`.
```

(the last line of the `Abbreviations:` paragraph, right after `` `SY` is ``) with

```markdown
`tests/modules/runs/application/services/test_story_preflight_service.py`, `BX` is
`tests/modules/runs/application/logic/test_board_prefixes.py`, `MB` is
`tests/modules/runs/application/logic/test_milestone_bases.py`, `BC` is
`tests/modules/runs/application/logic/test_board_claims.py`, `MS` is
`tests/modules/runs/application/logic/test_milestone_status.py`, `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py`.
```

- [ ] **Step 3: Update Finding 6 and add Findings 23-27**

Replace

```markdown
6. `t:732` is proved here only for the payload; the board status (`milestone_status`) and the run-end comment
   (`compose_run_end`) are other cards'. Closed by card `321468e4`.
```

with

```markdown
6. `t:732` is proved here only for the payload; the board status is `milestone_status`'s
   (`MS::test_either_cancel_key_reads_as_canceled`), and the run-end comment (`compose_run_end`) is another card's.
   Closed by card `321468e4`.
```

Then, right after Finding 22 (the entry ending "resolving `--repo-dir` is the command's (Finding 18). Closed by card
`76c49443`." under "22."), add:

```markdown
23. `_local_branch_exists` is not built: the board preflight's lookup is `WorkflowSteps.ref_exists(root,
    "refs/heads/<branch>")`, whose adapter is proved over a scripted git
    (`tests/modules/workflow/application/test_check_ref.py`); that a real git answers `False` for a same-named tag or
    remote-tracking ref and fails with exit 128 outside a repository is proved by real git only in the board scenarios,
    whose replay is card `5ca8f66f`'s. Closed by card `5ca8f66f`.
24. The board preflight takes an absolute root and refuses a relative one
    (`BF::test_bad_arguments_are_refused_before_the_board_is_read`), as the milestone and story preflights do;
    resolving `--repo-dir` is the command's (Finding 18). Closed by card `76c49443`.
25. `board_prefix_of` (how `run --board` derives each milestone's prefix from `--branch-prefix` and the card) is not
    built: the preflight takes the derivation as `branch_prefix_of`, and its only caller is the command. Closed by card
    `76c49443`.
26. What a board run dispatches after its preflight (each milestone run, its `base_branch`, the order, nothing dispatched
    after a refusal) is the board run's; the `run_board` rows prove only the preflight half here. Closed by card
    `87bdacd7`.
27. `logic/` takes no callback (the `no-callbacks` guard), so the two rules that call one each come in two steps, the
    caller asking in between, as `blocker_tips` and `restricted_stories` do: `prefix_cards` lists the cards whose prefix
    is derived and `board_prefixes` checks the `(card id, prefix)` pairs; `bases_lookups` lists the integrate branches
    to look up and `milestone_bases` takes the local ones. Through `BoardPreflightService` the cards derived, the
    branches looked up, the answer and every refusal are the same; only the order differs where a call fails: every
    prefix is derived before any is checked, so a derivation that raises wins over an earlier card's blank or shared
    prefix; and every needed branch is looked up before any milestone's blockers are judged, so a lookup's
    `WorkflowStepError` wins over an earlier milestone's `MilestoneBlockersError`, and a branch two milestones need is
    looked up once, not once per milestone (`MB::test_a_branch_two_milestones_need_is_looked_up_once`,
    `BF::test_a_branch_two_milestones_need_is_looked_up_once`). None, by design.
```

- [ ] **Step 4: Add the names**

Replace

```markdown
| `_local_branch_exists` (2885), the lookup only | is a done blocker's tip a local branch | `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")`, asked by `StoryCensusService` |
```

with

```markdown
| `_local_branch_exists` (2885), the lookup only | is a done blocker's tip, or a blocker's integrate branch, a local branch | `WorkflowSteps.ref_exists(root, "refs/heads/<branch>")`, asked by `StoryCensusService` and by `BoardPreflightService` |
```

and right after the `story_census` (1832), `_story_plan` (1856) row (the last row of "Where each name went"), add:

```markdown
| `BoardStatus` (2710) | how one milestone of a board run ended | `runs/domain/models.py` |
| `board_prefixes` (2715) | each open milestone's branch prefix, then its direct blocker roots' | `runs/application/logic/board_prefixes.py`: `prefix_cards` (the cards to derive), `board_prefixes` (the derived pairs checked) (Finding 27) |
| `MilestoneBlockersError` (2766) | a milestone that would stack on two branches | `runs/domain/errors.py` |
| `milestone_bases` (2792), `_blocker_branch` (2776) | the branch each open milestone stacks on; a needed blocker's `<prefix>-integrate`, private to it | `runs/application/logic/milestone_bases.py`: `bases_lookups` (the branches to look up), `milestone_bases` (the bases, given the local ones) (Finding 27) |
| `board_claims` (2848) | every open milestone's claim keys, deduplicated | `runs/application/logic/board_claims.py` |
| `milestone_status` (2864) | a milestone run's payload read as a board status | `runs/application/logic/milestone_status.py` |
| `BoardPreflight` (2918) | what stage 1 of a board run read and decided | `runs/domain/preflight.py` |
| `preflight_board` (2941) | stage 1 of a board run: the argument checks, the board read, the refusals, the claim check | `runs/application/services/board_preflight_service.py`: `BoardPreflightService.preflight` |
```

- [ ] **Step 5: Replace the 66 rows**

Each line below replaces the existing row of `## Tests` whose first cell is the same `am` test (the existing row reads
`| left | — | card 03.5.4.5: ...`). Replace them one by one, keeping their place in the table:

```markdown
| `test_a_controlled_cancel_payload_reads_as_canceled_on_board_and_comment:732` | reshaped | `CP::test_a_cancel_payload_leads_with_the_canceled_status`, `MS::test_either_cancel_key_reads_as_canceled` | the payload is `CP`'s, the canceled board status `MS`'s; the run-end comment is card 03.5.2.1's `compose_run_end` (Finding 6) |
| `test_board_prefixes_maps_each_milestone_to_its_callers_prefix_in_order:6980` | reshaped | `BX::test_each_milestone_maps_to_its_callers_prefix_in_order` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blank_prefix:6989` | reshaped | `BX::test_a_blank_prefix_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_two_milestones_on_one_prefix:6994` | reshaped | `BX::test_two_milestones_on_one_prefix_are_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_done_blocker_root_after_the_given_milestones:7015` | reshaped | `BX::test_a_done_blocker_root_is_keyed_after_the_given_milestones` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_blocker_root_of_any_non_open_status:7034` | reshaped | `BX::test_a_blocker_root_of_any_non_open_status_is_keyed` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_never_derives_a_root_nobody_blocks_on:7045` | reshaped | `BX::test_a_root_nobody_blocks_on_is_never_derived` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_only_direct_blockers_of_the_given_milestones:7066` | reshaped | `BX::test_only_direct_blockers_are_keyed` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_ignores_a_blocker_id_that_is_not_a_root:7077` | reshaped | `BX::test_a_blocker_id_that_is_not_a_root_is_ignored` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_keys_a_blocker_named_twice_once:7087` | reshaped | `BX::test_a_blocker_named_twice_is_keyed_once` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blank_prefix_for_a_blocker_root:7107` | reshaped | `BX::test_a_blank_prefix_for_a_blocker_root_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_refuses_a_blocker_root_sharing_an_open_milestones_prefix:7118` | reshaped | `BX::test_a_blocker_root_sharing_an_open_milestones_prefix_is_refused` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_board_prefixes_with_roots_but_no_non_open_blocker_is_todays_result:7138` | reshaped | `BX::test_roots_without_a_non_open_blocker_change_nothing` | `board_prefixes(milestones, prefix_of, roots=...)` is `prefix_cards`, the derivation, then `board_prefixes` (Finding 27) |
| `test_a_blocker_keeps_its_prefix_once_done_and_milestone_bases_stacks_on_it:7153` | reshaped | `MB::test_a_blocker_keeps_its_prefix_once_done_and_its_dependent_stacks_on_it` | `cli.board_prefix_of(None)` is a prefix function that reads only the title and the id (Finding 25); the two rules are taken in their two steps (Finding 27) |
| `test_board_claims_unions_each_milestones_claims_first_occurrence_first:7170` | moved | `BC::test_each_milestones_claims_are_unioned_first_occurrence_first` |  |
| `test_board_claims_takes_each_milestones_keys_from_milestone_claims:7186` | moved | `BC::test_one_milestones_keys_are_its_milestone_claims` |  |
| `test_milestone_status_reads_a_run_milestone_payload:7206` | reshaped | `MS::test_a_milestone_payload_reads_as_its_board_status` | the paused payload's resume text is `unlit resume r` |
| `test_milestone_status_reads_either_cancel_key:7223` | moved | `MS::test_either_cancel_key_reads_as_canceled` |  |
| `test_milestone_status_never_returns_the_legacy_spelling:7227` | moved | `MS::test_the_legacy_spelling_is_never_returned` |  |
| `test_milestone_bases_puts_unblocked_open_milestones_on_the_base_branch_in_input_order:7252` | reshaped | `MB::test_unblocked_open_milestones_stack_on_the_base_in_input_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_of_no_open_milestones_is_empty:7263` | reshaped | `MB::test_no_open_milestones_give_no_bases` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_ignores_a_landed_blocker_without_checking_its_branch:7278` | reshaped | `MB::test_a_landed_blocker_is_ignored_without_a_lookup` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_one_open_blocker_without_checking_its_branch:7293` | reshaped | `MB::test_one_open_blocker_is_stacked_on_without_a_lookup` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_a_done_blocker_whose_integrate_branch_exists:7304` | reshaped | `MB::test_a_done_blocker_whose_integrate_branch_exists_is_stacked_on` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_treats_a_done_blocker_without_its_branch_as_landed:7316` | reshaped | `MB::test_a_done_blocker_without_its_branch_counts_as_landed` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_milestone_with_two_open_blockers:7328` | reshaped | `MB::test_two_open_blockers_are_refused` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_an_open_blocker_plus_a_done_blocker_with_its_branch:7345` | reshaped | `MB::test_an_open_blocker_and_a_done_one_with_its_branch_are_refused` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_on_the_one_open_blocker_when_the_others_are_satisfied:7364` | reshaped | `MB::test_the_one_open_blocker_is_stacked_on_when_the_others_are_satisfied` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_a_chain_of_open_milestones:7380` | reshaped | `MB::test_an_open_chain_stacks_each_on_the_one_before` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_stacks_a_chain_whose_head_is_done_with_its_branch:7396` | reshaped | `MB::test_a_chain_whose_head_is_done_with_its_branch_stacks_on_it` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_ignores_a_blocker_that_is_not_a_milestone:7408` | reshaped | `MB::test_a_blocker_that_is_not_a_milestone_is_ignored` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_counts_a_duplicated_blocker_once:7419` | reshaped | `MB::test_a_duplicated_blocker_counts_once` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_reads_blocker_statuses_in_any_case:7429` | reshaped | `MB::test_blocker_statuses_are_read_in_any_case` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_gives_non_open_milestones_no_key:7447` | reshaped | `MB::test_non_open_milestones_get_no_key` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_needed_blocker_with_no_prefix:7471` | reshaped | `MB::test_a_needed_blocker_with_no_prefix_is_a_value_error` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_a_blank_prefix_for_a_needed_blocker:7486` | reshaped | `MB::test_a_blank_prefix_for_a_needed_blocker_is_a_value_error` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_needs_no_prefix_for_a_landed_blocker:7498` | reshaped | `MB::test_a_landed_blocker_needs_no_prefix` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_treats_a_todo_blocker_with_nothing_open_like_done:7513` | reshaped | `MB::test_a_todo_blocker_with_nothing_open_counts_as_done` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_a_repeated_milestone_checks_its_blocker_branch_once:7525` | reshaped | `MB::test_a_repeated_milestone_looks_its_blocker_up_once` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_does_not_depend_on_input_order_for_classification:7539` | reshaped | `MB::test_classification_does_not_depend_on_input_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_refuses_the_first_offending_milestone_naming_blockers_in_blocked_by_order:7555` | reshaped | `MB::test_the_first_offending_milestone_is_refused_naming_its_blockers_in_blocked_by_order` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_milestone_bases_leaves_its_inputs_alone:7573` | reshaped | `MB::test_the_inputs_are_left_alone` | `branch_exists` is `bases_lookups` and the local set given to `milestone_bases` (Finding 27) |
| `test_run_board_refuses_bad_arguments_before_it_reads_the_board:7669` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board_seams` → the fakes, the board unread is `board.board.calls == []`; nothing dispatched is the board run's (Finding 26) |
| `test_run_board_refuses_a_blank_or_shared_branch_prefix_before_any_claim_check:7687` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | rows `an empty prefix`, `a blank prefix`, `no prefix`, `a shared prefix`; `board_seams.claims == []` → a holder on every card and the earlier refusal still raised; nothing dispatched is Finding 26 |
| `test_run_board_lets_a_milestone_cycle_propagate_before_any_claim_check:7699` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `a cycle`; `board_seams.claims == []` → a holder on every card and the cycle still raised; nothing dispatched is Finding 26 |
| `test_run_board_checks_every_open_milestones_claims_once_in_level_order:7722` | reshaped | `BF::test_the_claim_keys_are_asked_in_level_order` | `cli.refuse_claimed` recording its keys → `FakeRunRecords` holders on both milestone cards, the level-order one named; the dispatch is Finding 26 |
| `test_run_board_starts_no_milestone_when_the_upfront_claim_check_refuses:7745` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a `FakeRunRecords` holder; no milestone started is Finding 26 |
| `test_run_board_stacks_a_blocked_milestone_on_its_open_blockers_integrate_branch:7993` | reshaped | `BF::test_an_open_blockers_branch_is_stacked_on_without_a_lookup` | each milestone's `base_branch` is read from `bases`; what is dispatched with it is Finding 26 |
| `test_run_board_stacks_a_three_milestone_chain_each_on_the_one_before:8012` | reshaped | `BF::test_a_chain_listed_backwards_stacks_each_on_the_one_before` | the order is `milestones`' level order; the dispatch order is Finding 26 |
| `test_run_board_refuses_a_two_open_blocker_milestone_before_any_claim_check:8029` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `two open blockers`; a holder on every card and the refusal still raised; nothing dispatched is Finding 26 |
| `test_run_board_stacks_on_an_unlanded_done_blockers_integrate_branch_only_when_it_exists:8048` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present` | `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding 24); the lookup is `refs/heads/<branch>`; the dispatch is Finding 26 |
| `test_run_board_never_asks_git_about_a_landed_blocker:8070` | reshaped | `BF::test_a_landed_blocker_is_never_looked_up` | `board_seams.branches` → the ref scripted present; the dispatch is Finding 26 |
| `test_run_board_refuses_an_open_and_an_unlanded_blocker_with_its_branch:8083` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `an open and an unlanded blocker with its branch`; nothing dispatched is Finding 26 |
| `test_run_board_refuses_a_cycle_before_two_blockers:8101` | reshaped | `BF::test_a_cycle_is_refused_before_two_blockers` | `board_seams.claims == []` → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_refuses_a_shared_prefix_before_two_blockers:8116` | reshaped | `BF::test_a_shared_prefix_is_refused_before_two_blockers` | `board_seams.claims == []` → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_refuses_two_blockers_before_the_claims_check:8130` | reshaped | `BF::test_two_blockers_are_refused_before_the_claim_check` | `cli.refuse_claimed` raising → a holder on every card; nothing dispatched is Finding 26 |
| `test_run_board_checks_a_non_open_blocker_roots_prefix_before_any_claim_check:8147` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | row `an empty prefix for a done blocker root`; nothing dispatched is Finding 26 |
| `test_preflight_board_returns_the_state_the_engine_runs_on:8186` | reshaped | `BF::test_the_preflight_returns_the_state_the_engine_runs_on` | `runs.resolve_repo_dir(root)` → the absolute `ROOT` (Finding 24); `board_seams.claims` → no holder and the preflight answered |
| `test_preflight_board_refuses_bad_arguments_before_it_reads_the_board:8217` | reshaped | `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a zero max_concurrent`, `no base branch`, `an empty base branch`; `board.roots` failing the test → `board.board.calls == []` |
| `test_preflight_board_refuses_each_board_problem_before_the_claim_check:8262` | reshaped | `BF::test_each_board_problem_is_refused_before_the_claim_check` | rows `a cycle`, `a shared prefix`, `two open blockers`; `board_seams.claims == []` → a holder on every card and the earlier refusal still raised |
| `test_preflight_board_lets_a_claim_conflict_propagate_with_nothing_started:8274` | reshaped | `BF::test_a_live_claim_is_refused_with_one_clock_read` | `cli.refuse_claimed` raising → a `FakeRunRecords` holder; nothing started is nothing written, no refresh and one clock read |
| `test_preflight_board_lets_a_git_failure_from_the_branch_check_propagate:8291` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged` | `GitError(exit_code=128)` → a scripted `WorkflowStepError`, the same object |
| `test_preflight_board_on_a_board_with_nothing_open_skips_the_claim_check:8318` | reshaped | `BF::test_a_board_with_nothing_open_skips_the_claim_check` | the skip is a holder on every card and no `ClaimedError` |
| `test_preflight_board_never_starts_an_event_loop:8332` | reshaped | `BF::test_a_preflight_writes_nothing_and_starts_nothing` | no event loop to patch: nothing written, no refresh, the clock unread, only lookups in `steps.journal` |
| `test_local_branch_exists_answers_only_for_local_branches:8478` | reshaped | `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present`, `tests/modules/workflow/application/test_check_ref.py::test_check_ref` | the lookup asked is `refs/heads/<branch>`; row `a ref git answers exit 1 for does not exist`; a real git's tag and remote-tracking refs are Finding 23 |
| `test_local_branch_exists_propagates_a_git_error_that_is_not_an_answer:8489` | reshaped | `BF::test_a_lookup_failure_propagates_unchanged`, `tests/modules/workflow/application/test_check_ref.py::test_check_ref` | row `a broken repository is a git failure never read as absent`; a real git's exit 128 is Finding 23 |
```

- [ ] **Step 6: Add the tests no row names**

Append these rows at the end of the `## Added` table:

```markdown
| `DE::test_a_milestone_blockers_refusal_is_a_value_error_carrying_its_message` | `MilestoneBlockersError` is a `ValueError` carrying its message |
| `DP::test_a_board_preflight_is_frozen_and_equal_by_value` | `BoardPreflight` is frozen and equal by value |
| `MB::test_the_refusal_message_is_exact` | both forms of the two-blocker refusal byte for byte, the form a board scenario recorded |
| `BX::test_prefix_cards_lists_the_milestones_then_their_direct_blocker_roots_each_once` | `prefix_cards` alone: direct blocker roots once, an unknown id ignored, the inputs unchanged (Finding 27) |
| `BX::test_the_first_bad_pair_in_order_is_refused` | `board_prefixes` refuses the first bad pair in order (Finding 27) |
| `MB::test_a_branch_two_milestones_need_is_looked_up_once` | a branch two milestones need is one lookup (Finding 27) |
| `BF::test_the_prefix_function_is_asked_only_for_the_open_milestones_and_their_direct_blocker_roots` | the derivation is asked for the open milestones in level order, then their direct blocker roots, never an unrelated root |
| `BF::test_a_failing_prefix_derivation_propagates_before_any_lookup_or_claim` | a blocker root's failing derivation propagates unchanged, before any lookup or claim |
| `BF::test_a_branch_two_milestones_need_is_looked_up_once` | one lookup for a branch two milestones need, through the service (Finding 27) |
| `BF::test_a_board_that_is_down_is_refused_leaving_nothing_behind` | a board failure refuses a board run before anything |
| `BF::test_bad_arguments_are_refused_before_the_board_is_read` | rows `a negative max_concurrent`, `a relative root` (Finding 24), `max_concurrent before the base branch`, `the base branch before the root` |
| `BF::test_a_blocker_that_is_a_story_card_is_ignored` | a `blocked_by` id naming a story card stacks on the base with no lookup |
```

- [ ] **Step 7: Check nothing of this card is left**

Run: `grep -c "card 03.5.4.5" docs/project/engine-test-map/test_orchestrate.md`
Expected: `0`.
Run: `grep -c "| left | — | card 03.5.6.4" docs/project/engine-test-map/test_orchestrate.md`
Expected: the same count as before this task (those rows are not touched; check with `git diff` that no `03.5.6.4` row
changed).

- [ ] **Step 8: Run the meta-tests**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py tests/architecture/test_no_wall_clock.py`
Expected: PASS. A failure names the map line and the reference that does not resolve: fix the row to the exact test
name of Tasks 1-6.

- [ ] **Step 9: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 10: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md
git commit -m "docs(test-map): the board preflight rows, Findings 23-27"
```

---

## Self-review (done while writing; kept for the reviewer)

**Spec coverage.**

- §1 table: `BoardStatus` (Task 5), `board_prefixes` (Task 2, with `prefix_cards`), `MilestoneBlockersError` (Task 1),
  `_blocker_branch` private in `milestone_bases.py` (Task 3), `milestone_bases` (Task 3, with `bases_lookups`),
  `board_claims` (Task 4), `milestone_status` (Task 5), `_local_branch_exists` as `ref_exists(root,
  "refs/heads/<branch>")` (Task 6), `BoardPreflight` (Task 1), `preflight_board` as `BoardPreflightService.preflight`
  (Task 6).
- §2: placement by `xarch where` at each new file (Tasks 2-6); no port added; `milestone_status` only test-used, with
  the stop rule (Task 5 Step 6); contract-only docstrings with no `am` names; `MilestoneBlockersError`'s message carried
  byte for byte and asserted (`MB::test_the_refusal_message_is_exact`); nothing written, refreshed or clock-read
  (`NOTHING_BEHIND` in every `BF` refusal and success).
- §4.4: every bullet has a test in Tasks 2-5, through the two-step signatures (see "Where this plan departs from the
  spec"); "neither input is mutated" is `MB::test_the_inputs_are_left_alone` and the `prefix_cards` test; "a blocker
  cycle is not this rule's to refuse" needs no test of its own (the service's cycle tests show `board_levels` refuses
  first).
- §4.5 steps 1-10: steps 1-3 and their order (`BF::test_bad_arguments_are_refused_before_the_board_is_read`), step 4
  (`call_dirs == [ROOT]`, board down), steps 5-7 (each problem, the order tests, the derivation tests), step 8
  (`levels_payload` asserted), step 9 (claim tests, the nothing-open skip), step 10 (the success test). "Every lookup
  ... each once; an open or landed blocker is never looked up; the claim keys in level order; `bases` keyed in board
  order" are each asserted.
- §4.6: `BF::test_an_unlanded_done_blockers_branch_is_used_only_when_present` asserts `refs/heads/...`; the real-git
  half is Finding 23.
- §5: no fake changes; claim-not-reached shown by holders on every card.
- §6.1, §6.2: every listed case has a test; the `t:7153` reshape uses a title-and-id prefix function.
- §7: abbreviations, names, the `_local_branch_exists` row, 66 rows, `t:732`, Finding 6, the `t:8478`/`t:8489`
  reshapes, the Added rows, Findings 23-26 with accepted closings, and Finding 27 for the two-step rules.
- §8: `engine-deviations.md` untouched: Finding 27 is a reshape forced by a guard, not the fix of an `am` defect, and
  it is closed `None, by design`. §9: nothing out of scope is built.

**Dry run.** The code of Tasks 1-6 was applied to a scratch worktree of this branch's head while planning:
`uv run pytest -q tests/modules/runs` passed, and `uv run ruff check` and `uv run xarch check --strict` were run on it.
That run is how the `no-callbacks` finding and ruff's `PT011` (`pytest.raises(ValueError)` without `match=`) were
found and fixed in this plan.

**Placeholder scan:** none; every code step has its code, every map row its text.

**Type consistency:** `prefix_cards(milestones, roots=())`, `board_prefixes(derived)`, `bases_lookups(milestones,
prefixes)`, `milestone_bases(milestones, prefixes, local_branches, base_branch)`, `board_claims(milestones, prefixes)`,
`milestone_status(payload)`, `BoardPreflightService(records, board, steps, clock).preflight(*, root, base_branch,
branch_prefix_of, max_concurrent=1)` are used with these names and orders in every task; the map rows name exactly the
test functions of Tasks 1-6.

**Review Focus:** the five lines each have their test in the owning task (Tasks 3, 5, 6).
<!-- task-pipeline: validated -->
