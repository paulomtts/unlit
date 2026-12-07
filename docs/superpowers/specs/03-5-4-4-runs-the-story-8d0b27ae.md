# 03.5.4.4 runs: the story and the card preflight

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

## 1. Goal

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

## 2. Inherited constraints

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

## 3. Placement (checked with `uv run xarch where`)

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

## 4. Observable behaviour

### 4.1 Values

- `CARD_WORKFLOW = "task"` in `runs/domain/resume.py`, beside `MILESTONE_WORKFLOW`, with the docstring "The `workflow`
  of a card run's `Run` row."
- `CardPreflight` in `runs/domain/preflight.py`, frozen dataclass, after `MilestonePreflight`: what stage 1 of a card
  run read and decided, everything the recorded stage and the engine read afterwards. Fields, in this order:
  `root: Path`, `card: Card`, `parent: Card` (both `runs`' `Card` of `domain/published.py`), `branch: str`,
  `worktree: Path`, `base_branch: str`, `claims: list[str]`, `run_id: str`, `run_record: Run`, `story: StoryRun`,
  `subtask: SubtaskRun`. Equal by value. The three records are the `started` rows the recorded stage writes.

### 4.2 `ParentlessCardError` (`runs/domain/errors.py`, appended)

`ParentlessCardError(RuntimeError)`: a card run asked for a card with no parent card. No custom `__init__`; the message
is the caller's. Docstring (contract only): "A card run was asked for a card that has no parent card: every run record
is keyed by the story the card sits under, so nothing was read further or written." The class name is kept because
the envelope's `type` is the class name (`test_cli.md` Finding 13).

### 4.3 `RunsBoard.show` (`ports/runs_board.py`, after `tree`)

```python
def show(self, card_id: str, *, repo_dir: Path | None = None) -> Card:
    """The card `card_id` as the board shows it, without its children; an unknown id is a `BoardError`."""
```

`Card` is `runs`' own (`runs/domain/published.py`). The class docstring is widened to name all three reads ("The board
`runs` reads its milestones and cards from.").

### 4.4 `StoryPreflightService` (`services/story_preflight_service.py`)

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

### 4.5 `CardPreflightService` (`services/card_preflight_service.py`)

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

## 5. Fakes

- `FakeRunsBoard.show(card_id, *, repo_dir=None) -> Card`: `self.refuse(card_id)` first (so `down` and `failing` raise
  before `board` is reached), then `self.board.show(card_id, repo_dir=repo_dir)` turned into `runs`' `Card` by
  `Card.model_validate(found.model_dump())`, `workflow`'s `BoardError` re-raised as `runs`' with the same `message` and
  `error_type`, as `tree` does. The class docstring's "a `tree` of a card in `failing`" becomes "a `tree` or `show` of a
  card in `failing`".
- `FakeRunRecords`, `FakeWorkflowSteps`, `FakeClock` are used as they are (`claims=`, `refs=`, `journal`, `reads`).

## 6. Tests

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

### 6.1 Unit

- `DE`: `ParentlessCardError` is a `RuntimeError` whose `str` is the message given.
- `DP`: a `CardPreflight` is frozen and equal by value (one test, as for `MilestonePreflight`).

### 6.2 Integration: ports

- `RB`: `show` answers `runs`' `Card` (type checked) with `parent_id`, `status`, `blocked_by`; an unknown id is
  `BoardError` with the board's message and `error_type="CardNotFoundError"`; `down` and a `failing` card refuse
  `show` before the board is called (`board.calls` unchanged), added as rows of the existing parametrized table.

### 6.3 Integration: `SY` (one test per `am` row of §7.1 unless the row says it shares)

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

### 6.4 Integration: `CF`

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

## 7. The test maps

### 7.1 `docs/project/engine-test-map/test_orchestrate.md`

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

### 7.2 `docs/project/engine-test-map/test_cli.md`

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

## 8. Deviations

None. Both services refuse a relative root up front instead of resolving it: that is the cut Finding 18 already made
for the milestone preflight, recorded as O2, not a behaviour change a recording can see (the command resolves first).
`engine-deviations.md` is not touched.

## 9. Out of scope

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

## 10. Risks the plan must carry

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
