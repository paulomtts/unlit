# Phase 03: the run engine in unlit

Date: 2026-11-30. Status: design, awaiting the maintainer's approval. It replaces
`2026-11-28-phase-03-engine-design-DRAFT.md`, which is kept as the record of what was weighed.

Source being brought over: `/home/mtts/Code/agent-manager` (`am`), described in
`2026-11-28-am-inventory.md`. Section and chunk numbers below refer to that inventory.

## 1. Intent

`unlit` is a board and a run engine in one tool. The board is in (phase 02). This phase brings in
the engine: the part that takes cards from the board and has agents build them, unattended.

The engine stays largely what it is in `am`: the same behaviour, the same ideas, mostly the same
logic. What changes is its housing. It is re-expressed in this repository's architecture (modules
with rings, checked by xarch) so that one rulebook governs all of `unlit` and the engine is held
to the same checks as the board.

So this is a translation more than a rewrite. Where `am`'s code can move and only change where it
lives and what it imports, it does. Its tests do not move as they are: they are reshaped to this
repository's test rules (section 7), each still proving what it proved.

## 2. Goals, non-goals, anti-goals

**Goals**

- Every engine command of `am` that is kept (section 5) behaves in `unlit` as it does in `am`:
  same output envelope, same exit codes, same recorded events, same effect on the board and on git.
- The engine's code passes `xarch check --strict` under the project's profile, in four modules.
- Each milestone lands on `main` with proof of its own, not only the last one.
- The proof that `unlit` matches `am` is fixed before any engine code is written.

**Non-goals**

- New engine features, new workflow shapes, new settings. Phase 03 adds none.
- Reading `am`'s existing run history. `unlit` starts with an empty run store.
- Exporting or importing runs. `am export RUN_ID` and `am migrate` are not brought over.
- Changing the board. Its `export` and `import` stay as they are.
- Making `unlit` the tool that builds `unlit`. That is the switch-over, phase 04.

**Anti-goals** (the phase has failed if these happen, even with green gates)

- A behaviour an `am` test proved is left unproved in `unlit`, or proved more weakly, without
  that being listed and explained.
- The recordings of `am`'s behaviour are edited after engine code exists.
- A gate, a rule of the profile or a guard is weakened to let engine code in.
- The risky mechanisms (single writer thread, lease fence, exactly-once resume, process groups and
  signals, the async-to-thread bridge) are redesigned instead of carried.

## 3. Constraints

- **The profile is the maintainer's.** Its change for this phase (section 9) is a separate pull
  request, approved before the first run.
- **Implementation is done by Sonnet agents under `am`**, one unattended run per milestone, gates
  `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`. Each milestone ends in a
  pull request; CI must pass; the maintainer lands it. The next milestone starts from `main`.
- **Three libraries are added and fenced.** `pydantic`, `pygents` and `grafo` become runtime
  dependencies. The profile allows `pygents` only in `workflow`, `grafo` only in `runs`, and
  `pydantic` only where records need it (section 6 says where).
- **Repository rules hold**: no `#` comments, contract-only docstrings, every guard on.
- **The reference is one fixed commit of `am`: `74cc2a0`.** The recordings and the tests are both
  taken from it. The recorder installs that commit in an environment of its own and never uses the
  maintainer's installed `am`. The uncommitted edit in `am`'s working copy (help text of
  `--base-branch`) is not part of the reference. A fix made to `am` during the phase is not
  chased; it comes over afterwards as its own change.
- **Frozen contracts of `am` stay frozen** (inventory §3, item 14): the event line and its ten
  kinds with `gseq` ordering, and the envelope `{"ok": true, "data"}` /
  `{"ok": false, "error": {"type", "message"}}` with exit codes 0, 1 and 3.

## 4. Approaches

Three orders of work were considered.

| | A. Bottom-up, tests travel | B. Thin slice first | C. Pin `am`, then bottom-up |
|---|---|---|---|
| What | Translate `am`'s chunks lowest first, each with its tests. Outside proof in the last milestone. | Milestone 1 runs one card end to end through a fake harness; later milestones thicken it. | Milestone 0 writes no engine code: it carries the outer scenarios over, runs them against `am`, and records what `am` does. Then A. The last milestone replays the recordings. |
| For | Simplest; follows `am`'s layering. | Comparison with `am` from the first milestone. | Scenarios are proved against the real `am`; expected results exist before translation starts; CI needs no `am`. |
| Against | Outside proof arrives last, and the run that writes the engine also decides what "matches" means. | The risky low-level parts are built thin and reworked; cuts across `am`'s layers, away from "largely the same". | One milestone with no engine code; recordings need care with ids, times and paths. |

