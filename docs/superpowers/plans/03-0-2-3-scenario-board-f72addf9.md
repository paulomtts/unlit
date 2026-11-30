<!-- The spec this plan implements, prepended verbatim. The plan starts at the next horizontal rule. -->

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

---

# 03.0.2.3 Board runs and comments, recorded: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record ten command-level scenarios (the `board_*` family and `board_down_comments`) against the pinned `am`, and map all 15 tests of `am`'s `tests/e2e/test_run_board.py` and `tests/e2e/test_board_comments.py` in `tests/scenario/TEST_MAP.md`.

**Architecture:** `lanes.py` gains `board_form`, which rewrites a body whose runs (one per milestone) interleaved in one store into an order-free form: `gseq` renumbered over the runs in the board payload's order, the run listing and run folders sorted by that order, git formed as the lane form forms it. Three pure cross-run properties (`story_before`, `spans_disjoint`, `phases_meet`) keep the orders between runs that `am` does fix. `masking.py` gains one narrow mask, `claim-holder`. Two new family modules: `board_run.py` (nine `board_*` cases) and `board_comments.py` (a `brd` shim switched by a flag file, and the `board_down_comments` case). Both are registered in `recorder.py`; recordings are made only by the record command against the pin.

**Tech Stack:** Python 3.13, pytest, the standard library; `git`, `brd` and `uv` on `PATH`; the pinned `am` at `/home/mtts/Code/agent-manager-pin` (`74cc2a0`), run only as `uv run --project <pin> am ...`.

**Spec:** `docs/superpowers/specs/03-0-2-3-scenario-board-f72addf9.md` (prepended above). Read `tests/scenario/README.md` and the previous family modules `tests/scenario/milestone_run.py` and `tests/scenario/parallel_milestone.py` before you start: this plan reuses their helpers by name.

## Global Constraints

- No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...`; the pin is never edited, nothing is `uv tool install`ed, `~/.local` is never touched.
- Everything new lives under `tests/scenario/`. `fake_claude.py`, `drive.py`, `recording.py`, `sandbox.py`, every existing recording, `pyproject.toml`, the profile, guards and CI do not change.
- `uv run pytest tests/scenario -q` passes without `am` and without `UNLIT_PIN_AM`, with no skips and no xfails.
- Run `uv run xarch where tests/scenario/<file>` before creating each new file. It must say kind `support` (or `test` for `test_*.py`), scenario tier, `test code: from tests/scenario/ only`.
- No `#` comments in code (the shim's `#!/bin/sh` line is the only `#` line it holds). Docstrings say the contract only. Line length is 140 (`ruff.toml`). Imports are absolute (`from tests.scenario...`).
- When `ruff check` reports `E501`, wrap the line without changing what it does. When it reports `I001`, run `uv run ruff check --fix tests/scenario`. Neither is a reason to change a test's meaning.
- Masks are named and narrow; a recording never hides a difference behind a placeholder; never drop a field that holds a real difference to make two passes agree.
- A scenario is recorded only if it passes against `am`. When one cannot pass, its map row becomes `not recorded` with an entry in `NOT_RECORDED.md` under the scenario's name, and the commit says why. Its checks are never weakened.
- Never run `pkill`, `killall` or `kill` by pattern. Signal only a pid the recorder started and recorded (`stop_group(process.pid)`).
- The verify command is `git rev-parse --verify HEAD` (`drive.VERIFY`). `am run --board` is always given `--max-concurrent` and never `--branch-prefix`.
- Record with: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder <names>`. It must exit 0; every run of it writes two identical passes.
- The gates before every commit: `uv run pytest tests/scenario -q`, `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (no new `enforcement` finding).

## Deviations from the spec's wording, decided here

- `claim-holder` rewrites string **values** only, never object keys: rewriting a key could merge two keys silently, and no `am` output holds a `ClaimedError` message as a key. The README row says "string value".
- `board_body` takes a `cross` callable that receives every run's raw `am status` data by run id, so a case computes its cross-run properties from raw reads before masking without reading `am status` twice.
- A milestone that has no `run_id` in the payload maps to `None` in `runs_by_label`; a cross-run property over `None` reads an empty status and is `false`, so a case whose milestone was never dispatched fails its property check instead of raising.
- `properties_failures` of `milestone_run.py` asks every run for the extra names; the board cases put cross-run properties on the last run only, so `board_run.py` adds `board_properties_failures` (the lane properties on every run, the extra names on the last).
- In `board_two_independent`'s check, the per-run checks (listing, journal, disjoint stories) are skipped when the two run ids are missing or equal, so that clause fails alone.
- `test_board_run.py` holds the spec's per-case `test_<case>_check_passes_a_passing_value` and `test_<case>_check_names_each_failure` as two tables over every case, `test_each_case_check_passes_a_passing_value` and `test_each_case_check_names_each_failure`: each case's name is a parameter, so each case still has its passing rows and one row per broken clause.
- Each family task adds its own map rows, `UNRECORDED` entries and registry lines, so the suite stays green after every task. `AM_TESTS` gains a file when its section is complete. The README's families table, "Order between processes", "The test map" and the shim section are written in the last task; the masks table row is written with the mask (Task 2).

## Review Focus

1. **The shim installed twice in one sandbox.** `shutil.which` would then find the shim itself and bake it in, and every `brd` call would `exec` itself forever. Expected: the second `BrdShim(sandbox)` raises `RecordingError` naming `brd`, before writing anything. Pinned in Task 5 (`test_a_second_shim_in_one_sandbox_is_refused`).
2. **A `ClaimedError` message whose host has dots and dashes, or whose age has a fraction.** Expected: `claim-holder` masks the whole holder, and the `run-id` mask still numbers the run id beside it. A string in the other form `am` prints (`RunIsLiveError`'s `in pid N on host (heartbeat Ks ago)`) is left alone. Pinned in Task 2 (`test_claim_holder_masks_only_the_holder`).
3. **A board body with a refused events or listing read** (`envelope` null or `ok: false`). Expected: `board_form` reorders `runs` and renumbers `runs[i].events`, leaves the refused read untouched, and does not raise. Pinned in Task 1 (`test_board_form_leaves_a_refused_read_alone`).
4. **A raw pid that is not the lease holder's**, or a refused message with no holder form, or no lease in the listing. Expected: `holder_is_the_lease` is `false` in each case, never raising. Pinned in Task 4 (`test_holder_is_the_lease`).
5. **A cross-run property over a run that never ran** (a phase missing a side, or no story). Expected: `story_before`, `spans_disjoint` and `phases_meet` are `false`, never raising and never skipped as true. Pinned in Task 1 (rows of `test_cross_run_properties`).

---

### Task 1: The board form and the cross-run properties (`lanes.py`)

**Files:**
- Modify: `tests/scenario/lanes.py` (module docstring l. 1-7; imports l. 9-11; append after `phase_interval`, l. 120)
- Test: `tests/scenario/test_lanes.py` (imports l. 5; append at the end of the file)

**Interfaces:**
- Consumes: `lanes._form_git_state(state)`, `lanes.story_span(status_data, story)`, `lanes.phase_interval(status_data, card, phase)`, `masking.LANE_ORDER` (all existing).
- Produces:
  - `board_form(body: dict, run_order: Sequence[str]) -> dict`
  - `story_before(earlier_status: dict, earlier_story: str, later_status: dict, later_story: str) -> bool`
  - `spans_disjoint(first_status: dict, first_story: str, second_status: dict, second_story: str) -> bool`
  - `phases_meet(first_status: dict, first_card: str, second_status: dict, second_card: str, phase: str) -> bool`

- [ ] **Step 1: Write the failing tests**

In `tests/scenario/test_lanes.py`, replace the import line

```python
from tests.scenario.lanes import LANE_PROPERTIES, graph_order, lane_form, order_properties, phase_interval, story_span
```

with

```python
from tests.scenario.lanes import (
    LANE_PROPERTIES,
    board_form,
    graph_order,
    lane_form,
    order_properties,
    phase_interval,
    phases_meet,
    spans_disjoint,
    story_before,
    story_span,
)
```

Then append to the end of the file (after `test_story_span_and_phase_interval_read_raw_times`; the new constants call `_t`, which is defined above them):

```python
RUN_X = "20261130T120000Z-0aaaaaaa"
RUN_Y = "20261130T120001Z-0bbbbbbb"
RUN_Z = "20261130T120002Z-0ccccccc"
RUN_W = "20261130T120003Z-0ddddddd"
BOARD_KINDS = ("lease_acquired", "run_upsert", "phase_upsert", "run_upsert")
"""The kinds of a hand-built board run's four events, in its own order."""


def _board_run(run_id, story, gseqs):
    events = [
        {
            "seq": index + 1,
            "gseq": gseq,
            "event": kind,
            "story": story if kind == "phase_upsert" else None,
            "card": None,
            "phase": None,
            "attempt": None,
        }
        for index, (kind, gseq) in enumerate(zip(BOARD_KINDS, gseqs, strict=True))
    ]
    full = [{**event, "payload": {}, "run_id": run_id, "ts": "2026-11-30T12:00:00+00:00"} for event in events]
    return {
        "run": run_id,
        "events": events,
        "final_status": {"run": "done", "stories": []},
        "reads": {
            "status": _entry(["status", run_id], {}),
            "events": _entry(["events", run_id], {"events": full, "head": 8}),
            "logs": [],
        },
    }


def _board_body(runs, listing=(RUN_X, RUN_Y), run_dirs=(RUN_X, RUN_Y), log_order=DATE_ORDER_ONE):
    return {
        "cards": {"A": A, "B": B},
        "commands": [_entry(["run", "--board"], {"ok": True, "board": True})],
        "streams": [],
        "runs": runs,
        "listing": _entry(["runs"], {"runs": [{"id": run_id} for run_id in listing]}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"before": _git_state(log_order), "after": _git_state(log_order), "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": [{}, {}], "run_dirs": list(run_dirs)},
    }


def test_board_form_renumbers_gseq_over_runs_in_order():
    one = _board_body([_board_run(RUN_X, A, (1, 3, 5, 7)), _board_run(RUN_Y, B, (2, 4, 6, 8))])
    two = _board_body([_board_run(RUN_Y, B, (1, 2, 5, 6)), _board_run(RUN_X, A, (3, 4, 7, 8))])

    formed_one, formed_two = board_form(one, [RUN_X, RUN_Y]), board_form(two, [RUN_X, RUN_Y])

    assert formed_one["runs"] == formed_two["runs"]
    assert [run["run"] for run in formed_one["runs"]] == [RUN_X, RUN_Y]
    assert [[event["gseq"] for event in run["events"]] for run in formed_one["runs"]] == [[1, 2, 3, 4], [5, 6, 7, 8]]
    assert [[event["seq"] for event in run["events"]] for run in formed_one["runs"]] == [[1, 2, 3, 4], [1, 2, 3, 4]]
    for run in formed_one["runs"]:
        data = run["reads"]["events"]["envelope"]["data"]
        assert [event["gseq"] for event in data["events"]] == [event["gseq"] for event in run["events"]]
        assert data["head"] == 8


def test_board_form_sorts_the_listing_and_forms_git():
    runs = [_board_run(RUN_X, A, (1, 2, 3, 4)), _board_run(RUN_Y, B, (5, 6, 7, 8))]
    one = _board_body(runs, listing=(RUN_Z, RUN_Y, RUN_W, RUN_X), run_dirs=(RUN_Y, RUN_Z, RUN_X, RUN_W), log_order=DATE_ORDER_ONE)
    two = _board_body(runs, listing=(RUN_Y, RUN_X, RUN_Z, RUN_W), run_dirs=(RUN_X, RUN_Y, RUN_Z, RUN_W), log_order=DATE_ORDER_TWO)

    formed_one, formed_two = board_form(one, [RUN_X, RUN_Y]), board_form(two, [RUN_X, RUN_Y])

    for formed in (formed_one, formed_two):
        assert [row["id"] for row in formed["listing"]["envelope"]["data"]["runs"]] == [RUN_X, RUN_Y, RUN_Z, RUN_W]
        assert formed["observed"]["run_dirs"] == [RUN_X, RUN_Y, RUN_Z, RUN_W]
    for side in ("before", "after"):
        assert formed_one["git"][side] == formed_two["git"][side]
        assert [commit["subject"] for commit in formed_one["git"][side]["log"]["m3-integrate"]] == ["merge", "x1", "m1", "m0", "y1"]
        assert [worktree["path"] for worktree in formed_one["git"][side]["worktrees"]] == ["/w/project", "/w/detached", "/w/a", "/w/z"]


def test_board_form_keeps_every_key_and_marks_the_body():
    runs = [_board_run(RUN_Y, B, (2, 4, 6, 8)), _board_run(RUN_X, A, (1, 3, 5, 7))]
    body = _board_body(runs, listing=(RUN_Y, RUN_X), run_dirs=(RUN_Y, RUN_X))

    formed = board_form(body, [RUN_X, RUN_Y])

    assert "order" not in body["observed"]
    assert formed["observed"]["order"] == "lanes"
    paths_before, paths_after = {path for path, _ in _leaves(body)}, {path for path, _ in _leaves(formed)}
    assert paths_after - paths_before == {".observed.order"}
    assert paths_before - paths_after == set()
    before = [leaf for leaf in _leaves(body) if not leaf[0].endswith(".gseq")]
    after = [leaf for leaf in _leaves(formed) if not leaf[0].endswith(".gseq") and leaf[0] != ".observed.order"]
    assert sorted(map(repr, before)) == sorted(map(repr, after))
    stamped = {**formed, "format": 2, "scenario": "x", "am": {"commit": "74cc2a0" + "0" * 33}}
    assert problems(stamped, "x") == []


@pytest.mark.parametrize(
    "envelope",
    [
        pytest.param(None, id="a read with no envelope is left alone"),
        pytest.param({"ok": False, "error": {"type": "E", "message": "m"}}, id="a refused read is left alone"),
    ],
)
def test_board_form_leaves_a_refused_read_alone(envelope):
    body = _board_body([_board_run(RUN_Y, B, (2, 4, 6, 8)), _board_run(RUN_X, A, (1, 3, 5, 7))])
    body["runs"][0]["reads"]["events"]["envelope"] = envelope
    body["listing"]["envelope"] = envelope

    formed = board_form(body, [RUN_X, RUN_Y])

    assert [run["run"] for run in formed["runs"]] == [RUN_X, RUN_Y]
    assert formed["runs"][1]["reads"]["events"]["envelope"] == envelope
    assert [event["gseq"] for event in formed["runs"][1]["events"]] == [5, 6, 7, 8]
    assert formed["listing"]["envelope"] == envelope


def _one_story(story, card, explore, implement):
    phases = [
        {"name": "explore", "started_at": _t(explore[0]), "ended_at": _t(explore[1])},
        {"name": "implement", "started_at": _t(implement[0]), "ended_at": _t(implement[1])},
    ]
    return {"stories": [{"card_id": story, "subtasks": [{"card_id": card, "phases": phases}]}]}


EARLY = _one_story(A, "a1", (0, 2), (2, 4))
"""Story A's span 0..4, a1's implement 2..4."""

LATE = _one_story(B, "b1", (5, 6), (6, 8))
"""Story B's span 5..8, b1's implement 6..8."""

TOUCHING = _one_story(B, "b1", (4, 5), (5, 8))
"""Story B's span 4..8: it starts as `EARLY` ends."""

MEETING = _one_story(B, "b1", (1, 2), (3, 8))
"""Story B's span 1..8, b1's implement 3..8: it overlaps `EARLY`."""

HALF = {
    "stories": [{"card_id": B, "subtasks": [{"card_id": "b1", "phases": [{"name": "implement", "started_at": _t(3), "ended_at": None}]}]}]
}
"""Story B started and never ended."""

NOTHING = {"stories": []}
"""A run with no story."""


@pytest.mark.parametrize(
    "function, arguments, holds",
    [
        pytest.param(story_before, (EARLY, A, LATE, B), True, id="a story that ends before the other starts is before it"),
        pytest.param(story_before, (EARLY, A, TOUCHING, B), True, id="a story that ends as the other starts is before it"),
        pytest.param(story_before, (EARLY, A, MEETING, B), False, id="a story that ends after the other starts is not before it"),
        pytest.param(story_before, (EARLY, A, NOTHING, B), False, id="a story is not before a missing story"),
        pytest.param(spans_disjoint, (EARLY, A, LATE, B), True, id="spans one after the other are disjoint"),
        pytest.param(spans_disjoint, (LATE, B, EARLY, A), True, id="spans the other way round are disjoint"),
        pytest.param(spans_disjoint, (EARLY, A, MEETING, B), False, id="spans that overlap are not disjoint"),
        pytest.param(spans_disjoint, (EARLY, A, HALF, B), False, id="a span with no end is not disjoint"),
        pytest.param(phases_meet, (EARLY, "a1", MEETING, "b1", "implement"), True, id="implements that intersect meet"),
        pytest.param(phases_meet, (EARLY, "a1", LATE, "b1", "implement"), False, id="implements one after the other do not meet"),
        pytest.param(phases_meet, (EARLY, "a1", HALF, "b1", "implement"), False, id="an implement with no end does not meet"),
        pytest.param(phases_meet, (EARLY, "a1", NOTHING, "b1", "implement"), False, id="a missing subtask does not meet"),
    ],
)
def test_cross_run_properties(function, arguments, holds):
    assert function(*arguments) is holds
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/scenario/test_lanes.py -q`
Expected: collection error, `ImportError: cannot import name 'board_form' from 'tests.scenario.lanes'`.

- [ ] **Step 3: Write the implementation**

In `tests/scenario/lanes.py`, replace the module docstring with:

```python
"""The lane form of a recording whose lanes ran at once, the board form of one whose runs ran at once, and the orders
`am` does fix, kept as named properties.

A lane is one story of a milestone run; the run's own events (`story` null: leases, `run_upsert`) form lane 0. Within
a lane `am` fixes the order; between lanes it does not. `lane_form` rewrites a whole format-2 body, before masking, so
it no longer depends on the order between lanes. `board_form` does the same for the runs of `am run --board`, one per
milestone, that share one store. `order_properties` names every order `am` does fix within one run; `story_before`,
`spans_disjoint` and `phases_meet` name the orders between two runs. All are pure functions of their arguments.
"""
```

Replace the import block

```python
import copy
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime
```

with

```python
import copy
from collections.abc import Callable, Mapping, Sequence
from datetime import UTC, datetime
```

Then insert, right after `phase_interval` (before `_phases_in_order`):

```python
def _rank(order: Sequence[str]) -> Callable[[object], int]:
    positions = {item: index for index, item in enumerate(order)}
    return lambda item: positions.get(item, len(positions))


def _renumbered(events: list[dict], offset: int) -> list[dict]:
    return [{**event, "gseq": offset + index} for index, event in enumerate(events, start=1)]


def _ok_data(entry: object) -> object:
    envelope = entry.get("envelope") if isinstance(entry, dict) else None
    return envelope.get("data") if isinstance(envelope, dict) and envelope.get("ok") is True else None


def board_form(body: dict, run_order: Sequence[str]) -> dict:
    """A copy of `body` that no longer depends on the order between its runs, marked `observed.order == LANE_ORDER`.

    `runs` is put in `run_order` (a run not in it follows in its given order). Each run keeps its events in their own
    order and `seq`; `gseq` is renumbered over the runs in that order: run k's i-th event gets `offset_k + i`,
    `offset_k` the number of events of the runs before it, and its `am events` read (when it answered ok) the same.
    The `am runs` listing (when it answered ok) and `observed.run_dirs` are stably sorted by position in `run_order`,
    others last in their given order; git is formed as `lane_form` forms it. Nothing is dropped.
    """
    formed = copy.deepcopy(body)
    rank = _rank(run_order)
    offset = 0
    runs = sorted(formed.get("runs") or [], key=lambda run: rank(run["run"]))
    for run in runs:
        data = _ok_data(run["reads"]["events"])
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            data["events"] = _renumbered(data["events"], offset)
        run["events"] = _renumbered(run["events"], offset)
        offset += len(run["events"])
    if "runs" in formed:
        formed["runs"] = runs
    listing = _ok_data(formed.get("listing"))
    if isinstance(listing, dict) and isinstance(listing.get("runs"), list):
        listing["runs"] = sorted(listing["runs"], key=lambda row: rank(row.get("id") if isinstance(row, dict) else None))
    observed = formed.setdefault("observed", {})
    if isinstance(observed.get("run_dirs"), list):
        observed["run_dirs"] = sorted(observed["run_dirs"], key=rank)
    for side in ("before", "after"):
        state = (formed.get("git") or {}).get(side)
        if isinstance(state, dict):
            _form_git_state(state)
    observed["order"] = LANE_ORDER
    return formed


def story_before(earlier_status: dict, earlier_story: str, later_status: dict, later_story: str) -> bool:
    """Whether `earlier_story`'s latest phase end is no later than `later_story`'s earliest phase start, each read from
    its own run's raw `am status`; false when either side is missing."""
    _, end = story_span(earlier_status, earlier_story)
    start, _ = story_span(later_status, later_story)
    return end is not None and start is not None and end <= start


def spans_disjoint(first_status: dict, first_story: str, second_status: dict, second_story: str) -> bool:
    """Whether the two stories' spans, each from its own run's raw `am status`, do not overlap in either order; false
    when any bound is missing."""
    first_start, first_end = story_span(first_status, first_story)
    second_start, second_end = story_span(second_status, second_story)
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_end <= second_start or second_end <= first_start


def phases_meet(first_status: dict, first_card: str, second_status: dict, second_card: str, phase: str) -> bool:
    """Whether the two subtasks' `phase` intervals, each from its own run's raw `am status`, intersect; false when any
    bound is missing."""
    first_start, first_end = phase_interval(first_status, first_card, phase)
    second_start, second_end = phase_interval(second_status, second_card, phase)
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_start <= second_end and second_start <= first_end
```

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_lanes.py -q`
Expected: every test passes, the new ones included.

- [ ] **Step 5: Run the gates**

Run: `uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch` reports no violation and no new `enforcement` finding.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/lanes.py tests/scenario/test_lanes.py
git commit -m "test: the board form and the cross-run order properties"
```

---

### Task 2: The `claim-holder` mask (`masking.py`)

**Files:**
- Modify: `tests/scenario/masking.py` (`MASKS` l. 33-50; patterns after l. 64; `mask` l. 177-194)
- Modify: `tests/scenario/README.md` (the masks table and the "why" list under `## Masking`)
- Test: `tests/scenario/test_masking.py` (the `test_each_mask_replaces_its_values` table; `test_the_readme_lists_every_mask`; append a test)

**Interfaces:**
- Consumes: nothing new.
- Produces: `masking.CLAIM_HOLDER: re.Pattern[str]`, `masking.CLAIM_HOLDER_PLACEHOLDER = "(pid <pid> on <host>, heartbeat <age>s ago)"`; `MASKS` gains `claim-holder` right after `heartbeat`. Task 4's check reads the masked form.

- [ ] **Step 1: Record what the existing recordings mask to today**

Run:

```bash
uv run python - <<'EOF'
from pathlib import Path
from tests.scenario.masking import mask
from tests.scenario.recording import RECORDINGS_DIR, load
changed = []
for path in sorted(RECORDINGS_DIR.glob("*.json")):
    value = load(path)
    body = {key: item for key, item in value.items() if key != "am"}
    if mask(body, Path("/nonexistent-scenario-root")) != body:
        changed.append(path.name)
print(f"{len(changed)} recordings change: {changed}")
EOF
```

Expected: `0 recordings change: []` (the masks are idempotent on a masked recording). Note the line: Step 6 runs it again and must print the same line.

- [ ] **Step 2: Write the failing tests**

In `tests/scenario/test_masking.py`, add this row to the table of `test_each_mask_replaces_its_values`, right after the `heartbeat` row:

```python
        pytest.param(
            {"message": "card x is being driven by run y (pid 3178 on desktop, heartbeat 4s ago); wait for it"},
            {"message": "card x is being driven by run y (pid <pid> on <host>, heartbeat <age>s ago); wait for it"},
            id="claim-holder: a claim holder's pid, host and heartbeat age become placeholders",
        ),
```

In `test_the_readme_lists_every_mask`, insert `"claim-holder",` right after `"heartbeat",` in the expected list.

Append to the end of the file:

```python
def test_claim_holder_masks_only_the_holder():
    run_id = "20261130T115805Z-bb1aa3cb"
    message = (
        f"card {UUID_T} is being driven by run {run_id} (pid 41234 on build-01.example.net, heartbeat 3.5s ago);"
        f" wait for it, or `am pause {run_id}`"
    )
    live = "run is still running in pid 41234 on build-01 (heartbeat 3s ago)"

    masked = mask({"message": message, "live": live}, ROOT)

    assert masked == {
        "message": (
            "card <uuid:1> is being driven by run <run:1> (pid <pid> on <host>, heartbeat <age>s ago);"
            " wait for it, or `am pause <run:1>`"
        ),
        "live": live,
    }
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/scenario/test_masking.py -q`
Expected: FAIL in the new table row (the pid, host and age are kept), in `test_claim_holder_masks_only_the_holder`, and in `test_the_readme_lists_every_mask` (the list of `MASKS` has no `claim-holder`).

- [ ] **Step 4: Write the implementation**

In `tests/scenario/masking.py`, insert into `MASKS`, right after the `heartbeat` entry:

```python
    Mask(
        "claim-holder",
        "(pid <pid> on <host>, heartbeat <age>s ago)",
        "the holder's pid, host and heartbeat age a ClaimedError message names, inside any string value",
    ),
```

Insert after `LIMIT_AWAY = ...`:

```python
CLAIM_HOLDER = re.compile(r"\(pid \d+ on [^,()\s]+, heartbeat \d+(?:\.\d+)?s ago\)")
"""The holder `am` names in a `ClaimedError` message (pin `cli.py` l. 935-946)."""

CLAIM_HOLDER_PLACEHOLDER = "(pid <pid> on <host>, heartbeat <age>s ago)"
"""What `CLAIM_HOLDER` is replaced by."""
```

Insert right after `_without_heartbeats`:

```python
def _without_claim_holders(value: object) -> object:
    if isinstance(value, str):
        return CLAIM_HOLDER.sub(CLAIM_HOLDER_PLACEHOLDER, value)
    if isinstance(value, list):
        return [_without_claim_holders(item) for item in value]
    if isinstance(value, dict):
        return {key: _without_claim_holders(item) for key, item in value.items()}
    return value
```

In `mask`, replace the line

```python
    body = _without_heartbeats(body)
```

with

```python
    body = _without_claim_holders(_without_heartbeats(body))
```

- [ ] **Step 5: Add the mask to the README**

In `tests/scenario/README.md`, under `## Masking`, insert this row into the masks table right after the `heartbeat` row:

```markdown
| `claim-holder` | inside any string value, the holder a `ClaimedError` message names, `(pid <digits> on <host>, heartbeat <number>s ago)`: `<host>` has no `,`, `(`, `)` or whitespace, `<number>` an optional fraction | `(pid <pid> on <host>, heartbeat <age>s ago)` |
```

Replace the sentence `Why \`heartbeat\`, \`lane-time\` and the last five exist:` with `Why \`heartbeat\`, \`claim-holder\`, \`lane-time\` and the last five exist:`, and insert this bullet right after the `heartbeat` bullet:

```markdown
- `claim-holder`: when a board is refused because a live run holds one of its cards, `am` names the holder's pid,
  host and heartbeat age inside the message; all three differ on every pass. The run id beside them is masked by
  `run-id`. That the pid is the live holder's is kept as the raw property `holder_is_the_lease` (`board_claim_refused`).
```

- [ ] **Step 6: Run the tests and the regression check**

Run: `uv run pytest tests/scenario/test_masking.py -q`
Expected: every test passes.

Run the script of Step 1 again.
Expected: the same line Step 1 printed (`0 recordings change: []`): no existing recording masks differently.

- [ ] **Step 7: Run the gates**

Run: `uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/masking.py tests/scenario/test_masking.py tests/scenario/README.md
git commit -m "test: the claim-holder mask for the holder a ClaimedError message names"
```

---

### Task 3: `board_run.py` with the chain and refusal cases, recorded

**Files:**
- Create: `tests/scenario/board_run.py`
- Create: `tests/scenario/test_board_run.py`
- Modify: `tests/scenario/recorder.py` (the family import l. 18; `SCENARIOS` and `CHECKS`, l. 177-197)
- Modify: `tests/scenario/test_recorder.py` (the import l. 8-17; `test_every_scenario_is_registered_in_order_with_its_check`, l. 153-164)
- Modify: `tests/scenario/test_recordings.py` (`UNRECORDED` and `test_every_test_left_unrecorded_has_a_reason_and_an_entry`)
- Modify: `tests/scenario/TEST_MAP.md` (append a section)
- Create (by the record command only): `tests/scenario/recordings/board_blocked_pair.json`, `board_two_blockers_refused.json`, `board_stacks_on_blocker.json`, `board_three_chain.json`, `board_relaunch_stacks.json`

**Interfaces:**
- Consumes: from `drive`: `VERIFY`, `Pin`, `answered_ok`, `board_state`, `data_of`, `git_state`, `launches_by_card`, `ok_data`, `printed`, `refused_as`, `run_am`; from `lanes`: `LANE_PROPERTIES`, `story_before` (Task 1); from `milestone_run`: `MilestoneCase`, `board_statuses`, `checked`, `contained`, `main_unmoved`, `recorded_runs`, `run_properties`, `short_of`, `sides`, `worktree_of`, `write_union_attribute`; from `sandbox`: `Sandbox`, `add_card`, `brd`, `git`; from `story_run`: `branch_of`.
- Produces (Task 4 imports every one of these from `tests.scenario.board_run`):
  - `LABELS`, `MILESTONE_SLUGS: dict[str, str]`, `SUBTASK_SLUGS: dict[str, str]`
  - `milestone_title(label) -> str`, `story_title(label) -> str`, `subtask_title(label) -> str`, `story_name(label) -> str` (`"<L>.story"`), `subtask_name(label) -> str` (`"<l>1"`)
  - `prefix_of(cards, label) -> str`, `integrate_of(cards, label) -> str`, `task_branch_of(cards, label) -> str`
  - `add_milestone(sandbox, cards, label, blocked_by=()) -> None`, `build_milestones(sandbox, plan) -> dict[str, str]`, `build_two_blocker_board(sandbox) -> dict[str, str]`
  - `board_args(sandbox, concurrency: int) -> tuple[str, ...]`
  - `entries_of(entry) -> dict[str, dict]`, `payload_run_ids(entry) -> list[str]`, `runs_by_label(entry, cards, labels) -> dict[str, str | None]`, `board_run_order(entries, run_ids=()) -> list[str]`
  - `error_message(entry) -> str`, `run_dir_names(sandbox, run_order=()) -> list[str]`, `listing_rows(value) -> list[dict]`, `status_of(value, run_id) -> dict`, `run_base(value, run_id) -> str | None`, `story_bases(value, run_id, story) -> list`
  - `story_before_runs(statuses, cards, runs, earlier, later) -> bool`
  - `board_ok_failures(entry, where="run") -> list[str]`, `levels_failures(entry, cards, levels) -> list[str]`, `done_failures(entry, cards, labels) -> list[str]`, `branch_failures(value, labels) -> list[str]`, `board_properties_failures(value, extra=()) -> list[str]`
  - `board_body(sandbox, pin, cards, commands, before, run_order, cross=None, observed=None) -> dict`
  - `CASES`, `SCENARIOS`, `CHECKS`

- [ ] **Step 1: Check where the new files belong**

Run: `uv run xarch where tests/scenario/board_run.py && uv run xarch where tests/scenario/test_board_run.py`
Expected: `kind: support, scenario tier` for the first, `kind: test, scenario tier` for the second, both `test code: from tests/scenario/ only`.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_board_run.py`:

```python
"""The `board_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the slugs and the planned branch names."""

import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.board_run import (
    CASES,
    CHECKS,
    LABELS,
    MILESTONE_SLUGS,
    SUBTASK_SLUGS,
    integrate_of,
    milestone_title,
    prefix_of,
    story_name,
    subtask_name,
    subtask_title,
    task_branch_of,
)
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask

ROOT = Path("/tmp/unlit-board-k2p9")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

BOARD_ARGV = ["run", "--board", "--max-concurrent", "1"]


def _cards(labels):
    cards = {}
    for index, label in enumerate(labels):
        for offset, name in enumerate((label, story_name(label), subtask_name(label))):
            number = index * 3 + offset + 1
            cards[name] = f"{number:02x}dddddd-0000-4000-8000-{number:012x}"
    return cards


def _sha(index):
    return f"{index:040x}"


def _run_id(cards, label, second):
    return f"20261130T1200{second:02d}Z-{cards[label][:8]}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _refused(argv, error_type, message):
    return {
        "argv": list(argv),
        "exit_code": 3,
        "envelope": {"ok": False, "error": {"type": error_type, "message": message}},
        "stdout": None,
        "stderr": "",
    }


def _done(cards, label, run_id):
    return {
        "milestone_id": cards[label],
        "status": "done",
        "run_id": run_id,
        "done": True,
        "integrated": {"branch": integrate_of(cards, label)},
    }


def _board_run(cards, entries, levels, exit_code=0):
    data = {
        "ok": all(entry["status"] == "done" for entry in entries),
        "board": True,
        "levels": [{"level": index, "milestones": [cards[label] for label in labels]} for index, labels in enumerate(levels)],
        "milestones": entries,
    }
    return _ok(BOARD_ARGV, data, exit_code)


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _listing_data(value):
    return value["listing"]["envelope"]["data"]


def _run(cards, label, run_id, base="main"):
    story, subtask = cards[story_name(label)], cards[subtask_name(label)]
    status = {
        "run": {"id": run_id, "base_branch": base},
        "stories": [{"card_id": story, "subtasks": [{"card_id": subtask, "base_branch": base}]}],
    }
    events = {
        "events": [
            {"event": "lease_acquired", "run_id": run_id, "story": None, "payload": {}},
            {"event": "run_upsert", "run_id": run_id, "story": None, "payload": {"milestone_id": cards[label]}},
            {"event": "story_upsert", "run_id": run_id, "story": story, "payload": {"card_id": story}},
            {"event": "story_upsert", "run_id": run_id, "story": "integrate", "payload": {"card_id": "integrate"}},
            {"event": "lease_released", "run_id": run_id, "story": None, "payload": {}},
        ]
    }
    return {"run": run_id, "reads": {"status": _ok(["status", run_id], status), "events": _ok(["events", run_id], events)}}


def _status(value, index):
    return value["runs"][index]["reads"]["status"]["envelope"]["data"]


def _listing(cards, runs):
    return _ok(["runs"], {"runs": [{"id": run_id, "milestone_id": cards[label]} for label, run_id in runs]})


def _git(cards, labels, inside=()):
    branches = {"main": _sha(1)}
    for index, label in enumerate(labels):
        branches[task_branch_of(cards, label)] = _sha(10 + index)
        branches[integrate_of(cards, label)] = _sha(20 + index)
    contains = {name: [] if name == "main" else ["main"] for name in branches}
    for inner, outer in inside:
        contains[outer].append(inner)
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}]
    return {
        "before": {"branches": {"main": _sha(1)}},
        "after": {"branches": branches, "contains": contains, "worktrees": worktrees},
        "changes": {"created": sorted(set(branches) - {"main"}), "deleted": [], "moved": {}},
    }


