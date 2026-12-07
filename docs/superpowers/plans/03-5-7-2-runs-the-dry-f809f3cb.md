# 03.5.7.2 runs: the dry runs — design spec

Card `f809f3cb`, the second and last card of story S7 of milestone 5. Parent designs: the milestone spec
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M** with its line numbers) and the phase
design `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P** with its section). Source: `am` at
`74cc2a0` (`/home/mtts/Code/agent-manager-pin`, read only): `src/agent_manager/cli.py` l. 1348-1619
(`already_done_entries`, `dry_run_payload`, `dry_run_milestone`, `dry_run_story`, `board_prefix_of`, `dry_run_board`),
and `_check_run_targets` l. 1919-2025 for the two target refusals a dry run has. Tests: the dry-run rows of `am`'s
`tests/test_cli.py` (§7), two rows of `tests/test_runs.py`, one of `tests/test_base_branch.py`, one of
`tests/test_cli_read_only.py`.

## 1. What this card delivers

A dry run previews what a fresh milestone, story or board run would do, and does nothing: it reads the board, and for a
done blocker it asks git whether one local branch exists; it opens no records, takes no claim or lease, reads no clock,
refreshes no git, makes no branch or worktree, runs no agent and writes nothing to the board.

1. **Three pure rules** in `runs/application/logic/`: `already_done_entries`, `dry_run_payload`, `board_prefix_of`.
2. **`BoardPreflightService.read`**: the board preflight without its claim check, so the board run and the board preview
   share one read of the board and one set of refusals (§3 D3).
3. **`DryRunService`** in `runs/application/services/`: `milestone`, `story`, `board`, each `am`'s `dry_run_*`.
4. **`Run` takes a `dry_run` flag**: `StartRun.dry_run` and the result variant `RunPreviewed`, answered by
   `RunsController.run`.
5. The test-map rows and Findings this work moves (§7).

Out of scope, each named with the card that owns it:

- The `run` command, its `--dry-run` flag, its usage errors (`--dry-run` with `--detach`, with `--card`, a blank needle,
  `--max-concurrent` below 1 or with `--story`), the envelope and exit code of a preview, the isolation and harness
  timeout flags a preview ignores, resolving `--repo-dir` (`RepoDirError`) and `--base-branch`, and building the board's
  `branch_prefix_of` from `--branch-prefix` with `board_prefix_of`: card `76c49443` (03.5.8.5).
- The profile's `run.max_concurrent` default that a preview echoes: card 03.5.8.4 (the run settings).
- The composition root, which builds `DryRunService` for the real controller: card `67fd98f3`.
- What only real git and a real store show (a tag of the branch's name is not a branch, no `runs.db` is created): the
  replay (story S9).

## 2. Inherited constraints

| Constraint | Source |
|---|---|
| Module `runs`; placement by `uv run xarch where <path>`, not by `am`'s folders | M §3 l. 56-57; `AGENTS.md` |
| Pure rules are `application/logic/` or `domain/`; sequences are `application/services/` | M §3 l. 59-60, l. 81-84 |
| Everything that touches the world goes behind a port; the dry run's only I/O is through `RunsBoard` and `WorkflowSteps`, both already there, so no port is added | M §3 l. 61-78 |
| A port lands in the card whose own code first uses it | M §3 l. 79-80 |
| A split of `cli.py` may move code, never change what it does | M §3 l. 83-84; P §6 "Builder's calls" |
| The controller gains one use case per command, "and the dry run as a result of `Run`"; a result variant per failure | M §3 l. 85-88 |
| The controller's use cases land with the last card of the story that makes each possible; cards before S8 test through the controller built in the test, never through the composition root | M §8 l. 195-197 |
| The dry run is carried, not redesigned | M §4 l. 106-108 |
| The envelope and exit codes 0, 1, 3 are frozen (rendered by the `run` command, not here) | M §4 l. 95-97, §7a l. 172-174 |
| The engine speaks as `unlit` in text a person sees | P §5; M §4 l. 95-97 |
| Tests reshaped, each in its folder's tier, no private names, nothing skipped; later cards replace the `left` rows naming them; every Findings entry ends with what closes it | M §6 l. 126-132 |
| `am`'s tests that need `brd` or real git are reshaped against `FakeBoardPort` (through `FakeRunsBoard`) and `FakeWorkflowSteps` | M §6 l. 134-135; P §6 |
| No `#` comments; contract-only docstrings; `tests/scenario/` untouched; the `am` pin read only; an obvious defect is fixed and recorded in `docs/project/engine-deviations.md` | `CLAUDE.md`, "Rules for every card" |
| No test asserts on the wall clock; the clock is `FakeClock` and its `reads` are counted | `CLAUDE.md`, "The audit" 1 |
| Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green on this card alone | `CLAUDE.md`, "Gates" |

