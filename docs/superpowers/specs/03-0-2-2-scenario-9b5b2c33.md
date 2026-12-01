# 03.0.2.2 scenario: milestone runs and resume (spec)

Card `9b5b2c33`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `e67c2cc`, after card `33721e47` (format
2, `drive.py`, the wiring, story and feed families).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous spec: `03-0-2-1-scenario-card-33721e47.md`, cited as *card spec*.
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` tests this card
re-expresses are `tests/e2e/test_milestone_run.py`, `tests/e2e/test_milestone_resume.py` and
`tests/e2e/test_parallel_milestone.py` of the pin, cited as *run*, *resume* and *parallel*; their boards come from the
pin's `tests/e2e/conftest.py`, cited as *conftest*.

## Intent

Every test of those three `am` files (12 test functions) gets one row in `tests/scenario/TEST_MAP.md`: the
command-level scenario whose recording proves the same thing, or `not recorded` with the reason. Seven scenarios are
recorded against the pin and checked without `am` by `uv run pytest tests/scenario -q`.

These are the first scenarios where two or three lanes run at once, so for the first time the order of events between
processes is not fixed by `am`. Doing this needs four pieces the harness lacks today:

1. **Targeted holds in the stand-in**: hold one named card in one named phase, and hold two cards in two different
   phases in one run. `am`'s tests do this inside `am`'s process (`launcher.get_launcher` monkeypatched, run
   l. 213-236, 315-363; resume l. 205-248); by command, only the stand-in can wait. Today it holds every card in one
   phase only (`fake_claude.py` l. 309-383).
2. **A lane form**: a stable, order-free way to record a run whose lanes interleave differently on every pass, that
   keeps every order `am` does fix and drops only the order it does not.
3. **One new narrow mask**, `lane-time`, for the timestamps of a lane-form recording.
4. **Three scenario families**, one module each, with their case tables, pass checks and recordings.

## Inherited constraints

Everything in the card spec's "Inherited constraints" table holds unchanged; the rows that shape this card:

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...` | design l. 170; card |
| A recording holds the commands with envelope and exit code, the run's events in order, final statuses down to attempts, board changes, git changes, and the read commands' output at the end | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; the same scenario recorded twice gives identical recordings | design l. 221-224 |
| Masks are named and narrow; a recording never hides a difference behind a placeholder | design l. 267; card spec B3; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason | design l. 228-229; card |
| Recordings are committed and change only by a pull request that says why | design l. 230-231 |
| Every `am` and `brd` call runs in the sandbox's data folders; never the real runs, board or this repository's git | design l. 232-233; card |
| Board changes are recorded as board state | design l. 235-237 |
| The format and the layout under `tests/` are the builder's call | design l. 239-240 |
| The test map: each `am` test against the scenario that proves it, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191 |
| Resume must stay exactly-once; the resume scenarios are among the recordings | design l. 265 |
| The paid harness (`test_real_harness*.py`) is left out | design l. 210; card |
| Everything under `tests/scenario/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; recording is started by the documented command | card |
| Where the order between parallel workers is not fixed in `am`, record it in a form that does not depend on it, say how in the README, and do not hide a real difference | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; never loosen the profile, a guard or a gate | card; `AGENTS.md` |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started and recorded | run brief, "Process safety" |

## Files

`uv run xarch where` gives each new file below kind `support` (or `test` for `test_*.py`), scenario tier, imports from
`tests/scenario/` only.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/fake_claude.py` | modified | targeted holds (B1); nothing else changes |
| `tests/scenario/lanes.py` | new | the lane form and the order properties (B2) |
| `tests/scenario/drive.py` | modified | `Holds`, `kill_am`, `launches_by_card`, `milestone_args` (B3) |
| `tests/scenario/masking.py` | modified | the `lane-time` mask (B4) |
| `tests/scenario/milestone_run.py` | new | the `milestone_*` family (B5.1) |
| `tests/scenario/milestone_resume.py` | new | the `resume_*` family (B5.2) |
| `tests/scenario/parallel_milestone.py` | new | the `parallel_*` family (B5.3) |
| `tests/scenario/recorder.py` | modified | `SCENARIOS` and `CHECKS` gain the three families (B7) |
| `tests/scenario/test_fake_claude.py`, `test_drive.py`, `test_masking.py`, `test_recorder.py`, `test_recordings.py` | modified | see Tests |
| `tests/scenario/test_lanes.py`, `test_milestone_run.py`, `test_milestone_resume.py`, `test_parallel_milestone.py` | new | see Tests |
| `tests/scenario/recordings/<name>.json` | new, seven | written only by the record command |
| `tests/scenario/TEST_MAP.md`, `NOT_RECORDED.md`, `README.md` | modified | B6, README |

`recording.py` and `sandbox.py` do not change; no existing recording is re-recorded.

## Behaviour

### B1. Targeted holds in the stand-in (`fake_claude.py`)

A new switch, beside the existing hold, which keeps its meaning exactly:

- `HOLD_AT_ENV = "FAKE_CLAUDE_HOLD_AT"`: a comma-separated list of `<short id>:<phase>` pairs, `<short id>` the first 8
  hex of a card id (lower case) and `<phase>` one of `HOLD_PHASES`. Unset or empty: no targeted hold.