**Chosen: C**, by the maintainer.

Two shapes for the modules were considered: one module `runs` holding everything (closest to
`am`, but about 24,000 lines behind one controller, too large for per-module rules to mean much),
or four modules cut at `am`'s existing seams. **Chosen: four modules**, by the maintainer.

Command names: at the top level under `am`'s names, or grouped under `unlit run ...`.
**Chosen: top level**, by the maintainer.

Rules for the tests brought from `am`, whose free-form shape breaks this repository's test rules:
a temporary tier exempt from those rules (keeps the original tests as independent proof, loosens
the profile), reshaping every test to fit (one style, no exemption, but the tests are rewritten by
the runs that write the code), or both in full (strongest, about double the test work).
**Chosen: reshape every test to fit**, by the maintainer. Section 7 says how the proof is kept.

## 5. What is brought over

**Commands, eleven, same names and options as in `am`** (inventory §5):
`run`, `status`, `runs`, `events`, `logs`, `watch`, `resume`, `pause`, `cancel`, `reset`, `backup`.

**Not brought over:** `export` (a run's events), `migrate` and the legacy import behind it
(inventory chunk 6), and the five paid `e2e` tests, which stay in `am`.

**Settings:** the run commands read `unlit.toml` through the `profile` module; a flag beats the
profile, and the profile beats the built-in default (roadmap item 3.5). The profile already
declares `run.base_branch`, `run.max_concurrent`, `run.isolation`, `verify.commands`,
`harness.timeout`, `harness.timeouts.<phase>`, `docs.specs` and `docs.plans`.

**Settings on resume:** a run keeps the settings it started with. `unlit.toml` is read when a run
starts, from the repository the run targets (`--repo-dir`). On `resume` the recorded settings
apply and only flags override them, as in `am`; the profile is not read again.

**The engine speaks as `unlit`**, decided by the maintainer. Everywhere `am` writes its own name
where a person or a repository sees it, `unlit` writes `unlit`: board comments
("next: `unlit resume <id>`"), the comment author, the comment marker (`unlit-key:`), messages
that name a command, and the variables handed to verify commands, which become `UNLIT_RUN_ID` and
`UNLIT_CARD_ID` (the internal one becomes `UNLIT_VERIFY_JSON`). The `AM_` names are not kept.

**Text shown to agents:** the role files (`roles/bundles/`, 29 data files) are carried as data.
Only tool names change: `brd` and `am` become `unlit`. No other word changes.

## 6. The four modules

```
 runs      plans and drives card, story, milestone and board runs;
   │       integration, resume, pause, cancel, reset
   ├──► workflow   what a subtask does: phases, steps, roles, prompts,
   │       │       and the runtime that walks them
   │       ├──► harness    starts an agent process: isolation, timeouts,
   │       │               usage limits
   │       └──► runstore   records everything: runs, events, checkpoints,
   └───────────►           leases; answers status, runs, events, watch, logs
 runs, workflow ──► board   (in-process, through the board's controller)
```

An arrow means "calls the other module's controller through an adapter of its own", the pattern
`board` already uses for `projects` (`modules/board/adapters/projects_current_project.py`).

Where `am`'s modules go (inventory §2). Inside each module, pure code goes to `domain/` or
`application/logic/`, code that touches the outside goes to `adapters/` behind a port, sequences
go to `application/services/`, and failures become results in the controller.

| unlit module | From `am` | Notes |
|---|---|---|
| `runstore` | `store/*` except `legacy`; `control` (leases, heartbeat, control requests); `paths` for the store's files; the read sides of `cli` (`status`, `runs`, `events`, `watch`, `logs`, `backup`) | The single writer thread, the lease fence and savepoint batching are carried as they are. Its own database file, `runs.db`, beside `unlit.db`. |
| `harness` | `harness/*`, `argv_guard`, `detach`, `locks` | The only place a harness process is started. Isolation probes for bwrap and unshare. |
| `workflow` | `steps/*`, `workflow/*`, `runtime/*`, `dispatch`, `prompt`, `results`, `roles/*` | The only home of `pygents`. Git runs only through one adapter, as `steps/worktree` is the only place git runs today. |
| `runs` | `census`, `dag`, `runs`, `bases`, `integration`, `comments`, `orchestrate`, the write sides of `cli` (`run`, `resume`, `pause`, `cancel`, `reset`) | The only home of `grafo`. `orchestrate.py` and `cli.py` are split along the moves `am`'s own architecture document lists (its §6). |
| shared `kernel/` | `errors` bases, `runtime/stop`, `harness/limits`, the run and card records of `models` that more than one module names | Only what two or more modules need and that carries no module's meaning. |

**Builder's calls** (made here, the maintainer may overrule):

- **`pydantic` stays where records are validated on the way in or out**: the run records and the
  event line. Whether a given record lives in a module's `domain/` or in `kernel/` follows the
  profile's own test (does more than one module name it, and does it carry business meaning).
- **The board is reached in-process.** `board.py`, the adapter that builds `brd` command lines, is
  replaced by adapters over the board's controller that implement the six operations and the
  write lock of `docs/project/board-contract.md`. The in-memory fake of that contract is built
  first (roadmap item 3.7) and is what the engine's tests use.
- **`am`'s tests that need the real `brd` binary** (its `brd` tier, about 70) are reshaped into
  tests of those adapters against the board module.
- **The exact split of a large file into services** is left to the builder, guided by `am`'s
  architecture document, with one limit: a split may move code, never change what it does.

## 7. Milestones

Each is one `am` run from `main`, ends in a pull request with CI, and is landed by the maintainer.

| | Lands | Proof |
|---|---|---|
| **0. Pin `am`** | No engine code. The outer scenarios, carried over, run against `am`; their results saved as recordings (section 8). Seam recordings for the launcher and the steps (below). | Every scenario passes against the real `am`. |
| **1. Inner rings** | The pure parts of all four modules: planning and ordering (`census`, `dag`), the gates that judge an agent's result (`steps/reducers`), workflow definitions, prompts, role files, result models. The board interface and its in-memory fake. Shared kernel types. | Reshaped tests, with the test map. |
| **2. `runstore`** | The store, its writer thread, leases, checkpoints, outbox, control requests, and `status`, `runs`, `events`, `watch`, `logs`, `backup`. | Reshaped tests, with the test map. First outside proof: a recording's events are loaded into the new store and the read commands' output is compared with what `am` printed. |
| **3. `harness`** | Launcher, isolation, timeouts, usage limits, locks, detach, the argv guard. | Reshaped tests, with the test map. The launcher's seam recordings replayed. |
| **4. `workflow`** | Steps (worktree, verify, plan check, docs commit, integrate, board status rollup) and the runtime (walk, checkpoint, compile, engine, dispatch). | Reshaped tests, including those on real git, with the test map. The steps' seam recordings replayed. |
| **5. `runs`** | Card, story, milestone and board runs; bases; integration; comments; `run`, `resume`, `pause`, `cancel`, `reset`. | Reshaped tests, with the test map. Every recording replayed against `unlit`. |

**How `am`'s tests come over.** They are reshaped to this repository's test rules: each lands in
the tier its folder gives it, in that tier's shape (a unit test touches nothing outside; an
integration test is a given/when/then table per use case driven through the controller; a mock is
tied to a real port; no test reaches a private name). Nothing is exempt, and the profile gains no
tier for carried tests.