`xarch where` was run for the new paths. `application/logic/board_prefix_of.py`: pure, may import its own logic,
`domain/`, `kernel/`, `kernel/logic/` (so `unlit.kernel.logic.task_stem`), tested in the unit tier at
`tests/modules/runs/application/logic/test_board_prefix_of.py`; the same holds for the other two logic files.
`tests/modules/runs/application/services/test_dry_run_service.py`: integration tier, may import the module's services,
logic, domain, ports and contract, and `tests/fakes/`. Two guards bear on this card: `no-callbacks` (a logic function may
not call a parameter annotated as a callable: `board_prefix_of` returns a function and calls none it is given; a service
is not held to it), and `scenario-coverage` (every variant of `RunResult` has a row in
`tests/modules/runs/application/test_run.py`'s `given, when, then` table).

## 3. Decisions that shape the card

**D1. The dry run is a flag of `StartRun`, its answer a new variant.** `StartRun` gains `dry_run: bool = False`, after
`detach`. `RunResult` gains `RunPreviewed(preview: dict[str, object])`. Every refusal a preview can raise maps to the
variant the run's refusal maps to today, so no other variant is added.

**D2. Two target refusals move from the command line to the use case.** `am` refused `--dry-run` with `--detach`, and
`--dry-run` with `--card`, as usage errors in `_check_run_targets` before anything was read. The `run` command (card
`76c49443`) keeps those usage errors. The use case also refuses both, so no caller can reach an impossible preview:
`StartRun(dry_run=True, detach=True)` answers
`RunRefused("a dry run writes nothing and cannot be detached")`, checked first, and a dry run of a `RunCard` answers
`RunRefused("a dry run previews a milestone, a story or the board and does not apply to a card")`. Both happen before
the board is read. They are refusals of arguments `am`'s functions never received, so they are not deviations.

**D3. The board preview shares the board preflight's read.** `am`'s `dry_run_board` composed the same calls as
`preflight_board` minus the claim check (and minus its argument checks, which `am`'s command made instead). `unlit`'s
`BoardPreflightService.preflight` holds those calls in one sequence, and the `no-duplicates` guard (four statements)
refuses a copy. So `BoardPreflightService` gains a public `read` with `preflight`'s signature, which does everything
`preflight` does except the claim check, and reads neither `RunRecords` nor the clock; `preflight` becomes `read`
followed by the claim check. No existing test of `test_board_preflight_service.py` changes, and all stay green.
Consequence: a board preview refuses what the board run refuses before its claim check, with the same messages:
`max_concurrent` below 1, an empty or `None` base branch, a relative root, a milestone cycle, a missing, blank or shared
prefix, and two open blockers.

**D4. The milestone and story previews refuse their run's bad arguments too.** Before the board is read: a milestone
preview refuses `max_concurrent` below 1 with `ValueError("max_concurrent must be at least 1, got <n>")`, then a
relative `root` with `ValueError(f"preflight needs an absolute root, got {root!r}")`; a story preview refuses a relative
`root` with the same text. These are the run's texts (`assert_fresh_milestone_run`,
`MilestonePreflightService.preflight`, `StoryPreflightService.preflight`). `am`'s command refused `--max-concurrent`
below 1 as a usage error and always passed an absolute root, so what a person sees does not change.

**D5. A preview reads no run-only value.** `commands`, `allow_no_verification`, `launcher`, `isolation_warning`,
`harness_timeout` and `harness_timeouts` of a `StartRun` with `dry_run` are not read: the answer is the same whatever
they hold (`am` `t:17163`, `t:17892`).

**D6. `board_prefix_of` comes over though nothing in this card calls it in production.** `RunBoard.branch_prefix_of` is
already the caller's function; its production caller is the `run` command (card `76c49443`). The card names it, its unit
tests reach it (so the `dead-code` guard's `untested` finding does not fire), and this card's board-preview tests use it
as the `RunBoard`'s `branch_prefix_of`, which is how `am`'s `dry_run_board` used it.

**D7. A git failure of the board preview is `WorkflowStepFailed`.** `am`'s `dry_run_board` let a `GitError` from a
non-repository propagate (`t:4130`): a crash, no envelope. In `unlit` `WorkflowSteps.ref_exists` raises
`WorkflowStepError` for every git failure, and `RunsController.run` maps it to `WorkflowStepFailed`, as it already does
for the board run's same lookup. Whether the `run` command prints that as an envelope or crashes is card `76c49443`'s;
a Finding records it (§7.4). No deviation section is written by this card: no behaviour a person sees through the
`run` command is decided here.

**D8. `already_done_entries` uses `runs`' own doneness rules.** `is_out_of_play` (`card_status.py`) for the story,
`is_story_closed`, `remaining_subtasks` and `is_subtask_done` (`story_doneness.py`) as `am` used `census.is_out_of_play`
and the `dag` helpers. No `#` comment comes over.

## 4. Observable behaviour

### 4.1 `already_done_entries` (`runs/application/logic/already_done_entries.py`)

`already_done_entries(stories: Iterable[StoryPlan]) -> list[dict[str, str]]`. Everything in the census that never
enters a dispatch level, in census order:

- a story whose status is out of play (`canceled`, `archived`, any case) is not listed, nor are its subtasks;
- a story that is closed (`done`/`merged`, any case), or that has no remaining subtask (all done, all out of play, or
  none at all), is one entry `{"kind": "story", "id", "title"}`, keys in that order, and its subtasks are not listed;
- otherwise each finished subtask (`done`/`merged`, any case) of the story is one entry
  `{"kind": "subtask", "id", "title", "story": <story id>}`, keys in that order; an out-of-play subtask is not listed.

### 4.2 `dry_run_payload` (`runs/application/logic/dry_run_payload.py`)

`dry_run_payload(stories: Iterable[StoryPlan], *, repo_dir: Path, branch_prefix: str, base_branch: str,
max_concurrent: int = DEFAULT_MAX_CONCURRENT) -> dict[str, Any]`.

- `stories` is read once (a one-shot iterator gives the same answer as a list).
- The answer is `{"max_concurrent": max_concurrent, "levels": plan.levels, "already_done":
  already_done_entries(stories), "integrate": plan.integrate}`, keys in that order, where `plan` is
  `compute_dry_run_plan(stories, repo_dir=, branch_prefix=, base_branch=, max_concurrent=)`.
- It raises what `compute_dry_run_plan` raises (`DependencyCycleError` for a blocker cycle, before any branch is
  derived; `ValueError` for a relative `repo_dir`), and nothing else.
- `max_concurrent` defaults to `DEFAULT_MAX_CONCURRENT` (4) and is used as given.

### 4.3 `board_prefix_of` (`runs/application/logic/board_prefix_of.py`)

`board_prefix_of(branch_prefix: str | None) -> Callable[[CardNode], str]`. The function it answers maps a milestone card
to `task_stem(card)` when `branch_prefix` is `None`, else to `f"{branch_prefix}-{task_stem(card)}"`. It reads only the
card's `title` and `id`, never its `status`; a card id `task_stem` cannot read raises `task_stem`'s `ValueError`.
Checking the result (blank, shared) is `board_prefixes`'s job.

### 4.4 `BoardPreflightService.read` (`runs/application/services/board_preflight_service.py`)

`read(*, root: Path, base_branch: str | None, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int = 1)
-> BoardPreflight`. Its docstring states: everything `preflight` reads, refuses and answers, in the same order, except
the claim check; `RunRecords` and the clock are never read; nothing is written. `preflight`'s docstring keeps its whole
contract and says it is `read` followed by the claim check. `preflight` answers exactly what it answers today.

### 4.5 `DryRunService` (`runs/application/services/dry_run_service.py`)

`DryRunService(board: RunsBoard, census: StoryCensusService, board_preflight: BoardPreflightService)`. Construction
does nothing. Class docstring: it previews a fresh milestone, story or board run; it reads the board through
`RunsBoard`, a done blocker's local branch through `WorkflowSteps.ref_exists` (via the two services it is given), and
nothing else; it writes nothing, takes no claim or lease, reads no clock and refreshes no git.

**`milestone(milestone: str, *, root: Path, base_branch: str, branch_prefix: str, max_concurrent: int) ->
dict[str, Any]`.** In this order, an earlier refusal winning: `ValueError("max_concurrent must be at least 1, got
<n>")`; `ValueError` for a relative `root` (§3 D4 text); `roots(repo_dir=root)` once (`BoardError`);
`find_milestone(roots, milestone)` (`MilestoneNotFoundError`); `tree(found.id, repo_dir=root)` once (`BoardError`);
`flatten_milestone(tree)` (`CensusOrderError` for a sibling cycle); then the answer is `dry_run_payload(census.stories,
repo_dir=root, branch_prefix=branch_prefix, base_branch=base_branch, max_concurrent=max_concurrent)`, which raises
`DependencyCycleError` for a blocker cycle. `milestone` may be the card's id, its title or a piece of its title, as
`find_milestone` reads it. Git is never asked.

**`story(story: str, *, root: Path, base_branch: str, branch_prefix: str) -> dict[str, Any]`.** In this order:
`ValueError` for a relative `root`; `roots(repo_dir=root)` once; `find_story(roots, story)` (`StoryNotFoundError` for a
needle naming no story, several, a milestone or a subtask); `tree(match.milestone.id, repo_dir=root)` once;
`StoryCensusService.story_census(tree, match.story, root=root, branch_prefix=branch_prefix)`, which raises
`CensusOrderError` or `DependencyCycleError` for a cycle anywhere in the milestone, then `StoryBlockedError` for an open
direct blocker before any git, then asks `ref_exists(root, "refs/heads/<tip>")` once per done blocker's tip and lets a
`WorkflowStepError` propagate. The answer, keys in this order:

```
{"max_concurrent": 1,
 "levels": compute_dry_run_plan(plan.stories, repo_dir=root, branch_prefix=branch_prefix,
                                base_branch=base_branch, max_concurrent=1).levels,
 "already_done": already_done_entries([s for s in plan.stories if s.id == match.story.id]),
 "integrate": None}
```

So the selected story is rooted where the story run would root it (a kept done blocker's tip, a merged base for two,
else `base_branch`); a done blocker it stacks on gets no level row and no `already_done` entry; a story with nothing to
run has no level (and is one `kind: "story"` entry when it is finished, none when it is out of play).

**`board(*, root: Path, base_branch: str, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int) ->
dict[str, Any]`.** `pre = board_preflight.read(root=, base_branch=, branch_prefix_of=, max_concurrent=)`, raising what
`read` raises (§3 D3), then the answer, keys in this order:

```
{"board": True,
 "max_concurrent": max_concurrent,
 "levels": [{"level": i,
             "milestones": [{"milestone_id": card.id, "title": card.title,
                             "branch_prefix": pre.prefixes[card.id], "base_branch": pre.bases[card.id],
                             "plan": dry_run_payload(flatten_milestone(card).stories, repo_dir=root,
                                                     branch_prefix=pre.prefixes[card.id],
                                                     base_branch=pre.bases[card.id],
                                                     max_concurrent=max_concurrent)}
                            for card in level]}
            for i, level in enumerate(pre.levels)]}
```

A done milestone is not previewed and drops out of the levels; an empty board answers `levels: []`. A milestone's base
is its one open blocker's `<prefix>-integrate`, or its one unlanded done blocker's when that branch exists locally (each
such branch asked once as `refs/heads/<branch>`), else `base_branch`; a landed blocker (`merged`, `canceled`,
`archived`) and an id that is no root card are never asked about. The answer holds no `ok` and no `run_id` anywhere.

### 4.6 The contract and the controller

`runs/contract/commands.py`: `StartRun` gains `dry_run: bool = False` (last field). Its docstring gains: "With
`dry_run`, nothing runs and nothing is written: the answer is a preview of the target's run, and every run-only value
(`commands`, `allow_no_verification`, `launcher`, `isolation_warning`, `harness_timeout`, `harness_timeouts`) is not
read."

`runs/contract/results.py`: a new frozen dataclass, placed after `RunDetached`:

```python
@dataclass(frozen=True)
class RunPreviewed:
    """Nothing ran and nothing was written; `preview` is what a fresh run of the target would do: a milestone's or a
    story's `max_concurrent`, `levels`, `already_done` and `integrate` (`None` for a story), or the board's `board`,
    `max_concurrent` and `levels`, each level's milestones with their own plan."""

    preview: dict[str, object]
```

`RunResult` gains `RunPreviewed` after `RunDetached`; its docstring names it. `runs/contract/__init__.py` exports it.

`RunsController.__init__` gains a seventh argument, `dry: DryRunService`, last. `run(cmd)`:

- with `cmd.dry_run` and `cmd.detach`: `RunRefused("a dry run writes nothing and cannot be detached")`;
- with `cmd.dry_run` and a `RunCard` target: `RunRefused("a dry run previews a milestone, a story or the board and does
  not apply to a card")`;
- with `cmd.dry_run` otherwise: `RunPreviewed(<the DryRunService answer>)`, `RunMilestone` to `milestone(target.milestone,
  root=, base_branch=, branch_prefix=target.branch_prefix, max_concurrent=target.max_concurrent)`, `RunStory` to
  `story(target.story, root=, base_branch=, branch_prefix=target.branch_prefix)`, `RunBoard` to
  `board(root=, base_branch=, branch_prefix_of=target.branch_prefix_of, max_concurrent=target.max_concurrent)`;
- every error a preview raises maps to the variant the existing `except` chain gives it (same chain, same texts:
  `StoryNotFound`, `StoryBlocked`, `MilestoneNotFound`, `SiblingsUnordered`, `BlockerCycle`, `MilestoneBlockers`,
  `RunRefused`, `BoardFailed`, `RepositoryBusy`, `WorkflowStepFailed`); a preview never answers `Claimed`, `RunIsLive`,
  `RecordsRefused`, `WalkFailed` or `CheckpointMismatched`;
- a story preview starts no event loop (it may be called inside a running loop).

`run`'s docstring gains the dry-run paragraph above. Every behaviour without `dry_run` is unchanged.

## 5. Error paths, collected

| Input | Answer | Read before it |
|---|---|---|
| `dry_run` and `detach` | `RunRefused("a dry run writes nothing and cannot be detached")` | nothing |
| `dry_run`, `RunCard` | `RunRefused("a dry run previews a milestone, a story or the board and does not apply to a card")` | nothing |
| milestone or board, `max_concurrent` 0 | `RunRefused("max_concurrent must be at least 1, got 0")` | nothing |
| board, `base_branch` `""` | `RunRefused("a board run needs a base branch")` | nothing |
| relative `root` (milestone, story, board) | `RunRefused("preflight needs an absolute root, got PosixPath('repo')")` | nothing |
| board down | `BoardFailed("the board is down", None)` | nothing |
| unknown milestone needle | `MilestoneNotFound(...)`, `find_milestone`'s text | roots |
| unknown or ambiguous story needle, or one naming a milestone or a subtask | `StoryNotFound(...)` | roots |
| sibling stories blocking each other | `SiblingsUnordered(...)` | roots, tree |
| a blocker cycle in a census | `BlockerCycle(...)` | roots, tree |
| story with an open blocker | `StoryBlocked(story_id, blockers, ...)` | roots, tree; no git |
| milestones blocking each other | `BlockerCycle(...)` | roots |
| a milestone id `task_stem` cannot read, a blank or shared prefix | `RunRefused(...)` | roots |
| a milestone behind two open blockers | `MilestoneBlockers(...)` | roots, the lookups |
| a failing branch lookup | `WorkflowStepFailed(str(error))` (`RepositoryBusy` for a busy lock) | roots, tree |
| another run's live claim on the target | not refused: a preview checks no claim | — |

## 6. Tests

Tiers come from the folders (`docs/project/testing.md`; `xarch where`). Each new success test of a service also asserts
"nothing written": `rig.board.board.writes == []`, the rig's shared `journal` holds no `hold`, `record_*`,
`refresh_repository`, `ensure_worktree`, `merge_tip`, `set_card_status`, `open_run_log`, `detach` entry (only the
expected `ref_exists` entries, or none), and `rig.clock.reads == 0`. A helper in the test file
(`journal_names(rig) -> list[str]`) is enough; no product function is patched.

### 6.1 Unit tier, `tests/modules/runs/application/logic/`

Why unit: pure functions over `runs`' domain values; nothing outside is touched.

`test_already_done_entries.py` (alias `AD`):

- `test_a_finished_story_is_one_story_entry_and_its_subtasks_are_not_listed`: parametrized: a closed story, a story
  whose subtasks are all done (one `Done`, any case), a story with no subtasks, a story whose subtasks are all
  `canceled`; each one `{"kind": "story", "id", "title"}` entry.
- `test_a_done_subtask_of_a_pending_story_names_its_story`: a `done` and a `todo` subtask; only the done one, with
  `story`.
- `test_an_out_of_play_story_is_not_listed`: parametrized `canceled`, `archived`, `Canceled`; even with done subtasks.
- `test_an_out_of_play_subtask_of_a_pending_story_is_not_listed`.
- `test_entries_keep_census_order_and_their_key_order`: `list(entry)` is `["kind", "id", "title"]` or
  `["kind", "id", "title", "story"]`.

`test_dry_run_payload.py` (alias `PY`), each over `a_story_plan`/`a_subtask_plan` builders and `REPO = Path("/repo")`:

- `test_the_payload_lists_remaining_subtasks_on_full_list_bases` (`am` `t:955`, the whole payload compared).
- `test_the_payload_keeps_census_order_across_and_within_levels` (`t:1018`).
- `test_a_blocker_cycle_is_refused_before_any_geometry` (`t:1035`: the arrow trail `#a -> #b -> #a` in the message).
- `test_a_story_with_two_in_milestone_blockers_roots_on_a_merged_base` (`t:1047`: `merged_from` in `blocked_by` order,
  an outside id left out, no `merged_from` key on other rows, and `json.loads(json.dumps(payload)) == payload`).
- `test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done` (`t:1079`).
- `test_integrate_covers_every_story_in_integrate_order` (`t:1113`).
- `test_the_payload_reports_the_bound_and_each_levels_concurrency`: rows `(2, [2, 1])`, `(1, [1, 1])`, `(3, [3, 1])`,
  `(10, [3, 1])` (`t:1150`).
- `test_the_payload_defaults_to_four_lanes` (`t:1168`, against `DEFAULT_MAX_CONCURRENT`).
- `test_the_payload_keeps_every_key_order` (`t:1175`, a merged-root row included).
- `test_the_payload_accepts_a_one_shot_iterator` (`t:1209`).
- `test_an_empty_census_gives_an_empty_payload` (`t:1229`).
- `test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch` (`t:1245`).
- `test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done` (`test_runs` `t:379`, `t:408`): equals
  `{"max_concurrent": 3, "levels": plan.levels, "already_done": [...], "integrate": plan.integrate}` for
  `plan = compute_dry_run_plan(...)` of the same stories.
- `test_a_relative_repo_dir_is_refused`: `ValueError`, as `compute_dry_run_plan`'s.

`test_board_prefix_of.py` (alias `BX`), over a `CardNode` with a real UUID id titled `"Milestone 14: run the board"`:

- `test_without_a_prefix_it_is_the_milestones_own_stem` (`t:3336`: `"milestone-14-run-the-cbe34d00"` for id
  `cbe34d00-...`).
- `test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim` (`t:3344`).
- `test_status_is_ignored_so_a_finished_milestone_keeps_its_prefix`: `done`, `merged`, `canceled` × `None`, `"sprint9"`
  (`t:3354`).
- `test_an_id_task_stem_cannot_read_raises_its_value_error`.

### 6.2 Unit tier, `tests/modules/runs/contract/`

- `test_commands.py`: the existing field-list test gains `"dry_run"` last; the defaults test gains `first.dry_run is
  False`; the equality test gains `start != dataclasses.replace(start, dry_run=True)`. Nothing is removed.
- `test_results.py`: a row `a previewed run` (`RunPreviewed({"board": True, "max_concurrent": 4, "levels": []})`) in the
  existing table; an equality line `RunPreviewed({"levels": []}) != RunReported({"levels": []})`;
  `test_a_previewed_run_is_a_run_result`.

### 6.3 Integration tier, `tests/modules/runs/application/services/`

Why integration: a sequence over ports, driven with `tests/fakes/` (`FakeRunsBoard` over `FakeBoardPort`,
`FakeWorkflowSteps`), built by the existing `Rig` (`story_rig.py`) and `board_seeds.py`. `Rig` gains
`dry_runs() -> DryRunService` (`DryRunService(self.board, StoryCensusService(self.steps), self.board_preflights())`).

`test_board_preflight_service.py` (alias `BF`), added:

- `test_read_answers_what_preflight_answers_without_the_claim_check`: two milestones, one stacked on the other, and a
  live claim on the first; `read(...)` equals the `BoardPreflight` that `preflight(...)` answers for the same board with
  no claims; `clock.reads == 0`; `preflight` with the claim still raises `ClaimedError`.
- `test_read_refuses_what_preflight_refuses_before_the_claim_check`: rows bound 0, blank base, relative root, board
  down, a milestone cycle, a shared prefix, two open blockers, a failing lookup; each the same exception type and text
  as `preflight`'s.

`test_dry_run_service.py` (alias `DY`). Milestone (seeded with `seed_milestone`/`seed_story`; prefix `PREFIX`):

- `test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip` (`t:2728`): stories 1 ← 2 ← 3, each with two
  subtasks; levels `[[1], [2], [3]]`; each row's `title`, `root`, subtask `id`, `title`, `status`, `branch`, `base`;
  `list(answer) == ["max_concurrent", "levels", "already_done", "integrate"]`; nothing written; git never asked.
- `test_done_work_is_already_done_and_still_anchors_the_stack` (`t:2776`).
- `test_a_milestone_preview_shows_the_integrate_plan_over_every_story` (`t:2821`): story 1 done still leads the order;
  `worktree` is `str(worktree_for(ROOT, "m3-integrate"))`.
- `test_a_title_piece_names_the_same_milestone_as_its_id` (`t:2855`).
- `test_a_milestone_preview_echoes_its_bound`: rows 4 and 3; each level's `concurrent` is 1 (`t:2870`, `t:2891`).
- `test_a_story_blocked_by_two_stories_previews_on_a_merged_base` (`t:3005`).
- `test_a_milestone_preview_refusal_reads_and_writes_nothing`: table rows `unknown-milestone` (`MilestoneNotFoundError`,
  `t:3041`), `sibling-cycle` (`CensusOrderError` naming both stories, `t:2934`), `bound-zero`, `relative-root`,
  `board-down` (`BoardError`); each nothing written, and for the first two the board read but no tree of another card.

Story (seeded as `am`'s `_seed_story_board`: story A with one subtask; story S with `s1` done, `s2`, `s3` todo):

- `test_a_story_preview_shows_only_that_story_with_no_integrate` (`t:16060`, the whole answer and its key order).
- `test_a_story_preview_roots_the_story_where_the_real_run_would`: rows `done-tip-local` (rooted on the tip, looked
  up), `done-tip-gone` (on `main`, looked up), `canceled-blocker` (on `main`, not looked up); the blocker has no row and
  no `already_done` entry (`t:16120`).
- `test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers` (`t:16168`: `merged_from` in `blocked_by` order).
- `test_a_story_with_nothing_to_run_previews_no_level`: rows `todo/done` and `done/done` (one `kind: story` entry),
  `canceled/todo` (none) (`t:16202`).
- `test_a_story_preview_refuses_an_open_blocker_before_any_lookup` (`t:16225`: `StoryBlockedError`, journal empty).
- `test_a_story_preview_refuses_a_needle_that_is_not_one_story`: rows `none`, `several`, `milestone`, `milestone title`,
  `subtask` (`t:16245`).
- `test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone` (`t:16266`): two other stories block each other;
  through the board that is `CensusOrderError`, before any git.
- `test_a_story_preview_lets_a_failed_lookup_propagate`: a done blocker whose `refs/heads/<tip>` is scripted as a
  `WorkflowStepError`; the same object is raised.

Board (seeded with `seed_board_milestone`; `branch_prefix_of` is `board_prefix_of(None)` or `board_prefix_of("sprint9")`
unless a row says otherwise):

- `test_a_board_preview_shows_every_open_milestone_by_level` (`t:3575`, `t:3750`): M1 and M2 blocked by M1; two
  levels; each entry `{milestone_id, title, branch_prefix, base_branch, plan}` in that order, `plan` equal to
  `dry_run_payload(...)` of its milestone against its base; M2's base is M1's `<prefix>-integrate`; the answer's keys are
  `["board", "max_concurrent", "levels"]`; no `ok` and no `run_id` at any depth; nothing written.
- `test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones` (`t:3681`): a done M1 blocks
  M2, M2 blocks M3; `sprint9`, bound 2; levels `[[M2], [M3]]`; the one lookup is `refs/heads/sprint9-<stem(M1)>-integrate`.
- `test_an_empty_board_previews_no_levels` (`t:3735`).
- `test_independent_milestones_preview_on_the_base_branch` (`t:3788`): no lookup.
- `test_a_milestone_previews_on_its_open_blockers_integrate_branch`: rows `derived-prefix`, `given-prefix`; the story
  row's `root` and first subtask's `base` are that branch; no lookup (`t:3826`).
- `test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally`: rows `branch-kept`,
  `branch-gone`; `ref_exists` asked exactly `[(ROOT, "refs/heads/<stem(M1)>-integrate")]` (`t:3891`, `t:4086`).
- `test_a_landed_blocker_is_never_looked_up`: rows `merged`, `canceled`, `archived` (`t:3932`).
- `test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base` (`t:3970`).
- `test_a_board_preview_refusal_writes_nothing`: rows `milestone-cycle` (`DependencyCycleError`), `non-uuid-milestone`
  (`ValueError`, from `board_prefix_of(None)`), `shared-derived-prefix` (`ValueError`), `two-open-blockers`
  (`MilestoneBlockersError`), `blocker-shares-a-prefix` (`ValueError`), `bound-zero`, `blank-base` (`t:4051`); none asks
  git.
- `test_a_board_preview_lets_a_failed_lookup_propagate` (`t:4130`): the scripted `WorkflowStepError`, the same object.
- `test_a_board_preview_checks_no_claim`: a live claim on M1's card in `rig.records.claims`; the preview is answered,
  `rig.clock.reads == 0`.

### 6.4 Integration tier, `tests/modules/runs/application/test_run.py` (alias `RN`)

Why here: the `Run` use case through the real `RunsController`, `given, when, then`, one row per variant
(`scenario-coverage`). `controller(rig)` passes `rig.dry_runs()` last.

- `RUN` gains rows: `a milestone is previewed` (`a_milestone_rig`, `start(MILESTONE_RUN, dry_run=True)`,
  `RunPreviewed(<the expected milestone preview>)`), `a story is previewed`, `a board is previewed`
  (`a_one_milestone_board`, `RunBoard(a_board_prefix)`), `a detached dry run is refused` (`RunRefused("a dry run writes
  nothing and cannot be detached")`), `a card dry run is refused`.
- `test_a_refusal_is_the_same_with_or_without_dry_run`: over the `RUN` ids `an unknown story`, `a story behind an open
  blocker`, `an unknown milestone`, `stories that block each other`, `milestones that block each other`, `a milestone
  behind two open milestones`, `milestone-bound-zero`, `board-blank-base`, `a board that is down`; the same answer with
  `dry_run=True`, and the journal holds no `hold`, `record_run` or `refresh_repository`.
- `test_a_dry_run_reads_no_run_only_value`: a milestone, a story and a board preview each equal with the defaults and
  with `commands=("pytest",)`, `allow_no_verification=True`, `launcher="bwrap"`, `isolation_warning="weak"`,
  `harness_timeout=60.0`, `harness_timeouts={"review": 90.0}` (`t:17163`, `t:17892`).
- `test_a_dry_run_of_a_claimed_milestone_is_previewed` (`a_claimed_milestone`).
- `test_a_story_dry_run_starts_no_event_loop`: called from inside `asyncio.run` of a coroutine, the answer is
  `RunPreviewed`.

## 7. The test map

### 7.1 `docs/project/engine-test-map/test_cli.md`

`Source:` gains card `f809f3cb`. The abbreviations paragraph gains "For the dry runs: `AD` is
`tests/modules/runs/application/logic/test_already_done_entries.py`; `PY` is
`tests/modules/runs/application/logic/test_dry_run_payload.py`; `BX` is
`tests/modules/runs/application/logic/test_board_prefix_of.py`; `PD` is
`tests/modules/runs/application/logic/test_dry_run_plan.py`; `BF` is
`tests/modules/runs/application/services/test_board_preflight_service.py`; `DY` is
`tests/modules/runs/application/services/test_dry_run_service.py`." (`RN` is already defined.) `Where each name went`
gains: `already_done_entries`, `dry_run_payload`, `board_prefix_of` → their logic files; `dry_run_milestone`,
`dry_run_story`, `dry_run_board` → `DryRunService.milestone`, `.story`, `.board`, answered as `RunPreviewed` by
`RunsController.run`; `orchestrate._local_branch_exists` (for the previews) → `WorkflowSteps.ref_exists(root,
"refs/heads/<branch>")`.

Rows, each `am` test to the `unlit` test(s) of §6 named beside it there:

| `am` rows | verdict |
|---|---|
| `:955 :1018 :1035 :1047 :1079 :1113 :1150 :1168 :1175 :1209 :1229 :1245` | `moved` to the `PY` test named for it (note: `cli.render` round trip → `json` round trip for `:1047`) |
| `:2728 :2776 :2821 :2855 :3005 :3041` | `reshaped` to `DY` (CLI and real `brd`/git → the service over fakes; "writes nothing" → the journal and the board's `writes`), plus `RN::test_run` row `a milestone is previewed` for `:2728` |
| `:2870 :2891` | `reshaped` to `DY::test_a_milestone_preview_echoes_its_bound`; note: the default 4 is the profile's (card 03.5.8.4) |
| `:2934` | `reshaped` to `DY::test_a_milestone_preview_refusal_reads_and_writes_nothing` row `sibling-cycle` |
| `:2980` | `reshaped` to `PY::test_a_blocker_cycle_is_refused_before_any_geometry` and `RN::test_run` row `stories that block each other`; note: through the board a sibling cycle is `CensusOrderError`, the trail is the payload's |
| `:3050 :3061 :3093 :3430 :3450 :3482` | `left`, note `card 03.5.8.5: the run command` (repo dir, outside a project, usage errors) |
| `:3336 :3344 :3354` | `moved` to `BX` |
| `:3575 :3681 :3735 :3750 :3788 :3826 :3891 :3932 :3970 :4051 :4130` | `reshaped` to the `DY` test named for each |
| `:4086` | `reshaped` to `DY::test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally`; note: the lookup is `refs/heads/<branch>`, so a tag does not count; real git is `workflow`'s `ref_exists` tests and the replay |
| `:16060 :16120 :16168 :16202 :16225 :16245 :16266` | `reshaped` to the `DY` story tests |
| `:16539 :16562` | `left`, note `card 03.5.8.5: the run command; the use case's half is RN::test_run rows a story is previewed / an unknown story, a story behind an open blocker` |
| `:17163 :17892` | `left`, note `card 03.5.8.5: the run command; the use case's half is RN::test_a_dry_run_reads_no_run_only_value` |
| `:17916 :14288 :14334 :15953 :15962` | `left`, note `card 03.5.8.5: the run command`; for `:14288 :14334 :15962` add `; the use case refuses too: RN::test_run row a detached dry run is refused` |
| `:12064` | `reshaped` (was `left`): the existing three names, plus `RN::test_a_refusal_is_the_same_with_or_without_dry_run` and `DY::test_a_board_preview_checks_no_claim` for the dry run half (no `hold`, no claim read) |

The meta-test reads a reference as `ALIAS::name` (§`tests/architecture/test_map_rows_name_real_tests.py`): every
non-`left` row names its tests in that form.

### 7.2 Other maps

- `test_runs.md`: alias `PY` added; `:379` `reshaped` to `PY::test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done`
  (note: behaviour, not a source scan); `:408` `moved` to the same test.
- `test_base_branch.md`: `:120` stays `left`, its note `card 03.5.8.5: the command resolves the base
  (BS::test_resolve) and hands it to the dry run; planning against a given base is DY's`; Finding 2's closing becomes
  `Closed by card 76c49443.` (the joining of the two is the command's).
- `test_cli_read_only.md`: `:200` stays `left`, note `card 03.5.8.5: that the command opens no store for a dry run; the
  use case's half is RN::test_a_refusal_is_the_same_with_or_without_dry_run`.
- `test_orchestrate.md` Finding 44: "`--dry-run`" is no longer S7's open work: rewrite to say the `Run` use case's
  `dry_run` is this card's (`RN::test_run` rows `a milestone is previewed` and the rest), and the command's `--dry-run`
  flag and usage errors are card `76c49443`'s; it keeps `Closed by card 76c49443.`
- The counts table of `docs/project/engine-test-map/README.md` is not touched: milestone 5's section is story S10's.

### 7.3 Findings added to `test_cli.md` (numbered after 35)

1. A preview's refusals of `detach`, of a card target, of a bound below 1 and of a relative root are the use case's
   (`RN::test_run`), where `am` made the first three usage errors of the command; the `run` command keeps the usage
   errors. Closed by card `76c49443`.
2. A git failure of a board or story preview's branch lookup is `WorkflowStepFailed`
   (`DY::test_a_board_preview_lets_a_failed_lookup_propagate`, `RN`), where `am` let `GitError` crash the command with no
   envelope (`t:4130`); how the command renders it is the `run` command's. Closed by card `76c49443`.
3. `board_prefix_of` has no production caller yet: the `run` command builds `RunBoard.branch_prefix_of` with it
   (`BX`). Closed by card `76c49443`.
4. The preview's default bound (`max_concurrent` 4 when no flag) is the profile's and the command's, not the use case's
   (`DY::test_a_milestone_preview_echoes_its_bound`); the profile's value is read by card 03.5.8.4's run settings and
   handed over by the command. Closed by card `76c49443`.

Each ends with its closing in the one form `tests/architecture/test_findings_name_their_closing.py` accepts for a card:
the last sentence is exactly ``Closed by card `<8 hex digits>`.``, with nothing after it.

### 7.4 Deviations

None (§3 D2, D4, D7). If the implementer finds an obvious defect while porting, it is fixed with a failing test first
and recorded in `docs/project/engine-deviations.md` in the existing style.

## 8. For the planner

Task order (each its own test cycle and commit; the three gates after each):

1. **Logic.** `already_done_entries.py`, `dry_run_payload.py`, `board_prefix_of.py` and their unit tests (§6.1).
   Produces: `already_done_entries(stories: Iterable[StoryPlan]) -> list[dict[str, str]]`;
   `dry_run_payload(stories, *, repo_dir: Path, branch_prefix: str, base_branch: str, max_concurrent: int =
   DEFAULT_MAX_CONCURRENT) -> dict[str, Any]`; `board_prefix_of(branch_prefix: str | None) -> Callable[[CardNode], str]`.
2. **`BoardPreflightService.read`** and its two `BF` tests (§4.4, §6.3); `preflight` calls it. Every existing `BF` test
   unchanged and green.
3. **`DryRunService`** (§4.5) and `test_dry_run_service.py` (§6.3); `Rig.dry_runs()` in `story_rig.py`.
4. **Contract and controller**: `StartRun.dry_run`, `RunPreviewed`, the export, `RunsController`'s seventh argument and
   dry-run branch (§4.6); `test_commands.py`, `test_results.py`, `test_run.py` (§6.2, §6.4).
5. **The maps** (§7): the rows, aliases, names and Findings; run `uv run pytest -q tests/architecture` before the full
   gates.

Review focus, the inputs most likely to bite that §6 must keep covered: a story preview called inside a running event
loop (§6.4); a preview of a target another run holds (must not answer `Claimed`); a board whose done blocker's branch
lookup fails (must not silently preview on `main`); a one-shot iterator of stories (the payload reads it once); key order
of every row, since `dict` equality ignores it.

---
# 03.5.7.2 runs: the dry runs — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A `StartRun` with `dry_run=True` answers `RunPreviewed` with a preview of a fresh milestone, story or board
run, reading only the board and a done blocker's local branch, and writing nothing.

**Architecture:** Three pure rules (`already_done_entries`, `dry_run_payload`, `board_prefix_of`) in
`unlit/modules/runs/application/logic/`; `BoardPreflightService` gains `read` (the preflight without its claim check)
so the board run and the board preview share one sequence; `DryRunService` composes the board reads, the story census
and the board read into the three previews; `RunsController.run` routes `dry_run` to it and answers `RunPreviewed`.
The test map records where each `am` dry-run test went.

**Tech Stack:** Python 3.12+, pytest, `uv`, `ruff`, `xarch` (architecture checker); fakes in `tests/fakes/`
(`FakeRunsBoard` over `FakeBoardPort`, `FakeWorkflowSteps`, `FakeRunRecords`, `FakeClock`).

**Spec:** `docs/superpowers/specs/03-5-7-2-runs-the-dry-f809f3cb.md` (prepended above, verbatim).

## Global Constraints

- Module `runs`; placement by `uv run xarch where <path>`; pure rules in `application/logic/`, sequences in
  `application/services/`.
- No port is added: the dry run's only I/O is `RunsBoard` and `WorkflowSteps` (through `StoryCensusService` and
  `BoardPreflightService`).
- No `#` comments in `unlit/` or `tests/` (tool directives like `# noqa` stay); the `xarch` guard `no-comments` enforces it.
- Docstrings state the contract only: no history, no implementation, no comparison with `am`.
- `tests/scenario/` is frozen; the `am` pin (`/home/mtts/Code/agent-manager-pin`) is read only.
- Never loosen the profile, a guard, a gate or an existing test; no existing test of `test_board_preflight_service.py`
  changes.
- No test asserts on the wall clock; the clock is `FakeClock` and its `reads` are counted.
- Exact refusal texts: `"a dry run writes nothing and cannot be detached"`; `"a dry run previews a milestone, a story or
  the board and does not apply to a card"`; `"max_concurrent must be at least 1, got <n>"`;
  `f"preflight needs an absolute root, got {root!r}"`; `"a board run needs a base branch"`.
- `StartRun.dry_run: bool = False` is the last field; `RunPreviewed(preview: dict[str, object])` sits after
  `RunDetached` in `results.py` and in `RunResult`; `RunsController.__init__`'s seventh and last argument is
  `dry: DryRunService`.
- Gates, all green after every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Every Findings entry of the test map ends with exactly ``Closed by card `<8 hex digits>`.``
- No deviation section is written (spec §7.4); an obvious defect found while porting is fixed test-first and recorded
  in `docs/project/engine-deviations.md`.

## Review Focus

1. A story preview called inside a running event loop must answer, not raise `RuntimeError`
   (`RN::test_a_story_dry_run_starts_no_event_loop`, Task 4).
2. A preview of a target another live run holds must be previewed, never answered `Claimed`
   (`RN::test_a_dry_run_of_a_claimed_milestone_is_previewed`, `DY::test_a_board_preview_checks_no_claim`, Tasks 3-4).
3. A board whose done blocker's branch lookup fails must raise that `WorkflowStepError`, never silently preview on
   `main` (`DY::test_a_board_preview_lets_a_failed_lookup_propagate`, Task 3; `BF` row `a-failing-lookup`, Task 2).
4. A one-shot iterator of stories feeds both `levels` and `already_done` (`PY::test_the_payload_accepts_a_one_shot_iterator`,
   `AD::test_entries_keep_census_order_and_their_key_order`, Task 1).
5. The key order of every row, which `dict` equality ignores (`PY::test_the_payload_keeps_every_key_order`, the `list(...)`
   assertions of `DY::test_a_board_preview_shows_every_open_milestone_by_level` and
   `DY::test_a_story_preview_shows_only_that_story_with_no_integrate`, Tasks 1 and 3).

## File structure

| File | Change | Responsibility |
|---|---|---|
| `unlit/modules/runs/application/logic/already_done_entries.py` | create | what never enters a dispatch level |
| `unlit/modules/runs/application/logic/dry_run_payload.py` | create | a milestone's preview, wrapping `compute_dry_run_plan` |
| `unlit/modules/runs/application/logic/board_prefix_of.py` | create | a board milestone's branch prefix function |
| `unlit/modules/runs/application/services/board_preflight_service.py` | modify | `read`; `preflight` = `read` + claim check |
| `unlit/modules/runs/application/services/dry_run_service.py` | create | `milestone`, `story`, `board` previews |
| `unlit/modules/runs/contract/commands.py` | modify | `StartRun.dry_run` |
| `unlit/modules/runs/contract/results.py`, `contract/__init__.py` | modify | `RunPreviewed`, in `RunResult`, exported |
| `unlit/modules/runs/application/controller.py` | modify | the dry-run branch of `run` |
| `tests/modules/runs/application/logic/test_already_done_entries.py` | create | `AD` |
| `tests/modules/runs/application/logic/test_dry_run_payload.py` | create | `PY` |
| `tests/modules/runs/application/logic/test_board_prefix_of.py` | create | `BX` |
| `tests/modules/runs/application/services/test_board_preflight_service.py` | modify (append) | `BF`'s two `read` tests |
| `tests/modules/runs/application/services/story_rig.py` | modify | `Rig.dry_runs()` |
| `tests/modules/runs/application/services/test_dry_run_service.py` | create | `DY` |
| `tests/modules/runs/contract/test_commands.py`, `test_results.py` | modify | the new field and variant |
| `tests/modules/runs/application/test_run.py` | modify | `RN`: the dry-run rows and tests |
| `docs/project/engine-test-map/test_cli.md`, `test_runs.md`, `test_base_branch.md`, `test_cli_read_only.md`, `test_orchestrate.md` | modify | rows, aliases, names, Findings 36-39 |

Run every command from the repository root (the worktree). Stop a stuck test with `timeout 600 uv run pytest ...`.

---
### Task 1: The three pure rules

**Files:**
- Create: `unlit/modules/runs/application/logic/already_done_entries.py`
- Create: `unlit/modules/runs/application/logic/dry_run_payload.py`
- Create: `unlit/modules/runs/application/logic/board_prefix_of.py`
- Test: `tests/modules/runs/application/logic/test_already_done_entries.py`
- Test: `tests/modules/runs/application/logic/test_dry_run_payload.py`
- Test: `tests/modules/runs/application/logic/test_board_prefix_of.py`

**Interfaces:**
- Consumes (existing): `is_out_of_play(status)` (`application/logic/card_status.py`); `is_story_closed(story)`,
  `is_subtask_done(subtask)`, `remaining_subtasks(story)` (`application/logic/story_doneness.py`);
  `compute_dry_run_plan(stories, *, repo_dir, branch_prefix, base_branch, max_concurrent) -> DryRunPlan`
  (`application/logic/dry_run_plan.py`, `DryRunPlan.levels`, `.integrate`); `DEFAULT_MAX_CONCURRENT = 4`
  (`domain/settings.py`); `task_stem(card) -> str` (`unlit/kernel/logic/task_stem.py`); `StoryPlan`, `SubtaskPlan`
  (`domain/census.py`); `CardNode` (`domain/published.py`). Test builders: `a_plan_id(n)`, `a_plan_story(n, subtasks,
  status="todo", blocked_by=None)` (title `f"story {a_plan_id(n)}"`), `a_plan_subtask(n, status="todo")` (title
  `f"subtask {n}"`) in `tests/modules/runs/builders.py`.
- Produces: `already_done_entries(stories: Iterable[StoryPlan]) -> list[dict[str, str]]`;
  `dry_run_payload(stories: Iterable[StoryPlan], *, repo_dir: Path, branch_prefix: str, base_branch: str,
  max_concurrent: int = DEFAULT_MAX_CONCURRENT) -> dict[str, Any]`;
  `board_prefix_of(branch_prefix: str | None) -> Callable[[CardNode], str]`.

- [ ] **Step 1: Write the failing test for `already_done_entries`**

Create `tests/modules/runs/application/logic/test_already_done_entries.py`:

```python
import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.already_done_entries import already_done_entries


@pytest.mark.parametrize("story", [
    pytest.param(a_plan_story(1, [a_plan_subtask(11)], status="done"), id="closed"),
    pytest.param(a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "Done")]), id="all-subtasks-done"),
    pytest.param(a_plan_story(1, []), id="no-subtasks"),
    pytest.param(a_plan_story(1, [a_plan_subtask(11, "canceled"), a_plan_subtask(12, "canceled")]),
                 id="all-subtasks-canceled"),
])
def test_a_finished_story_is_one_story_entry_and_its_subtasks_are_not_listed(story):
    assert already_done_entries([story]) == [{"kind": "story", "id": a_plan_id(1), "title": story.title}]


def test_a_done_subtask_of_a_pending_story_names_its_story():
    story = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])

    assert already_done_entries([story]) == [
        {"kind": "subtask", "id": a_plan_id(11), "title": "subtask 11", "story": a_plan_id(1)},
    ]


@pytest.mark.parametrize("status", [
    pytest.param("canceled", id="canceled"),
    pytest.param("archived", id="archived"),
    pytest.param("Canceled", id="any-case"),
])
def test_an_out_of_play_story_is_not_listed(status):
    story = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status=status)

    assert already_done_entries([story]) == []


def test_an_out_of_play_subtask_of_a_pending_story_is_not_listed():
    story = a_plan_story(1, [a_plan_subtask(11, "canceled"), a_plan_subtask(12, "archived"), a_plan_subtask(13)])

    assert already_done_entries([story]) == []


def test_entries_keep_census_order_and_their_key_order():
    pending = a_plan_story(1, [a_plan_subtask(11, "merged"), a_plan_subtask(12)])
    closed = a_plan_story(2, [a_plan_subtask(21)], status="merged")
    later = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32, "done")])

    entries = already_done_entries(iter([pending, closed, later]))

    assert ([entry["id"] for entry in entries], [list(entry) for entry in entries]) == (
        [a_plan_id(11), a_plan_id(2), a_plan_id(32)],
        [["kind", "id", "title", "story"], ["kind", "id", "title"], ["kind", "id", "title", "story"]],
    )
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_already_done_entries.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.already_done_entries'`.

- [ ] **Step 3: Write `already_done_entries`**

Create `unlit/modules/runs/application/logic/already_done_entries.py`:

```python
from collections.abc import Iterable

from unlit.modules.runs.application.logic.card_status import is_out_of_play
from unlit.modules.runs.application.logic.story_doneness import is_story_closed, is_subtask_done, remaining_subtasks
from unlit.modules.runs.domain.census import StoryPlan


def already_done_entries(stories: Iterable[StoryPlan]) -> list[dict[str, str]]:
    """Everything in the census that never enters a dispatch level, in census order.

    A story whose status is out of play (`canceled`, `archived`, any case) is not listed, nor are its subtasks. A story
    that is closed, or that has no remaining subtask, is one `{"kind": "story", "id", "title"}` entry and its subtasks
    are not listed. Otherwise each finished subtask of the story is one `{"kind": "subtask", "id", "title", "story"}`
    entry, `story` its story's id; an out-of-play subtask is not listed. Keys are in the order named.
    """
    entries: list[dict[str, str]] = []
    for story in stories:
        if is_out_of_play(story.status):
            continue
        if is_story_closed(story) or not remaining_subtasks(story):
            entries.append({"kind": "story", "id": story.id, "title": story.title})
            continue
        entries.extend(
            {"kind": "subtask", "id": subtask.id, "title": subtask.title, "story": story.id}
            for subtask in story.subtasks
            if is_subtask_done(subtask)
        )
    return entries
```

- [ ] **Step 4: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_already_done_entries.py`
Expected: `10 passed`.

- [ ] **Step 5: Write the failing test for `dry_run_payload`**

Create `tests/modules/runs/application/logic/test_dry_run_payload.py`. Each test is the `am` test of `tests/test_cli.py`
named in spec §6.1, over the `unlit` builders (so a story's title is `story.title`, not `"story 1"`):

```python
import json
import re
from pathlib import Path

import pytest

from tests.modules.runs.builders import a_plan_id, a_plan_story, a_plan_subtask
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.stack_geometry import subtask_branch
from unlit.modules.runs.domain.census import StoryPlan, SubtaskPlan
from unlit.modules.runs.domain.errors import DependencyCycleError
from unlit.modules.runs.domain.settings import DEFAULT_MAX_CONCURRENT

REPO = Path("/repo")
WORKTREE = "/repo/.claude/worktrees/m3-integrate"


def payload(stories, **overrides: object) -> dict[str, object]:
    given: dict[str, object] = {"repo_dir": REPO, "branch_prefix": "m3", "base_branch": "main"}
    given.update(overrides)
    return dry_run_payload(stories, **given)


def branch(subtask: SubtaskPlan) -> str:
    return subtask_branch("m3", subtask)


def rows(answer: dict) -> dict[str, dict]:
    return {row["story"]: row for level in answer["levels"] for row in level["stories"]}


def three_then_one() -> list[StoryPlan]:
    return [
        a_plan_story(1, [a_plan_subtask(11)]),
        a_plan_story(2, [a_plan_subtask(21)]),
        a_plan_story(3, [a_plan_subtask(31)]),
        a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a_plan_id(1)]),
    ]


def test_the_payload_lists_remaining_subtasks_on_full_list_bases():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12, "done")], status="done")
    b = a_plan_story(
        2, [a_plan_subtask(21, "done"), a_plan_subtask(22), a_plan_subtask(23, "in_progress")],
        status="in_progress", blocked_by=[a.id],
    )

    assert payload([a, b]) == {
        "max_concurrent": 4,
        "levels": [
            {
                "level": 0,
                "concurrent": 1,
                "stories": [
                    {
                        "story": b.id,
                        "title": b.title,
                        "root": branch(a.subtasks[-1]),
                        "subtasks": [
                            {"id": a_plan_id(22), "title": "subtask 22", "status": "todo",
                             "branch": branch(b.subtasks[1]), "base": branch(b.subtasks[0])},
                            {"id": a_plan_id(23), "title": "subtask 23", "status": "in_progress",
                             "branch": branch(b.subtasks[2]), "base": branch(b.subtasks[1])},
                        ],
                    },
                ],
            },
        ],
        "already_done": [
            {"kind": "story", "id": a.id, "title": a.title},
            {"kind": "subtask", "id": a_plan_id(21), "title": "subtask 21", "story": b.id},
        ],
        "integrate": {
            "branch": "m3-integrate",
            "worktree": WORKTREE,
            "order": [{"story": a.id, "tip": branch(a.subtasks[-1])}, {"story": b.id, "tip": branch(b.subtasks[-1])}],
        },
    }


