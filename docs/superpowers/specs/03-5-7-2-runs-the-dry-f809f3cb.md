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