Reshaping is done by the same runs that write the code, so the reshaped tests are not independent
proof on their own. Three things keep the proof:

1. **The test map**, as phase 02 kept for `brd`'s 206 command tests. For each milestone, every
   `am` test of the code it brings over is listed against the `unlit` test or table row that
   proves the same thing, or is listed as left behind with the reason (for example, a test of a
   private helper whose behaviour a public test already proves, or of a command not brought
   over). The map is a document in the milestone's pull request and the maintainer reads it.
   A behaviour no `unlit` test proves is a finding, not a footnote.
2. **The recordings of milestone 0**, which no later run may edit.
3. **Seam recordings** (builder's call, flagged for the maintainer). Milestones 3 and 4 hold the
   riskiest code and the full recordings only reach them in milestone 5. So milestone 0 also
   records `am` at two inner seams where input and output are plain data: the launcher (given a
   command, a timeout and an isolation mode, what comes back) and the steps (given a repository
   in a known state, what the step returns and what the repository looks like after). Milestones
   3 and 4 replay them. If a seam cannot be driven from outside `am` without reaching into its
   private parts, it is listed and skipped, not forced.

**Which tests run where.** `uv run pytest -q`, the gate after every subtask, runs the unit,
integration, acceptance and real-git tiers. The fake-harness scenarios (about 8 minutes in `am`)
run as a separate job in CI and must pass for a milestone to land. Soak tests are opt-in, as in
`am`.

## 8. Pinning `am` (milestone 0)

**What is carried.** `am`'s fake-harness scenarios (`tests/e2e/`, about 180, driven by the
scripted stand-in `fake_claude.py` against real git and a real board) and the command-level
contract of each kept command. Scenarios for `export`, `migrate` and the paid harness are left.