def test_the_payload_keeps_census_order_across_and_within_levels():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id])

    answer = payload([a, b, c])

    assert (
        [level["level"] for level in answer["levels"]],
        [[row["story"] for row in level["stories"]] for level in answer["levels"]],
        [[row["root"] for row in level["stories"]] for level in answer["levels"]],
    ) == ([0, 1], [[a.id, b.id], [c.id]], [["main", "main"], [branch(a.subtasks[-1])]])


def test_a_blocker_cycle_is_refused_before_any_geometry():
    a = a_plan_story(1, [a_plan_subtask(11)], blocked_by=[a_plan_id(2)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])

    with pytest.raises(DependencyCycleError) as caught:
        payload([a, b])

    assert f"#{a.id} -> #{b.id} -> #{a.id}" in str(caught.value)


def test_a_story_with_two_in_milestone_blockers_roots_on_a_merged_base():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31), a_plan_subtask(32)], blocked_by=[a.id, "outside", b.id])
    d = a_plan_story(4, [a_plan_subtask(41)], blocked_by=[a.id])

    answer = payload([a, b, c, d])

    found = rows(answer)
    assert (
        found[c.id]["root"], found[c.id]["merged_from"], [row["base"] for row in found[c.id]["subtasks"]],
        found[a.id]["root"], found[b.id]["root"], found[d.id]["root"],
        ["merged_from" in found[story.id] for story in (a, b, d)],
    ) == (
        "m3/base-00000003", [a.id, b.id], ["m3/base-00000003", branch(c.subtasks[0])],
        "main", "main", branch(a.subtasks[-1]),
        [False, False, False],
    )
    assert json.loads(json.dumps(answer)) == answer