def _board(cards, statuses=None):
    return [
        {"id": card, "title": name, "status": (statuses or {}).get(name, "done"), "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _properties(count, extra=()):
    return [dict.fromkeys(LANE_PROPERTIES, True) for _ in range(count - 1)] + [dict.fromkeys((*LANE_PROPERTIES, *extra), True)]


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    after["contains"] = {
        new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()
    }
    for tree in after["worktrees"]:
        if tree["branch"] == old:
            tree["branch"] = new


def _renamed(value, label):
    """Rename milestone `label`'s subtask branch to one that keeps its short id but not its planned prefix."""
    old = task_branch_of(value["cards"], label)
    _rename_branch(value, old, "other/task-x-" + value["cards"][subtask_name(label)][:8])


def _contains(value, label_or_branch):
    branch = task_branch_of(value["cards"], label_or_branch) if label_or_branch in LABELS else label_or_branch
    return value["git"]["after"]["contains"][branch]


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied tables."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _blocked_pair():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    entries = [_done(cards, "A", runs["A"]), _done(cards, "B", runs["B"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"]])],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B")),
        "observed": {"launches": [{}, {}], "run_dirs": [runs["A"], runs["B"]], "properties": _properties(2, ("blocker_before_dependent",))},
    }


def _two_blockers():
    cards = _cards(("A", "B", "C"))
    message = (
        f"milestone {cards['C']} is blocked by 2 milestones that are not landed ({cards['A']}, {cards['B']});"
        " a milestone stacks on at most one: chain them (A <- B <- C)"
    )
    statuses = dict.fromkeys(cards, "todo")
    return {
        "cards": cards,
        "commands": [_refused(BOARD_ARGV, "MilestoneBlockersError", message)],
        "runs": [],
        "listing": _ok(["runs"], {"runs": []}),
        "board": {"before": _board(cards, statuses), "after": _board(cards, statuses)},
        "git": {
            "after": {
                "branches": {"main": _sha(1)},
                "contains": {"main": []},
                "worktrees": [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}],
            },
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {"run_dirs": []},
    }


def _stacks():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    entries = [_done(cards, "A", runs["A"]), _done(cards, "B", runs["B"])]
    inside = [
        (task_branch_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), integrate_of(cards, "B")),
    ]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"]])],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B"), inside),
        "observed": {
            "launches": [{}, {}],
            "run_dirs": [runs["A"], runs["B"]],
            "properties": _properties(2, ("blocker_before_dependent",)),
            "b_worktree": {"exists": True, "holds_a": True},
        },
    }