- Set, it needs `HOLD_DIR_ENV`; the stand-in holds only a launch whose own card (`short_id` of the result path's
  card, as `hold` reads it today) and phase form a listed pair. That launch writes
  `<dir>/<short id>.<phase>.held` holding its pid (temp name then rename, as `hold` does), then waits for
  `<dir>/<short id>.<phase>.release`, polling every `RENDEZVOUS_POLL`, giving up after `HOLD_AT_TIMEOUT = 120.0`
  seconds with `FakeClaudeError` (`hold at <pair> timed out after 120.0s: <release path> was never written`).
  The wait is where `hold` waits today: after the usage-limit check, before any work, the result or the log line.
- A listed pair that is not `<8 hex>:<phase in HOLD_PHASES>`, `HOLD_AT_ENV` set without `HOLD_DIR_ENV`, or
  `HOLD_AT_ENV` set together with `HOLD_PHASE_ENV`, stops the stand-in with `FakeClaudeError` naming the variable
  and the value (a typo never silently holds nothing).
- When `HOLD_AT_ENV` is set, the untargeted hold (`HOLD_PHASE_ENV`, default `implement`) is off.
- Longer than the 20 s of the untargeted hold because a lane can need many launches to reach its partner's hold
  (resume l. 205-248: d3 reaches `implement` after nineteen launches); a healthy scenario releases every hold it
  sets, so the bound only stops a broken one.

The module docstring lists the new switch beside the others (`fake_claude.py` l. 8-10). No other behaviour of the
stand-in changes, so every existing recording and `test_fake_claude.py` test stays as it is.

### B2. The lane form (`lanes.py`)

A **lane** is one story of a milestone run; the run's own events (`story` null: leases, `run_upsert`) form lane 0.
Within one lane `am` fixes the order (its subtasks run one after the other, each through its phases in order); between
lanes it does not. `lane_form(body, story_order)` rewrites a whole format-2 body, before masking, so that it no longer
depends on the order between lanes, and marks it `observed["order"] = "lanes"`:

1. **Events.** For each `runs[i]`, `events` is stably sorted by lane: lane 0 first, then each story in `story_order`
   (the scenario's story names mapped to ids, census order), then any story not in it, in first-appearance order.
   Each event's order within its lane is kept. Then `seq` becomes the position (1..n) and `gseq` the k-th smallest of
   the run's raw `gseq`s for the k-th event, so the format-2 rules (`recording.py` `_events_problems`, l. 229-249)
   still hold. `reads.events.envelope.data.events` gets the same sort and the same renumbering, so the two agree
   event by event. Nothing else in an event changes.
2. **Git logs.** Each `git.before.log[name]` and `git.after.log[name]` is reordered to graph order: depth first from
   the branch's tip, a commit's first parent before its second, each commit once (pre-order over the commits the log
   already holds). `git log`'s default date order mixes lanes by timestamp; graph order depends only on the graph.
3. **Worktrees.** `git.before.worktrees` and `git.after.worktrees` keep the main worktree first and sort the rest by
   `branch`, then `path` (`git worktree list` lists linked worktrees in directory order, which is not fixed).
4. Nothing is dropped: every key the body had is still there with the same values, only reordered or renumbered.

`order_properties(status_data, events_data, story_order, blockers)` computes, from one run's **raw** `am status` and
`am events` data (before the lane form and before masking), these named booleans, every one `true` in a passing
recording:

| Property | True when |
|---|---|
| `events_strictly_increasing` | in `am events`' own order, `seq` and `gseq` each strictly increase |
| `phases_in_order` | in every subtask, each phase with a `started_at` starts no earlier than the previous phase with an `ended_at` ended (status order) |
| `subtasks_in_order` | in every story, each subtask's first phase start is no earlier than the previous subtask's last phase end |
| `stories_after_blockers` | for every story of the run with blockers in the run (`blockers`: story name to blocker names), its first phase start is no earlier than each blocker's last phase end |

A comparison with a missing side (a pending subtask or a story with no phases, a phase with no `started_at` or
`ended_at`, as in a parked or escalated run) is skipped, not false.

The family stores them as `observed.properties[i]` for `runs[i]`, plus its case-specific properties (B5). The order
`am` fixes inside a lane is thus kept twice (event order within the lane, and the properties); the order between
lanes is not recorded, and every order between lanes that `am` does promise (a blocker before its dependant, the
overlap of two lanes, one lane after the other under `--max-concurrent 1`) is a property.

`lane_form` and `order_properties` are pure functions of their arguments; neither runs `am`.

### B3. Driving helpers (`drive.py`)

- `Holds(sandbox, pairs)`: `pairs` a list of `(card id, phase)`. `switches` is
  `{"FAKE_CLAUDE_HOLD_DIR": <a folder in the sandbox's temporary folder>, "FAKE_CLAUDE_HOLD_AT": "<short>:<phase>,..."}`;
  `held(card, phase) -> int | None` reads the pid from the `.held` file (None when absent); `wait_held(card, phase)`
  is `wait_until` on it (`what`: `<short>:<phase> held`); `release(card, phase)` writes the `.release` file;
  `release_all()` releases every pair (called in the scenario's `finally`, so no stand-in waits out its bound).
- `kill_am(process)`: `stop_group(process.pid)` (`SIGKILL` to the group `start_am` started: `uv` and `am`, never the
  stand-in, which `am` starts in a session of its own, pin `harness/launcher.py` l. 158; it survives only in a run
  started with `--isolation none`, see "Isolation of the killed runs", B5) and reaps it. It returns the
  command entry `finish_am` would, with exit code `-9` and the output read so far; a killed `am` prints no envelope.
- `launches_by_card(sandbox, run_id, cards) -> dict`: the stand-in's log of the run grouped by card, keyed by the card's
  name in `cards` (by raw id for a card not in it), each a list in log order of `{"phase", "attempt", "cwd"}`,
  `attempt` the `n` of the result path's `<phase>.<n>` folder. Order within a card is fixed by `am`; order between
  cards is not, which is why the lane-form families record this rather than `fake_log`'s flat list.
- `milestone_args(sandbox, milestone, *options) -> tuple`: `("run", "--milestone", <id>, "--repo-dir", <root>,
  "--base-branch", "main", "--branch-prefix", "m3", "--verify", VERIFY, *options)`, as conftest's
  `run_milestone_cli` (l. 549-580).

### B4. The `lane-time` mask (`masking.py`)

Appended to `MASKS` right after `heartbeat` (so before `time`):

| Name | Matches | Placeholder | Why |
|---|---|---|---|
| `lane-time` | in a body whose `observed.order` is `"lanes"` only, every ISO time `time` would match | `<lane-time:FORM>` (`FORM` as `time`'s) | `time` numbers instants by rank across the whole recording; when two lanes run at once their instants interleave differently on each pass, so every rank after the first cross-lane step would shift. The orders that are real are kept as the B2 properties, computed from the raw times before masking |

A body without `observed.order == "lanes"` is masked exactly as today (every committed recording masks to the same
text). The README's masks table and "why" list gain the line; `test_masking.py` its rows.

### B5. The scenarios

Each family module follows the existing convention (`story_run.py` l. 69-429): a frozen case dataclass
(`name, runs, leaves, scenario, check`), `CASES`, `SCENARIOS`, `CHECKS`, one `<name>_failures(value) -> list[str]` per
case working on a raw **and** on a masked body (so time facts are read only from `observed.properties`), and a
scenario that raises `RecordingError(failures[0])` on its own body. Every case is registered and gets
`recordings/<name>.json`. Card titles are copied from conftest. The prefix is `m3`, the verify
`git rev-parse --verify HEAD` (`drive.VERIFY`).

**Branch names before a run.** The review-fail marker (`<root>/.git/fake-claude-review-fail`, one branch per line,
`fake_claude.REVIEW_FAIL_MARKER`) must name a branch before `am` creates it. `am` names it
`m3/task-<slug>-<short id>` (pin `dag.py` l. 58-87: the title lower-cased, runs of other characters as `-`, cut to 24
characters at a dash). The families hold each title's slug as a constant table, with a docstring citing that source,
and every check that uses a marker also checks that the branch `git` shows for that card (`story_run.branch_of`) is the
one the marker named, so a wrong slug fails the scenario instead of silently passing.

**Boards.** Built with `sandbox.add_card` in conftest's order; `cards` holds every card by name (`milestone`, `A`,
`B`, ..., `a1`, ...). Where conftest writes `UNION_ATTRIBUTE` (`IMPLEMENTATION.md merge=union\n`, conftest l. 94) to
`.git/info/attributes`, the scenario writes the same before its first command.

| Board | Conftest | Cards |
|---|---|---|
| milestone | l. 298-326 | `Milestone 3: run a milestone under a fake claude`; A `Story A: the first level`; B `Story B: blocked by story A` (by A); C `Story C: blocked by story B` (by B); a1, a2 (by a1), b1, c1 as `story_run.TITLES` |
| two-story | l. 482-515, union | `Milestone 5: integrate under a fake claude`; A `Story A: one side of the merge`; B `Story B: the other side of the merge`; `a1: only subtask of story A`; `b1: only subtask of story B` |
| parallel | l. 391-428, union | `Milestone 4: parallel stories under a fake claude`; A `Story A: an independent root story`; B `Story B: independent of story A`; C `Story C: blocked by story A` (by A); `a1: first subtask of story A`, `a2: second subtask of story A` (by a1), `b1: first subtask of story B`, `b2: second subtask of story B` (by b1), `c1: only subtask of story C` |
| merged-base | l. 430-479, union | `Milestone 7: a merged base under a fake claude`; A `Story A: one blocker of story C`; B `Story B: the other blocker of story C`; C `Story C: blocked by stories A and B` (by A, B); D `Story D: a sibling lane beside them`; `a1: only subtask of story A`, `b1: only subtask of story B`, `c1: only subtask of story C`, `d1: first subtask of story D`, `d2: second subtask of story D` (by d1), `d3: third subtask of story D` (by d2). Before C is added, B is deleted (`brd delete`) and added again until A's id sorts before B's: `brd` reports `blocked_by` sorted by card id, ids are random, and `am` merges C's base from its blockers in that order (pin `dag.story_root`, l. 388-394), so without it the base's blockers and its merge differ between passes |

**Isolation of the killed runs.** `am run` defaults to `--isolation auto`, which here is `bwrap` (every committed
recording says `"launcher": "bwrap"`), and its wrapper has `--die-with-parent --unshare-pid` (pin
`harness/launcher.py`, `BWRAP_PREFIX`): killing `am` would kill the held stand-in too, so no orphan would write its
result or log line. `milestone_card_killed_in_plan` and `resume_killed_milestone` therefore give their first
`am run` `--isolation none` (the launcher `direct`, which `am`'s own kill tests call: run l. 213-236, resume
l. 205-248). `am resume` is given no `--isolation`: it keeps the recorded `direct`. No other case passes the option.
The README and the two map rows say so.

**Every case records**, unless it says otherwise: `commands` (every acting command and every read it names, in
order), `runs[i] = run_section(..., logs=False)` for each distinct run id, in first-seen order (taken once at the end; a run read
after a later command changed it shows its final state), `listing` (`am runs --repo-dir <root>`), board and git before
and after, and `observed.launches` (one `launches_by_card` per run, in run order). A killed `am` leaves `commands` an
entry from `kill_am`. Every child started is stopped, and every hold released, in a `finally`.

**Which cases use the lane form.** Those whose run has two or more lanes moving at once: `milestone_parked_continues`,
`resume_killed_milestone`, `parallel_two_lanes`, `parallel_relaunch_after_escalation`. They call `lane_form` on the
whole body and store `order_properties` for each run. The others run one lane at a time and are recorded plainly; if
the two-pass check shows one of them differing by lane order, it moves to the lane form and the commit says so.

#### B5.1 `milestone_run.py`: the `milestone_*` family (run)

| Case | Setup and commands | Must leave behind (pass checks) | `observed` |
|---|---|---|---|
| `milestone_review_fail_relaunch` (run l. 86-189) | milestone board; marker names b1's branch; `am run --milestone` (default concurrency); remove the marker; the same command; the same command a third time | first: exit 1, `ok: true`, `data.escalated` true, `story` B, `subtask` b1, `failed_phase` `review`, `detail` holding `review_blockers_gate` and `review-fail marker`, neither `integrated` nor `phase` in data; no `m3-integrate` branch after it (read once, `between`); b1's worktree status empty (`between`); no c1 branch and no worktree on it; in run 1's final status b1 `escalated`, c1 `pending` with no phases; run 1's launches non-empty and none for c1; c1's board status after run 1 equals its status before and is `todo` or `blocked`. Second: exit 0, `done` true, a new run id, `completed == [b1, c1]`, `integrated.merged == [A, B, C]`, `integrated.resolved == []`; run 2's launches non-empty and none for a1 or a2; every card `done` on the board; a2 in b1's `contains`, b1 in c1's. Third: exit 0, `done` true, `completed == []`, `integrated` equal to the second's; run 3's launches `{}` | `launches`, `between` (`{"branches": <names>, "b1_status": <porcelain of b1's worktree>, "c1": <board status>}` read after run 1) |
| `milestone_card_killed_in_plan` (run l. 238-288) | milestone board; `Holds([(a1, "plan")])`; `start_am` of `am run --card <a1> ... --verify ... --isolation none` with its switches; wait held; `am status <run>` (the run id from an unrecorded `am runs` probe); `kill_am`; release; wait until the stand-in's log holds a1's `plan` launch (the orphan finished); `am status <run>`; read `between`; `am resume <run> --repo-dir <root> --verify ...` | the held status shows the run `started` with a live lease; after the kill the status is still `started`; launch counts after the kill (`between.launches`) `{explore: 1, spec: 1, validate_spec: 1, plan: 1}`; resume exit 0, `data.status == "done"`, `resumed_from == "plan"`, `discarded_attempts == [{"phase": "plan", "n": 1}]`, `took_over.pid` equal to the lease pid the held status showed; final launch counts `{explore: 1, spec: 1, validate_spec: 1, plan: 2, validate_plan: 1, implement: 1, review: 1}`, plan's attempts `1` then `2`; a1 `done` on the board | `launches`, `between` (`{"launches": <launches_by_card after the orphan finished>}`) |
| `milestone_parked_continues` (run l. 387-434) | two-story board, lane form; marker names a1's branch; `Holds([(a1, "review"), (b1, "plan")])`; `start_am` of `am run --milestone ... --max-concurrent 2`; wait both held; release a1's review; wait until `am status` shows a1 `escalated` (then record that status once); release b1's plan; `finish_am`; remove the marker; `run_am` of the same command without switches | first: exit 1, `subtask` a1, `failed_phase` `review`, `stopped == [{"story": B, "subtask": b1, "before_phase": "validate_plan"}]`; run 1's b1 launches `explore, spec, validate_spec, plan`, each in b1's worktree. Second: exit 0, `done` true, a new run id, `completed == [a1, b1]`; run 2's b1 launches `validate_plan, implement, review`; run 2's a1 launches start with `explore`; a1, b1, A, B and the milestone `done`; every run's `order_properties` true | `launches`, `properties` |

**Why the kill and the holds are where they are.** `am`'s tests raise inside `am` right after a launch returns and
before its outcome is recorded (run l. 213-236). By command the same state is reached by killing `am` while the
stand-in is held inside the launch, then releasing the orphan so it writes its result and logs, before `resume`. The
parked case's holds are `am`'s own (run l. 315-363): a1's review waits until b1 is in `plan`, b1's plan until the
stop has fired. The stop is triggered before the escalation is written (pin `orchestrate.py` l. 920-921,
1301-1308), so waiting for a1 `escalated` in `am status` is waiting for the stop.

#### B5.2 `milestone_resume.py`: the `resume_*` family (resume)

| Case | Setup and commands | Must leave behind | `observed` |
|---|---|---|---|
| `resume_killed_milestone` (resume l. 241-327) | merged-base board, lane form; `Holds([(c1, "plan"), (d3, "implement")])`; `start_am` of `am run --milestone ... --max-concurrent 3 --isolation none`; wait both held; the run id from an `am runs` probe that is **not** recorded (its `progress.current` names whichever held phase started last, which `am` does not fix); `am status <run>`; `kill_am`; release both; wait until the log holds c1's `plan` and d3's `implement`; `am status <run>`; read `between`; `am resume <run> --repo-dir <root> --verify ...`; `am resume` the same again; `am runs` | after the kill: status `started`; no `m3-integrate`; C's base branch `m3/base-<C short>` exists, holds exactly one merge commit over `main` (`between.base_merges`); launch counts: every agent phase once for a1, b1, d1, d2, d3's up to `implement`, c1's up to `plan` (`between.launches`). Resume: exit 0, `done` true, no `escalated`, the same run id, `resumed` true, `took_over.pid` the lease pid the held status showed, `completed` as a set `{c1, d3}`, `bases == [{"story": C, "branch": <base>, "blockers": [A, B]}]`, `integrated.merged` as a set `{A, B, C, D}`, `integrated.resolved == []`. After it: final launch counts every agent phase once for all six subtasks plus c1 `plan` and d3 `implement` a second time; the base tip unmoved since `between` and still one merge commit; the base in c1's `contains`; exactly one commit with subject `feat: implement this card` in d2..d3 (from d3's branch log); c1's and d3's worktrees clean (`observed.worktrees`); every card `done`; `main` unmoved; no remote (`observed.remotes` empty). The second resume: exit 3, `ok: false`, `error.type == "NotResumableError"`, message holding `finished`, the launch count unchanged. The final `am runs` lists exactly one run, status `done`; the `run_upsert` payload in `am events` has `branch_prefix == "m3"`, `base_branch == "main"` and its config `max_concurrent_stories == 3`; every `order_properties` true | `launches`, `between` (`{"base": <tip sha>, "base_merges": <count>, "branches": <names>, "launches": <launches_by_card>}` after the kill), `worktrees` (`{"c1": <porcelain>, "d3": <porcelain>}` after the resume), `remotes` (`git remote`'s lines after the resume), `properties` |

Not checked, and said so in the map row: `checkpoint_rows(root, run_id) > 0` (resume l. 278), a count of `am`'s
private checkpoints table that no command prints.

#### B5.3 `parallel_milestone.py`: the `parallel_*` family (parallel)

All on the parallel board. Rendezvous: `FAKE_CLAUDE_RENDEZVOUS_DIR` a folder in the sandbox's temporary folder,
`FAKE_CLAUDE_RENDEZVOUS_COUNT` as the case says; `observed.rendezvous` is the number of `.arrived` markers left (their
names hash a temporary path, so only the count is stable).

| Case | Setup and commands | Must leave behind | `observed` |
|---|---|---|---|
| `parallel_two_lanes` (parallel l. 94-144 and 179-215) | lane form; rendezvous 2; `am run --milestone ... --max-concurrent 2` | exit 0, `done` true, no `escalated`; `[level["stories"] for level in levels] == [[A, B], [C]]`; `completed == [a1, a2, b1, b2, c1]`; `integrated == {"branch": "m3-integrate", "worktree": <the worktree git shows on it>, "merged": [A, B, C], "resolved": []}`; a2, b2 and c1 in `m3-integrate`'s `contains`; `rendezvous == 5`; every card `done`; a1 in a2's `contains`, b1 in b2's, `main` in b1's, a1 not in b1's, a2 in c1's, b2 not in c1's; `main` unmoved; properties all true, including `implement_overlap` (a1's and b1's `implement` phases' raw intervals intersect), `phase_lines_interleave` (in `am events`' own order, the first `phase_upsert` of story B comes before the last of story A, parallel l. 196-205) and `no_journal_file` (`<run dir>/journal.jsonl` does not exist, parallel l. 191) | `launches`, `rendezvous`, `properties` |
| `parallel_one_lane` (parallel l. 157-176) | plain form; rendezvous 1; `--max-concurrent 1` | exit 0, `done` true; `rendezvous == 5`; `a_before_b` true: story A's latest phase end is no later than story B's earliest phase start (raw `am status` times, parallel l. 160-176); every `order_properties` true | `launches`, `rendezvous`, `properties` |
| `parallel_relaunch_after_escalation` (parallel l. 237-300) | lane form; marker names a1's branch; rendezvous 2; `Holds([(a1, "review"), (b2, "explore")])`; `start_am` of `--max-concurrent 2`; wait both held and b1 `done` on the board; release a1's review; wait until `am status` shows a1 `escalated` (record it once); release b2's explore; `finish_am`; read `done_first` (the subtasks `done` on the board); remove the marker; `run_am` of the same command with no switch | first: exit 1; `a1` and `c1` not in `done_first`; with the holds, `done_first == [b1]` and `stopped == [{"story": B, "subtask": b2, "before_phase": "mark_in_progress"}]` (the deterministic step after `explore`, pin `workflow/task.py` l. 54; run 2 still launches b2 from `spec`). Second: exit 0, `done` true, a new run id, levels `[[A, B], [C]]`, `completed` equal to the subtasks of A, B, C in that order that are not in `done_first` (computed, as parallel l. 280-285: here `[a1, a2, b2, c1]`), `integrated.merged == [A, B, C]`, `resolved == []`; run 2's launches non-empty, none for a `done_first` card, some for c1; every card `done`; a1 in a2's `contains`, b1 in b2's, a2 in c1's; `main` unmoved; properties true | `launches`, `rendezvous`, `done_first`, `properties` |

**Where lane B parks.** In `am`'s test the boundary at which lane B is parked when lane A escalates "is not fixed"
(parallel l. 218-226, 274-285), so its assertions read it out of the report. Recorded that way, `done_first`, `stopped`,
`completed` and the launch lists would differ between passes. The case pins the boundary with the two holds instead:
a1's review waits until b1 is done and b2 is inside `explore`; b2's explore waits until the stop has fired. The
checks still compute `completed` from `done_first` the way `am`'s test does, so a replay that parks elsewhere under
the same holds fails on a real difference, not on timing. The README says this.

### B6. `TEST_MAP.md` and `NOT_RECORDED.md`

`TEST_MAP.md` gains three sections, `## tests/e2e/test_milestone_run.py`, `## tests/e2e/test_milestone_resume.py`,
`## tests/e2e/test_parallel_milestone.py`, in the existing row shape (`MAP_ROW`, `test_recordings.py` l. 56), in each
file's order:

| `am` test | Scenario | Proof column says |
|---|---|---|
| run `test_a_review_failure_stops_the_milestone_and_a_relaunch_finishes_it` | `milestone_review_fail_relaunch` | the three commands; `observed.between`; run 1's final status (in place of `am`'s `_load_run`); `observed.launches` |
| run `test_a_pygents_run_killed_in_plan_resumes_without_redispatching_explore_or_spec` | `milestone_card_killed_in_plan` | the resume envelope; `observed.launches`; the kill is a real `SIGKILL` of `am` while the stand-in is held in `plan`, the orphan then released (B5.1) |
| run `test_a_pygents_relaunch_continues_the_parked_card_from_its_checkpoint` | `milestone_parked_continues` | `stopped`; b1's launches in both runs; holds as `am`'s (B5.1) |
| resume `test_a_killed_milestone_resumes_where_it_stopped` | `resume_killed_milestone` | as B5.2; ends with: not recorded, the `checkpoint_rows > 0` count of `am`'s private checkpoints table |
| resume `test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing` | not recorded | it plants a row with a foreign digest in `am`'s private checkpoints table (resume l. 367-385); no command writes a checkpoint (`resume_stale_checkpoint`) |
| resume `test_no_kill_switch_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process monkeypatch; a scenario gives every switch per command in a fresh sandbox, so nothing stays armed. No scenario to record |
| parallel `test_two_lanes_overlap_in_implement_and_the_milestone_finishes` | `parallel_two_lanes` | as B5.3; ends with: not recorded, the `checkpoint_rows > 0` count |
| parallel `test_one_lane_runs_the_level_s_stories_one_after_the_other` | `parallel_one_lane` | `observed.properties[0].a_before_b`, computed from `am status` (in place of `_load_run`) |
| parallel `test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection` | `parallel_two_lanes` | `no_journal_file`, `events_strictly_increasing`, `phase_lines_interleave`; ends with: not recorded, `rebuild_from_events` equal to the projection, which only `am`'s store writer can answer |
| parallel `test_a_relaunch_after_the_escalation_finishes_and_skips_done_subtasks` | `parallel_relaunch_after_escalation` | as B5.3, naming the holds that pin where lane B parks |
| parallel `test_the_lanes_await_drive_subtask_async_on_the_runs_loop` | not recorded | it spies on `am`'s private functions `cli.drive_subtask_async` and `cli.drive_subtask`; no command shows which function ran. That every subtask is driven and the run finishes is proved by `parallel_two_lanes` (`parallel_lanes_await_async`) |
| parallel `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; no scenario to record |

`NOT_RECORDED.md` gains `## resume_stale_checkpoint` and `## parallel_lanes_await_async`, each with the `am` test
it re-expresses and why only `am`'s internals could answer it, in the existing shape. The two hygiene tests get no
entry: there is no scenario that could be recorded. If a case of B5 cannot be made to pass against the pin, its row
becomes `not recorded`, it gets an entry under its scenario name, and the commit says why; its checks are never
weakened to pass.

### B7. Registry

`recorder.SCENARIOS` and `recorder.CHECKS`: `one_card_run`, then the wiring, story and feed cases as today, then
`milestone_run.CASES`, `milestone_resume.CASES`, `parallel_milestone.CASES`, each in table order. `main`, `record` and
the exit codes do not change.

### B8. Errors

| Condition | Result |
|---|---|
| `UNLIT_PIN_AM` unset or wrong | exit 1, the existing message; nothing written (unchanged) |
| A case fails a pass check, or a hold is never reached within `WAIT_TIMEOUT` | exit 1, `<name>: <first failure>` or `timed out waiting for <short>:<phase> held`; every child stopped and every hold released; nothing written |
| A targeted hold is never released (a broken scenario) | the stand-in exits 1 after 120 s with `hold at <pair> timed out`; `am` records that launch as failed; the case's check fails |
| A malformed `FAKE_CLAUDE_HOLD_AT`, or it set without the hold folder or with `FAKE_CLAUDE_HOLD_PHASE` | the stand-in exits 1 naming the variable and value |
| The two passes differ | exit 1, `the two passes differ` and the diff; fixed by the lane form or a narrow mask, never by dropping a field that holds a real difference |

## Tests

All in `tests/scenario/`, the scenario tier (`xarch where` gives it to every file here: support for a whole run over
real git and the board with the stand-in); none needs `am` or `UNLIT_PIN_AM`; none skips. Table tests use
`pytest.param(..., id=<a sentence>)`.

| File | Test | Proves | Why this tier |
|---|---|---|---|
| `test_fake_claude.py` | `test_a_targeted_hold_waits_only_for_its_pair` | with `FAKE_CLAUDE_HOLD_AT=<short>:plan`, the stand-in run on a `plan` brief of that card writes `<short>.plan.held` with its pid and finishes only after `.release` is written; on an `explore` brief of that card, and a `plan` brief of another card, it does not hold | the stand-in is scenario support, tested where it lives, run as a child process as `am` runs it |
| | `test_two_targeted_holds_in_two_phases` | `a:plan,b:implement` holds each at its own phase, released one by one | idem |
| | `test_targeted_hold_refusals` (table) | malformed pair; unknown phase; no hold folder; set with `FAKE_CLAUDE_HOLD_PHASE`: exit 1, stderr names the variable | idem |
| | `test_the_untargeted_hold_is_unchanged` | existing tests stay green; with `FAKE_CLAUDE_HOLD_AT` unset the old names `<short>.held`/`.release` are used | idem |
| `test_lanes.py` | `test_lane_form_sorts_events_by_lane_and_keeps_each_lane_s_order` | two hand-built bodies whose events interleave two stories differently give the same `runs[].events` and `reads.events` after `lane_form`, seq 1..n, gseq the sorted raw set, lane 0 first | pure functions over hand-built values, no child process; scenario tier because the module is scenario support |
| | `test_lane_form_orders_git_logs_by_graph_and_worktrees_by_branch` | a merge log in two date orders gives one graph order (first parent first); worktrees sorted with main first | idem |
| | `test_lane_form_keeps_every_key_and_marks_the_body` | apart from the added `observed.order == "lanes"`, the set of paths and the multiset of leaf values are unchanged; the result, with `format`, `scenario` and `am` added, passes `recording.problems` | idem |
| | `test_order_properties` (table) | each property true on a well-ordered status/events pair, and false on one row per property breaking it | idem |
| `test_drive.py` | `test_holds_switches_wait_and_release` | the switches' names and value; `held` reads a written pid; `wait_held` times out with the pair named; `release` and `release_all` write the files | helpers on local files |
| | `test_kill_am_stops_the_group_and_returns_an_entry` | a stand-in script started with `start_am` (with `uv` replaced on a test `PATH`, as the existing `start_am` tests do) is killed; its pid no longer runs; the entry has exit `-9` and `envelope: null` | local stand-in, no `am` |
| | `test_launches_by_card_groups_in_log_order` | a written log of two interleaved cards gives per-card lists with `attempt` read off the path, unknown cards by raw id | idem |
| `test_masking.py` | `test_lane_time_masks_only_lane_recordings` | a body with `observed.order == "lanes"` and three times gives `<lane-time:FORM>` for each, and no `<time:`; the same body without it is masked as before | masks are tested here |
| | `test_the_readme_lists_every_mask` | updated to the new names in order | idem |
| `test_milestone_run.py`, `test_milestone_resume.py`, `test_parallel_milestone.py` | per case `test_<case>_check_passes_a_passing_value` and `test_<case>_check_names_each_failure` (table, one row per must-leave-behind clause) | each failures function on hand-built values, raw and masked forms | hand-built values only |
| | `test_the_slugs_name_the_branches` | each slug constant equals the title slugged by the rule the docstring cites (computed in the test from the title), checking the copied table | idem |
| | `test_the_cases_are_registered` | every `CASES` name in `SCENARIOS` and `CHECKS` | idem |
| `test_recorder.py` | `test_every_scenario_is_registered_in_order_with_its_check` (`test_recorder.py` l. 144-148) | the family list gains the three new `CASES` | registry |
| `test_recordings.py` | `AM_TESTS` (l. 20-53) | gains the three files' 12 function names in order | committed recordings, read without `am` |
| | `test_every_test_left_unrecorded_has_a_reason_and_an_entry` (l. 308-314) | reshaped, not loosened: a table `UNRECORDED` maps each unrecorded `am` test to the `NOT_RECORDED.md` entry it cites, or to `None` for the two hygiene tests; the `not recorded` rows are exactly its keys in map order; each row cites its entry in backticks and no other entry; every entry is cited by exactly one row; no entry is a registered scenario | idem |
| | `test_the_lane_recordings_hold_their_properties` | each lane-form recording has `observed.order == "lanes"`, no `<time:` placeholder, and every value under `observed.properties` is `true`; `parallel_one_lane` has `a_before_b` true | idem |
| | existing tests | every new recording is well formed, canonical, holds no raw varying value, is registered, passes its check, and is named in the map | idem |

**Proved by the record command, not by `pytest`.** That each case passes against the pin and two passes are identical:
`UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder milestone_review_fail_relaunch
milestone_card_killed_in_plan milestone_parked_continues resume_killed_milestone parallel_two_lanes parallel_one_lane
parallel_relaunch_after_escalation` exits 0.

## README

- File list: `lanes.py`, the three family modules; `drive.py`'s line gains `Holds`, `kill_am`, `launches_by_card`;
  `fake_claude.py`'s line names the targeted hold.
- Masks table and "why" list: `lane-time`.
- Families table: the three families, their cases and `observed` names.
- **Order between processes** is rewritten: every plain case waits step by step (as today); `feed_snapshot_race`
  races (as today); the lane-form cases run lanes at once, and the section says what the lane form reorders (events by
  lane, git logs by graph, worktrees by branch), what `lane-time` masks, which orders are kept as properties
  (`events_strictly_increasing`, `phases_in_order`, `subtasks_in_order`, `stories_after_blockers`, and the
  case-specific `implement_overlap`, `phase_lines_interleave`, `a_before_b`), and how holds pin where a lane parks
  (`milestone_parked_continues`, `parallel_relaunch_after_escalation`) and where a run is killed
  (`milestone_card_killed_in_plan`, `resume_killed_milestone`, both started with `--isolation none` so the held
  stand-in outlives the killed `am`). A real difference still fails: a property turns
  `false`, or a lane's own order changes.
- The test map section: three new files.

## Out of scope

- The other `am` e2e files (sibling cards of S2 and later stories), seam recordings, the CI job (design l. 193-204).
- Replay against `unlit` (milestones 2 to 5).
- `test_real_harness*.py` (design l. 210).
- Any change to `unlit/`, `pyproject.toml`, the profile, guards, CI, `recording.py`, `sandbox.py`, the existing
  recordings, or the pin checkout; any change to the stand-in beyond B1.
- `am`'s private checkpoints table and store writer (`checkpoint_rows`, `rebuild_from_events`, a planted
  checkpoint) and its private function spies (B6).