def test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done():
    closed = a_plan_story(1, [a_plan_subtask(11)], status="done")
    finished = a_plan_story(2, [a_plan_subtask(21, "done"), a_plan_subtask(22, "Done")])
    empty = a_plan_story(3, [])

    assert payload([closed, finished, empty]) == {
        "max_concurrent": 4,
        "levels": [],
        "already_done": [
            {"kind": "story", "id": closed.id, "title": closed.title},
            {"kind": "story", "id": finished.id, "title": finished.title},
            {"kind": "story", "id": empty.id, "title": empty.title},
        ],
        "integrate": {
            "branch": "m3-integrate",
            "worktree": WORKTREE,
            "order": [
                {"story": closed.id, "tip": branch(closed.subtasks[-1])},
                {"story": finished.id, "tip": branch(finished.subtasks[-1])},
            ],
        },
    }


def test_integrate_covers_every_story_in_integrate_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])
    empty = a_plan_story(3, [])
    done = a_plan_story(4, [a_plan_subtask(41, "done")], status="done")

    assert payload([b, a, empty, done])["integrate"] == {
        "branch": "m3-integrate",
        "worktree": WORKTREE,
        "order": [
            {"story": a.id, "tip": branch(a.subtasks[-1])},
            {"story": done.id, "tip": branch(done.subtasks[-1])},
            {"story": b.id, "tip": branch(b.subtasks[-1])},
        ],
    }


@pytest.mark.parametrize("bound, concurrent", [(2, [2, 1]), (1, [1, 1]), (3, [3, 1]), (10, [3, 1])])
def test_the_payload_reports_the_bound_and_each_levels_concurrency(bound, concurrent):
    answer = payload(three_then_one(), max_concurrent=bound)

    assert (
        answer["max_concurrent"], [len(level["stories"]) for level in answer["levels"]],
        [level["concurrent"] for level in answer["levels"]],
    ) == (bound, [3, 1], concurrent)


def test_the_payload_defaults_to_four_lanes():
    answer = payload(three_then_one())

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (
        DEFAULT_MAX_CONCURRENT, [3, 1],
    )


def test_the_payload_keeps_every_key_order():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=[a.id, b.id])
    done = a_plan_story(4, [a_plan_subtask(41, "done")], status="done")
    partial = a_plan_story(5, [a_plan_subtask(51, "done"), a_plan_subtask(52)])

    answer = payload([a, b, c, done, partial])

    story_rows = [row for level in answer["levels"] for row in level["stories"]]
    assert (
        list(answer),
        [list(level) for level in answer["levels"]],
        [list(row) for row in story_rows],
        {tuple(subtask) for row in story_rows for subtask in row["subtasks"]},
        [list(entry) for entry in answer["already_done"]],
        list(answer["integrate"]),
        {tuple(entry) for entry in answer["integrate"]["order"]},
    ) == (
        ["max_concurrent", "levels", "already_done", "integrate"],
        [["level", "concurrent", "stories"]] * 2,
        [
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks"],
            ["story", "title", "root", "subtasks", "merged_from"],
        ],
        {("id", "title", "status", "branch", "base")},
        [["kind", "id", "title"], ["kind", "id", "title", "story"]],
        ["branch", "worktree", "order"],
        {("story", "tip")},
    )


def test_the_payload_accepts_a_one_shot_iterator():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a_plan_id(1)])
    done = a_plan_story(3, [a_plan_subtask(31, "done")], status="done")
    stories = [a, b, done]

    from_iterator = payload(iter(stories))

    assert (from_iterator == payload(stories), from_iterator["already_done"] != [],
            [len(level["stories"]) for level in from_iterator["levels"]]) == (True, True, [1, 1])


def test_an_empty_census_gives_an_empty_payload():
    assert payload([]) == {
        "max_concurrent": 4,
        "levels": [],
        "already_done": [],
        "integrate": {"branch": "m3-integrate", "worktree": WORKTREE, "order": []},
    }