def _three_chain():
    cards = _cards(("A", "B", "C"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 5), "C": _run_id(cards, "C", 9)}
    entries = [_done(cards, label, runs[label]) for label in ("A", "B", "C")]
    task = {label: task_branch_of(cards, label) for label in ("A", "B", "C")}
    integrate = {label: integrate_of(cards, label) for label in ("A", "B", "C")}
    inside = [
        (task["A"], task["B"]),
        (integrate["A"], task["B"]),
        (task["A"], task["C"]),
        (task["B"], task["C"]),
        (integrate["A"], task["C"]),
        (integrate["B"], task["C"]),
        (integrate["A"], integrate["B"]),
        (integrate["B"], integrate["C"]),
    ]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["A"], ["B"], ["C"]])],
        "runs": [
            _run(cards, "A", runs["A"]),
            _run(cards, "B", runs["B"], integrate["A"]),
            _run(cards, "C", runs["C"], integrate["B"]),
        ],
        "listing": _listing(cards, [("C", runs["C"]), ("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("A", "B", "C"), inside),
        "observed": {
            "launches": [{}, {}, {}],
            "run_dirs": [runs["A"], runs["B"], runs["C"]],
            "properties": _properties(3, ("a_before_b", "b_before_c")),
        },
    }


def _relaunch():
    cards = _cards(("A", "B"))
    runs = {"A": _run_id(cards, "A", 1), "B": _run_id(cards, "B", 9)}
    inside = [
        (task_branch_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), task_branch_of(cards, "B")),
        (integrate_of(cards, "A"), integrate_of(cards, "B")),
    ]
    git = _git(cards, ("A", "B"), inside)
    branches = git["after"]["branches"]
    between = {
        "a_status": "done",
        "set_done": False,
        "integrate_tip": branches[integrate_of(cards, "A")],
        "a1_tip": branches[task_branch_of(cards, "A")],
        "branches": sorted(["main", task_branch_of(cards, "A"), integrate_of(cards, "A")]),
    }
    return {
        "cards": cards,
        "commands": [
            _board_run(cards, [_done(cards, "A", runs["A"])], [["A"]]),
            _board_run(cards, [_done(cards, "B", runs["B"])], [["B"]]),
        ],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "B", runs["B"], integrate_of(cards, "A"))],
        "listing": _listing(cards, [("B", runs["B"]), ("A", runs["A"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": git,
        "observed": {"launches": [{}, {}], "run_dirs": [runs["A"], runs["B"]], "properties": _properties(2), "between": between},
    }


PASSING = {
    "board_blocked_pair": _blocked_pair,
    "board_two_blockers_refused": _two_blockers,
    "board_stacks_on_blocker": _stacks,
    "board_three_chain": _three_chain,
    "board_relaunch_stacks": _relaunch,
}
"""Each case's hand-built passing value, by name, in `CASES` order."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("board_blocked_pair", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a pair that exits 1 fails"),
        pytest.param("board_blocked_pair", lambda v: _data(v, 0)["levels"].reverse(), "levels:", id="levels out of order fail"),
        pytest.param("board_blocked_pair", lambda v: _data(v, 0)["milestones"].reverse(), "entries:", id="entries out of order fail"),
        pytest.param(
            "board_blocked_pair", lambda v: _data(v, 0)["milestones"][1].update(status="escalated"), "B:", id="B not done fails"
        ),
        pytest.param("board_blocked_pair", lambda v: _renamed(v, "A"), "branch:", id="a1 on a branch not planned fails"),
        pytest.param(
            "board_blocked_pair",
            lambda v: v["observed"]["properties"][1].update(blocker_before_dependent=False),
            "properties[1]",
            id="B's story starting before A's ended fails",
        ),
        pytest.param(
            "board_blocked_pair",
            lambda v: v["observed"]["properties"][1].pop("blocker_before_dependent"),
            "properties[1]",
            id="a missing cross-run property fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(type="ClaimedError"),
            "refusal:",
            id="another refusal fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(message=f"milestone {v['cards']['C']} is blocked"),
            "message:",
            id="a message without chain them fails",
        ),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: _listing_data(v)["runs"].append({"id": "r"}),
            "listing:",
            id="a run left in the listing fails",
        ),
        pytest.param(
            "board_two_blockers_refused", lambda v: v["observed"]["run_dirs"].append("r"), "run dirs:", id="a run folder left fails"
        ),
        pytest.param("board_two_blockers_refused", lambda v: v["runs"].append({"run": "r"}), "runs:", id="a run recorded fails"),
        pytest.param(
            "board_two_blockers_refused",
            lambda v: v["git"]["after"]["branches"].update(other=_sha(2)),
            "git:",
            id="a branch made fails",
        ),
        pytest.param(
            "board_two_blockers_refused", lambda v: v["board"]["after"][0].update(status="done"), "board:", id="a status moved fails"
        ),
        pytest.param("board_stacks_on_blocker", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a stack that exits 1 fails"),
        pytest.param("board_stacks_on_blocker", lambda v: _data(v, 0)["levels"].pop(), "levels:", id="a missing level fails"),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _data(v, 0)["milestones"][0].update(status="escalated"), "A:", id="A not done fails"
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _data(v, 0)["milestones"][1]["integrated"].update(branch=integrate_of(v["cards"], "A")),
            "integrated:",
            id="B integrated into A's branch fails",
        ),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _status(v, 0)["run"].update(base_branch="other"), "base:", id="A not based on main fails"
        ),
        pytest.param(
            "board_stacks_on_blocker", lambda v: _status(v, 1)["run"].update(base_branch="main"), "base:", id="B based on main fails"
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _status(v, 1)["stories"][0]["subtasks"][0].update(base_branch="main"),
            "base:",
            id="b1 based on main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _status(v, 1)["stories"][0].update(subtasks=[]),
            "base:",
            id="B's story with no subtask fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, "B").remove(task_branch_of(v["cards"], "A")),
            "git:",
            id="a1 not in b1 fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, integrate_of(v["cards"], "A")).append(task_branch_of(v["cards"], "B")),
            "git:",
            id="b1 in A's integrate branch fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: _contains(v, "main").append(task_branch_of(v["cards"], "A")),
            "git:",
            id="a1 in main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["observed"]["b_worktree"].update(holds_a=False),
            "b worktree:",
            id="b1's worktree without A's commit fails",
        ),
        pytest.param("board_stacks_on_blocker", lambda v: _renamed(v, "B"), "branch:", id="b1 on a branch not planned fails"),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a moved main fails",
        ),
        pytest.param(
            "board_stacks_on_blocker",
            lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
            "properties[0]",
            id="a lane property false fails",
        ),
        pytest.param("board_three_chain", lambda v: _data(v, 0)["levels"].reverse(), "levels:", id="a chain out of order fails"),
        pytest.param(
            "board_three_chain", lambda v: _data(v, 0)["milestones"][2].update(status="escalated"), "C:", id="C not done fails"
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _status(v, 2)["run"].update(base_branch=integrate_of(v["cards"], "A")),
            "base:",
            id="C flattened onto A's integrate branch fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, integrate_of(v["cards"], "C")).remove(integrate_of(v["cards"], "B")),
            "git:",
            id="B's integrate branch not in C's fails",
        ),
        pytest.param(
            "board_three_chain",
            lambda v: _contains(v, "B").append(task_branch_of(v["cards"], "C")),
            "git:",
            id="c1 in b1 fails",
        ),
        pytest.param("board_three_chain", lambda v: _renamed(v, "C"), "branch:", id="c1 on a branch not planned fails"),
        pytest.param(
            "board_three_chain",
            lambda v: v["observed"]["properties"][2].update(b_before_c=False),
            "properties[2]",
            id="C's story starting before B's ended fails",
        ),
        pytest.param(
            "board_relaunch_stacks", lambda v: v["commands"][0].update(exit_code=1), "first:", id="a first run that exits 1 fails"
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"]["branches"].remove(integrate_of(v["cards"], "A")),
            "between:",
            id="no A integrate branch after the first run fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"].update(a_status="merged"),
            "between:",
            id="A merged after the first run fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _data(v, 1)["milestones"].append(_done(v["cards"], "A", v["runs"][0]["run"])),
            "second:",
            id="A dispatched again fails",
        ),
        pytest.param("board_relaunch_stacks", lambda v: _data(v, 1)["levels"][0].update(level=1), "levels:", id="B not level 0 fails"),
        pytest.param(
            "board_relaunch_stacks", lambda v: _status(v, 1)["run"].update(base_branch="main"), "base:", id="B based on main fails"
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _listing_data(v)["runs"].append(
                {"id": "20261130T120005Z-" + v["cards"]["A"][:8], "milestone_id": v["cards"]["A"]}
            ),
            "listing:",
            id="A run twice fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: _contains(v, "B").remove(integrate_of(v["cards"], "A")),
            "git:",
            id="A's integrate branch not in b1 fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["between"].update(integrate_tip=_sha(99)),
            "tips:",
            id="A's integrate branch rewritten fails",
        ),
        pytest.param(
            "board_relaunch_stacks",
            lambda v: v["observed"]["properties"][0].update(subtasks_in_order=False),
            "properties[0]",
            id="a property false fails",
        ),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_slugs_name_the_branches():
    assert {label: _slug(milestone_title(label)) for label in LABELS} == MILESTONE_SLUGS
    assert {label: _slug(subtask_title(label)) for label in LABELS} == SUBTASK_SLUGS


@pytest.mark.parametrize(
    "cards, short, subtask_short",
    [
        pytest.param(
            {"X": "0adddddd-0000-4000-8000-00000000000a", "x1": "0cdddddd-0000-4000-8000-00000000000c"},
            "0adddddd",
            "0cdddddd",
            id="raw ids give their first 8 hex",
        ),
        pytest.param({"X": "<uuid:4>", "x1": "<uuid:6>"}, "<uuid8:4>", "<uuid8:6>", id="masked ids give their short placeholders"),
    ],
)
def test_the_planned_names(cards, short, subtask_short):
    assert prefix_of(cards, "X") == f"milestone-x-a-board-run-{short}"
    assert integrate_of(cards, "X") == f"milestone-x-a-board-run-{short}-integrate"
    assert task_branch_of(cards, "X") == f"milestone-x-a-board-run-{short}/task-x1-the-only-subtask-of-{subtask_short}"


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/scenario/test_board_run.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.board_run'`.

- [ ] **Step 4: Write `board_run.py`**

Create `tests/scenario/board_run.py`:

```python
"""The `board_*` scenario family: `am run --board` over boards of one-story milestones: two at once, one at a time, in a
chain, one escalated, refused up front, and stacked on a blocker's integrate branch.

Re-expresses `tests/e2e/test_run_board.py` of the pinned `am`. Each milestone holds one story holding one subtask, so a
milestone's run holds one slot at a time. A board's runs share one store: the cases that dispatch two milestones in one
level are recorded in the board form (`lanes.board_form`), the others plainly. `am` gives each milestone its default
prefix, the stem of its card, since no command chooses one per milestone as `am`'s test does.
"""

from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Pin,
    answered_ok,
    board_state,
    data_of,
    git_state,
    launches_by_card,
    ok_data,
    printed,
    refused_as,
    run_am,
)
from tests.scenario.lanes import LANE_PROPERTIES, story_before
from tests.scenario.milestone_run import (
    MilestoneCase,
    board_statuses,
    checked,
    contained,
    main_unmoved,
    recorded_runs,
    run_properties,
    short_of,
    sides,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import branch_of

LABELS = ("A", "B", "C", "X", "Y")
"""The milestone labels the family's boards use."""

MILESTONE_SLUGS = {
    "A": "milestone-a-a-board-run",
    "B": "milestone-b-a-board-run",
    "C": "milestone-c-a-board-run",
    "X": "milestone-x-a-board-run",
    "Y": "milestone-y-a-board-run",
}
"""The slug of each milestone's title, by label, by `am`'s rule (pin `dag.py` l. 58-87): the title lower-cased, every run
of other characters as `-`, cut to 24 characters at a dash. With the milestone's short id it is the prefix `am run
--board` gives the milestone when no `--branch-prefix` is given (`dag.task_stem`, pin `cli.py` l. 1483-1498)."""

SUBTASK_SLUGS = {
    "A": "a1-the-only-subtask-of",
    "B": "b1-the-only-subtask-of",
    "C": "c1-the-only-subtask-of",
    "X": "x1-the-only-subtask-of",
    "Y": "y1-the-only-subtask-of",
}
"""The slug of each milestone's subtask's title, by the milestone's label, by the rule `MILESTONE_SLUGS` cites."""


def milestone_title(label: str) -> str:
    """Milestone `label`'s title, as `am`'s `_milestone` writes it (board l. 101-116)."""
    return f"Milestone {label}: a board run under a fake claude"


def story_title(label: str) -> str:
    """The title of milestone `label`'s only story."""
    return f"Story {label}: the only story of milestone {label}"


def subtask_title(label: str) -> str:
    """The title of milestone `label`'s only subtask."""
    return f"{label.lower()}1: the only subtask of story {label}"


def story_name(label: str) -> str:
    """The name `cards` gives milestone `label`'s story."""
    return f"{label}.story"


def subtask_name(label: str) -> str:
    """The name `cards` gives milestone `label`'s subtask."""
    return f"{label.lower()}1"


def prefix_of(cards: Mapping[str, str], label: str) -> str:
    """The branch prefix `am` gives milestone `label`: its title's slug and its short id, raw or masked."""
    return f"{MILESTONE_SLUGS[label]}-{short_of(cards[label])}"


def integrate_of(cards: Mapping[str, str], label: str) -> str:
    """Milestone `label`'s integrate branch, `<prefix>-integrate`."""
    return f"{prefix_of(cards, label)}-integrate"


def task_branch_of(cards: Mapping[str, str], label: str) -> str:
    """The branch of milestone `label`'s subtask, `<prefix>/task-<subtask slug>-<subtask short id>`."""
    return f"{prefix_of(cards, label)}/task-{SUBTASK_SLUGS[label]}-{short_of(cards[subtask_name(label)])}"


def add_milestone(sandbox: Sandbox, cards: dict[str, str], label: str, blocked_by: Sequence[str] = ()) -> None:
    """Add milestone `label`, blocked by the milestones `blocked_by` names, then its story, then its subtask, to the
    board and to `cards`."""
    cards[label] = add_card(sandbox, milestone_title(label), blocked_by=[cards[name] for name in blocked_by])
    cards[story_name(label)] = add_card(sandbox, story_title(label), parent=cards[label])
    cards[subtask_name(label)] = add_card(sandbox, subtask_title(label), parent=cards[story_name(label)])


def build_milestones(sandbox: Sandbox, plan: Sequence[tuple[str, Sequence[str]]]) -> dict[str, str]:
    """Write the union attribute, add each `(label, blocked_by)` of `plan` in order, and return the cards' ids by name.

    `brd` answers cards in creation order and `am` keeps it, so `plan`'s order is the order of the board's levels and
    of the payload's `milestones`."""
    write_union_attribute(sandbox)
    cards: dict[str, str] = {}
    for label, blocked_by in plan:
        add_milestone(sandbox, cards, label, blocked_by)
    return cards


def build_two_blocker_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute and add A, B, then C blocked by both; return the cards' ids by name.

    `brd` reports `blocked_by` sorted by card id, and ids are random; `am` names C's blockers in that order. So B is
    deleted and added again, before its story, its subtask and C exist, until A's id sorts before B's. The redraws have
    no bound, as in `milestone_resume.build_merged_base_board`: a bound would fail the board whenever A's id sorts near
    the top."""
    write_union_attribute(sandbox)
    cards: dict[str, str] = {}
    add_milestone(sandbox, cards, "A")
    cards["B"] = add_card(sandbox, milestone_title("B"))
    while cards["B"] < cards["A"]:
        brd(sandbox, "delete", cards["B"])
        cards["B"] = add_card(sandbox, milestone_title("B"))
    cards[story_name("B")] = add_card(sandbox, story_title("B"), parent=cards["B"])
    cards[subtask_name("B")] = add_card(sandbox, subtask_title("B"), parent=cards[story_name("B")])
    add_milestone(sandbox, cards, "C", ("A", "B"))
    return cards


def board_args(sandbox: Sandbox, concurrency: int) -> tuple[str, ...]:
    """`am run --board` over the sandbox's board, with `--max-concurrent` always given and no `--branch-prefix`."""
    return (
        "run", "--board", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--verify", VERIFY,
        "--max-concurrent", str(concurrency),
    )


def entries_of(entry: dict) -> dict[str, dict]:
    """Each entry of a board command's `data.milestones`, by its `milestone_id`."""
    return {item.get("milestone_id"): item for item in data_of(entry).get("milestones") or [] if isinstance(item, dict)}


def payload_run_ids(entry: dict) -> list[str]:
    """The `run_id` of each dispatched entry of a board command's `data.milestones`, in payload order."""
    return [
        item["run_id"]
        for item in data_of(entry).get("milestones") or []
        if isinstance(item, dict) and isinstance(item.get("run_id"), str)
    ]


def runs_by_label(entry: dict, cards: Mapping[str, str], labels: Sequence[str]) -> dict[str, str | None]:
    """The `run_id` the board payload gives each milestone of `labels`, by label; None for one it dispatched no run for."""
    entries = entries_of(entry)
    return {label: (entries.get(cards[label]) or {}).get("run_id") for label in labels}


def board_run_order(entries: Sequence[dict], run_ids: Sequence[str] = ()) -> list[str]:
    """The run ids of each board command of `entries` in payload order, then each of `run_ids` not among them; each once."""
    return list(dict.fromkeys([*(run_id for entry in entries for run_id in payload_run_ids(entry)), *run_ids]))


def run_dir_names(sandbox: Sandbox, run_order: Sequence[str] = ()) -> list[str]:
    """The names of the run folders under the sandbox's data folder: those of `run_order` in that order, then the
    others by name."""
    folder = sandbox.data_home / "agent-manager" / "runs"
    names = sorted(path.name for path in folder.iterdir()) if folder.is_dir() else []
    positions = {run_id: index for index, run_id in enumerate(run_order)}
    return sorted(names, key=lambda name: positions.get(name, len(positions)))


def error_message(entry: dict) -> str:
    """The `error.message` of a command entry's envelope; `""` when it has none."""
    return str((((entry["envelope"] or {}).get("error")) or {}).get("message") or "")


def listing_rows(value: dict) -> list[dict]:
    """The rows of the body's final `am runs`."""
    return data_of(value["listing"]).get("runs") or []


def status_of(value: dict, run_id: str | None) -> dict:
    """The `data` of the recorded `am status` of run `run_id`; `{}` when the body holds no such run."""
    return next((data_of(run["reads"]["status"]) for run in value["runs"] if run["run"] == run_id), {})


def run_base(value: dict, run_id: str | None) -> str | None:
    """Run `run_id`'s `base_branch`, from its recorded `am status` (in place of `am`'s private `_load_run`)."""
    return (status_of(value, run_id).get("run") or {}).get("base_branch")


def story_bases(value: dict, run_id: str | None, story: str) -> list:
    """The `base_branch` of each subtask of `story` in run `run_id`'s recorded `am status`, in order."""
    stories = status_of(value, run_id).get("stories") or []
    return [node.get("base_branch") for found in stories if found.get("card_id") == story for node in found.get("subtasks") or []]


def story_before_runs(
    statuses: Mapping[str, dict], cards: Mapping[str, str], runs: Mapping[str, str | None], earlier: str, later: str
) -> bool:
    """`lanes.story_before` of milestone `earlier`'s story in its run against milestone `later`'s in its own, from each
    run's raw `am status` data in `statuses` (by run id); false when either run is missing."""
    return story_before(
        statuses.get(runs[earlier], {}), cards[story_name(earlier)], statuses.get(runs[later], {}), cards[story_name(later)]
    )


def board_ok_failures(entry: dict, where: str = "run") -> list[str]:
    """A failure, named `where`, when a board command did not exit 0 with an ok envelope, `data.ok` and `data.board`."""
    data = data_of(entry)
    if answered_ok(entry) and data.get("ok") is True and data.get("board") is True:
        return []
    return [f"{where}: {printed(entry)}, expected exit 0, data.ok and data.board"]


def levels_failures(entry: dict, cards: Mapping[str, str], levels: Sequence[Sequence[str]]) -> list[str]:
    """A failure when a board command's `data.levels` is not `levels`, each a list of milestone labels, level 0 first."""
    expected = [{"level": index, "milestones": [cards[label] for label in labels]} for index, labels in enumerate(levels)]
    found = data_of(entry).get("levels")
    return [] if found == expected else [f"levels: {found}, expected {expected}"]


def done_failures(entry: dict, cards: Mapping[str, str], labels: Sequence[str]) -> list[str]:
    """One failure per milestone of `labels` whose entry in a board command's payload is not `done`."""
    entries = entries_of(entry)
    return [
        f"{label}: entry {entries.get(cards[label])}, expected done"
        for label in labels
        if (entries.get(cards[label]) or {}).get("status") != "done"
    ]


def branch_failures(value: dict, labels: Sequence[str]) -> list[str]:
    """One failure per milestone of `labels` whose subtask's branch in `git.after` is not the planned one."""
    branches = value["git"]["after"]["branches"]
    failures = []
    for label in labels:
        planned, found = task_branch_of(value["cards"], label), branch_of(branches, value["cards"][subtask_name(label)])
        if found != planned:
            failures.append(f"branch: {subtask_name(label)}'s branch is {found!r}, planned {planned!r}")
    return failures


def board_properties_failures(value: dict, extra: Sequence[str] = ()) -> list[str]:
    """One failure per run whose `observed.properties` set lacks one of `LANE_PROPERTIES` (and, for the last run, one
    of `extra`), or holds one not true."""
    held = value["observed"].get("properties")
    if not isinstance(held, list) or not held or len(held) != len(value["runs"]):
        return [f"properties: {held!r}, expected one set per run"]
    failures = []
    for index, properties in enumerate(held):
        wanted = (*LANE_PROPERTIES, *(extra if index == len(held) - 1 else ()))
        missing = [name for name in wanted if name not in properties]
        false = [name for name, holds in properties.items() if holds is not True]
        if missing or false:
            failures.append(f"properties[{index}]: missing {missing}, not true {false}")
    return failures


def board_body(
    sandbox: Sandbox,
    pin: Pin,
    cards: dict[str, str],
    commands: list[dict],
    before: tuple[list, dict],
    run_order: Sequence[str],
    cross: Callable[[Mapping[str, dict]], dict[str, bool]] | None = None,
    observed: Mapping[str, object] | None = None,
) -> dict:
    """A board case's body: `commands`; each run of `run_order` recorded once, in that order; the final `am runs`; the
    board and git before and after; and `observed`: one `launches_by_card` per run, the run folders, one
    `order_properties` set per run with `cross`'s properties (given each run's raw `am status` data by run id) added to
    the last, then `observed`'s own keys."""
    runs = recorded_runs(sandbox, pin, run_order)
    properties = run_properties(runs, {})
    if properties and cross is not None:
        properties[-1].update(cross({run["run"]: ok_data(run["reads"]["status"]) for run in runs}))
    board, git_section = sides(before, sandbox)
    return {
        "cards": cards,
        "commands": commands,
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run["run"], cards) for run in runs],
            "run_dirs": run_dir_names(sandbox, run_order),
            "properties": properties,
            **(observed or {}),
        },
    }


def b_worktree_fact(sandbox: Sandbox, cards: Mapping[str, str]) -> dict:
    """Whether b1's worktree is left, and if so whether the last commit touching `IMPLEMENTATION.md` on a1's branch is
    in that worktree's `HEAD` log (board l. 430-434): `{"exists": false}` or `{"exists": true, "holds_a": <bool>}`."""
    state = git_state(sandbox)
    tree = worktree_of(state, branch_of(state["branches"], cards["b1"]))
    if tree is None or not Path(tree).is_dir():
        return {"exists": False}
    a_branch = branch_of(state["branches"], cards["a1"])
    a_commit = "" if a_branch is None else git(sandbox.env, sandbox.root, "log", "-1", "--format=%H", a_branch, "--", "IMPLEMENTATION.md")
    held = git(sandbox.env, Path(tree), "log", "--format=%H", "HEAD").split()
    return {"exists": True, "holds_a": bool(a_commit.strip()) and a_commit.strip() in held}