- Testing the order between lanes itself: it is not fixed by `am`, so it is neither recorded nor checked.

## Verification before finishing

- `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`: all pass, no skips.
- The record command above exits 0, then `uv run pytest tests/scenario -q` again on the committed files.
- `git -C /home/mtts/Code/agent-manager-pin status --porcelain` is empty and its HEAD is `74cc2a0`; nothing under
  `~/.local` changed.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green with no new `enforcement` finding.
- The commit message lists every scenario recorded (`recorded: ... against am 74cc2a0, two identical passes each`),
  every case sent to `NOT_RECORDED.md` and why, the `lane-time` mask and the targeted hold.

## Notes for the planner

- Suggested tasks, in order:
  1. Targeted holds in `fake_claude.py` with `test_fake_claude.py`.
  2. `lanes.py` with `test_lanes.py`; the `lane-time` mask with its tests and README line.
  3. `drive.py` additions with `test_drive.py`.
  4. `milestone_run.py` with its tests and recordings (needs the pin).
  5. `milestone_resume.py` with its tests and recording.
  6. `parallel_milestone.py` with its tests and recordings.
  7. `TEST_MAP.md`, `NOT_RECORDED.md`, README sections, `test_recordings.py` and `test_recorder.py` changes.
- Run each new scenario through the record command as soon as its family exists; if two passes differ, read the diff:
  a lane-order difference is fixed by the lane form, a new varying value by a narrow named mask added the B4 way and
  said in the commit; anything else is a real difference and is reported.
- A killed run must be started with `--isolation none` (B5, "Isolation of the killed runs"); under `bwrap` the
  wait for the orphan's log line times out.
- The kill must be `SIGKILL` (`stop_group`), never `SIGTERM`: `am` handles a terminate and would record a stop, which
  is not the crash `am`'s tests simulate.
- After a kill, wait for the orphaned stand-in's log line before `resume`; resuming while it still runs would let it
  commit in the same worktree as the resumed launch (pin `tests/e2e/test_multi_process.py` l. 414-426).
- `took_over` appears in a resume only when the dead holder's lease is taken over (pin `cli.py` l. 3936-3942); its
  `heartbeat_at` is masked by `heartbeat`, its `pid` by `pid`.
- Never `pkill`; every child is stopped by the pid the recorder recorded for it.