def test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch():
    a = a_plan_story(1, [a_plan_subtask(11)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=["not-in-this-milestone"])
    c = a_plan_story(3, [a_plan_subtask(31)], blocked_by=["not-in-this-milestone", a.id])

    roots = {story: row["root"] for story, row in rows(payload([a, b, c])).items()}

    assert roots == {a.id: "main", b.id: "main", c.id: branch(a.subtasks[-1])}


def test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done():
    a = a_plan_story(1, [a_plan_subtask(11, "done"), a_plan_subtask(12)])
    b = a_plan_story(2, [a_plan_subtask(21)], blocked_by=[a.id])
    done = a_plan_story(3, [a_plan_subtask(31, "done")], status="done")
    stories = [a, b, done]
    plan = compute_dry_run_plan(stories, repo_dir=REPO, branch_prefix="m3", base_branch="main", max_concurrent=3)

    assert payload(stories, max_concurrent=3) == {
        "max_concurrent": 3,
        "levels": plan.levels,
        "already_done": [
            {"kind": "subtask", "id": a_plan_id(11), "title": "subtask 11", "story": a.id},
            {"kind": "story", "id": done.id, "title": done.title},
        ],
        "integrate": plan.integrate,
    }


def test_a_relative_repo_dir_is_refused():
    with pytest.raises(ValueError, match=re.escape("worktree_for needs an absolute repo_dir, got PosixPath('repo')")):
        payload([a_plan_story(1, [a_plan_subtask(11)])], repo_dir=Path("repo"))
```

- [ ] **Step 6: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_dry_run_payload.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.dry_run_payload'`.

- [ ] **Step 7: Write `dry_run_payload`**

Create `unlit/modules/runs/application/logic/dry_run_payload.py`:

```python
from collections.abc import Iterable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.already_done_entries import already_done_entries
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.domain.census import StoryPlan
from unlit.modules.runs.domain.settings import DEFAULT_MAX_CONCURRENT


def dry_run_payload(
    stories: Iterable[StoryPlan],
    *,
    repo_dir: Path,
    branch_prefix: str,
    base_branch: str,
    max_concurrent: int = DEFAULT_MAX_CONCURRENT,
) -> dict[str, Any]:
    """A milestone's preview: `{"max_concurrent", "levels", "already_done", "integrate"}`, keys in that order.

    `stories` is read once. `levels` and `integrate` are `compute_dry_run_plan`'s over the same stories and arguments,
    `already_done` is `already_done_entries`', and `max_concurrent` is echoed as given. It raises what
    `compute_dry_run_plan` raises (`DependencyCycleError` for a blocker cycle, `ValueError` for a relative `repo_dir`)
    and nothing else.
    """
    stories = list(stories)
    plan = compute_dry_run_plan(
        stories, repo_dir=repo_dir, branch_prefix=branch_prefix, base_branch=base_branch, max_concurrent=max_concurrent,
    )
    return {
        "max_concurrent": max_concurrent,
        "levels": plan.levels,
        "already_done": already_done_entries(stories),
        "integrate": plan.integrate,
    }
```

- [ ] **Step 8: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_dry_run_payload.py`
Expected: `17 passed`.

- [ ] **Step 9: Write the failing test for `board_prefix_of`**

Create `tests/modules/runs/application/logic/test_board_prefix_of.py`:

```python
import pytest

from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.domain.published import CardNode

MILESTONE_ID = "cbe34d00-1111-4000-8000-000000000000"


def a_milestone(status: str = "todo", card_id: str = MILESTONE_ID) -> CardNode:
    return CardNode(id=card_id, title="Milestone 14: run the board", status=status)


def test_without_a_prefix_it_is_the_milestones_own_stem():
    assert board_prefix_of(None)(a_milestone()) == "milestone-14-run-the-cbe34d00"


def test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim():
    prefix = board_prefix_of("sprint9")(a_milestone())

    assert (prefix, prefix != "sprint9") == ("sprint9-milestone-14-run-the-cbe34d00", True)


@pytest.mark.parametrize("branch_prefix, expected", [
    pytest.param(None, "milestone-14-run-the-cbe34d00", id="derived"),
    pytest.param("sprint9", "sprint9-milestone-14-run-the-cbe34d00", id="given"),
])
@pytest.mark.parametrize("status", ["done", "merged", "canceled"])
def test_status_is_ignored_so_a_finished_milestone_keeps_its_prefix(status, branch_prefix, expected):
    assert board_prefix_of(branch_prefix)(a_milestone(status)) == expected


@pytest.mark.parametrize("branch_prefix", [pytest.param(None, id="derived"), pytest.param("sprint9", id="given")])
def test_an_id_task_stem_cannot_read_raises_its_value_error(branch_prefix):
    with pytest.raises(ValueError, match="not a card id: 'm1'"):
        board_prefix_of(branch_prefix)(a_milestone(card_id="m1"))
```

- [ ] **Step 10: Run it to verify it fails**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_prefix_of.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.logic.board_prefix_of'`.

- [ ] **Step 11: Write `board_prefix_of`**

Create `unlit/modules/runs/application/logic/board_prefix_of.py`. It returns a function and calls none it is given,
which is what the `no-callbacks` guard allows a logic file:

```python
from collections.abc import Callable

from unlit.kernel.logic.task_stem import task_stem
from unlit.modules.runs.domain.published import CardNode


def board_prefix_of(branch_prefix: str | None) -> Callable[[CardNode], str]:
    """How a board run derives one milestone's branch prefix.

    The answer maps a milestone card to `task_stem(card)` when `branch_prefix` is `None`, else to
    `f"{branch_prefix}-{task_stem(card)}"`, never `branch_prefix` alone. It reads only the card's `title` and `id`,
    never its `status`; an id `task_stem` cannot read raises `task_stem`'s `ValueError`. Checking the prefix (blank,
    shared) is `board_prefixes`'s.
    """

    def prefix_of(card: CardNode) -> str:
        stem = task_stem(card)
        return stem if branch_prefix is None else f"{branch_prefix}-{stem}"

    return prefix_of
```

- [ ] **Step 12: Run it to verify it passes**

Run: `uv run pytest -q tests/modules/runs/application/logic/test_board_prefix_of.py`
Expected: `10 passed`.

- [ ] **Step 13: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green (`pytest` reports only passes; `ruff` prints `All checks passed!`; `xarch` prints
`OK: no violations`).

- [ ] **Step 14: Commit**

```bash
git add unlit/modules/runs/application/logic/already_done_entries.py unlit/modules/runs/application/logic/dry_run_payload.py \
  unlit/modules/runs/application/logic/board_prefix_of.py tests/modules/runs/application/logic/test_already_done_entries.py \
  tests/modules/runs/application/logic/test_dry_run_payload.py tests/modules/runs/application/logic/test_board_prefix_of.py
git commit -m "feat(runs): already_done_entries, dry_run_payload and board_prefix_of, the dry runs' pure rules"
```

---

### Task 2: `BoardPreflightService.read`

**Files:**
- Modify: `unlit/modules/runs/application/services/board_preflight_service.py` (whole file below)
- Test: `tests/modules/runs/application/services/test_board_preflight_service.py` (append; nothing existing changes)

**Interfaces:**
- Consumes: the file's existing imports and `BoardPreflight` (`domain/preflight.py`). The test file's existing helpers:
  `a_rig()`, `Rig.seed(n, *, blocked_by=(), status="todo", done_children=False)`, `Rig.branch(n, present)`,
  `Rig.hold_every_card()`, `Rig.behind()`, `Rig.lookups()`, `Rig.run(**overrides)`, `Rig.service()`, `a_holder(key)`,
  `lookup(branch)`, `two_independent`, `a_cycle`, `a_done_blocker_root`, `two_open_blockers`, `NOTHING_BEHIND`,
  `ROOT`, and the imports already at its top (`BoardError`, `ClaimedError`, `DependencyCycleError`,
  `MilestoneBlockersError`, `WorkflowStepError`, `a_board_prefix`, `a_plan_id`, `Path`, `pytest`).
- Produces: `BoardPreflightService.read(*, root: Path, base_branch: str | None, branch_prefix_of: Callable[[CardNode],
  str], max_concurrent: int = 1) -> BoardPreflight` — `preflight` without the claim check; reads neither `RunRecords`
  nor the clock. `preflight` keeps its signature and answers.

- [ ] **Step 1: Write the failing tests**

Append to the end of `tests/modules/runs/application/services/test_board_preflight_service.py`:

```python


def test_read_answers_what_preflight_answers_without_the_claim_check():
    unclaimed = a_rig()
    unclaimed.seed(1)
    unclaimed.seed(2, blocked_by=(1,))
    expected = unclaimed.run()
    rig = a_rig()
    rig.seed(1)
    rig.seed(2, blocked_by=(1,))
    rig.records.claims = (a_holder(f"card:{a_plan_id(1)}"),)

    pre = rig.service().read(root=ROOT, base_branch="main", branch_prefix_of=a_board_prefix, max_concurrent=2)

    assert (pre, rig.behind()) == (expected, NOTHING_BEHIND)
    with pytest.raises(ClaimedError):
        rig.run()


def a_board_down(rig: Rig) -> None:
    rig.seed(1)
    rig.board.down = True


def a_failing_lookup(rig: Rig) -> None:
    a_done_blocker_root(rig)
    rig.branch(1, WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git"))


@pytest.mark.parametrize("seed, overrides, error", [
    pytest.param(two_independent, {"max_concurrent": 0}, ValueError, id="bound-zero"),
    pytest.param(two_independent, {"base_branch": ""}, ValueError, id="blank-base"),
    pytest.param(two_independent, {"root": Path("repo")}, ValueError, id="relative-root"),
    pytest.param(a_board_down, {}, BoardError, id="board-down"),
    pytest.param(a_cycle, {}, DependencyCycleError, id="a-milestone-cycle"),
    pytest.param(two_independent, {"branch_prefix_of": lambda card: "same"}, ValueError, id="a-shared-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, id="two-open-blockers"),
    pytest.param(a_failing_lookup, {}, WorkflowStepError, id="a-failing-lookup"),
])
def test_read_refuses_what_preflight_refuses_before_the_claim_check(seed, overrides, error):
    given: dict[str, object] = {
        "root": ROOT, "base_branch": "main", "branch_prefix_of": a_board_prefix, "max_concurrent": 2,
    }
    given.update(overrides)
    refusals = []
    for call in ("read", "preflight"):
        rig = a_rig()
        seed(rig)
        rig.hold_every_card()
        with pytest.raises(error) as caught:
            getattr(rig.service(), call)(**given)
        refusals.append((type(caught.value), str(caught.value), rig.behind()))

    assert refusals == [(error, refusals[0][1], NOTHING_BEHIND)] * 2
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py -k "test_read_"`
Expected: 9 failures, each `AttributeError: 'BoardPreflightService' object has no attribute 'read'`.

- [ ] **Step 3: Write `read` and make `preflight` call it**

Replace the whole of `unlit/modules/runs/application/services/board_preflight_service.py` with:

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
    `RunRecords`, with time from `Clock`; it writes nothing through any of them and refreshes nothing. `read` is the same
    stage without the claim check, for a preview."""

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
        """What stage 1 of a board run of the repository at `root`, an absolute path, read and decided: `read`, then the
        claim check.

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
        pre = self.read(root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent)
        if pre.milestones:
            holder = self._records.live_claim(board_claims(pre.milestones, pre.prefixes), excluding=None)
            if holder is not None:
                raise ClaimedError(holder, self._clock.now())
        return pre

    def read(
        self,
        *,
        root: Path,
        base_branch: str | None,
        branch_prefix_of: Callable[[CardNode], str],
        max_concurrent: int = 1,
    ) -> BoardPreflight:
        """Everything `preflight` reads, refuses and answers, in the same order, except the claim check.

        `RunRecords` and the clock are never read, and nothing is written through any port: the board is read once,
        and each unlanded, not open direct blocker's integrate branch is looked up once, as `ref_exists(root,
        "refs/heads/<branch>")`. The refusals are `preflight`'s up to `MilestoneBlockersError`, with the same texts, and
        the answer is the `BoardPreflight` `preflight` answers for the same board when no claim is held.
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
        return BoardPreflight(
            root=root,
            base_branch=base_branch,
            max_concurrent=max_concurrent,
            levels=levels,
            milestones=milestones,
            prefixes=prefixes,
            bases=bases,
            levels_payload=[
                {"level": index, "milestones": [card.id for card in level]} for index, level in enumerate(levels)
            ],
        )
```

- [ ] **Step 4: Run the whole file to verify every test passes**

Run: `uv run pytest -q tests/modules/runs/application/services/test_board_preflight_service.py`
Expected: `45 passed` (the 36 existing tests unchanged, plus 9).

- [ ] **Step 5: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green (`pytest` reports only passes; `ruff` prints `All checks passed!`; `xarch` prints
`OK: no violations`).

- [ ] **Step 6: Commit**

```bash
git add unlit/modules/runs/application/services/board_preflight_service.py \
  tests/modules/runs/application/services/test_board_preflight_service.py
git commit -m "feat(runs): BoardPreflightService.read is the board preflight without its claim check"
```

---

### Task 3: `DryRunService`

**Files:**
- Create: `unlit/modules/runs/application/services/dry_run_service.py`
- Modify: `tests/modules/runs/application/services/story_rig.py` (an import and `Rig.dry_runs`)
- Test: `tests/modules/runs/application/services/test_dry_run_service.py`

**Interfaces:**
- Consumes: Task 1's `already_done_entries`, `dry_run_payload`, `board_prefix_of`; Task 2's
  `BoardPreflightService.read`; existing `find_milestone(roots, needle) -> CardNode`, `find_story(roots, needle) ->
  StoryMatch` (`.milestone`, `.story`), `flatten_milestone(card) -> Census`, `compute_dry_run_plan`,
  `StoryCensusService(steps).story_census(tree, story, *, root, branch_prefix) -> Census`, `RunsBoard.roots(*,
  repo_dir)`, `RunsBoard.tree(card_id, *, repo_dir)`. Test seeds in `board_seeds.py`: `MILESTONE` (`a_plan_id(900)`,
  titled `"Milestone 3: orchestration"`, seeded by `a_bare_rig()` with no children), `PREFIX = "m3"`,
  `seed_story(board, milestone, n, *, subtasks=1, status="todo", subtask_status=None, blocked_by=())` (story
  `a_plan_id(n)` titled `f"Story {n}"`, subtask `k` is `a_plan_id(10 * n + k)` titled `f"Story {n} subtask {k}"`),
  `seed_board_milestone(board, n, story, *, blocked_by=(), status="todo")` (milestone `a_plan_id(n)` titled
  `f"Milestone {n}"`, one story `a_plan_id(story)` with one subtask), `branch_of(board, card_id)`.
- Produces: `DryRunService(board: RunsBoard, census: StoryCensusService, board_preflight: BoardPreflightService)` with
  `milestone(milestone: str, *, root: Path, base_branch: str, branch_prefix: str, max_concurrent: int) -> dict[str, Any]`,
  `story(story: str, *, root: Path, base_branch: str, branch_prefix: str) -> dict[str, Any]`,
  `board(*, root: Path, base_branch: str, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int) ->
  dict[str, Any]`; `Rig.dry_runs() -> DryRunService` in `story_rig.py`.

- [ ] **Step 1: Give the rig its dry runs**

In `tests/modules/runs/application/services/story_rig.py`, after the line
`from unlit.modules.runs.application.services.detach_run_service import DetachRunService` add:

```python
from unlit.modules.runs.application.services.dry_run_service import DryRunService
```

and, directly above `    def board_runs(self, milestones: MilestoneRun | None = None) -> BoardRunService:`, add the method:

```python
    def dry_runs(self) -> DryRunService:
        return DryRunService(self.board, StoryCensusService(self.steps), self.board_preflights())

```

- [ ] **Step 2: Write the failing tests**

Create `tests/modules/runs/application/services/test_dry_run_service.py`. "Nothing written" is `behind(rig) ==
NOTHING_WRITTEN`: the board's `writes` empty, no journal entry other than `ref_exists`, the clock never read; the
expected lookups are asserted apart with `lookups(rig)`:

```python
import re
from datetime import timedelta
from pathlib import Path
from typing import Any

import pytest

from tests.fakes.fake_board_port import FakeBoardPort
from tests.modules.runs.application.services.board_seeds import (
    MILESTONE,
    PREFIX,
    branch_of,
    seed_board_milestone,
    seed_story,
)
from tests.modules.runs.application.services.story_rig import NOW, ROOT, Rig, a_bare_rig
from tests.modules.runs.builders import a_plan_id
from unlit.modules.runs.application.logic.board_prefix_of import board_prefix_of
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.logic.worktree_path import worktree_for
from unlit.modules.runs.domain.claims import ClaimHolder
from unlit.modules.runs.domain.errors import (
    BoardError,
    CensusOrderError,
    DependencyCycleError,
    MilestoneBlockersError,
    MilestoneNotFoundError,
    StoryBlockedError,
    StoryNotFoundError,
    WorkflowStepError,
)
from unlit.modules.runs.domain.published import CardNode

S1, S2, S3 = a_plan_id(1), a_plan_id(2), a_plan_id(3)
M1, M2, M3 = a_plan_id(901), a_plan_id(902), a_plan_id(903)
NOTHING_WRITTEN = ([], [], 0)
SPRINT = board_prefix_of("sprint9")
DERIVED = board_prefix_of(None)


def journal_names(rig: Rig) -> list[str]:
    return [entry[0] for entry in rig.journal]


def behind(rig: Rig) -> tuple[list, list[str], int]:
    return rig.board.board.writes, [name for name in journal_names(rig) if name != "ref_exists"], rig.clock.reads


def lookups(rig: Rig) -> list[tuple]:
    return [entry[1:] for entry in rig.journal if entry[0] == "ref_exists"]


def milestone_preview(rig: Rig, milestone: str = MILESTONE, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX, "max_concurrent": 4}
    given.update(overrides)
    return rig.dry_runs().milestone(milestone, **given)


def story_preview(rig: Rig, story: str = S2, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix": PREFIX}
    given.update(overrides)
    return rig.dry_runs().story(story, **given)


def board_preview(rig: Rig, **overrides: Any) -> dict[str, Any]:
    given: dict[str, Any] = {"root": ROOT, "base_branch": "main", "branch_prefix_of": DERIVED, "max_concurrent": 4}
    given.update(overrides)
    return rig.dry_runs().board(**given)


def a_chain_rig() -> Rig:
    rig = a_bare_rig()
    seed_story(rig.board.board, MILESTONE, 1, subtasks=2)
    seed_story(rig.board.board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(rig.board.board, MILESTONE, 3, subtasks=2, blocked_by=[S2])
    return rig


def rows_of(answer: dict[str, Any]) -> dict[str, dict[str, Any]]:
    return {row["story"]: row for level in answer["levels"] for row in level["stories"]}


def stories_by_level(answer: dict[str, Any]) -> list[list[str]]:
    return [[row["story"] for row in level["stories"]] for level in answer["levels"]]


def test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip():
    rig = a_chain_rig()
    board = rig.board.board

    def subtask(card_id: str, base: str) -> dict[str, str]:
        card = board.cards[card_id]
        return {"id": card_id, "title": card.title, "status": "todo", "branch": branch_of(board, card_id), "base": base}

    answer = milestone_preview(rig)

    assert (list(answer), stories_by_level(answer), [level["concurrent"] for level in answer["levels"]]) == (
        ["max_concurrent", "levels", "already_done", "integrate"], [[S1], [S2], [S3]], [1, 1, 1],
    )
    assert [row for level in answer["levels"] for row in level["stories"]] == [
        {"story": S1, "title": "Story 1", "root": "main", "subtasks": [
            subtask(a_plan_id(11), "main"), subtask(a_plan_id(12), branch_of(board, a_plan_id(11))),
        ]},
        {"story": S2, "title": "Story 2", "root": branch_of(board, a_plan_id(12)), "subtasks": [
            subtask(a_plan_id(21), branch_of(board, a_plan_id(12))), subtask(a_plan_id(22), branch_of(board, a_plan_id(21))),
        ]},
        {"story": S3, "title": "Story 3", "root": branch_of(board, a_plan_id(22)), "subtasks": [
            subtask(a_plan_id(31), branch_of(board, a_plan_id(22))), subtask(a_plan_id(32), branch_of(board, a_plan_id(31))),
        ]},
    ]
    assert (answer["already_done"], lookups(rig), behind(rig)) == ([], [], NOTHING_WRITTEN)


def test_done_work_is_already_done_and_still_anchors_the_stack():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S2])
    board.cards[a_plan_id(21)].status = "done"

    answer = milestone_preview(rig)

    rows = rows_of(answer)
    assert (
        answer["already_done"], stories_by_level(answer), rows[S2]["root"],
        [each["id"] for each in rows[S2]["subtasks"]], [each["base"] for each in rows[S2]["subtasks"]], rows[S3]["root"],
    ) == (
        [
            {"kind": "story", "id": S1, "title": "Story 1"},
            {"kind": "subtask", "id": a_plan_id(21), "title": "Story 2 subtask 1", "story": S2},
        ],
        [[S2], [S3]],
        branch_of(board, a_plan_id(12)),
        [a_plan_id(22)],
        [branch_of(board, a_plan_id(21))],
        branch_of(board, a_plan_id(22)),
    )
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_milestone_preview_shows_the_integrate_plan_over_every_story():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1, subtasks=2, status="done")
    seed_story(board, MILESTONE, 2, subtasks=2, blocked_by=[S1])
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S2])

    answer = milestone_preview(rig)

    assert answer["integrate"] == {
        "branch": "m3-integrate",
        "worktree": str(worktree_for(ROOT, "m3-integrate")),
        "order": [
            {"story": S1, "tip": branch_of(board, a_plan_id(12))},
            {"story": S2, "tip": branch_of(board, a_plan_id(22))},
            {"story": S3, "tip": branch_of(board, a_plan_id(32))},
        ],
    }
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_title_piece_names_the_same_milestone_as_its_id():
    rig = a_chain_rig()

    assert milestone_preview(rig, "orchestration") == milestone_preview(rig, MILESTONE)


@pytest.mark.parametrize("bound", [4, 3])
def test_a_milestone_preview_echoes_its_bound(bound):
    rig = a_chain_rig()

    answer = milestone_preview(rig, max_concurrent=bound)

    assert (answer["max_concurrent"], [level["concurrent"] for level in answer["levels"]]) == (bound, [1, 1, 1])


def test_a_story_blocked_by_two_stories_previews_on_a_merged_base():
    rig = a_bare_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 1)
    seed_story(board, MILESTONE, 2)
    seed_story(board, MILESTONE, 3, subtasks=2, blocked_by=[S1, S2])

    answer = milestone_preview(rig)

    rows = rows_of(answer)
    assert (
        rows[S3]["merged_from"], rows[S3]["root"], rows[S3]["subtasks"][0]["base"],
        "merged_from" in rows[S1], "merged_from" in rows[S2],
    ) == ([S1, S2], "m3/base-00000003", "m3/base-00000003", False, False)
    assert behind(rig) == NOTHING_WRITTEN


def a_sibling_cycle(rig: Rig) -> None:
    seed_story(rig.board.board, MILESTONE, 4, blocked_by=[a_plan_id(5)])
    seed_story(rig.board.board, MILESTONE, 5, blocked_by=[a_plan_id(4)])


def a_board_down(rig: Rig) -> None:
    rig.board.down = True


def nothing(rig: Rig) -> None:
    return None


@pytest.mark.parametrize("seed, needle, overrides, error, match, calls", [
    pytest.param(nothing, "Milestone 404", {}, MilestoneNotFoundError, 'no milestone card matching "Milestone 404"',
                 [("roots", False)], id="unknown-milestone"),
    pytest.param(a_sibling_cycle, MILESTONE, {}, CensusOrderError, f"cyclic blocked_by among siblings: {a_plan_id(4)}, {a_plan_id(5)}",
                 [("roots", False), ("tree", False)], id="sibling-cycle"),
    pytest.param(nothing, MILESTONE, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0", [],
                 id="bound-zero"),
    pytest.param(nothing, MILESTONE, {"root": Path("repo")}, ValueError,
                 "preflight needs an absolute root, got PosixPath('repo')", [], id="relative-root"),
    pytest.param(a_board_down, MILESTONE, {}, BoardError, "the board is down", [], id="board-down"),
])
def test_a_milestone_preview_refusal_reads_and_writes_nothing(seed, needle, overrides, error, match, calls):
    rig = a_chain_rig()
    seed(rig)

    with pytest.raises(error, match=re.escape(match)):
        milestone_preview(rig, needle, **overrides)

    assert (rig.board.board.calls, lookups(rig), behind(rig)) == (calls, [], NOTHING_WRITTEN)


def seed_story_board(board: FakeBoardPort) -> None:
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11))
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2)
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status="done")
    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), blocked_by=[a_plan_id(21)])
    board.add_card("s3: cols three", parent_id=S2, card_id=a_plan_id(23), blocked_by=[a_plan_id(22)])


def a_story_rig() -> Rig:
    rig = a_bare_rig()
    seed_story_board(rig.board.board)
    return rig


def test_a_story_preview_shows_only_that_story_with_no_integrate():
    rig = a_story_rig()
    board = rig.board.board

    answer = story_preview(rig)

    assert list(answer) == ["max_concurrent", "levels", "already_done", "integrate"]
    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": S2,
            "title": "Story S: cols",
            "root": "main",
            "subtasks": [
                {"id": a_plan_id(22), "title": "s2: cols two", "status": "todo",
                 "branch": branch_of(board, a_plan_id(22)), "base": branch_of(board, a_plan_id(21))},
                {"id": a_plan_id(23), "title": "s3: cols three", "status": "todo",
                 "branch": branch_of(board, a_plan_id(23)), "base": branch_of(board, a_plan_id(22))},
            ],
        }]}],
        "already_done": [{"kind": "subtask", "id": a_plan_id(21), "title": "s1: cols one", "story": S2}],
        "integrate": None,
    }
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def a_story_behind(rig: Rig, blocker_status: str) -> str:
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status=blocker_status)
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done" if blocker_status == "done" else "todo")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, blocked_by=[S1])
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21))
    return branch_of(board, a_plan_id(11))


@pytest.mark.parametrize("blocker_status, tip_exists, rooted_on_tip, looked_up", [
    pytest.param("done", True, True, True, id="done-tip-local"),
    pytest.param("done", False, False, True, id="done-tip-gone"),
    pytest.param("canceled", None, False, False, id="canceled-blocker"),
])
def test_a_story_preview_roots_the_story_where_the_real_run_would(blocker_status, tip_exists, rooted_on_tip, looked_up):
    rig = a_bare_rig()
    tip = a_story_behind(rig, blocker_status)
    if tip_exists is not None:
        rig.steps.refs[f"refs/heads/{tip}"] = tip_exists
    root = tip if rooted_on_tip else "main"

    answer = story_preview(rig)

    assert answer == {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": S2,
            "title": "Story S: cols",
            "root": root,
            "subtasks": [{"id": a_plan_id(21), "title": "s1: cols one", "status": "todo",
                          "branch": branch_of(rig.board.board, a_plan_id(21)), "base": root}],
        }]}],
        "already_done": [],
        "integrate": None,
    }
    assert (lookups(rig), behind(rig)) == ([(ROOT, f"refs/heads/{tip}")] if looked_up else [], NOTHING_WRITTEN)


def test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers():
    rig = a_bare_rig()
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1, status="done")
    board.add_card("a1: rows", parent_id=S1, card_id=a_plan_id(11), status="done")
    board.add_card("Story B: cells", parent_id=MILESTONE, card_id=S2, status="done")
    board.add_card("b1: cells", parent_id=S2, card_id=a_plan_id(21), status="done")
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S3, blocked_by=[S2, S1])
    board.add_card("s1: cols one", parent_id=S3, card_id=a_plan_id(31))
    rig.steps.refs.update({
        f"refs/heads/{branch_of(board, a_plan_id(11))}": True, f"refs/heads/{branch_of(board, a_plan_id(21))}": True,
    })

    answer = story_preview(rig, S3)

    (level,) = answer["levels"]
    (row,) = level["stories"]
    assert (row["story"], row["root"], row["merged_from"], row["subtasks"][0]["base"], answer["already_done"]) == (
        S3, "m3/base-00000003", [S1, S2], "m3/base-00000003", [],
    )
    assert behind(rig) == NOTHING_WRITTEN


@pytest.mark.parametrize("story_status, subtask_status, already_done", [
    pytest.param("todo", "done", [{"kind": "story", "id": S2, "title": "Story S: cols"}], id="todo-done"),
    pytest.param("done", "done", [{"kind": "story", "id": S2, "title": "Story S: cols"}], id="done-done"),
    pytest.param("canceled", "todo", [], id="canceled-todo"),
])
def test_a_story_with_nothing_to_run_previews_no_level(story_status, subtask_status, already_done):
    rig = a_bare_rig()
    board = rig.board.board
    board.add_card("Story A: rows", parent_id=MILESTONE, card_id=S1)
    board.add_card("Story S: cols", parent_id=MILESTONE, card_id=S2, status=story_status)
    board.add_card("s1: cols one", parent_id=S2, card_id=a_plan_id(21), status=subtask_status)
    board.add_card("s2: cols two", parent_id=S2, card_id=a_plan_id(22), status=subtask_status, blocked_by=[a_plan_id(21)])

    answer = story_preview(rig)

    assert (answer, behind(rig)) == (
        {"max_concurrent": 1, "levels": [], "already_done": already_done, "integrate": None}, NOTHING_WRITTEN,
    )


def test_a_story_preview_refuses_an_open_blocker_before_any_lookup():
    rig = a_story_rig()
    rig.board.board.add_card("Story T: cells", parent_id=MILESTONE, card_id=S3, blocked_by=[S1])
    rig.board.board.add_card("t1: cells", parent_id=S3, card_id=a_plan_id(31))

    with pytest.raises(StoryBlockedError) as caught:
        story_preview(rig, S3)

    assert (caught.value.story_id, caught.value.blockers, rig.journal, behind(rig)) == (
        S3, (S1,), [], NOTHING_WRITTEN,
    )


@pytest.mark.parametrize("needle", [
    pytest.param("no such story", id="none"),
    pytest.param("Story", id="several"),
    pytest.param(MILESTONE, id="milestone"),
    pytest.param("orchestration", id="milestone title"),
    pytest.param(a_plan_id(21), id="subtask"),
])
def test_a_story_preview_refuses_a_needle_that_is_not_one_story(needle):
    rig = a_story_rig()

    with pytest.raises(StoryNotFoundError):
        story_preview(rig, needle)

    assert (rig.board.board.calls, rig.journal, behind(rig)) == ([("roots", False)], [], NOTHING_WRITTEN)


def test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone():
    rig = a_story_rig()
    board = rig.board.board
    seed_story(board, MILESTONE, 5, blocked_by=[a_plan_id(6)])
    seed_story(board, MILESTONE, 6, blocked_by=[a_plan_id(5)])

    with pytest.raises(CensusOrderError, match=re.escape(f"{a_plan_id(5)}, {a_plan_id(6)}")):
        story_preview(rig)

    assert (rig.journal, behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_story_preview_lets_a_failed_lookup_propagate():
    rig = a_bare_rig()
    tip = a_story_behind(rig, "done")
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.steps.refs[f"refs/heads/{tip}"] = failure

    with pytest.raises(WorkflowStepError) as caught:
        story_preview(rig)

    assert (caught.value is failure, lookups(rig), behind(rig)) == (
        True, [(ROOT, f"refs/heads/{tip}")], NOTHING_WRITTEN,
    )


def stem_of(n: int, title: str | None = None) -> str:
    return DERIVED(CardNode(id=a_plan_id(n), title=f"Milestone {n}" if title is None else title, status="todo"))


def expected_entry(
    rig: Rig, n: int, prefix: str, base: str, max_concurrent: int = 4,
) -> dict[str, Any]:
    tree = rig.board.tree(a_plan_id(n), repo_dir=ROOT)
    return {
        "milestone_id": a_plan_id(n),
        "title": f"Milestone {n}",
        "branch_prefix": prefix,
        "base_branch": base,
        "plan": dry_run_payload(
            flatten_milestone(tree).stories, repo_dir=ROOT, branch_prefix=prefix, base_branch=base,
            max_concurrent=max_concurrent,
        ),
    }


def keys_anywhere(value: object) -> set[str]:
    if isinstance(value, dict):
        return set(value) | {key for each in value.values() for key in keys_anywhere(each)}
    if isinstance(value, list):
        return {key for each in value for key in keys_anywhere(each)}
    return set()


def test_a_board_preview_shows_every_open_milestone_by_level():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig)

    assert answer == {
        "board": True,
        "max_concurrent": 4,
        "levels": [
            {"level": 0, "milestones": [expected_entry(rig, 901, stem_of(901), "main")]},
            {"level": 1, "milestones": [expected_entry(rig, 902, stem_of(902), f"{stem_of(901)}-integrate")]},
        ],
    }
    assert (
        list(answer), [list(level) for level in answer["levels"]],
        [list(entry) for level in answer["levels"] for entry in level["milestones"]],
        {"ok", "run_id"} & keys_anywhere(answer),
    ) == (
        ["board", "max_concurrent", "levels"], [["level", "milestones"]] * 2,
        [["milestone_id", "title", "branch_prefix", "base_branch", "plan"]] * 2,
        set(),
    )
    assert (lookups(rig), behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(902,))
    done_branch = f"sprint9-{stem_of(901)}-integrate"
    rig.steps.refs[f"refs/heads/{done_branch}"] = False
    second = f"sprint9-{stem_of(902)}"

    answer = board_preview(rig, branch_prefix_of=SPRINT, max_concurrent=2)

    assert answer == {
        "board": True,
        "max_concurrent": 2,
        "levels": [
            {"level": 0, "milestones": [expected_entry(rig, 902, second, "main", 2)]},
            {"level": 1, "milestones": [
                expected_entry(rig, 903, f"sprint9-{stem_of(903)}", f"{second}-integrate", 2),
            ]},
        ],
    }
    assert (lookups(rig), behind(rig)) == ([(ROOT, f"refs/heads/{done_branch}")], NOTHING_WRITTEN)


def test_an_empty_board_previews_no_levels():
    rig = a_bare_rig()

    assert (board_preview(rig), lookups(rig), behind(rig)) == (
        {"board": True, "max_concurrent": 4, "levels": []}, [], NOTHING_WRITTEN,
    )


def test_independent_milestones_preview_on_the_base_branch():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)

    answer = board_preview(rig)

    assert (
        [[entry["base_branch"] for entry in level["milestones"]] for level in answer["levels"]], lookups(rig),
    ) == ([["main", "main"]], [])


@pytest.mark.parametrize("prefix_of, blocker_prefix", [
    pytest.param(DERIVED, stem_of(901), id="derived-prefix"),
    pytest.param(SPRINT, f"sprint9-{stem_of(901)}", id="given-prefix"),
])
def test_a_milestone_previews_on_its_open_blockers_integrate_branch(prefix_of, blocker_prefix):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig, branch_prefix_of=prefix_of)

    (entry,) = answer["levels"][1]["milestones"]
    (row,) = entry["plan"]["levels"][0]["stories"]
    assert (entry["base_branch"], row["root"], row["subtasks"][0]["base"], lookups(rig)) == (
        f"{blocker_prefix}-integrate", f"{blocker_prefix}-integrate", f"{blocker_prefix}-integrate", [],
    )


@pytest.mark.parametrize("present, base", [
    pytest.param(True, f"{stem_of(901)}-integrate", id="branch-kept"),
    pytest.param(False, "main", id="branch-gone"),
])
def test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally(present, base):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    rig.steps.refs[f"refs/heads/{stem_of(901)}-integrate"] = present

    answer = board_preview(rig)

    assert (answer["levels"][0]["milestones"][0]["base_branch"], lookups(rig)) == (
        base, [(ROOT, f"refs/heads/{stem_of(901)}-integrate")],
    )


@pytest.mark.parametrize("status", ["merged", "canceled", "archived"])
def test_a_landed_blocker_is_never_looked_up(status):
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status=status)
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))

    answer = board_preview(rig)

    assert ([[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]],
            answer["levels"][0]["milestones"][0]["base_branch"], lookups(rig)) == ([[M2]], "main", [])


def test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52, status="merged")
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902, 99))

    answer = board_preview(rig)

    entries = {entry["milestone_id"]: entry for level in answer["levels"] for entry in level["milestones"]}
    assert (set(entries), entries[M1]["base_branch"], entries[M3]["base_branch"], lookups(rig)) == (
        {M1, M3}, "main", f"{stem_of(901)}-integrate", [],
    )


def seed_milestone_card(rig: Rig, card_id: str, title: str, story: int, **fields: Any) -> None:
    status = fields.get("status", "todo")
    rig.board.board.add_card(title, card_id=card_id, **fields)
    seed_story(rig.board.board, card_id, story, status="done" if status == "done" else "todo")


TWIN = "00000385-0000-4000-8000-000000000001"


def a_milestone_cycle(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51, blocked_by=(902,))
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))


def a_non_uuid_milestone(rig: Rig) -> None:
    seed_milestone_card(rig, "not-a-uuid", "Milestone x", 51)


def a_shared_derived_prefix(rig: Rig) -> None:
    seed_milestone_card(rig, M1, "Milestone twin", 51)
    seed_milestone_card(rig, TWIN, "Milestone twin", 52)


def two_open_blockers(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51)
    seed_board_milestone(rig.board.board, 902, 52)
    seed_board_milestone(rig.board.board, 903, 53, blocked_by=(901, 902))


def a_blocker_sharing_a_prefix(rig: Rig) -> None:
    seed_milestone_card(rig, M1, "Milestone twin", 51, status="done")
    seed_milestone_card(rig, TWIN, "Milestone twin", 52, blocked_by=[M1])


def one_milestone(rig: Rig) -> None:
    seed_board_milestone(rig.board.board, 901, 51)


@pytest.mark.parametrize("seed, overrides, error, match", [
    pytest.param(a_milestone_cycle, {}, DependencyCycleError, "dependency cycle among milestones", id="milestone-cycle"),
    pytest.param(a_non_uuid_milestone, {}, ValueError, "not a card id: 'not-a-uuid'", id="non-uuid-milestone"),
    pytest.param(a_shared_derived_prefix, {}, ValueError, "share the branch prefix", id="shared-derived-prefix"),
    pytest.param(two_open_blockers, {}, MilestoneBlockersError, "chain them", id="two-open-blockers"),
    pytest.param(a_blocker_sharing_a_prefix, {}, ValueError, "share the branch prefix", id="blocker-shares-a-prefix"),
    pytest.param(one_milestone, {"max_concurrent": 0}, ValueError, "max_concurrent must be at least 1, got 0",
                 id="bound-zero"),
    pytest.param(one_milestone, {"base_branch": ""}, ValueError, "a board run needs a base branch", id="blank-base"),
])
def test_a_board_preview_refusal_writes_nothing(seed, overrides, error, match):
    rig = a_bare_rig()
    seed(rig)

    with pytest.raises(error, match=re.escape(match)):
        board_preview(rig, **overrides)

    assert (rig.journal, behind(rig)) == ([], NOTHING_WRITTEN)


def test_a_board_preview_lets_a_failed_lookup_propagate():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51, status="done")
    seed_board_milestone(rig.board.board, 902, 52, blocked_by=(901,))
    failure = WorkflowStepError("fatal: not a git repository (or any of the parent directories): .git")
    rig.steps.refs[f"refs/heads/{stem_of(901)}-integrate"] = failure

    with pytest.raises(WorkflowStepError) as caught:
        board_preview(rig)

    assert (caught.value is failure, lookups(rig), behind(rig)) == (
        True, [(ROOT, f"refs/heads/{stem_of(901)}-integrate")], NOTHING_WRITTEN,
    )


def test_a_board_preview_checks_no_claim():
    rig = a_bare_rig()
    seed_board_milestone(rig.board.board, 901, 51)
    rig.records.claims = (
        ClaimHolder(key=f"card:{M1}", run_id="20260930T075900Z-0000beef", pid=4242, host="box",
                    heartbeat_at=NOW - timedelta(seconds=12)),
    )

    answer = board_preview(rig)

    assert ([[entry["milestone_id"] for entry in level["milestones"]] for level in answer["levels"]], behind(rig)) == (
        [[M1]], NOTHING_WRITTEN,
    )
```

- [ ] **Step 3: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/services/test_dry_run_service.py`
Expected: collection error, `ModuleNotFoundError: No module named 'unlit.modules.runs.application.services.dry_run_service'`
(raised from `story_rig.py`'s new import).

- [ ] **Step 4: Write `DryRunService`**

Create `unlit/modules/runs/application/services/dry_run_service.py`:

```python
from collections.abc import Callable
from pathlib import Path
from typing import Any

from unlit.modules.runs.application.logic.already_done_entries import already_done_entries
from unlit.modules.runs.application.logic.dry_run_payload import dry_run_payload
from unlit.modules.runs.application.logic.dry_run_plan import compute_dry_run_plan
from unlit.modules.runs.application.logic.find_milestone import find_milestone
from unlit.modules.runs.application.logic.find_story import find_story
from unlit.modules.runs.application.logic.flatten_milestone import flatten_milestone
from unlit.modules.runs.application.ports.runs_board import RunsBoard
from unlit.modules.runs.application.services.board_preflight_service import BoardPreflightService
from unlit.modules.runs.application.services.story_census_service import StoryCensusService
from unlit.modules.runs.domain.published import CardNode


class DryRunService:
    """Previews a fresh milestone, story or board run. It reads the board through `RunsBoard` and a done blocker's local
    branch through `WorkflowSteps.ref_exists`, by way of the two services it is given, and nothing else: it writes
    nothing, takes no claim or lease, reads no clock and refreshes no git. Construction does nothing."""

    def __init__(self, board: RunsBoard, census: StoryCensusService, board_preflight: BoardPreflightService) -> None:
        self._board = board
        self._census = census
        self._board_preflight = board_preflight

    def milestone(
        self, milestone: str, *, root: Path, base_branch: str, branch_prefix: str, max_concurrent: int,
    ) -> dict[str, Any]:
        """The preview of a fresh run of the milestone `milestone` names (its id, its title or a piece of its title):
        `dry_run_payload` of its census under `branch_prefix`, from `base_branch`, at `max_concurrent` lanes.

        In this order, an earlier refusal winning: `ValueError` for a `max_concurrent` below 1, then for a relative
        `root`, both before the board is read; `BoardError` from the roots, read once; `MilestoneNotFoundError`;
        `BoardError` from the milestone's tree, read once; `CensusOrderError` for a sibling cycle;
        `DependencyCycleError` for a blocker cycle. Git is never asked.
        """
        if max_concurrent < 1:
            raise ValueError(f"max_concurrent must be at least 1, got {max_concurrent}")
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        found = find_milestone(self._board.roots(repo_dir=root), milestone)
        census = flatten_milestone(self._board.tree(found.id, repo_dir=root))
        return dry_run_payload(
            census.stories, repo_dir=root, branch_prefix=branch_prefix, base_branch=base_branch,
            max_concurrent=max_concurrent,
        )

    def story(self, story: str, *, root: Path, base_branch: str, branch_prefix: str) -> dict[str, Any]:
        """The preview of a fresh run of the one story `story` names: `{"max_concurrent": 1, "levels", "already_done",
        "integrate": None}`, keys in that order.

        `levels` is `compute_dry_run_plan`'s at one lane over the story run's census, so the story alone, rooted where
        the story run would root it; a done blocker it stacks on has no row. `already_done` lists the story's own
        entries only. In this order, an earlier refusal winning: `ValueError` for a relative `root`, before the board
        is read; `BoardError` from the roots, read once; `StoryNotFoundError`; `BoardError` from the milestone's tree,
        read once; then what `StoryCensusService.story_census` raises (`CensusOrderError`, `DependencyCycleError`,
        `StoryBlockedError` before any git, a `WorkflowStepError` of a lookup).
        """
        if not root.is_absolute():
            raise ValueError(f"preflight needs an absolute root, got {root!r}")
        match = find_story(self._board.roots(repo_dir=root), story)
        tree = self._board.tree(match.milestone.id, repo_dir=root)
        plan = self._census.story_census(tree, match.story, root=root, branch_prefix=branch_prefix)
        preview = compute_dry_run_plan(
            plan.stories, repo_dir=root, branch_prefix=branch_prefix, base_branch=base_branch, max_concurrent=1,
        )
        return {
            "max_concurrent": 1,
            "levels": preview.levels,
            "already_done": already_done_entries([each for each in plan.stories if each.id == match.story.id]),
            "integrate": None,
        }

    def board(
        self, *, root: Path, base_branch: str, branch_prefix_of: Callable[[CardNode], str], max_concurrent: int,
    ) -> dict[str, Any]:
        """The preview of a fresh board run: `{"board": True, "max_concurrent", "levels"}`, keys in that order.

        `levels` holds one `{"level": i, "milestones": [...]}` per level of the open milestones; each milestone is
        `{"milestone_id", "title", "branch_prefix", "base_branch", "plan"}`, `plan` its own `dry_run_payload` under its
        prefix from its base. A done milestone drops out. It raises what `BoardPreflightService.read` raises, and holds
        no `ok` and no `run_id`.
        """
        pre = self._board_preflight.read(
            root=root, base_branch=base_branch, branch_prefix_of=branch_prefix_of, max_concurrent=max_concurrent,
        )
        return {
            "board": True,
            "max_concurrent": max_concurrent,
            "levels": [
                {
                    "level": index,
                    "milestones": [
                        {
                            "milestone_id": card.id,
                            "title": card.title,
                            "branch_prefix": pre.prefixes[card.id],
                            "base_branch": pre.bases[card.id],
                            "plan": dry_run_payload(
                                flatten_milestone(card).stories, repo_dir=root, branch_prefix=pre.prefixes[card.id],
                                base_branch=pre.bases[card.id], max_concurrent=max_concurrent,
                            ),
                        }
                        for card in level
                    ],
                }
                for index, level in enumerate(pre.levels)
            ],
        }
```

- [ ] **Step 5: Run them to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/services/test_dry_run_service.py`
Expected: `49 passed`.

- [ ] **Step 6: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green (`pytest` reports only passes; `ruff` prints `All checks passed!`; `xarch` prints
`OK: no violations`).

- [ ] **Step 7: Commit**

```bash
git add unlit/modules/runs/application/services/dry_run_service.py tests/modules/runs/application/services/story_rig.py \
  tests/modules/runs/application/services/test_dry_run_service.py
git commit -m "feat(runs): DryRunService previews a fresh milestone, story or board run and writes nothing"
```

---

### Task 4: `StartRun.dry_run`, `RunPreviewed` and the controller

**Files:**
- Modify: `unlit/modules/runs/contract/commands.py`, `unlit/modules/runs/contract/results.py`,
  `unlit/modules/runs/contract/__init__.py`, `unlit/modules/runs/application/controller.py`
- Test: `tests/modules/runs/contract/test_commands.py`, `tests/modules/runs/contract/test_results.py`,
  `tests/modules/runs/application/test_run.py`

**Interfaces:**
- Consumes: Task 3's `DryRunService` and `Rig.dry_runs()`. `story_rig.py` constants `A`, `B`, `A1`, `A2`, `B1`,
  `A1_BRANCH`, `A2_BRANCH`, `B1_BRANCH`, `INTEGRATION`, `INTEGRATION_WORKTREE`; `test_run.py`'s own `RUN`, `start`,
  `controller`, `MILESTONE_RUN`, `M1`, `S1`, `M1_INTEGRATION`, `a_one_milestone_board`, `a_claimed_milestone`.
- Produces: `StartRun.dry_run: bool = False` (last field); `RunPreviewed(preview: dict[str, object])` exported from
  `unlit.modules.runs.contract` and in `RunResult` after `RunDetached`; `RunsController(card, story, milestone, board,
  detached, detached_board, dry)`.

- [ ] **Step 1: Write the failing contract tests**

In `tests/modules/runs/contract/test_commands.py`:

Replace
```python
          "harness_timeout", "harness_timeouts", "detach"]
```
with
```python
          "harness_timeout", "harness_timeouts", "detach", "dry_run"]
```

Replace
```python
            first.harness_timeouts, first.detach) == ((), False, None, None, None, {}, False)
```
with
```python
            first.harness_timeouts, first.detach, first.dry_run) == ((), False, None, None, None, {}, False, False)
```

Replace
```python
        start != dataclasses.replace(start, detach=True),
    ] == [True] * 9
```
with
```python
        start != dataclasses.replace(start, detach=True),
        start != dataclasses.replace(start, dry_run=True),
    ] == [True] * 10
```

In `tests/modules/runs/contract/test_results.py`:

In the import list, after `    RunIsLive,` add `    RunPreviewed,`.

After the table row
```python
    pytest.param(lambda: RunDetached({"run_id": "r1", "pid": 4242, "log": "/data/runs/r1/run.log", "detached": True}),
                 id="a detached run"),
```
add
```python
    pytest.param(lambda: RunPreviewed({"board": True, "max_concurrent": 4, "levels": []}), id="a previewed run"),
```

After the line `        RunDetached({"pid": 1}) != RunReported({"pid": 1}),` add
```python
        RunPreviewed({"levels": []}) != RunPreviewed({"levels": [{"level": 0}]}),
        RunPreviewed({"levels": []}) != RunReported({"levels": []}),
```
and change `    ] == [True] * 27` to `    ] == [True] * 29`.

Append at the end of the file:
```python


def test_a_previewed_run_is_a_run_result():
    assert RunPreviewed in get_args(RunResult)
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/contract`
Expected: collection error in `test_results.py`, `ImportError: cannot import name 'RunPreviewed'`; and (once that
passes) `test_start_run_defaults_and_field_order` fails on the field list.

- [ ] **Step 3: Add the field and the variant**

In `unlit/modules/runs/contract/commands.py`, replace the end of `StartRun`'s docstring
```python
    `harness_timeouts`. With `detach`, a fresh run's engine runs in a detached child and the start answers at once.
    """
```
with
```python
    `harness_timeouts`. With `detach`, a fresh run's engine runs in a detached child and the start answers at once.
    With `dry_run`, nothing runs and nothing is written: the answer is a preview of the target's run, and every run-only
    value (`commands`, `allow_no_verification`, `launcher`, `isolation_warning`, `harness_timeout`, `harness_timeouts`)
    is not read.
    """
```
and after the last field `    detach: bool = False` add `    dry_run: bool = False`.

In `unlit/modules/runs/contract/results.py`, directly after the `RunDetached` class (after its
`    payload: dict[str, object]` line and the two blank lines), add:
```python
@dataclass(frozen=True)
class RunPreviewed:
    """Nothing ran and nothing was written; `preview` is what a fresh run of the target would do: a milestone's or a
    story's `max_concurrent`, `levels`, `already_done` and `integrate` (`None` for a story), or the board's `board`,
    `max_concurrent` and `levels`, each level's milestones with their own plan."""

    preview: dict[str, object]


```
In the `RunResult` union, after `    | RunDetached` add `    | RunPreviewed`. Replace its docstring
```python
"""What starting a run answers: `RunReported` with the run's report, `RunDetached` with a detached run's hand-off, or the
one variant naming why it stopped short."""
```
with
```python
"""What starting a run answers: `RunReported` with the run's report, `RunDetached` with a detached run's hand-off,
`RunPreviewed` with a dry run's preview, or the one variant naming why it stopped short."""
```

In `unlit/modules/runs/contract/__init__.py`, in the `from unlit.modules.runs.contract.results import (` list, after
`    RunIsLive,` add `    RunPreviewed,`; in `__all__`, after `    "RunMilestone",` add `    "RunPreviewed",`.

- [ ] **Step 4: Run them to verify they pass**

Run: `uv run pytest -q tests/modules/runs/contract`
Expected: `30 passed`.

- [ ] **Step 5: Write the failing use-case tests**

In `tests/modules/runs/application/test_run.py`:

Change the first import line `import dataclasses` to two lines:
```python
import asyncio
import dataclasses
```

In the `from tests.modules.runs.application.services.story_rig import (` list, after `    A2_BRANCH,` add
```python
    B1,
    B1_BRANCH,
```
after `    CLEAN_MERGE,` add
```python
    INTEGRATION,
    INTEGRATION_WORKTREE,
```
and after `    A,` add `    B,`.

In the `from unlit.modules.runs.contract import (` list, after `    RunMilestone,` add `    RunPreviewed,`.

Directly above `def handed(run_id: str) -> dict[str, object]:` add:
```python
A_ROW = {
    "story": A,
    "title": "Story 1",
    "root": "main",
    "subtasks": [
        {"id": A1, "title": "Story 1 subtask 1", "status": "todo", "branch": A1_BRANCH, "base": "main"},
        {"id": A2, "title": "Story 1 subtask 2", "status": "todo", "branch": A2_BRANCH, "base": A1_BRANCH},
    ],
}
MILESTONE_PREVIEW = {
    "max_concurrent": 1,
    "levels": [{"level": 0, "concurrent": 1, "stories": [
        A_ROW,
        {"story": B, "title": "Story 2", "root": "main", "subtasks": [
            {"id": B1, "title": "Story 2 subtask 1", "status": "todo", "branch": B1_BRANCH, "base": "main"},
        ]},
    ]}],
    "already_done": [],
    "integrate": {
        "branch": INTEGRATION,
        "worktree": str(INTEGRATION_WORKTREE),
        "order": [{"story": A, "tip": A2_BRANCH}, {"story": B, "tip": B1_BRANCH}],
    },
}
STORY_PREVIEW = {
    "max_concurrent": 1,
    "levels": [{"level": 0, "concurrent": 1, "stories": [A_ROW]}],
    "already_done": [],
    "integrate": None,
}
DETACHED_DRY_RUN = "a dry run writes nothing and cannot be detached"
CARD_DRY_RUN = "a dry run previews a milestone, a story or the board and does not apply to a card"


def board_previewed(rig: Rig) -> dict[str, object]:
    tip = board_tip(rig.board.board, 901, 51)
    plan = {
        "max_concurrent": 1,
        "levels": [{"level": 0, "concurrent": 1, "stories": [{
            "story": a_plan_id(51), "title": "Story 51", "root": "main", "subtasks": [
                {"id": S1, "title": "Story 51 subtask 1", "status": "todo", "branch": tip, "base": "main"},
            ],
        }]}],
        "already_done": [],
        "integrate": {
            "branch": M1_INTEGRATION, "worktree": str(worktree_for(ROOT, M1_INTEGRATION)),
            "order": [{"story": a_plan_id(51), "tip": tip}],
        },
    }
    return {
        "board": True,
        "max_concurrent": 1,
        "levels": [{"level": 0, "milestones": [{
            "milestone_id": M1, "title": "Milestone 901", "branch_prefix": board_prefix(901), "base_branch": "main",
            "plan": plan,
        }]}],
    }

```

In `controller(rig)`, replace
```python
        rig.detach_runs(), rig.detach_boards(),
    )
```
with
```python
        rig.detach_runs(), rig.detach_boards(), rig.dry_runs(),
    )
```

In `RUN`, directly above the row `    pytest.param(a_rig, start(RunStory("no such story", PREFIX)),` add:
```python
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True), RunPreviewed(MILESTONE_PREVIEW),
                 id="a milestone is previewed"),
    pytest.param(a_rig, start(RunStory(A, PREFIX), dry_run=True), RunPreviewed(STORY_PREVIEW), id="a story is previewed"),
    pytest.param(a_one_milestone_board, start(RunBoard(a_board_prefix), dry_run=True),
                 RunPreviewed(board_previewed(a_one_milestone_board())), id="a board is previewed"),
    pytest.param(a_milestone_rig, start(MILESTONE_RUN, dry_run=True, detach=True), RunRefused(DETACHED_DRY_RUN),
                 id="a detached dry run is refused"),
    pytest.param(a_rig, start(RunCard(A1, PREFIX), dry_run=True), RunRefused(CARD_DRY_RUN), id="a card dry run is refused"),
```

Append at the end of the file:
```python
REFUSED_ALIKE_BY_A_DRY_RUN = [
    "an unknown story",
    "a story behind an open blocker",
    "an unknown milestone",
    "stories that block each other",
    "milestones that block each other",
    "a milestone behind two open milestones",
    "milestone-bound-zero",
    "board-blank-base",
    "a board that is down",
]
"""The ids of the `RUN` rows whose refusal a preview of the same target gives too."""


@pytest.mark.parametrize("row", REFUSED_ALIKE_BY_A_DRY_RUN)
def test_a_refusal_is_the_same_with_or_without_dry_run(row):
    given, when, then = next(each.values for each in RUN if each.id == row)
    rig = given()

    answer = controller(rig).run(dataclasses.replace(when, dry_run=True))

    assert (answer, {"hold", "record_run", "refresh_repository"} & {entry[0] for entry in rig.journal}) == (then, set())


RUN_ONLY = {
    "commands": ("pytest",),
    "allow_no_verification": True,
    "launcher": "bwrap",
    "isolation_warning": "weak",
    "harness_timeout": 60.0,
    "harness_timeouts": {"review": 90.0},
}


@pytest.mark.parametrize("given, target", [
    pytest.param(a_milestone_rig, MILESTONE_RUN, id="milestone"),
    pytest.param(a_rig, RunStory(A, PREFIX), id="story"),
    pytest.param(a_one_milestone_board, RunBoard(a_board_prefix), id="board"),
])
def test_a_dry_run_reads_no_run_only_value(given, target):
    plain = controller(given()).run(start(target, dry_run=True))

    loaded = controller(given()).run(start(target, dry_run=True, **RUN_ONLY))

    assert (type(plain), loaded) == (RunPreviewed, plain)


def test_a_dry_run_of_a_claimed_milestone_is_previewed():
    rig = a_claimed_milestone()

    answer = controller(rig).run(start(MILESTONE_RUN, dry_run=True))

    assert (answer, rig.clock.reads) == (RunPreviewed(MILESTONE_PREVIEW), 0)


def test_a_story_dry_run_starts_no_event_loop():
    async def inside_a_loop() -> object:
        return controller(a_rig()).run(start(RunStory(A, PREFIX), dry_run=True))

    assert asyncio.run(inside_a_loop()) == RunPreviewed(STORY_PREVIEW)
```

- [ ] **Step 6: Run them to verify they fail**

Run: `uv run pytest -q tests/modules/runs/application/test_run.py`
Expected: every test fails with `TypeError: RunsController.__init__() takes 7 positional arguments but 8 were given`.

- [ ] **Step 7: Route `dry_run` in the controller**

In `unlit/modules/runs/application/controller.py`:

After `from unlit.modules.runs.application.services.detach_run_service import DetachRunService` add
```python
from unlit.modules.runs.application.services.dry_run_service import DryRunService
```
In the `from unlit.modules.runs.contract import (` list, after `    RunMilestone,` add `    RunPreviewed,`.

Replace
```python
        detached_board: DetachBoardService,
    ) -> None:
```
with
```python
        detached_board: DetachBoardService,
        dry: DryRunService,
    ) -> None:
```
and after `        self._detached_board = detached_board` add `        self._dry = dry`.

Replace
```python
        every `BaseException` that is not an `Exception`, propagates unchanged.
        """
        try:
            if cmd.detach:
```
with
```python
        every `BaseException` that is not an `Exception`, propagates unchanged.

        With `cmd.dry_run` nothing runs and nothing is written: `detach` is refused first, as `RunRefused("a dry run
        writes nothing and cannot be detached")`, then a card target, as `RunRefused("a dry run previews a milestone, a
        story or the board and does not apply to a card")`, both before anything is read; otherwise the answer is
        `RunPreviewed` with the preview of the target's fresh run. A preview reads no run-only value, checks no claim
        and starts no event loop; its refusals are the run's, each mapped to the variant the run's gets.
        """
        try:
            if cmd.dry_run:
                return self._previewed(cmd)
            if cmd.detach:
```

Directly above `    def _started(self, cmd: StartRun) -> dict[str, Any]:` add:
```python
    def _previewed(self, cmd: StartRun) -> RunResult:
        target = cmd.target
        if cmd.detach:
            return RunRefused("a dry run writes nothing and cannot be detached")
        if isinstance(target, RunCard):
            return RunRefused("a dry run previews a milestone, a story or the board and does not apply to a card")
        if isinstance(target, RunStory):
            return RunPreviewed(self._dry.story(
                target.story, root=cmd.root, base_branch=cmd.base_branch, branch_prefix=target.branch_prefix,
            ))
        if isinstance(target, RunMilestone):
            return RunPreviewed(self._dry.milestone(
                target.milestone, root=cmd.root, base_branch=cmd.base_branch, branch_prefix=target.branch_prefix,
                max_concurrent=target.max_concurrent,
            ))
        return RunPreviewed(self._dry.board(
            root=cmd.root, base_branch=cmd.base_branch, branch_prefix_of=target.branch_prefix_of,
            max_concurrent=target.max_concurrent,
        ))