def board_blocked_pair_failures(value: dict) -> list[str]:
    """Every check of `board_blocked_pair` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"]])
    order = [item.get("milestone_id") for item in data_of(run).get("milestones") or []]
    if order != [cards["A"], cards["B"]]:
        failures.append(f"entries: {order}, expected A then B")
    failures += done_failures(run, cards, ("A", "B"))
    failures += branch_failures(value, ("A", "B"))
    failures += board_properties_failures(value, ("blocker_before_dependent",))
    return failures


def board_two_blockers_refused_failures(value: dict) -> list[str]:
    """Every check of `board_two_blockers_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    message = error_message(run)
    failures = []
    if not refused_as(run, "MilestoneBlockersError"):
        failures.append(f"refusal: {printed(run)}, expected exit 3 and MilestoneBlockersError")
    if cards["C"] not in message or "chain them" not in message:
        failures.append(f"message: {message!r}, expected C's id and 'chain them'")
    if listing_rows(value) != []:
        failures.append(f"listing: {listing_rows(value)}, expected no run")
    if value["observed"].get("run_dirs") != []:
        failures.append(f"run dirs: {value['observed'].get('run_dirs')}, expected none")
    if value["runs"] != []:
        failures.append(f"runs: {len(value['runs'])} recorded, expected none, so no stand-in launched")
    if sorted(value["git"]["after"]["branches"]) != ["main"]:
        failures.append(f"git: branches {sorted(value['git']['after']['branches'])}, expected only main")
    before, after = board_statuses(value["board"]["before"], cards), board_statuses(value["board"]["after"], cards)
    if after != before:
        failures.append(f"board: statuses {after}, expected unchanged from {before}")
    return failures


def board_stacks_on_blocker_failures(value: dict) -> list[str]:
    """Every check of `board_stacks_on_blocker` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    entries, runs = entries_of(run), runs_by_label(run, cards, ("A", "B"))
    a_integrate, b_integrate = integrate_of(cards, "A"), integrate_of(cards, "B")
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"]])
    failures += done_failures(run, cards, ("A", "B"))
    integrated = ((entries.get(cards["B"]) or {}).get("integrated") or {}).get("branch")
    if integrated != b_integrate:
        failures.append(f"integrated: B into {integrated!r}, expected {b_integrate!r}")
    bases = (run_base(value, runs["A"]), run_base(value, runs["B"]))
    subtask_bases = story_bases(value, runs["B"], cards[story_name("B")])
    if bases != ("main", a_integrate) or not subtask_bases or any(base != a_integrate for base in subtask_bases):
        failures.append(f"base: runs on {bases}, B's subtasks on {subtask_bases}, expected main, then A's integrate branch")
    failures += contained(
        value,
        [
            ("a1", "b1", True),
            (a_integrate, "b1", True),
            (a_integrate, b_integrate, True),
            ("b1", a_integrate, False),
            ("main", "b1", True),
            ("a1", "main", False),
            (a_integrate, "main", False),
        ],
    )
    fact = value["observed"].get("b_worktree")
    if fact not in ({"exists": False}, {"exists": True, "holds_a": True}):
        failures.append(f"b worktree: {fact}, expected none, or one whose HEAD holds A's commit")
    failures += branch_failures(value, ("A", "B"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("blocker_before_dependent",))
    return failures


def board_three_chain_failures(value: dict) -> list[str]:
    """Every check of `board_three_chain` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    runs = runs_by_label(run, cards, ("A", "B", "C"))
    integrate = {label: integrate_of(cards, label) for label in ("A", "B", "C")}
    failures = board_ok_failures(run)
    failures += levels_failures(run, cards, [["A"], ["B"], ["C"]])
    failures += done_failures(run, cards, ("A", "B", "C"))
    bases = tuple(run_base(value, runs[label]) for label in ("A", "B", "C"))
    if bases != ("main", integrate["A"], integrate["B"]):
        failures.append(f"base: runs on {bases}, expected main, A's integrate branch, B's integrate branch")
    failures += contained(
        value,
        [
            ("a1", "c1", True),
            ("b1", "c1", True),
            (integrate["A"], "c1", True),
            (integrate["B"], "c1", True),
            (integrate["B"], integrate["C"], True),
            (integrate["A"], integrate["B"], True),
            ("main", "c1", True),
            ("c1", "b1", False),
            ("b1", "a1", False),
        ],
    )
    failures += branch_failures(value, ("A", "B", "C"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("a_before_b", "b_before_c"))
    return failures


def board_relaunch_stacks_failures(value: dict) -> list[str]:
    """Every check of `board_relaunch_stacks` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second = value["commands"]
    between = value["observed"]["between"]
    entries = entries_of(second)
    run_b = (entries.get(cards["B"]) or {}).get("run_id")
    a_integrate = integrate_of(cards, "A")
    failures = board_ok_failures(first, "first")
    if a_integrate not in between["branches"] or between["a_status"] == "merged":
        failures.append(f"between: branches {between['branches']}, A {between['a_status']!r}, expected A's integrate branch, A not merged")
    if board_ok_failures(second) or set(entries) != {cards["B"]} or (entries.get(cards["B"]) or {}).get("status") != "done":
        failures.append(f"second: {printed(second)}, expected exit 0, data.ok, B alone and done")
    failures += levels_failures(second, cards, [["B"]])
    if run_base(value, run_b) != a_integrate:
        failures.append(f"base: B's run on {run_base(value, run_b)!r}, expected {a_integrate!r}")
    a_runs = [row.get("id") for row in listing_rows(value) if row.get("milestone_id") == cards["A"]]
    if len(a_runs) != 1:
        failures.append(f"listing: A's runs {a_runs}, expected exactly one")
    failures += contained(value, [("a1", "b1", True), (a_integrate, "b1", True), (a_integrate, integrate_of(cards, "B"), True)])
    branches = value["git"]["after"]["branches"]
    tips = (branches.get(a_integrate), branches.get(task_branch_of(cards, "A")))
    if tips != (between["integrate_tip"], between["a1_tip"]):
        failures.append(f"tips: A's integrate and a1's branch at {tips}, expected {(between['integrate_tip'], between['a1_tip'])}")
    failures += branch_failures(value, ("A", "B"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value)
    return failures


def board_blocked_pair(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A and B blocked by A on two slots; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    runs = runs_by_label(run, cards, ("A", "B"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {"blocker_before_dependent": story_before_runs(statuses, cards, runs, "A", "B")},
    )
    return checked(body, board_blocked_pair_failures)


def board_two_blockers_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, B and C blocked by both on one slot, which `am` refuses before anything is written; return the body."""
    cards = build_two_blocker_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": [],
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"run_dirs": run_dir_names(sandbox)},
    }
    return checked(body, board_two_blockers_refused_failures)


def board_stacks_on_blocker(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A and B blocked by A on one slot; return the body, with b1's worktree read after the run."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    runs = runs_by_label(run, cards, ("A", "B"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {"blocker_before_dependent": story_before_runs(statuses, cards, runs, "A", "B")},
        observed={"b_worktree": b_worktree_fact(sandbox, cards)},
    )
    return checked(body, board_stacks_on_blocker_failures)


def board_three_chain(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, B blocked by A and C blocked by B on two slots; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",)), ("C", ("B",))))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    runs = runs_by_label(run, cards, ("A", "B", "C"))
    body = board_body(
        sandbox, pin, cards, [run], before, board_run_order([run]),
        cross=lambda statuses: {
            "a_before_b": story_before_runs(statuses, cards, runs, "A", "B"),
            "b_before_c": story_before_runs(statuses, cards, runs, "B", "C"),
        },
    )
    return checked(body, board_three_chain_failures)


def board_relaunch_stacks(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A alone, set it `done` when it is not, read what it left, add B blocked by A, and run the board again;
    return the body."""
    cards = build_milestones(sandbox, (("A", ()),))
    before = board_state(sandbox), git_state(sandbox)
    first = run_am(sandbox, pin, *board_args(sandbox, 1))
    a_status = board_statuses(board_state(sandbox), cards)["A"]
    if a_status != "done":
        brd(sandbox, "update", cards["A"], "--status", "done")
    state = git_state(sandbox)
    between = {
        "a_status": a_status,
        "set_done": a_status != "done",
        "integrate_tip": state["branches"].get(integrate_of(cards, "A")),
        "a1_tip": state["branches"].get(task_branch_of(cards, "A")),
        "branches": sorted(state["branches"]),
    }
    add_milestone(sandbox, cards, "B", ("A",))
    second = run_am(sandbox, pin, *board_args(sandbox, 1))
    body = board_body(sandbox, pin, cards, [first, second], before, board_run_order([first, second]), observed={"between": between})
    return checked(body, board_relaunch_stacks_failures)


CASES = (
    MilestoneCase(
        "board_blocked_pair",
        runs="am run --board --max-concurrent 2 over A and B blocked by A",
        leaves="done; levels [A], [B]; entries A then B; A's story ends before B's starts",
        scenario=board_blocked_pair,
        check=board_blocked_pair_failures,
    ),
    MilestoneCase(
        "board_two_blockers_refused",
        runs="am run --board --max-concurrent 1 over A, B and C blocked by both (B redrawn until A's id sorts first)",
        leaves="exit 3 MilestoneBlockersError naming C; no run, run folder or branch; the board unchanged",
        scenario=board_two_blockers_refused,
        check=board_two_blockers_refused_failures,
    ),
    MilestoneCase(
        "board_stacks_on_blocker",
        runs="am run --board --max-concurrent 1 over A and B blocked by A",
        leaves="done; B's run and subtask on A's integrate branch; B's branches hold A's commits; main unmoved",
        scenario=board_stacks_on_blocker,
        check=board_stacks_on_blocker_failures,
    ),
    MilestoneCase(
        "board_three_chain",
        runs="am run --board --max-concurrent 2 over A, B blocked by A, C blocked by B",
        leaves="done; each run on the integrate branch of the one before; containment one way; main unmoved",
        scenario=board_three_chain,
        check=board_three_chain_failures,
    ),
    MilestoneCase(
        "board_relaunch_stacks",
        runs="am run --board over A alone; A set done; B blocked by A added; am run --board again",
        leaves="A's integrate branch kept; B alone dispatched on it; A run once; A's branches unmoved",
        scenario=board_relaunch_stacks,
        check=board_relaunch_stacks_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
```

- [ ] **Step 5: Run the family's tests**

Run: `uv run pytest tests/scenario/test_board_run.py -q`
Expected: every test passes except `test_the_cases_are_registered` (the cases are not in `recorder.SCENARIOS` yet).

- [ ] **Step 6: Register the family**

In `tests/scenario/recorder.py`, replace

```python
from tests.scenario import feed_contract, milestone_resume, milestone_run, parallel_milestone, production_wiring, recording, story_run
```

with

```python
from tests.scenario import (
    board_run,
    feed_contract,
    milestone_resume,
    milestone_run,
    parallel_milestone,
    production_wiring,
    recording,
    story_run,
)
```

and add `**board_run.SCENARIOS,` right after `**parallel_milestone.SCENARIOS,` in `SCENARIOS`, and `**board_run.CHECKS,` right after `**parallel_milestone.CHECKS,` in `CHECKS`.

In `tests/scenario/test_recorder.py`, add `board_run,` as the first name of the `from tests.scenario import (...)` block, and append `board_run.CASES,` after `parallel_milestone.CASES,` in the `families` list of `test_every_scenario_is_registered_in_order_with_its_check`.

- [ ] **Step 7: Re-key `UNRECORDED` by file and test**

`test_no_rendezvous_is_left_armed_for_later_tests` now appears in two files, so a name alone no longer picks one row. In `tests/scenario/test_recordings.py`, replace `UNRECORDED` and its docstring with:

```python
UNRECORDED = {
    ("tests/e2e/test_production_wiring.py", "test_the_run_went_through_the_pygents_walk"): "wiring_pygents_walk",
    (
        "tests/e2e/test_milestone_resume.py",
        "test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing",
    ): "resume_stale_checkpoint",
    ("tests/e2e/test_milestone_resume.py", "test_no_kill_switch_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_parallel_milestone.py", "test_the_lanes_await_drive_subtask_async_on_the_runs_loop"): "parallel_lanes_await_async",
    ("tests/e2e/test_parallel_milestone.py", "test_no_rendezvous_is_left_armed_for_later_tests"): None,
    ("tests/e2e/test_run_board.py", "test_this_module_runs_in_the_default_suite_unmarked"): None,
    ("tests/e2e/test_run_board.py", "test_no_rendezvous_is_left_armed_for_later_tests"): None,
}
"""Each `am` test the map leaves `not recorded`, by `(file, test)`, in map order, with the `NOT_RECORDED.md` entry its row
cites; None for a hygiene test of `am`'s own process, which has no scenario and so no entry."""
```

and replace `test_every_test_left_unrecorded_has_a_reason_and_an_entry` with:

```python
def test_every_test_left_unrecorded_has_a_reason_and_an_entry():
    rows = [(section, row) for section, found in _map_sections().items() for row in found if row["scenario"] == "not recorded"]
    listed = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]

    assert [(section, row["test"]) for section, row in rows] == list(UNRECORDED)
    for section, row in rows:
        cited = [name for name in listed if f"`{name}`" in row["proof"]]
        assert cited == [name for name in [UNRECORDED[(section, row["test"])]] if name is not None], row["test"]
    assert sorted(listed) == sorted(name for name in UNRECORDED.values() if name is not None)
    assert [name for name in listed if name in SCENARIOS] == []
```

- [ ] **Step 8: Add the map section**

