# 03.5.4.4 runs: the story and the card preflight Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Bring stage 1 of a story run (`StoryPreflightService.preflight`) and of a card run
(`CardPreflightService.preflight`) into `runs`: every read and refusal each makes before anything is written, then the
records it would write; and replace this card's `left` rows of `test_orchestrate.md` and `test_cli.md`.

**Architecture:** Values go in `unlit/modules/runs/domain/` (`CardPreflight`, `ParentlessCardError`, `CARD_WORKFLOW`).
The port `RunsBoard` gains its third read, `show`, proved over `FakeRunsBoard` (no adapter). Two new services sequence
the calls: `StoryPreflightService` reuses `find_story`, `StoryCensusService.story_plan`, `RunRecords.live_claim` and
`RepositoryUpkeepService.refresh_git`, all already built; `CardPreflightService` reuses `task_branch`, `worktree_for`,
`card_claim`, `mint_run_id`. Neither service writes through any port.

**Tech Stack:** Python 3.13, pydantic (run models), dataclasses, pytest, ruff, `xarch` (architecture checks), `uv`.

**Spec:** `docs/superpowers/specs/03-5-4-4-runs-the-story-8d0b27ae.md`, reproduced verbatim in "The spec" below, before
Task 1. Executors read both.

## Global Constraints

- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- No `#` comments in `unlit/` or `tests/`; tool directives (`# noqa`, `# type: ignore[...]`) stay.
- Docstrings state the contract only: no `am`, no history, no card ids, no comparison with `am`.
- `runs` imports nothing from `runstore`, `workflow`, `board` or `harness` in `unlit/` (tests' fakes may).
- Services may not call `Path.resolve`, `.expanduser()`, `os.getcwd`, `Path.cwd`, `.absolute()`; both services take an
  absolute `root` and refuse a relative one with `ValueError(f"preflight needs an absolute root, got {root!r}")` before
  anything is read.
- Neither service writes through any port. The story preflight's only side effect is `refresh_git`, once, after every
  refusal; the card preflight has none (no git at all).
- Only the injected `kernel.time.Clock` (`FakeClock` in tests, `clock.reads` counted); no wall clock in any test.
- Tests: integration tests use fakes only from `tests/fakes/`, import test helpers only from `tests/modules/runs/`
  (`board_seeds.py`, `builders.py`); unit tests import no fakes; nothing skipped or xfailed; no private names.
- `tests/scenario/` is frozen; `/home/mtts/Code/agent-manager-pin` is read, never edited.
- Never loosen the profile (`architecture/unlit/unlit.yaml`), a guard, a gate or an existing test.
- The parentless refusal text, verbatim: `card {card.id} ({card.title!r}) has no parent card; `run --card` drives a
  subtask of a story, and the story is what every run record is keyed by`.
- `CARD_WORKFLOW = "task"`, docstring "The `workflow` of a card run's `Run` row."
- `RunsBoard.show` docstring: "The card `card_id` as the board shows it, without its children; an unknown id is a
  `BoardError`." The `RunsBoard` class docstring's first line becomes "The board `runs` reads its milestones and cards
  from."
- `engine-deviations.md` is not touched (spec §8: no deviation).
- Never run `git stash` bare; never `pkill`/`killall`; stop a stuck test with `timeout 300 uv run pytest ...`.

## Review Focus

The input classes the spec implies that no `am` row exercises, most likely to bite first. Each has its test in the
task named.

1. **A sibling story's live claims** (its cards, the integration branch) must not refuse a story run: only the story
   run's own keys count. Test: `SY::test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story` (Task 3).
2. **A story needle typed in another case or with spaces around it** (`"  COLS  "`, `"story 1: COLS"`) selects the
   same story as the exact title. Test: `SY::test_a_story_selected_by_its_title_is_the_same_story` (Task 3, rows).
3. **A card under a root card** (a story-level `run --card`) is not refused: its story row is keyed by that root card.
   Test: `CF::test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` (Task 5).
4. **A card whose title gives no slug** (`"!!!"`) runs on `<prefix>/task-<short id>`, its worktree under it. Test:
   `CF::test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch` (Task 5).
5. **A card whose parent id is empty, or names a card the board no longer has**: the empty one is
   `ParentlessCardError`, the dangling one the board's `BoardError`; either leaves nothing written and the clock unread.
   Tests: `CF::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read` (row `a card whose parent id
   is empty`), `CF::test_a_board_refusal_leaves_nothing_behind` (row `a parent the board does not know`) (Task 5).

## Notes checked while planning

- `uv run xarch where` was run for `story_preflight_service.py` and `test_card_preflight_service.py`: the answers match
  spec §3 (services: integration tier, `tests/modules/runs/application/services/`; test code from `tests/modules/runs/`
  only, fakes from `tests/fakes/`).
- A trial of the story service exactly as Task 3 writes it, beside `CardPreflight` as Task 1 writes it, gave
  `xarch check --strict` no `no-duplicates` and no `no-twins` finding (only the expected "no integration test reaches
  it", which Task 3's test closes). So spec §10's helper extraction is not planned. If a later `xarch check --strict`
  does report `no-duplicates` or `no-twins` on these files, stop and report it: do not reshape `MilestonePreflight`,
  do not loosen the guard.
- `FakeBoardPort.show` of an unknown id raises `BoardError(f"no card, issue, or document with id {card_id}",
  error_type="CardNotFoundError")` (its `tree` says `no card with id ...`). `FakeBoardPort.calls` holds `(name, held)`
  pairs; `writes` holds each write.
- `board_seeds.seed_story(board, milestone, n, subtasks=k)` makes story `a_plan_id(n)` titled `Story {n}` and subtasks
  `a_plan_id(10 * n + k)` titled `Story {n} subtask {k}`, each blocked by the previous. `a_plan_id(n)` is
  `f"{n:08x}-0000-4000-8000-000000000000"`, so its short id is `f"{n:08x}"`. Never seed `n` and `10 * n + k` that
  collide (no story `11` beside story `1`).
- The fake board derives `blocked` for a `todo` card whose blocker is unknown or not released; `done`, `merged`,
  `canceled`, `archived` (exact case) release, and so does a card whose children are all released.

## File map

| File | What changes | Task |
|---|---|---|
| `unlit/modules/runs/domain/resume.py` | add `CARD_WORKFLOW` | 1 |
| `unlit/modules/runs/domain/errors.py` | append `ParentlessCardError` | 1 |
| `unlit/modules/runs/domain/preflight.py` | add `CardPreflight` after `MilestonePreflight` | 1 |
| `tests/modules/runs/domain/test_errors.py` | one test | 1 |
| `tests/modules/runs/domain/test_preflight.py` | one test | 1 |
| `unlit/modules/runs/application/ports/runs_board.py` | add `show` after `tree`; widen the class docstring | 2 |
| `tests/fakes/fake_runs_board.py` | add `show` after `tree` | 2 |
| `tests/modules/runs/application/ports/test_runs_board.py` | two tests; two rows of the existing table | 2 |
| `unlit/modules/runs/application/services/story_preflight_service.py` | new | 3 |
| `tests/modules/runs/application/services/test_story_preflight_service.py` | new (Task 3), extended (Task 4) | 3, 4 |
| `unlit/modules/runs/application/services/card_preflight_service.py` | new | 5 |
| `tests/modules/runs/application/services/test_card_preflight_service.py` | new | 5 |
| `docs/project/engine-test-map/test_orchestrate.md` | `SY` rows, Findings 21-22, names, `## Added` | 6 |
| `docs/project/engine-test-map/test_cli.md` | `CF`/`RB`/`DE`/`DP` rows, Findings 32-35, names, `## Added` | 6 |

## The spec (verbatim, headings shifted two levels)

### 03.5.4.4 runs: the story and the card preflight

Card `8d0b27ae`, story S4 ("Planning and preflight") of milestone 5, after card `977475a8` (the milestone preflight,
done). Parent design: `docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited as **M5**), and the
phase design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited as **P3**), sections 5, 6 and 7. The
sibling spec `docs/superpowers/specs/03-5-4-3-runs-the-977475a8.md` (cited as **S43**) built everything this card stands
on. Source: `am` at `74cc2a0`, `/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py` l. 1889-1975
(`preflight_story`) and `cli.py` l. 926-1150 (`_run_is_live_error`, `_claimed_error`, `refuse_claimed`, `run_lease`,
`card_outcome_comment`, `CardPreflight`, `preflight_card`), with `cli.py` l. 112-120 (`ParentlessCardError`) and l. 719
(`WORKFLOW_NAME = "task"`); tests `tests/test_orchestrate.py` and `tests/test_cli.py` (read only, never imported).
`orch:N` is a line of that `orchestrate.py`, `cli:N` of that `cli.py`, `t:N` the line of a `def test_` in
`test_orchestrate.py`, `c:N` in `test_cli.py`.

#### 1. Goal

Bring over stage 1 of a story run (`preflight_story`) and of a card run (`preflight_card`): every read and every refusal
each makes before anything is written, then the records it would write. Replace this card's `left` rows of
`docs/project/engine-test-map/test_orchestrate.md` (29 `preflight_story` rows, the two `SN` notes) and its write rows
of `docs/project/engine-test-map/test_cli.md`.

| `am` name | What it is | `unlit` place |
|---|---|---|
| `preflight_story` (`orch:1889`) | stage 1 of a story run, answering a `MilestonePreflight` | `services/story_preflight_service.py`: `StoryPreflightService.preflight` |
| `CardPreflight` (`cli:1024`) | what stage 1 of a card run read and decided | `runs/domain/preflight.py`: `CardPreflight` |
| `preflight_card` (`cli:1063`) | stage 1 of `run --card` | `services/card_preflight_service.py`: `CardPreflightService.preflight` |
| `ParentlessCardError` (`cli:112`) | a card run of a card with no parent | `runs/domain/errors.py`: `ParentlessCardError` |
| `WORKFLOW_NAME` (`cli:719`) | the `workflow` of a card run's `Run` row, `"task"` | `runs/domain/resume.py`: `CARD_WORKFLOW` |
| `board.show` (as `preflight_card` calls it) | one card read | `RunsBoard.show` (new method) |
| `refuse_claimed`, `_claimed_error` (`cli:935-979`) | the read-only claim refusal | already built (S43 §1): `RunRecords.live_claim` + `ClaimedError`; not a function of its own |
| `run_lease`, `_run_is_live_error`, `RunIsLiveError` | the lease taken around a run | **not built here** (§9, Finding C2) |
| `card_outcome_comment` (`cli:~1000`) | the one board comment a card walk leaves | **not built here** (§9, Finding C3) |

`logic/` is `unlit/modules/runs/application/logic/`, `services/` is `unlit/modules/runs/application/services/`,
`ports/` is `unlit/modules/runs/application/ports/` throughout.

#### 2. Inherited constraints

- **Placement by the profile** (M5 §3 l. 56-60): pure rules in `domain/` or `application/logic/`; the sequences that
  call ports are services (M5 §3 l. 81-84). `uv run xarch where` was run for the new files; §3 gives the answers.
  Services may not call `Path.resolve`, `.expanduser()`, `os.getcwd` (`xarch where`): `am`'s `resolve_repo_dir` cannot
  run in either service. Both take an absolute `root` already resolved, as `MilestonePreflightService` does (S43 §2;
  `test_orchestrate.md` Finding 18), and refuse a relative one with `ValueError` before anything is read.
- **Ports named for what `runs` needs** (M5 §3 l. 61-78): `RunsBoard` is "the six board operations ... over the `board`
  module's controller" (l. 71-73); this card adds its third read, `show`. `RunRecords` holds leases (l. 64-66), but no
  lease operation exists on it yet.
- **A port (or port method) lands in the card whose own code first uses it** (M5 §3 l. 79-80; the card's rules).
  `RunsBoard.show` lands here: `CardPreflightService` uses it. No lease method is added: nothing in this card takes a
  lease (§9).
- **No adapter is written** (M5 §3 l. 89-91; S8 l. 191): `RunsBoard.show` gets a fake and a conformance test, not an
  adapter (Finding C4), as `roots` and `tree` did (`test_orchestrate.md` Finding 16).
- **Other modules only through their `contract/`** (M5 §3 l. 62-63; P3 §6). `runs` imports nothing from `runstore`,
  `workflow`, `board` or `harness` in `unlit/`.
- **A move reshapes layout, never behaviour** (M5 §3 l. 83-84; Call 8, l. 218-219), except an obvious defect, fixed and
  recorded in `docs/project/engine-deviations.md` (`CLAUDE.md`). This card finds none to fix (§8).
- **The engine speaks as `unlit`** (P3 §5; M5 §4 l. 95-97): the only refusal text this card writes, the parentless
  card's, has no `am`, `brd` or `AM_` word, so it is carried verbatim. The claim refusal's `unlit pause` is already
  `ClaimedError`'s.
- **The store is never opened by stage 1** (`orch:1919-1922`, `cli:1104-1106`): neither service writes through any port.
  The story preflight's only side effect is `refresh_git`, once, after every refusal; the card preflight has none.
- **Tests** (M5 §6 l. 124-135; `docs/project/testing.md`): each in the tier its folder gives it and in that tier's shape;
  fakes only from `tests/fakes/`; no private names; nothing skipped or xfailed; no wall clock (an injected
  `kernel.time.Clock`, `FakeClock` in the tests, `clock.reads` counted). The `brd` tier of `am` does not exist: its tests
  run against `FakeBoardPort` behind `FakeRunsBoard` (M5 §6 l. 134-135).
- **The test map** (M5 §6 l. 129-132): this card replaces its rows of `test_orchestrate.md` and adds/replaces the write
  rows of `test_cli.md` it owns; every Findings entry ends with a closing the meta-test accepts.
- **Project rules** (`CLAUDE.md`): no `#` comments; contract-only docstrings (no `am`, no history, no card ids);
  never loosen a guard, gate or test; nothing under `tests/scenario/` changes; the `am` pin is read, never edited.
- **Gates**: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of the card.

#### 3. Placement (checked with `uv run xarch where`)

| File | Part | Test (tier) |
|---|---|---|
| `unlit/modules/runs/domain/preflight.py` (add `CardPreflight`) | `domain/` | `tests/modules/runs/domain/test_preflight.py` (unit) |
| `unlit/modules/runs/domain/errors.py` (add `ParentlessCardError`) | `domain/` | `tests/modules/runs/domain/test_errors.py` (unit) |
| `unlit/modules/runs/domain/resume.py` (add `CARD_WORKFLOW`) | `domain/` | through the card preflight tests |
| `unlit/modules/runs/application/ports/runs_board.py` (add `show`) | `application/ports/` | `tests/modules/runs/application/ports/test_runs_board.py` (integration) |
| `unlit/modules/runs/application/services/story_preflight_service.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_story_preflight_service.py` (integration) |
| `unlit/modules/runs/application/services/card_preflight_service.py` (new) | `application/services/` | `tests/modules/runs/application/services/test_card_preflight_service.py` (integration) |
| `tests/fakes/fake_runs_board.py` (add `show`) | fakes | through `test_runs_board.py` |
| `docs/project/engine-test-map/test_orchestrate.md`, `docs/project/engine-test-map/test_cli.md` | docs | the three meta-tests |

The executor runs `uv run xarch where <path>` once more for each new file before creating it and follows its answer if
it differs from this table. Imports allowed: services their own `application/services/`, `application/logic/`,
`domain/`, `application/ports/`, `contract/`, `kernel/`; `domain/` its own `domain/`, `kernel/`, `pydantic`. Unit tests
may not import fakes; integration tests may.

#### 4. Observable behaviour

##### 4.1 Values

- `CARD_WORKFLOW = "task"` in `runs/domain/resume.py`, beside `MILESTONE_WORKFLOW`, with the docstring "The `workflow`
  of a card run's `Run` row."
- `CardPreflight` in `runs/domain/preflight.py`, frozen dataclass, after `MilestonePreflight`: what stage 1 of a card
  run read and decided, everything the recorded stage and the engine read afterwards. Fields, in this order:
  `root: Path`, `card: Card`, `parent: Card` (both `runs`' `Card` of `domain/published.py`), `branch: str`,
  `worktree: Path`, `base_branch: str`, `claims: list[str]`, `run_id: str`, `run_record: Run`, `story: StoryRun`,
  `subtask: SubtaskRun`. Equal by value. The three records are the `started` rows the recorded stage writes.

##### 4.2 `ParentlessCardError` (`runs/domain/errors.py`, appended)

`ParentlessCardError(RuntimeError)`: a card run asked for a card with no parent card. No custom `__init__`; the message
is the caller's. Docstring (contract only): "A card run was asked for a card that has no parent card: every run record
is keyed by the story the card sits under, so nothing was read further or written." The class name is kept because
the envelope's `type` is the class name (`test_cli.md` Finding 13).

##### 4.3 `RunsBoard.show` (`ports/runs_board.py`, after `tree`)

```python
def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
    """The card `card_id` as the board shows it, without its children; an unknown id is a `BoardError`."""
```

`Card` is `runs`' own (`runs/domain/published.py`). The class docstring is widened to name all three reads ("The board
`runs` reads its milestones and cards from.").

##### 4.4 `StoryPreflightService` (`services/story_preflight_service.py`)

```python
class StoryPreflightService:
    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        clock: Clock,
        upkeep: RepositoryUpkeepService,
        stories: StoryCensusService,
    ) -> None: ...

    def preflight(
        self,
        story: str,
        *,
        root: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> MilestonePreflight: ...
```

A fresh run only (a resumed story run is `MilestonePreflightService`'s, S43 §4.8 step 5). In this order; an earlier
refusal wins, and every refusal before step 7 leaves nothing behind: no git refresh, nothing written through any port,
and the clock unread (except `ClaimedError`, which reads it once for the heartbeat age):

1. `root` relative → `ValueError(f"preflight needs an absolute root, got {root!r}")`. Nothing is read.
2. `roots = board.roots(repo_dir=root)` (`BoardError` propagates).
3. `match = find_story(roots, story)`: `StoryNotFoundError` for no story, an ambiguous needle, or a needle naming a
   milestone or a subtask (`find_story`'s texts: `ambiguous story`, `is a milestone, not a story`, `is a subtask, not a
   story`).
4. `tree = board.tree(match.milestone.id, repo_dir=root)` (`BoardError`).
5. `plan, levels, tips, keys = stories.story_plan(tree, match.story, root=root, base_branch=base_branch,
   branch_prefix=branch_prefix)`. So, through `StoryCensusService` (S43 §4.7): `CensusOrderError` or
   `DependencyCycleError` for a blocker cycle anywhere in the milestone, even one the story is not part of;
   `StoryBlockedError` naming every open direct blocker, in census order, before any branch lookup and before the
   claims; a `WorkflowStepError` from a tip lookup (`ref_exists`) propagates, never read as "absent". A story the census
   dropped (out of play) gives an empty plan; a finished story, or one with no remaining subtask, gives a plan with no
   wave, is never refused for an open blocker, and asks no branch. Neither is an error.
6. `holder = records.live_claim(keys, excluding=None)`; a holder → `ClaimedError(holder, clock.now())`. `keys` are
   `story_claims(tree.id, selected, branch_prefix)`: never the integration branch.
7. `upkeep.refresh_git(root)` exactly once: the first side effect. `RepositoryBusyError` and `WorkflowStepError`
   propagate with the clock unread and nothing built.
8. `started_at = clock.now()` (the one read on success); `run_id = mint_run_id(match.story.id, started_at)`;
   `run_record = Run(id=run_id, workflow=MILESTONE_WORKFLOW, repo_dir=root, base_branch=base_branch,
   branch_prefix=branch_prefix, status="started", started_at=started_at, config=RunConfig(max_concurrent_stories=1,
   story_id=match.story.id, verify=list(commands), allow_no_verification=allow_no_verification, launcher="direct" if
   launcher is None else launcher, isolation_warning=isolation_warning, harness_timeout=harness_timeout,
   harness_timeouts=dict(harness_timeouts or {})), milestone_id=match.milestone.id)`.
9. Answer `MilestonePreflight(root=root, resumed=None, milestone_card=match.milestone, plan=plan, levels=levels,
   tips=tips, keys=keys, base_branch=base_branch, branch_prefix=branch_prefix, max_concurrent=1, run_id=run_id,
   run_record=run_record)`. There is no `drive` (Finding O1).

So, observably: the plan holds the selected story last, preceded only by the done blockers whose tip branch is local
(each with `blocked_by=[]`), and the selected story's `blocked_by` names exactly those, in census order; sibling
stories not among them are absent from `plan`, `levels` and `tips`; `tips` names only the selected story; `levels` is
`[]` when the story has nothing to run. With no kept blocker the story roots on `base_branch`; with one, on its tip;
with two or more, on the merged base `base_branch_name(branch_prefix, selected)` (the geometry of
`logic/stack_geometry.py`, already built). `plan` equals `StoryCensusService.story_census(tree, story, ...)` for the
same inputs.

##### 4.5 `CardPreflightService` (`services/card_preflight_service.py`)

```python
class CardPreflightService:
    def __init__(self, records: RunRecords, board: RunsBoard, clock: Clock) -> None: ...

    def preflight(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> CardPreflight: ...
```

In this order; every refusal leaves nothing behind (nothing written, no git at all on any path, the clock unread except
`ClaimedError`'s one read):

1. `root` relative → `ValueError(f"preflight needs an absolute root, got {root!r}")`. Nothing is read.
2. `card = board.show(card_id, repo_dir=root)` (`BoardError` for an unknown card).
3. `card.parent_id` empty or `None` → `ParentlessCardError(f"card {card.id} ({card.title!r}) has no parent card; `run
   --card` drives a subtask of a story, and the story is what every run record is keyed by")`. The parent is not read.
4. `parent = board.show(card.parent_id, repo_dir=root)` (`BoardError`).
5. `branch = task_branch(branch_prefix, card)`; `worktree = worktree_for(root, branch)`;
   `claims = [card_claim(card.id)]`.
6. `holder = records.live_claim(claims, excluding=None)`; a holder → `ClaimedError(holder, clock.now())`.
7. `started_at = clock.now()`; `run_id = mint_run_id(card.id, started_at)`.
8. Answer `CardPreflight(root, card, parent, branch, worktree, base_branch, claims, run_id,
   run_record=Run(id=run_id, workflow=CARD_WORKFLOW, repo_dir=root, base_branch=base_branch,
   branch_prefix=branch_prefix, status="started", started_at=started_at, config=RunConfig(verify=list(commands),
   allow_no_verification=allow_no_verification, launcher="direct" if launcher is None else launcher,
   isolation_warning=isolation_warning, harness_timeout=harness_timeout, harness_timeouts=dict(harness_timeouts or
   {}))), story=StoryRun(card_id=parent.id, title=parent.title, level=0, status="started", tip_branch=branch),
   subtask=SubtaskRun(card_id=card.id, branch=branch, base_branch=base_branch, status="started",
   worktree_path=worktree))`. `run_record.milestone_id` is `None`; `config.max_concurrent_stories` and `story_id` keep
   `RunConfig`'s defaults (so an omitted launcher, suite and timeouts give exactly `RunConfig()`).

The card preflight does not refresh git, read the card's tree or check the card's kind: a card whose parent is a root
card is carried as `am` carries it (Review focus, §6.3).

#### 5. Fakes

- `FakeRunsBoard.show(card_id, *, repo_dir=None) -> Card`: `self.refuse(card_id)` first (so `down` and `failing` raise
  before `board` is reached), then `self.board.show(card_id, repo_dir=repo_dir)` turned into `runs`' `Card` by
  `Card.model_validate(found.model_dump())`, `workflow`'s `BoardError` re-raised as `runs`' with the same `message` and
  `error_type`, as `tree` does. The class docstring's "a `tree` of a card in `failing`" becomes "a `tree` or `show` of a
  card in `failing`".
- `FakeRunRecords`, `FakeWorkflowSteps`, `FakeClock` are used as they are (`claims=`, `refs=`, `journal`, `reads`).

#### 6. Tests

Abbreviations as the maps will define them. `test_orchestrate.md`: `SY` is
`tests/modules/runs/application/services/test_story_preflight_service.py`. `test_cli.md`: `CF` is
`tests/modules/runs/application/services/test_card_preflight_service.py`, `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`, `DE` is `tests/modules/runs/domain/test_errors.py`, `DP` is
`tests/modules/runs/domain/test_preflight.py` (check each two-letter alias is not already defined in that map; both
are free today).

Integration tests seed a `FakeBoardPort` with `board_seeds.py` (`seed_milestone`, `seed_story`, `branch_of`, `PREFIX`,
`MILESTONE`), behind `FakeRunsBoard`, and use `FakeRunRecords(claims=...)`, `FakeWorkflowSteps(refs=...)` and
`FakeClock`, in the `Rig` shape of `test_milestone_preflight_service.py` (a module-level dataclass and factory per test
file; nothing imported from another test file except `board_seeds` and `builders`). "Nothing behind" means
`steps.journal` holds no `refresh_repository`, `records.journal == []`, `clock.reads == 0` (or `1` for `ClaimedError`).

##### 6.1 Unit

- `DE`: `ParentlessCardError` is a `RuntimeError` whose `str` is the message given.
- `DP`: a `CardPreflight` is frozen and equal by value (one test, as for `MilestonePreflight`).

##### 6.2 Integration: ports

- `RB`: `show` answers `runs`' `Card` (type checked) with `parent_id`, `status`, `blocked_by`; an unknown id is
  `BoardError` with the board's message and `error_type="CardNotFoundError"`; `down` and a `failing` card refuse
  `show` before the board is called (`board.calls` unchanged), added as rows of the existing parametrized table.

##### 6.3 Integration: `SY` (one test per `am` row of §7.1 unless the row says it shares)

- by exact id: `root`, `resumed is None`, `milestone_card.id`, `plan.milestone_title`, `plan.stories[-1].id`,
  `run_id == mint_run_id(story, NOW)`, the record's id, status `started`, `workflow == MILESTONE_WORKFLOW`,
  `started_at == NOW`, `repo_dir`, `milestone_id`, `config.story_id`, `config.max_concurrent_stories == 1`, base and
  prefix on the record and on the preflight, `max_concurrent == 1`;
- by a title piece (`"cols"`-style substring) selects the same story;
- a needle that is not one story (parametrized: ambiguous, a milestone id, a subtask id) → `StoryNotFoundError` with
  the matching text, nothing behind;
- a blocker cycle elsewhere in the milestone → refused (`CensusOrderError` through the board, as for `PF`), nothing
  behind;
- the suite and opt-out recorded; omitted, `config == RunConfig(max_concurrent_stories=1, story_id=story)`;
- the launcher and its warning recorded; omitted, the same default config;
- the harness timeouts recorded; omitted, `None` and `{}`;
- the plan, levels and tips restricted to the selected story (siblings absent; one wave of the story with its two
  subtasks remaining; `tips == [{"story": story, "tip": branch_of(last subtask)}]`);
- no blockers: the first subtask's base is `base_branch`, the second's the first's branch (`levels[0][0].bases`);
- a finished story (parametrized `done/done`, `merged/merged`, `todo/done`): `levels == []`, the story in the plan,
  `keys == [card:milestone, card:story]`;
- an out-of-play story (`canceled`, `archived`): empty plan, levels and tips, keys the milestone and story cards,
  `story_id` still recorded;
- the keys are `story_claims(...)`, listed explicitly, and no `branch:<prefix>-integrate`;
- a live claim on the milestone card, a subtask card or a subtask branch (parametrized) → `ClaimedError` with that
  `key` and the holder's `run_id`, nothing behind but one clock read;
- the order: the claims are read before the one `refresh_repository`, and the record is built after it (the journal of
  the fakes, `clock.reads == 1`); a `RepositoryBusyError`/`WorkflowStepError` from the refresh propagates with
  `clock.reads == 0`;
- a board that is down → `BoardError`, nothing behind;
- a relative root → `ValueError`, the board not called;
- the blocker rules end to end (each its own test, the lookups read from `steps.journal`'s `ref_exists` entries):
  a done blocker's tip present roots the story on it, only the direct blocker asked; two done blockers with tips root
  on the merged base, `selected.blocked_by` in census order; a tip absent drops the blocker (root on base, one lookup);
  a `merged` blocker dropped with no lookup; only kept blockers count toward a merged base (two done, one tip: root on
  the kept tip, both asked); an out-of-play blocker ignored, no lookup; an open blocker (`todo`, `started`) refused
  with `StoryBlockedError` (`story_id`, `blockers`, the `"<title>" (<id>)` text, ends `run them first, or run the
  milestone`), no lookup, no claim read (`FakeRunRecords` sees no `live_claim`: assert by giving it a holder for every
  key and still getting `StoryBlockedError`), nothing behind; a blocker the board derives as `blocked` refused, only the
  direct one named; two open blockers both named in census order and a done one beside them not looked up; a blocker
  outside the milestone ignored, no lookup; a story with nothing to run not refused for an open blocker, no lookup; a
  blocker listed twice counted once; `Done` kept and `MERGED` dropped unasked (case-insensitive); a done blocker with
  no subtasks dropped unasked; a `WorkflowStepError` from the tip lookup propagates, nothing behind; only direct
  blockers judged (a done blocker itself blocked by an open story still roots the story on its tip);
  the "root" of a story is read with `story_root` of `logic/stack_geometry.py` (or the `bases` of `levels`), not a
  private helper;
- `plan` equals `StoryCensusService(steps).story_census(tree, story_card, root=..., branch_prefix=...)` for a story on a
  done blocker's tip, and for an out-of-play story (closes the two `SN` notes).

##### 6.4 Integration: `CF`

- returns the run it would record and writes nothing: `root`, `card.id`, `parent.id`, `branch == task_branch(PREFIX,
  card)`, `worktree == worktree_for(ROOT, branch)`, `base_branch`, `claims == ["card:<id>"]`, `run_id ==
  mint_run_id(card, NOW)`, the record (id, `started`, `workflow == "task"`, `started_at`, base, prefix,
  `milestone_id is None`), `story` (`card_id` the parent, `title`, `level 0`, `started`, `tip_branch == branch`),
  `subtask` (`card_id`, `started`, `branch`, `base_branch`, `worktree_path`), `records.journal == []`,
  `clock.reads == 1`, and the board saw only reads (`board.board.writes == []`);
- a parentless card → `ParentlessCardError` with the exact text, the parent not read (`board.board.calls` has one
  `show`), `clock.reads == 0`;
- a card another live run claims → `ClaimedError` (`key`, `run_id`), `records.journal == []`, `clock.reads == 1`
  (`live_claim` is asked with `excluding=None`: a card run is never a resume);
- the suite and opt-out recorded; omitted, `[]` and `False`;
- the launcher and its warning: `direct` + warning, `unshare` alone, omitted → `RunConfig()` exactly;
- the harness timeouts: recorded; omitted, `None` and `{}`;
- an unknown card id → `BoardError`, nothing behind; a parent id the board does not know → `BoardError`, clock unread;
- a relative root → `ValueError`, the board not called;
- `base_branch` omitted is `master` on the record, the subtask and the preflight;
- Review focus: a card whose parent is a root card (a story-level card run) is not refused and keys the story row by
  that parent; a title with no slug gives `<prefix>/task-<short id>` as the branch.

#### 7. The test maps

##### 7.1 `docs/project/engine-test-map/test_orchestrate.md`

Add `SY` to the abbreviations; add to "Where each name went" `preflight_story` → `StoryPreflightService.preflight`.
Replace the 29 `left | card 03.5.4.4` rows (`t:8715`, `t:8747`, `t:8873`, `t:8967`, `t:8991`, `t:9007`, `t:9034`,
`t:9053`, `t:9072`, `t:9093`, `t:9113`, `t:9136`, `t:9169`, `t:9193`, `t:9224`, `t:9245`, `t:9263`, `t:9280`, `t:9300`,
`t:9316`, `t:9343`, `t:9363`, `t:9388`, `t:9409`, `t:9432`, `t:9450`, `t:9473`, `t:9490`, `t:9516`) each with the `SY`
test of §6.3 that proves it: `moved`, or `reshaped` with a note where the shape changed (`_branches` monkeypatching →
`refs` on `FakeWorkflowSteps`; `_plant_lease` → `FakeRunRecords(claims=...)`; `_run_dirs() == []` →
`records.journal == []`; `t:8715`/`t:8967`'s `drive` → Finding O1; `t:9169`'s spied `refuse_claimed` → the fakes'
journals; `t:9136`'s `_claim_rows` → `FakeRunRecords` keeps its holders, liveness is the adapter's, Finding 15).
Replace `t:11064` (`left | card 03.5.8.4`) with the `SY` harness-timeouts test (`moved`). Rows `t:10798`, `t:10824`:
keep their `SN` test and add the `SY` equality test, dropping "card 03.5.4.4's to assert when it lands". Add the `SY`
tests no row names (board down, relative root, refresh failure) to `## Added`.

New Findings, numbered after the last one present (21 and on today; call them O1, O2 here):

- O1. `preflight_story`'s `driver` and the preflight's `drive` are not built, for Finding 14's reason. Closed by card
  `75120e02`.
- O2. The story preflight takes an absolute root and refuses a relative one, as the milestone preflight does; resolving
  `--repo-dir` is the command's (Finding 18). Closed by card `76c49443`.

##### 7.2 `docs/project/engine-test-map/test_cli.md`

Add `CF`, `RB`, `DE`, `DP` to the abbreviations of the `## Tests` section (they are not defined in this map today), and
to "Where each name went": `preflight_card` → `CardPreflightService.preflight`, `CardPreflight` →
`runs/domain/preflight.py`, `ParentlessCardError` → `runs/domain/errors.py`, `WORKFLOW_NAME` → `CARD_WORKFLOW`,
`refuse_claimed` → `RunRecords.live_claim` + `ClaimedError`. Rows:

| `am` row | verdict | `unlit` test(s) | note |
|---|---|---|---|
| `c:11460` | reshaped | `DE::` the existing `ClaimedError` wording test, `CF::` the claim refusal | the liveness of the holder is the adapter's (Finding C1) |
| `c:11481`, `c:11495` | left | — | card `67fd98f3`: liveness, own-run exclusion over real rows and "no project row created" are the `RunRecords` adapter's (Finding C1) |
| `c:11529`, `c:11558`, `c:11578` | left | — | card `0a562e16`: `run_lease` and `RunIsLiveError` (Finding C2) |
| `c:12137`-`c:12233` (6 rows) | left | — | card `0a562e16`: `card_outcome_comment` and the card run (Finding C3) |
| `c:13845` | reshaped | `CF::` parentless | "no run directory" is `records.journal == []` |
| `c:13857` | reshaped | `CF::` claimed | the held claim is the fake's |
| `c:13879`, `c:13916`, `c:13937` | moved / reshaped | `CF::` one each | `fake_board.writes == []` is `board.board.writes == []` |
| `c:17646` | moved | `CF::` harness timeouts | |
| `c:13966`, `c:13993`, `c:17678` | left | — | the entry points that hand their flags to the preflight: card `0a562e16` (run) and card 03.5.7.1 (detach) |

Add to `## Added` (create the section if the map has none) the `CF`, `RB`, `DE`, `DP` tests no row names.

New Findings, numbered after the last present (32 and on today; C1-C4 here):

- C1. `refuse_claimed` is not a function: its read is `RunRecords.live_claim`, whose fake counts every holder live; the
  liveness judgement, the exclusion of the run's own rows over real rows, and creating no project row are the adapter's.
  Closed by card `67fd98f3`.
- C2. `run_lease` and `RunIsLiveError` are not built: no lease operation exists on `RunRecords`, and the dead-code guard
  refuses a port method no application file uses. The card run, the first code to take a lease, adds both, with
  `RunIsLiveError`'s text naming `unlit status`. Closed by card `0a562e16`.
- C3. `card_outcome_comment` is not built: the comment composers (card `96279f00`) are not in this card's base, and its
  only caller is the card run. Its relaunch text becomes `unlit run --card <id>`. Closed by card `0a562e16`.
- C4. `RunsBoard.show` has a fake and no adapter; card `bf93cdf1`'s `runs_board.py`, `fake_runs_board.py` and
  `test_runs_board.py` merge with this card's `show` as a union (`test_orchestrate.md` Finding 17). Closed by card
  `67fd98f3`.

#### 8. Deviations

None. Both services refuse a relative root up front instead of resolving it: that is the cut Finding 18 already made
for the milestone preflight, recorded as O2, not a behaviour change a recording can see (the command resolves first).
`engine-deviations.md` is not touched.

#### 9. Out of scope

- `run_lease`, `RunIsLiveError`, a lease method on `RunRecords`, and `card_outcome_comment` (card `0a562e16`, the card
  run, Findings C2, C3). If the maintainer wants them here, stop and say so: the dead-code guard refuses a lease port
  with no user in this card.
- `drive`/`driver` on the story preflight (card `75120e02`, Finding O1).
- The story run and card run themselves, the recorded stage, `take_lease`, the claim take-over (cards `0a562e16`,
  `75120e02`).
- `run_story`, `run_card`, the detach paths and the flags they pass (cards `0a562e16`, `75120e02`, 03.5.7.1,
  `6770729a`); the harness-timeout parsing rows of `test_cli.md` (`c:17572`-`c:17632`).
- The board preflight (card `321468e4`).
- Any adapter, any change to `runstore`, `board`, `workflow`, `harness` or `unlit/bootstrap/` (card `67fd98f3`);
  `runs/application/controller.py` and `runs/contract/` stay as they are.
- Rows of other cards in either map.

#### 10. Risks the plan must carry

- **The union merge with `bf93cdf1`**: `runs_board.py`, `fake_runs_board.py`, `test_runs_board.py` exist on both sides.
  Add `show` after `tree`, keep `refuse` as it is, and add `RB` rows to the existing table rather than reshaping the
  file, so resolving is taking both halves.
- **`no-twins`** (`min_fields: 3, min_renamed: 3, min_subset: 3`): `CardPreflight` shares `root`, `base_branch`,
  `run_id`, `run_record` with `MilestonePreflight` but is neither a subset nor a renamed copy. If `xarch check --strict`
  still flags it, stop and say so; do not reshape `MilestonePreflight` or loosen the guard.
- **`pass-through`**: each service's `preflight` does work of its own (several port calls and the record); do not add a
  method that forwards one port call.
- **`no-duplicates`** (`min_statements: 4`): the story service's record-building resembles the milestone service's
  fresh branch. If the guard flags it, extract a pure helper in `application/logic/` that both call (with its unit
  test), changing no behaviour of `MilestonePreflightService`.
- **No wall clock**: only the injected `Clock`; tests assert `clock.reads`.
- **Dead code**: `CARD_WORKFLOW`, `CardPreflight`, `ParentlessCardError` and `RunsBoard.show` each have a user in
  `CardPreflightService`.

---

### Task 1: The values `CARD_WORKFLOW`, `ParentlessCardError` and `CardPreflight`

**Files:**
- Modify: `unlit/modules/runs/domain/resume.py:5-6` (add after `MILESTONE_WORKFLOW`)
- Modify: `unlit/modules/runs/domain/errors.py` (append at the end, after `ClaimedError`)
- Modify: `unlit/modules/runs/domain/preflight.py` (imports; append `CardPreflight` after `MilestonePreflight`)
- Test: `tests/modules/runs/domain/test_errors.py`, `tests/modules/runs/domain/test_preflight.py`

**Interfaces:**
- Consumes: `Run`, `StoryRun`, `SubtaskRun` (`unlit/modules/runs/domain/models.py`); `Card` (`unlit/modules/runs/domain/published.py`).
- Produces:
  - `CARD_WORKFLOW: str = "task"` in `unlit.modules.runs.domain.resume`.
  - `class ParentlessCardError(RuntimeError)` in `unlit.modules.runs.domain.errors`, no custom `__init__`.
  - `@dataclass(frozen=True) class CardPreflight` in `unlit.modules.runs.domain.preflight`, fields in this order:
    `root: Path, card: Card, parent: Card, branch: str, worktree: Path, base_branch: str, claims: list[str],
    run_id: str, run_record: Run, story: StoryRun, subtask: SubtaskRun`.

- [ ] **Step 1: Write the failing unit tests**

In `tests/modules/runs/domain/test_errors.py`, add `ParentlessCardError` to the existing import list from
`unlit.modules.runs.domain.errors` (keep it alphabetical: after `NotResumableError`), then append at the end of the
file:

```python
def test_a_parentless_card_refusal_is_a_runtime_error_carrying_its_message():
    error = ParentlessCardError("card c1 ('Loose') has no parent card")

    assert (str(error), isinstance(error, RuntimeError), isinstance(error, ValueError), type(error).__name__) == (
        "card c1 ('Loose') has no parent card", True, False, "ParentlessCardError",
    )
```

Replace the imports of `tests/modules/runs/domain/test_preflight.py` and append a builder and a test, so the file
reads:

```python
from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_card_node, a_milestone_run
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.models import StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight, MilestonePreflight
from unlit.modules.runs.domain.published import Card

RUN_ID = "20260924T120000Z-10000000"
CARD_BRANCH = "m3/task-subtask-20000000"


def a_preflight() -> MilestonePreflight:
    return MilestonePreflight(
        root=Path("/repo"),
        resumed=None,
        milestone_card=a_card_node(1, "Milestone 3: orchestration"),
        plan=Census("Milestone 3: orchestration", []),
        levels=[],
        tips=[],
        keys=["card:m"],
        base_branch="main",
        branch_prefix="m3",
        max_concurrent=1,
        run_id=RUN_ID,
        run_record=a_milestone_run(RUN_ID),
    )


def a_card_preflight() -> CardPreflight:
    return CardPreflight(
        root=Path("/repo"),
        card=Card(id="c2", title="subtask", status="todo", parent_id="c1"),
        parent=Card(id="c1", title="story", status="todo"),
        branch=CARD_BRANCH,
        worktree=Path("/repo/.claude/worktrees/m3/task-subtask-20000000"),
        base_branch="main",
        claims=["card:c2"],
        run_id=RUN_ID,
        run_record=a_milestone_run(RUN_ID, workflow="task"),
        story=StoryRun(card_id="c1", title="story", level=0, status="started", tip_branch=CARD_BRANCH),
        subtask=SubtaskRun(card_id="c2", branch=CARD_BRANCH, base_branch="main", status="started"),
    )


def test_a_preflight_is_frozen_and_equal_by_value():
    preflight = a_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.run_id = "other"  # type: ignore[misc]

    assert (preflight == a_preflight(), preflight.run_id) == (True, RUN_ID)


def test_a_card_preflight_is_frozen_and_equal_by_value():
    preflight = a_card_preflight()

    with pytest.raises(FrozenInstanceError):
        preflight.branch = "other"  # type: ignore[misc]

    assert (preflight == a_card_preflight(), preflight.branch) == (True, CARD_BRANCH)
```

(`a_preflight` and `test_a_preflight_is_frozen_and_equal_by_value` are unchanged; only the imports, `CARD_BRANCH`,
`a_card_preflight` and the last test are new.)

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py`
Expected: two collection errors, `ImportError: cannot import name 'ParentlessCardError'` and
`ImportError: cannot import name 'CardPreflight'`.

- [ ] **Step 3: Write the values**

In `unlit/modules/runs/domain/resume.py`, right after the `MILESTONE_WORKFLOW` docstring (line 6), insert:

```python

CARD_WORKFLOW = "task"
"""The `workflow` of a card run's `Run` row."""
```

Append to `unlit/modules/runs/domain/errors.py`:

```python


class ParentlessCardError(RuntimeError):
    """A card run was asked for a card that has no parent card: every run record is keyed by the story the card sits
    under, so nothing was read further or written."""
```

In `unlit/modules/runs/domain/preflight.py`, change the two imports

```python
from unlit.modules.runs.domain.models import Run
from unlit.modules.runs.domain.published import CardNode
```

to

```python
from unlit.modules.runs.domain.models import Run, StoryRun, SubtaskRun
from unlit.modules.runs.domain.published import Card, CardNode
```

and append after `MilestonePreflight`:

```python


@dataclass(frozen=True)
class CardPreflight:
    """What stage 1 of a card run read and decided: everything the recorded stage and the engine read afterwards.

    `card` is the card the run drives and `parent` the card it sits under, both as the board showed them. `branch` is
    the card's task branch, `worktree` the folder it is checked out in, `base_branch` the branch it starts from and
    `claims` the claim keys the run holds. `run_record`, `story` and `subtask` are the `started` rows the recorded stage
    writes, and `run_id` the run's id. Equal by value.
    """

    root: Path
    card: Card
    parent: Card
    branch: str
    worktree: Path
    base_branch: str
    claims: list[str]
    run_id: str
    run_record: Run
    story: StoryRun
    subtask: SubtaskRun
```

- [ ] **Step 4: Run them to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. (`CARD_WORKFLOW` has no user yet; `xarch` does not flag an unused constant in a tested file. If
it does flag it, carry on: Task 5 gives it its user, and the gates must be green at the end of Task 5.)

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/domain/resume.py unlit/modules/runs/domain/errors.py unlit/modules/runs/domain/preflight.py \
  tests/modules/runs/domain/test_errors.py tests/modules/runs/domain/test_preflight.py
git commit -m "feat(runs): CardPreflight, ParentlessCardError and CARD_WORKFLOW"
```

---

### Task 2: `RunsBoard.show` and its fake

**Files:**
- Modify: `unlit/modules/runs/application/ports/runs_board.py` (whole file shown below)
- Modify: `tests/fakes/fake_runs_board.py` (imports, class docstring, `show` after `tree`)
- Test: `tests/modules/runs/application/ports/test_runs_board.py`

**Interfaces:**
- Consumes: `Card`, `CardNode` (`unlit/modules/runs/domain/published.py`); `BoardError` (`unlit/modules/runs/domain/errors.py`).
- Produces: `RunsBoard.show(self, card_id: str, *, repo_dir: Path | None = None) -> Card` and
  `FakeRunsBoard.show(card_id, *, repo_dir=None) -> Card`: `refuse(card_id)` first (so `down` and `failing` raise
  before `board` is reached), then `self.board.show(...)` turned into `runs`' `Card`, `workflow`'s `BoardError`
  re-raised as `runs`' with the same `message` and `error_type`.

Merge note (spec §10): card `bf93cdf1` edits the same three files. Add `show` after `tree`, keep `refuse` as it is,
add rows to the existing parametrized table and new tests at the end, so a merge is taking both halves.

- [ ] **Step 1: Write the failing tests**

In `tests/modules/runs/application/ports/test_runs_board.py`, change the import
`from unlit.modules.runs.domain.published import CardNode` to
`from unlit.modules.runs.domain.published import Card, CardNode`.

Add two rows at the end of the existing `@pytest.mark.parametrize("arrange, act, message", [...])` list of
`test_a_down_or_failing_board_reaches_nothing`, after the row `id="a failing card refuses its tree"`:

```python
    pytest.param(lambda fake: setattr(fake, "down", True), lambda board: board.show("a"), "the board is down",
                 id="a down board refuses a show"),
    pytest.param(lambda fake: fake.failing.add("a"), lambda board: board.show("a"), "card a is failing",
                 id="a failing card refuses its show"),
```

Append at the end of the file:

```python
def test_show_answers_one_runs_card_with_its_parent_status_and_blockers():
    fake = a_board_of_two_milestones()
    fake.board.add_card("Story B", card_id="b", parent_id="m3", blocked_by=["m4"])
    board: RunsBoard = fake

    card = board.show("b", repo_dir=REPO)

    assert (type(card) is Card, card.id, card.title, card.parent_id, card.status, card.blocked_by, fake.board.call_dirs) == (
        True, "b", "Story B", "m3", "blocked", ["m4"], [REPO],
    )


def test_a_missing_card_shown_is_runs_board_error():
    board: RunsBoard = FakeRunsBoard()

    with pytest.raises(BoardError) as raised:
        board.show("nope")

    assert (raised.value.message, raised.value.error_type) == (
        "no card, issue, or document with id nope", "CardNotFoundError",
    )
```

(`m4` is a `todo` card with no children, so it holds `b` back and the board derives `blocked`.)

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_runs_board.py`
Expected: the two new tests and the two new rows FAIL with `AttributeError: 'FakeRunsBoard' object has no attribute
'show'`; the old tests pass.

- [ ] **Step 3: Add the port method**

`unlit/modules/runs/application/ports/runs_board.py` becomes:

```python
from pathlib import Path
from typing import Protocol

from unlit.modules.runs.domain.published import Card, CardNode


class RunsBoard(Protocol):
    """The board `runs` reads its milestones and cards from.

    `repo_dir` names the directory whose board is meant; `None` means the working directory's. Every failure of an
    operation is a `BoardError` carrying the board's own message, unchanged. Reads take no lock and nothing is cached.
    """

    def roots(self, *, repo_dir: Path | None = None) -> list[CardNode]:
        """Every root card of the board, each with its whole subtree, in the board's order; `[]` when the board has
        none."""
        ...

    def tree(self, card_id: str, *, repo_dir: Path | None = None) -> CardNode:
        """The card `card_id` with its whole subtree; an unknown id is a `BoardError`."""
        ...

    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        """The card `card_id` as the board shows it, without its children; an unknown id is a `BoardError`."""
        ...
```

- [ ] **Step 4: Add the fake's `show`**

In `tests/fakes/fake_runs_board.py`:

- change `from unlit.modules.runs.domain.published import CardNode` to
  `from unlit.modules.runs.domain.published import Card, CardNode`;
- in the class docstring, change "a `tree` of a card in `failing` raises" to "a `tree` or `show` of a card in
  `failing` raises";
- insert after the `tree` method, before `refuse`:

```python
    def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
        self.refuse(card_id)
        try:
            found = self.board.show(card_id, repo_dir=repo_dir)
        except WorkflowBoardError as error:
            raise BoardError(error.message, error_type=error.error_type) from error
        return Card.model_validate(found.model_dump())
```

- [ ] **Step 5: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/ports/test_runs_board.py`
Expected: all pass.

- [ ] **Step 6: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green. If `xarch` reports `RunsBoard.show` as a port method no application file uses, carry on: Task 5
gives it its user, and the gates must be green at the end of Task 5.

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/ports/runs_board.py tests/fakes/fake_runs_board.py \
  tests/modules/runs/application/ports/test_runs_board.py
git commit -m "feat(runs): RunsBoard.show, with its fake"
```

---

### Task 3: `StoryPreflightService`, stage 1 of a story run

**Files:**
- Create: `unlit/modules/runs/application/services/story_preflight_service.py`
- Create: `tests/modules/runs/application/services/test_story_preflight_service.py`

**Interfaces:**
- Consumes (all already built): `find_story(roots, needle) -> StoryMatch` (`.milestone`, `.story`, both `CardNode`);
  `StoryCensusService.story_plan(tree, story, *, root, base_branch, branch_prefix) -> (Census,
  list[list[PlannedStory]], list[dict[str, str]], list[str])`; `RunRecords.live_claim(keys, *, excluding) ->
  ClaimHolder | None`; `RepositoryUpkeepService.refresh_git(root) -> None`; `mint_run_id(card_id, now) -> str`;
  `ClaimedError(holder, now)`; `MILESTONE_WORKFLOW`; `Run`, `RunConfig`, `Launcher`; `MilestonePreflight`;
  `RunsBoard.roots`, `RunsBoard.tree`; `Clock.now()`.
- Produces: `StoryPreflightService(records: RunRecords, board: RunsBoard, clock: Clock, upkeep:
  RepositoryUpkeepService, stories: StoryCensusService)` with `preflight(story: str, *, root: Path, base_branch: str,
  branch_prefix: str, commands: Sequence[str] = (), allow_no_verification: bool = False, launcher: Launcher | None =
  None, isolation_warning: str | None = None, harness_timeout: float | None = None, harness_timeouts: Mapping[str,
  float] | None = None) -> MilestonePreflight`. Task 4 extends this task's test file and reuses its helpers (`Rig`,
  `a_rig`, `a_seeded_rig`, `a_holder`, `edges`, `wave_ids`, `lookup`, `root_of`, `ROOT`, `NOW`, `OTHER_RUN`,
  `REFRESHED`, `STORY`).

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/services/test_story_preflight_service.py`:

```python
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.fakes.fake_workflow_steps import FakeWorkflowSteps
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.claim_keys import story_claims
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.stack_geometry import story_root
from unlit.modules.runs.application.logic.story_doneness import remaining_subtasks
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.application.services.story_preflight_service import StoryPreflightService
from unlit.modules.runs.domain.census import Census
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CensusOrderError,
    ClaimedError,
    RepositoryBusyError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.models import Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW
from unlit.modules.runs.domain.stack import RootPlan
from unlit.modules.runs.domain.supervisor_plan import PlannedStory

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
REFRESHED = [("refresh_repository", ROOT)]
STORY = a_plan_id(1)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    steps: FakeWorkflowSteps
    clock: FakeClock

    def service(self) -> StoryPreflightService:
        return StoryPreflightService(
            self.records,
            self.board,
            self.clock,
            RepositoryUpkeepService(self.steps),
            StoryCensusService(self.steps),
        )

    def run(self, story: str = STORY, **overrides: object) -> MilestonePreflight:
        given: dict[str, object] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
        given.update(overrides)
        return self.service().preflight(story, **given)

    def behind(self) -> tuple[list[tuple], list[tuple], int]:
        return self.steps.journal, self.records.journal, self.clock.reads

    def lookups(self) -> list[tuple]:
        return [entry for entry in self.steps.journal if entry[0] == "ref_exists"]

    def script_tip(self, card_id: str, present: bool = True) -> str:
        branch = branch_of(self.board.board, card_id)
        self.steps.refs[f"refs/heads/{branch}"] = present
        return branch


def a_rig() -> Rig:
    rig = Rig(FakeRunsBoard(), FakeRunRecords(), FakeWorkflowSteps(), FakeClock(NOW))
    seed_milestone(rig.board.board)
    return rig


def a_seeded_rig() -> Rig:
    rig = a_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    return rig


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def edges(census: Census) -> list[tuple[str, list[str]]]:
    return [(story.id, story.blocked_by) for story in census.stories]


def wave_ids(levels: list[list[PlannedStory]]) -> list[list[str]]:
    return [[planned.story.id for planned in level] for level in levels]


def lookup(branch: str) -> tuple[str, Path, str]:
    return ("ref_exists", ROOT, f"refs/heads/{branch}")


def root_of(pre: MilestonePreflight, story: str) -> RootPlan:
    by_id = {each.id: each for each in pre.plan.stories}
    return story_root(by_id[story], by_id, PREFIX, "main")


def test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run():
    rig = a_seeded_rig()

    pre = rig.run(STORY)

    assert (
        pre.root, pre.resumed, pre.milestone_card.id, pre.plan.milestone_title, pre.plan.stories[-1].id, pre.run_id,
        pre.run_record, (pre.base_branch, pre.branch_prefix, pre.max_concurrent),
    ) == (
        ROOT, None, MILESTONE, MILESTONE_TITLE, STORY, mint_run_id(STORY, NOW),
        Run(
            id=mint_run_id(STORY, NOW), workflow=MILESTONE_WORKFLOW, repo_dir=ROOT, base_branch="main",
            branch_prefix=PREFIX, status="started", started_at=NOW,
            config=RunConfig(max_concurrent_stories=1, story_id=STORY), milestone_id=MILESTONE,
        ),
        ("main", PREFIX, 1),
    )


@pytest.mark.parametrize("needle", [
    pytest.param("cols", id="a piece of the title"),
    pytest.param("  COLS  ", id="a piece in another case with spaces around it"),
    pytest.param("story 1: COLS", id="the whole title in another case"),
])
def test_a_story_selected_by_its_title_is_the_same_story(needle):
    rig = a_seeded_rig()
    rig.board.board.cards[STORY].title = "Story 1: cols"
    seed_story(rig.board.board, MILESTONE, 2)

    pre = rig.run(needle)

    assert (pre.run_record.config.story_id, pre.plan.stories[-1].id, pre.run_id) == (
        STORY, STORY, mint_run_id(STORY, NOW),
    )


@pytest.mark.parametrize("needle, match", [
    pytest.param("Story", "ambiguous story", id="an ambiguous needle"),
    pytest.param(MILESTONE, "is a milestone, not a story", id="a milestone id"),
    pytest.param(a_plan_id(11), "is a subtask, not a story", id="a subtask id"),
    pytest.param("Story 9", "no story card matching", id="no story at all"),
])
def test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind(needle, match):
    rig = a_seeded_rig()
    seed_story(rig.board.board, MILESTONE, 2)

    with pytest.raises(StoryNotFoundError, match=match):
        rig.run(needle)

    assert rig.behind() == ([], [], 0)


def test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind():
    rig = a_seeded_rig()
    seed_story(rig.board.board, MILESTONE, 2, blocked_by=[a_plan_id(3)])
    seed_story(rig.board.board, MILESTONE, 3, blocked_by=[a_plan_id(2)])

    with pytest.raises(CensusOrderError, match="could not be ordered"):
        rig.run(STORY)

    assert rig.behind() == ([], [], 0)


def test_a_story_run_records_the_suite_and_the_opt_out():
    rig = a_seeded_rig()

    pre = rig.run(commands=("x",), allow_no_verification=True)
    default = rig.run()

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=STORY, verify=["x"], allow_no_verification=True),
        RunConfig(max_concurrent_stories=1, story_id=STORY),
    )


def test_a_story_run_records_the_launcher_and_its_warning():
    rig = a_seeded_rig()

    fallback = rig.run(launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = rig.run(launcher="bwrap")
    default = rig.run()

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(max_concurrent_stories=1, story_id=STORY, launcher="direct", isolation_warning=FALLBACK_WARNING),
        RunConfig(max_concurrent_stories=1, story_id=STORY, launcher="bwrap"),
        RunConfig(max_concurrent_stories=1, story_id=STORY),
    )


def test_a_story_run_records_its_harness_timeouts():
    rig = a_seeded_rig()

    pre = rig.run(harness_timeout=600.0, harness_timeouts={"review": 900.0})
    default = rig.run()

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((600.0, {"review": 900.0}), (None, {}))


def test_the_plan_levels_and_tips_are_cut_to_the_selected_story():
    rig = a_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1)
    story, (s1, s2) = seed_story(board, MILESTONE, 2, subtasks=2)
    seed_story(board, MILESTONE, 3)

    pre = rig.run(story)

    assert (
        edges(pre.plan), wave_ids(pre.levels), [each.id for each in remaining_subtasks(pre.levels[0][0].story)],
        pre.tips,
    ) == (
        [(story, [])], [[story]], [s1, s2], [{"story": story, "tip": branch_of(board, s2)}],
    )


def test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch():
    rig = a_seeded_rig()
    s1, s2 = a_plan_id(11), a_plan_id(12)

    pre = rig.run()

    assert (root_of(pre, STORY), pre.levels[0][0].bases[s1], pre.levels[0][0].bases[s2]) == (
        RootPlan("base", "main", ()), "main", branch_of(rig.board.board, s1),
    )


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("merged", "merged", id="merged/merged"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards(status, subtask_status):
    rig = a_rig()
    story, _subtasks = seed_story(
        rig.board.board, MILESTONE, 1, subtasks=2, status=status, subtask_status=subtask_status,
    )

    pre = rig.run(story)

    assert (pre.levels, [each.id for each in pre.plan.stories], pre.keys, rig.behind()) == (
        [], [story], [f"card:{MILESTONE}", f"card:{story}"], (REFRESHED, [], 1),
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_story_plans_nothing_and_still_records_its_story(status):
    rig = a_rig()
    story, _subtasks = seed_story(rig.board.board, MILESTONE, 1, status=status)
    seed_story(rig.board.board, MILESTONE, 2)

    pre = rig.run(story)

    assert (pre.plan, pre.levels, pre.tips, pre.keys, pre.run_record.config.story_id, rig.behind()) == (
        Census(MILESTONE_TITLE, []), [], [], [f"card:{MILESTONE}", f"card:{story}"], story, (REFRESHED, [], 1),
    )


def test_the_keys_are_the_story_claims_and_never_the_integration_branch():
    rig = a_seeded_rig()
    board = rig.board.board
    s1, s2 = a_plan_id(11), a_plan_id(12)

    pre = rig.run()

    assert (
        pre.keys, pre.keys == story_claims(MILESTONE, pre.plan.stories[-1], PREFIX), f"branch:{PREFIX}-integrate" in pre.keys,
    ) == (
        [
            f"card:{MILESTONE}", f"card:{STORY}", f"card:{s1}", f"card:{s2}",
            f"branch:{branch_of(board, s1)}", f"branch:{branch_of(board, s2)}",
        ],
        True,
        False,
    )


@pytest.mark.parametrize("key_of", [
    pytest.param(lambda board: f"card:{MILESTONE}", id="the milestone card"),
    pytest.param(lambda board: f"card:{a_plan_id(12)}", id="a subtask card"),
    pytest.param(lambda board: f"branch:{branch_of(board, a_plan_id(11))}", id="a subtask branch"),
])
def test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder(key_of):
    rig = a_seeded_rig()
    key = key_of(rig.board.board)
    rig.records.claims = (a_holder(key),)

    with pytest.raises(ClaimedError) as raised:
        rig.run()

    assert (raised.value.key, raised.value.run_id, rig.behind()) == (key, OTHER_RUN, ([], [], 1))


def test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story():
    rig = a_seeded_rig()
    sibling, (t1,) = seed_story(rig.board.board, MILESTONE, 2)
    rig.records.claims = (
        a_holder(f"card:{sibling}"), a_holder(f"card:{t1}"), a_holder(f"branch:{PREFIX}-integrate"),
    )

    pre = rig.run()

    assert (pre.run_id, rig.behind()) == (mint_run_id(STORY, NOW), (REFRESHED, [], 1))


def test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record():
    rig = a_seeded_rig()

    pre = rig.run()

    assert (pre.run_record.started_at, pre.run_record.status, rig.behind()) == (NOW, "started", (REFRESHED, [], 1))


@pytest.mark.parametrize("failure", [
    pytest.param(WorkflowStepError("fatal: unable to access 'https://example.invalid/repo.git/'"), id="a git failure"),
    pytest.param(RepositoryBusyError("/w/repo", "the git lock of /w/repo is held by another holder"), id="a busy lock"),
])
def test_a_failed_refresh_propagates_with_no_clock_read_and_no_record(failure):
    rig = a_seeded_rig()
    rig.steps.refreshed = failure

    with pytest.raises(type(failure)) as raised:
        rig.run()

    assert (raised.value is failure, rig.behind()) == (True, (REFRESHED, [], 0))


def test_a_board_that_is_down_is_refused_leaving_nothing_behind():
    rig = a_seeded_rig()
    rig.board.down = True

    with pytest.raises(BoardError, match="the board is down"):
        rig.run()

    assert rig.behind() == ([], [], 0)


def test_a_relative_root_is_refused_before_the_board_is_asked():
    rig = a_seeded_rig()

    with pytest.raises(ValueError, match="needs an absolute root"):
        rig.run(root=Path("repo"))

    assert (rig.behind(), rig.board.board.calls) == (([], [], 0), [])
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_story_preflight_service.py`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.story_preflight_service'`.

- [ ] **Step 3: Write the service**

Run `uv run xarch where unlit/modules/runs/application/services/story_preflight_service.py` first; it answers
`application/services/ in module 'runs'`, integration tier. Then create
`unlit/modules/runs/application/services/story_preflight_service.py`:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.find_story import find_story
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.repository_upkeep_service import RepositoryUpkeepService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.errors import ClaimedError
from unlit.modules.runs.domain.models import Launcher, Run, RunConfig
from unlit.modules.runs.domain.preflight import MilestonePreflight
from unlit.modules.runs.domain.resume import MILESTONE_WORKFLOW


class StoryPreflightService:
    """Stage 1 of a fresh story run: every read and refusal it makes before anything is written, then the run record
    it would write. Reads the board through `RunsBoard` and the claims through `RunRecords`, with time from `Clock`,
    and reaches the git refresh and the story cut through the services it is given; it writes nothing through any of
    them."""

    def __init__(
        self,
        records: RunRecords,
        board: RunsBoard,
        clock: Clock,
        upkeep: RepositoryUpkeepService,
        stories: StoryCensusService,
    ) -> None:
        self._records = records
        self._board = board
        self._clock = clock
        self._upkeep = upkeep
        self._stories = stories

    def preflight(
        self,
        story: str,
        *,
        root: Path,
        base_branch: str,
        branch_prefix: str,
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> MilestonePreflight:
        """What stage 1 of a run of the story `story` read and decided, in the repository at `root`, an absolute path.

        `story` names one story card, a child of a root card: its exact id, its exact title in any case, or one piece
        of its title. In this order, an earlier refusal winning and each leaving no git refresh, nothing written and
        the clock unread: `ValueError` for a relative `root`; `BoardError` from the board; `StoryNotFoundError` for a
        needle naming no story, several, a milestone or a subtask; `CensusOrderError` or `DependencyCycleError` for a
        blocker cycle anywhere in the story's milestone; `StoryBlockedError`, naming every open direct blocker, before
        any branch lookup; a `WorkflowStepError` of a done blocker's tip lookup; then `ClaimedError`, the clock read
        once, when another run's live lease claims one of the story run's keys.

        It then refreshes git once, its only side effect, letting `RepositoryBusyError` and `WorkflowStepError`
        propagate with the clock unread, then reads the clock once for the run's id, minted from the story's id, and
        its record: a `started` milestone run of the story's milestone, one story at a time, its `story_id` the story,
        with the given suite, opt-out, launcher (`direct` when `None`), warning and harness timeouts. The plan holds the
        story last, after the done direct blockers whose tip is a local branch; a story out of play plans nothing and
        one with nothing left to run plans no wave, and neither is refused. `resumed` is `None`.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        roots = self._board.roots(repo_dir=root)
        match = find_story(roots, story)
        tree = self._board.tree(match.milestone.id, repo_dir=root)
        plan, levels, tips, keys = self._stories.story_plan(
            tree, match.story, root=root, base_branch=base_branch, branch_prefix=branch_prefix,
        )
        holder = self._records.live_claim(keys, excluding=None)
        if holder is not None:
            raise ClaimedError(holder, self._clock.now())
        self._upkeep.refresh_git(root)
        started_at = self._clock.now()
        run_id = mint_run_id(match.story.id, started_at)
        run_record = Run(
            id=run_id,
            workflow=MILESTONE_WORKFLOW,
            repo_dir=root,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            status="started",
            started_at=started_at,
            config=RunConfig(
                max_concurrent_stories=1,
                story_id=match.story.id,
                verify=list(commands),
                allow_no_verification=allow_no_verification,
                launcher="direct" if launcher is None else launcher,
                isolation_warning=isolation_warning,
                harness_timeout=harness_timeout,
                harness_timeouts=dict(harness_timeouts or {}),
            ),
            milestone_id=match.milestone.id,
        )
        return MilestonePreflight(
            root=root,
            resumed=None,
            milestone_card=match.milestone,
            plan=plan,
            levels=levels,
            tips=tips,
            keys=keys,
            base_branch=base_branch,
            branch_prefix=branch_prefix,
            max_concurrent=1,
            run_id=run_id,
            run_record=run_record,
        )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_story_preflight_service.py`
Expected: all pass. If `test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards[todo/done]` or the
`test_the_plan_levels_and_tips_are_cut_to_the_selected_story` assertion on `remaining_subtasks` fails, the fault is in
the test's reading of the already-built census, not in the service: read `story_doneness.py` and
`plan_levels.py`, fix the expectation to what they define, and note the change in the task report.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/story_preflight_service.py \
  tests/modules/runs/application/services/test_story_preflight_service.py
git commit -m "feat(runs): StoryPreflightService, stage 1 of a story run"
```

---

### Task 4: The story preflight's blocker rules, end to end

These tests pin, through `StoryPreflightService`, the blocker rules `StoryCensusService` and `story_blockers.py`
already implement, one per `am` row. They are characterization tests: they are expected to PASS on their first run,
because the rules already exist; a failure means the test's seed is wrong or a rule regressed. Do not change any file
under `unlit/` in this task; if a test fails, find out which (re-read the seed against the "Notes checked while
planning" above) and report a rule regression rather than editing the rule.

**Files:**
- Modify: `tests/modules/runs/application/services/test_story_preflight_service.py` (imports; append tests)

**Interfaces:**
- Consumes: everything Task 3's test file defines (`Rig` with `run`, `behind`, `lookups`, `script_tip`; `a_rig`,
  `a_holder`, `edges`, `lookup`, `root_of`, `ROOT`, `NOW`, `PREFIX`, `MILESTONE`, `MILESTONE_TITLE`); and
  `base_branch_name(prefix, story: StoryPlan) -> str` from `stack_geometry`, `StoryBlockedError` from `errors`.
- Produces: nothing other tasks use; Task 6 names these tests in the map.

- [ ] **Step 1: Extend the imports**

In the test file change
`from unlit.modules.runs.application.logic.stack_geometry import story_root` to
`from unlit.modules.runs.application.logic.stack_geometry import base_branch_name, story_root`, and add
`StoryBlockedError` to the import list from `unlit.modules.runs.domain.errors` (after `RepositoryBusyError`).

- [ ] **Step 2: Append the blocker tests**

Append at the end of the file:

```python
def test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked():
    rig = a_rig()
    board = rig.board.board
    blocker, (_b1, b2) = seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    seed_story(board, MILESTONE, 3, status="done")
    tip = rig.script_tip(b2)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == (
        [(blocker, []), (story, [blocker])], RootPlan("tip", tip, (blocker,)), [lookup(tip)],
    )


def test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base():
    rig = a_rig()
    board = rig.board.board
    a, (a1,) = seed_story(board, MILESTONE, 1, status="done")
    b, (b1,) = seed_story(board, MILESTONE, 2, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 3, blocked_by=[b, a])
    tip_a, tip_b = rig.script_tip(a1), rig.script_tip(b1)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == (
        [(a, []), (b, []), (story, [a, b])],
        RootPlan("merged", base_branch_name(PREFIX, pre.plan.stories[-1]), (a, b)),
        [lookup(tip_a), lookup(tip_b)],
    )


def test_a_done_blocker_whose_tip_is_absent_is_dropped():
    rig = a_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    tip = rig.script_tip(b1, present=False)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == (
        [(story, [])], RootPlan("base", "main", ()), [lookup(tip)],
    )


def test_a_merged_blocker_is_dropped_without_a_lookup():
    rig = a_rig()
    board = rig.board.board
    blocker, _chain = seed_story(board, MILESTONE, 1, status="merged")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == ([(story, [])], RootPlan("base", "main", ()), [])


def test_only_kept_blockers_count_toward_a_merged_base():
    rig = a_rig()
    board = rig.board.board
    a, (a1,) = seed_story(board, MILESTONE, 1, status="done")
    b, (b1,) = seed_story(board, MILESTONE, 2, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 3, blocked_by=[a, b])
    tip_a, tip_b = rig.script_tip(a1), rig.script_tip(b1, present=False)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == (
        [(a, []), (story, [a])], RootPlan("tip", tip_a, (a,)), [lookup(tip_a), lookup(tip_b)],
    )


@pytest.mark.parametrize("status", ["canceled", "archived"])
def test_an_out_of_play_blocker_is_ignored_without_a_lookup(status):
    rig = a_rig()
    board = rig.board.board
    blocker, _chain = seed_story(board, MILESTONE, 1, status=status)
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == ([(story, [])], RootPlan("base", "main", ()), [])


@pytest.mark.parametrize("status", ["todo", "started"])
def test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind(status):
    rig = a_rig()
    board = rig.board.board
    blocker, _chain = seed_story(board, MILESTONE, 1, status=status)
    story, (s1,) = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    rig.records.claims = tuple(
        a_holder(key)
        for key in (f"card:{MILESTONE}", f"card:{story}", f"card:{s1}", f"branch:{branch_of(board, s1)}")
    )

    with pytest.raises(StoryBlockedError) as raised:
        rig.run(story)

    assert (raised.value.story_id, raised.value.blockers, str(raised.value), rig.behind()) == (
        story,
        (blocker,),
        f'story "Story 2" ({story}) is blocked by "Story 1" ({blocker}) — run them first, or run the milestone',
        ([], [], 0),
    )


def test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named():
    rig = a_rig()
    board = rig.board.board
    first, _first_chain = seed_story(board, MILESTONE, 1)
    blocker, _chain = seed_story(board, MILESTONE, 2, blocked_by=[first])
    story, _subtasks = seed_story(board, MILESTONE, 3, blocked_by=[blocker])
    derived = rig.board.show(blocker).status

    with pytest.raises(StoryBlockedError) as raised:
        rig.run(story)

    assert (derived, raised.value.blockers, rig.behind()) == ("blocked", (blocker,), ([], [], 0))


def test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked():
    rig = a_rig()
    board = rig.board.board
    a, _a_chain = seed_story(board, MILESTONE, 1)
    b, _b_chain = seed_story(board, MILESTONE, 2, status="done")
    c, _c_chain = seed_story(board, MILESTONE, 3)
    story, _subtasks = seed_story(board, MILESTONE, 4, blocked_by=[c, b, a])

    with pytest.raises(StoryBlockedError) as raised:
        rig.run(story)

    assert (raised.value.blockers, f'"Story 1" ({a}), "Story 3" ({c})' in str(raised.value), rig.behind()) == (
        (a, c), True, ([], [], 0),
    )


def test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup():
    rig = a_rig()
    board = rig.board.board
    elsewhere = seed_milestone(board, 901, "Milestone 4: later")
    outside, _chain = seed_story(board, elsewhere, 5)
    story, _subtasks = seed_story(board, MILESTONE, 1, blocked_by=[outside])

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == ([(story, [])], RootPlan("base", "main", ()), [])


@pytest.mark.parametrize("status, subtask_status", [
    pytest.param("done", "done", id="done/done"),
    pytest.param("todo", "done", id="todo/done"),
])
def test_a_story_with_nothing_to_run_is_not_refused_for_an_open_blocker(status, subtask_status):
    rig = a_rig()
    board = rig.board.board
    blocker, _chain = seed_story(board, MILESTONE, 1)
    story, _subtasks = seed_story(
        board, MILESTONE, 2, status=status, subtask_status=subtask_status, blocked_by=[blocker],
    )

    pre = rig.run(story)

    assert (pre.levels, edges(pre.plan), rig.lookups()) == ([], [(story, [])], [])


def test_a_blocker_listed_twice_counts_once():
    rig = a_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker, blocker])
    tip = rig.script_tip(b1)

    pre = rig.run(story)

    assert ([each.id for each in pre.plan.stories], root_of(pre, story), rig.lookups()) == (
        [blocker, story], RootPlan("tip", tip, (blocker,)), [lookup(tip)],
    )


def test_blocker_statuses_are_read_case_insensitively():
    rig = a_rig()
    board = rig.board.board
    done, (d1,) = seed_story(board, MILESTONE, 1, status="Done", subtask_status="done")
    merged, _m_chain = seed_story(board, MILESTONE, 2, status="MERGED", subtask_status="merged")
    story, _subtasks = seed_story(board, MILESTONE, 3, blocked_by=[done, merged])
    tip = rig.script_tip(d1)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == (
        [(done, []), (story, [done])], RootPlan("tip", tip, (done,)), [lookup(tip)],
    )


def test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup():
    rig = a_rig()
    board = rig.board.board
    blocker, _none = seed_story(board, MILESTONE, 1, subtasks=0, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story), rig.lookups()) == ([(story, [])], RootPlan("base", "main", ()), [])


def test_a_failed_tip_lookup_propagates_leaving_nothing_behind():
    rig = a_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    tip = branch_of(board, b1)
    broke = WorkflowStepError("fatal: not a git repository")
    rig.steps.refs[f"refs/heads/{tip}"] = broke

    with pytest.raises(WorkflowStepError) as raised:
        rig.run(story)

    assert (raised.value is broke, rig.behind()) == (True, ([lookup(tip)], [], 0))


def test_only_direct_blockers_are_judged():
    rig = a_rig()
    board = rig.board.board
    first, _first_chain = seed_story(board, MILESTONE, 1)
    blocker, (b1,) = seed_story(board, MILESTONE, 2, status="done", blocked_by=[first])
    story, _subtasks = seed_story(board, MILESTONE, 3, blocked_by=[blocker])
    tip = rig.script_tip(b1)

    pre = rig.run(story)

    assert (edges(pre.plan), root_of(pre, story)) == (
        [(blocker, []), (story, [blocker])], RootPlan("tip", tip, (blocker,)),
    )


def test_the_plan_is_the_story_census_on_a_done_blockers_tip():
    rig = a_rig()
    board = rig.board.board
    blocker, (b1,) = seed_story(board, MILESTONE, 1, status="done")
    story, _subtasks = seed_story(board, MILESTONE, 2, blocked_by=[blocker])
    seed_story(board, MILESTONE, 3)
    rig.script_tip(b1)

    pre = rig.run(story)
    census = StoryCensusService(rig.steps).story_census(
        rig.board.tree(MILESTONE), rig.board.tree(story), root=ROOT, branch_prefix=PREFIX,
    )

    assert (pre.plan == census, edges(census)) == (True, [(blocker, []), (story, [blocker])])


def test_the_plan_of_an_out_of_play_story_is_its_story_census():
    rig = a_rig()
    board = rig.board.board
    story, _subtasks = seed_story(board, MILESTONE, 1, status="canceled")
    seed_story(board, MILESTONE, 2)

    pre = rig.run(story)
    census = StoryCensusService(rig.steps).story_census(
        rig.board.tree(MILESTONE), rig.board.tree(story), root=ROOT, branch_prefix=PREFIX,
    )

    assert (pre.plan == census, census) == (True, Census(MILESTONE_TITLE, []))
```

The `—` in the `StoryBlockedError` text is the em dash (U+2014) of `unlit/modules/runs/domain/errors.py`; copy it from
there.

- [ ] **Step 3: Run them**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_story_preflight_service.py`
Expected: all pass (see the task's lead paragraph for what a failure means).

- [ ] **Step 4: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 5: Commit**

```bash
git add tests/modules/runs/application/services/test_story_preflight_service.py
git commit -m "test(runs): the story preflight's blocker rules, end to end"
```

---

### Task 5: `CardPreflightService`, stage 1 of a card run

**Files:**
- Create: `unlit/modules/runs/application/services/card_preflight_service.py`
- Create: `tests/modules/runs/application/services/test_card_preflight_service.py`

**Interfaces:**
- Consumes: `RunsBoard.show` (Task 2); `CardPreflight`, `ParentlessCardError`, `CARD_WORKFLOW` (Task 1);
  `task_branch(prefix, card) -> str` (`application/logic/task_branch.py`); `worktree_for(repo_dir, branch) -> Path`
  (`application/logic/worktree_path.py`); `card_claim(card_id) -> str` (`application/logic/claim_keys.py`);
  `mint_run_id`; `RunRecords.live_claim`; `ClaimedError`; `Run`, `RunConfig`, `StoryRun`, `SubtaskRun`, `Launcher`;
  `Clock.now()`.
- Produces: `CardPreflightService(records: RunRecords, board: RunsBoard, clock: Clock)` with `preflight(card_id: str,
  *, root: Path, branch_prefix: str, base_branch: str = "master", commands: Sequence[str] = (),
  allow_no_verification: bool = False, launcher: Launcher | None = None, isolation_warning: str | None = None,
  harness_timeout: float | None = None, harness_timeouts: Mapping[str, float] | None = None) -> CardPreflight`.

- [ ] **Step 1: Write the failing tests**

Create `tests/modules/runs/application/services/test_card_preflight_service.py`:

```python
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest

from tests.fakes.fake_clock import FakeClock
from tests.fakes.fake_run_records import FakeRunRecords
from tests.fakes.fake_runs_board import FakeRunsBoard
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    MILESTONE_TITLE,
    PREFIX,
    branch_of,
    seed_milestone,
    seed_story,
)
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.services.card_preflight_service import CardPreflightService
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import BoardError, ClaimedError, ParentlessCardError
from unlit.modules.runs.domain.models import Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW

ROOT = Path("/w/repo")
NOW = datetime(2026, 9, 30, 8, 0, 30, tzinfo=UTC)
OTHER_RUN = "20260930T075900Z-0000beef"
FALLBACK_WARNING = "isolation unavailable: bwrap not found; running direct"
STORY = a_plan_id(1)
SUBTASK = a_plan_id(11)


@dataclass
class Rig:
    board: FakeRunsBoard
    records: FakeRunRecords
    clock: FakeClock

    def service(self) -> CardPreflightService:
        return CardPreflightService(self.records, self.board, self.clock)

    def run(self, card_id: str = SUBTASK, **overrides: object) -> CardPreflight:
        given: dict[str, object] = {"root": ROOT, "branch_prefix": PREFIX, "base_branch": "main"}
        given.update(overrides)
        return self.service().preflight(card_id, **given)

    def behind(self) -> tuple[list[tuple], list[tuple[str, ...]], int]:
        return self.records.journal, self.board.board.writes, self.clock.reads

    def shown(self) -> list[str]:
        return [name for name, _held in self.board.board.calls]


def a_rig() -> Rig:
    rig = Rig(FakeRunsBoard(), FakeRunRecords(), FakeClock(NOW))
    seed_story(rig.board.board, seed_milestone(rig.board.board), 1)
    return rig


def a_holder(key: str, run_id: str = OTHER_RUN) -> ClaimHolder:
    return ClaimHolder(key=key, run_id=run_id, pid=4242, host="box", heartbeat_at=NOW - timedelta(seconds=12.9))


def a_blank_parent(rig: Rig) -> str:
    rig.board.board.cards[SUBTASK].parent_id = ""
    return SUBTASK


def forget_the_parent(rig: Rig) -> None:
    del rig.board.board.cards[STORY]


def test_a_card_run_returns_the_run_it_would_record_and_writes_nothing():
    rig = a_rig()
    branch = branch_of(rig.board.board, SUBTASK)
    worktree = worktree_for(ROOT, branch)
    run_id = mint_run_id(SUBTASK, NOW)

    pre = rig.run()

    assert (
        pre.root, pre.card.id, pre.parent.id, pre.branch, pre.worktree, pre.base_branch, pre.claims, pre.run_id,
        pre.run_record, pre.story, pre.subtask, CARD_WORKFLOW, rig.behind(), rig.shown(),
    ) == (
        ROOT, SUBTASK, STORY, branch, worktree, "main", [f"card:{SUBTASK}"], run_id,
        Run(
            id=run_id, workflow="task", repo_dir=ROOT, base_branch="main", branch_prefix=PREFIX, status="started",
            started_at=NOW, config=RunConfig(),
        ),
        StoryRun(card_id=STORY, title="Story 1", level=0, status="started", tip_branch=branch),
        SubtaskRun(card_id=SUBTASK, branch=branch, base_branch="main", status="started", worktree_path=worktree),
        "task", ([], [], 1), ["show", "show"],
    )


@pytest.mark.parametrize("arrange", [
    pytest.param(lambda rig: MILESTONE, id="a root card"),
    pytest.param(a_blank_parent, id="a card whose parent id is empty"),
])
def test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read(arrange):
    rig = a_rig()
    card_id = arrange(rig)
    title = rig.board.board.cards[card_id].title

    with pytest.raises(ParentlessCardError) as raised:
        rig.run(card_id)

    assert (str(raised.value), rig.behind(), rig.shown()) == (
        f"card {card_id} ({title!r}) has no parent card; `run --card` drives a subtask of a story, and the story is"
        " what every run record is keyed by",
        ([], [], 0),
        ["show"],
    )


@pytest.mark.parametrize("holder_run", [
    pytest.param(OTHER_RUN, id="another run"),
    pytest.param(mint_run_id(SUBTASK, NOW), id="a run with the id this run would mint"),
])
def test_a_card_another_live_run_claims_is_refused_leaving_nothing_written(holder_run):
    rig = a_rig()
    rig.records.claims = (a_holder(f"card:{SUBTASK}", holder_run),)

    with pytest.raises(ClaimedError) as raised:
        rig.run()

    assert (raised.value.key, raised.value.run_id, rig.behind()) == (f"card:{SUBTASK}", holder_run, ([], [], 1))


def test_a_card_run_records_the_suite_and_the_opt_out():
    rig = a_rig()

    pre = rig.run(commands=("a", "b"), allow_no_verification=True)
    default = rig.run()

    assert (pre.run_record.config, default.run_record.config) == (
        RunConfig(verify=["a", "b"], allow_no_verification=True), RunConfig(),
    )


def test_a_card_run_records_the_launcher_and_its_warning():
    rig = a_rig()

    fallback = rig.run(launcher="direct", isolation_warning=FALLBACK_WARNING)
    isolated = rig.run(launcher="unshare")
    default = rig.run()

    assert (fallback.run_record.config, isolated.run_record.config, default.run_record.config) == (
        RunConfig(launcher="direct", isolation_warning=FALLBACK_WARNING), RunConfig(launcher="unshare"), RunConfig(),
    )


def test_a_card_run_records_its_harness_timeouts():
    rig = a_rig()

    pre = rig.run(harness_timeout=900.0, harness_timeouts={"implement": 3600.0})
    default = rig.run()

    assert (
        (pre.run_record.config.harness_timeout, pre.run_record.config.harness_timeouts),
        (default.run_record.config.harness_timeout, default.run_record.config.harness_timeouts),
    ) == ((900.0, {"implement": 3600.0}), (None, {}))


@pytest.mark.parametrize("arrange, card_id, message, shown", [
    pytest.param(lambda rig: None, a_plan_id(99), f"no card, issue, or document with id {a_plan_id(99)}", ["show"],
                 id="an unknown card"),
    pytest.param(forget_the_parent, SUBTASK, f"no card, issue, or document with id {STORY}", ["show", "show"],
                 id="a parent the board does not know"),
    pytest.param(lambda rig: setattr(rig.board, "down", True), SUBTASK, "the board is down", [],
                 id="the board down"),
])
def test_a_board_refusal_leaves_nothing_behind(arrange, card_id, message, shown):
    rig = a_rig()
    arrange(rig)

    with pytest.raises(BoardError) as raised:
        rig.run(card_id)

    assert (raised.value.message, rig.behind(), rig.shown()) == (message, ([], [], 0), shown)


def test_a_relative_root_is_refused_before_the_board_is_asked():
    rig = a_rig()

    with pytest.raises(ValueError, match="needs an absolute root"):
        rig.run(root=Path("repo"))

    assert (rig.behind(), rig.shown()) == (([], [], 0), [])


def test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight():
    rig = a_rig()

    pre = rig.service().preflight(SUBTASK, root=ROOT, branch_prefix=PREFIX)

    assert (pre.base_branch, pre.run_record.base_branch, pre.subtask.base_branch) == ("master", "master", "master")


def test_a_card_under_a_root_card_is_run_with_that_root_as_its_story():
    rig = a_rig()

    pre = rig.run(STORY)

    assert (pre.parent.id, pre.story.card_id, pre.story.title, pre.subtask.card_id, pre.claims) == (
        MILESTONE, MILESTONE, MILESTONE_TITLE, STORY, [f"card:{STORY}"],
    )


def test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch():
    rig = a_rig()
    bare = rig.board.board.add_card("!!!", parent_id=STORY, card_id=a_plan_id(13))

    pre = rig.run(bare)

    assert (pre.branch, pre.worktree, pre.subtask.branch) == (
        f"{PREFIX}/task-0000000d", ROOT / ".claude" / "worktrees" / PREFIX / "task-0000000d", f"{PREFIX}/task-0000000d",
    )
```

- [ ] **Step 2: Run them to see them fail**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_preflight_service.py`
Expected: collection error, `ModuleNotFoundError: No module named
'unlit.modules.runs.application.services.card_preflight_service'`.

- [ ] **Step 3: Write the service**

Run `uv run xarch where unlit/modules/runs/application/services/card_preflight_service.py`; it answers
`application/services/ in module 'runs'`, integration tier. Then create
`unlit/modules/runs/application/services/card_preflight_service.py`:

```python
from collections.abc import Mapping, Sequence
from pathlib import Path

from unlit.kernel.time import Clock
from unlit.modules.runs.application.logic.claim_keys import card_claim
from unlit.modules.runs.application.logic.run_id import mint_run_id
from unlit.modules.runs.application.logic.task_branch import task_branch
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.application.ports.run_records import RunRecords
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.domain.errors import ClaimedError, ParentlessCardError
from unlit.modules.runs.domain.models import Launcher, Run, RunConfig, StoryRun, SubtaskRun
from unlit.modules.runs.domain.preflight import CardPreflight
from unlit.modules.runs.domain.resume import CARD_WORKFLOW


class CardPreflightService:
    """Stage 1 of a card run: every read and refusal it makes before anything is written, then the records it would
    write. Reads the board through `RunsBoard` and the claims through `RunRecords`, with time from `Clock`; it writes
    nothing and runs no git."""

    def __init__(self, records: RunRecords, board: RunsBoard, clock: Clock) -> None:
        self._records = records
        self._board = board
        self._clock = clock

    def preflight(
        self,
        card_id: str,
        *,
        root: Path,
        branch_prefix: str,
        base_branch: str = "master",
        commands: Sequence[str] = (),
        allow_no_verification: bool = False,
        launcher: Launcher | None = None,
        isolation_warning: str | None = None,
        harness_timeout: float | None = None,
        harness_timeouts: Mapping[str, float] | None = None,
    ) -> CardPreflight:
        """What stage 1 of a run of the card `card_id` read and decided, in the repository at `root`, an absolute path.

        In this order, an earlier refusal winning and each leaving nothing written and the clock unread: `ValueError`
        for a relative `root`, the board not asked; `BoardError` for a card the board does not show;
        `ParentlessCardError` for a card with no parent card, the parent not read; `BoardError` for a parent the board
        does not show; then `ClaimedError`, the clock read once, when any run's live lease claims the card.

        It then reads the clock once for the run's id, minted from the card's id, and answers the card's task branch
        `<branch_prefix>/task-<stem>`, its worktree under `root`, the claim `card:<card_id>`, and three `started`
        records: the run (`workflow` `task`, no milestone, its config the given suite, opt-out, launcher (`direct`
        when `None`), warning and harness timeouts, every other knob its default), the parent's story row at level 0
        whose tip is the card's branch, and the card's subtask row on that branch, from `base_branch`, in that worktree.
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        card = self._board.show(card_id, repo_dir=root)
        if not card.parent_id:
            raise ParentlessCardError(
                f"card {card.id} ({card.title!r}) has no parent card; `run --card` drives a subtask of a story, and the"
                " story is what every run record is keyed by"
            )
        parent = self._board.show(card.parent_id, repo_dir=root)
        branch = task_branch(branch_prefix, card)
        worktree = worktree_for(root, branch)
        claims = [card_claim(card.id)]
        holder = self._records.live_claim(claims, excluding=None)
        if holder is not None:
            raise ClaimedError(holder, self._clock.now())
        started_at = self._clock.now()
        run_id = mint_run_id(card.id, started_at)
        return CardPreflight(
            root=root,
            card=card,
            parent=parent,
            branch=branch,
            worktree=worktree,
            base_branch=base_branch,
            claims=claims,
            run_id=run_id,
            run_record=Run(
                id=run_id,
                workflow=CARD_WORKFLOW,
                repo_dir=root,
                base_branch=base_branch,
                branch_prefix=branch_prefix,
                status="started",
                started_at=started_at,
                config=RunConfig(
                    verify=list(commands),
                    allow_no_verification=allow_no_verification,
                    launcher="direct" if launcher is None else launcher,
                    isolation_warning=isolation_warning,
                    harness_timeout=harness_timeout,
                    harness_timeouts=dict(harness_timeouts or {}),
                ),
            ),
            story=StoryRun(card_id=parent.id, title=parent.title, level=0, status="started", tip_branch=branch),
            subtask=SubtaskRun(
                card_id=card.id, branch=branch, base_branch=base_branch, status="started", worktree_path=worktree,
            ),
        )
```

- [ ] **Step 4: Run the tests to see them pass**

Run: `timeout 300 uv run pytest -q tests/modules/runs/application/services/test_card_preflight_service.py`
Expected: all pass.

- [ ] **Step 5: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, including any dead-code finding Tasks 1 and 2 deferred (`CARD_WORKFLOW`, `CardPreflight`,
`ParentlessCardError`, `RunsBoard.show` all have their user now). If `xarch` reports `no-duplicates` between this
service and another preflight service, stop and report it (see "Notes checked while planning"); do not loosen the
guard.

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/card_preflight_service.py \
  tests/modules/runs/application/services/test_card_preflight_service.py
git commit -m "feat(runs): CardPreflightService, stage 1 of a card run"
```

---

### Task 6: The two test maps

No code changes. The three meta-tests in `tests/architecture/` (`test_map_rows_name_real_tests.py`,
`test_findings_name_their_closing.py`, `test_no_wall_clock.py`) are this task's tests: every row whose verdict is not
`left` must name tests that exist (an alias `XX::name` resolves through an "`XX` is `tests/...py`" definition in the
same map), and every Findings entry must end with a closing sentence (`Closed by card `<8 hex>`.` here).

**Files:**
- Modify: `docs/project/engine-test-map/test_orchestrate.md`
- Modify: `docs/project/engine-test-map/test_cli.md`

**Interfaces:**
- Consumes: the test names of Tasks 1-5, exactly as written there.
- Produces: nothing code reads.

- [ ] **Step 1: See the current map tests pass, so a later failure is this task's**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass.

- [ ] **Step 2: `test_orchestrate.md`: the abbreviation**

At the end of the abbreviations paragraph (line 31-32), replace

```
`tests/modules/runs/application/services/test_story_census_service.py`, `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`.
```

with

```
`tests/modules/runs/application/services/test_story_census_service.py`, `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`, `SY` is
`tests/modules/runs/application/services/test_story_preflight_service.py`.
```

- [ ] **Step 3: `test_orchestrate.md`: Findings 21 and 22**

After Finding 20 (the entry ending `Closed by `3a82cb2`: see [engine-deviations.md](../engine-deviations.md).`), add:

```
21. `preflight_story`'s `driver` argument and the preflight's `drive` are not built, for Finding 14's reason: `Driver`
    and `drive_subtask_async` do not exist yet. Closed by card `75120e02`.
22. The story preflight takes an absolute root and refuses a relative one
    (`SY::test_a_relative_root_is_refused_before_the_board_is_asked`), as the milestone preflight does; resolving
    `--repo-dir` is the command's (Finding 18). Closed by card `76c49443`.
```

- [ ] **Step 4: `test_orchestrate.md`: where the name went**

In `## Where each name went`, right after the row whose first cell is `` `preflight_milestone` (1625) ``, add:

```
| `preflight_story` (1889) | the sequence of a fresh story run: reads, refusals, `refresh_git`, the record; no `drive` (Finding 21) | `runs/application/services/story_preflight_service.py`: `StoryPreflightService.preflight` |
```

and at the end of the `Not built here:` list, add:

```
- `preflight_story`'s `driver` and its preflight's `drive`: card `75120e02` (Finding 21).
```

- [ ] **Step 5: `test_orchestrate.md`: the 29 `preflight_story` rows**

Replace each `left | — | card 03.5.4.4: ...` row below (find it by its first cell) with the line given, whole:

```
| `test_preflight_story_selects_a_story_by_exact_id_under_its_milestone:8715` | reshaped | `SY::test_a_story_selected_by_its_exact_id_is_planned_as_a_one_story_milestone_run` | no `drive` (Finding 21) |
| `test_preflight_story_records_the_suite_and_the_opt_out:8747` | moved | `SY::test_a_story_run_records_the_suite_and_the_opt_out` |  |
| `test_preflight_story_records_the_launcher_and_its_warning:8873` | moved | `SY::test_a_story_run_records_the_launcher_and_its_warning` |  |
| `test_preflight_story_selects_a_story_by_title_piece_with_the_default_driver:8967` | reshaped | `SY::test_a_story_selected_by_its_title_is_the_same_story` | row `a piece of the title`; no default driver (Finding 21) |
| `test_preflight_story_refuses_a_needle_that_is_not_one_story_before_refreshing_git:8991` | reshaped | `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | rows `an ambiguous needle`, `a milestone id`, `a subtask id`; "before refreshing git" is `steps.journal == []` |
| `test_preflight_story_refuses_a_blocker_cycle_elsewhere_in_the_milestone_before_refreshing_git:9007` | reshaped | `SY::test_a_blocker_cycle_elsewhere_in_the_milestone_is_refused_leaving_nothing_behind` | through the board a sibling cycle is `CensusOrderError` from the census, as for `PF` |
| `test_preflight_story_restricts_the_plan_levels_and_tips_to_the_selected_story:9034` | moved | `SY::test_the_plan_levels_and_tips_are_cut_to_the_selected_story` |  |
| `test_preflight_story_roots_a_story_with_no_blockers_on_the_base_branch:9053` | moved | `SY::test_a_story_with_no_blockers_roots_its_first_subtask_on_the_base_branch` | the root read with `story_root` and the `bases` of `levels` |
| `test_preflight_story_returns_nothing_to_run_for_a_finished_story:9072` | moved | `SY::test_a_finished_story_has_nothing_to_run_and_claims_only_its_cards` | rows `done/done`, `merged/merged`, `todo/done` |
| `test_preflight_story_returns_an_empty_plan_for_an_out_of_play_story:9093` | moved | `SY::test_an_out_of_play_story_plans_nothing_and_still_records_its_story` |  |
| `test_preflight_story_claims_are_story_claims_and_never_the_integration_branch:9113` | moved | `SY::test_the_keys_are_the_story_claims_and_never_the_integration_branch` |  |
| `test_preflight_story_is_refused_while_a_live_run_claims_one_of_its_keys:9136` | reshaped | `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | `_plant_lease` is `FakeRunRecords(claims=...)`; `_claim_rows` unchanged is the fake keeping its holders; liveness is the adapter's (Finding 15) |
| `test_a_story_preflight_refreshes_git_once_after_every_refusal:9169` | reshaped | `SY::test_a_story_run_refreshes_git_once_after_every_refusal_then_builds_its_record`, `SY::test_a_live_claim_on_one_of_its_keys_refuses_before_git_naming_its_holder` | the spied `refuse_claimed` and `refresh_git` are the fakes' journals and `clock.reads` |
| `test_preflight_story_roots_on_a_done_blockers_tip_when_its_branch_exists:9193` | reshaped | `SY::test_a_done_blockers_local_tip_roots_the_story_and_only_the_direct_blocker_is_asked` | `_branches` monkeypatching is `refs` on `FakeWorkflowSteps`; the lookups are `steps.journal`'s `ref_exists` entries |
| `test_preflight_story_roots_on_a_merged_base_for_two_done_blockers_with_tips:9224` | reshaped | `SY::test_two_done_blockers_with_local_tips_root_the_story_on_its_merged_base` | `_branches` is `refs` on `FakeWorkflowSteps` |
| `test_preflight_story_drops_a_done_blocker_whose_tip_branch_is_absent:9245` | reshaped | `SY::test_a_done_blocker_whose_tip_is_absent_is_dropped` | `_branches` is `refs` on `FakeWorkflowSteps` |
| `test_preflight_story_drops_a_merged_blocker_without_a_branch_lookup:9263` | reshaped | `SY::test_a_merged_blocker_is_dropped_without_a_lookup` | no lookup is no `ref_exists` in `steps.journal` |
| `test_preflight_story_counts_only_kept_blockers_toward_a_merged_base:9280` | reshaped | `SY::test_only_kept_blockers_count_toward_a_merged_base` | `_branches` is `refs` on `FakeWorkflowSteps` |
| `test_preflight_story_ignores_an_out_of_play_blocker:9300` | reshaped | `SY::test_an_out_of_play_blocker_is_ignored_without_a_lookup` | rows `canceled`, `archived` |
| `test_preflight_story_refuses_a_story_with_an_open_blocker_before_anything_is_written:9316` | reshaped | `SY::test_an_open_blocker_refuses_before_any_lookup_or_claim_leaving_nothing_behind` | rows `todo`, `started`; `_run_dirs() == []` is `records.journal == []`; no claim read is a holder on every key still giving `StoryBlockedError` |
| `test_preflight_story_refuses_a_blocker_brd_reports_as_blocked:9343` | reshaped | `SY::test_a_blocker_the_board_derives_as_blocked_is_open_and_only_the_direct_one_is_named` | the board is `FakeBoardPort` behind `FakeRunsBoard` |
| `test_preflight_story_names_every_open_blocker_and_looks_up_no_branch:9363` | reshaped | `SY::test_every_open_blocker_is_named_in_census_order_and_a_done_one_beside_them_is_not_asked` | an unscripted lookup would raise: none is made |
| `test_preflight_story_ignores_a_blocker_outside_the_milestone:9388` | reshaped | `SY::test_a_blocker_outside_the_milestone_is_ignored_without_a_lookup` | `_branches` is `refs` on `FakeWorkflowSteps` |
| `test_preflight_story_with_nothing_to_run_is_not_refused_for_an_open_blocker:9409` | reshaped | `SY::test_a_story_with_nothing_to_run_is_not_refused_for_an_open_blocker` | rows `done/done`, `todo/done` |
| `test_preflight_story_counts_a_blocker_listed_twice_once:9432` | reshaped | `SY::test_a_blocker_listed_twice_counts_once` | the lookup asked once |
| `test_preflight_story_reads_blocker_statuses_case_insensitively:9450` | reshaped | `SY::test_blocker_statuses_are_read_case_insensitively` | `_branches` is `refs` on `FakeWorkflowSteps` |
| `test_preflight_story_drops_a_done_blocker_with_no_subtasks_without_a_lookup:9473` | reshaped | `SY::test_a_done_blocker_with_no_subtasks_is_dropped_without_a_lookup` | no lookup is no `ref_exists` in `steps.journal` |
| `test_preflight_story_propagates_a_git_error_from_the_done_rule_lookup:9490` | reshaped | `SY::test_a_failed_tip_lookup_propagates_leaving_nothing_behind` | `_local_branch_exists` raising `GitError` is a `WorkflowStepError` scripted in `refs` |
| `test_preflight_story_judges_only_direct_blockers:9516` | reshaped | `SY::test_only_direct_blockers_are_judged` | `_branches` is `refs` on `FakeWorkflowSteps` |
```

- [ ] **Step 6: `test_orchestrate.md`: the harness-timeouts row and the two `SN` rows**

Replace the row

```
| `test_preflight_story_records_the_harness_timeouts:11064` | left | — | card 03.5.8.4: harness timeouts: `preflight_story` records them |
```

with

```
| `test_preflight_story_records_the_harness_timeouts:11064` | moved | `SY::test_a_story_run_records_its_harness_timeouts` |  |
```

Replace the two rows

```
| `test_story_census_is_the_preflight_storys_plan_on_a_done_blockers_tip:10798` | reshaped | `SN::test_a_done_blocker_whose_tip_is_local_is_kept_with_no_edges_and_the_story_stacks_on_it` | the equality with `preflight_story`'s plan is card 03.5.4.4's to assert when it lands |
| `test_story_census_of_an_out_of_play_story_is_empty_as_the_preflights_plan:10824` | reshaped | `SN::test_an_out_of_play_story_gives_no_stories_and_asks_no_git` | the equality with `preflight_story`'s plan is card 03.5.4.4's to assert when it lands |
```

with

```
| `test_story_census_is_the_preflight_storys_plan_on_a_done_blockers_tip:10798` | reshaped | `SN::test_a_done_blocker_whose_tip_is_local_is_kept_with_no_edges_and_the_story_stacks_on_it`, `SY::test_the_plan_is_the_story_census_on_a_done_blockers_tip` | the equality with the story preflight's plan is `SY`'s |
| `test_story_census_of_an_out_of_play_story_is_empty_as_the_preflights_plan:10824` | reshaped | `SN::test_an_out_of_play_story_gives_no_stories_and_asks_no_git`, `SY::test_the_plan_of_an_out_of_play_story_is_its_story_census` | the equality with the story preflight's plan is `SY`'s |
```

- [ ] **Step 7: `test_orchestrate.md`: `## Added`**

Append at the end of the `## Added` table (after the last `PF::` row):

```
| `SY::test_a_failed_refresh_propagates_with_no_clock_read_and_no_record` | a failed refresh of a story run leaves no clock read and no record |
| `SY::test_a_board_that_is_down_is_refused_leaving_nothing_behind` | a board failure refuses a story run before anything |
| `SY::test_a_relative_root_is_refused_before_the_board_is_asked` | a relative root is refused before the board is asked (Finding 22) |
| `SY::test_a_needle_that_is_not_one_story_is_refused_leaving_nothing_behind` | row `no story at all` |
| `SY::test_a_story_selected_by_its_title_is_the_same_story` | rows `a piece in another case with spaces around it`, `the whole title in another case` |
| `SY::test_a_live_claim_on_a_sibling_storys_cards_does_not_refuse_the_story` | a sibling story's claims and the integration branch's are not the story run's keys |
```

- [ ] **Step 8: Run the map tests on `test_orchestrate.md`**

Run: `timeout 300 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: pass. Then `grep -n "card 03.5.4.4" docs/project/engine-test-map/test_orchestrate.md` prints nothing.

- [ ] **Step 9: `test_cli.md`: Findings 32-35**

After Finding 31 (the entry ending `[engine-deviations.md](../engine-deviations.md).` just before
`## Where each name went`), add:

```
32. `refuse_claimed` is not a function: its read is `RunRecords.live_claim`, whose fake counts every holder live; the
    liveness judgement, the exclusion of the run's own rows over real rows, and creating no project row are the
    adapter's. Closed by card `67fd98f3`.
33. `run_lease` and `RunIsLiveError` are not built: no lease operation exists on `RunRecords`, and the dead-code guard
    refuses a port method no application file uses. The card run, the first code to take a lease, adds both, with
    `RunIsLiveError`'s text naming `unlit status`. Closed by card `0a562e16`.
34. `card_outcome_comment` is not built: the comment composers (card `96279f00`) are not in this card's base, and its
    only caller is the card run. Its relaunch text becomes `unlit run --card <id>`. Closed by card `0a562e16`.
35. `RunsBoard.show` has a fake and no adapter; card `bf93cdf1`'s `runs_board.py`, `fake_runs_board.py` and
    `test_runs_board.py` merge with this card's `show` as a union (`test_orchestrate.md` Finding 17). Closed by card
    `67fd98f3`.
```

- [ ] **Step 10: `test_cli.md`: where the names went**

At the end of the `## Where each name went` table (after the row `` | `_stream_watch`'s stderr line | `stream_fail("watch", …)` | ``), add:

```
| `preflight_card` | `CardPreflightService.preflight` in `unlit/modules/runs/application/services/card_preflight_service.py` |
| `CardPreflight` | `unlit/modules/runs/domain/preflight.py` |
| `ParentlessCardError` | `unlit/modules/runs/domain/errors.py`, a `RuntimeError`; the envelope's `type` is still its class name |
| `WORKFLOW_NAME` (for a card run) | `CARD_WORKFLOW` in `unlit/modules/runs/domain/resume.py` |
| `refuse_claimed`, `_claimed_error` | `RunRecords.live_claim` (the read) and `ClaimedError` in `unlit/modules/runs/domain/errors.py` (the refusal and its text) (Finding 32) |
| `board.show` (as `preflight_card` calls it) | `RunsBoard.show` (Finding 35) |
| `run_lease`, `_run_is_live_error`, `RunIsLiveError` | not built (Finding 33) |
| `card_outcome_comment` | not built (Finding 34) |
```

- [ ] **Step 11: `test_cli.md`: the abbreviations**

After the line `For `resume`: `SR` is `tests/modules/runs/application/logic/test_resume_selection.py`.` add:

```
For the card preflight: `CF` is `tests/modules/runs/application/services/test_card_preflight_service.py`; `RB` is
`tests/modules/runs/application/ports/test_runs_board.py`; `DE` is `tests/modules/runs/domain/test_errors.py`; `DP` is
`tests/modules/runs/domain/test_preflight.py`.
```

(Check first: `grep -n '`CF`\|`RB`\|`DE`\|`DP`' docs/project/engine-test-map/test_cli.md` prints nothing before
this step.)

- [ ] **Step 12: `test_cli.md`: the rows**

Replace each row below (find it by its first cell) with the line given, whole:

```
| `test_refuse_claimed_names_the_kind_and_the_live_holder:11460` | reshaped | `DE::test_a_claimed_key_names_its_holder_its_heartbeat_age_and_unlit_pause`, `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | the liveness of the holder is the adapter's (Finding 32) |
| `test_refuse_claimed_passes_the_runs_own_claims_unclaimed_keys_and_dead_ones:11481` | left | | card `67fd98f3`: liveness, own-run exclusion over real rows and "no project row created" are the `RunRecords` adapter's (Finding 32) |
| `test_refuse_claimed_for_an_unseen_project_creates_no_project_row:11495` | left | | card `67fd98f3`: liveness, own-run exclusion over real rows and "no project row created" are the `RunRecords` adapter's (Finding 32) |
| `test_run_lease_turns_a_held_claim_into_claimed_error_and_takes_nothing:11529` | left | | card `0a562e16`: `run_lease` and `RunIsLiveError` (Finding 33) |
| `test_run_lease_turns_a_held_lease_into_c10s_run_is_live_error:11558` | left | | card `0a562e16`: `run_lease` and `RunIsLiveError` (Finding 33) |
| `test_run_lease_releases_its_claims_and_lease_when_the_body_raises:11578` | left | | card `0a562e16`: `run_lease` and `RunIsLiveError` (Finding 33) |
| `test_a_done_card_run_leaves_one_done_comment_on_the_card_only:12137` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34) |
| `test_an_escalated_card_run_leaves_one_escalation_comment_with_the_phase:12156` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34) |
| `test_a_cancelled_card_run_leaves_one_cancelled_comment_naming_run_card:12175` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34); `pause`: milestone 5 |
| `test_a_paused_card_run_leaves_no_comment:12199` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34); `pause`: milestone 5 |
| `test_a_card_cancel_that_meets_an_escalation_comments_the_escalation:12214` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34); `pause`: milestone 5 |
| `test_a_card_comment_the_board_refuses_is_a_warning_and_changes_nothing_else:12233` | left | | card `0a562e16`: `card_outcome_comment` and the card run (Finding 34) |
| `test_preflight_card_refuses_a_parentless_card_and_creates_no_run_directory:13845` | reshaped | `CF::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read` | row `a root card`; "no run directory" is `records.journal == []` |
| `test_preflight_card_refuses_a_card_another_live_run_claims:13857` | reshaped | `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | row `another run`; `_plant_lease` is `FakeRunRecords(claims=...)`; `_claim_rows` unchanged is the fake keeping its holders |
| `test_preflight_card_returns_the_run_it_would_record_and_writes_nothing:13879` | reshaped | `CF::test_a_card_run_returns_the_run_it_would_record_and_writes_nothing` | `fake_board.writes == []` is `board.board.writes == []`; no run directory, recorded run or claim row is `records.journal == []` |
| `test_preflight_card_records_the_suite_and_the_opt_out:13916` | moved | `CF::test_a_card_run_records_the_suite_and_the_opt_out` |  |
| `test_preflight_card_records_the_launcher_and_its_warning:13937` | moved | `CF::test_a_card_run_records_the_launcher_and_its_warning` |  |
| `test_run_card_and_its_detach_path_hand_the_suite_to_the_preflight:13966` | left | | card `0a562e16` (`run`) and card 03.5.7.1 (detach): the entry points hand their flags to the preflight |
| `test_run_card_and_detach_card_hand_the_launcher_and_its_warning_to_preflight_card:13993` | left | | card `0a562e16` (`run`) and card 03.5.7.1 (detach): the entry points hand their flags to the preflight |
| `test_preflight_card_records_the_harness_timeouts:17646` | moved | `CF::test_a_card_run_records_its_harness_timeouts` |  |
| `test_card_entry_points_forward_harness_timeouts_to_preflight_card:17678` | left | | card `0a562e16` (`run`) and card 03.5.7.1 (detach): the entry points hand their flags to the preflight |
```

- [ ] **Step 13: `test_cli.md`: `## Added`**

The map has no `## Added` section. Append at the very end of the file (after the last row of the `## Tests` table,
with one blank line before the heading):

```

## Added

| `unlit` test | what it adds |
|---|---|
| `DE::test_a_parentless_card_refusal_is_a_runtime_error_carrying_its_message` | `ParentlessCardError` is a `RuntimeError` carrying the caller's message |
| `DP::test_a_card_preflight_is_frozen_and_equal_by_value` | `CardPreflight` is frozen and equal by value |
| `RB::test_show_answers_one_runs_card_with_its_parent_status_and_blockers` | the fake's `show` answers `runs`' `Card` with its parent, derived status and blockers |
| `RB::test_a_missing_card_shown_is_runs_board_error` | an unknown card's `show` is `runs`' `BoardError` with the board's message and kind |
| `RB::test_a_down_or_failing_board_reaches_nothing` | rows `a down board refuses a show`, `a failing card refuses its show` |
| `CF::test_a_parentless_card_is_refused_before_its_parent_or_the_clock_is_read` | row `a card whose parent id is empty` |
| `CF::test_a_card_another_live_run_claims_is_refused_leaving_nothing_written` | row `a run with the id this run would mint`: a card run excludes no run's claims |
| `CF::test_a_board_refusal_leaves_nothing_behind` | an unknown card, a parent the board does not know and a board that is down |
| `CF::test_a_relative_root_is_refused_before_the_board_is_asked` | a relative root is refused before the board is asked |
| `CF::test_an_omitted_base_branch_is_master_on_the_record_the_subtask_and_the_preflight` | the default base branch |
| `CF::test_a_card_under_a_root_card_is_run_with_that_root_as_its_story` | a story-level card run keys its story row by the root card |
| `CF::test_a_card_whose_title_gives_no_slug_runs_on_its_short_id_branch` | a title with no slug gives `<prefix>/task-<short id>` |
```

- [ ] **Step 14: Run the gates**

Run: `timeout 600 uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green, the three meta-tests included. Then
`grep -n "03.5.4.4" docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/test_cli.md`
prints nothing, and `git diff --stat docs/project/engine-deviations.md` prints nothing.

- [ ] **Step 15: Commit**

```bash
git add docs/project/engine-test-map/test_orchestrate.md docs/project/engine-test-map/test_cli.md
git commit -m "docs(test-map): the story and card preflight rows, Findings 21-22 and 32-35"
```

---

## Self-review (done while writing; kept for the reviewer)

- **Spec coverage.** §4.1 values: Task 1. §4.2 `ParentlessCardError`: Task 1. §4.3 `RunsBoard.show`: Task 2. §4.4
  steps 1-9: Task 3 (steps 1-9 in the service, in order), the blocker rules: Task 4. §4.5 steps 1-8: Task 5. §5 fakes:
  Task 2 (`FakeRunsBoard.show`); the other fakes are used unchanged. §6.1: Task 1. §6.2: Task 2. §6.3: Tasks 3 and 4,
  one test per bullet (the order bullet is `test_a_story_run_refreshes_git_once_...` with the claim and
  failed-refresh tests). §6.4: Task 5, one test per bullet. §7.1, §7.2: Task 6. §8: nothing to record, checked in Task
  6 Step 14. §9: nothing out of scope is built (no lease, no comment, no `drive`, no adapter, no command). §10: the
  union-merge shape in Task 2; `no-twins`/`no-duplicates` trialled (Notes); `pass-through` (both services do several
  port calls); no wall clock; dead code closed by Task 5.
- **Placeholder scan.** No TBD/TODO; every code step has its code; the only conditional steps (Task 3 Step 4, Task 5
  Step 5) say exactly what to do.
- **Type consistency.** `StoryPreflightService(records, board, clock, upkeep, stories).preflight(story, *, root,
  base_branch, branch_prefix, ...) -> MilestonePreflight`; `CardPreflightService(records, board, clock).preflight(
  card_id, *, root, branch_prefix, base_branch="master", ...) -> CardPreflight`; `RunsBoard.show(card_id, *,
  repo_dir=None) -> Card`; test names in Task 6 match Tasks 1-5 character for character.
- **Review Focus.** Five lines above, each with its test in Task 3 or Task 5.
<!-- task-pipeline: validated -->