**What a recording holds**, per scenario:

- the commands run and, for each, its output envelope and exit code;
- the run's recorded events, in order;
- the final status of the run and of each story, subtask, phase and attempt;
- what changed on the board (statuses set, comments posted);
- what changed in git (branches created, what was merged where);
- the output of each read command (`status`, `runs`, `events`, `logs`) at the end.

**Making recordings comparable.** Ids, timestamps, temporary paths, process ids and host names
differ between runs. Each is replaced by a stable placeholder before saving, the way the phase 02
comparison masked ids and times. The masking is part of milestone 0 and is tested: running the
same scenario against `am` twice must give identical recordings.

**Rules.**

- A scenario is recorded only if it passes against `am`. One that cannot be made to pass is
  listed with the reason, not recorded.
- Recordings are committed. After milestone 0 lands they change only by a pull request that says
  why, landed by the maintainer.
- The recorder drives `am` as an installed command, in temporary data folders, never against the
  maintainer's real `am` or board data.

**The board under the scenarios.** `am` drives the real `brd`; `unlit` will drive its own board.
Phase 02 proved the two boards answer alike, so a recording's board changes are expressed as
board state (statuses, comments), not as `brd` command lines.

**Left to the builder:** the recording file format, the layout of the scenarios under `tests/`,
and how the replay harness substitutes `unlit` for `am`.

## 9. What comes before the first run

1. **The profile change, as its own pull request for the maintainer's approval.** It adds the
   four modules' allowed libraries (the fences of section 3) and the test tiers the engine needs
   and the profile lacks: tests on real git repositories, fake-harness end-to-end scenarios, and
   soak tests. `am`'s `brd` tier is not added, and no tier is added for tests carried unshaped.
   `xarch profile check` shows what changed against the bundled profile.
2. **The milestone cards** on the board, one milestone at a time, written when the one before
   has landed.

## 10. Deferred

- **Final verification moving inside the engine** (a note on roadmap item 3.3). It changes what a
  milestone run records, so it cannot be done while the engine is being checked against `am`'s
  recordings. Deferred by the maintainer to its own roadmap item after phase 03.

## 11. Risks

| Risk | Where | What limits it |
|---|---|---|
| Concurrency carried wrongly (writer thread, lease fence, async bridge) | Milestones 2, 4, 5 | Carried, not redesigned; the test map; soak tests; replay in 5. |
| Process isolation and signals | Milestones 3, 4 | The test map; the launcher's seam recordings; isolation scenarios in the recordings. |
| A reshaped test proves less than the `am` test it replaces, and nobody notices | Milestones 1 to 5 | The test map read by the maintainer; `am`'s reviewer role checks each subtask against it; the recordings do not depend on the reshaped tests. |
| Resume no longer exactly-once | Milestones 4, 5 | The resume scenarios are among the recordings. |
| Controller-and-adapter hops on a hot path (the runtime recording each phase) | Milestone 4 | The scale lesson of phase 02: a time budget in the acceptance tier for a recorded multi-story run. |
| Recordings that hide a difference behind a placeholder | Milestone 0 | Masks are named and narrow; the double-run test; the maintainer reads the mask list in the pull request. |
| A milestone's run stops on the machine's low memory or a usage limit | Any | As in phase 02: checkpoints make a resume lose nothing; resume always with the three gates. |

## 12. Done when

- All eleven commands exist and every recording of milestone 0 replays against `unlit` with
  identical results.
- `uv run pytest -q`, `uv run ruff check` and `uv run xarch check --strict` pass on `main`, and CI
  passes.
- Each milestone's pull request carries its test map: every `am` test of the code it brought over
  is matched to an `unlit` test or listed as left behind with a reason.
- The seam recordings that could be made replay in milestones 3 and 4.
- `xarch review` over the four modules has been run and every doubt it raised has been
  investigated.
