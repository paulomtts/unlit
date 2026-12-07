# Phase 03, milestone 5: the `runs` module and the replay

Status: written by the session (Fable) on 2026-12-03, from the approved phase 03 design
(`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, sections 5 to 8), the milestone 4 spec and the state of
`main` and `dev` after milestone 4 (`dev` and `main` are tree-identical at `10f5a59`). The maintainer was at the keyboard
when the milestone started and said to start it; every call that was theirs and was made here is marked **Call**, and
section 10 lists them. Nothing in this document changes the phase 03 design; it cuts milestone 5 out of it.

## 1. What this milestone is

Milestone 5 is the last of the phase. It brings over the part of `am` that runs things: card, story, milestone and board
runs, the merged bases and the integration of a milestone, the comments posted to the board, and the five write commands
`run`, `resume`, `pause`, `cancel` and `reset`. It also builds the composition root that, for the first time, wires the
four modules into a program that can start a run, and it replays every recording of milestone 0 against `unlit`.

When it lands the phase is done (design section 12): all eleven commands exist and every recording replays with identical
results, after the masks and the recorded deviations.

Two kinds of proof, as before, and a third that only this milestone can give:

- reshaped tests with a test map, one map file per `am` test file (`test_bases` 38, `test_base_branch` 8, `test_comments`
  61, `test_integration` 13, `test_orchestrate` 376, `test_runs` 32, and the write-command rows of `test_cli`, whose
  read-command rows milestone 2 mapped);
- the replay of the 71 scenario recordings (`tests/scenario/recordings/`, 70 scenarios and the two seam files of earlier
  milestones) against `unlit`, section 7;
- nothing may be edited in the recordings. A difference is either an `unlit` defect, which is fixed, or a decided
  deviation, which is recorded with the scenario name (section 7).

## 2. What is brought over and what is not

From `am` at `74cc2a0` (a clean checkout at `/home/mtts/Code/agent-manager-pin`):

| `am` | Lines | Tests (`am`) |
|---|---|---|
| `runs.py`, the part milestone 2 left | ~330 | `test_runs` 32 |
| `bases.py` | 392 | `test_bases` 38, `test_base_branch` 8 |
| `integration.py` | 261 | `test_integration` 13 |
| `comments.py` | 449 | `test_comments` 61 |
| `orchestrate.py` | 3,334 | `test_orchestrate` 376 |
| `cli.py`, the write side: the card run and its preflight and detach, the dry runs, `run`, `resume`, `pause`, `cancel`, `reset`, the error envelope `HANDLED` | ~2,700 | the write rows of `test_cli` |
| `models.py`, the rest: `DEFAULT_MAX_LIMIT_WAIT_HOURS`, `max_limit_wait_default` | ~20 | with the cards that use them |
| `prompt.py`, the rest: reading the repository documents a phase declares | ~60 | `test_prompt.md` Finding 1 |

Already in `unlit` (do not redo): `census` and `dag` (milestone 1, in `runs`), `errors`, the stop signal, the whole of
`runstore` (milestone 2), `harness` (milestone 3), the steps, the dispatch, the declared workflows and the runtime in
`workflow` (milestone 4), the board and its fake.

Not brought over: `export`, `migrate`, the legacy import (design section 5), the paid-harness tests.

The four entries of `docs/project/engine-test-map/README.md`, section "Milestone 4: left for the composition root,
milestone 5", are closed here, each by the card that builds the composition root (section 8, S8). So are the two milestone
2 findings that end `Milestone 5` and the findings of the other maps that name milestone 5.

## 3. Where the code goes

The module is `unlit/modules/runs/`; its tests are `tests/modules/runs/`. The profile decides every file's place
(`uv run xarch where <path>`), not `am`'s folders. The shape, with the reasons:

- **Pure rules** (planning the levels of a milestone, choosing resumable runs, composing a comment, payload shapes, the
  order of a merge, the stack geometry already in `application/logic/`) are `application/logic/` or `domain/`.
- **Everything that touches the world** goes behind a port in `application/ports/` with an adapter in `adapters/`. The
  ports of this module, named for what `runs` needs, each over another module's controller (the pattern `board` uses for
  `projects`, and `workflow` for `harness`):
  - `RunRecords`: everything `runs` writes to the store (events, run, story and subtask rows, checkpoints, the outbox,
    leases, control requests), over `runstore`'s controller. Its read side for `resume`, `reset` and `pause` is the same
    port.
  - `SubtaskWalker`: walk one subtask, run the `integrate` workflow, over `workflow`'s controller (`walk_subtask`).
  - `WorkflowSteps`: ensure a worktree, merge a tip, measure a merge, run a git command in a repository, and write and roll
    up a card's status, over `workflow`'s controller. The card that first needs one adds the use case to `workflow`'s
    `contract/` and controller if it is not there (a small addition, with its test, in `workflow`'s tests).
  - `RunsBoard`: the six board operations and the write lock of `docs/project/board-contract.md`, over the `board`
    module's controller (the adapter `BoardModuleBoard` of `workflow` shows the shape; the fake `FakeBoardPort` serves both
    ports through a thin conformance test, **Call 3**).
  - `RunSettings`: the profile's `run.*`, `verify.commands` and `harness.*` values, over `profile`'s controller
    (design section 5: the flag beats the profile, the profile beats the built-in default).
  - `GraphRunner`: the `grafo` graph of a milestone's lanes. `grafo` is allowed only in `runs/adapters/`, and what lives
    below it (planning the lanes, deciding what a lane does, folding its outcome) is `application/`, the same line
    milestone 4 drew for `pygents`.
- **A port lands in the card whose own code first uses it**, never earlier: the dead-code guard refuses an unused
  Protocol. A card that cannot place a port stops and says so.
- **Sequences** are `application/services/`: one service per run kind (card, story, milestone, board), one per control
  command (pause and cancel, reset, resume), one for the comments' outbox flush, one for the bases and one for the
  integration. `orchestrate.py` and `cli.py` are split along the moves `am`'s architecture document lists (its section
  6); a split may move code, never change what it does.
- **Controller and contract.** The module's controller gains one use case per command: `Run`, `Resume`, `Pause`,
  `Cancel`, `Reset` (and the dry run as a result of `Run`), each a command and a result variant per failure in the
  module's `contract/`. The `cli/` layer maps results to the frozen envelope and exit codes (0, 1, 3) and to the
  `--pretty` text, as the read commands do.
- **The composition root** (`unlit/bootstrap/app.py`) is the only place the modules are joined to their adapters. It
  already builds the board, harness and runstore. This milestone adds `workflow` and `runs`, which is what milestone 4
  owed (section 8, S8).

## 4. The five commands

Same names, options and output as `am` (design section 5), with these deviations of the design: the program is `unlit`,
its comments and variables speak as `unlit` (`unlit-key:`, `UNLIT_RUN_ID`, `UNLIT_CARD_ID`, `UNLIT_VERIFY_JSON`), and
settings come from `unlit.toml`:

- `run` reads the profile once, at start, from the repository the run targets (`--repo-dir`); a flag beats the profile and
  the profile beats the built-in default; the settings it resolved are recorded with the run.
- `resume` uses the recorded settings and only flags override them; it does not read the profile again.
- `pause`, `cancel` and `reset` read no settings.
- `run --verify` and every `resume --verify` keep their meaning; with no `--verify` and no profile `verify.commands` the
  run refuses unless `--allow-no-verification`, as `am` does.

Everything else is carried: the run kinds and what each locks, the claim keys, the lease and heartbeat, the detached
child, the dry run, the cancel and pause semantics at a phase boundary, the exactly-once resume. The risky parts of
design section 3 stay carried, not redesigned.

## 5. The composition root's debts from milestone 4

Four wirings, each a card step and each proved by a test that builds the real controller (an integration test in the
tier the profile gives it) and by the replay:

1. `cancelled=ThreadBridge.cancelled` is passed to both `AgentRunnerService` and `StepRunnerService`.
2. `CheckpointService` and the agent runner get the same `RecordedRuns` adapter.
3. `WalkService` is built with the `RepoDocReader` adapter.
4. The adapters no milestone-4 card wrote: the one implementing `RepositoryLock` over `harness`'s `HoldProjectLock`, the one
   implementing `RecordedRuns`, the one implementing `PhaseJournal`.

Also owed, recorded by the audit of milestone 4 and not a debt of its code: a carried attempt later declined in a narrow
window (`engine-deviations.md`, the section on adoption). The replay may reach it; if it does, it is fixed here.

## 6. How the tests come over

As for every milestone: reshaped to the repository's test rules, each in the tier its folder gives it, no private names,
nothing skipped; one test-map file per `am` test file (`docs/project/engine-test-map/`), with a `Findings` heading whose
every entry ends with what closes it; the three meta-tests (real test names, findings with closings, no wall clock) run on
every gate. `test_orchestrate` is the largest file of the phase (376 tests, 11,363 lines): its map file is created by the
first orchestrate card with a row for every test, the rows of later cards marked `left` with the text `card 03.5.x.y`,
which each later card replaces. `test_cli`'s read rows are already mapped in `test_cli.md`; the write rows are added to
that file by the cards that bring each command.

The `brd` tier of `am` does not exist here. What it tested (the comments posted to a real board) is tested against the
board module and `FakeBoardPort`.

## 7. The replay

The proof of the phase. For each of the 70 scenario recordings, the replay runs the same scenario against `unlit` and
compares the masked result with the recording after `as_unlit` (`tests/scenario/masking.py`).

- **How `unlit` is substituted** is the builder's (design section 8). The recommended shape: a **subject** abstraction in
  the replay's own files: the argv to run (`uv run unlit ...` in place of `uv run --project <pin> am ...`), the
  environment (`UNLIT_` for `AM_`, the stand-in `claude` first on `PATH` as the sandbox already does) and the board setup
  (`unlit` commands in place of `brd`, with a small `brd` shim on `PATH` where a scenario names `brd` directly; `unlit`'s
  board answers as `brd` does, proved in phase 02). The scenario functions and their checks are reused, not copied.
  Nothing under `tests/scenario/` is edited (it is frozen, and the milestone's own check is that it is untouched): the
  replay adds files of its own. A scenario that cannot be driven through the shim without editing a scenario file is
  listed `left` in the replay map with the reason, never forced. **Call 5.**
- **Where it lives:** in new files under `tests/scenario/`, the only folder the profile puts in the scenario tier (`xarch where`
  says so; `tests/replay/` lies in no tier), named `replay_*.py` and `test_replay_*.py`. It runs in the CI `scenario` job beside
  the recordings' own tests, never in `uv run pytest -q` (which does not collect that folder); the full replay takes about
  25 minutes on this machine, a family one to eight.
- **A difference** is (a) a defect in `unlit`: fixed, with a failing test first; (b) an obvious defect in `am` that the
  recording carried: not fixed in the recording, recorded as a deviation (`docs/project/engine-deviations.md`: what `am`
  does, what `unlit` does, the scenario and the line of the recording) and the replay's expected form says so; (c) a mask
  that hid something: a finding for the maintainer, never a widening of a mask. The replay never edits a recording.
- **The replay map** is `docs/project/engine-test-map/replay.md`: one row per scenario, `replayed` or `deviation` (with
  the link) or `left` (with the reason; the scenarios of `NOT_RECORDED.md` are not rows).
- **Time.** Scenarios hold real processes and git; they wait on events and files, never on time budgets (the
  `no-wall-clock` meta-test covers the replay as it does any tests).

The scenarios fall in six groups, one replay card each (section 8, S9): the contract and feed families (`contract_*`,
`feed_*`: the read commands, already live, plus `run` refusals); the one-card and wiring families (`one_card_run`,
`wiring_*`, `integrate_*`); the milestone, story and parallel families (`milestone_*`, `story_*`, `parallel_*`,
`resume_killed_milestone`); the board families (`board_*`, `detached_board*`); the live and detached families (`live_*`,
`detached_*`, `story_detached_*`, `signals_*`, `timeout_*`); the multi-process and store families (`multi_*`, `store_*`).

## 7a. What cards in S9 may and may not touch

A replay card may fix `unlit` code in any of the four modules and the composition root, with a failing test first, and
records each such fix as the standing rule requires. It may not weaken a gate, a recording, a mask or the profile. If a
scenario cannot pass without changing a frozen contract (the event line, the envelope, the exit codes), it stops and says
so; the card escalates by the usual rule.

## 8. The cut

Ten stories, 41 cards, each one slice an agent can plan, implement and gate in under thirty minutes (the planner of a card
larger than about 400 lines of `am` source tends to time out; milestone 4 had two escalations for that reason). Lanes that
need nothing from each other run in parallel (`--max-concurrent 3`).

| Story | Cards | After |
|---|---|---|
| S1 What `runs` stands on | `workflow` use cases for git and merge; `runs.py`'s repository and branch rules and ids; resume selection and the dry-run plan; the run-settings port and the profile's run values | none |
| S2 Comments | the composers of `comments.py`; the outbox, the board port of `runs` and the flush | S1 |
| S3 Bases and integration | merged bases (and the base-branch rules); the milestone's integration | S1 |
| S4 Planning and preflight | payloads, outcomes and the supervisor plan; resume helpers; the milestone preflight; story and card preflight; the board preflight | S1 |
| S5 The lanes | `StoryRecorder`; the merged-base lane and base-only lane; the lane; the graph of lanes and `supervise` (the `grafo` adapter) | S3, S4 |
| S6 The run kinds | the card run; the story run; the milestone engine and run; the board run | S2, S5 |
| S7 Detach and dry run | the detached runs (card, story, milestone, board); the dry runs | S6 |
| S8 The commands and the composition root | pause and cancel; reset; resume; `run`'s settings and flags; the `run` command and the error envelope; the composition root and the four debts of section 5 | S6, S7 |
| S9 The replay | the replay harness and its subject; the six groups of section 7 | S8 |
| S10 The map and the report | milestone 5's section of the map README, the closed debts, the replay map checked, the phase's done-when list | S9 |

The controller's use cases land with the last card of the story that makes each one possible. The story S8 is the first
that touches `unlit/bootstrap/`; earlier cards test their services directly and through the module's controller built in
the test, never through the composition root.

## 9. Order of work after the run

As for milestone 4: verify the integrate branch (the three gates, the scenario tier, the recordings and the checks
untouched), audit (the code-review skill at high and a read-only subagent applying the three checklists by hand; the
`/audit` workflow needs the maintainer's explicit opt-in), fix with failing tests first, record deviations, push, a pull
request into `dev`, CI, merge, a clean checkout of `dev` run, and a pull request `dev` to `main` for the maintainer.

## 10. Calls made here, for the maintainer to overrule

1. **The milestone runs from `dev`**, as milestone 4 did; `dev` and `main` are identical now, so the pull request goes into
   `dev` and `main` waits for the maintainer's word.
2. **`runs` reaches git only through `workflow`**: a use case in `workflow`'s contract runs a git command in a repository
   through the one `GitPort`. `runs` has no git adapter of its own, so git still runs in one place.
3. **`runs` has its own board port**, named for its needs, and `FakeBoardPort` serves it through a conformance test, as
   milestone 4's spec decided.
4. **The profile's run settings are read through a port**, not by importing `profile`.
5. **The replay adds new files under `tests/scenario/` and edits none of the existing ones** (section 7); a scenario it cannot drive that way is listed `left`.
6. **The replay lives outside the gate and inside CI's `scenario` job.**
7. **A replay card is a "make this family pass" card**, so it may escalate; the standing rule applies.
8. **`orchestrate.py` is cut at its function groups** (payloads, planning, resume, preflight, the recorder, the lanes, the
   engines, detach), not along one module per `am` function.
9. **The audit runs with the code-review skill and the hand audit**, not the `/audit` workflow.

## 11. Risks

- The lane and engine cards (S5, S6) hold the most concurrency (`grafo`, the story recorder, kill and resume); likeliest
  to hit the time limit.
- The replay is the first time every module runs together: defects in earlier milestones surface here and are fixed
  here, each recorded as a deviation or a fix.
- The replay takes about 25 minutes whole; a flake would cost a CI run. Every wait is on an event, a file or a pid.
- `test_orchestrate` is 11,363 lines: the map is the maintainer's only way to see that nothing was dropped; the first
  orchestrate card writes every row, even where it says `left`.