Append to `tests/scenario/TEST_MAP.md` (Task 4 inserts the rows of the other five tests into this table, in the file's order):

```markdown

## tests/e2e/test_run_board.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_this_module_runs_in_the_default_suite_unmarked` | not recorded | hygiene of `am`'s pytest markers: no `am` behaviour to record; the board scenarios run in the scenario recordings instead |
| `test_a_blocked_by_pair_runs_in_order` | `board_blocked_pair` | `commands[0]`: exit 0, `data.ok`, `levels` [A] then [B], the entries' `milestone_id`s A then B, both `done`. `observed.properties[1].blocker_before_dependent`, from each run's `am status` (in place of `_load_run`): A's story ends no later than B's starts. The prefixes are `am`'s default per-milestone stems, not the test's chosen ones; a1's and b1's branches in `git.after` are the planned ones |
| `test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front` | `board_two_blockers_refused` | `commands[0]`: exit 3, `MilestoneBlockersError`, the message names C and says `chain them`. `listing` holds no run and `observed.run_dirs` is empty (in place of `_run_ids` and `_run_dirs`); `git.after.branches` is only `main`; every card's status in `board.after` equals `board.before`; `runs` is empty, so no stand-in launched. B is redrawn until A's id sorts first, so C's `blocked_by` and the message are in one order |
| `test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch` | `board_stacks_on_blocker` | `commands[0]`: done, `levels` [A] then [B], B's `integrated.branch` its own integrate branch. Each run's `am status` (in place of `_load_run`): A's run on `main`, B's run and every subtask of B's story on A's integrate branch. `git.after.contains` (in place of `_is_ancestor`): a1's branch and A's integrate branch in b1's, A's integrate in B's, b1's not in A's integrate, `main` in b1's, neither a1's nor A's integrate in `main`. `observed.b_worktree`: no worktree left, or one whose `HEAD` holds A's last `IMPLEMENTATION.md` commit. `main` unmoved; `observed.properties` all true. `_is_ancestor`'s own refusal of an unknown ref is a helper check of `am`'s test, with no `am` behaviour; the prefixes are `am`'s default stems |
| `test_a_three_milestone_chain_stacks_each_link_on_the_one_before` | `board_three_chain` | `commands[0]`: done, `levels` [A], [B], [C], all three `done`. Run bases from `am status`: `main`, A's integrate branch, B's integrate branch. `git.after.contains`: a1's, b1's, A's and B's integrate branches in c1's; B's integrate in C's; A's integrate in B's; `main` in c1's; c1's not in b1's; b1's not in a1's. `main` unmoved; `observed.properties` all true, `a_before_b` and `b_before_c` among them |
| `test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch` | `board_relaunch_stacks` | `commands[0]` (A alone): done. `observed.between`: A's integrate branch made, A's board status after the first run not `merged` (set `done` when it was not, `set_done`), and the tips of A's integrate branch and a1's branch. `commands[1]`: done, `levels` [B] only, B's entry alone and `done`; B's run on A's integrate branch (`am status`); `listing` holds exactly one run of A (in place of `_run_ids`); a1's branch and A's integrate in b1's, A's integrate in B's; both A tips in `git.after` equal `between`'s; `main` unmoved |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; a scenario sets the rendezvous per command in a fresh sandbox. No scenario to record |
```

- [ ] **Step 9: Run the scenario tests**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`
Expected: FAIL in `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped` only (the map names the five cases, which are not recorded yet). Every other test passes, `test_every_test_left_unrecorded_has_a_reason_and_an_entry` included.

- [ ] **Step 10: Record the five cases against the pin**

Run (takes several minutes; each case runs twice):

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 7200 uv run python -m tests.scenario.recorder \
  board_blocked_pair board_two_blockers_refused board_stacks_on_blocker board_three_chain board_relaunch_stacks
```

Expected: exit 0 and one line per case, `recorded <name> -> .../tests/scenario/recordings/<name>.json`.

When a case fails, read its line (`<name>: <reason>`) and act by the kind of reason, never by loosening a check:

- `branch: ... planned ...`: a slug constant is wrong. Re-read the title and `dag.slugify` (pin `src/agent_manager/dag.py` l. 58-87), fix the constant, and fix `test_the_slugs_name_the_branches` only if `_slug` itself was copied wrong.
- `the two passes differ` with the diff showing the two runs' events, the listing, the run folders or times swapped: the case's runs interleave after all. Record it in the board form: wrap its body as `checked(board_form(body, order), <check>)` (import `board_form` from `tests.scenario.lanes`, `order` the same `board_run_order(...)` passed to `board_body`), add `failures = lane_order_failures(value)` (import from `tests.scenario.milestone_run`) as the first line of its check with a `pytest.param(<name>, lambda v: v["observed"].pop("order"), "order:", ...)` row and `"order": "lanes"` in its hand-built value's `observed`, and say so in the commit message.
- `the two passes differ` with a new varying value no mask covers: add a narrow named mask the way Task 2 added `claim-holder`, and say so in the commit message.
- Any other check failure: `am` does not do what the spec expected. Do not change the check: turn the case's map row into `not recorded`, add an entry under its scenario name in `NOT_RECORDED.md` in the existing shape, add its `(file, test)` to `UNRECORDED` with that name, remove the case from `CASES` and its hand-built value and rows from `test_board_run.py`, and say why in the commit message.

Check the pin is untouched: `git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing and `git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD` prints `74cc2a0`.

- [ ] **Step 11: Run the scenario tests on the committed recordings**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`
Expected: all pass; `test_recordings.py` now checks the five new recordings (well formed, canonical, no raw varying value, registered, passing their checks, named in the map).

- [ ] **Step 12: Run the gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 13: Commit**

```bash
git add tests/scenario/board_run.py tests/scenario/test_board_run.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/recordings/board_*.json
git commit -m "test: the board family, a blocked pair, a two-blocker refusal, a stack, a three-chain and a relaunch, recorded

recorded: board_blocked_pair, board_two_blockers_refused, board_stacks_on_blocker, board_three_chain,
board_relaunch_stacks against am 74cc2a0, two identical passes each. UNRECORDED is keyed by file and test."
```

---

### Task 4: The concurrent cases in the board form and the claim refusal, recorded

**Files:**
- Modify: `tests/scenario/board_run.py` (imports; new constants and readers after `story_before_runs`; four checks, four scenarios; `CASES`)
- Modify: `tests/scenario/test_board_run.py` (imports; four hand-built values; `PASSING`; rows appended to the failure table; one new test)
- Modify: `tests/scenario/test_recordings.py` (`AM_TESTS`, `LANE_RECORDINGS`)
- Modify: `tests/scenario/TEST_MAP.md` (the `tests/e2e/test_run_board.py` section, replaced whole)
- Create (by the record command only): `tests/scenario/recordings/board_two_independent.json`, `board_escalated_blocks_dependent.json`, `board_one_slot.json`, `board_claim_refused.json`

**Interfaces:**
- Consumes: everything Task 3 produced in `board_run.py`; `lanes.board_form`, `lanes.phases_meet`, `lanes.spans_disjoint` (Task 1); `masking`'s `claim-holder` placeholder (Task 2); from `drive`: `Holds`, `finish_am`, `start_am`, `stop_group`, `wait_until`; from `milestone_run`: `lane_order_failures`, `listed_run`, `mark_review_fail`; from `parallel_milestone`: `arrived(sandbox) -> int`, `rendezvous_switches(sandbox, count) -> dict[str, str]`.
- Produces: `HOLD_PREFIX = "hold"`, `CLAIM_HOLDER_FORM`, `CLAIM_PID`, `journal_lines(value, run_id) -> list[dict]`, `real_stories(lines) -> set[str]`, `journal_problem(lines, run_id, milestone, story) -> str | None`, `holder_is_the_lease(refused, rows, run_id) -> bool`, `claim_view(sandbox, pin, cards) -> tuple[dict, list[dict]]`; the four cases in `CASES`, `SCENARIOS`, `CHECKS`.

- [ ] **Step 1: Write the failing tests**

In `tests/scenario/test_board_run.py`, add `HOLD_PREFIX` and `holder_is_the_lease` to the names imported from `tests.scenario.board_run` (keep the list sorted: `CASES, CHECKS, HOLD_PREFIX, LABELS, MILESTONE_SLUGS, SUBTASK_SLUGS, holder_is_the_lease, integrate_of, ...`).

Add these helpers after `_listing_data`:

```python
def _events(value, index):
    return value["runs"][index]["reads"]["events"]["envelope"]["data"]["events"]


def _set_board(value, name, status):
    next(card for card in value["board"]["after"] if card["id"] == value["cards"][name]).update(status=status)
```

Add these hand-built values right before `PASSING`:

```python
def _two_independent():
    cards = _cards(("X", "Y"))
    runs = {"X": _run_id(cards, "X", 1), "Y": _run_id(cards, "Y", 1)}
    entries = [_done(cards, "X", runs["X"]), _done(cards, "Y", runs["Y"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["X", "Y"]])],
        "runs": [_run(cards, "X", runs["X"]), _run(cards, "Y", runs["Y"])],
        "listing": _listing(cards, [("X", runs["X"]), ("Y", runs["Y"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("X", "Y")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["X"], runs["Y"]],
            "rendezvous": 2,
            "properties": _properties(2, ("implements_meet",)),
        },
    }


def _escalated():
    cards = _cards(("A", "C", "B"))
    runs = {"A": _run_id(cards, "A", 1), "C": _run_id(cards, "C", 1)}
    escalated = {
        "milestone_id": cards["A"],
        "status": "escalated",
        "run_id": runs["A"],
        "escalated": True,
        "story": cards["A.story"],
        "subtask": cards["a1"],
        "failed_phase": "review",
    }
    blocked = {"milestone_id": cards["B"], "status": "blocked", "blocked_by": [cards["A"]]}
    after = {"A": "in_progress", "A.story": "in_progress", "a1": "in_progress", "B": "todo", "B.story": "todo", "b1": "todo"}
    return {
        "cards": cards,
        "commands": [_board_run(cards, [escalated, _done(cards, "C", runs["C"]), blocked], [["A", "C"], ["B"]], exit_code=1)],
        "runs": [_run(cards, "A", runs["A"]), _run(cards, "C", runs["C"])],
        "listing": _listing(cards, [("A", runs["A"]), ("C", runs["C"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards, after)},
        "git": _git(cards, ("A", "C")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["A"], runs["C"]],
            "b1_before": "todo",
            "properties": _properties(2),
        },
    }


def _one_slot():
    cards = _cards(("X", "Y"))
    runs = {"X": _run_id(cards, "X", 1), "Y": _run_id(cards, "Y", 9)}
    entries = [_done(cards, "X", runs["X"]), _done(cards, "Y", runs["Y"])]
    return {
        "cards": cards,
        "commands": [_board_run(cards, entries, [["X", "Y"]])],
        "runs": [_run(cards, "X", runs["X"]), _run(cards, "Y", runs["Y"])],
        "listing": _listing(cards, [("X", runs["X"]), ("Y", runs["Y"])]),
        "board": {"before": _board(cards, dict.fromkeys(cards, "todo")), "after": _board(cards)},
        "git": _git(cards, ("X", "Y")),
        "observed": {
            "order": "lanes",
            "launches": [{}, {}],
            "run_dirs": [runs["X"], runs["Y"]],
            "properties": _properties(2, ("spans_disjoint",)),
        },
    }


CARD_RUN_MESSAGE = (
    "card {card} is being driven by run {run} (pid 4242 on build-01.example.net, heartbeat 2s ago); wait for it, or `am pause {run}`"
)
"""A `ClaimedError` message as `am` words it (pin `cli.py` l. 935-946)."""


def _claim():
    cards = _cards(("A", "B"))
    card_run = f"20261130T120001Z-{cards['b1'][:8]}"
    view = {
        "runs": [card_run],
        "run_dirs": [card_run],
        "branches": sorted(["main", f"{HOLD_PREFIX}/task-b1-the-only-subtask-of-{cards['b1'][:8]}"]),
        "board": dict.fromkeys(cards, "todo"),
    }
    return {
        "cards": cards,
        "commands": [
            _refused(BOARD_ARGV, "ClaimedError", CARD_RUN_MESSAGE.format(card=cards["b1"], run=card_run)),
            _ok(["run", "--card", cards["b1"]], {"run_id": card_run, "status": "done"}),
        ],
        "runs": [{"run": card_run}],
        "observed": {
            "launches": [{}],
            "run_dirs": [card_run],
            "properties": _properties(1),
            "between": {"before": view, "after": {**view, "runs": list(view["runs"])}},
            "holder_is_the_lease": True,
        },
    }
```

Replace `PASSING` with (the order of `CASES`):

```python
PASSING = {
    "board_two_independent": _two_independent,
    "board_blocked_pair": _blocked_pair,
    "board_escalated_blocks_dependent": _escalated,
    "board_one_slot": _one_slot,
    "board_claim_refused": _claim,
    "board_two_blockers_refused": _two_blockers,
    "board_stacks_on_blocker": _stacks,
    "board_three_chain": _three_chain,
    "board_relaunch_stacks": _relaunch,
}
"""Each case's hand-built passing value, by name, in `CASES` order."""
```

Append these rows to the table of `test_each_case_check_names_each_failure` (after the last `board_relaunch_stacks` row):

```python
        pytest.param("board_two_independent", lambda v: v["observed"].pop("order"), "order:", id="a body not in the board form fails"),
        pytest.param("board_two_independent", lambda v: v["commands"][0].update(exit_code=1), "run:", id="a board that exits 1 fails"),
        pytest.param("board_two_independent", lambda v: _data(v, 0).update(board=False), "run:", id="a payload not a board's fails"),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0).update(
                levels=[{"level": 0, "milestones": [v["cards"]["X"]]}, {"level": 1, "milestones": [v["cards"]["Y"]]}]
            ),
            "levels:",
            id="X and Y on two levels fail",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"].append({"milestone_id": "z", "status": "done"}),
            "entries:",
            id="an entry more fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"][0]["integrated"].update(branch=integrate_of(v["cards"], "Y")),
            "X:",
            id="X integrated into Y's branch fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _data(v, 0)["milestones"][1].update(run_id=v["runs"][0]["run"]),
            "run ids:",
            id="one run for both milestones fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _listing_data(v)["runs"][0].update(milestone_id=v["cards"]["Y"]),
            "listing:",
            id="a run listed under the other milestone fails",
        ),
        pytest.param("board_two_independent", lambda v: _events(v, 0).pop(1), "journal X:", id="a journal not headed by run_upsert fails"),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2].update(run_id=v["runs"][1]["run"]),
            "journal X:",
            id="a journal line of the other run fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0).append({"event": "run_upsert", "run_id": v["runs"][0]["run"], "story": None,
                                            "payload": {"milestone_id": v["cards"]["Y"]}}),
            "journal X:",
            id="a run_upsert naming the other milestone fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2]["payload"].update(milestone_id=v["cards"]["X"]),
            "journal X:",
            id="a story_upsert naming a milestone fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 0)[2].update(story="integrate"),
            "journal X:",
            id="a journal without its own story fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: _events(v, 1).append({"event": "phase_upsert", "run_id": v["runs"][1]["run"], "story": v["cards"]["X.story"],
                                            "payload": {}}),
            "stories:",
            id="a story in both journals fails",
        ),
        pytest.param("board_two_independent", lambda v: _set_board(v, "x1", "todo"), "board:", id="x1 not done fails"),
        pytest.param(
            "board_two_independent", lambda v: v["observed"].update(rendezvous=1), "rendezvous:", id="implements that never met fail"
        ),
        pytest.param("board_two_independent", lambda v: _renamed(v, "Y"), "branch:", id="y1 on a branch not planned fails"),
        pytest.param(
            "board_two_independent",
            lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]),
            "git: main moved",
            id="a moved main fails",
        ),
        pytest.param(
            "board_two_independent",
            lambda v: v["observed"]["properties"][1].update(implements_meet=False),
            "properties[1]",
            id="implement intervals that never meet fail",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"].pop("order"),
            "order:",
            id="an escalation not in the board form fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: v["commands"][0].update(exit_code=0), "run:", id="an escalation exiting 0 fails"
        ),
        pytest.param("board_escalated_blocks_dependent", lambda v: _data(v, 0).update(ok=True), "run:", id="data.ok true fails"),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["levels"][0]["milestones"].reverse(),
            "levels:",
            id="C before A fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["milestones"][0].update(failed_phase="plan"),
            "A:",
            id="A escalated in another phase fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _data(v, 0)["milestones"][1].update(status="escalated"),
            "C:",
            id="the sibling escalated fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _data(v, 0)["milestones"][2].update(run_id="r"), "B:", id="B dispatched fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: _listing_data(v)["runs"].append({"id": _run_id(v["cards"], "B", 5), "milestone_id": v["cards"]["B"]}),
            "listing:",
            id="a run of B listed fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"]["run_dirs"].append(_run_id(v["cards"], "B", 5)),
            "run dirs:",
            id="a run folder of B fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["git"]["after"]["branches"].update({task_branch_of(v["cards"], "B"): _sha(30)}),
            "git:",
            id="a branch of b1 fails",
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _set_board(v, "b1", "in_progress"), "b1:", id="b1's status moved fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent", lambda v: _renamed(v, "A"), "branch:", id="a1 on a branch the marker did not name fails"
        ),
        pytest.param(
            "board_escalated_blocks_dependent",
            lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
            "properties[0]",
            id="an escalated run's property false fails",
        ),
        pytest.param("board_one_slot", lambda v: v["observed"].pop("order"), "order:", id="one slot not in the board form fails"),
        pytest.param("board_one_slot", lambda v: v["commands"][0].update(exit_code=1), "run:", id="one slot exiting 1 fails"),
        pytest.param("board_one_slot", lambda v: _data(v, 0)["milestones"][1].update(status="escalated"), "Y:", id="Y not done fails"),
        pytest.param("board_one_slot", lambda v: _renamed(v, "Y"), "branch:", id="y1 on a branch not planned fails on one slot"),
        pytest.param(
            "board_one_slot",
            lambda v: v["observed"]["properties"][1].update(spans_disjoint=False),
            "properties[1]",
            id="spans that overlap under one slot fail",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(type="MilestoneBlockersError"),
            "refusal:",
            id="another refusal of a claimed board fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(
                message=CARD_RUN_MESSAGE.format(card=v["cards"]["b1"], run="20261130T120009Z-0fffffff")
            ),
            "message:",
            id="a message naming another run fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["commands"][0]["envelope"]["error"].update(
                message=f"card {v['cards']['b1']} is being driven by run {v['runs'][0]['run']}; wait for it"
            ),
            "holder form:",
            id="a message without the holder fails",
        ),
        pytest.param(
            "board_claim_refused", lambda v: v["observed"].update(holder_is_the_lease=False), "holder:", id="a holder not the lease fails"
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["observed"]["between"]["after"]["runs"].append("r"),
            "between:",
            id="a run left by the refused board fails",
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: [v["observed"]["between"][side]["runs"].append("r") for side in ("before", "after")],
            "before:",
            id="another run before the board fails",
        ),
        pytest.param(
            "board_claim_refused", lambda v: _data(v, 1).update(status="escalated"), "card run:", id="a card run not done fails"
        ),
        pytest.param(
            "board_claim_refused",
            lambda v: v["observed"]["properties"][0].update(events_strictly_increasing=False),
            "properties[0]",
            id="the card run's property false fails",
        ),
```

Append this test after `test_each_case_check_names_each_failure`:

```python
HOLDER_RUN = "20261130T120001Z-0bdddddd"
HOLDER_MESSAGE = f"card c is being driven by run {HOLDER_RUN} (pid 4242 on build-01.example.net, heartbeat 2s ago); wait for it"


@pytest.mark.parametrize(
    "message, rows, holds",
    [
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": {"pid": 4242}}], True, id="the pid of the run's lease is the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": {"pid": 1}}], False, id="another pid is not the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": HOLDER_RUN, "lease": None}], False, id="a run with no lease is not the holder"),
        pytest.param(HOLDER_MESSAGE, [{"id": "other", "lease": {"pid": 4242}}], False, id="another run's lease is not the holder"),
        pytest.param("card c is claimed", [{"id": HOLDER_RUN, "lease": {"pid": 4242}}], False, id="a message without a holder names none"),
    ],
)
def test_holder_is_the_lease(message, rows, holds):
    assert holder_is_the_lease(_refused(BOARD_ARGV, "ClaimedError", message), rows, HOLDER_RUN) is holds
```

- [ ] **Step 2: Run the tests to verify they fail**

Run: `uv run pytest tests/scenario/test_board_run.py -q`
Expected: collection error, `ImportError: cannot import name 'HOLD_PREFIX' from 'tests.scenario.board_run'`.

- [ ] **Step 3: Extend `board_run.py`**

Replace the import block of `tests/scenario/board_run.py` with:

```python
import re
from collections.abc import Callable, Mapping, Sequence
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    launches_by_card,
    ok_data,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import LANE_PROPERTIES, board_form, phases_meet, spans_disjoint, story_before
from tests.scenario.milestone_run import (
    MilestoneCase,
    board_statuses,
    checked,
    contained,
    lane_order_failures,
    listed_run,
    main_unmoved,
    mark_review_fail,
    recorded_runs,
    run_properties,
    short_of,
    sides,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.parallel_milestone import arrived, rendezvous_switches
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import branch_of
```

Insert after `SUBTASK_SLUGS` and its docstring:

```python
HOLD_PREFIX = "hold"
"""The branch prefix of the card run whose live claim on b1 refuses the board in `board_claim_refused`."""

JOURNAL_SKIPPED = frozenset({"lease_acquired", "lease_released"})
"""The kinds `am events` holds and `am`'s journal lines (`eventlines.run_lines`) do not, with every `control_*` kind."""

CONTROL_PREFIX = "control_"
"""The start of every control kind of `am events`."""

SYNTHETIC_STORIES = frozenset({"integrate", "bases"})
"""The fixed story ids any milestone's journal may record (pin `integration.py` l. 41, `bases.py` l. 46)."""

CLAIM_HOLDER_FORM = re.compile(r"\(pid (?:\d+|<pid>) on [^,()\s]+, heartbeat (?:\d+(?:\.\d+)?|<age>)s ago\)")
"""The holder a `ClaimedError` message names, raw or masked by `claim-holder`."""

CLAIM_PID = re.compile(r"\(pid (\d+) on [^,()\s]+, heartbeat ")
"""The raw pid a `ClaimedError` message names."""
```

Insert after `story_before_runs`:

```python
def journal_lines(value: dict, run_id: str | None) -> list[dict]:
    """Run `run_id`'s recorded `am events` lines without the lease and control kinds: `am`'s journal lines."""
    run = next((found for found in value["runs"] if found["run"] == run_id), None)
    events = [] if run is None else data_of(run["reads"]["events"]).get("events") or []
    return [
        line
        for line in events
        if line.get("event") not in JOURNAL_SKIPPED and not str(line.get("event")).startswith(CONTROL_PREFIX)
    ]


def real_stories(lines: list[dict]) -> set[str]:
    """The stories journal `lines` name, without the synthetic `integrate` and `bases`."""
    return {line["story"] for line in lines if line.get("story") is not None} - SYNTHETIC_STORIES


def journal_problem(lines: list[dict], run_id: str, milestone: str, story: str) -> str | None:
    """What is wrong with one milestone run's journal `lines` (board l. 241-260), or None: none at all, a first line
    that is not a `run_upsert` naming `milestone`, a line of another run, a `run_upsert` naming another milestone, a
    `story_upsert` naming a milestone, or no line of its own `story`."""
    if not lines:
        return "no lines"
    head = lines[0]
    if head.get("event") != "run_upsert" or (head.get("payload") or {}).get("milestone_id") != milestone:
        return f"first line {head.get('event')} {head.get('payload')}, expected a run_upsert naming its milestone"
    if {line.get("run_id") for line in lines} != {run_id}:
        return f"lines of runs {sorted(map(str, {line.get('run_id') for line in lines}))}, expected only {run_id}"
    if any(line.get("event") == "run_upsert" and (line.get("payload") or {}).get("milestone_id") != milestone for line in lines):
        return "a run_upsert naming another milestone"
    if any(line.get("event") == "story_upsert" and "milestone_id" in (line.get("payload") or {}) for line in lines):
        return "a story_upsert naming a milestone"
    if story not in real_stories(lines):
        return f"stories {sorted(real_stories(lines))}, expected its own story among them"
    return None


def holder_is_the_lease(refused: dict, rows: list[dict], run_id: str) -> bool:
    """Whether the raw pid a `ClaimedError` message names is the `pid` of run `run_id`'s lease in the raw `am runs`
    `rows`; false when the message names no holder or the run has no lease."""
    found = CLAIM_PID.search(error_message(refused))
    lease = next((row.get("lease") for row in rows if row.get("id") == run_id), None)
    return found is not None and isinstance(lease, dict) and lease.get("pid") == int(found.group(1))


def claim_view(sandbox: Sandbox, pin: Pin, cards: Mapping[str, str]) -> tuple[dict, list[dict]]:
    """What a refused board must leave as it found it: the run ids `am runs` lists, the run folders, the sorted branch
    names and each card's board status; and the raw `am runs` rows. A probe: the rows are never recorded, since the
    live holder's heartbeat moves between two reads."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    view = {
        "runs": [row.get("id") for row in rows],
        "run_dirs": run_dir_names(sandbox),
        "branches": sorted(git_state(sandbox)["branches"]),
        "board": board_statuses(board_state(sandbox), cards),
    }
    return view, rows
```

Insert these checks after `board_relaunch_stacks_failures`:

```python
def board_two_independent_failures(value: dict) -> list[str]:
    """Every check of `board_two_independent` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    entries, runs = entries_of(run), runs_by_label(run, cards, ("X", "Y"))
    failures = lane_order_failures(value)
    failures += board_ok_failures(run)
    failures += levels_failures(run, cards, [["X", "Y"]])
    if set(entries) != {cards["X"], cards["Y"]}:
        failures.append(f"entries: {sorted(map(str, entries))}, expected X and Y")
    for label in ("X", "Y"):
        entry = entries.get(cards[label]) or {}
        shown = (entry.get("status"), entry.get("done"), (entry.get("integrated") or {}).get("branch"))
        if shown != ("done", True, integrate_of(cards, label)):
            failures.append(f"{label}: entry {entry}, expected done into {integrate_of(cards, label)!r}")
    if None in runs.values() or runs["X"] == runs["Y"]:
        failures.append(f"run ids: {runs}, expected two different runs")
    else:
        milestones = {row.get("id"): row.get("milestone_id") for row in listing_rows(value)}
        stories = {}
        for label in ("X", "Y"):
            if milestones.get(runs[label]) != cards[label]:
                failures.append(f"listing: run {runs[label]} is of milestone {milestones.get(runs[label])!r}, expected {label}'s")
            lines = journal_lines(value, runs[label])
            problem = journal_problem(lines, runs[label], cards[label], cards[story_name(label)])
            if problem:
                failures.append(f"journal {label}: {problem}")
            stories[label] = real_stories(lines)
        if stories["X"] & stories["Y"]:
            failures.append(f"stories: {sorted(stories['X'] & stories['Y'])} in both runs, expected none")
    statuses = board_statuses(value["board"]["after"], cards)
    if (statuses["x1"], statuses["y1"]) != ("done", "done"):
        failures.append(f"board: x1 {statuses['x1']!r}, y1 {statuses['y1']!r}, expected both done")
    if value["observed"].get("rendezvous") != 2:
        failures.append(f"rendezvous: {value['observed'].get('rendezvous')} markers, expected 2")
    failures += branch_failures(value, ("X", "Y"))
    failures += main_unmoved(value)
    failures += board_properties_failures(value, ("implements_meet",))
    return failures


def board_escalated_blocks_dependent_failures(value: dict) -> list[str]:
    """Every check of `board_escalated_blocks_dependent` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    data, entries, runs = data_of(run), entries_of(run), runs_by_label(run, cards, ("A", "C"))
    failures = lane_order_failures(value)
    if run["exit_code"] != 1 or (run["envelope"] or {}).get("ok") is not True or data.get("ok") is not False:
        failures.append(f"run: {printed(run)}, expected exit 1 with data.ok false")
    failures += levels_failures(run, cards, [["A", "C"], ["B"]])
    a = entries.get(cards["A"]) or {}
    shown = (a.get("status"), a.get("escalated"), a.get("story"), a.get("subtask"), a.get("failed_phase"))
    if shown != ("escalated", True, cards[story_name("A")], cards["a1"], "review"):
        failures.append(f"A: entry {a}, expected escalated at a1's review in A's story")
    failures += done_failures(run, cards, ("C",))
    expected_b = {"milestone_id": cards["B"], "status": "blocked", "blocked_by": [cards["A"]]}
    if entries.get(cards["B"]) != expected_b:
        failures.append(f"B: entry {entries.get(cards['B'])}, expected {expected_b}")
    listed = [(row.get("id"), row.get("milestone_id")) for row in listing_rows(value)]
    if len(listed) != 2 or {run_id for run_id, _ in listed} != {runs["A"], runs["C"]} or any(m == cards["B"] for _, m in listed):
        failures.append(f"listing: {listed}, expected exactly A's and C's runs, none of B")
    if value["observed"].get("run_dirs") != [runs["A"], runs["C"]]:
        failures.append(f"run dirs: {value['observed'].get('run_dirs')}, expected exactly A's and C's runs")
    after, b_branch = value["git"]["after"], task_branch_of(cards, "B")
    if b_branch in after["branches"] or worktree_of(after, b_branch) is not None:
        failures.append(f"git: {b_branch} or its worktree exists, expected B never dispatched")
    b1_after = board_statuses(value["board"]["after"], cards)["b1"]
    if b1_after != value["observed"].get("b1_before"):
        failures.append(f"b1: status {b1_after!r}, expected unchanged {value['observed'].get('b1_before')!r}")
    failures += branch_failures(value, ("A", "C"))
    failures += board_properties_failures(value)
    return failures


def board_one_slot_failures(value: dict) -> list[str]:
    """Every check of `board_one_slot` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    failures = lane_order_failures(value)
    failures += board_ok_failures(run)
    failures += done_failures(run, cards, ("X", "Y"))
    failures += branch_failures(value, ("X", "Y"))
    failures += board_properties_failures(value, ("spans_disjoint",))
    return failures


def board_claim_refused_failures(value: dict) -> list[str]:
    """Every check of `board_claim_refused` the recording fails; empty when it passed."""
    cards = value["cards"]
    refused, finished = value["commands"]
    card_run = data_of(finished).get("run_id")
    message = error_message(refused)
    between = value["observed"]["between"]
    failures = []
    if not refused_as(refused, "ClaimedError"):
        failures.append(f"refusal: {printed(refused)}, expected exit 3 and ClaimedError")
    if not message.startswith(f"card {cards['b1']} is being driven by run {card_run}"):
        failures.append(f"message: {message!r}, expected b1 driven by the card run {card_run}")
    if CLAIM_HOLDER_FORM.search(message) is None:
        failures.append(f"holder form: {message!r}, expected (pid ... on ..., heartbeat ...s ago)")
    if value["observed"].get("holder_is_the_lease") is not True:
        failures.append("holder: the pid the message names is not the card run's lease pid")
    if between["after"] != between["before"]:
        failures.append(f"between: {between['after']} after the refused board, expected {between['before']}")
    if between["before"]["runs"] != [card_run]:
        failures.append(f"before: runs {between['before']['runs']}, expected only the card run")
    if not answered_ok(finished) or data_of(finished).get("status") != "done":
        failures.append(f"card run: {printed(finished)}, expected exit 0, done")
    failures += board_properties_failures(value)
    return failures
```

Insert these scenarios after `board_relaunch_stacks`:

```python
def board_two_independent(sandbox: Sandbox, pin: Pin) -> dict:
    """Run X and Y on two slots with an implement rendezvous of 2; return the body in the board form."""
    cards = build_milestones(sandbox, (("X", ()), ("Y", ())))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2), switches=rendezvous_switches(sandbox, 2))
    runs, order = runs_by_label(run, cards, ("X", "Y")), board_run_order([run])
    body = board_body(
        sandbox, pin, cards, [run], before, order,
        cross=lambda statuses: {
            "implements_meet": phases_meet(statuses.get(runs["X"], {}), cards["x1"], statuses.get(runs["Y"], {}), cards["y1"], "implement")
        },
        observed={"rendezvous": arrived(sandbox)},
    )
    return checked(board_form(body, order), board_two_independent_failures)