```

- [ ] **Step 8: Run them to verify they pass**

Run: `uv run pytest -q tests/modules/runs/application/test_run.py tests/modules/runs/contract`
Expected: `98 passed` (68 in `test_run.py`, 30 in the contract).

- [ ] **Step 9: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green (`pytest` reports only passes; `ruff` prints `All checks passed!`; `xarch` prints
`OK: no violations`).
`xarch`'s `scenario-coverage` guard is satisfied by the `RUN` rows whose `then` is `RunPreviewed`.

- [ ] **Step 10: Commit**

```bash
git add unlit/modules/runs/contract/commands.py unlit/modules/runs/contract/results.py unlit/modules/runs/contract/__init__.py \
  unlit/modules/runs/application/controller.py tests/modules/runs/contract/test_commands.py \
  tests/modules/runs/contract/test_results.py tests/modules/runs/application/test_run.py
git commit -m "feat(runs): StartRun.dry_run is answered as RunPreviewed by RunsController.run"
```

---

### Task 5: The test map

**Files:**
- Modify: `docs/project/engine-test-map/test_cli.md` (Source, Findings 36-39, Where each name went, abbreviations, rows)
- Modify: `docs/project/engine-test-map/test_runs.md` (alias `PY`, rows `:379`, `:408`)
- Modify: `docs/project/engine-test-map/test_base_branch.md` (row `:120`, Finding 2's closing)
- Modify: `docs/project/engine-test-map/test_cli_read_only.md` (row `:200`)
- Modify: `docs/project/engine-test-map/test_orchestrate.md` (Finding 44)
- Test: `tests/architecture/test_map_rows_name_real_tests.py`, `tests/architecture/test_findings_name_their_closing.py`

**Interfaces:**
- Consumes: every test name of Tasks 1-4 (the meta-test resolves each `ALIAS::name`).
- Produces: nothing code reads.

The edits are mechanical and many (66 rows of `test_cli.md` alone), so they are made by one script that refuses to run
if any anchor is missing or ambiguous. It keys each table row on the `:<line>` suffix of its `am` test name and
rewrites the row's verdict, `unlit` test and note cells; every other edit is an exact, unique text replacement. The
`README.md` counts table is not touched (spec §7.2).

- [ ] **Step 1: Confirm the meta-tests are green before the edit**

Run: `timeout 600 uv run pytest -q tests/architecture/test_map_rows_name_real_tests.py tests/architecture/test_findings_name_their_closing.py`
Expected: all pass.

- [ ] **Step 2: Apply the map edits**

Run from the repository root (the script exits with a message naming the anchor if anything does not match, and
then nothing after that edit is written; rerun on a clean `git checkout docs/project/engine-test-map` after fixing):

```bash
uv run python - <<'EOF'
from pathlib import Path

MAPS = Path("docs/project/engine-test-map")


def edit(name: str, old: str, new: str) -> None:
    path = MAPS / name
    text = path.read_text()
    if text.count(old) != 1:
        raise SystemExit(f"{name}: expected one {old[:60]!r}, found {text.count(old)}")
    path.write_text(text.replace(old, new))


def rows(name: str, changes: dict[str, tuple[str, str, str]]) -> None:
    path = MAPS / name
    lines = path.read_text().splitlines(keepends=True)
    seen: set[str] = set()
    for index, line in enumerate(lines):
        if not line.startswith("| `test_"):
            continue
        first = line.split("|")[1].strip()
        number = first.rstrip("`").rsplit(":", 1)[-1]
        if number in changes:
            verdict, tests, note = changes[number]
            lines[index] = "|" + "|".join(f" {cell} " if cell else " " for cell in (first, verdict, tests, note)) + "|\n"
            seen.add(number)
    missing = set(changes) - seen
    if missing:
        raise SystemExit(f"{name}: no rows for {sorted(missing)}")
    path.write_text("".join(lines))


def py(test: str) -> str:
    return f"`PY::{test}`"


