# 03.0.2.3 scenario: board runs and comments (spec)

Card `f72addf9`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `0d98964`, after card `9b5b2c33` (targeted
holds, the lane form, `lane-time`, the milestone, resume and parallel families).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous spec: `03-0-2-2-scenario-9b5b2c33.md`, cited as *milestone spec*.
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` tests this card
re-expresses are `tests/e2e/test_run_board.py` and `tests/e2e/test_board_comments.py` of the pin, cited as *board* and
*comments*; the comments test's board comes from the pin's `tests/e2e/conftest.py` (`milestone_board`, l. 299), cited
as *conftest*.

## Intent

Every test of those two `am` files (15 test functions: 12 in *board*, 3 in *comments*) gets one row in
`tests/scenario/TEST_MAP.md`: the command-level scenario whose recording proves the same thing, or `not recorded` with
the reason. Ten scenarios are recorded against the pin and checked without `am` by `uv run pytest tests/scenario -q`.

This is the first card that drives `am run --board`, so for the first time several **runs** (one per milestone) share
one store and run at once. The harness has a lane form for lanes inside one run; it has nothing for runs that
interleave with each other. The card adds:

1. **A board form** (`lanes.board_form`): a stable, order-free way to record a body whose runs interleave, that keeps
   each run's own order and every order between runs that `am` fixes, as properties.
2. **Cross-run order properties** (blocker before dependant, disjoint spans under one slot, implements that meet under
   two).
3. **One narrow mask**, `claim-holder`, for the pid, host and heartbeat age `am` writes inside a `ClaimedError` message.
4. **A `brd` shim** that fails only `brd comment ...` while a flag file exists, for the board-down scenario.
5. **Two families**, `board_run.py` and `board_comments.py`, with their case tables, checks, tests and recordings.

## Inherited constraints

Everything in the milestone spec's "Inherited constraints" table holds unchanged; the rows that shape this card:

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...`; the pin is never edited, nothing is `uv tool install`ed, `~/.local` is never touched | design l. 170; card |
| A recording holds the commands with envelope and exit code, the run's events in order, final statuses down to attempts, board changes, git changes, and the read commands' output at the end | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; the same scenario recorded twice gives identical recordings | design l. 221-224 |
| Masks are named and narrow; a recording never hides a difference behind a placeholder | design l. 267; milestone spec B4; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason in `NOT_RECORDED.md`, not forced | design l. 228-229; card |
| Recordings are committed and change only by a pull request that says why | design l. 230-231 |
| Every `am` and `brd` call runs with `XDG_DATA_HOME` and every data folder in the sandbox; never the real runs, board or this repository's git | design l. 232-233; card |
| Board changes are recorded as board state (statuses, comments) | design l. 235-237 |
| The format and the layout under `tests/` are the builder's call | design l. 239-240 |
| The test map: each `am` test against the scenario that proves it, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191 |
| The paid harness (`test_real_harness*.py`) is left out | design l. 210; card |
| Everything under `tests/scenario/`; recordings are plain files under `tests/scenario/recordings/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; recording is started by the documented command; `UNLIT_PIN_AM` missing makes recording fail with a clear message, never a skip | card |
| Where the order between parallel workers is not fixed in `am`, record it in a form that does not depend on it, say how in the README, and do not hide a real difference | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; never loosen the profile, a guard or a gate | card; `AGENTS.md` |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; also `uv run pytest tests/scenario -q` and the record command; the commit message says what was recorded | card |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started and recorded | run brief, "Process safety" |

## Files

`uv run xarch where` gives each new file below kind `support` (or `test` for `test_*.py`), scenario tier, imports from
`tests/scenario/` only. Run it for each new path before creating it.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/lanes.py` | modified | `board_form` and the cross-run properties (B1) |
| `tests/scenario/masking.py` | modified | the `claim-holder` mask (B2) |
| `tests/scenario/board_run.py` | new | the `board_*` family of *board* (B4) |
| `tests/scenario/board_comments.py` | new | the `brd` shim (B3) and the `board_down_comments` case (B5) |
| `tests/scenario/recorder.py` | modified | `SCENARIOS` and `CHECKS` gain the two families (B7) |
| `tests/scenario/test_lanes.py`, `test_masking.py`, `test_recorder.py`, `test_recordings.py` | modified | see Tests |
| `tests/scenario/test_board_run.py`, `test_board_comments.py` | new | see Tests |
| `tests/scenario/recordings/<name>.json` | new, ten | written only by the record command |
| `tests/scenario/TEST_MAP.md`, `NOT_RECORDED.md`, `README.md` | modified | B6, README |

`fake_claude.py`, `drive.py`, `recording.py`, `sandbox.py` and every existing recording do not change. Every existing
recording must mask to the same text after B2.

## Behaviour

### B1. The board form (`lanes.py`)