def board_escalated_blocks_dependent(sandbox: Sandbox, pin: Pin) -> dict:
    """Run A, C and B blocked by A on two slots with A's review failing; return the body in the board form."""
    cards = build_milestones(sandbox, (("A", ()), ("C", ()), ("B", ("A",))))
    marker = mark_review_fail(sandbox, task_branch_of(cards, "A"))
    b1_before = board_statuses(board_state(sandbox), cards)["b1"]
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 2))
    marker.unlink()
    order = board_run_order([run])
    body = board_body(sandbox, pin, cards, [run], before, order, observed={"b1_before": b1_before})
    return checked(board_form(body, order), board_escalated_blocks_dependent_failures)


def board_one_slot(sandbox: Sandbox, pin: Pin) -> dict:
    """Run X and Y on one shared slot; return the body in the board form."""
    cards = build_milestones(sandbox, (("X", ()), ("Y", ())))
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *board_args(sandbox, 1))
    runs, order = runs_by_label(run, cards, ("X", "Y")), board_run_order([run])
    body = board_body(
        sandbox, pin, cards, [run], before, order,
        cross=lambda statuses: {
            "spans_disjoint": spans_disjoint(
                statuses.get(runs["X"], {}), cards[story_name("X")], statuses.get(runs["Y"], {}), cards[story_name("Y")]
            )
        },
    )
    return checked(board_form(body, order), board_one_slot_failures)