def dy(test: str) -> str:
    return f"`DY::{test}`"


def bx(test: str) -> str:
    return f"`BX::{test}`"


FAKES = "CLI and real `brd`/git → the service over fakes; \"writes nothing\" → the journal and the board's `writes`"
COMMAND = "card 03.5.8.5: the `run` command"
DETACH_TOO = f"{COMMAND}; the use case refuses too: `RN::test_run` row `a detached dry run is refused`"

CLI_ROWS = {
    "955": ("moved", py("test_the_payload_lists_remaining_subtasks_on_full_list_bases"), ""),
    "1018": ("moved", py("test_the_payload_keeps_census_order_across_and_within_levels"), ""),
    "1035": ("moved", py("test_a_blocker_cycle_is_refused_before_any_geometry"), ""),
    "1047": ("moved", py("test_a_story_with_two_in_milestone_blockers_roots_on_a_merged_base"),
             "`cli.render` round trip → `json` round trip"),
    "1079": ("moved", py("test_a_milestone_with_nothing_left_has_no_levels_and_lists_every_story_as_done"), ""),
    "1113": ("moved", py("test_integrate_covers_every_story_in_integrate_order"), ""),
    "1150": ("moved", py("test_the_payload_reports_the_bound_and_each_levels_concurrency"), ""),
    "1168": ("moved", py("test_the_payload_defaults_to_four_lanes"), ""),
    "1175": ("moved", py("test_the_payload_keeps_every_key_order"), ""),
    "1209": ("moved", py("test_the_payload_accepts_a_one_shot_iterator"), ""),
    "1229": ("moved", py("test_an_empty_census_gives_an_empty_payload"), ""),
    "1245": ("moved", py("test_a_blocker_outside_the_milestone_roots_the_story_on_the_base_branch"), ""),
    "2728": ("reshaped", f"{dy('test_a_milestone_preview_stacks_each_story_on_the_previous_ones_tip')}, `RN::test_run`",
             f"{FAKES}; row `a milestone is previewed`"),
    "2776": ("reshaped", dy("test_done_work_is_already_done_and_still_anchors_the_stack"), FAKES),
    "2821": ("reshaped", dy("test_a_milestone_preview_shows_the_integrate_plan_over_every_story"), FAKES),
    "2855": ("reshaped", dy("test_a_title_piece_names_the_same_milestone_as_its_id"), FAKES),
    "2870": ("reshaped", dy("test_a_milestone_preview_echoes_its_bound"),
             "row `4`; the default 4 is the profile's (card 03.5.8.4)"),
    "2891": ("reshaped", dy("test_a_milestone_preview_echoes_its_bound"),
             "row `3`; the default 4 is the profile's (card 03.5.8.4)"),
    "2934": ("reshaped", dy("test_a_milestone_preview_refusal_reads_and_writes_nothing"), "row `sibling-cycle`"),
    "2980": ("reshaped", f"{py('test_a_blocker_cycle_is_refused_before_any_geometry')}, `RN::test_run`",
             "row `stories that block each other`; through the board a sibling cycle is `CensusOrderError`, the trail"
             " is the payload's"),
    "3005": ("reshaped", dy("test_a_story_blocked_by_two_stories_previews_on_a_merged_base"), FAKES),
    "3041": ("reshaped", dy("test_a_milestone_preview_refusal_reads_and_writes_nothing"), "row `unknown-milestone`"),
    "3050": ("left", "", COMMAND),
    "3061": ("left", "", COMMAND),
    "3093": ("left", "", COMMAND),
    "3336": ("moved", bx("test_without_a_prefix_it_is_the_milestones_own_stem"), ""),
    "3344": ("moved", bx("test_a_given_prefix_is_joined_to_the_stem_and_never_used_verbatim"), ""),
    "3354": ("moved", bx("test_status_is_ignored_so_a_finished_milestone_keeps_its_prefix"), ""),
    "3430": ("left", "", COMMAND),
    "3450": ("left", "", COMMAND),
    "3482": ("left", "", COMMAND),
    "3575": ("reshaped", dy("test_a_board_preview_shows_every_open_milestone_by_level"), FAKES),
    "3681": ("reshaped", dy("test_a_board_preview_derives_prefixes_from_a_given_prefix_and_drops_done_milestones"), FAKES),
    "3735": ("reshaped", dy("test_an_empty_board_previews_no_levels"), "the exit code is the `run` command's"),
    "3750": ("reshaped", dy("test_a_board_preview_shows_every_open_milestone_by_level"), "the key lists and `keys_anywhere`"),
    "3788": ("reshaped", dy("test_independent_milestones_preview_on_the_base_branch"), FAKES),
    "3826": ("reshaped", dy("test_a_milestone_previews_on_its_open_blockers_integrate_branch"),
             "rows `derived-prefix`, `given-prefix`"),
    "3891": ("reshaped", dy("test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally"),
             "rows `branch-kept`, `branch-gone`"),
    "3932": ("reshaped", dy("test_a_landed_blocker_is_never_looked_up"), "rows `merged`, `canceled`, `archived`"),
    "3970": ("reshaped", dy("test_the_one_open_blocker_among_landed_and_unknown_ones_is_the_base"), FAKES),
    "4051": ("reshaped", dy("test_a_board_preview_refusal_writes_nothing"),
             "the envelope's `type` and exit code are the `run` command's"),
    "4086": ("reshaped", dy("test_a_milestone_previews_on_a_done_blockers_branch_only_while_it_exists_locally"),
             "the lookup is `refs/heads/<branch>`, so a tag does not count; real git is `workflow`'s `ref_exists` tests"
             " and the replay"),
    "4130": ("reshaped", dy("test_a_board_preview_lets_a_failed_lookup_propagate"),
             "a git failure is `WorkflowStepError`, answered `WorkflowStepFailed` (Finding 37)"),
    "16060": ("reshaped", dy("test_a_story_preview_shows_only_that_story_with_no_integrate"), FAKES),
    "16120": ("reshaped", dy("test_a_story_preview_roots_the_story_where_the_real_run_would"),
              "rows `done-tip-local`, `done-tip-gone`, `canceled-blocker`"),
    "16168": ("reshaped", dy("test_a_story_preview_roots_on_a_merged_base_for_two_done_blockers"), FAKES),
    "16202": ("reshaped", dy("test_a_story_with_nothing_to_run_previews_no_level"),
              "rows `todo-done`, `done-done`, `canceled-todo`"),
    "16225": ("reshaped", dy("test_a_story_preview_refuses_an_open_blocker_before_any_lookup"), FAKES),
    "16245": ("reshaped", dy("test_a_story_preview_refuses_a_needle_that_is_not_one_story"),
              "rows `none`, `several`, `milestone`, `milestone title`, `subtask`"),
    "16266": ("reshaped", dy("test_a_story_preview_refuses_a_cycle_anywhere_in_the_milestone"),
              "two stories block each other on the board, so the census refuses with `CensusOrderError`; `am` patched"
              " the census"),
    "16539": ("left", "", f"{COMMAND}; the use case's half is `RN::test_run` rows `a story is previewed` / `an unknown"
              " story`, `a story behind an open blocker`"),
    "16562": ("left", "", f"{COMMAND}; the use case's half is `RN::test_run` rows `a story is previewed` / `an unknown"
              " story`, `a story behind an open blocker`"),
    "17163": ("left", "", f"{COMMAND}; the use case's half is `RN::test_a_dry_run_reads_no_run_only_value`"),
    "17892": ("left", "", f"{COMMAND}; the use case's half is `RN::test_a_dry_run_reads_no_run_only_value`"),
    "17916": ("left", "", COMMAND),
    "14288": ("left", "", DETACH_TOO),
    "14334": ("left", "", DETACH_TOO),
    "15953": ("left", "", COMMAND),
    "15962": ("left", "", DETACH_TOO),
    "12064": ("reshaped",
              "`R::test_reading_writes_nothing`, `RR::test_reading_writes_nothing`, `RL::test_reading_writes_nothing`,"
              " `RN::test_a_refusal_is_the_same_with_or_without_dry_run`, `DY::test_a_board_preview_checks_no_claim`",
              "the status and `runs` halves; `logs` half: `RL::test_reading_writes_nothing`; the dry run half: no"
              " `hold`, no claim read"),
}

rows("test_cli.md", CLI_ROWS)
edit("test_cli.md", "`ad21bc77`, `0a562e16`, `bfe79a91`.", "`ad21bc77`, `0a562e16`, `bfe79a91`, `f809f3cb`.")
edit(
    "test_cli.md",
    "For the detached runs: `HO` is `tests/modules/runs/application/services/test_hand_off_service.py`; `DX` is\n"
    "`tests/modules/runs/application/services/test_detach_run_service.py`; `RN` is\n"
    "`tests/modules/runs/application/test_run.py`.\n",
    "For the detached runs: `HO` is `tests/modules/runs/application/services/test_hand_off_service.py`; `DX` is\n"
    "`tests/modules/runs/application/services/test_detach_run_service.py`; `RN` is\n"
    "`tests/modules/runs/application/test_run.py`.\n"
    "\n"
    "For the dry runs: `AD` is `tests/modules/runs/application/logic/test_already_done_entries.py`; `PY` is\n"
    "`tests/modules/runs/application/logic/test_dry_run_payload.py`; `BX` is\n"
    "`tests/modules/runs/application/logic/test_board_prefix_of.py`; `PD` is\n"
    "`tests/modules/runs/application/logic/test_dry_run_plan.py`; `BF` is\n"
    "`tests/modules/runs/application/services/test_board_preflight_service.py`; `DY` is\n"
    "`tests/modules/runs/application/services/test_dry_run_service.py`.\n",
)
edit(
    "test_cli.md",
    "| `RunnerFactory`, `runner_factory_for`, `default_runner_factory` | `DriverFactory` in `card_run_service.py`, given the"
    " recorded run row (`test_runs.md` Finding 5) |\n",
    "| `RunnerFactory`, `runner_factory_for`, `default_runner_factory` | `DriverFactory` in `card_run_service.py`, given the"
    " recorded run row (`test_runs.md` Finding 5) |\n"
    "| `already_done_entries` | `unlit/modules/runs/application/logic/already_done_entries.py` |\n"
    "| `dry_run_payload` | `unlit/modules/runs/application/logic/dry_run_payload.py` |\n"
    "| `board_prefix_of` | `unlit/modules/runs/application/logic/board_prefix_of.py` (Finding 38) |\n"
    "| `dry_run_milestone`, `dry_run_story`, `dry_run_board` | `DryRunService.milestone`, `.story`, `.board` in"
    " `unlit/modules/runs/application/services/dry_run_service.py`, answered as `RunPreviewed` by `RunsController.run` |\n"
    "| `orchestrate._local_branch_exists` (for the previews) | `WorkflowSteps.ref_exists(root, \"refs/heads/<branch>\")` |\n",
)
edit(
    "test_cli.md",
    "    `test_runs_board.py` merge with this card's `show` as a union (`test_orchestrate.md` Finding 17). Closed by card\n"
    "    `67fd98f3`.\n",
    "    `test_runs_board.py` merge with this card's `show` as a union (`test_orchestrate.md` Finding 17). Closed by card\n"
    "    `67fd98f3`.\n"
    "36. A preview's refusals of `detach`, of a card target, of a bound below 1 and of a relative root are the use case's\n"
    "    (`RN::test_run`), where `am` made the first three usage errors of the command; the `run` command keeps the usage\n"
    "    errors. Closed by card `76c49443`.\n"
    "37. A git failure of a board or story preview's branch lookup is `WorkflowStepFailed`\n"
    "    (`DY::test_a_board_preview_lets_a_failed_lookup_propagate`, `RN`), where `am` let `GitError` crash the command\n"
    "    with no envelope (`t:4130`); how the command renders it is the `run` command's. Closed by card `76c49443`.\n"
    "38. `board_prefix_of` has no production caller yet: the `run` command builds `RunBoard.branch_prefix_of` with it\n"
    "    (`BX`). Closed by card `76c49443`.\n"
    "39. The preview's default bound (`max_concurrent` 4 when no flag) is the profile's and the command's, not the use\n"
    "    case's (`DY::test_a_milestone_preview_echoes_its_bound`); the profile's value is read by card 03.5.8.4's run\n"
    "    settings and handed over by the command. Closed by card `76c49443`.\n",
)

edit(
    "test_runs.md",
    "`tests/modules/runs/application/logic/test_continuable_checkpoint.py`.",
    "`tests/modules/runs/application/logic/test_continuable_checkpoint.py`, `PY` is\n"
    "`tests/modules/runs/application/logic/test_dry_run_payload.py`.",
)
rows("test_runs.md", {
    "379": ("reshaped", "`PY::test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done`",
            "behaviour, not a source scan"),
    "408": ("moved", "`PY::test_the_payload_is_the_plan_wrapped_with_the_bound_and_already_done`", ""),
})

rows("test_base_branch.md", {
    "120": ("left", "—", "card 03.5.8.5: the command resolves the base (`BS::test_resolve`) and hands it to the dry run;"
            " planning against a given base is DY's"),
})
edit(
    "test_base_branch.md",
    "2. A milestone dry run without `--base-branch` plans against the derived default (`\"base\": \"main\"`). Closed by card\n"
    "   `f809f3cb`.",
    "2. A milestone dry run without `--base-branch` plans against the derived default (`\"base\": \"main\"`). Closed by card\n"
    "   `76c49443`.",
)

rows("test_cli_read_only.md", {
    "200": ("left", "", "card 03.5.8.5: that the command opens no store for a dry run; the use case's half is"
            " `RN::test_a_refusal_is_the_same_with_or_without_dry_run`"),
})

edit(
    "test_orchestrate.md",
    "44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): `--dry-run`, the\n"
    "    `run` command's `--detach` flag and its usage errors, the profile's values and the `Resume` use case are S7's and\n"
    "    S8's; the `Run` use case's `detach` is card `bfe79a91`'s\n"
    "    (`RN::test_a_refusal_is_the_same_with_or_without_detach`). Closed by card `76c49443`.",
    "44. The `Run` use case takes resolved values only and starts a fresh run only (`RN::test_run`): its `detach` is card\n"
    "    `bfe79a91`'s (`RN::test_a_refusal_is_the_same_with_or_without_detach`) and its `dry_run` is card `f809f3cb`'s\n"
    "    (`RN::test_run` rows `a milestone is previewed`, `a story is previewed`, `a board is previewed`, `a detached dry\n"
    "    run is refused`, `a card dry run is refused`); the `run` command's `--detach` and `--dry-run` flags and their usage\n"
    "    errors, the profile's values and the `Resume` use case are S8's. Closed by card `76c49443`.",
)
EOF
```

- [ ] **Step 3: Check the result by eye**

Run: `git diff --stat docs/project/engine-test-map`
Expected: five files changed (`test_base_branch.md`, `test_cli.md`, `test_cli_read_only.md`, `test_orchestrate.md`,
`test_runs.md`). Spot-check: `grep -n ':4130\|:12064\|^39\. ' docs/project/engine-test-map/test_cli.md` shows the
`DY::test_a_board_preview_lets_a_failed_lookup_propagate` row, the `reshaped` `:12064` row naming five tests, and
Finding 39 ending ``Closed by card `76c49443`.``

- [ ] **Step 4: Run the meta-tests**

Run: `timeout 600 uv run pytest -q tests/architecture`
Expected: all pass (an unresolved `ALIAS::name` or an unclosed Finding would be named in the failure).

- [ ] **Step 5: Run the gates**

```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all three green (`pytest` reports only passes; `ruff` prints `All checks passed!`; `xarch` prints
`OK: no violations`).

- [ ] **Step 6: Commit**

```bash
git add docs/project/engine-test-map/test_cli.md docs/project/engine-test-map/test_runs.md \
  docs/project/engine-test-map/test_base_branch.md docs/project/engine-test-map/test_cli_read_only.md \
  docs/project/engine-test-map/test_orchestrate.md
git commit -m "docs(test-map): the dry runs' rows, Findings 36-39, aliases AD PY BX PD BF DY"
```

---

## Self-review against the spec

| Spec | Where |
|---|---|
| §1.1, §4.1-4.3 three pure rules | Task 1 |
| §1.2, §3 D3, §4.4 `BoardPreflightService.read`, `preflight` = `read` + claim check, existing `BF` unchanged | Task 2 |
| §1.3, §4.5 `DryRunService` and its refusal order; §3 D4, D5, D7 | Task 3 (`DY`), Task 4 (`RN`) |
| §1.4, §3 D1, D2, §4.6 contract and controller; §5 error table | Task 4 |
| §3 D6 `board_prefix_of` reached by its unit tests and the board-preview tests | Tasks 1, 3 |
| §3 D8 doneness rules | Task 1 (`already_done_entries` imports `is_out_of_play`, `is_story_closed`, `remaining_subtasks`, `is_subtask_done`) |
| §6.1 `AD`, `PY`, `BX` | Task 1 |
| §6.2 contract tests | Task 4 Steps 1-4 |
| §6.3 `BF`, `DY`, `Rig.dry_runs()` | Tasks 2-3 |
| §6.4 `RN` rows and four tests | Task 4 Steps 5-8 |
| §7.1-7.3 maps, Findings 36-39 | Task 5 |
| §7.4 no deviation | none written |

Departures from the spec's letter, each deliberate:
- §6.3's `test_read_refuses_what_preflight_refuses_before_the_claim_check` also has row `board-down` and
  `a-failing-lookup` (the spec's "board down" and "a failing lookup"), and it seeds a claim on every card so the
  `preflight` half proves the claim check is never reached.
- §6.3's milestone-refusal rows assert the board's `calls`: `[("roots", False)]` for `unknown-milestone`,
  `[("roots", False), ("tree", False)]` for `sibling-cycle` (the board read, no tree of another card), `[]` for the
  three argument refusals.
- The `test_cli.md` rows `:2870`/`:2891` name their `DY` row (`4`, `3`); `:3750` is the key-list half of
  `DY::test_a_board_preview_shows_every_open_milestone_by_level`.

<!-- task-pipeline: validated -->
