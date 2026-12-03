# Phase 03, milestone 4: the `workflow` module

Status: written by the session (Fable) on 2026-12-03 while the maintainer was away, from the approved phase 03 design
(`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, sections 5 to 8) and the state of `main` and `dev` after
milestone 3. Every call that was the maintainer's to make and was made here instead is marked **Call**, and the morning
report lists them. Nothing in this document changes the phase 03 design; it cuts milestone 4 out of it.

## 1. What this milestone is

Milestone 4 brings over the part of `am` that does one subtask: the deterministic steps, the agent dispatch, the
declared workflows and the runtime that walks them. It is the largest and riskiest milestone of the phase. After it, a
subtask can be walked end to end inside `unlit` through the workflow module's controller, driven by a test. Nothing
wires it into a command: `run`, `resume`, `pause`, `cancel` and `reset` are milestone 5.

Proof, as for the other milestones: reshaped tests with a test map, plus the replay of the steps' seam recording,
`tests/scenario/recordings/seams/steps.json` (371 cases: `verify` 119, `docs_commit` 60, `integrate` 57, `worktree` 48,
`plan_check` 41, `rollup` 37, `stale_base` 9). The scenario recordings stay frozen and are replayed whole in
milestone 5.

## 2. What is brought over and what is not

Brought over, from `am` at `74cc2a0`:

| `am` | Lines | Tests (`am`) |
|---|---|---|
| `steps/worktree.py` (with `fast_forward_base`) | 398 | `test_worktree` 44, `test_stale_base` 9 |
| `steps/plan_check.py` | 233 | `test_plan_check` 41 |
| `steps/docs_commit.py` | 571 | `test_docs_commit` 37 |
| `steps/integrate.py` | 319 | `test_integrate` 39 |
| `steps/verify.py` | 516 | `test_verify` 87 |
| `steps/rollup.py` | 179 | `test_rollup` 35 |
| `board.py` (as the board interface and its adapter) | 396 | `test_board` 70, `test_fake_board` 33 |
| `dispatch.py` | 861 | `test_dispatch` 138 |
| `workflow/task.py`, `workflow/integrate.py` | 152 | `test_task` 30, `test_declared` 10, `test_integrate` (workflow) 10, `test_integrate_workflow` 6 |
| `runtime/state`, `context`, `bridge`, `checkpoint`, `compile`, `walk`, `engine` | 1,650 | `runtime/*` 186, `test_engine` 91 |

Already in `unlit` from milestone 1 (do not redo): the phase model (`workflow/domain/phases.py`), the gates
(`steps/reducers`), prompts, role files, result models. Already from milestone 3: the launchers, isolation, the process
locks, the `claude` command line (module `harness`).

Not brought over: `export`, `migrate`, the legacy import (design section 5); the paid-harness tests; `integration.py` and
`bases.py` (milestone 5, the `runs` module); `comments.py` and the outbox flush (milestone 5; the outbox rows are
already in `runstore`).

The three maps milestone 1 left whole (`test_declared.md`, `test_integrate.md`, `test_task.md`, 50 tests) and the
findings milestone 1 marked "Milestone 4" (`docs/project/engine-test-map/README.md`: the real resolver table is checked;
`RenderedPrompt.write` and its three tests; `dispatch`'s reuse of `FEEDBACK_HEADING`; the `review` phase declaring
`plan_hash`) are closed here.

## 3. Where the code goes

The module is `unlit/modules/workflow/`; its tests are `tests/modules/workflow/`. The profile decides every file's
place (`uv run xarch where <path>`), not `am`'s folders. The shape, with the reasons:

- **Pure rules** (parsing a plan filename, choosing a plan, trailers and hashes, merge measuring, rollup status,
  classifying an agent outcome, binding a phase's arguments, evaluating gates) are `application/logic/` or `domain/`.
- **Everything that touches the world** goes behind a port in `application/ports/` with an adapter in `adapters/`:
  - `GitPort`: every git command the steps run (`worktree`, `docs_commit`, `integrate`, `stale_base`). One adapter,
    `adapters/git_cli.py`, is the only place git runs in this module (as `steps/worktree` is the only place it runs in
    `am`). Its tests run the real `git` in a repository built in `tmp_path`: the profile's `git` tier.
  - `FilesPort`: reading and listing files (`plan_check`, `docs_commit`, `dispatch`'s attempt folders and result files).
  - `CommandRunner`: running a card's verification commands (`verify`).
  - `BoardPort`: the board interface of roadmap item 3.7 (section 4).
  - `AgentLauncher` (over the `harness` module, section 5) and a lock port over the `harness` module, for the board's
    write lock.
- **Sequences** are `application/services/`: a step is a function over ports; the runner of an agent phase is a service.
- **The declared workflows** (`TASK`, `INTEGRATE`) name real step callables, so they cannot be in `domain/`; they go
  where `xarch where` allows a module to import its own services (**Call**: `application/`; the card checks).
- **`pygents` is allowed only in `workflow/adapters/`** (the `pygents-only-in-workflow` check already enforces it). The
  runtime is split along the line `am`'s own `runtime/walk.py` already draws: what lives *below* pygents (binding
  arguments, evaluating gates, running one step, recording a phase) is `application/`; what *is* pygents (compiling the
  workflow into two tools, the agent loop, checkpoint hooks, the thread bridge) is `adapters/`, behind a port the
  controller's use case calls.
- **A port lands in the card whose code first uses it**, never earlier: the dead-code guard refuses an unused Protocol.
  Cards say so, and a card that cannot place a port stops and says so.
- **Controller and contract.** The module's controller gains one use case per thing `runs` will call in milestone 5:
  walk a subtask, run the integrate workflow, write a card's status and roll it up. They are commands and results of the
  module's `contract/`, with every failure a result variant (the profile's rule), and no command is wired into `cli/`.

## 4. The board interface (roadmap 3.7)

`BoardPort` (in `workflow`) carries the six operations and the write lock of `docs/project/board-contract.md`: `show`,
`tree`, `roots`, `set_status`, `comment_add`, `comment_list`, and `write_lock`. `BoardError` and the card and tree-node
records are the contract's. Its first user is the rollup step, so the port lands in the rollup card, together with the
in-memory fake (`tests/fakes/`), which implements the contract as that page describes it (the failures table of section 4
of the contract, including `set_status` to `blocked` refused). The adapter over the `board` module's controller lands in a
later card, with the tests that `am` ran against the real `brd` binary (`test_board`'s `brd` tier, about 70) reshaped into
tests of the adapter against the real board module.

**Call:** the port belongs to `workflow` and is named for what `workflow` needs. Milestone 5's `runs` will define its own
port over the same board, and the fake will serve both (each port is a vocabulary of its module).
`argv` and `exit_code` of `BoardError` are command-line facts; they are dropped (the contract's section 4 leaves the
decision to this item): an in-process board has no argv. Deviations from `am` of this kind go in
`docs/project/engine-deviations.md`.

## 5. What the `harness` module gains

Milestone 3 left the launchers and the process locks as adapters with no controller entry: nothing in the contract
launches an agent or holds a lock. Two small cards in this milestone add them to `harness`'s `contract/` and
controller, because `workflow` must reach them through the contract (a module calls another through a port with an
adapter over that module's controller, the pattern `board` uses for `projects`):

- **Launch:** a command naming argv, cwd, stdout path, timeout and isolation mode; the result is the `Outcome` of the
  launcher (an exit, a timeout, a limit hit) or a result variant for an unsupported or unavailable isolation. The
  `on_spawn` callback `am` hands the launcher is how the thread bridge cancels a running agent; the contract carries it
  as a value the adapter owns (**Call:** a `Spawned` handle the caller can `kill`, not a function parameter: the profile
  forbids calling callables in domain and logic; adapters and services may hold one).
- **Hold a project lock:** the board's write lock and the repository lock `worktree` takes are `ProcessLock`s of the
  harness module.

## 6. The runtime

The runtime is the risky part: it is `pygents` underneath, with threads, a checkpoint per turn, and resume. It is
carried as it is (design section 5: "largely the same"), in eight cards (state and context; the bridge; the first and
second half of the walk; checkpoint hooks; compile; the engine's entry; the engine's loop with resume and
exactly-once). Rules for them:

- `am`'s tests of the runtime use a fake harness and the real `pygents`; the reshaped tests keep that (a fake
  `AgentLauncher`, the real `pygents`), in the tier their folder gives them.
- No test may wait on the wall clock. Cancellation, parking and resume tests wait on events (an `asyncio.Event`, a
  pipe) or use `wait_until` of `tests/modules/runstore/wait.py`'s shape through a helper placed where the profile
  allows. The `no-wall-clock` meta-test runs on every gate.
- A defect found while porting is fixed, not carried, even when `am` has it (the maintainer's standing rule); each such
  deviation is a section of `docs/project/engine-deviations.md` with the recording or `am` test it differs from.

## 7. How the tests come over

As for every milestone: reshaped to the repository's test rules, each in the tier its folder gives it, no private names,
nothing skipped; one test-map file per `am` test file (`docs/project/engine-test-map/`), with a `Findings` heading
whose every entry ends with what closes it; the three meta-tests (real test names, findings with closings, no wall
clock) run on every gate.

The steps' seam recording is replayed by the card of each step: the card that brings `docs_commit` replays the 60
`docs_commit` cases, and so on, each in its own map file `steps_seam_<step>.md` (`replayed` or `left`, a case left
with its reason). A case that cannot be driven the same way is listed, not forced. A case where `unlit` differs because a
deviation was decided is recorded in the deviations file with the case id.

## 8. The cut

Seven stories, 25 cards, each one slice an agent can plan, implement and gate in under thirty minutes (the planner of a
card larger than about 400 lines of `am` source tends to time out; the writer of milestone 2 was split in four for that
reason). Lanes that need nothing from each other run in parallel.

| Story | Cards | After |
|---|---|---|
| S1 Git and file steps | plan_check; `GitPort`, the git adapter and `worktree.ensure`; stale-base fast-forward and the repository lock; `docs_commit` hashing, trailer and commit; `docs_commit` backfill and stale-branch retirement; the integrate step | none |
| S2 Verify | command planning and the child environment; running the commands and the suite | none |
| S3 The board | `BoardPort`, records, the fake and the rollup step; harness: hold a project lock; the board adapter and `test_board` | none |
| S4 Agent dispatch | harness: launch an agent process; dispatch target, record, classification and result reading; the runner of an agent phase; usage-limit waiting and adoption | none |
| S5 Declared workflows | `TASK` and `INTEGRATE` as data, validated against the real role files | S1, S2, S3 |
| S6 The runtime | state and context codec; the bridge; walk (arguments); walk (gates and one step); checkpoint hooks; compile; engine entry; engine loop, resume and exactly-once | S4, S5 |
| S7 The test map | milestone 4's section of the map README, the workflow controller's use cases checked against `runs`' needs | S6 |

The controller's use cases (section 3) land with the last card of the story that makes each one possible (the board
write-and-rollup use case with S3, the subtask walk with S6, the integrate workflow with S6).

## 9. Calls made here, for the maintainer to overrule

1. **The milestone runs from `dev`, not `main`.** `main` waits for the maintainer's word; `dev` holds milestone 3 and
   the audit suite. The run uses `--base-branch dev`; its pull request goes into `dev`.
2. **`pygents` is added to `pyproject.toml` before the run** (a prep commit on `dev`), so no card needs the network.
3. **The board port lives in `workflow`** and the fake serves both `workflow` and, later, `runs` (section 4).
4. **`BoardError` drops `argv` and `exit_code`** (section 4).
5. **Declared workflows live in `application/`** (section 3).
6. **`harness` gains two small use cases** instead of `workflow` reaching its adapters (section 5).
7. **The runtime is eight cards** and its tests wait on events, never on time (section 6).
8. **The audit runs on the integrate branch** with the code-review skill and the hand audit of the three checklists, not
   with the `/audit` workflow, which needs the maintainer's explicit opt-in (it can start many agents).

## 10. Risks

- The runtime cards are the likeliest to hit the thirty-minute limit; the standing rule applies (an escalated card is
  done by hand by an Opus subagent, then the run resumes).
- `pygents` is a young library; `am` pins `>=0.7.0` and so does `unlit`. A behaviour of 0.7.0 that `am` works around is
  a finding in the map, not a patch.
- Real-git tests are slower; they run in the `git` tier and their number is bounded by the cases of the seam
  recording, not multiplied.