def board_claim_refused(sandbox: Sandbox, pin: Pin) -> dict:
    """Hold `am run --card b1` in explore, read what is there, run the board on one slot (refused by the live claim),
    read again, then release and finish the card run; return the body."""
    cards = build_milestones(sandbox, (("A", ()), ("B", ("A",))))
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["b1"], "explore")])
    card_args = (
        "run", "--card", cards["b1"], "--repo-dir", root, "--base-branch", "main", "--branch-prefix", HOLD_PREFIX,
        "--verify", VERIFY,
    )
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *card_args, switches=holds.switches)
    try:
        holds.wait_held(cards["b1"], "explore")
        card_run = wait_until(lambda: listed_run(sandbox, pin), "the card run to be listed")
        seen_before, rows = claim_view(sandbox, pin, cards)
        refused = run_am(sandbox, pin, *board_args(sandbox, 1))
        seen_after, _ = claim_view(sandbox, pin, cards)
        holds.release_all()
        finished = finish_am(process, card_args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    body = board_body(
        sandbox, pin, cards, [refused, finished], before, [card_run],
        observed={
            "between": {"before": seen_before, "after": seen_after},
            "holder_is_the_lease": holder_is_the_lease(refused, rows, card_run),
        },
    )
    return checked(body, board_claim_refused_failures)
```

Replace `CASES` with (the cases in the order of `am`'s file, with the four new ones in their places):

```python
CASES = (
    MilestoneCase(
        "board_two_independent",
        runs="am run --board --max-concurrent 2 over X and Y with an implement rendezvous of 2",
        leaves="done; one level [X, Y]; two runs, each journal its own milestone's; implements meet; board form",
        scenario=board_two_independent,
        check=board_two_independent_failures,
    ),
    MilestoneCase(
        "board_blocked_pair",
        runs="am run --board --max-concurrent 2 over A and B blocked by A",
        leaves="done; levels [A], [B]; entries A then B; A's story ends before B's starts",
        scenario=board_blocked_pair,
        check=board_blocked_pair_failures,
    ),
    MilestoneCase(
        "board_escalated_blocks_dependent",
        runs="am run --board --max-concurrent 2 over A, C and B blocked by A, with A's review failing",
        leaves="exit 1; A escalated at review, C done, B blocked by A and never dispatched; board form",
        scenario=board_escalated_blocks_dependent,
        check=board_escalated_blocks_dependent_failures,
    ),
    MilestoneCase(
        "board_one_slot",
        runs="am run --board --max-concurrent 1 over X and Y",
        leaves="done; the two stories' spans do not overlap; board form",
        scenario=board_one_slot,
        check=board_one_slot_failures,
    ),
    MilestoneCase(
        "board_claim_refused",
        runs="am run --card b1 held in explore; am run --board --max-concurrent 1; the card run released",
        leaves="exit 3 ClaimedError naming the card run, the holder its lease; nothing changed around it; the card run done",
        scenario=board_claim_refused,
        check=board_claim_refused_failures,
    ),
    MilestoneCase(
        "board_two_blockers_refused",
        runs="am run --board --max-concurrent 1 over A, B and C blocked by both (B redrawn until A's id sorts first)",
        leaves="exit 3 MilestoneBlockersError naming C; no run, run folder or branch; the board unchanged",
        scenario=board_two_blockers_refused,
        check=board_two_blockers_refused_failures,
    ),
    MilestoneCase(
        "board_stacks_on_blocker",
        runs="am run --board --max-concurrent 1 over A and B blocked by A",
        leaves="done; B's run and subtask on A's integrate branch; B's branches hold A's commits; main unmoved",
        scenario=board_stacks_on_blocker,
        check=board_stacks_on_blocker_failures,
    ),
    MilestoneCase(
        "board_three_chain",
        runs="am run --board --max-concurrent 2 over A, B blocked by A, C blocked by B",
        leaves="done; each run on the integrate branch of the one before; containment one way; main unmoved",
        scenario=board_three_chain,
        check=board_three_chain_failures,
    ),
    MilestoneCase(
        "board_relaunch_stacks",
        runs="am run --board over A alone; A set done; B blocked by A added; am run --board again",
        leaves="A's integrate branch kept; B alone dispatched on it; A run once; A's branches unmoved",
        scenario=board_relaunch_stacks,
        check=board_relaunch_stacks_failures,
    ),
)
"""The family's cases, in the order they are recorded."""
```

- [ ] **Step 4: Run the family's tests**

Run: `uv run pytest tests/scenario/test_board_run.py tests/scenario/test_recorder.py -q`
Expected: all pass (the recorder's registry reads `board_run.CASES`, so the four new names are registered in order).

- [ ] **Step 5: Complete the map section and the recordings tests**

In `tests/scenario/TEST_MAP.md`, replace the whole `## tests/e2e/test_run_board.py` table (its header row through its last row) with:

```markdown
| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_this_module_runs_in_the_default_suite_unmarked` | not recorded | hygiene of `am`'s pytest markers: no `am` behaviour to record; the board scenarios run in the scenario recordings instead |
| `test_two_independent_milestones_both_finish` | `board_two_independent` | `commands[0]`: exit 0, `data.ok`, `data.board`, one level holding X and Y, entries for exactly X and Y, each `done` into its own integrate branch, two different `run_id`s. `listing` (in place of `_load_run`): each run's `milestone_id` is its milestone. Each run's `am events` without the lease and control kinds (in place of `eventlines.run_lines`): first a `run_upsert` naming its milestone, every line of that run, every `run_upsert` naming it, no `story_upsert` naming a milestone, its own story among its real stories (`integrate` and `bases` left out), the two runs' real stories disjoint. x1 and y1 `done` in `board.after`; `main` unmoved; `observed.properties` all true; the recording is in the board form. The prefixes are `am`'s default per-milestone stems, not the test's chosen ones |
| `test_a_blocked_by_pair_runs_in_order` | `board_blocked_pair` | `commands[0]`: exit 0, `data.ok`, `levels` [A] then [B], the entries' `milestone_id`s A then B, both `done`. `observed.properties[1].blocker_before_dependent`, from each run's `am status` (in place of `_load_run`): A's story ends no later than B's starts. The prefixes are `am`'s default per-milestone stems, not the test's chosen ones; a1's and b1's branches in `git.after` are the planned ones |
| `test_an_escalated_milestone_blocks_its_dependent_and_not_its_sibling` | `board_escalated_blocks_dependent` | A review-fail marker names A's planned subtask branch; two slots; the board form. `commands[0]`: exit 1, `data.ok` false, `levels` [A, C] then [B]; A's entry `escalated` at a1's `review` in A's story; C's `done`; B's exactly `blocked` by A. `listing` and `observed.run_dirs` hold exactly A's and C's runs, none of B's (in place of `_run_ids` and `_run_dirs`); `git.after` has no branch and no worktree for b1; b1's board status equals `observed.b1_before`; a1's branch is the one the marker named |
| `test_one_shared_slot_runs_two_independent_milestones_one_after_the_other` | `board_one_slot` | One slot, two independent milestones, the board form. `commands[0]` done, both entries `done`; `observed.properties[1].spans_disjoint`, from each run's `am status` (in place of `_load_run`): X's and Y's story spans do not overlap, in either order |
| `test_two_shared_slots_let_two_milestones_meet_inside_implement` | `board_two_independent` | `commands[0]` done; `observed.rendezvous` is 2, so each implement waited for the other; `observed.properties[1].implements_meet`: x1's and y1's `implement` intervals intersect, from each run's `am status` |
| `test_a_claim_on_a_later_milestone_refuses_the_whole_board_up_front` | `board_claim_refused` | The claim is a live `am run --card` of b1 (prefix `hold`) held by the stand-in in `explore`, not a planted private row. `commands[0]`, the board on one slot: exit 3, `ClaimedError`, the message names b1 and the card run, its holder masked by `claim-holder`; `observed.holder_is_the_lease`: the raw pid in the message is the card run's lease pid in `am runs`. `observed.between`: the run ids, run folders, branches and board statuses read just before and just after the refused board are equal, and before it only the card run exists. `commands[1]`: the card run, released, exits 0 `done` |
| `test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front` | `board_two_blockers_refused` | `commands[0]`: exit 3, `MilestoneBlockersError`, the message names C and says `chain them`. `listing` holds no run and `observed.run_dirs` is empty (in place of `_run_ids` and `_run_dirs`); `git.after.branches` is only `main`; every card's status in `board.after` equals `board.before`; `runs` is empty, so no stand-in launched. B is redrawn until A's id sorts first, so C's `blocked_by` and the message are in one order |
| `test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch` | `board_stacks_on_blocker` | `commands[0]`: done, `levels` [A] then [B], B's `integrated.branch` its own integrate branch. Each run's `am status` (in place of `_load_run`): A's run on `main`, B's run and every subtask of B's story on A's integrate branch. `git.after.contains` (in place of `_is_ancestor`): a1's branch and A's integrate branch in b1's, A's integrate in B's, b1's not in A's integrate, `main` in b1's, neither a1's nor A's integrate in `main`. `observed.b_worktree`: no worktree left, or one whose `HEAD` holds A's last `IMPLEMENTATION.md` commit. `main` unmoved; `observed.properties` all true. `_is_ancestor`'s own refusal of an unknown ref is a helper check of `am`'s test, with no `am` behaviour; the prefixes are `am`'s default stems |
| `test_a_three_milestone_chain_stacks_each_link_on_the_one_before` | `board_three_chain` | `commands[0]`: done, `levels` [A], [B], [C], all three `done`. Run bases from `am status`: `main`, A's integrate branch, B's integrate branch. `git.after.contains`: a1's, b1's, A's and B's integrate branches in c1's; B's integrate in C's; A's integrate in B's; `main` in c1's; c1's not in b1's; b1's not in a1's. `main` unmoved; `observed.properties` all true, `a_before_b` and `b_before_c` among them |
| `test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch` | `board_relaunch_stacks` | `commands[0]` (A alone): done. `observed.between`: A's integrate branch made, A's board status after the first run not `merged` (set `done` when it was not, `set_done`), and the tips of A's integrate branch and a1's branch. `commands[1]`: done, `levels` [B] only, B's entry alone and `done`; B's run on A's integrate branch (`am status`); `listing` holds exactly one run of A (in place of `_run_ids`); a1's branch and A's integrate in b1's, A's integrate in B's; both A tips in `git.after` equal `between`'s; `main` unmoved |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; a scenario sets the rendezvous per command in a fresh sandbox. No scenario to record |
```

In `tests/scenario/test_recordings.py`, add this entry at the end of `AM_TESTS` (after the `tests/e2e/test_parallel_milestone.py` entry), and change the docstring's `cards 03.0.2.1 and 03.0.2.2` to `cards 03.0.2.1 to 03.0.2.3`:

```python
    "tests/e2e/test_run_board.py": [
        "test_this_module_runs_in_the_default_suite_unmarked",
        "test_two_independent_milestones_both_finish",
        "test_a_blocked_by_pair_runs_in_order",
        "test_an_escalated_milestone_blocks_its_dependent_and_not_its_sibling",
        "test_one_shared_slot_runs_two_independent_milestones_one_after_the_other",
        "test_two_shared_slots_let_two_milestones_meet_inside_implement",
        "test_a_claim_on_a_later_milestone_refuses_the_whole_board_up_front",
        "test_a_two_open_blocker_milestone_refuses_the_whole_board_up_front",
        "test_a_blocked_milestone_stacks_on_its_blockers_integrate_branch",
        "test_a_three_milestone_chain_stacks_each_link_on_the_one_before",
        "test_a_relaunch_stacks_a_new_milestone_on_a_done_blockers_integrate_branch",
        "test_no_rendezvous_is_left_armed_for_later_tests",
    ],
```

Replace `LANE_RECORDINGS` and its docstring with:

```python
LANE_RECORDINGS = (
    "milestone_parked_continues",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "parallel_relaunch_after_escalation",
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
)
"""The recordings made in the lane form or the board form: their lanes or runs ran at once."""
```

- [ ] **Step 6: Record the four cases against the pin**

Run:

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 7200 uv run python -m tests.scenario.recorder \
  board_two_independent board_escalated_blocks_dependent board_one_slot board_claim_refused
```

Expected: exit 0 and one `recorded <name> -> ...` line per case.

When a case fails, act by the kind of reason exactly as Task 3 Step 10 says. Two more causes are possible here:

- `board_claim_refused: message: ...` or `holder form: ...` with a message whose holder differs from B2's form (for example the age printed with a unit `am` did not use before): widen `CLAIM_HOLDER` in `masking.py` and `CLAIM_HOLDER_FORM` here only to what the pin prints, add a row with the pin's exact form to `test_claim_holder_masks_only_the_holder`, and say so in the commit message.
- `timed out waiting for <b1 short>:explore held` or `... the card run to be listed`: `am run --card b1` refused or failed before explore. Run the card command alone in a sandbox to read why; if `am` refuses a card run under a blocked milestone, the case cannot be set up by command: send it to `NOT_RECORDED.md` the Task 3 way.

Then check the pin is untouched: `git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing and `git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD` prints `74cc2a0`.

- [ ] **Step 7: Run the scenario tests and the gates**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `test_the_lane_recordings_hold_their_properties` runs for the three board-form recordings (`observed.order` is `lanes`, no `<time:` placeholder, every property true); `test_the_map_has_a_row_for_every_am_test_in_its_order` checks the 12 rows of `test_run_board.py`.

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/board_run.py tests/scenario/test_board_run.py tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md \
  tests/scenario/recordings/board_*.json
git commit -m "test: the board family's concurrent cases in the board form and the claim refusal, recorded

recorded: board_two_independent, board_escalated_blocks_dependent, board_one_slot, board_claim_refused against
am 74cc2a0, two identical passes each. The first three are in the board form; the claim is a live held am run --card."
```

---

### Task 5: `board_comments.py`: the `brd` shim and `board_down_comments`, recorded

**Files:**
- Create: `tests/scenario/board_comments.py`
- Create: `tests/scenario/test_board_comments.py`
- Modify: `tests/scenario/recorder.py` (the family import; `SCENARIOS` and `CHECKS`)
- Modify: `tests/scenario/test_recorder.py` (the import; the `families` list)
- Modify: `tests/scenario/test_recordings.py` (`AM_TESTS`, `UNRECORDED`)
- Modify: `tests/scenario/TEST_MAP.md` (append a section)
- Create (by the record command only): `tests/scenario/recordings/board_down_comments.json`

**Interfaces:**
- Consumes: from `drive`: `Pin`, `RecordingError`, `answered_ok`, `board_state`, `data_of`, `git_state`, `launches_by_card`, `milestone_args`, `printed`, `run_am`; from `milestone_run`: `MILESTONE_SLUGS`, `MilestoneCase`, `checked`, `planned_branch` (tests only), `recorded_runs`, `run_id_of`, `sides`; from `sandbox`: `Sandbox`, `add_card`, `brd`, `build_sandbox` (tests only); from `story_run`: `branch_of`, `build_board`.
- Produces: `BrdShim(sandbox)` with `.path: Path`, `.flag: Path`, `.down() -> None`, `.up() -> None`; `SHIM_MESSAGE`, `COMMENT_CAP`, `KEY_LINE`, `ORDER`, `STORIES`; `comment_warnings(entry) -> list[str]`, `key_of(body) -> str | None`, `comments_of(board, card) -> list[dict]`, `run_end_prefix(run_id, milestone) -> str`, `shape_problem(comment, run_id, *, key=None, prefix=None, branch=None) -> str | None`; `board_down_comments_failures(value) -> list[str]`; `CASES`, `SCENARIOS`, `CHECKS`.

- [ ] **Step 1: Check where the new files belong**

Run: `uv run xarch where tests/scenario/board_comments.py && uv run xarch where tests/scenario/test_board_comments.py`
Expected: `kind: support, scenario tier` and `kind: test, scenario tier`, both `test code: from tests/scenario/ only`.

- [ ] **Step 2: Write the failing tests**

Create `tests/scenario/test_board_comments.py`:

```python
"""The `brd` shim in a real sandbox, and the `board_down_comments` check on hand-built values, raw and masked: no `am`."""

import re
import shutil
import subprocess
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.board_comments import CASES, CHECKS, COMMENT_CAP, ORDER, SHIM_MESSAGE, BrdShim
from tests.scenario.drive import RecordingError
from tests.scenario.masking import mask
from tests.scenario.milestone_run import MILESTONE_SLUGS, planned_branch
from tests.scenario.sandbox import Sandbox, add_card, brd, build_sandbox

ROOT = Path("/tmp/unlit-comments-h3v7")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
ERROR = f"brd comment add failed: {SHIM_MESSAGE}"


def _shim_call(sandbox, *args):
    executable = shutil.which("brd", path=sandbox.env["PATH"])
    return subprocess.run(
        [executable, *args], cwd=sandbox.root, env=dict(sandbox.env), capture_output=True, text=True, stdin=subprocess.DEVNULL
    )


def test_the_brd_shim_fails_only_comment_calls_while_down(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    card = add_card(sandbox, "a1: the card the shim is tried on")
    shim = BrdShim(sandbox)

    assert Path(shutil.which("brd", path=sandbox.env["PATH"])) == shim.path

    shim.down()
    listed = _shim_call(sandbox, "comment", "list", card)
    added = _shim_call(sandbox, "comment", "add", card, "shim check\nam-key: shim/check")
    for completed in (listed, added):
        assert (completed.returncode, completed.stdout, completed.stderr) == (1, "", f"{SHIM_MESSAGE}\n")
    status = brd(sandbox, "show", card)["status"]
    assert brd(sandbox, "update", card, "--status", status)["status"] == status

    shim.up()
    assert brd(sandbox, "comment", "list", card) == []
    brd(sandbox, "comment", "add", card, "shim check")
    assert [comment["body"] for comment in brd(sandbox, "comment", "list", card)] == ["shim check"]


def test_up_with_the_board_already_up_is_fine(tmp_path):
    shim = BrdShim(build_sandbox(tmp_path / "sandbox"))

    shim.up()

    assert not shim.flag.exists()


def test_a_second_shim_in_one_sandbox_is_refused(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    first = BrdShim(sandbox)
    script = first.path.read_text(encoding="utf-8")

    with pytest.raises(RecordingError, match="brd"):
        BrdShim(sandbox)
    assert first.path.read_text(encoding="utf-8") == script


def test_a_sandbox_without_a_real_brd_is_refused(tmp_path):
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    sandbox = Sandbox(
        base=tmp_path,
        root=tmp_path,
        data_home=tmp_path / "data",
        config_home=tmp_path / "config",
        state_home=tmp_path / "state",
        bin_dir=bin_dir,
        stand_in=bin_dir / "claude",
        env={"PATH": str(bin_dir)},
    )

    with pytest.raises(RecordingError, match="brd"):
        BrdShim(sandbox)
    assert not (bin_dir / "brd").exists()


def _cards():
    return {name: f"{index:02x}ffffff-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _token(index):
    return f"{0xABCDEF00 + index:032x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _comment(run_id, key, branch=None):
    lines = [f"am · done · run {run_id}", "outcome: done", *([f"branch: {branch}"] if branch else []), f"am-key: {key}"]
    return {"author": "am", "body": "\n".join(lines)}


def _state(cards, comments):
    return [
        {
            "id": cards[name],
            "title": name,
            "status": "done",
            "parent_id": None,
            "blocked_by": [],
            "comments": [dict(comment) for comment in comments.get(name, [])],
        }
        for name in NAMES
    ]


def _warning(key, card, error=ERROR):
    return f"board comment {key} on card {card} not posted (attempt 1 of 3), will retry: {error}"


def _value():
    cards = _cards()
    milestone = cards["milestone"]
    r1, r2, r3 = (f"20261130T12000{index}Z-{milestone[:8]}" for index in (1, 2, 3))
    ends = [f"{run_id}/{milestone}/run-end:{_token(index)}" for index, run_id in enumerate((r1, r2, r3), start=1)]
    branches = {name: planned_branch(cards, MILESTONE_SLUGS, name) for name in ORDER}
    done = {name: [_comment(r1, f"{r1}/{cards[name]}/done", branches[name])] for name in ORDER}
    after_second = {**done, "milestone": [_comment(r1, ends[0]), _comment(r2, ends[1])]}
    after = {**done, "milestone": [*after_second["milestone"], _comment(r3, ends[2])]}
    warnings = [*(_warning(f"{r1}/{cards[name]}/done", cards[name]) for name in ORDER), _warning(ends[0], milestone)]
    args = ["run", "--milestone", milestone]
    return {
        "cards": cards,
        "commands": [
            _ok(args, {"run_id": r1, "done": True, "completed": [cards[name] for name in ORDER], "warnings": warnings}),
            _ok(args, {"run_id": r2, "done": True, "completed": [], "warnings": []}),
            _ok(args, {"run_id": r3, "done": True, "completed": [], "warnings": []}),
        ],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}} for run_id in (r1, r2, r3)],
        "board": {"after": _state(cards, after)},
        "git": {"after": {"branches": {"main": _sha(1), **{branches[name]: _sha(index) for index, name in enumerate(ORDER, start=2)}}}},
        "observed": {"launches": [{}, {}, {}], "between": _state(cards, {}), "after_second": _state(cards, after_second)},
    }


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _card(board, value, name):
    return next(card for card in board if card["id"] == value["cards"][name])


def _both(value, name, change):
    """Apply `change` to card `name` both after run 2 and at the end, so only the after-run-2 clause sees it."""
    for board in (value["observed"]["after_second"], value["board"]["after"]):
        change(_card(board, value, name))


def _rewarn(value, index, old, new):
    warnings = _data(value, 0)["warnings"]
    warnings[index] = re.sub(old, new, warnings[index])


def _pad(card):
    lines = card["comments"][0]["body"].splitlines()
    card["comments"][0]["body"] = "\n".join([lines[0], "x" * COMMENT_CAP, *lines[1:]])


def _without_branch(card):
    body = card["comments"][0]["body"]
    card["comments"][0]["body"] = "\n".join(line for line in body.splitlines() if not line.startswith("branch: "))


def _same_run_id(value):
    first, second = _data(value, 0)["run_id"], _data(value, 1)["run_id"]
    _data(value, 1)["run_id"] = first
    for board in (value["observed"]["after_second"], value["board"]["after"]):
        comment = _card(board, value, "milestone")["comments"][1]
        comment["body"] = comment["body"].replace(second, first)


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_board_down_comments_check_passes_a_passing_value(masked):
    value = _value()

    assert CHECKS["board_down_comments"](mask(value, ROOT) if masked else value) == []


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(lambda v: v["commands"][0].update(exit_code=1), "run 1:", id="run 1 exiting 1 fails"),
        pytest.param(lambda v: _data(v, 0).update(escalated=True), "run 1:", id="run 1 escalated fails"),
        pytest.param(lambda v: _data(v, 0)["completed"].reverse(), "run 1:", id="run 1 completing out of order fails"),
        pytest.param(
            lambda v: v["runs"][0]["final_status"].update(run="escalated"), "run 1 status:", id="run 1 not done in its status fails"
        ),
        pytest.param(lambda v: _rewarn(v, 0, r"attempt 1 of 3", "attempt 2 of 3"), "run 1 warnings:", id="a warning at attempt 2 fails"),
        pytest.param(lambda v: _rewarn(v, 4, r"run-end:[0-9a-f]+", "run-end:"), "run 1 warnings:", id="a run-end key with no token fails"),
        pytest.param(
            lambda v: _rewarn(v, 2, re.escape(SHIM_MESSAGE), "connection refused"),
            "run 1 warnings:",
            id="a warning without the shim's message fails",
        ),
        pytest.param(
            lambda v: _data(v, 0)["warnings"].append(f"board comment x on card y abandoned after 3 failed attempts: {ERROR}"),
            "run 1 warnings:",
            id="a sixth comment warning fails",
        ),
        pytest.param(
            lambda v: v["observed"]["between"][0]["comments"].append({"author": "am", "body": "x"}),
            "between:",
            id="a comment posted while down fails",
        ),
        pytest.param(lambda v: v["observed"]["between"][4].update(status="todo"), "between:", id="a card not done after run 1 fails"),
        pytest.param(lambda v: _data(v, 1).update(completed=[v["cards"]["a1"]]), "run 2:", id="run 2 completing a subtask again fails"),
        pytest.param(_same_run_id, "run 2:", id="run 2 under run 1's id fails"),
        pytest.param(lambda v: _data(v, 1)["warnings"].append(_warning("k", "c")), "run 2:", id="a comment warning in run 2 fails"),
        pytest.param(
            lambda v: _both(v, "a1", lambda card: card["comments"][0].update(author="someone")),
            "after run 2: a1",
            id="a done comment by another author fails",
        ),
        pytest.param(lambda v: _both(v, "a1", _without_branch), "after run 2: a1", id="a done comment without its branch fails"),
        pytest.param(lambda v: _both(v, "a1", _pad), "after run 2: a1", id="a done comment over the cap fails"),
        pytest.param(
            lambda v: _both(
                v,
                "a1",
                lambda card: card["comments"].append(
                    {**card["comments"][0], "body": card["comments"][0]["body"].replace("am-key: ", "am-key: other-")}
                ),
            ),
            "after run 2: a1",
            id="two done comments on one card fail",
        ),
        pytest.param(
            lambda v: _both(v, "A", lambda card: card["comments"].append({"author": "am", "body": "am · done · run x\nam-key: story/A"})),
            "after run 2: stories",
            id="a comment on a story fails",
        ),
        pytest.param(
            lambda v: _both(
                v, "milestone", lambda card: card["comments"][0].update(body=card["comments"][0]["body"].replace(_token(1), _token(7)))
            ),
            "after run 2: the milestone",
            id="a flushed run-end key not the one warned fails",
        ),
        pytest.param(
            lambda v: _both(
                v,
                "milestone",
                lambda card: card["comments"][1].update(
                    body=card["comments"][1]["body"].replace(_data(v, 1)["run_id"], _data(v, 0)["run_id"])
                ),
            ),
            "after run 2: the milestone",
            id="run 2's run-end comment under run 1 fails",
        ),
        pytest.param(lambda v: v["commands"][2].update(exit_code=1), "run 3:", id="run 3 exiting 1 fails"),
        pytest.param(lambda v: _data(v, 2)["warnings"].append(_warning("k", "c")), "run 3:", id="a comment warning in run 3 fails"),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "a1")["comments"].append(
                {"author": "am", "body": "am · done · run x\nam-key: again/a1"}
            ),
            "run 3: comments",
            id="a subtask commented again in run 3 fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"][0].update(
                body=_card(v["board"]["after"], v, "milestone")["comments"][0]["body"] + "\n"
            ),
            "run 3: the milestone",
            id="an earlier run-end comment changed fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"].pop(),
            "run 3: the milestone",
            id="no run-end comment of run 3 fails",
        ),
        pytest.param(
            lambda v: _card(v["board"]["after"], v, "milestone")["comments"][2].update(
                body=_card(v["board"]["after"], v, "milestone")["comments"][2]["body"].replace(_data(v, 2)["run_id"], _data(v, 1)["run_id"])
            ),
            "run 3: the milestone",
            id="run 3's run-end comment under run 2 fails",
        ),
        pytest.param(
            lambda v: v["board"]["after"].append(
                {
                    "id": "stray",
                    "title": "stray",
                    "status": "done",
                    "parent_id": None,
                    "blocked_by": [],
                    "comments": [_card(v["board"]["after"], v, "a1")["comments"][0]],
                }
            ),
            "keys:",
            id="an am-key posted twice fails",
        ),
    ],
)
def test_board_down_comments_check_names_each_failure(change, start):
    value = _value()
    change(value)

    failures = CHECKS["board_down_comments"](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == ["board_down_comments"]
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
```

- [ ] **Step 3: Run the tests to verify they fail**

Run: `uv run pytest tests/scenario/test_board_comments.py -q`
Expected: collection error, `ModuleNotFoundError: No module named 'tests.scenario.board_comments'`.

- [ ] **Step 4: Write `board_comments.py`**

Create `tests/scenario/board_comments.py`:

```python
"""The `board_down_comments` scenario: `am`'s milestone board run while `brd comment` is down, then run twice more.

Re-expresses `tests/e2e/test_board_comments.py` of the pinned `am`. `BrdShim` puts a `brd` first on the sandbox's
`PATH` that fails every `brd comment ...` call while a flag file exists and hands every other call to the real `brd`.
The switch is a file, not a variable, because only the stand-in's `FAKE_CLAUDE_*` variables reach `am`. The three runs
go one after another, so the case is recorded plainly.
"""

import re
import shlex
import shutil
from collections.abc import Mapping
from pathlib import Path

from tests.scenario.drive import (
    Pin,
    RecordingError,
    answered_ok,
    board_state,
    data_of,
    git_state,
    launches_by_card,
    milestone_args,
    printed,
    run_am,
)
from tests.scenario.milestone_run import MilestoneCase, checked, recorded_runs, run_id_of, sides
from tests.scenario.sandbox import Sandbox
from tests.scenario.story_run import branch_of, build_board

BRD_DOWN_FLAG = "brd-down"
"""The flag file, in the sandbox's base folder, whose presence makes the shim fail `brd comment ...`."""

SHIM_MESSAGE = "brd shim: the board is down for comments"
"""What the shim prints to stderr when it fails a call."""

SHIM_SCRIPT = """#!/bin/sh
if [ -e {flag} ] && [ "$1" = "comment" ]; then
    echo {message} >&2
    exit 1
fi
exec {real} "$@"
"""
"""The shim: exit 1 with stderr only on `brd comment ...` while the flag exists (what `am`'s `board._run` turns into
`BoardError`, comments l. 57-63); otherwise `exec` the real `brd` with the same arguments and stdin."""

COMMENT_ATTEMPTS = 3
"""How many times `am` tries to post one comment (pin `store/outbox.py` l. 11)."""

COMMENT_CAP = 1500
"""The most characters one outcome comment holds (pin `comments.py` l. 32)."""

KEY_LINE = "am-key: "
"""How every outcome comment's last line starts."""

WARNING_START = "board comment "
"""How every comment warning in a payload's `warnings` starts."""

WARNING = re.compile(
    rf"board comment (?P<key>\S+) on card (?P<card>\S+) not posted \(attempt 1 of {COMMENT_ATTEMPTS}\), will retry: (?P<error>.*)",
    re.DOTALL,
)
"""A first failed post's warning (pin `comments.py` l. 407-416)."""

ORDER = ("a1", "a2", "b1", "c1")
"""The milestone board's subtasks in census order."""

STORIES = ("A", "B", "C")
"""The milestone board's stories."""


class BrdShim:
    """A `brd` first on the sandbox's `PATH` that fails only `brd comment ...` while it is down; up when made.

    The real `brd` is found on the sandbox's `PATH` before the shim is written and its absolute path is baked in, so the
    shim never calls itself. No real `brd` there, or only a shim already written, raises `RecordingError` naming `brd`.
    """

    def __init__(self, sandbox: Sandbox) -> None:
        self.path = sandbox.bin_dir / "brd"
        self.flag = sandbox.base / BRD_DOWN_FLAG
        real = shutil.which("brd", path=sandbox.env.get("PATH", ""))
        if real is None or Path(real).resolve() == self.path.resolve():
            raise RecordingError("no real brd on the sandbox's PATH to put the brd shim in front of")
        script = SHIM_SCRIPT.format(flag=shlex.quote(str(self.flag)), message=shlex.quote(SHIM_MESSAGE), real=shlex.quote(real))
        self.path.write_text(script, encoding="utf-8")
        self.path.chmod(0o755)

    def down(self) -> None:
        """Fail every `brd comment ...` call from now on."""
        self.flag.touch()

    def up(self) -> None:
        """Pass every call to the real `brd` again; already up is fine."""
        self.flag.unlink(missing_ok=True)


def comment_warnings(entry: dict) -> list[str]:
    """The comment warnings of a command entry's `data.warnings`, in order."""
    return [item for item in data_of(entry).get("warnings") or [] if isinstance(item, str) and item.startswith(WARNING_START)]


def key_of(body: str) -> str | None:
    """A comment's `am-key`, read off its last line; None when the last line is not one."""
    lines = body.rstrip().splitlines()
    return lines[-1].removeprefix(KEY_LINE) if lines and lines[-1].startswith(KEY_LINE) else None


def comments_of(board: list[dict], card: str) -> list[dict]:
    """The comments of `card` in a `board_state`, oldest first; `[]` for a card it does not hold."""
    return next((found["comments"] for found in board if found["id"] == card), [])


def run_end_prefix(run_id: str | None, milestone: str) -> str:
    """The start of run `run_id`'s run-end key on the milestone, `<run>/<milestone>/run-end:`, its token after it."""
    return f"{run_id}/{milestone}/run-end:"


def _scoped(key: str | None, prefix: str) -> bool:
    return key is not None and key.startswith(prefix) and len(key) > len(prefix)


def shape_problem(
    comment: dict, run_id: str | None, *, key: str | None = None, prefix: str | None = None, branch: str | None = None
) -> str | None:
    """What is wrong with one outcome comment of run `run_id`, or None: not by `am`, a first line other than
    `am · done · run <run_id>`, a key other than `key`, a key not `prefix` and a non-empty token, no line
    `branch: <branch>`, or more than `COMMENT_CAP` characters (comments l. 160-185)."""
    body = comment.get("body") or ""
    lines = body.rstrip().splitlines()
    found = key_of(body)
    if comment.get("author") != "am":
        return f"author {comment.get('author')!r}, expected am"
    if not lines or lines[0] != f"am · done · run {run_id}":
        return f"first line {lines[:1]}, expected 'am · done · run {run_id}'"
    if key is not None and found != key:
        return f"key {found!r}, expected {key!r}"
    if prefix is not None and not _scoped(found, prefix):
        return f"key {found!r}, expected {prefix!r} and a token"
    if branch is not None and f"branch: {branch}" not in lines:
        return f"no line 'branch: {branch}'"
    if len(body) > COMMENT_CAP:
        return f"{len(body)} characters, expected at most {COMMENT_CAP}"
    return None


def _parsed(entry: dict) -> list[dict]:
    return [found.groupdict() for found in map(WARNING.fullmatch, comment_warnings(entry)) if found is not None]


def _run_end_key(entry: dict, milestone: str, run_id: str | None) -> str | None:
    ends = [item["key"] for item in _parsed(entry) if item["card"] == milestone and _scoped(item["key"], run_end_prefix(run_id, milestone))]
    return ends[0] if len(ends) == 1 else None


def _warning_failures(entry: dict, cards: Mapping[str, str], run_id: str | None) -> list[str]:
    warnings, parsed = comment_warnings(entry), _parsed(entry)
    failures = []
    if len(warnings) != len(ORDER) + 1:
        failures.append(f"run 1 warnings: {len(warnings)} comment warnings, expected {len(ORDER) + 1}: {warnings}")
    for name in ORDER:
        named = [item for item in parsed if item["key"] == f"{run_id}/{cards[name]}/done" and item["card"] == cards[name]]
        if len(named) != 1:
            failures.append(f"run 1 warnings: {name}'s done key named {len(named)} times at attempt 1, expected once")
    milestone = cards["milestone"]
    ends = [item for item in parsed if item["card"] == milestone and _scoped(item["key"], run_end_prefix(run_id, milestone))]
    if len(ends) != 1:
        failures.append(f"run 1 warnings: the run-end key named {len(ends)} times at attempt 1, expected once with a token")
    unmessaged = [item for item in warnings if SHIM_MESSAGE not in item]
    if unmessaged:
        failures.append(f"run 1 warnings: {unmessaged} without the shim's message")
    return failures


def _after_second_failures(value: dict, r1: str | None, r2: str | None, end_key: str | None) -> list[str]:
    cards = value["cards"]
    after = value["observed"]["after_second"]
    branches = value["git"]["after"]["branches"]
    failures = []
    for name in ORDER:
        found = comments_of(after, cards[name])
        branch = branch_of(branches, cards[name]) or "(no branch in git)"
        problem = (
            f"{len(found)} comments, expected 1"
            if len(found) != 1
            else shape_problem(found[0], r1, key=f"{r1}/{cards[name]}/done", branch=branch)
        )
        if problem:
            failures.append(f"after run 2: {name}'s done comment: {problem}")
    commented = [name for name in STORIES if comments_of(after, cards[name])]
    if commented:
        failures.append(f"after run 2: stories {commented} have comments, expected none")
    milestone = cards["milestone"]
    ends = comments_of(after, milestone)
    problem = (
        f"{len(ends)} comments, expected 2"
        if len(ends) != 2
        else shape_problem(ends[0], r1, key=end_key, prefix=run_end_prefix(r1, milestone))
        or shape_problem(ends[1], r2, prefix=run_end_prefix(r2, milestone))
    )
    if problem:
        failures.append(f"after run 2: the milestone: {problem}")
    return failures


def _third_end_failures(value: dict, r3: str | None) -> list[str]:
    milestone = value["cards"]["milestone"]
    final, earlier = comments_of(value["board"]["after"], milestone), comments_of(value["observed"]["after_second"], milestone)
    if len(final) != 3:
        problem = f"{len(final)} comments, expected 3"
    elif final[:2] != earlier:
        problem = "its first two comments changed"
    else:
        problem = shape_problem(final[2], r3, prefix=run_end_prefix(r3, milestone))
    return [f"run 3: the milestone: {problem}"] if problem else []


def board_down_comments_failures(value: dict) -> list[str]:
    """Every check of `board_down_comments` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second, third = value["commands"]
    down, relaunch, again = data_of(first), data_of(second), data_of(third)
    r1, r2, r3 = down.get("run_id"), relaunch.get("run_id"), again.get("run_id")
    observed, board_after = value["observed"], value["board"]["after"]
    failures = []
    if not answered_ok(first) or down.get("done") is not True or "escalated" in down or down.get("completed") != [cards[n] for n in ORDER]:
        failures.append(f"run 1: {printed(first)}, expected exit 0, done, not escalated, a1, a2, b1, c1 completed")
    final = value["runs"][0]["final_status"]["run"] if value["runs"] else None
    if final != "done":
        failures.append(f"run 1 status: {final!r}, expected done")
    failures += _warning_failures(first, cards, r1)
    unsettled = [card["id"] for card in observed["between"] if card["status"] != "done" or card["comments"]]
    if unsettled:
        failures.append(f"between: {unsettled} not done or commented, expected every card done and none commented")
    relaunched = (relaunch.get("done"), relaunch.get("completed"))
    if not answered_ok(second) or relaunched != (True, []) or r2 == r1 or comment_warnings(second):
        failures.append(f"run 2: {printed(second)}, expected exit 0, done, nothing completed, a new run id, no comment warning")
    failures += _after_second_failures(value, r1, r2, _run_end_key(first, cards["milestone"], r1))
    if not answered_ok(third) or again.get("done") is not True or comment_warnings(third):
        failures.append(f"run 3: {printed(third)}, expected exit 0, done, no comment warning")
    changed = [
        name for name in (*ORDER, *STORIES) if comments_of(board_after, cards[name]) != comments_of(observed["after_second"], cards[name])
    ]
    if changed:
        failures.append(f"run 3: comments of {changed} changed, expected nothing posted twice")
    failures += _third_end_failures(value, r3)
    keys = [key_of(comment["body"]) for card in board_after for comment in card["comments"]]
    repeated = sorted({key for key in keys if key is not None and keys.count(key) > 1})
    if repeated:
        failures.append(f"keys: {repeated} on more than one comment, expected every am-key once")
    return failures


def board_down_comments(sandbox: Sandbox, pin: Pin) -> dict:
    """Run `am`'s milestone board with `brd comment` down, read the board, then run the same command twice more,
    reading the board after the second; return the body."""
    cards = build_board(sandbox)
    shim = BrdShim(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    args = milestone_args(sandbox, cards["milestone"])
    shim.down()
    try:
        first = run_am(sandbox, pin, *args)
    finally:
        shim.up()
    between = board_state(sandbox)
    second = run_am(sandbox, pin, *args)
    after_second = board_state(sandbox)
    third = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(entry) for entry in (first, second, third)]
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [first, second, third],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, run_ids),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)],
            "between": between,
            "after_second": after_second,
        },
    }
    return checked(body, board_down_comments_failures)


CASES = (
    MilestoneCase(
        "board_down_comments",
        runs="am run --milestone with brd comment down; the shim up; the same command twice more",
        leaves="done with one warning per unposted key; the relaunch posts each once; the third posts only its own run-end",
        scenario=board_down_comments,
        check=board_down_comments_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
```

- [ ] **Step 5: Register the family**

In `tests/scenario/recorder.py`, add `board_comments,` as the first name of the `from tests.scenario import (...)` block, and add `**board_comments.SCENARIOS,` right after `**board_run.SCENARIOS,` and `**board_comments.CHECKS,` right after `**board_run.CHECKS,`.

In `tests/scenario/test_recorder.py`, add `board_comments,` as the first name of the `from tests.scenario import (...)` block, and append `board_comments.CASES,` after `board_run.CASES,` in the `families` list.

- [ ] **Step 6: Run the family's tests**

Run: `uv run pytest tests/scenario/test_board_comments.py tests/scenario/test_recorder.py -q`
Expected: all pass. The shim tests build real sandboxes, so `git` and `brd` must be on `PATH`, as for `test_sandbox.py`.

- [ ] **Step 7: Add the map section and the unrecorded row**

Append to `tests/scenario/TEST_MAP.md`:

```markdown

## tests/e2e/test_board_comments.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_the_brd_shim_fails_only_comment_calls_while_down` | `board_down_comments` | Run 1's comment warnings (`commands[0]`) with every card still set `done` and no comment posted (`observed.between`), and run 2's comments posted once the shim is up (`observed.after_second`). The shim itself is tested by `test_board_comments.py`'s `test_the_brd_shim_fails_only_comment_calls_while_down`: while down, `brd comment list` and `brd comment add` exit 1 with the shim's message and nothing posted, `brd show` and `brd update --status` pass; once up, comments work |
| `test_board_down_run_ends_done_with_warnings_and_next_life_flushes` | `board_down_comments` | `commands[0]`, with `brd comment` down: exit 0, done, not escalated, `completed` a1, a2, b1, c1; the run `done` in `runs[0].final_status`; exactly five comment warnings, one per subtask's `<r1>/<card>/done` key and one for the milestone's `<r1>/<milestone>/run-end:<token>` key, each `(attempt 1 of 3)`, `will retry`, ending with the shim's message. `observed.between`: every card `done`, none commented. `commands[1]`: done, nothing completed, a new run id, no comment warning. `observed.after_second`: each subtask one comment by `am`, first line `am · done · run <r1>`, its branch, keyed `<r1>/<card>/done`, at most 1500 characters; no story commented; the milestone's run-end comments of run 1 (keyed as warned) and run 2. `commands[2]`: done, no comment warning; every subtask's and story's comments in `board.after` unchanged, the milestone's first two unchanged and a third of run 3; every `am-key` once. `am`'s test reads the outbox, a private table, for the keys, states and attempt counts; the warnings name each key with its attempt and the board shows what was posted; `am`'s test compares comment ids, which `board_state` does not keep |
| `test_no_brd_shim_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process `monkeypatch`; the shim lives in a fresh sandbox per case. No scenario to record |
```

In `tests/scenario/test_recordings.py`, add at the end of `AM_TESTS`:

```python
    "tests/e2e/test_board_comments.py": [
        "test_the_brd_shim_fails_only_comment_calls_while_down",
        "test_board_down_run_ends_done_with_warnings_and_next_life_flushes",
        "test_no_brd_shim_is_left_armed_for_later_tests",
    ],
```

and add this last entry to `UNRECORDED`:

```python
    ("tests/e2e/test_board_comments.py", "test_no_brd_shim_is_left_armed_for_later_tests"): None,
```

- [ ] **Step 8: Run the scenario tests**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`
Expected: FAIL in `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped` only: the map names `board_down_comments`, which is not recorded yet. Every other test passes.

- [ ] **Step 9: Record the case against the pin**

Run:

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 7200 uv run python -m tests.scenario.recorder board_down_comments
```

Expected: exit 0 and `recorded board_down_comments -> .../tests/scenario/recordings/board_down_comments.json`.

When it fails, act by the kind of reason exactly as Task 3 Step 10 says. One more cause is possible here: `run 1 warnings: ...` showing a warning whose wording differs from the pin's `comments._warning` (pin `src/agent_manager/comments.py` l. 407-416) means `WARNING` was copied wrong; fix the pattern to the pin's wording, never to a looser one.

Then check the pin is untouched: `git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing and `git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD` prints `74cc2a0`.

- [ ] **Step 10: Run the scenario tests and the gates**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass.

- [ ] **Step 11: Commit**

```bash
git add tests/scenario/board_comments.py tests/scenario/test_board_comments.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/recordings/board_down_comments.json
git commit -m "test: the brd shim and the board-down comments case, recorded

recorded: board_down_comments against am 74cc2a0, two identical passes each. The shim fails only brd comment ...
while a flag file in the sandbox exists."
```

---

### Task 6: README, final verification and the closing commit

**Files:**
- Modify: `tests/scenario/README.md`: the file list (top), the Families table and the lines after it, "Order between processes", "The test map", and a new section `## The brd shim` before `## NOT_RECORDED.md`

**Interfaces:**
- Consumes: every name above; nothing new is produced.

- [ ] **Step 1: Update the file list**

In `tests/scenario/README.md`, replace the `lanes.py` bullet with:

```markdown
- `lanes.py`: the lane form of a recording whose lanes ran at once (`lane_form`), the board form of one whose runs ran
  at once (`board_form`), and the orders `am` fixes, kept as named properties (`order_properties` within a run;
  `story_before`, `spans_disjoint` and `phases_meet` between two runs).
```

and replace the families bullet with:

```markdown
- `production_wiring.py`, `story_run.py`, `feed_contract.py`, `milestone_run.py`, `milestone_resume.py`,
  `parallel_milestone.py`, `board_run.py`, `board_comments.py`: the scenario families (see Families).
  `milestone_run.py` also holds what the milestone and board families share; `board_comments.py` also holds the `brd`
  shim (see The brd shim).
```

- [ ] **Step 2: Extend the Families table**

Append these rows to the Families table:

```markdown
| `board_run.py`: `am run --board` over milestones of one story and one subtask each, as `am`'s `_milestone` builds them | `board_two_independent`, `board_blocked_pair`, `board_escalated_blocks_dependent`, `board_one_slot`, `board_claim_refused`, `board_two_blockers_refused`, `board_stacks_on_blocker`, `board_three_chain`, `board_relaunch_stacks` | `launches` (one `launches_by_card` per run), `run_dirs` (the run folders, in the payload's run order), `properties` (one set per run, the cross-run ones on the last), `rendezvous`, `b1_before` (b1's board status before the board ran), `b_worktree` (whether b1's worktree is left and holds A's commit), `between` (what the claim case read around the refused board, or what the relaunch case read between its two boards), `holder_is_the_lease` |
| `board_comments.py`: `am`'s milestone board (as `story_run.py`) behind the `brd` shim | `board_down_comments` | `launches`, `between` (the board after the run with comments down), `after_second` (the board after the first relaunch) |
```

After the paragraph that starts `The milestone families' cases take one to a few minutes per pass`, add:

```markdown
A board case takes a few minutes per pass: it runs several milestones, each a whole run; the comments case runs the
milestone board three times.
```

- [ ] **Step 3: Extend "Order between processes"**

In `## Order between processes`, insert these paragraphs right before the paragraph that starts `One order comes from the board itself`:

```markdown
`am run --board` runs one milestone run per milestone, all in one store. `board_two_independent`,
`board_escalated_blocks_dependent` and `board_one_slot` dispatch two milestones in one level, and which one takes a slot
first is not fixed, even under one slot (`am`'s own one-slot test accepts either order). Such a recording is written in
the board form (`lanes.board_form`), also marked `observed.order: "lanes"`:

- `runs` is put in the payload's run order (the `run_id` of each dispatched entry of `data.milestones`, then any other
  run of the case); each run keeps its own events in `am events`' order and its `seq`, and `gseq` is renumbered over
  the runs in that order, as is each run's `am events` read;
- the `am runs` listing and `observed.run_dirs` are sorted by that order;
- git is formed as in the lane form;
- nothing is dropped. `head` and every `as_of_seq` are read once, after every run, and are kept as they are.

Their times are masked by `lane-time`. Within a run `am` fixes the order (one lane at a time, each milestone having
one story with one subtask); between runs it keeps only the orders its own tests assert, each kept as a property
computed from the raw `am status` of both runs: `blocker_before_dependent` (`board_blocked_pair`,
`board_stacks_on_blocker`), `a_before_b` and `b_before_c` (`board_three_chain`), `spans_disjoint` (`board_one_slot`)
and `implements_meet` (`board_two_independent`). The other board cases dispatch one milestone at a time and are
recorded plainly.

The payload's order is fixed: `am` orders a board's levels and milestones by `brd`'s root order, which is the
milestones' creation order. `build_two_blocker_board` draws B's id again until it sorts after A's, as the merged-base
board does, so C's `blocked_by` and the refusal naming it are in one order. `board_claim_refused` pins its order with a
hold: the card run holding b1's claim waits in `explore` while the board is refused and read around.
```

- [ ] **Step 4: Update "The test map" and add the shim section**

In `## The test map`, after the sentence that starts `Card 03.0.2.2 added`, add:

```markdown
Card 03.0.2.3 added `test_run_board.py` and `test_board_comments.py`. `UNRECORDED` is keyed by file and test, since
`test_no_rendezvous_is_left_armed_for_later_tests` is the name of a hygiene test in two files.
```

Insert this section right before `## NOT_RECORDED.md`:

```markdown
## The brd shim

`board_comments.BrdShim(sandbox)` writes a `brd` into the sandbox's `bin` folder, first on its `PATH`. While the flag
file `<sandbox>/brd-down` exists (`down()`), it fails every `brd comment ...` call with exit 1, no stdout and
`brd shim: the board is down for comments` on stderr, which `am` reads as the board being down; every other call, and
every call once the flag is gone (`up()`), is handed to the real `brd`, whose absolute path is baked in when the shim is
written. The switch is a file, not a variable, because only the stand-in's `FAKE_CLAUDE_*` variables reach `am`. The
recorder's own `brd` reads go through the shim too; they never call `brd comment`, so they are unaffected.
```

- [ ] **Step 5: Run every verification of the spec**

Run each and compare with what it must print:

```bash
env -u UNLIT_PIN_AM uv run pytest tests/scenario -q
```
Expected: all pass, no skips.

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 7200 uv run python -m tests.scenario.recorder board_two_independent \
  board_blocked_pair board_escalated_blocks_dependent board_one_slot board_claim_refused board_two_blockers_refused \
  board_stacks_on_blocker board_three_chain board_relaunch_stacks board_down_comments
```
Expected: exit 0 and ten `recorded ...` lines; then `git status --porcelain tests/scenario/recordings` prints nothing (the new passes are identical to the committed recordings). Any case already moved to `NOT_RECORDED.md` is left out of this command.

```bash
env -u UNLIT_PIN_AM uv run pytest tests/scenario -q
git -C /home/mtts/Code/agent-manager-pin status --porcelain
git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD
uv run pytest -q && uv run ruff check && uv run xarch check --strict
```
Expected: all pass; the pin prints nothing, then `74cc2a0`; the gates pass with no new `enforcement` finding.

Run `ls ~/.local/share/uv/tools 2>/dev/null` and confirm nothing for `am` or `agent-manager` was added by this work.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/README.md
git commit -m "docs: the board and comments families, the board form, the claim-holder mask and the brd shim in the scenario README

recorded: board_two_independent, board_blocked_pair, board_escalated_blocks_dependent, board_one_slot,
board_claim_refused, board_two_blockers_refused, board_stacks_on_blocker, board_three_chain, board_relaunch_stacks,
board_down_comments against am 74cc2a0, two identical passes each. None sent to NOT_RECORDED.md. The board form
renumbers gseq over the runs in the payload's order; claim-holder masks the holder a ClaimedError names; the brd shim
fails only brd comment ... while a flag file exists."
```

If an earlier task sent a case to `NOT_RECORDED.md`, or moved a plain case to the board form, or added a mask, change `None sent to NOT_RECORDED.md.` in this message to name each such change and why.

---

## Self-review against the spec

**Spec coverage**

| Spec part | Where |
|---|---|
| Intent: 15 rows in `TEST_MAP.md`, ten scenarios recorded | Task 3 Step 8, Task 4 Step 5 (12 rows), Task 5 Step 7 (3 rows); recordings in Task 3 Step 10, Task 4 Step 6, Task 5 Step 9; all ten re-run in Task 6 Step 5 |
| B1 `board_form`: events, listing, run folders, git, nothing dropped, `LANE_ORDER` | Task 1 Step 3; tests `test_board_form_*` |
| B1 `run_order` from the payload | Task 3 `board_run_order`, used by every board scenario |
| B1 `story_before`, `spans_disjoint`, `phases_meet`, missing side false | Task 1; `test_cross_run_properties` |
| B2 `claim-holder` mask, after `heartbeat`, README row and "why" | Task 2 |
| B3 `BrdShim`: flag file, `comment` only, real `brd` resolved first and quoted, missing one refused | Task 5 Step 4; shim tests in Task 5 Step 2 |
| B4 boards, labels, titles, union attribute | Task 3 `add_milestone`, `build_milestones` |
| B4 order of the payload; two-blocker redraw | Task 3 `build_milestones`, `build_two_blocker_board` |
| B4 prefixes and branch names; every branch check compares git's branch with the planned one | Task 3 `MILESTONE_SLUGS`, `SUBTASK_SLUGS`, `prefix_of`, `integrate_of`, `task_branch_of`, `branch_failures`; `test_the_slugs_name_the_branches`, `test_the_planned_names` |
| B4 the board command, `--max-concurrent` always | Task 3 `board_args` |
| B4 in place of `am`'s private reads | Task 3 `run_base`, `story_bases`, `listing_rows`, `run_dir_names`; Task 4 `journal_lines` (lease and control kinds left out); `contained` for `_is_ancestor` |
| B4 every case records `commands`, `runs`, `listing`, board, git, `launches`, `run_dirs`, `properties` | Task 3 `board_body` |
| B4 the nine cases and their pass checks | Task 3 (five), Task 4 (four) |
| B4 `holder_is_the_lease`, `b_worktree`, cross-run properties from raw reads | Task 3 `b_worktree_fact`, `board_body`'s `cross`; Task 4 `holder_is_the_lease` |
| B5 `board_down_comments` and its three runs' checks | Task 5 |
| B6 the two map sections, three `not recorded` hygiene rows, no `NOT_RECORDED.md` entry | Task 3 Step 8, Task 4 Step 5, Task 5 Step 7 |
| B7 registry order | Task 3 Step 6, Task 5 Step 5; `test_every_scenario_is_registered_in_order_with_its_check` |
| B8 errors: failing pass check raises, children stopped and holds released in `finally`; missing `brd` | `checked`, `board_claim_refused`'s `finally`; `BrdShim` |
| Tests table: `test_lanes.py`, `test_masking.py`, `test_board_comments.py`, `test_board_run.py`, `test_recorder.py`, `test_recordings.py` (`AM_TESTS`, `UNRECORDED` re-keyed, `LANE_RECORDINGS`) | Tasks 1-5 |
| README | Task 2 Step 5 (masks), Task 6 |
| Verification before finishing | Task 6 Step 5 |

**Placeholder scan:** no step says TBD or "similar to"; every code step holds the code. The failure-handling bullets in Task 3 Step 10, Task 4 Step 6 and Task 5 Step 9 are branches for an outcome of a run against the real pin, each naming the exact change.

**Type consistency:** `runs_by_label` returns `dict[str, str | None]`, and `story_before_runs` and the `cross` lambdas read `statuses.get(runs[label], {})`, so a missing run gives `{}`. `board_body(..., cross=..., observed=...)` has the same parameters in Tasks 3 and 4. `error_message` is defined in Task 3 and used by `holder_is_the_lease` in Task 4. `MilestoneCase` is reused from `milestone_run.py` with the same fields.

**Review Focus:** each of the five lines has its test in the owning task: `test_a_second_shim_in_one_sandbox_is_refused` (Task 5), `test_claim_holder_masks_only_the_holder` (Task 2), `test_board_form_leaves_a_refused_read_alone` (Task 1), `test_holder_is_the_lease` (Task 4), and the missing-side rows of `test_cross_run_properties` (Task 1).
<!-- task-pipeline: validated -->