A **board body** holds several runs, one per milestone, that `am run --board` may run at once. Within one run `am`
fixes the order (each milestone here has one story with one subtask, so a run has one lane at a time); between runs
it does not, under `--max-concurrent 2` and also under `1` with two independent milestones (which one takes the one
slot first is not fixed: *board* l. 326-339 accepts either). What varies between passes in such a body, and nothing
else:

- the store-wide `gseq` of each run's events (runs interleave in one store);
- the order of `am runs`' listing (`started_at DESC, id DESC`, pin `store/queries.py` l. 338);
- the name order of the run folders (a run id is its start second and the milestone's random short id);
- the rank of each instant across the recording (the `time` mask ranks them);
- `git log`'s date order on a branch that holds commits of two runs, and the order of linked worktrees.

`board_form(body, run_order)` rewrites a whole format-2 body, before masking, so that none of these depends on the
order between runs, and marks it `observed["order"] = "lanes"` (`masking.LANE_ORDER`, so times are masked by the
existing `lane-time`):

1. **Events.** `runs` is first put in `run_order` (a list of run ids; a run not in it follows in its given order).
   Each run keeps its events in `am events`' own order; `seq` is unchanged; `gseq` is renumbered consecutively over
   the runs in that order: run k's i-th event gets `offset_k + i`, `offset_k` the number of events of the runs before
   it. Its `reads.events.envelope.data.events`, when the read answered ok, gets the same `gseq`s event by event. So
   `recording.py`'s `_events_problems` (l. 229-249) still holds for every run. `head` and every `as_of_seq` are read
   once at the end, after every run, and are left as they are.
2. **Listing.** `listing.envelope.data.runs`, when the read answered ok, is stably sorted by the position of each
   row's `id` in `run_order` (rows not in it last, in their given order).
3. **Run folders.** `observed.run_dirs`, when the body has it, is stably sorted by position in `run_order`
   (names not in it last, in their given order). `observed.launches` and `observed.properties` are lists parallel to
   `runs` that `board_form` does not reorder: the scenario builds `runs` and both lists in `run_order` in the first
   place.
4. **Git.** `git.before` and `git.after` are formed as `lane_form` forms them (each log in graph order from its
   branch's tip, the main worktree first, the others sorted by branch then path); the same helper is used.
5. Nothing is dropped: every key the body had is still there with the same values, only reordered or renumbered.

`run_order` is the order of the board payload's `milestones` entries (fixed: level order, and creation order within a
level, B4 "Order of the payload"),
each dispatched entry's `run_id`, followed by any other run of the case in first-seen order.

New pure functions, beside `story_span` and `phase_interval`, each over **raw** `am status` data (before the board
form and before masking); a comparison with a missing side is false here (unlike `order_properties`: these name runs
that must have run):

| Function | True when |
|---|---|
| `story_before(earlier_status, earlier_story, later_status, later_story)` | the earlier story's latest phase end is no later than the later story's earliest phase start (*board* l. 284-286) |
| `spans_disjoint(first_status, first_story, second_status, second_story)` | the two stories' spans do not overlap in either order (*board* l. 336-339) |
| `phases_meet(first_status, first_card, second_status, second_card, phase)` | the two subtasks' `phase` intervals intersect |

`board_form` and these functions run no command.

### B2. The `claim-holder` mask (`masking.py`)

`am`'s `ClaimedError` message (pin `cli.py` l. 935-946) is `<kind> <name> is being driven by run <run id> (pid <N> on
<host>, heartbeat <age>s ago); wait for it, or ` + "`am pause <run id>`". The pid and host masks cover only fields
named `pid` and `host`, so this string would carry a raw pid, host and age. Appended to `MASKS` right after `heartbeat`
and before `lane-time`:

| Name | Matches | Placeholder | Why |
|---|---|---|---|
| `claim-holder` | `(pid <digits> on <host>, heartbeat <number>s ago)` inside any string, `<host>` one or more characters other than `,`, `(`, `)` and whitespace, `<number>` digits with an optional fraction | `(pid <pid> on <host>, heartbeat <age>s ago)` | the holder's pid, host and heartbeat age differ on every pass; the run id beside them is masked by `run-id`. That the pid is the live holder's is kept as the raw property `holder_is_the_lease` (B4) |

Nothing else in such a string is touched. The README's masks table and "why" list gain the line; `test_masking.py` its
rows and the README order test.

### B3. The `brd` shim (`board_comments.py`)

`BrdShim(sandbox)` installs, as `sandbox.bin_dir / "brd"` (first on the sandbox's `PATH`), an executable `/bin/sh`
script that:

- when the flag file `<sandbox.base>/brd-down` exists **and** its first argument is `comment`, prints
  `brd shim: the board is down for comments` to stderr and exits 1 with no stdout (what `am`'s `board._run` turns
  into `BoardError`, as *comments* l. 57-63);
- otherwise `exec`s the real `brd` with the same arguments and stdin. The real `brd` is resolved with
  `shutil.which("brd", path=<the sandbox's PATH>)` **before** the shim is written, and its absolute path is baked in
  (quoted with `shlex.quote`), so the shim never calls itself. A missing real `brd` raises `RecordingError`.

`down()` creates the flag file, `up()` removes it (absent is fine). The switch is a file, not a variable: only
`FAKE_CLAUDE_*` may reach `am` (`drive.am_environment`, l. 77-92), and an `AM_` name is stripped. The recorder's own
`brd` calls go through the shim too; only `comment ...` is ever failed, and `drive.board_state` reads `brd list`, so it
is unaffected. The script holds no comment line other than its `#!` line.

### B4. `board_run.py`: the `board_*` family (*board*)

Same conventions as the milestone families (`milestone_run.py`): a frozen case dataclass, `CASES`, `SCENARIOS`,
`CHECKS`, one `<name>_failures(value) -> list[str]` per case working on a raw **and** a masked body (time facts read
only from `observed.properties`), and a scenario that raises `RecordingError(failures[0])` through
`milestone_run.checked`. The verify is `drive.VERIFY`.

**Boards.** Each milestone is one milestone card, one story, one subtask, titled as *board* `_milestone` (l. 101-116)
with label `L`: `Milestone L: a board run under a fake claude`, `Story L: the only story of milestone L`,
`l1: the only subtask of story L` (`l` the label lower-cased). `cards` names them `L`, `L.story`, `l1`. Every board
writes `milestone_run.UNION_ATTRIBUTE` to `.git/info/attributes` before its first command (*board* l. 119-127).

**Order of the payload.** `am` orders a board's levels and `milestones` by `brd tree`'s root order (pin
`dag.board_levels` keeps input order), and `brd` answers cards in creation order, so adding the milestones in the
table's order fixes both. Only a card's `blocked_by` is sorted by card id, which is random. It matters in one board,
`board_two_blockers_refused` (C's two blockers, in the refusal message and in the board state): there B is deleted
(`brd delete`) and added again, before its story, its subtask and C exist, until A's id sorts before B's. The redraws
have no bound, as in `milestone_resume.build_merged_base_board` (the precedent, whose docstring says why). No other
board redraws an id.

**Prefixes and branch names.** `am`'s test gives each milestone a chosen prefix (`bx`, `by`, ...) through
`branch_prefix_of`, which no command can do. By command, `am run --board` with no `--branch-prefix` gives each
milestone the prefix `dag.task_stem(<milestone card>)` = `<slug of its title>-<short id>` (pin `cli.py` l. 1483-1498,
`dag.py` l. 58-87). The family holds each title's slug as a constant table, its docstring citing that source:
milestone `L` -> `milestone-l-a-board-run`, subtask `l1` -> `l1-the-only-subtask-of`. From them, `prefix_of(cards,
L)`, `integrate_of(cards, L) = <prefix>-integrate` and `task_branch_of(cards, L) = <prefix>/task-<subtask stem>`. Every
check that names a branch also checks that the branch git shows for the card (`story_run.branch_of`) is the planned
one, so a wrong slug fails instead of passing. Divergence said in the map rows: the prefixes are `am`'s own default,
not the test's chosen ones.

**The board command.** `board_args(sandbox, concurrency) = ("run", "--board", "--repo-dir", <root>, "--base-branch",
"main", "--verify", VERIFY, "--max-concurrent", concurrency)`. `--max-concurrent` is always given (`am`'s CLI default
is 4, pin `cli.py` l. 1342; *board*'s `_run_board` default is 1).

**What `am` prints.** The envelope's `data` is the board payload: `{ok, board: true, levels: [{level, milestones:
[ids]}], milestones: [entry ...]}`, a dispatched entry `{milestone_id, status, **its run payload}`, a never-dispatched
one `{milestone_id, status: "blocked", blocked_by}` (pin `orchestrate.py` l. 3039-3117). `data.ok` is true only when
every entry is `done`. The exit code is 1 when some entry is `escalated`, else 0 (pin `cli.py` l. 2386-2397); a
refusal is exit 3 with `ok: false` and `error.type` (`drive.refused_as`).

**In place of `am`'s private reads.** `_load_run(...).base_branch` and a subtask's `base_branch` are read from that
run's `am status` (`run` and `stories[].subtasks[]` of its data); `_load_run(...).milestone_id` from that run's row in
`am runs` (the recorded `listing`: `am status`'s `run` holds no `milestone_id`); `_run_ids` from `am runs --repo-dir
<root>` (the recorded `listing`); `_run_dirs` from the names of the folders under `<data home>/agent-manager/runs`
(`observed.run_dirs`, in `run_order` where the board payload gives
one and by name otherwise, masked as run ids); `eventlines.run_lines(run)` from `am events <run>`'s `data.events`,
**without** the lease and control kinds (`lease_acquired`, `lease_released` and any `control_*`): raw `am events` starts
with `lease_acquired`, `am`'s journal lines start with `run_upsert`. `board.show(...).status` from `board.after`
(or `observed.between` when read mid-case). `_is_ancestor(a, b)` from `git.after.contains[b]` (`milestone_run.contained`).

**Every case records**, unless it says otherwise: `commands` (every acting command in order), `runs` = one
`run_section(..., logs=False)` per distinct run id, taken once at the end, `listing`, board and git before and after,
`observed.launches` (one `launches_by_card` per run, in `runs` order), `observed.run_dirs`, and `observed.properties`
(one dict per run: `order_properties` of that run's raw reads with no blockers, plus the case's cross-run properties
on the last run's dict, named below). Every child started is stopped and every hold released in a `finally`.

**Which cases use the board form.** Those where two milestones are dispatched in one level: `board_two_independent`,
`board_escalated_blocks_dependent`, `board_one_slot`. The others dispatch one milestone at a time (a chain, a refusal,
or a single milestone) and are recorded plainly; if the two-pass check shows one of them differing by run order, it
moves to the board form and the commit says so.

| Case | Setup and commands | Must leave behind (pass checks) | `observed` |
|---|---|---|---|
| `board_two_independent` (*board* l. 219-263 and 342-353) | X, Y; board form; rendezvous at count 2 (`parallel_milestone.rendezvous_switches`); `am run --board`, concurrency 2 | exit 0, `data.ok` true, `board` true; `levels == [{"level": 0, "milestones": [X, Y]}]`; entries for exactly X and Y, each `status` `done`, `done` true, `integrated.branch == integrate_of(L)`; the two `run_id`s differ; in `listing`, each run's `milestone_id` is its milestone; x1 and y1 `done` on the board; for each run, its `am events` lines without lease/control kinds are non-empty, the first is `run_upsert` with `payload.milestone_id` its milestone, every line's `run_id` is that run, every `run_upsert` names its milestone, no `story_upsert` payload has `milestone_id`; its real stories (`story` not null, minus the synthetic `integrate` and `bases`) hold its own story; X's and Y's real stories are disjoint; `rendezvous == 2`; `main` unmoved; properties true, including `implements_meet` (`phases_meet` on x1's and y1's `implement`) | `launches`, `run_dirs`, `rendezvous`, `properties` |
| `board_blocked_pair` (*board* l. 266-286) | A, B blocked by A; concurrency 2 | exit 0, `data.ok` true; `levels == [{0, [A]}, {1, [B]}]`; entries' `milestone_id`s in order `[A, B]`, both `done`; properties true, including `blocker_before_dependent` (`story_before` of A's story in A's run and B's story in B's run) | `launches`, `run_dirs`, `properties` |
| `board_escalated_blocks_dependent` (*board* l. 289-323) | A, C, B blocked by A (added in that order); board form; review-fail marker (`milestone_run.mark_review_fail`) names `task_branch_of(A)`; read `b1_before` (b1's board status); concurrency 2 | exit 1, `data.ok` false; `levels[0].milestones == [A, C]`, `levels[1] == {"level": 1, "milestones": [B]}`; A's entry `status` `escalated`, `escalated` true, `(story, subtask, failed_phase) == (A.story, a1, "review")`, and git shows a1's branch as the marker named; C's entry `done`; B's entry exactly `{"milestone_id": B, "status": "blocked", "blocked_by": [A]}`; exactly two runs (A's and C's) in `listing` and `run_dirs`, none whose `milestone_id` is B, and `run_dirs` exactly those two run ids (so no run folder is B's); no branch `task_branch_of(B)` and no worktree on it; b1's status in `board.after` equals `b1_before`; properties true | `launches`, `run_dirs`, `b1_before`, `properties` |
| `board_one_slot` (*board* l. 326-339) | X, Y; board form; concurrency 1 | exit 0, `data.ok` true; both `done`; properties true, including `spans_disjoint` (x's story in X's run against y's in Y's run) | `launches`, `run_dirs`, `properties` |
| `board_claim_refused` (*board* l. 356-377) | A, B blocked by A; `Holds([(b1, "explore")])`; `start_am` of `am run --card <b1> --repo-dir <root> --base-branch main --branch-prefix hold --verify VERIFY` with the holds' switches; wait held; read `before` = `{"runs": the run ids `am runs` lists, "run_dirs", "branches": the sorted branch names, "board": each card's status}`; `am run --board`, concurrency 1; read `after` the same way (the `am runs` entries themselves are not compared or stored: the live holder's `heartbeat_at` changes between reads); release; `finish_am` the card run | the board command: exit 3, `ok: false`, `error.type == "ClaimedError"`, message starts `card <b1> is being driven by run <the card run's id>` and holds the `claim-holder` form; `observed.holder_is_the_lease` true (the raw pid in the message equals the `pid` of the card run's lease in the raw `am runs` answer of the `before` read); `after == before` in every part (no new run, run folder, branch, or board status); `before.runs` holds only the card run. The card run then: exit 0, `status` `done`. Divergence: `am`'s test plants a `run_leases`/`run_claims` row for a fake run (*board* l. 167-190), a private table; here the claim is a real live `am run --card` held by the stand-in, so the "nothing left behind" is read around the refused command, not from an empty store | `launches`, `run_dirs`, `between` (`{"before": ..., "after": ...}`), `holder_is_the_lease`, `properties` |
| `board_two_blockers_refused` (*board* l. 380-398) | A, B, C blocked by A and B (B redrawn until A's id sorts first, "Order of the payload"); concurrency 1 | exit 3, `ok: false`, `error.type == "MilestoneBlockersError"`, message holds C's id and `chain them`; `listing`'s runs empty; `run_dirs == []`; git branches exactly `["main"]`; `board.after` statuses equal `board.before`; no stand-in launch (no run folder, so no log) | `run_dirs` |
| `board_stacks_on_blocker` (*board* l. 401-444) | A, B blocked by A; concurrency 1 | exit 0, `data.ok` true; levels `[{0,[A]},{1,[B]}]`; both `done`; B's `integrated.branch == integrate_of(B)`; A's run `base_branch == "main"`, B's `== integrate_of(A)`, and every subtask of B's story in B's status has `base_branch == integrate_of(A)` (non-empty); in `git.after.contains`: a1's branch and `integrate_of(A)` in b1's branch, `integrate_of(A)` in `integrate_of(B)`, b1's branch not in `integrate_of(A)`, `main` in b1's branch, neither a1's branch nor `integrate_of(A)` in `main`; `observed.b_worktree` (raw: whether b1's worktree exists, and if so whether the last commit touching `IMPLEMENTATION.md` on a1's branch is in that worktree's `HEAD` log) is either `{"exists": false}` or `{"exists": true, "holds_a": true}`; `main` unmoved; properties true, including `blocker_before_dependent` | `launches`, `run_dirs`, `b_worktree`, `properties` |
| `board_three_chain` (*board* l. 447-477) | A, B by A, C by B; concurrency 2 | exit 0, `data.ok` true; levels `[{0,[A]},{1,[B]},{2,[C]}]`; all three `done`; base branches `main`, `integrate_of(A)`, `integrate_of(B)` for A's, B's, C's runs; contains: a1's branch, b1's branch, `integrate_of(A)`, `integrate_of(B)` each in c1's branch; `integrate_of(B)` in `integrate_of(C)`; `integrate_of(A)` in `integrate_of(B)`; `main` in c1's branch; c1's branch not in b1's; b1's not in a1's; `main` unmoved; properties true, including `blocker_before_dependent` for A-B and B-C (named `a_before_b`, `b_before_c`) | `launches`, `run_dirs`, `properties` |
| `board_relaunch_stacks` (*board* l. 480-518) | A only; `am run --board`, concurrency 1; read A's board status; when it is not `done`, `brd update <A> --status done` (recorded in `observed.between.set_done` as true or false); read `between` (A's status, the tips of `integrate_of(A)` and a1's branch, the branch names); add B blocked by A (with its story and subtask); `am run --board` again, concurrency 1 | first: exit 0, `data.ok` true, `integrate_of(A)` in `between`'s branches, A's status after the first run not `merged`. Second: exit 0, `data.ok` true; `levels == [{"level": 0, "milestones": [B]}]`; entries exactly B, `done`; B's run `base_branch == integrate_of(A)`; exactly one run in `listing` whose `milestone_id` is A; a1's branch and `integrate_of(A)` in b1's branch; `integrate_of(A)` in `integrate_of(B)`; `integrate_of(A)` and a1's branch tips in `git.after` equal `between`'s; `main` unmoved | `launches`, `run_dirs`, `between`, `properties` |

`holder_is_the_lease`, `b_worktree` and every cross-run property are computed from raw reads before masking and stored
as booleans or small dicts of booleans, so a masked recording still answers them.

### B5. `board_comments.py`: the `board_down_comments` case (*comments*)

Board: `am`'s milestone board as `story_run.build_board` builds it (conftest l. 299-326: milestone; A with a1, a2 by a1;
B by A with b1; C by B with c1), plain form (its stories run one after another). Commands: install `BrdShim`;
`down()`; `run_am` of `drive.milestone_args(sandbox, milestone)`; `up()`; read `between` (every card's status and
comments from `board_state`); the same `am run --milestone` again; the same a third time; then the usual reads. Each
`am run` is a fresh process: `am resume` refuses a done run, so a relaunch is the next life (*comments* l. 222-224).

Must leave behind, with `<r1>`, `<r2>`, `<r3>` the three run ids, `order = [a1, a2, b1, c1]`, a comment warning a
`data.warnings` string starting `board comment `:

- **Run 1** (*comments* l. 230-266): exit 0, `done` true, no `escalated`, `completed == order`; its `am status` run
  status `done`; exactly five comment warnings: for each card of `order` one naming `board comment <r1>/<card>/done on
  card <card> not posted (attempt 1 of 3), will retry: ` and one naming `board comment <r1>/<milestone>/run-end:<token>
  on card <milestone> not posted (attempt 1 of 3), will retry: `, `<token>` non-empty; each warning ends with the
  shim's message (`brd shim: the board is down for comments` appears in it). In `between`: every card `done` and no
  card has a comment. (`am`'s test reads the outbox, a private table, for the same keys, states and attempt counts; the
  warnings name each key with its attempt, and the board proves what was posted.)
- **Run 2** (*comments* l. 268-300): exit 0, `done` true, `completed == []`, a new run id, no comment warning. On the
  board after it (`observed.after_second`, `board_state` read between run 2 and run 3): each card of `order` has exactly one comment, by author `am`, first line
  `am · done · run <r1>`, last line `am-key: <r1>/<card>/done`, a line `branch: <its branch>` (the branch git shows for
  it, `story_run.branch_of`), at most 1500 characters; A, B and C have none; the milestone has exactly two, the first
  `am · done · run <r1>` keyed exactly the run-end key warned in run 1 (same token), the second `am · done · run <r2>`
  keyed `<r2>/<milestone>/run-end:<non-empty token>`.
- **Run 3** (*comments* l. 302-327): exit 0, `done` true, no comment warning; every subtask's and story's comments in
  `board.after` equal those in `observed.after_second`; the milestone's first two comments equal them, and it has a
  third, `am · done · run <r3>` keyed `<r3>/<milestone>/run-end:<non-empty token>`, same shape; every `am-key` on the
  board is unique. (`am`'s test compares comment ids; `board_state` keeps author and body only, so "nothing posted
  twice" is identical comment lists plus unique keys.)

`observed`: `launches` (per run), `between`, `after_second`. The `<token>`s are 32 hex and masked by `hex32`, so the
same token in a warning and a comment gets the same placeholder.

### B6. `TEST_MAP.md` and `NOT_RECORDED.md`

Two new sections in the existing row shape (`MAP_ROW`, `test_recordings.py` l. 84), in each file's order:

`## tests/e2e/test_run_board.py`

| `am` test | Scenario | Proof column says |
|---|---|---|
| `test_this_module_runs_in_the_default_suite_unmarked` | not recorded | hygiene of `am`'s pytest markers: no `am` behaviour to record; the board scenarios run in the scenario recordings instead |
| `test_two_independent_milestones_both_finish` | `board_two_independent` | the board envelope; `listing` (in place of `_load_run`); each run's `am events` without lease kinds (in place of `eventlines.run_lines`); prefixes are `am`'s default per-milestone stems, not the test's chosen ones |
| `test_a_blocked_by_pair_runs_in_order` | `board_blocked_pair` | levels, entry order, `blocker_before_dependent` from `am status` |
| `test_an_escalated_milestone_blocks_its_dependent_and_not_its_sibling` | `board_escalated_blocks_dependent` | the envelope; `listing` and `run_dirs` (in place of `_run_ids` and `_run_dirs`); git and board for B |
| `test_one_shared_slot_runs_two_independent_milestones_one_after_the_other` | `board_one_slot` | `spans_disjoint` from `am status` |
| `test_two_shared_slots_let_two_milestones_meet_inside_implement` | `board_two_independent` | `rendezvous == 2` and `implements_meet` |
| `test_a_claim_on_a_later_milestone_refuses_the_whole_board_up_front` | `board_claim_refused` | the refusal; `between`; the claim is a live held `am run --card`, not a planted private row |
| `test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front` | `board_two_blockers_refused` | the refusal; empty `listing` and `run_dirs`; only `main`; board unchanged |
| `test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch` | `board_stacks_on_blocker` | base branches from `am status`; `git.after.contains`; `b_worktree`; `_is_ancestor`'s own refusal of an unknown ref is a helper check of `am`'s test, with no `am` behaviour |
| `test_a_three_milestone_chain_stacks_each_link_on_the_one_before` | `board_three_chain` | base branches; containment |
| `test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch` | `board_relaunch_stacks` | `between`; the second envelope; `listing` |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; no scenario to record |

`## tests/e2e/test_board_comments.py`

| `am` test | Scenario | Proof column says |
|---|---|---|
| `test_the_brd_shim_fails_only_comment_calls_while_down` | `board_down_comments` | run 1's warnings with statuses still set and no comment posted, run 2's comments posted once up; the shim itself is tested by `test_board_comments.py`'s `test_the_brd_shim_fails_only_comment_calls_while_down` |
| `test_board_down_run_ends_done_with_warnings_and_next_life_flushes` | `board_down_comments` | as B5; the outbox's states are proved by the board, not read |
| `test_no_brd_shim_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process `monkeypatch`; the shim lives in a fresh sandbox per case |

`NOT_RECORDED.md` gains no entry, as nothing here needs one: the three `not recorded` rows are hygiene tests with no
scenario. If a case of B4 or B5 cannot be made to pass against the pin, its row becomes `not recorded`, it gets an
entry under its scenario name in the existing shape, the commit says why, and its checks are never weakened to pass.

### B7. Registry

`recorder.SCENARIOS` and `recorder.CHECKS`: as today, then `board_run.CASES` in table order, then
`board_comments.CASES`. `main`, `record` and the exit codes do not change.

### B8. Errors

| Condition | Result |
|---|---|
| `UNLIT_PIN_AM` unset or wrong | exit 1, the existing message; nothing written (unchanged) |
| A case fails a pass check, or a hold is never reached | exit 1, `<name>: <first failure>` (or the timeout message); every child stopped, every hold released, nothing written |
| No real `brd` on the sandbox's `PATH` when the shim is installed | `RecordingError` naming `brd` |
| The two passes differ | exit 1, `the two passes differ` and the diff; fixed by the board form or a narrow named mask added the B2 way, never by dropping a field that holds a real difference |

## Tests

All in `tests/scenario/`, the scenario tier (`xarch where` gives it every file here); none needs `am` or
`UNLIT_PIN_AM`; none skips. Table tests use `pytest.param(..., id=<a sentence>)`.

| File | Test | Proves | Why this tier |
|---|---|---|---|
| `test_lanes.py` | `test_board_form_renumbers_gseq_over_runs_in_order` | two hand-built two-run bodies whose raw `gseq`s interleave differently give identical `runs` (put in `run_order`, each run's events in its own order, `gseq` consecutive across runs) and identical `reads.events` | pure functions over hand-built values; scenario tier because the module is scenario support |
| | `test_board_form_sorts_the_listing_and_forms_git` | a listing and `observed.run_dirs` in two orders each give one, sorted by `run_order`, unknown ids last; git logs in graph order, worktrees main first then by branch | idem |
| | `test_board_form_keeps_every_key_and_marks_the_body` | apart from `observed.order == "lanes"`, the set of paths and the multiset of leaf values other than `gseq` are unchanged; the result, with `format`, `scenario` and `am` added, passes `recording.problems` | idem |
| | `test_cross_run_properties` (table) | `story_before`, `spans_disjoint`, `phases_meet` true on a well-ordered pair of statuses and false on one row each breaking it, and false on a missing side | idem |
| `test_masking.py` | `test_claim_holder_masks_only_the_holder` | the `ClaimedError` message with a pid, a host with dots and dashes, and a fractional age gives the placeholder form; the run ids in it are masked by `run-id`; a string without the form is unchanged | masks are tested here |
| | `test_the_readme_lists_every_mask` | updated to the new name in order | idem |
| `test_board_comments.py` | `test_the_brd_shim_fails_only_comment_calls_while_down` | in a built sandbox with one card and the shim: `shutil.which("brd", path=<sandbox PATH>)` is the shim; down, `brd comment list <card>` and `brd comment add` exit 1, stdout empty, stderr the shim's message; `brd show <card>` and `brd update <card> --status <its status>` succeed; up, `brd comment list <card>` answers ok with no comment (the add while down never reached the board), and a `brd comment add` then succeeds | the shim is scenario support; it runs the real `brd`, as every sandbox test does, and no `am` |
| | `test_board_down_comments_check_passes_a_passing_value`, `test_board_down_comments_check_names_each_failure` (table, one row per clause of B5) | the failures function on hand-built values, raw and masked | hand-built values only |
| `test_board_run.py` | per case `test_<case>_check_passes_a_passing_value` and `test_<case>_check_names_each_failure` (table, one row per must-leave-behind clause) | each failures function on hand-built values, raw and masked | idem |
| | `test_the_slugs_name_the_branches` | each slug constant equals its title slugged by the cited rule, computed in the test | idem |
| | `test_the_planned_names` | `prefix_of`, `integrate_of`, `task_branch_of` for hand-made ids, raw and masked (`<uuid:N>` -> `<uuid8:N>`) | idem |
| | `test_the_cases_are_registered` | every `CASES` name of both families is in `SCENARIOS` and `CHECKS` | idem |
| `test_recorder.py` | `test_every_scenario_is_registered_in_order_with_its_check` | the family list gains the two new `CASES` | registry |
| `test_recordings.py` | `AM_TESTS` | gains the two files' 15 function names in order | committed recordings, read without `am` |
| | `UNRECORDED` and `test_every_test_left_unrecorded_has_a_reason_and_an_entry` | re-keyed, not loosened: `test_no_rendezvous_is_left_armed_for_later_tests` is now in two files, so `UNRECORDED` is keyed by `(file, test)` and the check compares `[(section, row["test"]) ...]` of the `not recorded` rows, in map order, with `list(UNRECORDED)`; it gains the three new hygiene rows with `None`; every other assertion is as today | idem |
| | `LANE_RECORDINGS` and `test_the_lane_recordings_hold_their_properties` | gains `board_two_independent`, `board_escalated_blocks_dependent`, `board_one_slot` | idem |
| | existing tests | every new recording is well formed, canonical, holds no raw varying value, is registered, passes its check, and is named in the map | idem |

**Proved by the record command, not by `pytest`.** That each case passes against the pin and two passes are identical:
`UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder board_two_independent
board_blocked_pair board_escalated_blocks_dependent board_one_slot board_claim_refused board_two_blockers_refused
board_stacks_on_blocker board_three_chain board_relaunch_stacks board_down_comments` exits 0.

## README

- File list: `board_run.py`, `board_comments.py` (with the shim); `lanes.py`'s line names the board form.
- Masks table and "why" list: `claim-holder`.
- Families table: both families, their cases and `observed` names; a line that a board case takes a few minutes per
  pass (several milestones each).
- **Order between processes** gains a paragraph on the board form: which cases use it and why (two milestones in one
  level, including under one slot, where which goes first is not fixed); what it renumbers (`gseq` over runs in the
  payload's order), sorts (the listing and the run folders by that order) and forms (git as the lane form); that times are masked by
  `lane-time`; that each run keeps its own order; and which orders between runs are kept as properties
  (`blocker_before_dependent`, `a_before_b`, `b_before_c`, `spans_disjoint`, `implements_meet`). It also says that
  the payload's order is the milestones' creation order, that the two-blocker board redraws an id so `blocked_by` is
  fixed, as the merged-base board does, and that the claim case pins its order with a hold.
- The test map section: two new files; `UNRECORDED` is keyed by file and test.
- A short section on the `brd` shim: a flag file, not a variable, because only `FAKE_CLAUDE_*` reaches `am`; only
  `brd comment ...` fails.

## Out of scope

- The other `am` e2e files (sibling cards of S2 and later stories), seam recordings, the CI job (design l. 193-204).
- Replay against `unlit` (milestones 2 to 5).
- `test_real_harness*.py` (design l. 210).
- `am run --board --dry-run` and `--detach` (not exercised by *board*).
- Any change to `unlit/`, `pyproject.toml`, the profile, guards, CI, `fake_claude.py`, `drive.py`, `recording.py`,
  `sandbox.py`, the existing recordings, or the pin checkout.
- `am`'s private tables (`run_leases`, `run_claims`, the comment outbox): read only through commands, the board and
  git.
- Testing the order between runs itself where `am` does not fix it: neither recorded nor checked.

## Verification before finishing

- `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`: all pass, no skips.
- The record command above exits 0, then `uv run pytest tests/scenario -q` again on the committed files.
- `git -C /home/mtts/Code/agent-manager-pin status --porcelain` is empty and its HEAD is `74cc2a0`; nothing under
  `~/.local` changed.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green with no new `enforcement` finding.
- The commit message lists every scenario recorded (`recorded: ... against am 74cc2a0, two identical passes each`),
  any case sent to `NOT_RECORDED.md` and why, the board form, the `claim-holder` mask and the `brd` shim.

## Notes for the planner

- Suggested tasks, in order:
  1. `board_form` and the cross-run properties in `lanes.py`, with `test_lanes.py`.
  2. The `claim-holder` mask with its tests and README line.
  3. `board_run.py`: boards (with the two-blocker redraw), slugs and planned names, the board command, and the chain and refusal
     cases (`board_blocked_pair`, `board_two_blockers_refused`, `board_stacks_on_blocker`, `board_three_chain`,
     `board_relaunch_stacks`) with their tests and recordings (needs the pin).
  4. The concurrent cases (`board_two_independent`, `board_escalated_blocks_dependent`, `board_one_slot`) in the board
     form, and `board_claim_refused`, with their tests and recordings.
  5. `board_comments.py`: the shim and its test, then `board_down_comments` with its tests and recording.
  6. `TEST_MAP.md`, README sections, `test_recordings.py` (`AM_TESTS`, `UNRECORDED` re-keyed, `LANE_RECORDINGS`) and
     `test_recorder.py`.
- Verify the slug constants against `dag.slugify` by reading it, and in the first recording that the planned branch
  names equal the ones git shows; a mismatch is a wrong constant, not a reason to loosen the check.
- If the raw `ClaimedError` message differs from B2's form (for example the age format), widen the pattern only to
  what the pin prints, and say so in the commit.
- Run each new scenario through the record command as soon as it exists; if two passes differ, read the diff: a
  difference in run order is fixed by the board form, a new varying value by a narrow named mask added the B2 way and
  said in the commit; anything else is a real difference and is reported.
- The held card run in `board_claim_refused` must be released and finished before the case's reads, and stopped by its
  recorded pid in the `finally` if anything fails; never `pkill`.
