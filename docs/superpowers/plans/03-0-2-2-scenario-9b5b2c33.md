<!-- The spec this plan implements, prepended verbatim. The plan starts at the next horizontal rule. -->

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

---

# 03.0.2.2 Milestone runs and resume, recorded: Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Record seven command-level scenarios (the `milestone_*`, `resume_*` and `parallel_*` families) against the pinned `am`, and map all 12 tests of `am`'s three e2e files (milestone run, milestone resume, parallel milestone) in `tests/scenario/TEST_MAP.md`.

**Architecture:** The stand-in `claude` gains a targeted hold (`FAKE_CLAUDE_HOLD_AT`): one card held in one phase, or two cards held in two phases. This lets a scenario stop a lane at a fixed point from outside `am`. A new `lanes.py` rewrites a recording whose lanes ran at once into an order-free *lane form*. The orders `am` does fix are kept as named boolean *properties*, worked out from the raw times before masking. A new `lane-time` mask hides the times in such a recording. `drive.py` gains `Holds`, `kill_am`, `launches_by_card` and `milestone_args`. There are three new family modules, each with a case table and a check, and each is registered in `recorder.py`. The recordings are made only by the record command against the pin.

**Tech Stack:** Python 3.13, pytest, the standard library; `git`, `brd` and `uv` on `PATH`; the pinned `am` at `/home/mtts/Code/agent-manager-pin` (`74cc2a0`), run only as `uv run --project <pin> am ...`.

**Spec:** `docs/superpowers/specs/03-0-2-2-scenario-9b5b2c33.md` (prepended above). Its parent spec is `docs/superpowers/specs/03-0-2-1-scenario-card-33721e47.md`. Read `tests/scenario/README.md` before you start.

## Global Constraints

- No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...`.
- Everything new lives under `tests/scenario/`. `recording.py`, `sandbox.py`, the existing recordings, `pyproject.toml`, the profile, guards and CI do not change. Do not edit the pin checkout.
- `uv run pytest tests/scenario -q` passes without `am` and without `UNLIT_PIN_AM`, with no skips and no xfails.
- Run `uv run xarch where tests/scenario/<file>` before creating each new file. It must say kind `support` (or `test` for `test_*.py`), scenario tier, `test code: from tests/scenario/ only`.
- No `#` comments in code. Docstrings say the contract only. Line length is 140 (`ruff.toml`). Imports are absolute (`from tests.scenario...`).
- Some lines in this plan's code blocks run past 140 characters. When `ruff check` reports `E501`, wrap the line (break the call or the literal over several lines) without changing what it does. When it reports `I001`, run `uv run ruff check --fix tests/scenario`. Neither is a reason to change a test's meaning.
- Masks are named and narrow. A recording never hides a real difference behind a placeholder. Never drop a field that holds a real difference to make two passes agree.
- A scenario is recorded only if it passes against `am`. When one cannot pass, its map row becomes `not recorded` with an entry in `NOT_RECORDED.md`, and the commit says why. Its checks are never weakened.
- Never run `pkill`, `killall` or `kill` by pattern. Signal only a pid the recorder started and recorded (`stop_group(process.pid)`). The kill of `am` is `SIGKILL` (`stop_group`), never `SIGTERM`.
- The two killed runs (`milestone_card_killed_in_plan`, `resume_killed_milestone`) pass `--isolation none` on their first `am run` only. `am resume` gets no `--isolation`. No other case passes the option.
- The prefix is `m3` and the verify command is `git rev-parse --verify HEAD` (`drive.VERIFY`).
- Record with: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder <names>`. It must exit 0, and every run of it writes two identical passes.
- The gates before every commit: `uv run pytest tests/scenario -q`, `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` (no new `enforcement` finding).

## Deviations from the spec's wording, decided here

- `kill_am(process, args)` takes the `args` it was started with, as `finish_am(process, args)` does. A command entry needs its `argv`, and `Popen.args` holds `uv run --project ...`, not the `am` arguments.
- `order_properties(status_data, events_data, blockers)` takes no `story_order`: none of the four properties depends on the order of the lanes. `blockers` is keyed by story **card id**, with blocker card ids as values. A pure function holds no names, so the family maps names through `cards` before it calls.
- The three family modules share helpers (the case shape, `planned_branch`, `sides`, `checked`, the check readers). They live as public names in `milestone_run.py`, the first family, and the other two import them from there. `story_run.build_board`, `TITLES`, `PREFIX`, `INTEGRATION_BRANCH` and `branch_of` are reused from `story_run.py` unchanged.
- Each family task adds its own `TEST_MAP.md` section, `AM_TESTS` entry and registry line, so the suite stays green after every task. The README's family table and the "Order between processes" section are written in the last task.

## Review Focus

1. **A hold set but never reached**, because the scenario raised before `am` got there. The expected behaviour: `release_all()` in the `finally` writes every `.release` file anyway, so no stand-in started later waits out its 120 s bound. Pinned in Task 3 (`test_release_all_releases_pairs_never_held`).
2. **A lane-form body whose `am events` read was refused** (`envelope` null, or `ok: false`). The expected behaviour: `lane_form` reorders `runs[i].events` and leaves the refused read untouched, without raising. Pinned in Task 2 (`test_lane_form_leaves_a_refused_events_read_alone`).
3. **A detached worktree (`branch` null)** among the linked worktrees. The expected behaviour: the lane form sorts it first among the linked worktrees, with no `TypeError` from comparing `None` with a string. Pinned in Task 2 (inside `test_lane_form_orders_git_logs_by_graph_and_worktrees_by_branch`).
4. **A parked or escalated run's status**, where a phase lacks `started_at` or `ended_at`, or a subtask has no phases. The expected behaviour: every property comparison with a missing side is skipped, so the property stays true. Pinned in Task 2 (`test_order_properties_skip_a_missing_side`).
5. **`FAKE_CLAUDE_HOLD_AT` written with a space after the comma** (`a:plan, b:implement`). The expected behaviour: the stand-in refuses it and names the variable. A typo must never silently hold nothing. Pinned in Task 1 (a row of `test_targeted_hold_refusals`).

---

### Task 1: Targeted holds in the stand-in

**Files:**
- Modify: `tests/scenario/fake_claude.py`. Update the module docstring at l. 8-10. Add `HOLD_AT_ENV`, `HOLD_AT_TIMEOUT`, `hold_pairs` and `hold_at` after `RELEASE_SUFFIX` (l. 339). Change only the start of `hold` (l. 352-383).
- Test: `tests/scenario/test_fake_claude.py`. Append after `test_the_fake_process_holds_before_it_implements` (ends l. 940).

**Interfaces:**
- Consumes: `fake_claude.HOLD_DIR_ENV`, `HOLD_PHASE_ENV`, `HOLD_PHASES`, `HOLD_SUFFIX`, `RELEASE_SUFFIX`, `RENDEZVOUS_POLL`, `short_id`, `FakeClaudeError`.
- Produces: `fake_claude.HOLD_AT_ENV = "FAKE_CLAUDE_HOLD_AT"`, `fake_claude.HOLD_AT_TIMEOUT = 120.0`, `fake_claude.hold_pairs() -> set[tuple[str, str]] | None`, `fake_claude.hold_at(phase, result_path) -> None`. A targeted hold writes `<dir>/<short>.<phase>.held` (holding the pid) and waits for `<dir>/<short>.<phase>.release`. Task 3's `drive.Holds` writes and reads exactly these names.

- [ ] **Step 1: Write the failing tests**

Append to `tests/scenario/test_fake_claude.py`, after `test_the_fake_process_holds_before_it_implements`:

```python
OTHER_CARD = "89abcdef-0123-4567-89ab-cdef01234567"
"""A second card id, so a pair naming `HOLD_CARD` can be shown not to hold it."""

OTHER_SHORT = "89abcdef"
"""`OTHER_CARD`'s short id, written out."""

PLAN_SCHEMA = {
    "properties": {
        "path": {"type": "string"},
        "self_reviewed": {"type": "boolean"},
        "note": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    },
    "type": "object",
}
"""The plan result's shape, written out."""


def _arm_targeted(monkeypatch, tmp_path, value):
    """Point a targeted hold at `<tmp>/hold` with `FAKE_CLAUDE_HOLD_AT=value`; the untargeted phase is unset."""
    folder = tmp_path / "hold"
    monkeypatch.setenv(fake_claude.HOLD_DIR_ENV, str(folder))
    monkeypatch.delenv(fake_claude.HOLD_PHASE_ENV, raising=False)
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, value)
    return folder


def _wait_for(path, timeout=30.0):
    """Whether `path` appeared within `timeout` seconds."""
    deadline = time.monotonic() + timeout
    while not path.exists() and time.monotonic() < deadline:
        time.sleep(0.01)
    return path.exists()


def _start_fake(prompt_path, cwd):
    return subprocess.Popen(
        [
            sys.executable,
            str(Path(fake_claude.__file__)),
            "--model",
            "sonnet",
            "--dangerously-skip-permissions",
            "-p",
            f"Read {prompt_path} and follow the instructions in it exactly. It is your complete brief for this task.",
        ],
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def test_the_targeted_hold_names_are_pinned():
    assert fake_claude.HOLD_AT_ENV == "FAKE_CLAUDE_HOLD_AT"
    assert fake_claude.HOLD_AT_TIMEOUT == 120.0


def test_a_targeted_hold_waits_only_for_its_pair(tmp_path, monkeypatch):
    """The child holds on its own card's plan, with its pid in `<short>.plan.held`, until `.release` is written; an
    explore of that card and a plan of another card pass straight through."""
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan")
    result_path = _hold_result_path(tmp_path, "plan")
    result_path.parent.mkdir(parents=True)
    workdir = tmp_path / "workdir"
    workdir.mkdir()
    prompt_path = _brief(tmp_path, "plan", "planner", f"\n## plan_path\n{PLAN_RELATIVE}\n", PLAN_SCHEMA, result_path)
    process = _start_fake(prompt_path, workdir)
    try:
        reached = _wait_for(folder / f"{HOLD_SHORT}.plan.held")
        held_pid = int((folder / f"{HOLD_SHORT}.plan.held").read_text(encoding="utf-8")) if reached else None
        time.sleep(0.3)
        still_waiting = process.poll() is None and not result_path.exists()
        (folder / f"{HOLD_SHORT}.plan.release").write_text("", encoding="utf-8")
        _, stderr = process.communicate(timeout=30)
    finally:
        if process.poll() is None:
            process.kill()
            process.communicate()

    assert held_pid == process.pid
    assert still_waiting
    assert process.returncode == 0, stderr
    assert json.loads(result_path.read_text(encoding="utf-8"))["path"] == PLAN_RELATIVE

    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 0.2)
    fake_claude.hold("explore", _hold_result_path(tmp_path, "explore"))
    fake_claude.hold("plan", tmp_path / "runs" / "r1" / OTHER_CARD / "plan.1" / "result.json")

    assert sorted(path.name for path in folder.iterdir()) == [f"{HOLD_SHORT}.plan.held", f"{HOLD_SHORT}.plan.release"]


def test_two_targeted_holds_in_two_phases(tmp_path, monkeypatch):
    """`<a>:plan,<b>:implement` holds each card at its own phase; releasing one lets only that one go."""
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan,{OTHER_SHORT}:implement")
    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 30.0)
    plan = threading.Thread(target=fake_claude.hold, args=("plan", _hold_result_path(tmp_path, "plan")))
    implement = threading.Thread(
        target=fake_claude.hold, args=("implement", tmp_path / "runs" / "r1" / OTHER_CARD / "implement.1" / "result.json")
    )
    plan.start()
    implement.start()
    try:
        both_held = _wait_for(folder / f"{HOLD_SHORT}.plan.held") and _wait_for(folder / f"{OTHER_SHORT}.implement.held")
        (folder / f"{HOLD_SHORT}.plan.release").write_text("", encoding="utf-8")
        plan.join(timeout=30)
        after_first = (plan.is_alive(), implement.is_alive())
        (folder / f"{OTHER_SHORT}.implement.release").write_text("", encoding="utf-8")
        implement.join(timeout=30)
    finally:
        for name in (f"{HOLD_SHORT}.plan.release", f"{OTHER_SHORT}.implement.release"):
            (folder / name).write_text("", encoding="utf-8")
        plan.join(timeout=30)
        implement.join(timeout=30)

    assert both_held
    assert after_first == (False, True)
    assert not implement.is_alive()


@pytest.mark.parametrize(
    "hold_at, hold_dir, hold_phase",
    [
        pytest.param("0123abcd-plan", True, None, id="a pair without a colon is refused"),
        pytest.param("0123ABCD:plan", True, None, id="an upper-case short id is refused"),
        pytest.param("0123abcd:planning", True, None, id="an unknown phase is refused"),
        pytest.param("0123abcd:plan, 89abcdef:implement", True, None, id="a space after the comma is refused"),
        pytest.param("0123abcd:plan", False, None, id="a targeted hold without a hold folder is refused"),
        pytest.param("0123abcd:plan", True, "plan", id="a targeted hold beside the untargeted phase is refused"),
    ],
)
def test_targeted_hold_refusals(tmp_path, monkeypatch, hold_at, hold_dir, hold_phase):
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, hold_at)
    if hold_dir:
        monkeypatch.setenv(fake_claude.HOLD_DIR_ENV, str(tmp_path / "hold"))
    else:
        monkeypatch.delenv(fake_claude.HOLD_DIR_ENV, raising=False)
    if hold_phase:
        monkeypatch.setenv(fake_claude.HOLD_PHASE_ENV, hold_phase)
    else:
        monkeypatch.delenv(fake_claude.HOLD_PHASE_ENV, raising=False)
    attempt = tmp_path / "runs" / "r1" / HOLD_CARD / "validate_spec.1"
    attempt.mkdir(parents=True)
    result_path = attempt / "result.json"
    prompt_path = _brief(tmp_path, "validate_spec", "spec_critic", "\n## spec_path\nx.md\n", CRITIC_SCHEMA, result_path)

    completed = _run_fake(prompt_path, tmp_path)

    assert completed.returncode == 1
    assert fake_claude.HOLD_AT_ENV in completed.stderr
    assert repr(hold_at) in completed.stderr
    assert not result_path.exists()


def test_an_unreleased_targeted_hold_times_out_naming_the_pair(tmp_path, monkeypatch):
    folder = _arm_targeted(monkeypatch, tmp_path, f"{HOLD_SHORT}:plan")
    monkeypatch.setattr(fake_claude, "HOLD_AT_TIMEOUT", 0.2)

    with pytest.raises(fake_claude.FakeClaudeError) as caught:
        fake_claude.hold("plan", _hold_result_path(tmp_path, "plan"))

    release = folder / f"{HOLD_SHORT}.plan.release"
    assert str(caught.value) == f"hold at {HOLD_SHORT}:plan timed out after 0.2s: {release} was never written"


def test_the_untargeted_hold_is_unchanged(tmp_path, monkeypatch):
    """With `FAKE_CLAUDE_HOLD_AT` empty the old hold runs, under its old names `<short>.held` and `<short>.release`."""
    folder = _arm_hold(monkeypatch, tmp_path)
    monkeypatch.setenv(fake_claude.HOLD_AT_ENV, "")
    folder.mkdir()
    (folder / f"{HOLD_SHORT}.release").write_text("", encoding="utf-8")
    monkeypatch.setattr(fake_claude, "RENDEZVOUS_TIMEOUT", 0.2)

    fake_claude.hold("implement", _hold_result_path(tmp_path))

    assert sorted(path.name for path in folder.iterdir()) == [f"{HOLD_SHORT}.held", f"{HOLD_SHORT}.release"]
```

- [ ] **Step 2: Run the tests to see them fail**

Run: `uv run pytest tests/scenario/test_fake_claude.py -q -k "targeted or untargeted"`
Expected: FAIL. Collection succeeds, and the tests fail with `AttributeError: module 'tests.scenario.fake_claude' has no attribute 'HOLD_AT_ENV'` (the refusal rows fail on `returncode == 1`, since the stand-in ignores the variable).

- [ ] **Step 3: Implement the targeted hold**

In `tests/scenario/fake_claude.py`, change the module docstring's second paragraph so its list reads:

```python
Switches that are never in the brief change what it does: the marker files `REVIEW_FAIL_MARKER`,
`IMPLEMENT_EDITS_MARKER` and `PKILL_MARKER` in the repository's git common dir, and the environment variables
`RESOLVER_ENV`, `RENDEZVOUS_DIR_ENV` with `RENDEZVOUS_COUNT_ENV`, `HOLD_DIR_ENV` with `HOLD_PHASE_ENV` or with
`HOLD_AT_ENV` (a targeted hold), `USAGE_LIMIT_ENV` and `CRITIC_BLOCKS_ENV`. The resolve phase learns the tip and the
conflicting files from the brief's `## merge_tip` and `## conflict_files` and nowhere else.
```

Right after `RELEASE_SUFFIX = ".release"` (and before `_HEX32`), add:

```python
HOLD_AT_ENV = "FAKE_CLAUDE_HOLD_AT"
"""Test scaffolding, never in a brief: which card holds in which phase.

A comma-separated list of `<short id>:<phase>` pairs, the short id the first
eight hex of a card id in lower case and the phase one of `HOLD_PHASES`. Unset
or empty means no targeted hold. Set, it needs `HOLD_DIR_ENV`, may not be set
with `HOLD_PHASE_ENV`, and turns the untargeted hold off. A launch whose own
card and phase form a listed pair writes `<dir>/<short id>.<phase>.held`
holding its pid, then waits for `<dir>/<short id>.<phase>.release`."""

HOLD_AT_TIMEOUT = 120.0
"""Seconds a targeted hold waits for its release before failing. Read at call time, so a test can patch it."""

_HOLD_SHORT = re.compile(r"^[0-9a-f]{8}$")
```

Add these two functions right after `short_id` (before `hold`):

```python
def hold_pairs():
    """The `(short id, phase)` pairs `HOLD_AT_ENV` lists, or `None` when it is unset or empty.

    A malformed pair, `HOLD_DIR_ENV` unset, or `HOLD_PHASE_ENV` set beside it
    stops the fake, naming the variable and its value.
    """
    raw = os.environ.get(HOLD_AT_ENV, "")
    if raw == "":
        return None
    if not os.environ.get(HOLD_DIR_ENV):
        raise FakeClaudeError(f"{HOLD_AT_ENV} is {raw!r} but {HOLD_DIR_ENV} is not set: a targeted hold needs its folder")
    if os.environ.get(HOLD_PHASE_ENV):
        raise FakeClaudeError(
            f"{HOLD_AT_ENV} is {raw!r} and {HOLD_PHASE_ENV} is {os.environ[HOLD_PHASE_ENV]!r}: set one or the other"
        )
    pairs = set()
    for item in raw.split(","):
        short, _, phase = item.partition(":")
        if not _HOLD_SHORT.match(short) or phase not in HOLD_PHASES:
            raise FakeClaudeError(
                f"{HOLD_AT_ENV} is {raw!r}: {item!r} is not <8 lower-case hex>:<phase>, the phase one of {list(HOLD_PHASES)}"
            )
        pairs.add((short, phase))
    return pairs


def hold_at(phase, result_path):
    """Hold this launch when its own card and `phase` form a pair of `HOLD_AT_ENV`; a no-op otherwise.

    The pairs are checked on every launch, so a typo stops the fake instead of
    silently holding nothing. The marker is written to a temp name and renamed
    into place, so a test that sees `.held` always reads a whole pid.
    """
    pairs = hold_pairs()
    if not pairs or phase not in {listed for _short, listed in pairs}:
        return
    card = short_id(Path(result_path).parents[1].name)
    if (card, phase) not in pairs:
        return
    folder = Path(os.environ[HOLD_DIR_ENV])
    folder.mkdir(parents=True, exist_ok=True)
    name = f"{card}.{phase}"
    staging = folder / f".{name}{HOLD_SUFFIX}.tmp"
    staging.write_text(f"{os.getpid()}\n", encoding="utf-8")
    os.replace(staging, folder / f"{name}{HOLD_SUFFIX}")
    release = folder / f"{name}{RELEASE_SUFFIX}"
    deadline = time.monotonic() + HOLD_AT_TIMEOUT
    while not release.exists():
        if time.monotonic() >= deadline:
            raise FakeClaudeError(f"hold at {card}:{phase} timed out after {HOLD_AT_TIMEOUT}s: {release} was never written")
        time.sleep(RENDEZVOUS_POLL)
```

Change the start of `hold` to this. The docstring gains its first paragraph's last sentence, and the first three lines of the body are new. Everything from `directory = os.environ.get(HOLD_DIR_ENV)` down stays exactly as it is:

```python
def hold(phase, result_path):
    """Announce this card's `phase` and wait for its release. A no-op unless armed.

    With `HOLD_AT_ENV` set, the targeted hold (`hold_at`) decides alone and the
    untargeted one is off. The marker is written to a temp name and renamed
    into place, so a test that sees `.held` always reads a whole pid.
    """
    if os.environ.get(HOLD_AT_ENV, ""):
        hold_at(phase, result_path)
        return
    directory = os.environ.get(HOLD_DIR_ENV)
```

`main` does not change: it already calls `hold(phase, result_path)` after the usage-limit check and before any work.

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/scenario/test_fake_claude.py -q`
Expected: PASS, every test including the existing hold tests (the untargeted hold is unchanged).

- [ ] **Step 5: Run the gates**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict && uv run pytest tests/scenario -q`
Expected: no violation; all pass. The recordings did not change, since the stand-in behaves as before when `FAKE_CLAUDE_HOLD_AT` is unset.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/fake_claude.py tests/scenario/test_fake_claude.py
git commit -m "test: the stand-in's targeted hold, one card in one phase or two cards in two phases"
```

---

### Task 2: The lane form, the order properties and the `lane-time` mask

**Files:**
- Create: `tests/scenario/lanes.py` (run `uv run xarch where tests/scenario/lanes.py` first)
- Create: `tests/scenario/test_lanes.py` (run `uv run xarch where tests/scenario/test_lanes.py` first)
- Modify: `tests/scenario/masking.py`. Add `LANE_ORDER`, add a `Mask("lane-time", ...)` right after `heartbeat` in `MASKS` (l. 29-45), and add `_lane_times` and a branch in `_stages` (l. 119-145).
- Modify: `tests/scenario/test_masking.py`. Update `test_the_readme_lists_every_mask` (l. 332-352) and add two tests.
- Modify: `tests/scenario/README.md`. Add a masks table row and a "why" bullet.

**Interfaces:**
- Consumes: nothing from earlier tasks.
- Produces:
  - `masking.LANE_ORDER = "lanes"`: the value of `observed["order"]` in a lane-form body.
  - `lanes.LANE_PROPERTIES = ("events_strictly_increasing", "phases_in_order", "subtasks_in_order", "stories_after_blockers")`
  - `lanes.lane_events(events: list[dict], story_order: Sequence[str]) -> list[dict]`
  - `lanes.graph_order(commits: list[dict], tip: str | None) -> list[dict]`
  - `lanes.lane_form(body: dict, story_order: Sequence[str]) -> dict` (returns a new dict; `body` is not changed)
  - `lanes.order_properties(status_data: dict, events_data: dict, blockers: Mapping[str, Sequence[str]]) -> dict[str, bool]`
  - `lanes.story_span(status_data: dict, story: str) -> tuple[datetime | None, datetime | None]`
  - `lanes.phase_interval(status_data: dict, card: str, phase: str) -> tuple[datetime | None, datetime | None]`

- [ ] **Step 1: Write the failing tests for the lane form and the properties**

Run `uv run xarch where tests/scenario/test_lanes.py` and check it says `test, scenario tier`. Then create `tests/scenario/test_lanes.py`:

```python
"""The lane form and the order properties on hand-built values: no `am`, no sandbox."""

import pytest

from tests.scenario.lanes import LANE_PROPERTIES, graph_order, lane_form, order_properties, phase_interval, story_span
from tests.scenario.recording import problems

A = "0aaaaaaa-0000-4000-8000-00000000000a"
B = "0bbbbbbb-0000-4000-8000-00000000000b"
C = "0ccccccc-0000-4000-8000-00000000000c"
RUN = "20261130T120000Z-0aaaaaaa"
SHA = {name: f"{index:040x}" for index, name in enumerate(("m0", "m1", "x1", "y1", "merge"), start=1)}

ORDER_ONE = [(None, "lease_acquired"), (None, "run_upsert"), (A, "phase_upsert"), (B, "phase_upsert"), (A, "attempt_upsert"),
             (B, "attempt_upsert"), (None, "run_upsert")]
"""A run's events by (story, kind), lanes A and B interleaved one way."""

ORDER_TWO = [(None, "lease_acquired"), (None, "run_upsert"), (B, "phase_upsert"), (A, "phase_upsert"), (B, "attempt_upsert"),
             (A, "attempt_upsert"), (None, "run_upsert")]
"""The same events, the lanes interleaved the other way."""


def _events(order):
    return [
        {"seq": index + 1, "gseq": 40 + index, "event": kind, "story": story, "card": None, "phase": None, "attempt": None}
        for index, (story, kind) in enumerate(order)
    ]


def _full(events):
    return [{**event, "payload": {"kind": event["event"], "story": event["story"]}, "run_id": RUN, "ts": "2026-11-30T12:00:00+00:00"}
            for event in events]


def _entry(argv, data):
    return {"argv": argv, "exit_code": 0, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _commit(name, parents):
    return {"sha": SHA[name], "parents": [SHA[parent] for parent in parents], "subject": name, "body": ""}


def _git_state(log_order):
    log = [_commit(name, parents) for name, parents in log_order]
    worktrees = [
        {"path": "/w/project", "head": SHA["m1"], "branch": "main"},
        {"path": "/w/z", "head": SHA["y1"], "branch": "m3/y"},
        {"path": "/w/detached", "head": SHA["m1"], "branch": None},
        {"path": "/w/a", "head": SHA["x1"], "branch": "m3/x"},
    ]
    return {"branches": {"main": SHA["m1"], "m3-integrate": SHA["merge"]}, "log": {"m3-integrate": log}, "contains": {},
            "worktrees": worktrees, "status": ""}


DATE_ORDER_ONE = [("merge", ["x1", "y1"]), ("y1", ["m1"]), ("x1", ["m1"]), ("m1", ["m0"]), ("m0", [])]
DATE_ORDER_TWO = [("merge", ["x1", "y1"]), ("x1", ["m1"]), ("y1", ["m1"]), ("m1", ["m0"]), ("m0", [])]


def _body(order, log_order=DATE_ORDER_ONE):
    events = _events(order)
    return {
        "cards": {"A": A, "B": B},
        "commands": [_entry(["run", "--milestone", A], {"run_id": RUN})],
        "streams": [],
        "runs": [
            {
                "run": RUN,
                "events": events,
                "final_status": {"run": "done", "stories": []},
                "reads": {"status": _entry(["status", RUN], {}), "events": _entry(["events", RUN], {"events": _full(events), "head": 46}),
                          "logs": []},
            }
        ],
        "listing": _entry(["runs"], {"runs": []}),
        "board": {"before": [], "after": [], "changes": []},
        "git": {"before": _git_state(log_order), "after": _git_state(log_order), "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": []},
    }


def test_lane_form_sorts_events_by_lane_and_keeps_each_lane_s_order():
    one, two = lane_form(_body(ORDER_ONE), [A, B]), lane_form(_body(ORDER_TWO), [A, B])

    assert one["runs"] == two["runs"]
    events = one["runs"][0]["events"]
    assert [(event["story"], event["event"]) for event in events] == [
        (None, "lease_acquired"), (None, "run_upsert"), (None, "run_upsert"),
        (A, "phase_upsert"), (A, "attempt_upsert"), (B, "phase_upsert"), (B, "attempt_upsert"),
    ]
    assert [event["seq"] for event in events] == [1, 2, 3, 4, 5, 6, 7]
    assert [event["gseq"] for event in events] == [40, 41, 42, 43, 44, 45, 46]
    read = one["runs"][0]["reads"]["events"]["envelope"]["data"]["events"]
    assert [{key: event[key] for key in events[0]} for event in read] == events


def test_lane_form_puts_a_story_outside_the_order_last():
    order = [(None, "run_upsert"), (C, "phase_upsert"), (A, "phase_upsert"), (B, "phase_upsert")]

    events = lane_form(_body(order), [A, B])["runs"][0]["events"]

    assert [event["story"] for event in events] == [None, A, B, C]


def test_lane_form_orders_git_logs_by_graph_and_worktrees_by_branch():
    one, two = lane_form(_body(ORDER_ONE, DATE_ORDER_ONE), [A, B]), lane_form(_body(ORDER_ONE, DATE_ORDER_TWO), [A, B])

    for side in ("before", "after"):
        assert one["git"][side] == two["git"][side]
        assert [commit["subject"] for commit in one["git"][side]["log"]["m3-integrate"]] == ["merge", "x1", "m1", "m0", "y1"]
        assert [worktree["path"] for worktree in one["git"][side]["worktrees"]] == ["/w/project", "/w/detached", "/w/a", "/w/z"]


def test_graph_order_keeps_a_commit_the_tip_does_not_reach():
    commits = [_commit("m1", ["m0"]), _commit("m0", []), _commit("x1", ["m1"])]

    assert [commit["subject"] for commit in graph_order(commits, SHA["m1"])] == ["m1", "m0", "x1"]


def _leaves(value, path=""):
    """Every leaf of `value` as `(path, leaf)`, a list item's path ending in `[]`, so a reordered list keeps its paths."""
    if isinstance(value, dict):
        for key, item in value.items():
            yield from _leaves(item, f"{path}.{key}")
    elif isinstance(value, list):
        for item in value:
            yield from _leaves(item, f"{path}[]")
    else:
        yield path, value


def test_lane_form_keeps_every_key_and_marks_the_body():
    body = _body(ORDER_TWO, DATE_ORDER_ONE)

    formed = lane_form(body, [A, B])

    assert body["observed"] == {"launches": []}
    assert formed["observed"] == {"launches": [], "order": "lanes"}
    before, after = list(_leaves(body)), list(_leaves(formed))
    assert {path for path, _ in after} - {path for path, _ in before} == {".observed.order"}
    assert {path for path, _ in before} - {path for path, _ in after} == set()
    assert sorted(map(repr, before)) == sorted(repr(leaf) for leaf in after if leaf[0] != ".observed.order")
    stamped = {**formed, "format": 2, "scenario": "x", "am": {"commit": "74cc2a0" + "0" * 33}}
    assert problems(stamped, "x") == []


@pytest.mark.parametrize(
    "envelope",
    [
        pytest.param(None, id="a read with no envelope is left alone"),
        pytest.param({"ok": False, "error": {"type": "E", "message": "m"}}, id="a refused read is left alone"),
    ],
)
def test_lane_form_leaves_a_refused_events_read_alone(envelope):
    body = _body(ORDER_TWO)
    body["runs"][0]["reads"]["events"]["envelope"] = envelope

    formed = lane_form(body, [A, B])

    assert formed["runs"][0]["reads"]["events"]["envelope"] == envelope
    assert [event["story"] for event in formed["runs"][0]["events"]][-4:] == [A, A, B, B]


def _t(second):
    return f"2026-11-30 12:00:{second:02d}.000000+00:00"


def _phase(start, end):
    return {"name": "p", "started_at": None if start is None else _t(start), "ended_at": None if end is None else _t(end)}


def _status(a1=((0, 1), (1, 2)), a2=((3, 4),), b1=((5, 6),)):
    def node(card, spans):
        return {"card_id": card, "phases": [_phase(start, end) for start, end in spans]}

    return {
        "stories": [
            {"card_id": A, "subtasks": [node("a1", a1), node("a2", a2)]},
            {"card_id": B, "subtasks": [node("b1", b1)]},
        ]
    }


def _event_data(gseqs=(1, 2, 3)):
    return {"events": [{"seq": index + 1, "gseq": gseq} for index, gseq in enumerate(gseqs)]}


@pytest.mark.parametrize(
    "status, events, broken",
    [
        pytest.param(_status(), _event_data(), None, id="a well-ordered run holds every property"),
        pytest.param(_status(), _event_data((1, 3, 3)), "events_strictly_increasing", id="a repeated gseq breaks the events"),
        pytest.param(_status(a1=((0, 2), (1, 3))), _event_data(), "phases_in_order", id="a phase started before the last ended"),
        pytest.param(_status(a2=((1, 4),)), _event_data(), "subtasks_in_order", id="a subtask started before the last ended"),
        pytest.param(_status(b1=((3, 6),)), _event_data(), "stories_after_blockers", id="a story started before its blocker ended"),
    ],
)
def test_order_properties(status, events, broken):
    properties = order_properties(status, events, {B: [A]})

    assert list(properties) == list(LANE_PROPERTIES)
    assert [name for name, held in properties.items() if not held] == ([] if broken is None else [broken])


def test_order_properties_skip_a_missing_side():
    """A parked or escalated run: a phase never started or never ended, and a subtask with no phases at all."""
    status = _status(a1=((0, None), (None, None)), a2=(), b1=((None, 6),))

    assert set(order_properties(status, _event_data(), {B: [A]}).values()) == {True}


def test_story_span_and_phase_interval_read_raw_times():
    status = _status()
    status["stories"][0]["subtasks"][0]["phases"][1]["name"] = "implement"

    start, end = story_span(status, A)
    assert (start.second, end.second) == (0, 4)
    first, last = phase_interval(status, "a1", "implement")
    assert (first.second, last.second) == (1, 2)
    assert phase_interval(status, "a1", "review") == (None, None)
    assert story_span(status, C) == (None, None)
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_lanes.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.scenario.lanes'`.

- [ ] **Step 3: Add `LANE_ORDER` and write `lanes.py`**

In `tests/scenario/masking.py`, right after the `MaskError` class, add:

```python
LANE_ORDER = "lanes"
"""The value of `observed.order` in a body recorded in the lane form (`lanes.lane_form`)."""
```

Run `uv run xarch where tests/scenario/lanes.py` and check it says `support, scenario tier`. Then create `tests/scenario/lanes.py`:

```python
"""The lane form of a recording whose lanes ran at once, and the orders `am` does fix, kept as named properties.

A lane is one story of a milestone run; the run's own events (`story` null: leases, `run_upsert`) form lane 0. Within
a lane `am` fixes the order; between lanes it does not. `lane_form` rewrites a whole format-2 body, before masking, so
it no longer depends on the order between lanes. `order_properties` names every order `am` does fix, computed from one
run's raw `am status` and `am events` data. Both are pure functions of their arguments.
"""

import copy
from collections.abc import Mapping, Sequence
from datetime import UTC, datetime

from tests.scenario.masking import LANE_ORDER

LANE_PROPERTIES = ("events_strictly_increasing", "phases_in_order", "subtasks_in_order", "stories_after_blockers")
"""The order properties every lane-form run holds, each true in a passing recording."""


def _ranks(events: list[dict], story_order: Sequence[str]) -> dict:
    ranks: dict = {None: 0}
    for story in story_order:
        ranks.setdefault(story, len(ranks))
    for event in events:
        ranks.setdefault(event["story"], len(ranks))
    return ranks


def lane_events(events: list[dict], story_order: Sequence[str]) -> list[dict]:
    """`events` stably sorted by lane (lane 0, then `story_order`, then other stories in first-appearance order), each
    lane keeping its own order; `seq` renumbered 1..n and `gseq` the k-th smallest raw `gseq` for the k-th event."""
    ranks = _ranks(events, story_order)
    order = sorted(range(len(events)), key=lambda index: ranks[events[index]["story"]])
    gseqs = sorted(event["gseq"] for event in events)
    return [{**events[index], "seq": position + 1, "gseq": gseqs[position]} for position, index in enumerate(order)]


def graph_order(commits: list[dict], tip: str | None) -> list[dict]:
    """`commits` in pre-order depth first from `tip`, a commit's first parent before its second, each commit once; any
    commit the tip does not reach follows, in its given order."""
    by_sha = {commit["sha"]: commit for commit in commits}
    ordered: list[dict] = []
    seen: set[str] = set()
    stack = [] if tip is None else [tip]
    while stack:
        sha = stack.pop()
        if sha in seen or sha not in by_sha:
            continue
        seen.add(sha)
        ordered.append(by_sha[sha])
        stack.extend(reversed(by_sha[sha]["parents"]))
    return ordered + [commit for commit in commits if commit["sha"] not in seen]


def _form_git_state(state: dict) -> None:
    branches = state.get("branches") or {}
    state["log"] = {
        name: graph_order(commits, branches.get(name, commits[0]["sha"] if commits else None)) for name, commits in state["log"].items()
    }
    worktrees = state["worktrees"]
    state["worktrees"] = worktrees[:1] + sorted(worktrees[1:], key=lambda tree: (tree["branch"] or "", tree["path"] or ""))


def lane_form(body: dict, story_order: Sequence[str]) -> dict:
    """A copy of `body` that no longer depends on the order between lanes, marked `observed.order == LANE_ORDER`.

    Each run's `events` and its `am events` read (when it answered ok) are sorted by lane (`lane_events`); each git
    log is in graph order from its branch's tip; the linked worktrees follow the main one sorted by branch, then path.
    Nothing is dropped: every key keeps its values, only reordered or renumbered.
    """
    formed = copy.deepcopy(body)
    for run in formed.get("runs") or []:
        run["events"] = lane_events(run["events"], story_order)
        envelope = run["reads"]["events"]["envelope"]
        data = envelope.get("data") if isinstance(envelope, dict) and envelope.get("ok") is True else None
        if isinstance(data, dict) and isinstance(data.get("events"), list):
            data["events"] = lane_events(data["events"], story_order)
    for side in ("before", "after"):
        state = (formed.get("git") or {}).get(side)
        if isinstance(state, dict):
            _form_git_state(state)
    formed.setdefault("observed", {})["order"] = LANE_ORDER
    return formed


def _instant(text: str | None) -> datetime | None:
    if not text:
        return None
    moment = datetime.fromisoformat(text)
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _bounds(phases: list[dict]) -> tuple[datetime | None, datetime | None]:
    starts = [moment for moment in (_instant(phase.get("started_at")) for phase in phases) if moment is not None]
    ends = [moment for moment in (_instant(phase.get("ended_at")) for phase in phases) if moment is not None]
    return (min(starts) if starts else None, max(ends) if ends else None)


def _no_earlier(later: datetime | None, earlier: datetime | None) -> bool:
    return later is None or earlier is None or later >= earlier


def _increasing(values: list) -> bool:
    return all(later > earlier for earlier, later in zip(values, values[1:], strict=False))


def story_span(status_data: dict, story: str) -> tuple[datetime | None, datetime | None]:
    """The earliest phase start and the latest phase end across `story`'s subtasks in `am status`; None where none."""
    phases = [phase for node in next((s["subtasks"] for s in status_data.get("stories") or [] if s["card_id"] == story), [])
              for phase in node["phases"]]
    return _bounds(phases)


def phase_interval(status_data: dict, card: str, phase: str) -> tuple[datetime | None, datetime | None]:
    """The start and end of subtask `card`'s phase `phase` in `am status`; None where it has none."""
    for story in status_data.get("stories") or []:
        for node in story["subtasks"]:
            if node["card_id"] == card:
                for found in node["phases"]:
                    if found["name"] == phase:
                        return _instant(found.get("started_at")), _instant(found.get("ended_at"))
    return None, None


def _phases_in_order(stories: list[dict]) -> bool:
    for story in stories:
        for node in story["subtasks"]:
            ended = None
            for phase in node["phases"]:
                if not _no_earlier(_instant(phase.get("started_at")), ended):
                    return False
                ended = _instant(phase.get("ended_at")) or ended
    return True


def order_properties(status_data: dict, events_data: dict, blockers: Mapping[str, Sequence[str]]) -> dict[str, bool]:
    """`LANE_PROPERTIES` of one run, in that order, from its raw `am status` and `am events` data.

    `blockers` maps a story's card id to its blockers' card ids. A comparison with a missing side (a pending subtask, a
    story with no phases, a phase with no `started_at` or `ended_at`) is skipped, not false.
    """
    events = events_data.get("events") or []
    stories = status_data.get("stories") or []
    spans = {story["card_id"]: story_span(status_data, story["card_id"]) for story in stories}
    return {
        "events_strictly_increasing": _increasing([event["seq"] for event in events]) and _increasing([event["gseq"] for event in events]),
        "phases_in_order": _phases_in_order(stories),
        "subtasks_in_order": all(
            _no_earlier(_bounds(later["phases"])[0], _bounds(earlier["phases"])[1])
            for story in stories
            for earlier, later in zip(story["subtasks"], story["subtasks"][1:], strict=False)
        ),
        "stories_after_blockers": all(
            _no_earlier(spans[story][0], spans[blocker][1])
            for story, names in blockers.items()
            if story in spans
            for blocker in names
            if blocker in spans
        ),
    }
```

- [ ] **Step 4: Run the lane tests to see them pass**

Run: `uv run pytest tests/scenario/test_lanes.py -q`
Expected: PASS.

- [ ] **Step 5: Write the failing mask tests**

In `tests/scenario/test_masking.py`, change the expected list in `test_the_readme_lists_every_mask` so `"lane-time"` comes right after `"heartbeat"`:

```python
    assert [m.name for m in MASKS] == [
        "heartbeat",
        "lane-time",
        "temp-root",
        "run-id",
        "uuid",
        "uuid-short",
        "time",
        "sha",
        "hex32",
        "pid",
        "host",
        "duration",
        "limit-reset-day",
        "limit-reset-clock",
        "limit-away",
        "control-claims",
    ]
```

Append:

```python
def test_lane_time_masks_only_lane_recordings():
    times = {
        "started_at": "2026-11-30T11:58:03+00:00",
        "ended_at": "2026-11-30 11:58:01.250000+00:00",
        "ts": "2026-11-30T11:58:02Z",
    }

    lanes = mask({"times": times, "observed": {"order": "lanes"}}, ROOT)
    plain = mask({"times": times, "observed": {}}, ROOT)

    assert lanes["times"] == {"started_at": "<lane-time:iso-offset>", "ended_at": "<lane-time:space-offset>", "ts": "<lane-time:iso-z>"}
    assert "<time:" not in json.dumps(lanes)
    assert plain["times"] == {"started_at": "<time:3:iso-offset>", "ended_at": "<time:1:space-offset>", "ts": "<time:2:iso-z>"}


def test_a_heartbeat_in_a_lane_recording_is_still_a_heartbeat():
    body = {"lease": {"heartbeat_at": "2026-11-30T11:58:02+00:00", "acquired_at": "2026-11-30T11:58:01+00:00"}, "observed": {"order": "lanes"}}

    assert mask(body, ROOT)["lease"] == {"heartbeat_at": "<heartbeat>", "acquired_at": "<lane-time:iso-offset>"}
```

- [ ] **Step 6: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_masking.py -q -k "lane or readme"`
Expected: FAIL. The readme test fails on the list, and `test_lane_time_masks_only_lane_recordings` fails because `<time:...>` is written where `<lane-time:...>` is expected.

- [ ] **Step 7: Implement the `lane-time` mask**

In `tests/scenario/masking.py`, insert in `MASKS` right after the `heartbeat` entry:

```python
    Mask("lane-time", "<lane-time:FORM>", "in a body whose observed.order is lanes only, an ISO time the time mask would match, unranked"),
```

Add after `_times`:

```python
def _lane_times() -> Callable[[str], str]:
    def placeholder(found: re.Match[str]) -> str:
        return f"<lane-time:{_form(found.group(1), found.group(2))}>"

    return lambda text: TIME.sub(placeholder, text)


def _in_lanes(body: dict) -> bool:
    observed = body.get("observed")
    return isinstance(observed, dict) and observed.get("order") == LANE_ORDER
```

In `_stages`, replace the line `learn(_times(texts))` with:

```python
    learn(_lane_times() if _in_lanes(body) else _times(texts))
```

Update the module docstring's first paragraph to end: `... give the same text. A body in the lane form (observed.order == LANE_ORDER) has its times masked by lane-time, unranked, instead of by time.`

- [ ] **Step 8: Add the README lines**

In `tests/scenario/README.md`, Masking table, add this row right after the `heartbeat` row:

```markdown
| `lane-time` | in a body whose `observed.order` is `"lanes"` only, every ISO time `time` would match, unranked | `<lane-time:FORM>` |
```

Replace the sentence `A value that varies and no mask covers gets a new, narrow, named mask, by a pull request that says why; an existing mask is never widened for it. Why each of the last five exists:` with `A value that varies and no mask covers gets a new, narrow, named mask, by a pull request that says why; an existing mask is never widened for it. Why `heartbeat`, `lane-time` and the last five exist:`. Then add this bullet right after the `heartbeat` bullet:

```markdown
- `lane-time`: `time` numbers instants by rank across the whole recording; when two lanes run at once their instants
  interleave differently on each pass, so every rank after the first cross-lane step would shift. The orders that are
  real are kept as the lane form's properties, computed from the raw times before masking (see Order between
  processes).
```

- [ ] **Step 9: Run the whole scenario suite**

Run: `uv run pytest tests/scenario -q`
Expected: PASS. Every committed recording still masks to the same text, since none has `observed.order`.

- [ ] **Step 10: Run the gates and commit**

Run: `uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: no violation. If `ruff` reports only import sorting (I001), run `uv run ruff check --fix tests/scenario` and run it again.

```bash
git add tests/scenario/lanes.py tests/scenario/test_lanes.py tests/scenario/masking.py tests/scenario/test_masking.py tests/scenario/README.md
git commit -m "test: the lane form and its order properties, and the lane-time mask"
```

---

### Task 3: Driving helpers: `Holds`, `kill_am`, `launches_by_card`, `milestone_args`

**Files:**
- Modify: `tests/scenario/drive.py`. Add imports. Add `Holds` and `milestone_args` after `wait_until` (l. 251-262), `kill_am` after `finish_am` (l. 157-166), and `launches_by_card` after `fake_log` (l. 467-474).
- Test: `tests/scenario/test_drive.py`. Add tests at the end.

**Interfaces:**
- Consumes: `fake_claude.HOLD_AT_ENV`, `HOLD_DIR_ENV`, `HOLD_SUFFIX`, `RELEASE_SUFFIX`, `short_id` (Task 1).
- Produces:
  - `drive.Holds(sandbox: Sandbox, pairs: Sequence[tuple[str, str]])` with `.folder: Path` (`sandbox.base / "holds"`), `.pairs: list[tuple[str, str]]`, `.switches: dict[str, str]`, `.held(card, phase) -> int | None`, `.wait_held(card, phase, timeout=WAIT_TIMEOUT) -> int`, `.release(card, phase) -> None`, `.release_all() -> None`
  - `drive.kill_am(process: subprocess.Popen, args: Sequence[str]) -> dict` (a command entry, `exit_code` -9)
  - `drive.launches_by_card(sandbox: Sandbox, run_id: str, cards: Mapping[str, str]) -> dict[str, list[dict]]`. Keys are sorted; each value is a list of `{"phase", "attempt", "cwd"}` in log order.
  - `drive.milestone_args(sandbox: Sandbox, milestone: str, *options: str) -> tuple[str, ...]`

- [ ] **Step 1: Write the failing tests**

In `tests/scenario/test_drive.py`, add `Holds`, `kill_am`, `launches_by_card` and `milestone_args` to the `from tests.scenario.drive import (...)` list, keeping it sorted. Append:

```python
CARD_A = "0123abcd-4567-89ef-0123-456789abcdef"
CARD_B = "89abcdef-0123-4567-89ab-cdef01234567"


def test_holds_switches_wait_and_release(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    holds = Holds(sandbox, [(CARD_A, "plan"), (CARD_B, "implement")])

    assert holds.switches == {"FAKE_CLAUDE_HOLD_DIR": str(sandbox.base / "holds"), "FAKE_CLAUDE_HOLD_AT": "0123abcd:plan,89abcdef:implement"}
    assert holds.folder.is_dir()
    assert holds.held(CARD_A, "plan") is None
    (holds.folder / "0123abcd.plan.held").write_text("4242\n", encoding="utf-8")
    assert holds.held(CARD_A, "plan") == 4242
    assert holds.wait_held(CARD_A, "plan", timeout=0.05) == 4242
    with pytest.raises(RecordingError, match="timed out waiting for 89abcdef:implement held"):
        holds.wait_held(CARD_B, "implement", timeout=0.05)
    holds.release(CARD_A, "plan")
    assert (holds.folder / "0123abcd.plan.release").is_file()
    assert not (holds.folder / "89abcdef.implement.release").exists()


def test_release_all_releases_pairs_never_held(tmp_path):
    """A scenario that raised before any hold was reached still releases every pair in its `finally`."""
    holds = Holds(build_sandbox(tmp_path / "sandbox"), [(CARD_A, "plan"), (CARD_B, "implement")])

    holds.release_all()
    holds.release_all()

    assert sorted(path.name for path in holds.folder.iterdir()) == ["0123abcd.plan.release", "89abcdef.implement.release"]


def test_kill_am_stops_the_group_and_returns_an_entry(tmp_path):
    sandbox = _with_uv(tmp_path, "time.sleep(60)")
    process = start_am(sandbox, Pin(tmp_path, FAKE_PIN_COMMIT), "run", "--card", "x")

    entry = kill_am(process, ["run", "--card", "x"])

    assert entry == {"argv": ["run", "--card", "x"], "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    assert not _alive(process.pid)


def test_launches_by_card_groups_in_log_order(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")
    folder = run_dir(sandbox, "r1")
    folder.mkdir(parents=True)
    lines = [
        {"phase": "explore", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/explore.1/result.json"},
        {"phase": "explore", "cwd": "/w/b", "result_path": f"{folder}/{CARD_B}/explore.1/result.json"},
        {"phase": "plan", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/plan.1/result.json"},
        {"phase": "plan", "cwd": "/w/a", "result_path": f"{folder}/{CARD_A}/plan.2/result.json"},
    ]
    (folder / "fake-claude.log").write_text("".join(json.dumps(line) + "\n" for line in lines), encoding="utf-8")

    grouped = launches_by_card(sandbox, "r1", {"a1": CARD_A})

    assert list(grouped) == sorted(grouped)
    assert grouped == {
        "a1": [
            {"phase": "explore", "attempt": 1, "cwd": "/w/a"},
            {"phase": "plan", "attempt": 1, "cwd": "/w/a"},
            {"phase": "plan", "attempt": 2, "cwd": "/w/a"},
        ],
        CARD_B: [{"phase": "explore", "attempt": 1, "cwd": "/w/b"}],
    }
    assert launches_by_card(sandbox, "r2", {"a1": CARD_A}) == {}


def test_milestone_args_are_the_conftest_s(tmp_path):
    sandbox = build_sandbox(tmp_path / "sandbox")

    assert milestone_args(sandbox, "m-id", "--max-concurrent", "2") == (
        "run", "--milestone", "m-id", "--repo-dir", str(sandbox.root), "--base-branch", "main", "--branch-prefix", "m3",
        "--verify", "git rev-parse --verify HEAD", "--max-concurrent", "2",
    )
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_drive.py -q`
Expected: FAIL at collection with `ImportError: cannot import name 'Holds' from 'tests.scenario.drive'`.

- [ ] **Step 3: Implement the helpers**

In `tests/scenario/drive.py`, add after the existing `from tests.scenario import recording` import:

```python
from tests.scenario.fake_claude import HOLD_AT_ENV, HOLD_DIR_ENV, HOLD_SUFFIX, RELEASE_SUFFIX, short_id
```

Add after the existing `STRAY_NAMES` constant:

```python
MILESTONE_PREFIX = "m3"
"""The branch prefix every milestone run is given, as `am`'s conftest gives it."""

HOLDS_FOLDER = "holds"
"""The folder, in the sandbox's base folder, where targeted holds announce themselves and wait."""
```

Add after `finish_am`:

```python
def kill_am(process: subprocess.Popen, args: Sequence[str]) -> dict:
    """`SIGKILL` the process group `start_am` started (`uv` and `am`, never the stand-in `am` starts in a session of
    its own), reap it, and return its command entry: exit code -9 and what it printed so far, a killed `am` printing no
    envelope."""
    stop_group(process.pid)
    stdout, stderr = process.communicate()
    return command_entry(args, process.returncode, stdout, stderr)
```

Add after `wait_until`:

```python
class Holds:
    """Targeted holds of the stand-in for one scenario: each `(card id, phase)` pair holds that card in that phase.

    `switches` are the stand-in's variables that arm them. A held launch writes `<short>.<phase>.held` holding its pid
    and waits for `<short>.<phase>.release`, both in `folder`.
    """

    def __init__(self, sandbox: Sandbox, pairs: Sequence[tuple[str, str]]) -> None:
        self.folder = sandbox.base / HOLDS_FOLDER
        self.folder.mkdir(parents=True, exist_ok=True)
        self.pairs = [(card, phase) for card, phase in pairs]
        self.switches = {
            HOLD_DIR_ENV: str(self.folder),
            HOLD_AT_ENV: ",".join(f"{short_id(card)}:{phase}" for card, phase in self.pairs),
        }

    def _path(self, card: str, phase: str, suffix: str) -> Path:
        return self.folder / f"{short_id(card)}.{phase}{suffix}"

    def held(self, card: str, phase: str) -> int | None:
        """The pid of the launch holding `card` in `phase`; None while none does."""
        path = self._path(card, phase, HOLD_SUFFIX)
        return int(path.read_text(encoding="utf-8")) if path.is_file() else None

    def wait_held(self, card: str, phase: str, timeout: float = WAIT_TIMEOUT) -> int:
        """Wait until `card` is held in `phase` and return the holding pid; past `timeout` raise `RecordingError`."""
        return wait_until(lambda: self.held(card, phase), f"{short_id(card)}:{phase} held", timeout=timeout)

    def release(self, card: str, phase: str) -> None:
        """Let the launch holding `card` in `phase` go on, or let a later one pass straight through."""
        self._path(card, phase, RELEASE_SUFFIX).write_text("", encoding="utf-8")

    def release_all(self) -> None:
        """Release every pair, held or not, so no stand-in waits out its bound."""
        for card, phase in self.pairs:
            self.release(card, phase)


def milestone_args(sandbox: Sandbox, milestone: str, *options: str) -> tuple[str, ...]:
    """`am run --milestone` as `am`'s conftest runs it (`run_milestone_cli`), followed by `options`."""
    return (
        "run", "--milestone", milestone, "--repo-dir", str(sandbox.root), "--base-branch", "main",
        "--branch-prefix", MILESTONE_PREFIX, "--verify", VERIFY, *options,
    )
```

Add after `fake_log`:

```python
def launches_by_card(sandbox: Sandbox, run_id: str, cards: Mapping[str, str]) -> dict[str, list[dict]]:
    """The stand-in's log of the run grouped by card, keyed by the card's name in `cards` (by raw id for another card),
    keys sorted, each a list in log order of `{"phase", "attempt", "cwd"}`; `attempt` is the `n` of `<phase>.<n>`.

    Order within a card is fixed by `am`; order between cards is not, so nothing here keeps it.
    """
    names = {card: name for name, card in cards.items()}
    grouped: dict[str, list[dict]] = {}
    for entry in fake_log(sandbox, run_id):
        attempt = Path(entry["result_path"]).parent
        card = attempt.parent.name
        grouped.setdefault(names.get(card, card), []).append(
            {"phase": entry["phase"], "attempt": int(attempt.name.rpartition(".")[2]), "cwd": entry["cwd"]}
        )
    return dict(sorted(grouped.items()))
```

Add `Holds`, `kill_am`, `launches_by_card` and `milestone_args` to the module docstring's list. Replace its second sentence with: `Every scenario family uses these; the milestone families also use Holds (targeted holds of the stand-in), kill_am and launches_by_card.`

- [ ] **Step 4: Run the tests to see them pass**

Run: `uv run pytest tests/scenario/test_drive.py -q`
Expected: PASS.

- [ ] **Step 5: Run the gates and commit**

Run: `uv run pytest tests/scenario -q && uv run ruff check tests/scenario && uv run xarch check --strict`
Expected: all pass, no violation. A `drive.py` → `fake_claude.py` import is allowed: both are support under `tests/scenario/`, and `story_run.py` already imports `fake_claude`.

```bash
git add tests/scenario/drive.py tests/scenario/test_drive.py
git commit -m "test: Holds, kill_am, launches_by_card and milestone_args in drive.py"
```

---
### Task 4: The `milestone_*` family (`milestone_run.py`), its tests, registry, recordings and map section

**Files:**
- Create: `tests/scenario/milestone_run.py` (run `uv run xarch where tests/scenario/milestone_run.py` first)
- Create: `tests/scenario/test_milestone_run.py` (run `uv run xarch where tests/scenario/test_milestone_run.py` first)
- Modify: `tests/scenario/recorder.py`, l. 18 (import) and l. 192-206 (`SCENARIOS`, `CHECKS`)
- Modify: `tests/scenario/test_recorder.py`, l. 8 (import) and l. 144-148 (`test_every_scenario_is_registered_in_order_with_its_check`)
- Modify: `tests/scenario/test_recordings.py`, l. 20-53 (`AM_TESTS`)
- Modify: `tests/scenario/TEST_MAP.md` (append a section)
- Create, only by the record command: `tests/scenario/recordings/milestone_review_fail_relaunch.json`, `milestone_card_killed_in_plan.json`, `milestone_parked_continues.json`

**Interfaces:**
- Consumes: `drive.Holds`, `drive.kill_am(process, args)`, `drive.launches_by_card(sandbox, run_id, cards)`, `drive.milestone_args(sandbox, milestone, *options)` (Task 3); `lanes.LANE_PROPERTIES`, `lanes.lane_form(body, story_order)`, `lanes.order_properties(status_data, events_data, blockers)` (Task 2); `story_run.build_board`, `story_run.TITLES`, `story_run.PREFIX`, `story_run.INTEGRATION_BRANCH`, `story_run.branch_of`; `fake_claude.REVIEW_FAIL_MARKER`, `fake_claude.short_id`; `production_wiring.AGENT_PHASES`.
- Produces (Tasks 5 and 6 import these from `tests.scenario.milestone_run`):
  - `UNION_ATTRIBUTE: str`, `MilestoneCase` (frozen dataclass `name, runs, leaves, scenario, check`)
  - `short_of(card: str) -> str`, `planned_branch(cards, slugs, name) -> str`
  - `mark_review_fail(sandbox, branch: str) -> Path`, `write_union_attribute(sandbox) -> None`
  - `sides(before: tuple[list, dict], sandbox) -> tuple[dict, dict]`, `checked(body, check) -> dict`, `run_id_of(entry) -> str`
  - `listed_run(sandbox, pin) -> str | None`, `escalated_status(sandbox, pin, run_id, card) -> dict | None`, `subtask_statuses(status_data) -> dict[str, str]`
  - `recorded_runs(sandbox, pin, run_ids) -> list[dict]`, `run_properties(runs, blockers) -> list[dict]`
  - `final_subtasks(final_status) -> dict[str, dict]`, `board_statuses(board, cards) -> dict[str, str | None]`
  - `phase_counts(launches) -> dict[str, dict[str, int]]`, `each_phase(last: str | None = None) -> dict[str, int]`, `phases_of(launches, name) -> list[str]`
  - `worktree_of(state, branch) -> str | None`
  - `all_done(value) -> list[str]`, `main_unmoved(value) -> list[str]`, `contained(value, pairs) -> list[str]`, `properties_failures(value, extra=()) -> list[str]`, `lane_order_failures(value) -> list[str]`
  - `CASES`, `SCENARIOS`, `CHECKS`; `MILESTONE_SLUGS`, `TWO_STORY_TITLES`, `TWO_STORY_SLUGS`, `build_two_story_board(sandbox) -> dict[str, str]`

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/scenario/test_milestone_run.py` (it must say `test, scenario tier`). Then create `tests/scenario/test_milestone_run.py`:

```python
"""The `milestone_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it."""

import copy
import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import CASES, CHECKS, MILESTONE_SLUGS, TWO_STORY_SLUGS, TWO_STORY_TITLES, planned_branch
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.story_run import TITLES

ROOT = Path("/tmp/unlit-milestone-q8z3")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

MILESTONE_NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "c1")
TWO_STORY_NAMES = ("milestone", "A", "B", "a1", "b1")


def _cards(names):
    return {name: f"{index:02x}cccccc-0000-4000-8000-{index:012x}" for index, name in enumerate(names, start=1)}


def _sha(index):
    return f"{index:040x}"


def _run_id(index, cards):
    return f"20261130T12000{index}Z-{cards['milestone'][:8]}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd, attempt=1):
    return [{"phase": phase, "attempt": attempt, "cwd": cwd} for phase in phases]


def _board(cards, status, overrides=None):
    return [
        {"id": card, "title": name, "status": (overrides or {}).get(name, status), "parent_id": None, "blocked_by": [], "comments": []}
        for name, card in cards.items()
    ]


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _set_status(value, name, status):
    next(card for card in value["board"]["after"] if card["id"] == value["cards"][name]).update(status=status)


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    if "contains" in after:
        after["contains"] = {new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()}
    for tree in after.get("worktrees", []):
        if tree["branch"] == old:
            tree["branch"] = new


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied tables."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _review_fail_relaunch():
    cards = _cards(MILESTONE_NAMES)
    branch = {name: planned_branch(cards, MILESTONE_SLUGS, name) for name in ("a1", "a2", "b1", "c1")}
    tree = {name: f"{WORKTREES}/{name}" for name in branch}
    run_ids = [_run_id(index, cards) for index in (1, 2, 3)]
    args = ["run", "--milestone", cards["milestone"]]
    integrated = {"branch": "m3-integrate", "worktree": f"{WORKTREES}/integrate", "merged": [cards["A"], cards["B"], cards["C"]], "resolved": []}
    stopped = {
        "run_id": run_ids[0], "escalated": True, "story": cards["B"], "subtask": cards["b1"], "failed_phase": "review",
        "detail": "review_blockers_gate: ?? fake-claude: the review-fail marker names this branch",
    }
    done = {"run_id": run_ids[1], "done": True, "completed": [cards["b1"], cards["c1"]], "integrated": integrated}
    idle = {"run_id": run_ids[2], "done": True, "completed": [], "integrated": copy.deepcopy(integrated)}
    final_one = {
        "run": "escalated",
        "stories": [
            {"card_id": cards["B"], "status": "escalated", "subtasks": [{"card_id": cards["b1"], "status": "escalated", "phases": []}]},
            {"card_id": cards["C"], "status": "pending", "subtasks": [{"card_id": cards["c1"], "status": "pending", "phases": []}]},
        ],
    }
    branches = {"main": _sha(1), **{branch[name]: _sha(index) for index, name in enumerate(branch, start=2)}, "m3-integrate": _sha(9)}
    contains = {
        branch["a2"]: ["main", branch["a1"]],
        branch["b1"]: ["main", branch["a1"], branch["a2"]],
        branch["c1"]: ["main", branch["a1"], branch["a2"], branch["b1"]],
    }
    return {
        "cards": cards,
        "commands": [_ok(args, stopped, exit_code=1), _ok(args, done), _ok(args, idle)],
        "runs": [{"run": run_id, "final_status": final_one if index == 0 else {"run": "done", "stories": []}} for index, run_id in enumerate(run_ids)],
        "board": {"before": _board(cards, "todo", {"C": "blocked", "c1": "blocked"}), "after": _board(cards, "done")},
        "git": {"after": {"branches": branches, "contains": contains}, "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {
            "launches": [
                {name: _launches(AGENT_PHASES, tree[name]) for name in ("a1", "a2", "b1")},
                {name: _launches(AGENT_PHASES, tree[name]) for name in ("b1", "c1")},
                {},
            ],
            "between": {"branches": sorted(["main", branch["a1"], branch["a2"], branch["b1"]]), "b1_status": "", "c1": "blocked"},
        },
    }


def _card_killed_in_plan():
    cards = _cards(MILESTONE_NAMES)
    run_id = _run_id(1, cards)
    tree = f"{WORKTREES}/a1"
    lease = {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00", "accepting": True, "live": True}
    held = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": {"lease": lease, "requests": [], "claims": []}})
    killed = {"argv": ["run", "--card", cards["a1"]], "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    dead = {**lease, "live": False}
    after_kill = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": {"lease": dead, "requests": [], "claims": []}})
    resume = _ok(
        ["resume", run_id],
        {
            "run_id": run_id, "status": "done", "resumed_from": "plan", "discarded_attempts": [{"phase": "plan", "n": 1}],
            "took_over": {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00"},
        },
    )
    before_kill = _launches(["explore", "spec", "validate_spec", "plan"], tree)
    final = before_kill + _launches(["plan"], tree, attempt=2) + _launches(["validate_plan", "implement", "review"], tree)
    return {
        "cards": cards,
        "commands": [held, killed, after_kill, resume],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}}],
        "board": {"before": _board(cards, "todo"), "after": _board(cards, "todo", {"a1": "done"})},
        "git": {"after": {"branches": {"main": _sha(1)}, "contains": {}}, "changes": {"created": [], "deleted": [], "moved": {}}},
        "observed": {"launches": [{"a1": final}], "between": {"launches": {"a1": before_kill}}},
    }


def _parked_continues():
    cards = _cards(TWO_STORY_NAMES)
    branch = {name: planned_branch(cards, TWO_STORY_SLUGS, name) for name in ("a1", "b1")}
    tree = {name: f"{WORKTREES}/{name}" for name in branch}
    run_ids = [_run_id(index, cards) for index in (1, 2)]
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "2"]
    escalated = _ok(
        ["status", run_ids[0]],
        {"stories": [
            {"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "status": "escalated"}]},
            {"card_id": cards["B"], "subtasks": [{"card_id": cards["b1"], "status": "running"}]},
        ]},
    )
    stopped = {
        "run_id": run_ids[0], "escalated": True, "story": cards["A"], "subtask": cards["a1"], "failed_phase": "review",
        "stopped": [{"story": cards["B"], "subtask": cards["b1"], "before_phase": "validate_plan"}],
    }
    done = {"run_id": run_ids[1], "done": True, "completed": [cards["a1"], cards["b1"]]}
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}] + [
        {"path": tree[name], "head": _sha(index), "branch": branch[name]} for index, name in enumerate(("a1", "b1"), start=2)
    ]
    return {
        "cards": cards,
        "commands": [escalated, _ok(args, stopped, exit_code=1), _ok(args, done)],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}} for run_id in run_ids],
        "board": {"before": _board(cards, "todo"), "after": _board(cards, "done")},
        "git": {
            "after": {"branches": {"main": _sha(1), branch["a1"]: _sha(2), branch["b1"]: _sha(3)}, "contains": {}, "worktrees": worktrees},
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {
            "order": "lanes",
            "launches": [
                {"a1": _launches(AGENT_PHASES, tree["a1"]), "b1": _launches(["explore", "spec", "validate_spec", "plan"], tree["b1"])},
                {"a1": _launches(AGENT_PHASES, tree["a1"]), "b1": _launches(["validate_plan", "implement", "review"], tree["b1"])},
            ],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True), dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


PASSING = {
    "milestone_review_fail_relaunch": _review_fail_relaunch,
    "milestone_card_killed_in_plan": _card_killed_in_plan,
    "milestone_parked_continues": _parked_continues,
}
"""Each case's hand-built passing value, by name."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


def _b1_branch(value):
    return planned_branch(value["cards"], MILESTONE_SLUGS, "b1")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("milestone_review_fail_relaunch", lambda v: v["commands"][0].update(exit_code=0), "first: exit",
                     id="a first run that does not exit 1 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 0).update(detail="review_blockers_gate"), "first: detail",
                     id="an escalation that does not name the marker fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 0).update(integrated={}), "first: detail",
                     id="an escalation that integrated fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"]["branches"].append("m3-integrate"),
                     "between: branches", id="an integration branch after the stop fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"].update(b1_status="?? x\n"), "between: b1",
                     id="b1's worktree dirtied by the marker fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _rename_branch(v, _b1_branch(v), "m3/task-other-" + _b1_branch(v)[-8:]),
                     "branch:", id="a b1 branch the marker did not name fails"),
        pytest.param("milestone_review_fail_relaunch",
                     lambda v: v["runs"][0]["final_status"]["stories"][1]["subtasks"][0].update(status="done"), "run 1 status",
                     id="c1 not pending after the stop fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][0].update(c1=[]), "run 1 launches",
                     id="a c1 launch in the stopped run fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["between"].update(c1="todo"), "c1:",
                     id="c1's board status moved by the stopped run fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 1).update(done=False), "second: exit",
                     id="a relaunch not done fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 1).update(completed=[v["cards"]["b1"]]), "second: completed",
                     id="a relaunch that completes only b1 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][1].update(a1=[]), "run 2 launches",
                     id="an a1 launch in the relaunch fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _set_status(v, "C", "todo"), "board:", id="a card not done fails"),
        pytest.param("milestone_review_fail_relaunch",
                     lambda v: v["git"]["after"]["contains"][_b1_branch(v)].remove(planned_branch(v["cards"], MILESTONE_SLUGS, "a2")),
                     "git:", id="b1 not rooted on a2 fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: _data(v, 2).update(completed=[v["cards"]["c1"]]), "third:",
                     id="a third launch that completes something fails"),
        pytest.param("milestone_review_fail_relaunch", lambda v: v["observed"]["launches"][2].update(b1=[]), "run 3 launches",
                     id="a launch in the third run fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 0)["run"].update(status="done"), "held:",
                     id="a held run that is not started fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: v["commands"][1].update(exit_code=0), "kill:",
                     id="an am that was not killed fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 2)["run"].update(status="stopped"), "after the kill:",
                     id="a killed run not left started fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: v["observed"]["between"]["launches"]["a1"].append({"phase": "explore", "attempt": 2, "cwd": "x"}),
                     "between:", id="a second explore before the resume fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 3).update(resumed_from="explore"), "resume:",
                     id="a resume from another phase fails"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _data(v, 3)["took_over"].update(pid=99), "took over:",
                     id="a takeover of another pid fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: v["observed"]["launches"][0]["a1"].append({"phase": "spec", "attempt": 2, "cwd": "x"}), "launches:",
                     id="a spec dispatched again fails"),
        pytest.param("milestone_card_killed_in_plan",
                     lambda v: [entry.update(attempt=3 - entry["attempt"]) for entry in v["observed"]["launches"][0]["a1"]
                                if entry["phase"] == "plan"], "plan attempts:", id="plan attempts out of order fail"),
        pytest.param("milestone_card_killed_in_plan", lambda v: _set_status(v, "a1", "todo"), "board:", id="a1 not done fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 0)["stories"][0]["subtasks"][0].update(status="running"),
                     "escalated:", id="a recorded status without a1 escalated fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 1).update(failed_phase="implement"), "first: exit",
                     id="an escalation at another phase fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 1)["stopped"][0].update(before_phase="spec"), "stopped:",
                     id="b1 parked at another boundary fails"),
        pytest.param("milestone_parked_continues",
                     lambda v: _rename_branch(v, planned_branch(v["cards"], TWO_STORY_SLUGS, "a1"),
                                              "m3/task-other-" + planned_branch(v["cards"], TWO_STORY_SLUGS, "a1")[-8:]),
                     "branch:", id="an a1 branch the marker did not name fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["launches"][0]["b1"][0].update(cwd="/elsewhere"),
                     "run 1 launches", id="a b1 launch outside b1's worktree fails"),
        pytest.param("milestone_parked_continues", lambda v: _data(v, 2).update(completed=[v["cards"]["b1"]]), "second: exit",
                     id="a relaunch that completes only b1 fails"),
        pytest.param("milestone_parked_continues",
                     lambda v: v["observed"]["launches"][1].update(b1=_launches(AGENT_PHASES, v["observed"]["launches"][1]["b1"][0]["cwd"])),
                     "run 2 launches: b1", id="b1 driven again from explore fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["launches"][1].update(a1=v["observed"]["launches"][1]["a1"][1:]),
                     "run 2 launches: a1", id="a1 not started fresh at explore fails"),
        pytest.param("milestone_parked_continues", lambda v: _set_status(v, "B", "todo"), "board:", id="story B not done fails"),
        pytest.param("milestone_parked_continues", lambda v: v["observed"]["properties"][1].update(phases_in_order=False),
                     "properties[1]", id="a property false fails"),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_the_slugs_name_the_branches():
    assert {name: _slug(TITLES[name]) for name in MILESTONE_SLUGS} == MILESTONE_SLUGS
    assert {name: _slug(TWO_STORY_TITLES[name]) for name in TWO_STORY_SLUGS} == TWO_STORY_SLUGS


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
```

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_milestone_run.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.scenario.milestone_run'`.

- [ ] **Step 3: Write `milestone_run.py`**

Run `uv run xarch where tests/scenario/milestone_run.py` (it must say `support, scenario tier`). Then create `tests/scenario/milestone_run.py`:

```python
"""The `milestone_*` scenario family: a milestone run stopped by a review failure and relaunched, a card run killed in
`plan` and resumed, and a parked lane continued by a relaunch.

Re-expresses `tests/e2e/test_milestone_run.py` of the pinned `am`. It also holds what the three milestone families
share: the case shape, the branch names a marker must name before `am` makes them, the board markers, and the readers
a check uses. The plain cases wait for each step. `milestone_parked_continues` runs two lanes at once, held where `am`'s
own test holds them, and is recorded in the lane form (`lanes.lane_form`).
"""

from collections import Counter
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    RecordingError,
    answered_ok,
    board_changes,
    board_state,
    data_of,
    finish_am,
    git_changes,
    git_state,
    kill_am,
    launches_by_card,
    milestone_args,
    ok_data,
    printed,
    run_am,
    run_section,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import REVIEW_FAIL_MARKER, short_id
from tests.scenario.lanes import LANE_PROPERTIES, lane_form, order_properties
from tests.scenario.production_wiring import AGENT_PHASES
from tests.scenario.sandbox import Sandbox, add_card, git
from tests.scenario.story_run import INTEGRATION_BRANCH, PREFIX, branch_of, build_board

UNION_ATTRIBUTE = "IMPLEMENTATION.md merge=union\n"
"""What `am`'s conftest writes to `.git/info/attributes` (conftest l. 94): git's union merge for the stand-in's one file."""

MILESTONE_SLUGS = {
    "a1": "a1-first-subtask-of",
    "a2": "a2-second-subtask-of",
    "b1": "b1-only-subtask-of",
    "c1": "c1-only-subtask-of",
}
"""The slug in each subtask's branch on the milestone board (`story_run.TITLES`), by `am`'s rule (pin `dag.py`
l. 58-87): the title lower-cased, every run of other characters as `-`, cut to 24 characters at a dash."""

TWO_STORY_TITLES = {
    "milestone": "Milestone 5: integrate under a fake claude",
    "A": "Story A: one side of the merge",
    "B": "Story B: the other side of the merge",
    "a1": "a1: only subtask of story A",
    "b1": "b1: only subtask of story B",
}
"""The two-story board's cards by name, with the titles of `am`'s `two_story_board` (conftest l. 482-515)."""

TWO_STORY_SLUGS = {"a1": "a1-only-subtask-of", "b1": "b1-only-subtask-of"}
"""The slug in each subtask's branch on the two-story board, by the rule `MILESTONE_SLUGS` cites."""

TWO_STORY_ORDER = ("A", "B")
"""The two-story board's stories in census order."""

PARKED_PHASES = ("explore", "spec", "validate_spec", "plan")
"""The phases b1 runs before the stop parks it, in `milestone_parked_continues`'s first run."""

CONTINUED_PHASES = ("validate_plan", "implement", "review")
"""The phases the relaunch dispatches for the parked b1, from its checkpoint on."""


@dataclass(frozen=True)
class MilestoneCase:
    """One case of a milestone family: its scenario name, what it runs, and what the runs must leave behind."""

    name: str
    runs: str
    leaves: str
    scenario: Callable[[Sandbox, Pin], dict]
    check: Callable[[dict], list[str]]


def short_of(card: str) -> str:
    """A card id's short form as a branch name holds it: its first 8 hex, or `<uuid8:N>` for a masked `<uuid:N>`."""
    if card.startswith("<uuid:"):
        return card.replace("<uuid:", "<uuid8:")
    return short_id(card)


def planned_branch(cards: Mapping[str, str], slugs: Mapping[str, str], name: str) -> str:
    """The branch `am` will make for the subtask `name`, `<prefix>/task-<slug>-<short id>`, raw or masked."""
    return f"{PREFIX}/task-{slugs[name]}-{short_of(cards[name])}"


def mark_review_fail(sandbox: Sandbox, branch: str) -> Path:
    """Write the stand-in's review-fail marker naming `branch`, and return its path."""
    path = sandbox.root / ".git" / REVIEW_FAIL_MARKER
    path.write_text(f"{branch}\n", encoding="utf-8")
    return path


def write_union_attribute(sandbox: Sandbox) -> None:
    """Write `UNION_ATTRIBUTE` to the sandbox repository's `.git/info/attributes`, as `am`'s conftest does."""
    path = sandbox.root / ".git" / "info" / "attributes"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(UNION_ATTRIBUTE, encoding="utf-8")


def build_two_story_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the two-story board in conftest's order, and return its cards' ids by name."""
    write_union_attribute(sandbox)
    cards = {"milestone": add_card(sandbox, TWO_STORY_TITLES["milestone"])}
    cards["A"] = add_card(sandbox, TWO_STORY_TITLES["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, TWO_STORY_TITLES["B"], parent=cards["milestone"])
    cards["a1"] = add_card(sandbox, TWO_STORY_TITLES["a1"], parent=cards["A"])
    cards["b1"] = add_card(sandbox, TWO_STORY_TITLES["b1"], parent=cards["B"])
    return cards


def sides(before: tuple[list, dict], sandbox: Sandbox) -> tuple[dict, dict]:
    """The `board` and `git` sections of a body: `before`'s board and git state, the state now, and their changes."""
    board_before, git_before = before
    board_after, git_after = board_state(sandbox), git_state(sandbox)
    board = {"before": board_before, "after": board_after, "changes": board_changes(board_before, board_after)}
    return board, {"before": git_before, "after": git_after, "changes": git_changes(git_before, git_after)}


def checked(body: dict, check: Callable[[dict], list[str]]) -> dict:
    """`body`, when `check` finds nothing wrong with it; otherwise `RecordingError` naming the first failure."""
    failures = check(body)
    if failures:
        raise RecordingError(failures[0])
    return body


def run_id_of(entry: dict) -> str:
    """The `data.run_id` of a command entry; an entry without one raises `RecordingError`."""
    run_id = data_of(entry).get("run_id")
    if not isinstance(run_id, str):
        raise RecordingError(f"am {' '.join(entry['argv'])} printed no data.run_id: {printed(entry)}")
    return run_id


def listed_run(sandbox: Sandbox, pin: Pin) -> str | None:
    """The id of the only run `am runs` lists in the sandbox, or None while it lists none. A probe: never recorded."""
    rows = data_of(run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root))).get("runs") or []
    return rows[0]["id"] if len(rows) == 1 else None


def subtask_statuses(status_data: dict) -> dict[str, str]:
    """Each subtask's status in `am status`'s data, by card id."""
    return {node["card_id"]: node["status"] for story in status_data.get("stories") or [] for node in story["subtasks"]}


def escalated_status(sandbox: Sandbox, pin: Pin, run_id: str, card: str) -> dict | None:
    """`am status <run_id>`'s command entry once it shows subtask `card` escalated; None before."""
    status = run_am(sandbox, pin, "status", run_id, "--repo-dir", str(sandbox.root))
    return status if subtask_statuses(data_of(status)).get(card) == "escalated" else None


def recorded_runs(sandbox: Sandbox, pin: Pin, run_ids: Sequence[str]) -> list[dict]:
    """`run_section(..., logs=False)` of each distinct run id, in first-seen order."""
    return [run_section(sandbox, pin, run_id, logs=False) for run_id in dict.fromkeys(run_ids)]


def run_properties(runs: list[dict], blockers: Mapping[str, Sequence[str]]) -> list[dict]:
    """`lanes.order_properties` of each run section, from its raw `am status` and `am events` reads."""
    return [order_properties(ok_data(run["reads"]["status"]), ok_data(run["reads"]["events"]), blockers) for run in runs]


def final_subtasks(final_status: dict) -> dict[str, dict]:
    """Each subtask of a run section's `final_status`, by card id."""
    return {node["card_id"]: node for story in final_status["stories"] for node in story["subtasks"]}


def board_statuses(board: list[dict], cards: Mapping[str, str]) -> dict[str, str | None]:
    """The board status of each card of `cards`, by name; None for a card the board does not hold."""
    by_id = {card["id"]: card["status"] for card in board}
    return {name: by_id.get(card) for name, card in cards.items()}


def phase_counts(launches: Mapping[str, list[dict]]) -> dict[str, dict[str, int]]:
    """How many times each card's phases were launched, from one `launches_by_card`."""
    return {name: dict(Counter(entry["phase"] for entry in entries)) for name, entries in launches.items()}


def each_phase(last: str | None = None) -> dict[str, int]:
    """Every agent phase once, up to and including `last` (all seven when None)."""
    upto = len(AGENT_PHASES) if last is None else AGENT_PHASES.index(last) + 1
    return dict.fromkeys(AGENT_PHASES[:upto], 1)


def phases_of(launches: Mapping[str, list[dict]], name: str) -> list[str]:
    """The phases launched for the card `name`, in log order."""
    return [entry["phase"] for entry in launches.get(name, [])]


def worktree_of(state: dict, branch: str | None) -> str | None:
    """The path of the worktree a `git_state` shows on `branch`; None when there is none."""
    return next((tree["path"] for tree in state.get("worktrees", []) if branch is not None and tree["branch"] == branch), None)


def all_done(value: dict) -> list[str]:
    """A failure when any card of `board.after` is not `done`."""
    names = {card: name for name, card in value["cards"].items()}
    open_cards = {names.get(card["id"], card["id"]): card["status"] for card in value["board"]["after"] if card["status"] != "done"}
    return [f"board: {open_cards} not done, expected every card done"] if open_cards else []


def main_unmoved(value: dict) -> list[str]:
    """A failure when the run moved `main`."""
    moved = value["git"]["changes"]["moved"]
    return [f"git: main moved {moved['main']}, expected it unchanged"] if "main" in moved else []


def _branch_named(value: dict, name: str) -> str | None:
    if name in value["cards"]:
        return branch_of(value["git"]["after"]["branches"], value["cards"][name])
    return name


def contained(value: dict, pairs: Sequence[tuple[str, str, bool]]) -> list[str]:
    """One failure per `(inner, outer, expected)` where whether `inner`'s branch is in `outer`'s `contains` is not
    `expected`; a name in `cards` stands for its subtask's branch, any other name for itself."""
    contains = value["git"]["after"]["contains"]
    failures = []
    for inner, outer, expected in pairs:
        inner_branch, outer_branch = _branch_named(value, inner), _branch_named(value, outer)
        held = inner_branch is not None and inner_branch in contains.get(outer_branch, [])
        if held != expected:
            failures.append(f"git: {inner} {'is' if held else 'is not'} in {outer}'s branch, expected the opposite")
    return failures


def properties_failures(value: dict, extra: Sequence[str] = ()) -> list[str]:
    """One failure per run whose `observed.properties` lacks one of `LANE_PROPERTIES` and `extra`, or holds one not true."""
    held = value["observed"].get("properties")
    if not isinstance(held, list) or len(held) != len(value["runs"]):
        return [f"properties: {held!r}, expected one set per run"]
    failures = []
    for index, properties in enumerate(held):
        missing = [name for name in (*LANE_PROPERTIES, *extra) if name not in properties]
        false = [name for name, holds in properties.items() if holds is not True]
        if missing or false:
            failures.append(f"properties[{index}]: missing {missing}, not true {false}")
    return failures


def lane_order_failures(value: dict) -> list[str]:
    """A failure when the body is not in the lane form."""
    order = value["observed"].get("order")
    return [] if order == "lanes" else [f"order: observed.order is {order!r}, expected 'lanes'"]


def milestone_review_fail_relaunch_failures(value: dict) -> list[str]:
    """Every check of `milestone_review_fail_relaunch` the recording fails; empty when it passed."""
    cards = value["cards"]
    first, second, third = value["commands"]
    stopped, finished, idle = data_of(first), data_of(second), data_of(third)
    failures = []
    shown = (first["exit_code"], (first["envelope"] or {}).get("ok"), stopped.get("escalated"), stopped.get("story"),
             stopped.get("subtask"), stopped.get("failed_phase"))
    if shown != (1, True, True, cards["B"], cards["b1"], "review"):
        failures.append(f"first: {printed(first)}, expected exit 1, ok, escalated at b1's review in story B")
    detail = str(stopped.get("detail"))
    if "review_blockers_gate" not in detail or "review-fail marker" not in detail or {"integrated", "phase"} & set(stopped):
        failures.append(f"first: detail {detail!r} with keys {sorted(stopped)}, expected the gate and the marker named, no integrated, no phase")
    between = value["observed"]["between"]
    if INTEGRATION_BRANCH in between["branches"] or branch_of(between["branches"], cards["c1"]) is not None:
        failures.append(f"between: branches {between['branches']}, expected neither {INTEGRATION_BRANCH} nor c1's")
    if between["b1_status"] != "":
        failures.append(f"between: b1's worktree status {between['b1_status']!r}, expected clean")
    marked, found = planned_branch(cards, MILESTONE_SLUGS, "b1"), branch_of(value["git"]["after"]["branches"], cards["b1"])
    if found != marked:
        failures.append(f"branch: b1's branch is {found!r}, the marker named {marked!r}")
    nodes = final_subtasks(value["runs"][0]["final_status"])
    b1, c1 = nodes.get(cards["b1"], {}), nodes.get(cards["c1"], {})
    if (b1.get("status"), c1.get("status"), c1.get("phases")) != ("escalated", "pending", []):
        failures.append(f"run 1 status: b1 {b1.get('status')!r}, c1 {c1.get('status')!r} with phases {c1.get('phases')}, expected escalated, pending, none")
    launches = value["observed"]["launches"]
    if not launches[0] or "c1" in launches[0]:
        failures.append(f"run 1 launches: cards {sorted(launches[0])}, expected some and none of c1")
    c1_before = board_statuses(value["board"]["before"], cards)["c1"]
    if between["c1"] != c1_before or between["c1"] not in ("todo", "blocked"):
        failures.append(f"c1: board status {between['c1']!r} after the stop, {c1_before!r} before, expected the same, todo or blocked")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id"):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id")
    integrated = finished.get("integrated") or {}
    if (finished.get("completed"), integrated.get("merged"), integrated.get("resolved")) != (
        [cards["b1"], cards["c1"]], [cards["A"], cards["B"], cards["C"]], []
    ):
        failures.append(f"second: completed {finished.get('completed')} and integrated {integrated}, expected b1, c1 and A, B, C merged")
    if not launches[1] or {"a1", "a2"} & set(launches[1]):
        failures.append(f"run 2 launches: cards {sorted(launches[1])}, expected some and none of a1 or a2")
    failures += all_done(value)
    failures += contained(value, [("a2", "b1", True), ("b1", "c1", True)])
    if not answered_ok(third) or idle.get("done") is not True or idle.get("completed") != [] or idle.get("integrated") != finished.get("integrated"):
        failures.append(f"third: {printed(third)}, expected exit 0, done, nothing completed, the second run's integrated")
    if launches[2] != {}:
        failures.append(f"run 3 launches: {sorted(launches[2])}, expected none")
    return failures


def milestone_card_killed_in_plan_failures(value: dict) -> list[str]:
    """Every check of `milestone_card_killed_in_plan` the recording fails; empty when it passed."""
    cards = value["cards"]
    held, killed, after_kill, resume = value["commands"]
    held_data = data_of(held)
    lease = (held_data.get("control") or {}).get("lease") or {}
    failures = []
    if (held_data.get("run") or {}).get("status") != "started" or lease.get("live") is not True:
        failures.append(f"held: {printed(held)}, expected the run started with a live lease")
    if killed["exit_code"] != -9 or killed["envelope"] is not None:
        failures.append(f"kill: {printed(killed)}, expected exit -9 and no envelope")
    if (data_of(after_kill).get("run") or {}).get("status") != "started":
        failures.append(f"after the kill: {printed(after_kill)}, expected the run still started")
    counts = phase_counts(value["observed"]["between"]["launches"])
    if counts != {"a1": each_phase("plan")}:
        failures.append(f"between: launches {counts}, expected a1's explore to plan once each")
    done = data_of(resume)
    if not answered_ok(resume) or (done.get("status"), done.get("resumed_from"), done.get("discarded_attempts")) != (
        "done", "plan", [{"phase": "plan", "n": 1}]
    ):
        failures.append(f"resume: {printed(resume)}, expected done, resumed from plan, plan attempt 1 discarded")
    if lease.get("pid") is None or (done.get("took_over") or {}).get("pid") != lease.get("pid"):
        failures.append(f"took over: {done.get('took_over')}, expected the pid of the held lease {lease.get('pid')!r}")
    launches = value["observed"]["launches"][0]
    if phase_counts(launches) != {"a1": {**each_phase(), "plan": 2}}:
        failures.append(f"launches: {phase_counts(launches)}, expected every phase of a1 once and plan twice")
    plans = [entry["attempt"] for entry in launches.get("a1", []) if entry["phase"] == "plan"]
    if plans != [1, 2]:
        failures.append(f"plan attempts: {plans}, expected 1 then 2")
    if board_statuses(value["board"]["after"], cards)["a1"] != "done":
        failures.append("board: a1 is not done")
    return failures


def milestone_parked_continues_failures(value: dict) -> list[str]:
    """Every check of `milestone_parked_continues` the recording fails; empty when it passed."""
    cards = value["cards"]
    escalated, first, second = value["commands"]
    stopped, finished = data_of(first), data_of(second)
    failures = lane_order_failures(value)
    if subtask_statuses(data_of(escalated)).get(cards["a1"]) != "escalated":
        failures.append(f"escalated: {printed(escalated)}, expected a1 escalated")
    if first["exit_code"] != 1 or stopped.get("subtask") != cards["a1"] or stopped.get("failed_phase") != "review":
        failures.append(f"first: {printed(first)}, expected exit 1 escalated at a1's review")
    expected_stop = [{"story": cards["B"], "subtask": cards["b1"], "before_phase": "validate_plan"}]
    if stopped.get("stopped") != expected_stop:
        failures.append(f"stopped: {stopped.get('stopped')}, expected b1 of story B parked before validate_plan")
    after = value["git"]["after"]
    marked, found = planned_branch(cards, TWO_STORY_SLUGS, "a1"), branch_of(after["branches"], cards["a1"])
    if found != marked:
        failures.append(f"branch: a1's branch is {found!r}, the marker named {marked!r}")
    b1_tree = worktree_of(after, branch_of(after["branches"], cards["b1"]))
    run_one, run_two = value["observed"]["launches"]
    if phases_of(run_one, "b1") != list(PARKED_PHASES) or any(entry["cwd"] != b1_tree for entry in run_one.get("b1", [])):
        failures.append(f"run 1 launches: b1 {run_one.get('b1')}, expected {list(PARKED_PHASES)} in {b1_tree}")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id") or (
        finished.get("completed") != [cards["a1"], cards["b1"]]
    ):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id, completed a1 then b1")
    if phases_of(run_two, "b1") != list(CONTINUED_PHASES):
        failures.append(f"run 2 launches: b1 {phases_of(run_two, 'b1')}, expected {list(CONTINUED_PHASES)}")
    if phases_of(run_two, "a1")[:1] != ["explore"]:
        failures.append(f"run 2 launches: a1 {phases_of(run_two, 'a1')}, expected it to start at explore")
    statuses = board_statuses(value["board"]["after"], cards)
    if any(statuses[name] != "done" for name in ("milestone", "A", "B", "a1", "b1")):
        failures.append(f"board: {statuses}, expected every card done")
    failures += properties_failures(value)
    return failures


def milestone_review_fail_relaunch(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the milestone with b1's review failing, read what the stop left, then relaunch it twice; return the body."""
    cards = build_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, MILESTONE_SLUGS, "b1"))
    before = board_state(sandbox), git_state(sandbox)
    args = milestone_args(sandbox, cards["milestone"])
    first = run_am(sandbox, pin, *args)
    state = git_state(sandbox)
    b1_tree = worktree_of(state, branch_of(state["branches"], cards["b1"]))
    between = {
        "branches": sorted(state["branches"]),
        "b1_status": None if b1_tree is None else git(sandbox.env, Path(b1_tree), "status", "--porcelain"),
        "c1": board_statuses(board_state(sandbox), cards)["c1"],
    }
    marker.unlink()
    second = run_am(sandbox, pin, *args)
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
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)], "between": between},
    }
    return checked(body, milestone_review_fail_relaunch_failures)


def milestone_card_killed_in_plan(sandbox: Sandbox, pin: Pin) -> dict:
    """Run a1 alone with `--isolation none`, `SIGKILL` `am` while a1's plan is held, let the orphan finish, then resume
    the run; return the body."""
    cards = build_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["a1"], "plan")])
    args = ("run", "--card", cards["a1"], "--repo-dir", root, "--base-branch", "main", "--branch-prefix", PREFIX,
            "--verify", VERIFY, "--isolation", "none")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], "plan")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        killed = kill_am(process, args)
        holds.release_all()
        wait_until(
            lambda: True if "plan" in phases_of(launches_by_card(sandbox, run_id, cards), "a1") else None,
            "a1's orphaned plan launch to log",
        )
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    after_kill = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    between = {"launches": launches_by_card(sandbox, run_id, cards)}
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    board, git_section = sides(before, sandbox)
    body = {
        "cards": cards,
        "commands": [held, killed, after_kill, resume],
        "streams": [],
        "runs": recorded_runs(sandbox, pin, [run_id]),
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", root),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "between": between},
    }
    return checked(body, milestone_card_killed_in_plan_failures)


def milestone_parked_continues(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the two-story milestone with a1's review failing, a1's review held until b1 is in plan and b1's plan held
    until a1 is escalated; then relaunch it; return the body in the lane form."""
    cards = build_two_story_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, TWO_STORY_SLUGS, "a1"))
    holds = Holds(sandbox, [(cards["a1"], "review"), (cards["b1"], "plan")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["a1"], "review")
        holds.wait_held(cards["b1"], "plan")
        holds.release(cards["a1"], "review")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        escalated = wait_until(lambda: escalated_status(sandbox, pin, run_id, cards["a1"]), "a1 to be escalated")
        holds.release(cards["b1"], "plan")
        first = finish_am(process, args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    marker.unlink()
    second = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(first), run_id_of(second)]
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    body = {
        "cards": cards,
        "commands": [escalated, first, second],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)],
            "properties": run_properties(runs, {}),
        },
    }
    return checked(lane_form(body, [cards[name] for name in TWO_STORY_ORDER]), milestone_parked_continues_failures)


CASES = (
    MilestoneCase(
        "milestone_review_fail_relaunch",
        runs="am run --milestone with b1's review failing; the marker removed; the same command twice more",
        leaves="escalated at b1's review, C never started; then done with b1 and c1, A, B, C merged; then done with nothing",
        scenario=milestone_review_fail_relaunch,
        check=milestone_review_fail_relaunch_failures,
    ),
    MilestoneCase(
        "milestone_card_killed_in_plan",
        runs="am run --card a1 --isolation none, SIGKILL while a1's plan is held; the orphan released; am resume",
        leaves="started after the kill; resumed from plan, plan 1 discarded, the dead lease taken over; plan twice, the rest once",
        scenario=milestone_card_killed_in_plan,
        check=milestone_card_killed_in_plan_failures,
    ),
    MilestoneCase(
        "milestone_parked_continues",
        runs="am run --milestone --max-concurrent 2 with a1's review failing, held as am's test holds; the marker removed; again",
        leaves="b1 parked before validate_plan; the relaunch continues b1 from validate_plan and a1 from explore; lane form",
        scenario=milestone_parked_continues,
        check=milestone_parked_continues_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
```

- [ ] **Step 4: Register the family**

In `tests/scenario/recorder.py`, change the import line to `from tests.scenario import feed_contract, milestone_run, production_wiring, recording, story_run`. Add `**milestone_run.SCENARIOS,` after `**feed_contract.SCENARIOS,` in `SCENARIOS`, and `**milestone_run.CHECKS,` after `**feed_contract.CHECKS,` in `CHECKS`.

In `tests/scenario/test_recorder.py`, change the import to `from tests.scenario import feed_contract, milestone_run, production_wiring, recorder, recording, story_run`. In `test_every_scenario_is_registered_in_order_with_its_check`, change the list to `families = [production_wiring.CASES, story_run.CASES, feed_contract.CASES, milestone_run.CASES]`.

- [ ] **Step 5: Run the family's tests to see them pass**

Run: `uv run pytest tests/scenario/test_milestone_run.py tests/scenario/test_recorder.py -q`
Expected: PASS. If a "names each failure" row reports two failures, the passing value is missing a field the check reads. Fix the builder in the test, never the check's clause.

- [ ] **Step 6: Record the three scenarios against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 3600 uv run python -m tests.scenario.recorder milestone_review_fail_relaunch milestone_card_killed_in_plan milestone_parked_continues`
Expected: three lines `recorded <name> -> .../tests/scenario/recordings/<name>.json`, exit 0.

If a case fails:
- `<name>: <first failure>` means the run did not do what `am`'s test asserts. Read it against the pin's test. A wrong slug shows as `branch:`; fix the slug table and its test row, then record again.
- `the two passes differ` means: read the diff. A lane-order difference in a plain case (`milestone_review_fail_relaunch`, `milestone_card_killed_in_plan`) moves that case to the lane form: wrap its body in `lane_form(...)`, add `lane_order_failures(value)` and `properties_failures(value)` to its check, and say so in the commit. A new varying value gets a new narrow mask, added the `lane-time` way (Task 2 Steps 5-8) and named in the commit. Anything else is a real difference: stop and report it.
- When a case cannot be made to pass against the pin, follow the spec B6: its map row becomes `not recorded`, and it gets an entry under its name in `NOT_RECORDED.md`. Never weaken its check.

Check the pin is untouched: `git -C /home/mtts/Code/agent-manager-pin status --porcelain` prints nothing and `git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD` prints `74cc2a0`.

- [ ] **Step 7: Map the file's tests**

In `tests/scenario/test_recordings.py`, add this entry at the end of `AM_TESTS`, after the `tests/e2e/test_feed_contract.py` entry:

```python
    "tests/e2e/test_milestone_run.py": [
        "test_a_review_failure_stops_the_milestone_and_a_relaunch_finishes_it",
        "test_a_pygents_run_killed_in_plan_resumes_without_redispatching_explore_or_spec",
        "test_a_pygents_relaunch_continues_the_parked_card_from_its_checkpoint",
    ],
```

Change `AM_TESTS`'s docstring to `"""The test functions of the `am` files cards 03.0.2.1 and 03.0.2.2 re-express, by file, in each file's order."""`.

Append to `tests/scenario/TEST_MAP.md`:

```markdown

## tests/e2e/test_milestone_run.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_review_failure_stops_the_milestone_and_a_relaunch_finishes_it` | `milestone_review_fail_relaunch` | the three commands: `commands[0]` exits 1 escalated at b1's `review` in story B, its detail naming `review_blockers_gate` and the review-fail marker, neither `integrated` nor `phase`; `commands[1]` done under a new run id with `completed` [b1, c1] and `integrated.merged` [A, B, C]; `commands[2]` done with nothing completed and the same `integrated`. `observed.between` (no `m3-integrate`, no c1 branch, b1's worktree clean, c1 `todo` or `blocked` as before the run); `runs[0].final_status`, in place of `am`'s `_load_run` (b1 `escalated`, c1 `pending` with no phases); `observed.launches` (none for c1 in run 1, none for a1 or a2 in run 2, none in run 3); every card `done` in `board.after`; `git.after.contains` puts a2 in b1 and b1 in c1 |
| `test_a_pygents_run_killed_in_plan_resumes_without_redispatching_explore_or_spec` | `milestone_card_killed_in_plan` | the kill is a real `SIGKILL` of `am` (`commands[1]`, exit -9), sent while the stand-in is held in a1's `plan`. The run is started with `--isolation none`, so the orphan finishes its plan once released (README, Order between processes). `observed.between.launches`: explore, spec, validate_spec, plan once each. The resume envelope `commands[3]`: `done`, `resumed_from` `plan`, `discarded_attempts` plan 1, `took_over.pid` the held lease's pid. `observed.launches`: plan attempts 1 and 2, every other phase once. a1 is `done` in `board.after` |
| `test_a_pygents_relaunch_continues_the_parked_card_from_its_checkpoint` | `milestone_parked_continues` | `commands[1]`'s `stopped`: b1 of story B before `validate_plan`. b1's launches in both runs (`observed.launches`): explore to plan in b1's worktree, then validate_plan, implement and review; a1's second run starts at explore. The lanes are held as `am`'s test holds them: a1's review until b1 is in plan, b1's plan until a1 is escalated (`commands[0]`). `observed.properties` are all true; the recording is in the lane form |
```

- [ ] **Step 8: Run every gate**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violation, no new `enforcement` finding. `test_recordings.py` checks the three new recordings: well formed, canonical, no raw varying value, registered, passing their checks, named in the map.

- [ ] **Step 9: Commit**

```bash
git add tests/scenario/milestone_run.py tests/scenario/test_milestone_run.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/recordings/milestone_review_fail_relaunch.json \
  tests/scenario/recordings/milestone_card_killed_in_plan.json tests/scenario/recordings/milestone_parked_continues.json
git commit -m "test: the milestone family, review failure and relaunch, killed in plan and resumed, parked and continued, recorded

recorded: milestone_review_fail_relaunch, milestone_card_killed_in_plan, milestone_parked_continues against am 74cc2a0,
two identical passes each. milestone_card_killed_in_plan starts its run with --isolation none so the held stand-in
outlives the SIGKILL of am; milestone_parked_continues is recorded in the lane form."
```

---
### Task 5: The `resume_*` family (`milestone_resume.py`), its tests, recording, map section and the unrecorded table

**Files:**
- Create: `tests/scenario/milestone_resume.py` (run `uv run xarch where tests/scenario/milestone_resume.py` first)
- Create: `tests/scenario/test_milestone_resume.py` (run `uv run xarch where tests/scenario/test_milestone_resume.py` first)
- Modify: `tests/scenario/recorder.py` (import and registry), `tests/scenario/test_recorder.py` (import and the families list)
- Modify: `tests/scenario/test_recordings.py`: `AM_TESTS`, a new `UNRECORDED` table, and `test_every_test_left_unrecorded_has_a_reason_and_an_entry` (l. 308-314)
- Modify: `tests/scenario/TEST_MAP.md`, `tests/scenario/NOT_RECORDED.md` (append)
- Create, only by the record command: `tests/scenario/recordings/resume_killed_milestone.json`

**Interfaces:**
- Consumes: from `tests.scenario.milestone_run`: `MilestoneCase`, `short_of`, `write_union_attribute`, `sides`, `checked`, `listed_run`, `recorded_runs`, `run_properties`, `board_statuses`, `phase_counts`, `each_phase`, `phases_of`, `worktree_of`, `all_done`, `main_unmoved`, `properties_failures`, `lane_order_failures` (Task 4). From `drive`: `Holds`, `kill_am`, `launches_by_card`, `milestone_args` (Task 3). From `lanes`: `lane_form` (Task 2).
- Produces: `milestone_resume.MERGED_BASE_TITLES`, `build_merged_base_board(sandbox) -> dict[str, str]`, `base_branch_of(cards) -> str`, `merges_over_main(state, branch) -> int | None`, `IMPLEMENT_SUBJECT`, `CASES`, `SCENARIOS`, `CHECKS`; and `test_recordings.UNRECORDED: dict[str, str | None]`, which Task 6 extends.

- [ ] **Step 1: Write the failing tests**

Create `tests/scenario/test_milestone_resume.py`:

```python
"""The `resume_*` family without `am`: the check passes a hand-built passing value, raw and masked, and names each
broken part of it."""

from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.drive import board_state
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_resume import (
    CASES,
    CHECKS,
    IMPLEMENT_SUBJECT,
    MERGED_BASE_TITLES,
    base_branch_of,
    build_merged_base_board,
    merges_over_main,
)
from tests.scenario.production_wiring import AGENT_PHASES

ROOT = Path("/tmp/unlit-resume-k2p9")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

NAMES = ("milestone", "A", "B", "C", "D", "a1", "b1", "c1", "d1", "d2", "d3")
SUBTASKS = ("a1", "b1", "c1", "d1", "d2", "d3")


def _cards():
    return {name: f"{index:02x}dddddd-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd, attempt=1):
    return [{"phase": phase, "attempt": attempt, "cwd": cwd} for phase in phases]


def _upto(last):
    return AGENT_PHASES[: AGENT_PHASES.index(last) + 1]


def _commit(sha, parents, subject):
    return {"sha": _sha(sha), "parents": [_sha(parent) for parent in parents], "subject": subject, "body": ""}


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _branch(value, name):
    return f"m3/task-{name}-sub-{value['cards'][name][:8]}"


def _killed_milestone():
    cards = _cards()
    branch = {name: f"m3/task-{name}-sub-{cards[name][:8]}" for name in SUBTASKS}
    tree = {name: f"{WORKTREES}/{name}" for name in SUBTASKS}
    base = f"m3/base-{cards['C'][:8]}"
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "3", "--isolation", "none"]
    lease = {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00", "accepting": True, "live": True}
    held = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}, "control": {"lease": lease, "requests": [], "claims": []}})
    killed = {"argv": args, "exit_code": -9, "envelope": None, "stdout": "", "stderr": ""}
    after_kill = _ok(["status", run_id], {"run": {"id": run_id, "status": "started"}})
    resume = _ok(
        ["resume", run_id],
        {
            "run_id": run_id, "done": True, "resumed": True, "completed": [cards["d3"], cards["c1"]],
            "took_over": {"pid": 4242, "host": "box", "heartbeat_at": "2026-11-30T12:00:05+00:00"},
            "bases": [{"story": cards["C"], "branch": base, "blockers": [cards["A"], cards["B"]]}],
            "integrated": {"branch": "m3-integrate", "merged": [cards["D"], cards["A"], cards["B"], cards["C"]], "resolved": []},
        },
    )
    again = {
        "argv": ["resume", run_id], "exit_code": 3, "stdout": None, "stderr": "",
        "envelope": {"ok": False, "error": {"type": "NotResumableError", "message": f"run {run_id} is finished"}},
    }
    upsert = {"branch_prefix": "m3", "base_branch": "main", "config": {"max_concurrent_stories": 3}}
    events = _ok(["events", run_id], {"events": [
        {"event": "run_upsert", "payload": {**upsert, "status": "started"}},
        {"event": "run_upsert", "payload": {**upsert, "status": "done"}},
    ]})
    main_log = [_commit(2, [1], "brd init"), _commit(1, [], "base")]
    log = {
        "main": main_log,
        base: [_commit(20, [11, 12], "merge"), _commit(12, [2], "b1"), _commit(11, [2], "a1"), *main_log],
        branch["d2"]: [_commit(15, [14], "d2"), _commit(14, [2], "d1"), *main_log],
        branch["d3"]: [_commit(17, [16], IMPLEMENT_SUBJECT), _commit(16, [15], "docs: spec and plan"), _commit(15, [14], "d2"),
                       _commit(14, [2], "d1"), *main_log],
    }
    branches = {"main": _sha(2), base: _sha(20), "m3-integrate": _sha(30), **{branch[name]: _sha(40 + index) for index, name in enumerate(SUBTASKS)}}
    between_launches = {
        **{name: _launches(AGENT_PHASES, tree[name]) for name in ("a1", "b1", "d1", "d2")},
        "c1": _launches(_upto("plan"), tree["c1"]),
        "d3": _launches(_upto("implement"), tree["d3"]),
    }
    final_launches = {
        **{name: _launches(AGENT_PHASES, tree[name]) for name in SUBTASKS},
    }
    final_launches["c1"] = final_launches["c1"] + _launches(["plan"], tree["c1"], attempt=2)
    final_launches["d3"] = final_launches["d3"] + _launches(["implement"], tree["d3"], attempt=2)
    return {
        "cards": cards,
        "commands": [held, killed, after_kill, resume, again],
        "runs": [{"run": run_id, "final_status": {"run": "done", "stories": []}, "reads": {"events": events}}],
        "listing": _ok(["runs"], {"runs": [{"id": run_id, "status": "done"}]}),
        "board": {"after": [{"id": card, "title": name, "status": "done"} for name, card in cards.items()]},
        "git": {
            "after": {"branches": branches, "log": log, "contains": {branch["c1"]: ["main", base, branch["a1"], branch["b1"]]}},
            "changes": {"created": [], "deleted": [], "moved": {}},
        },
        "observed": {
            "order": "lanes",
            "launches": [final_launches],
            "between": {"base": _sha(20), "base_merges": 1, "branches": sorted(set(branches) - {"m3-integrate"}), "launches": between_launches},
            "worktrees": {"c1": "", "d3": ""},
            "remotes": [],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
def test_resume_killed_milestone_check_passes_a_passing_value(masked):
    value = _killed_milestone()

    assert CHECKS["resume_killed_milestone"](mask(value, ROOT) if masked else value) == []


def _second_implement(value):
    log = value["git"]["after"]["log"][_branch(value, "d3")]
    log.insert(0, {"sha": f"{99:040x}", "parents": [log[0]["sha"]], "subject": IMPLEMENT_SUBJECT, "body": ""})


@pytest.mark.parametrize(
    "change, start",
    [
        pytest.param(lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param(lambda v: _data(v, 0)["run"].update(status="done"), "held:", id="a held run that is not started fails"),
        pytest.param(lambda v: v["commands"][1].update(exit_code=0), "kill:", id="an am that was not killed fails"),
        pytest.param(lambda v: _data(v, 2)["run"].update(status="done"), "after the kill:", id="a killed run recorded done fails"),
        pytest.param(lambda v: v["observed"]["between"]["branches"].append("m3-integrate"), "between:",
                     id="an integration branch after the kill fails"),
        pytest.param(lambda v: v["observed"]["between"].update(base_merges=2), "between:", id="a base merged twice before the kill fails"),
        pytest.param(lambda v: v["observed"]["between"]["launches"]["c1"].append({"phase": "validate_plan", "attempt": 1, "cwd": "x"}),
                     "between launches:", id="c1 past plan at the kill fails"),
        pytest.param(lambda v: _data(v, 3).update(resumed=False), "resume:", id="a resume that does not say resumed fails"),
        pytest.param(lambda v: _data(v, 3)["took_over"].update(pid=99), "took over:", id="a takeover of another pid fails"),
        pytest.param(lambda v: _data(v, 3).update(completed=[v["cards"]["c1"]]), "completed:", id="a resume that completes only c1 fails"),
        pytest.param(lambda v: _data(v, 3)["bases"][0].update(blockers=[v["cards"]["B"], v["cards"]["A"]]), "bases:",
                     id="a base merged from the blockers in another order fails"),
        pytest.param(lambda v: _data(v, 3)["integrated"]["merged"].remove(v["cards"]["D"]), "integrated:",
                     id="an integration without story D fails"),
        pytest.param(lambda v: v["observed"]["launches"][0]["a1"].append({"phase": "explore", "attempt": 2, "cwd": "x"}), "launches:",
                     id="a finished phase dispatched again fails"),
        pytest.param(lambda v: v["git"]["after"]["branches"].update({base_branch_of(v["cards"]): f"{98:040x}"}), "base:",
                     id="a base moved by the resume fails"),
        pytest.param(lambda v: v["git"]["after"]["contains"][_branch(v, "c1")].remove(base_branch_of(v["cards"])), "contains:",
                     id="c1 not rooted on the base fails"),
        pytest.param(_second_implement, "d3:", id="a second implement commit on d3 fails"),
        pytest.param(lambda v: v["observed"]["worktrees"].update(c1="?? x\n"), "worktrees:", id="a dirty resumed worktree fails"),
        pytest.param(lambda v: v["board"]["after"][3].update(status="todo"), "board:", id="a card not done fails"),
        pytest.param(lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]), "git: main moved", id="a moved main fails"),
        pytest.param(lambda v: v["observed"].update(remotes=["origin"]), "remotes:", id="a remote fails"),
        pytest.param(lambda v: v["commands"][4]["envelope"]["error"].update(type="CliError"), "again:",
                     id="a second resume refused otherwise fails"),
        pytest.param(lambda v: v["listing"]["envelope"]["data"]["runs"].append({"id": "x", "status": "done"}), "listing:",
                     id="a second run listed fails"),
        pytest.param(lambda v: v["runs"][0]["reads"]["events"]["envelope"]["data"]["events"][-1]["payload"]["config"]
                     .update(max_concurrent_stories=2), "run_upsert:", id="a run recorded with another concurrency fails"),
        pytest.param(lambda v: v["observed"]["properties"][0].update(subtasks_in_order=False), "properties[0]", id="a property false fails"),
    ],
)
def test_resume_killed_milestone_check_names_each_failure(change, start):
    value = _killed_milestone()
    change(value)

    failures = CHECKS["resume_killed_milestone"](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def test_merges_over_main_counts_merge_commits_the_branch_adds():
    state = _killed_milestone()["git"]["after"]

    assert merges_over_main(state, base_branch_of(_cards())) == 1
    assert merges_over_main(state, "main") == 0
    assert merges_over_main(state, "m3/missing") is None


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == ["resume_killed_milestone"]
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []


@pytest.mark.parametrize("draw", range(4))
def test_the_merged_base_board_puts_a_before_b_in_c_s_blockers(sandbox, draw):
    """`brd` lists `blocked_by` by card id and ids are random; the board redraws B until C's blockers read [A, B]."""
    cards = build_merged_base_board(sandbox)

    board = {card["id"]: card for card in board_state(sandbox)}

    assert cards["A"] < cards["B"]
    assert board[cards["C"]]["blocked_by"] == [cards["A"], cards["B"]]
    assert sorted(card["title"] for card in board.values()) == sorted(MERGED_BASE_TITLES.values())
```

The third assert proves a deleted B left no card behind. The test needs `brd` on `PATH` (as `test_drive.py`'s sandbox
tests do); each build redraws with probability one half, so four builds very likely exercise a redraw. A build whose A
id sorts near the top needs many redraws (under half a second each): that is slow, not a failure. Do not add a bound to
the loop; a bound of 64 fails about one build in 65.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_milestone_resume.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.scenario.milestone_resume'`.

- [ ] **Step 3: Write `milestone_resume.py`**

Run `uv run xarch where tests/scenario/milestone_resume.py`. Then create `tests/scenario/milestone_resume.py`:

```python
"""The `resume_*` scenario family: a milestone run killed with c1 in `plan` and d3 in `implement`, after C's merged base
was built, and resumed under the same run id.

Re-expresses `tests/e2e/test_milestone_resume.py` of the pinned `am`, on its merged-base board: A (a1) and B (b1)
independent, C (c1) blocked by both and run on their merged base, D (d1, d2, d3) a sibling lane. Up to three lanes run
at once, so the case is recorded in the lane form (`lanes.lane_form`). Its first `am run` passes `--isolation none` so
the held stand-in outlives the killed `am`.
"""

from pathlib import Path

from tests.scenario.drive import (
    VERIFY,
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    git_state,
    kill_am,
    launches_by_card,
    milestone_args,
    printed,
    refused_as,
    run_am,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.lanes import lane_form
from tests.scenario.milestone_run import (
    MilestoneCase,
    all_done,
    checked,
    each_phase,
    lane_order_failures,
    listed_run,
    main_unmoved,
    phase_counts,
    phases_of,
    properties_failures,
    recorded_runs,
    run_properties,
    short_of,
    sides,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card, brd, git
from tests.scenario.story_run import INTEGRATION_BRANCH, PREFIX, branch_of

MERGED_BASE_TITLES = {
    "milestone": "Milestone 7: a merged base under a fake claude",
    "A": "Story A: one blocker of story C",
    "B": "Story B: the other blocker of story C",
    "C": "Story C: blocked by stories A and B",
    "D": "Story D: a sibling lane beside them",
    "a1": "a1: only subtask of story A",
    "b1": "b1: only subtask of story B",
    "c1": "c1: only subtask of story C",
    "d1": "d1: first subtask of story D",
    "d2": "d2: second subtask of story D",
    "d3": "d3: third subtask of story D",
}
"""The merged-base board's cards by name, with the titles of `am`'s `merged_base_board` (conftest l. 430-479)."""

MERGED_BASE_ORDER = ("A", "B", "C", "D")
"""The merged-base board's stories in census order."""

SUBTASKS = ("a1", "b1", "c1", "d1", "d2", "d3")
"""The merged-base board's subtasks in census order."""

IMPLEMENT_SUBJECT = "feat: implement this card"
"""The subject of the commit the stand-in's implement makes."""

MAX_CONCURRENT = "3"
"""A, B and D run at once; C waits for its blockers without holding a slot."""


def build_merged_base_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the merged-base board in conftest's order, and return its cards' ids by name.

    `brd` reports `blocked_by` sorted by card id and ids are random; `am` merges C's base from its blockers in that
    order (pin `dag.story_root`, l. 388-394). So B is deleted and added again, before C exists, until A's id sorts
    before B's: every pass then merges A then B, and `bases` reads `[A, B]`. The redraws have no bound: a bound would
    fail the board whenever A's id happens to sort near the top.
    """
    write_union_attribute(sandbox)
    titles = MERGED_BASE_TITLES
    cards = {"milestone": add_card(sandbox, titles["milestone"])}
    cards["A"] = add_card(sandbox, titles["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    while cards["B"] < cards["A"]:
        brd(sandbox, "delete", cards["B"])
        cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    cards["C"] = add_card(sandbox, titles["C"], parent=cards["milestone"], blocked_by=[cards["A"], cards["B"]])
    cards["D"] = add_card(sandbox, titles["D"], parent=cards["milestone"])
    cards["a1"] = add_card(sandbox, titles["a1"], parent=cards["A"])
    cards["b1"] = add_card(sandbox, titles["b1"], parent=cards["B"])
    cards["c1"] = add_card(sandbox, titles["c1"], parent=cards["C"])
    cards["d1"] = add_card(sandbox, titles["d1"], parent=cards["D"])
    cards["d2"] = add_card(sandbox, titles["d2"], parent=cards["D"], blocked_by=[cards["d1"]])
    cards["d3"] = add_card(sandbox, titles["d3"], parent=cards["D"], blocked_by=[cards["d2"]])
    return cards


def base_branch_of(cards: dict[str, str]) -> str:
    """The branch `am` builds story C's merged base on, `<prefix>/base-<C's short id>` (pin `dag.py` l. 334-340)."""
    return f"{PREFIX}/base-{short_of(cards['C'])}"


def merges_over_main(state: dict, branch: str) -> int | None:
    """How many merge commits `branch`'s log in a `git_state` holds that `main`'s does not; None without the branch."""
    log = state["log"].get(branch)
    if log is None:
        return None
    on_main = {commit["sha"] for commit in state["log"].get("main", [])}
    return sum(1 for commit in log if len(commit["parents"]) > 1 and commit["sha"] not in on_main)


def _run_events(value: dict) -> list[dict]:
    return data_of(value["runs"][0]["reads"]["events"]).get("events") or [] if value["runs"] else []


def resume_killed_milestone_failures(value: dict) -> list[str]:
    """Every check of `resume_killed_milestone` the recording fails; empty when it passed."""
    cards = value["cards"]
    held, killed, after_kill, resume, again = value["commands"]
    held_data, done = data_of(held), data_of(resume)
    lease = (held_data.get("control") or {}).get("lease") or {}
    run_id = (held_data.get("run") or {}).get("id")
    after, between, base = value["git"]["after"], value["observed"]["between"], base_branch_of(cards)
    failures = lane_order_failures(value)
    if (held_data.get("run") or {}).get("status") != "started" or lease.get("live") is not True:
        failures.append(f"held: {printed(held)}, expected the run started with a live lease")
    if killed["exit_code"] != -9 or killed["envelope"] is not None:
        failures.append(f"kill: {printed(killed)}, expected exit -9 and no envelope")
    if (data_of(after_kill).get("run") or {}).get("status") != "started":
        failures.append(f"after the kill: {printed(after_kill)}, expected the run still started")
    if INTEGRATION_BRANCH in between["branches"] or base not in between["branches"] or between["base_merges"] != 1:
        failures.append(f"between: branches {between['branches']} with {between['base_merges']} merges on {base}, "
                        f"expected the base with one merge and no {INTEGRATION_BRANCH}")
    expected_between = {**{name: each_phase() for name in ("a1", "b1", "d1", "d2")}, "d3": each_phase("implement"), "c1": each_phase("plan")}
    if phase_counts(between["launches"]) != expected_between:
        failures.append(f"between launches: {phase_counts(between['launches'])}, expected {expected_between}")
    if not answered_ok(resume) or done.get("done") is not True or "escalated" in done or done.get("resumed") is not True or (
        done.get("run_id") != run_id
    ):
        failures.append(f"resume: {printed(resume)}, expected exit 0, done, not escalated, resumed, the same run id")
    if lease.get("pid") is None or (done.get("took_over") or {}).get("pid") != lease.get("pid"):
        failures.append(f"took over: {done.get('took_over')}, expected the pid of the held lease {lease.get('pid')!r}")
    if set(done.get("completed") or []) != {cards["c1"], cards["d3"]}:
        failures.append(f"completed: {done.get('completed')}, expected c1 and d3")
    if done.get("bases") != [{"story": cards["C"], "branch": base, "blockers": [cards["A"], cards["B"]]}]:
        failures.append(f"bases: {done.get('bases')}, expected story C on {base} merged from A then B")
    integrated = done.get("integrated") or {}
    if set(integrated.get("merged") or []) != {cards[name] for name in MERGED_BASE_ORDER} or integrated.get("resolved") != []:
        failures.append(f"integrated: {integrated}, expected A, B, C and D merged and nothing resolved")
    expected_final = {name: each_phase() for name in SUBTASKS}
    expected_final["c1"] = {**expected_final["c1"], "plan": 2}
    expected_final["d3"] = {**expected_final["d3"], "implement": 2}
    if phase_counts(value["observed"]["launches"][0]) != expected_final:
        failures.append(f"launches: {phase_counts(value['observed']['launches'][0])}, expected {expected_final}")
    if after["branches"].get(base) != between["base"] or merges_over_main(after, base) != 1:
        failures.append(f"base: {base} at {after['branches'].get(base)} with {merges_over_main(after, base)} merges, "
                        f"expected {between['base']} and one merge")
    if base not in after["contains"].get(branch_of(after["branches"], cards["c1"]), []):
        failures.append(f"contains: {base} is not in c1's branch")
    d2, d3 = branch_of(after["branches"], cards["d2"]), branch_of(after["branches"], cards["d3"])
    on_d2 = {commit["sha"] for commit in after["log"].get(d2, [])}
    subjects = [commit["subject"] for commit in after["log"].get(d3, []) if commit["sha"] not in on_d2]
    if subjects.count(IMPLEMENT_SUBJECT) != 1:
        failures.append(f"d3: d2..d3 subjects {subjects}, expected exactly one {IMPLEMENT_SUBJECT!r}")
    if value["observed"]["worktrees"] != {"c1": "", "d3": ""}:
        failures.append(f"worktrees: {value['observed']['worktrees']}, expected c1's and d3's clean")
    failures += all_done(value) + main_unmoved(value)
    if value["observed"]["remotes"] != []:
        failures.append(f"remotes: {value['observed']['remotes']}, expected none")
    message = ((again["envelope"] or {}).get("error") or {}).get("message", "")
    if not refused_as(again, "NotResumableError") or "finished" not in message:
        failures.append(f"again: {printed(again)}, expected exit 3 refused with NotResumableError saying finished")
    rows = data_of(value["listing"]).get("runs") or []
    if [(row.get("id"), row.get("status")) for row in rows] != [(run_id, "done")]:
        failures.append(f"listing: {[(row.get('id'), row.get('status')) for row in rows]}, expected the one run, done")
    upserts = [event for event in _run_events(value) if event.get("event") == "run_upsert"]
    payload = upserts[-1].get("payload") or {} if upserts else {}
    shown = (payload.get("branch_prefix"), payload.get("base_branch"), (payload.get("config") or {}).get("max_concurrent_stories"))
    if shown != (PREFIX, "main", int(MAX_CONCURRENT)):
        failures.append(f"run_upsert: prefix, base and concurrency {shown}, expected ({PREFIX!r}, 'main', {MAX_CONCURRENT})")
    failures += properties_failures(value)
    return failures


def resume_killed_milestone(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the merged-base milestone with `--isolation none`, `SIGKILL` `am` while c1's plan and d3's implement are held,
    let both orphans finish, then resume twice; return the body in the lane form."""
    cards = build_merged_base_board(sandbox)
    root = str(sandbox.root)
    holds = Holds(sandbox, [(cards["c1"], "plan"), (cards["d3"], "implement")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", MAX_CONCURRENT, "--isolation", "none")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches=holds.switches)
    try:
        holds.wait_held(cards["c1"], "plan")
        holds.wait_held(cards["d3"], "implement")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        held = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
        killed = kill_am(process, args)
        holds.release_all()

        def orphans_logged() -> bool | None:
            launches = launches_by_card(sandbox, run_id, cards)
            return True if "plan" in phases_of(launches, "c1") and "implement" in phases_of(launches, "d3") else None

        wait_until(orphans_logged, "c1's plan and d3's implement orphans to log")
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    after_kill = run_am(sandbox, pin, "status", run_id, "--repo-dir", root)
    state, base = git_state(sandbox), base_branch_of(cards)
    between = {
        "base": state["branches"].get(base),
        "base_merges": merges_over_main(state, base),
        "branches": sorted(state["branches"]),
        "launches": launches_by_card(sandbox, run_id, cards),
    }
    resume = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    again = run_am(sandbox, pin, "resume", run_id, "--repo-dir", root, "--verify", VERIFY)
    listing = run_am(sandbox, pin, "runs", "--repo-dir", root)
    finished = git_state(sandbox)
    trees = {name: worktree_of(finished, branch_of(finished["branches"], cards[name])) for name in ("c1", "d3")}
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    body = {
        "cards": cards,
        "commands": [held, killed, after_kill, resume, again],
        "streams": [],
        "runs": runs,
        "listing": listing,
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards)],
            "between": between,
            "worktrees": {name: None if path is None else git(sandbox.env, Path(path), "status", "--porcelain") for name, path in trees.items()},
            "remotes": git(sandbox.env, sandbox.root, "remote").splitlines(),
            "properties": run_properties(runs, {cards["C"]: [cards["A"], cards["B"]]}),
        },
    }
    return checked(lane_form(body, [cards[name] for name in MERGED_BASE_ORDER]), resume_killed_milestone_failures)


CASES = (
    MilestoneCase(
        "resume_killed_milestone",
        runs="am run --milestone --max-concurrent 3 --isolation none, SIGKILL with c1 in plan and d3 in implement; am resume twice",
        leaves="started after the kill, the base merged once; resumed done under the same id, only the two phases again; refused after",
        scenario=resume_killed_milestone,
        check=resume_killed_milestone_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
```

- [ ] **Step 4: Register the family**

In `tests/scenario/recorder.py`, add `milestone_resume` to the `from tests.scenario import ...` line, keeping it sorted. Add `**milestone_resume.SCENARIOS,` after `**milestone_run.SCENARIOS,` and `**milestone_resume.CHECKS,` after `**milestone_run.CHECKS,`. In `tests/scenario/test_recorder.py`, add `milestone_resume` to the import, and set `families = [production_wiring.CASES, story_run.CASES, feed_contract.CASES, milestone_run.CASES, milestone_resume.CASES]`.

- [ ] **Step 5: Run the family's tests to see them pass**

Run: `uv run pytest tests/scenario/test_milestone_resume.py tests/scenario/test_recorder.py -q`
Expected: PASS. If a row reports two failures, the passing value lacks a field the check reads: fix the builder, never the clause.

- [ ] **Step 6: Record the scenario against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 3600 uv run python -m tests.scenario.recorder resume_killed_milestone`
Expected: `recorded resume_killed_milestone -> .../recordings/resume_killed_milestone.json`, exit 0.

When it fails, follow Task 4 Step 6. One thing is likely here: `timed out waiting for c1's plan and d3's implement orphans to log`. That means the run was not started with `--isolation none`: check `args`. Then check the pin is untouched (`git -C /home/mtts/Code/agent-manager-pin status --porcelain` empty, HEAD `74cc2a0`).

- [ ] **Step 7: Write the failing unrecorded-table test**

In `tests/scenario/test_recordings.py`, add after `AM_TESTS`:

```python
UNRECORDED = {
    "test_the_run_went_through_the_pygents_walk": "wiring_pygents_walk",
    "test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing": "resume_stale_checkpoint",
    "test_no_kill_switch_is_left_armed_for_later_tests": None,
}
"""Each `am` test the map leaves `not recorded`, in map order, with the `NOT_RECORDED.md` entry its row cites; None
for a hygiene test of `am`'s own process, which has no scenario and so no entry."""
```

Add the resume file to `AM_TESTS`, after the `tests/e2e/test_milestone_run.py` entry:

```python
    "tests/e2e/test_milestone_resume.py": [
        "test_a_killed_milestone_resumes_where_it_stopped",
        "test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing",
        "test_no_kill_switch_is_left_armed_for_later_tests",
    ],
```

Replace `test_every_test_left_unrecorded_has_a_reason_and_an_entry` with this. It is reshaped, not loosened: every row cites exactly its own entry, and every entry is cited exactly once.

```python
def test_every_test_left_unrecorded_has_a_reason_and_an_entry():
    rows = [row for rows in _map_sections().values() for row in rows if row["scenario"] == "not recorded"]
    listed = [line[3:] for line in NOT_RECORDED.read_text(encoding="utf-8").splitlines() if line.startswith("## ")]

    assert [row["test"] for row in rows] == list(UNRECORDED)
    for row in rows:
        cited = [name for name in listed if f"`{name}`" in row["proof"]]
        assert cited == [name for name in [UNRECORDED[row["test"]]] if name is not None], row["test"]
    assert sorted(listed) == sorted(name for name in UNRECORDED.values() if name is not None)
    assert [name for name in listed if name in SCENARIOS] == []
```

Run: `uv run pytest tests/scenario/test_recordings.py -q -k "unrecorded or map"`
Expected: FAIL. `test_the_map_has_a_row_for_every_am_test_in_its_order` fails with `KeyError: 'tests/e2e/test_milestone_resume.py'`, and the unrecorded test fails because the map has one `not recorded` row where three are expected.

- [ ] **Step 8: Write the map section and the entry**

Append to `tests/scenario/TEST_MAP.md`:

```markdown

## tests/e2e/test_milestone_resume.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_a_killed_milestone_resumes_where_it_stopped` | `resume_killed_milestone` | The kill is a real `SIGKILL` of `am` (`commands[1]`, exit -9), sent while the stand-in holds c1 in `plan` and d3 in `implement`. The run is started with `--isolation none`, so both orphans finish once released. After the kill: the status is `started` (`commands[2]`), there is no `m3-integrate`, and C's base exists with one merge commit over `main` (`observed.between`); every agent phase was launched once for a1, b1, d1 and d2, d3's up to implement, c1's up to plan. The resume (`commands[3]`): done under the same run id, `resumed`, `took_over.pid` the held lease's pid, `completed` {c1, d3}, `bases` C from A and B, `integrated.merged` {A, B, C, D}. After it: every phase once, c1's plan and d3's implement twice (`observed.launches`); the base tip unmoved and still one merge; the base in c1's `contains`; one implement commit in d2..d3; c1's and d3's worktrees clean (`observed.worktrees`); every card `done`; `main` unmoved; no remote (`observed.remotes`). The second resume (`commands[4]`): exit 3 `NotResumableError` saying finished, with the launches unchanged. `listing` holds the one run, `done`; the `run_upsert` in `runs[0].reads.events` holds prefix `m3`, base `main` and `max_concurrent_stories` 3; `observed.properties` are all true. Not recorded: `checkpoint_rows(root, run_id) > 0`, a count of `am`'s private checkpoints table that no command prints |
| `test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing` | not recorded | it plants a row with a foreign digest in `am`'s private checkpoints table (resume l. 367-385); no command writes a checkpoint (`resume_stale_checkpoint`) |
| `test_no_kill_switch_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process monkeypatch; a scenario gives every switch per command in a fresh sandbox, so nothing stays armed. No scenario to record |
```

Append to `tests/scenario/NOT_RECORDED.md`:

```markdown

## resume_stale_checkpoint

Re-expresses `tests/e2e/test_milestone_resume.py::test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing`.
That test plants a newest `turn` checkpoint, saved under a digest no workflow has, in `am`'s checkpoints table
(`store_writer.Store.save_checkpoint`, resume l. 367-385). It then checks that `am resume` refuses with
`CheckpointMismatchError` and writes nothing, the table's rows included. The table is private to `am`: no command
writes or prints a checkpoint. So the case cannot be set up from the command line, and part of what it checks can only
be read from `am`'s own tables.
```

- [ ] **Step 9: Run every gate**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violation, no new `enforcement` finding.

- [ ] **Step 10: Commit**

```bash
git add tests/scenario/milestone_resume.py tests/scenario/test_milestone_resume.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/NOT_RECORDED.md tests/scenario/recordings/resume_killed_milestone.json
git commit -m "test: the resume family, a killed milestone resumed exactly once, recorded

recorded: resume_killed_milestone against am 74cc2a0, two identical passes, in the lane form; its run starts with
--isolation none so the held stand-ins outlive the SIGKILL of am. Not recorded: resume_stale_checkpoint, which plants
a row in am's private checkpoints table; the kill-switch hygiene test has no scenario. The unrecorded table now maps
each unrecorded test to the one entry it cites."
```

---
### Task 6: The `parallel_*` family (`parallel_milestone.py`), its tests, recordings, map section and the lane-recordings test

**Files:**
- Create: `tests/scenario/parallel_milestone.py` (run `uv run xarch where tests/scenario/parallel_milestone.py` first)
- Create: `tests/scenario/test_parallel_milestone.py` (run `uv run xarch where tests/scenario/test_parallel_milestone.py` first)
- Modify: `tests/scenario/recorder.py`, `tests/scenario/test_recorder.py` (registry)
- Modify: `tests/scenario/test_recordings.py`: `AM_TESTS`, `UNRECORDED`, and a new `test_the_lane_recordings_hold_their_properties`
- Modify: `tests/scenario/TEST_MAP.md`, `tests/scenario/NOT_RECORDED.md` (append)
- Create, only by the record command: `tests/scenario/recordings/parallel_two_lanes.json`, `parallel_one_lane.json`, `parallel_relaunch_after_escalation.json`

**Interfaces:**
- Consumes: from `tests.scenario.milestone_run`: `MilestoneCase`, `planned_branch`, `mark_review_fail`, `write_union_attribute`, `sides`, `checked`, `run_id_of`, `listed_run`, `escalated_status`, `subtask_statuses`, `recorded_runs`, `run_properties`, `board_statuses`, `worktree_of`, `all_done`, `main_unmoved`, `contained`, `properties_failures`, `lane_order_failures` (Task 4). From `lanes`: `lane_form`, `order_properties`, `phase_interval`, `story_span` (Task 2). From `drive`: `Holds`, `launches_by_card`, `milestone_args`, `run_dir`, `finish_am`, `start_am`, `stop_group`, `wait_until`. From `fake_claude`: `RENDEZVOUS_DIR_ENV`, `RENDEZVOUS_COUNT_ENV`, `RENDEZVOUS_SUFFIX`.
- Produces: `parallel_milestone.PARALLEL_TITLES`, `PARALLEL_SLUGS`, `build_parallel_board(sandbox)`, `rendezvous_switches(sandbox, count)`, `arrived(sandbox) -> int`, `implement_overlap(status_data, first, second) -> bool`, `phase_lines_interleave(events_data, earlier_story, later_story) -> bool`, `a_before_b(status_data, first_story, second_story) -> bool`, `TWO_LANE_PROPERTIES`, `CASES`, `SCENARIOS`, `CHECKS`.

- [ ] **Step 1: Write the failing tests**

Create `tests/scenario/test_parallel_milestone.py`:

```python
"""The `parallel_*` family without `am`: each check passes a hand-built passing value, raw and masked, and names each
broken part of it; the case properties on hand-built status and events."""

import re
from pathlib import Path

import pytest

from tests.scenario import recorder
from tests.scenario.lanes import LANE_PROPERTIES
from tests.scenario.masking import mask
from tests.scenario.milestone_run import planned_branch
from tests.scenario.parallel_milestone import (
    CASES,
    CHECKS,
    PARALLEL_SLUGS,
    PARALLEL_TITLES,
    TWO_LANE_PROPERTIES,
    a_before_b,
    implement_overlap,
    phase_lines_interleave,
)
from tests.scenario.production_wiring import AGENT_PHASES

ROOT = Path("/tmp/unlit-parallel-w7r4")
"""A sandbox's temporary folder as the recorder names it; nothing is made there."""

WORKTREES = f"{ROOT}/sandbox/project/.worktrees"

NAMES = ("milestone", "A", "B", "C", "a1", "a2", "b1", "b2", "c1")
SUBTASKS = ("a1", "a2", "b1", "b2", "c1")


def _cards():
    return {name: f"{index:02x}eeeeee-0000-4000-8000-{index:012x}" for index, name in enumerate(NAMES, start=1)}


def _sha(index):
    return f"{index:040x}"


def _ok(argv, data, exit_code=0):
    return {"argv": list(argv), "exit_code": exit_code, "envelope": {"ok": True, "data": data}, "stdout": None, "stderr": ""}


def _launches(phases, cwd):
    return [{"phase": phase, "attempt": 1, "cwd": cwd} for phase in phases]


def _data(value, index):
    return value["commands"][index]["envelope"]["data"]


def _branch(value, name):
    return planned_branch(value["cards"], PARALLEL_SLUGS, name)


def _rename_branch(value, old, new):
    after = value["git"]["after"]
    after["branches"] = {new if name == old else name: sha for name, sha in after["branches"].items()}
    after["contains"] = {new if name == old else name: [new if inner == old else inner for inner in held] for name, held in after["contains"].items()}
    for tree in after["worktrees"]:
        if tree["branch"] == old:
            tree["branch"] = new


def _slug(title):
    """`am`'s slug rule, pin `dag.py` l. 58-87, written again here to check the copied table."""
    flat = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")
    if len(flat) <= 24:
        return flat
    cut = flat[:24]
    dash = cut.rfind("-")
    return (cut[:dash] if dash > 0 else cut).rstrip("-")


def _git(cards, integrate=True):
    branch = {name: planned_branch(cards, PARALLEL_SLUGS, name) for name in SUBTASKS}
    branches = {"main": _sha(1), **{branch[name]: _sha(index) for index, name in enumerate(SUBTASKS, start=2)}}
    contains = {
        branch["a1"]: ["main"], branch["a2"]: ["main", branch["a1"]], branch["b1"]: ["main"], branch["b2"]: ["main", branch["b1"]],
        branch["c1"]: ["main", branch["a1"], branch["a2"]],
    }
    worktrees = [{"path": f"{ROOT}/sandbox/project", "head": _sha(1), "branch": "main"}]
    if integrate:
        branches["m3-integrate"] = _sha(9)
        contains["m3-integrate"] = ["main", *branch.values()]
        worktrees.append({"path": f"{WORKTREES}/m3-integrate", "head": _sha(9), "branch": "m3-integrate"})
    return {"after": {"branches": branches, "contains": contains, "worktrees": worktrees}, "changes": {"created": [], "deleted": [], "moved": {}}}


def _board(cards):
    return {"after": [{"id": card, "title": name, "status": "done"} for name, card in cards.items()]}


def _levels(cards):
    return [{"stories": [cards["A"], cards["B"]]}, {"stories": [cards["C"]]}]


def _two_lanes():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    integrated = {"branch": "m3-integrate", "worktree": f"{WORKTREES}/m3-integrate", "merged": [cards["A"], cards["B"], cards["C"]], "resolved": []}
    data = {"run_id": run_id, "done": True, "levels": _levels(cards), "completed": [cards[name] for name in SUBTASKS], "integrated": integrated}
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"], "--max-concurrent", "2"], data)],
        "runs": [{"run": run_id}],
        "board": _board(cards),
        "git": _git(cards),
        "observed": {
            "order": "lanes",
            "launches": [{name: _launches(AGENT_PHASES, f"{WORKTREES}/{name}") for name in SUBTASKS}],
            "rendezvous": 5,
            "properties": [dict.fromkeys((*LANE_PROPERTIES, *TWO_LANE_PROPERTIES), True)],
        },
    }


def _one_lane():
    cards = _cards()
    run_id = f"20261130T120001Z-{cards['milestone'][:8]}"
    return {
        "cards": cards,
        "commands": [_ok(["run", "--milestone", cards["milestone"], "--max-concurrent", "1"], {"run_id": run_id, "done": True})],
        "runs": [{"run": run_id}],
        "observed": {"launches": [{}], "rendezvous": 5, "properties": [dict.fromkeys((*LANE_PROPERTIES, "a_before_b"), True)]},
    }


def _relaunch():
    cards = _cards()
    run_ids = [f"20261130T12000{index}Z-{cards['milestone'][:8]}" for index in (1, 2)]
    args = ["run", "--milestone", cards["milestone"], "--max-concurrent", "2"]
    escalated = _ok(["status", run_ids[0]], {"stories": [{"card_id": cards["A"], "subtasks": [{"card_id": cards["a1"], "status": "escalated"}]}]})
    stopped = {
        "run_id": run_ids[0], "escalated": True, "story": cards["A"], "subtask": cards["a1"], "failed_phase": "review",
        "stopped": [{"story": cards["B"], "subtask": cards["b2"], "before_phase": "mark_in_progress"}],
    }
    integrated = {"branch": "m3-integrate", "merged": [cards["A"], cards["B"], cards["C"]], "resolved": []}
    done = {
        "run_id": run_ids[1], "done": True, "levels": _levels(cards), "integrated": integrated,
        "completed": [cards[name] for name in ("a1", "a2", "b2", "c1")],
    }
    tree = {name: f"{WORKTREES}/{name}" for name in SUBTASKS}
    return {
        "cards": cards,
        "commands": [escalated, _ok(args, stopped, exit_code=1), _ok(args, done)],
        "runs": [{"run": run_id} for run_id in run_ids],
        "board": _board(cards),
        "git": _git(cards, integrate=False),
        "observed": {
            "order": "lanes",
            "launches": [
                {"a1": _launches(AGENT_PHASES, tree["a1"]), "b1": _launches(AGENT_PHASES, tree["b1"]), "b2": _launches(["explore"], tree["b2"])},
                {
                    "a1": _launches(AGENT_PHASES, tree["a1"]), "a2": _launches(AGENT_PHASES, tree["a2"]),
                    "b2": _launches(AGENT_PHASES[1:], tree["b2"]), "c1": _launches(AGENT_PHASES, tree["c1"]),
                },
            ],
            "rendezvous": 2,
            "done_first": [cards["b1"]],
            "properties": [dict.fromkeys(LANE_PROPERTIES, True), dict.fromkeys(LANE_PROPERTIES, True)],
        },
    }


PASSING = {
    "parallel_two_lanes": _two_lanes,
    "parallel_one_lane": _one_lane,
    "parallel_relaunch_after_escalation": _relaunch,
}
"""Each case's hand-built passing value, by name."""


@pytest.mark.parametrize("masked", [pytest.param(False, id="raw"), pytest.param(True, id="masked")])
@pytest.mark.parametrize("name", list(PASSING))
def test_each_case_check_passes_a_passing_value(name, masked):
    value = PASSING[name]()

    assert CHECKS[name](mask(value, ROOT) if masked else value) == []


def _parks_after_b2(value):
    """b1 and b2 both done before the escalation, with the relaunch's report and launches agreeing: only done_first breaks."""
    cards = value["cards"]
    value["observed"]["done_first"] = [cards["b1"], cards["b2"]]
    _data(value, 2)["completed"] = [cards["a1"], cards["a2"], cards["c1"]]
    value["observed"]["launches"][1].pop("b2")


@pytest.mark.parametrize(
    "name, change, start",
    [
        pytest.param("parallel_two_lanes", lambda v: v["observed"].pop("order"), "order:", id="a body not in the lane form fails"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0).update(escalated=True), "run:", id="an escalated run fails"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0)["levels"].insert(0, {"stories": []}), "levels:",
                     id="a level more fails"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0)["completed"].reverse(), "completed:", id="subtasks completed out of order fail"),
        pytest.param("parallel_two_lanes", lambda v: _data(v, 0)["integrated"].update(worktree="/elsewhere"), "integrated:",
                     id="an integration in another worktree fails"),
        pytest.param("parallel_two_lanes", lambda v: v["git"]["after"]["contains"]["m3-integrate"].remove(_branch(v, "c1")), "git:",
                     id="c1 not integrated fails"),
        pytest.param("parallel_two_lanes", lambda v: v["observed"].update(rendezvous=4), "rendezvous:", id="a subtask that skipped implement fails"),
        pytest.param("parallel_two_lanes", lambda v: v["board"]["after"][4].update(status="todo"), "board:", id="a card not done fails"),
        pytest.param("parallel_two_lanes", lambda v: v["git"]["after"]["contains"][_branch(v, "b1")].append(_branch(v, "a1")), "git:",
                     id="b1 rooted on a1 fails"),
        pytest.param("parallel_two_lanes", lambda v: v["git"]["changes"]["moved"].update(main=["a", "b"]), "git: main moved",
                     id="a moved main fails"),
        pytest.param("parallel_two_lanes", lambda v: v["observed"]["properties"][0].update(implement_overlap=False), "properties[0]",
                     id="lanes that never overlapped in implement fail"),
        pytest.param("parallel_two_lanes", lambda v: v["observed"]["properties"][0].pop("no_journal_file"), "properties[0]",
                     id="a missing case property fails"),
        pytest.param("parallel_one_lane", lambda v: _data(v, 0).update(done=False), "run:", id="a one-lane run not done fails"),
        pytest.param("parallel_one_lane", lambda v: v["observed"].update(rendezvous=1), "rendezvous:", id="a missing marker fails"),
        pytest.param("parallel_one_lane", lambda v: v["observed"]["properties"][0].update(a_before_b=False), "properties[0]",
                     id="story B started before story A ended fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["observed"].pop("order"), "order:",
                     id="a relaunch body not in the lane form fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 0)["stories"][0]["subtasks"][0].update(status="running"),
                     "escalated:", id="a recorded status without a1 escalated fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["commands"][1].update(exit_code=0), "first:",
                     id="a first run that does not exit 1 fails"),
        pytest.param("parallel_relaunch_after_escalation", _parks_after_b2, "done first:", id="lane B parked at another boundary fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 1)["stopped"][0].update(before_phase="plan"), "stopped:",
                     id="b2 parked before another phase fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _rename_branch(v, _branch(v, "a1"), "m3/task-other-" + _branch(v, "a1")[-8:]),
                     "branch:", id="an a1 branch the marker did not name fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 2).update(done=False), "second:", id="a relaunch not done fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 2)["levels"].pop(), "levels:", id="a relaunch without level C fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 2)["completed"].append(v["cards"]["b1"]), "completed:",
                     id="a relaunch that completes b1 again fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: _data(v, 2)["integrated"].update(resolved=["x"]), "integrated:",
                     id="a relaunch that resolved a conflict fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["observed"]["launches"][1].update(b1=[]), "run 2 launches:",
                     id="a launch of a done subtask in the relaunch fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["board"]["after"][1].update(status="todo"), "board:",
                     id="a story not done fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["git"]["after"]["contains"][_branch(v, "c1")].remove(_branch(v, "a2")),
                     "git:", id="c1 not rooted on a2 fails"),
        pytest.param("parallel_relaunch_after_escalation", lambda v: v["observed"]["properties"][0].update(phases_in_order=False),
                     "properties[0]", id="a property false fails"),
    ],
)
def test_each_case_check_names_each_failure(name, change, start):
    value = PASSING[name]()
    change(value)

    failures = CHECKS[name](value)

    assert len(failures) == 1, failures
    assert failures[0].startswith(start), failures


def _t(second):
    return f"2026-11-30 12:00:{second:02d}.000000+00:00"


def _status(a1_implement, b1_implement, a_spans=((0, 4),), b_spans=((5, 9),)):
    def phases(spans, implement):
        found = [{"name": "explore", "started_at": _t(start), "ended_at": _t(end)} for start, end in spans]
        return found + [{"name": "implement", "started_at": _t(implement[0]), "ended_at": _t(implement[1])}]

    return {
        "stories": [
            {"card_id": "A", "subtasks": [{"card_id": "a1", "phases": phases(a_spans, a1_implement)}]},
            {"card_id": "B", "subtasks": [{"card_id": "b1", "phases": phases(b_spans, b1_implement)}]},
        ]
    }


@pytest.mark.parametrize(
    "a1_implement, b1_implement, overlap",
    [
        pytest.param((2, 5), (4, 7), True, id="intervals that intersect overlap"),
        pytest.param((2, 5), (5, 7), True, id="intervals that touch overlap"),
        pytest.param((2, 3), (4, 7), False, id="intervals one after the other do not overlap"),
    ],
)
def test_implement_overlap(a1_implement, b1_implement, overlap):
    assert implement_overlap(_status(a1_implement, b1_implement), "a1", "b1") is overlap


def test_implement_overlap_needs_both_intervals():
    status = _status((2, 5), (4, 7))
    status["stories"][1]["subtasks"][0]["phases"][-1]["ended_at"] = None

    assert implement_overlap(status, "a1", "b1") is False


@pytest.mark.parametrize(
    "stories, interleave",
    [
        pytest.param(["A", "B", "A", "B"], True, id="B's first phase line before A's last interleaves"),
        pytest.param(["A", "A", "B", "B"], False, id="every A line before every B line does not"),
        pytest.param(["A", "A"], False, id="no B line does not"),
    ],
)
def test_phase_lines_interleave(stories, interleave):
    events = {"events": [{"seq": index + 1, "event": "phase_upsert", "story": story} for index, story in enumerate(stories)]
              + [{"seq": 99, "event": "story_upsert", "story": "B"}]}

    assert phase_lines_interleave(events, "A", "B") is interleave


@pytest.mark.parametrize(
    "a_spans, b_spans, before",
    [
        pytest.param(((0, 4),), ((5, 9),), True, id="A ending before B starts is before"),
        pytest.param(((0, 4),), ((4, 9),), True, id="A ending as B starts is before"),
        pytest.param(((0, 6),), ((5, 9),), False, id="A ending after B starts is not"),
    ],
)
def test_a_before_b(a_spans, b_spans, before):
    assert a_before_b(_status((1, 2), (6, 7), a_spans, b_spans), "A", "B") is before


def test_the_slugs_name_the_branches():
    assert {name: _slug(PARALLEL_TITLES[name]) for name in PARALLEL_SLUGS} == PARALLEL_SLUGS


def test_the_cases_are_registered():
    names = [case.name for case in CASES]

    assert names == list(PASSING)
    assert [name for name in names if name not in recorder.SCENARIOS or recorder.CHECKS.get(name) is not CHECKS[name]] == []
```

In `test_a_before_b`, story A's implement (1, 2) and story B's implement (6, 7) lie inside the spans given, so the spans decide.

- [ ] **Step 2: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_parallel_milestone.py -q`
Expected: FAIL at collection with `ModuleNotFoundError: No module named 'tests.scenario.parallel_milestone'`.

- [ ] **Step 3: Write `parallel_milestone.py`**

Run `uv run xarch where tests/scenario/parallel_milestone.py`. Then create `tests/scenario/parallel_milestone.py`:

```python
"""The `parallel_*` scenario family: two lanes that overlap in `implement`, one lane at a time, and a relaunch after one
lane escalated.

Re-expresses `tests/e2e/test_parallel_milestone.py` of the pinned `am`, on its parallel board: A (a1, a2) and B (b1,
b2) independent, C (c1) blocked by A. The stand-in's implement rendezvous makes lanes meet. The two-lane cases are
recorded in the lane form; where lane B parks when lane A escalates is pinned by two targeted holds, since `am` does not
fix it.
"""

from tests.scenario.drive import (
    Holds,
    Pin,
    answered_ok,
    board_state,
    data_of,
    finish_am,
    git_state,
    launches_by_card,
    milestone_args,
    ok_data,
    printed,
    run_am,
    run_dir,
    start_am,
    stop_group,
    wait_until,
)
from tests.scenario.fake_claude import RENDEZVOUS_COUNT_ENV, RENDEZVOUS_DIR_ENV, RENDEZVOUS_SUFFIX
from tests.scenario.lanes import lane_form, order_properties, phase_interval, story_span
from tests.scenario.milestone_run import (
    MilestoneCase,
    all_done,
    board_statuses,
    checked,
    contained,
    escalated_status,
    lane_order_failures,
    listed_run,
    main_unmoved,
    mark_review_fail,
    planned_branch,
    properties_failures,
    recorded_runs,
    run_id_of,
    run_properties,
    sides,
    subtask_statuses,
    worktree_of,
    write_union_attribute,
)
from tests.scenario.sandbox import Sandbox, add_card
from tests.scenario.story_run import INTEGRATION_BRANCH, branch_of

PARALLEL_TITLES = {
    "milestone": "Milestone 4: parallel stories under a fake claude",
    "A": "Story A: an independent root story",
    "B": "Story B: independent of story A",
    "C": "Story C: blocked by story A",
    "a1": "a1: first subtask of story A",
    "a2": "a2: second subtask of story A",
    "b1": "b1: first subtask of story B",
    "b2": "b2: second subtask of story B",
    "c1": "c1: only subtask of story C",
}
"""The parallel board's cards by name, with the titles of `am`'s `parallel_board` (conftest l. 391-428)."""

PARALLEL_SLUGS = {
    "a1": "a1-first-subtask-of",
    "a2": "a2-second-subtask-of",
    "b1": "b1-first-subtask-of",
    "b2": "b2-second-subtask-of",
    "c1": "c1-only-subtask-of",
}
"""The slug in each subtask's branch on the parallel board, by `am`'s rule (pin `dag.py` l. 58-87): the title
lower-cased, every run of other characters as `-`, cut to 24 characters at a dash."""

PARALLEL_ORDER = ("A", "B", "C")
"""The parallel board's stories in census order."""

SUBTASKS = ("a1", "a2", "b1", "b2", "c1")
"""The parallel board's subtasks in census order."""

RENDEZVOUS_FOLDER = "rendezvous"
"""The folder, in the sandbox's base folder, where each implement leaves its marker."""

JOURNAL_NAME = "journal.jsonl"
"""The file an `am` before 3.1.1 wrote a run's journal to, in its run folder; the production wiring writes none."""

TWO_LANE_PROPERTIES = ("implement_overlap", "phase_lines_interleave", "no_journal_file")
"""The case properties of `parallel_two_lanes`, beside `lanes.LANE_PROPERTIES`."""

SUBTASK_COUNT = 5
"""How many subtasks the parallel board has, so how many rendezvous markers a finished run leaves."""


def build_parallel_board(sandbox: Sandbox) -> dict[str, str]:
    """Write the union attribute, add the parallel board in conftest's order, and return its cards' ids by name."""
    write_union_attribute(sandbox)
    titles = PARALLEL_TITLES
    cards = {"milestone": add_card(sandbox, titles["milestone"])}
    cards["A"] = add_card(sandbox, titles["A"], parent=cards["milestone"])
    cards["B"] = add_card(sandbox, titles["B"], parent=cards["milestone"])
    cards["C"] = add_card(sandbox, titles["C"], parent=cards["milestone"], blocked_by=[cards["A"]])
    cards["a1"] = add_card(sandbox, titles["a1"], parent=cards["A"])
    cards["a2"] = add_card(sandbox, titles["a2"], parent=cards["A"], blocked_by=[cards["a1"]])
    cards["b1"] = add_card(sandbox, titles["b1"], parent=cards["B"])
    cards["b2"] = add_card(sandbox, titles["b2"], parent=cards["B"], blocked_by=[cards["b1"]])
    cards["c1"] = add_card(sandbox, titles["c1"], parent=cards["C"])
    return cards


def rendezvous_switches(sandbox: Sandbox, count: int) -> dict[str, str]:
    """The stand-in's variables that make each implement wait until `count` lanes have arrived."""
    return {RENDEZVOUS_DIR_ENV: str(sandbox.base / RENDEZVOUS_FOLDER), RENDEZVOUS_COUNT_ENV: str(count)}


def arrived(sandbox: Sandbox) -> int:
    """How many rendezvous markers the run left; their names hash a temporary path, so only the count is recorded."""
    folder = sandbox.base / RENDEZVOUS_FOLDER
    return len(list(folder.glob(f"*{RENDEZVOUS_SUFFIX}"))) if folder.is_dir() else 0


def implement_overlap(status_data: dict, first: str, second: str) -> bool:
    """Whether subtasks `first`'s and `second`'s `implement` phases' raw intervals intersect in `am status`."""
    (first_start, first_end), (second_start, second_end) = (phase_interval(status_data, card, "implement") for card in (first, second))
    if None in (first_start, first_end, second_start, second_end):
        return False
    return first_start <= second_end and second_start <= first_end


def phase_lines_interleave(events_data: dict, earlier_story: str, later_story: str) -> bool:
    """Whether, in `am events`' own order, `later_story`'s first `phase_upsert` comes before `earlier_story`'s last."""
    lines = [event for event in events_data.get("events") or [] if event.get("event") == "phase_upsert"]
    later = [event["seq"] for event in lines if event.get("story") == later_story]
    earlier = [event["seq"] for event in lines if event.get("story") == earlier_story]
    return bool(later and earlier) and min(later) < max(earlier)


def a_before_b(status_data: dict, first_story: str, second_story: str) -> bool:
    """Whether `first_story`'s latest phase end is no later than `second_story`'s earliest phase start (`am status`)."""
    _, first_end = story_span(status_data, first_story)
    second_start, _ = story_span(status_data, second_story)
    return first_end is not None and second_start is not None and first_end <= second_start


def _levels(data: dict) -> list:
    return [level.get("stories") for level in data.get("levels") or []]


def parallel_two_lanes_failures(value: dict) -> list[str]:
    """Every check of `parallel_two_lanes` the recording fails; empty when it passed."""
    cards = value["cards"]
    (run,) = value["commands"]
    data = data_of(run)
    after = value["git"]["after"]
    failures = lane_order_failures(value)
    if not answered_ok(run) or data.get("done") is not True or "escalated" in data:
        failures.append(f"run: {printed(run)}, expected exit 0, done, not escalated")
    if _levels(data) != [[cards["A"], cards["B"]], [cards["C"]]]:
        failures.append(f"levels: {_levels(data)}, expected A and B, then C")
    if data.get("completed") != [cards[name] for name in SUBTASKS]:
        failures.append(f"completed: {data.get('completed')}, expected a1, a2, b1, b2, c1")
    expected = {"branch": INTEGRATION_BRANCH, "worktree": worktree_of(after, INTEGRATION_BRANCH),
                "merged": [cards["A"], cards["B"], cards["C"]], "resolved": []}
    if data.get("integrated") != expected:
        failures.append(f"integrated: {data.get('integrated')}, expected {expected}")
    failures += contained(value, [(name, INTEGRATION_BRANCH, True) for name in ("a2", "b2", "c1")])
    if value["observed"]["rendezvous"] != SUBTASK_COUNT:
        failures.append(f"rendezvous: {value['observed']['rendezvous']} markers, expected {SUBTASK_COUNT}")
    failures += all_done(value)
    failures += contained(value, [("a1", "a2", True), ("b1", "b2", True), ("main", "b1", True), ("a1", "b1", False),
                                  ("a2", "c1", True), ("b2", "c1", False)])
    failures += main_unmoved(value)
    failures += properties_failures(value, TWO_LANE_PROPERTIES)
    return failures


def parallel_one_lane_failures(value: dict) -> list[str]:
    """Every check of `parallel_one_lane` the recording fails; empty when it passed."""
    (run,) = value["commands"]
    failures = []
    if not answered_ok(run) or data_of(run).get("done") is not True:
        failures.append(f"run: {printed(run)}, expected exit 0, done")
    if value["observed"]["rendezvous"] != SUBTASK_COUNT:
        failures.append(f"rendezvous: {value['observed']['rendezvous']} markers, expected {SUBTASK_COUNT}")
    failures += properties_failures(value, ("a_before_b",))
    return failures


def parallel_relaunch_after_escalation_failures(value: dict) -> list[str]:
    """Every check of `parallel_relaunch_after_escalation` the recording fails; empty when it passed."""
    cards = value["cards"]
    escalated, first, second = value["commands"]
    stopped, finished = data_of(first), data_of(second)
    done_first = value["observed"]["done_first"]
    after = value["git"]["after"]
    failures = lane_order_failures(value)
    if subtask_statuses(data_of(escalated)).get(cards["a1"]) != "escalated":
        failures.append(f"escalated: {printed(escalated)}, expected a1 escalated")
    if first["exit_code"] != 1 or cards["a1"] in done_first or cards["c1"] in done_first:
        failures.append(f"first: {printed(first)} with {done_first} done, expected exit 1 and neither a1 nor c1 done")
    if done_first != [cards["b1"]]:
        failures.append(f"done first: {done_first}, expected b1 alone, as the holds pin it")
    if stopped.get("stopped") != [{"story": cards["B"], "subtask": cards["b2"], "before_phase": "mark_in_progress"}]:
        failures.append(f"stopped: {stopped.get('stopped')}, expected b2 of story B parked before mark_in_progress")
    marked, found = planned_branch(cards, PARALLEL_SLUGS, "a1"), branch_of(after["branches"], cards["a1"])
    if found != marked:
        failures.append(f"branch: a1's branch is {found!r}, the marker named {marked!r}")
    if not answered_ok(second) or finished.get("done") is not True or finished.get("run_id") == stopped.get("run_id"):
        failures.append(f"second: {printed(second)}, expected exit 0, done, a new run id")
    if _levels(finished) != [[cards["A"], cards["B"]], [cards["C"]]]:
        failures.append(f"levels: {_levels(finished)}, expected A and B, then C")
    expected = [cards[name] for name in SUBTASKS if cards[name] not in done_first]
    if finished.get("completed") != expected:
        failures.append(f"completed: {finished.get('completed')}, expected {expected}, every subtask not done before")
    integrated = finished.get("integrated") or {}
    if (integrated.get("merged"), integrated.get("resolved")) != ([cards["A"], cards["B"], cards["C"]], []):
        failures.append(f"integrated: {integrated}, expected A, B, C merged and nothing resolved")
    names = {card: name for name, card in cards.items()}
    run_two = value["observed"]["launches"][1]
    again = {names.get(card, card) for card in done_first} & set(run_two)
    if not run_two or again or "c1" not in run_two:
        failures.append(f"run 2 launches: cards {sorted(run_two)}, expected some, c1 among them, none of {sorted(again)}")
    failures += all_done(value)
    failures += contained(value, [("a1", "a2", True), ("b1", "b2", True), ("a2", "c1", True)])
    failures += main_unmoved(value)
    failures += properties_failures(value)
    return failures


def _blockers(cards: dict[str, str]) -> dict[str, list[str]]:
    return {cards["C"]: [cards["A"]]}


def _story_order(cards: dict[str, str]) -> list[str]:
    return [cards[name] for name in PARALLEL_ORDER]


def parallel_two_lanes(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the parallel milestone with two lanes and an implement rendezvous of 2; return the body in the lane form."""
    cards = build_parallel_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2"), switches=rendezvous_switches(sandbox, 2))
    run_id = run_id_of(run)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    status_data, events_data = ok_data(runs[0]["reads"]["status"]), ok_data(runs[0]["reads"]["events"])
    properties = {
        **order_properties(status_data, events_data, _blockers(cards)),
        "implement_overlap": implement_overlap(status_data, cards["a1"], cards["b1"]),
        "phase_lines_interleave": phase_lines_interleave(events_data, cards["A"], cards["B"]),
        "no_journal_file": not (run_dir(sandbox, run_id) / JOURNAL_NAME).exists(),
    }
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "rendezvous": arrived(sandbox), "properties": [properties]},
    }
    return checked(lane_form(body, _story_order(cards)), parallel_two_lanes_failures)


def parallel_one_lane(sandbox: Sandbox, pin: Pin) -> dict:
    """Run the parallel milestone with one lane and a rendezvous of 1; return the body in the plain form."""
    cards = build_parallel_board(sandbox)
    before = board_state(sandbox), git_state(sandbox)
    run = run_am(sandbox, pin, *milestone_args(sandbox, cards["milestone"], "--max-concurrent", "1"), switches=rendezvous_switches(sandbox, 1))
    run_id = run_id_of(run)
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, [run_id])
    status_data = ok_data(runs[0]["reads"]["status"])
    properties = {**run_properties(runs, _blockers(cards))[0], "a_before_b": a_before_b(status_data, cards["A"], cards["B"])}
    body = {
        "cards": cards,
        "commands": [run],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {"launches": [launches_by_card(sandbox, run_id, cards)], "rendezvous": arrived(sandbox), "properties": [properties]},
    }
    return checked(body, parallel_one_lane_failures)


def parallel_relaunch_after_escalation(sandbox: Sandbox, pin: Pin) -> dict:
    """Run two lanes with a1's review failing, a1's review held until b1 is done and b2 is inside explore, b2's explore
    held until a1 is escalated; then relaunch without the rendezvous; return the body in the lane form."""
    cards = build_parallel_board(sandbox)
    marker = mark_review_fail(sandbox, planned_branch(cards, PARALLEL_SLUGS, "a1"))
    holds = Holds(sandbox, [(cards["a1"], "review"), (cards["b2"], "explore")])
    args = milestone_args(sandbox, cards["milestone"], "--max-concurrent", "2")
    before = board_state(sandbox), git_state(sandbox)
    process = start_am(sandbox, pin, *args, switches={**rendezvous_switches(sandbox, 2), **holds.switches})
    try:
        holds.wait_held(cards["a1"], "review")
        holds.wait_held(cards["b2"], "explore")
        wait_until(lambda: True if board_statuses(board_state(sandbox), cards)["b1"] == "done" else None, "b1 to be done on the board")
        holds.release(cards["a1"], "review")
        run_id = wait_until(lambda: listed_run(sandbox, pin), "the run to be listed")
        escalated = wait_until(lambda: escalated_status(sandbox, pin, run_id, cards["a1"]), "a1 to be escalated")
        holds.release(cards["b2"], "explore")
        first = finish_am(process, args)
    finally:
        if process.poll() is None:
            stop_group(process.pid)
            process.communicate()
        holds.release_all()
    statuses = board_statuses(board_state(sandbox), cards)
    done_first = [cards[name] for name in SUBTASKS if statuses[name] == "done"]
    marker.unlink()
    second = run_am(sandbox, pin, *args)
    run_ids = [run_id_of(first), run_id_of(second)]
    board, git_section = sides(before, sandbox)
    runs = recorded_runs(sandbox, pin, run_ids)
    body = {
        "cards": cards,
        "commands": [escalated, first, second],
        "streams": [],
        "runs": runs,
        "listing": run_am(sandbox, pin, "runs", "--repo-dir", str(sandbox.root)),
        "board": board,
        "git": git_section,
        "observed": {
            "launches": [launches_by_card(sandbox, run_id, cards) for run_id in dict.fromkeys(run_ids)],
            "rendezvous": arrived(sandbox),
            "done_first": done_first,
            "properties": run_properties(runs, _blockers(cards)),
        },
    }
    return checked(lane_form(body, _story_order(cards)), parallel_relaunch_after_escalation_failures)


CASES = (
    MilestoneCase(
        "parallel_two_lanes",
        runs="am run --milestone --max-concurrent 2 with an implement rendezvous of 2",
        leaves="done; levels [A, B], [C]; a1, a2, b1, b2, c1 completed and integrated; a1 and b1 overlap in implement; lane form",
        scenario=parallel_two_lanes,
        check=parallel_two_lanes_failures,
    ),
    MilestoneCase(
        "parallel_one_lane",
        runs="am run --milestone --max-concurrent 1 with an implement rendezvous of 1",
        leaves="done; five markers; story A's last phase ends no later than story B's first starts",
        scenario=parallel_one_lane,
        check=parallel_one_lane_failures,
    ),
    MilestoneCase(
        "parallel_relaunch_after_escalation",
        runs="two lanes with a1's review failing, held so lane B parks before b2's mark_in_progress; the marker removed; relaunched",
        leaves="escalated with b1 alone done and b2 parked before mark_in_progress; the relaunch completes a1, a2, b2, c1 and integrates",
        scenario=parallel_relaunch_after_escalation,
        check=parallel_relaunch_after_escalation_failures,
    ),
)
"""The family's cases, in the order they are recorded."""

SCENARIOS = {case.name: case.scenario for case in CASES}
"""Each case's scenario, by name."""

CHECKS = {case.name: case.check for case in CASES}
"""Each case's check, by name: every way a whole recording departs from what the runs must leave behind."""
```

- [ ] **Step 4: Register the family**

In `tests/scenario/recorder.py`, add `parallel_milestone` to the `from tests.scenario import ...` line, keeping it sorted. Add `**parallel_milestone.SCENARIOS,` after `**milestone_resume.SCENARIOS,` and `**parallel_milestone.CHECKS,` after `**milestone_resume.CHECKS,`. In `tests/scenario/test_recorder.py`, add `parallel_milestone` to the import, and set `families = [production_wiring.CASES, story_run.CASES, feed_contract.CASES, milestone_run.CASES, milestone_resume.CASES, parallel_milestone.CASES]`.

- [ ] **Step 5: Run the family's tests to see them pass**

Run: `uv run pytest tests/scenario/test_parallel_milestone.py tests/scenario/test_recorder.py -q`
Expected: PASS. If a row reports two failures, fix the builder, never the clause.

- [ ] **Step 6: Record the three scenarios against the pin**

Run: `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 3600 uv run python -m tests.scenario.recorder parallel_two_lanes parallel_one_lane parallel_relaunch_after_escalation`
Expected: three `recorded ...` lines, exit 0.

When one fails, follow Task 4 Step 6. If `parallel_one_lane` shows `the two passes differ` with the lanes' order in the diff, move it to the lane form as that step says, and say so in the commit. If `parallel_relaunch_after_escalation` fails `done first:` or `stopped:`, the holds did not pin lane B where `am`'s test assumes. Read the recorded statuses against pin `orchestrate.py` l. 1293 (where a stop parks a lane). Change the holds, never the clause. If no holds can pin it, the case goes to `NOT_RECORDED.md` (spec B6). Then check the pin is untouched.

- [ ] **Step 7: Write the failing map tests**

In `tests/scenario/test_recordings.py`, add the parallel file to `AM_TESTS`, after the resume entry:

```python
    "tests/e2e/test_parallel_milestone.py": [
        "test_two_lanes_overlap_in_implement_and_the_milestone_finishes",
        "test_one_lane_runs_the_level_s_stories_one_after_the_other",
        "test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection",
        "test_a_relaunch_after_the_escalation_finishes_and_skips_done_subtasks",
        "test_the_lanes_await_drive_subtask_async_on_the_runs_loop",
        "test_no_rendezvous_is_left_armed_for_later_tests",
    ],
```

Extend `UNRECORDED` with, after its last entry:

```python
    "test_the_lanes_await_drive_subtask_async_on_the_runs_loop": "parallel_lanes_await_async",
    "test_no_rendezvous_is_left_armed_for_later_tests": None,
```

Add after `test_every_test_left_unrecorded_has_a_reason_and_an_entry`:

```python
LANE_RECORDINGS = ("milestone_parked_continues", "resume_killed_milestone", "parallel_two_lanes", "parallel_relaunch_after_escalation")
"""The recordings made in the lane form: their lanes run at once."""


@pytest.mark.parametrize("name", LANE_RECORDINGS)
def test_the_lane_recordings_hold_their_properties(name):
    path = RECORDINGS_DIR / f"{name}.json"
    value = load(path)

    assert value["observed"]["order"] == "lanes"
    assert "<time:" not in path.read_text(encoding="utf-8")
    assert [held for properties in value["observed"]["properties"] for held in properties.values() if held is not True] == []


def test_the_one_lane_recording_has_story_a_before_story_b():
    value = load(RECORDINGS_DIR / "parallel_one_lane.json")

    assert value["observed"]["properties"][0]["a_before_b"] is True
```

Run: `uv run pytest tests/scenario/test_recordings.py -q`
Expected: FAIL with `KeyError: 'tests/e2e/test_parallel_milestone.py'` in the map test, and an `UNRECORDED` mismatch.

- [ ] **Step 8: Write the map section and the entry**

Append to `tests/scenario/TEST_MAP.md`:

```markdown

## tests/e2e/test_parallel_milestone.py

| `am` test | Scenario | What in its recording proves it |
|---|---|---|
| `test_two_lanes_overlap_in_implement_and_the_milestone_finishes` | `parallel_two_lanes` | `commands[0]`: done, not escalated, `levels` [A, B] then [C], `completed` [a1, a2, b1, b2, c1], `integrated` on `m3-integrate` in the worktree `git` shows for it, A, B, C merged and nothing resolved. `git.after.contains`: a2, b2 and c1 in `m3-integrate`; a1 in a2, b1 in b2, `main` in b1, a1 not in b1, a2 in c1, b2 not in c1. `observed.rendezvous` 5; every card `done`; `main` unmoved; `observed.properties` all true, `implement_overlap` among them (a1's and b1's implement intervals intersect). Not recorded: the `checkpoint_rows > 0` count of `am`'s private checkpoints table |
| `test_one_lane_runs_the_level_s_stories_one_after_the_other` | `parallel_one_lane` | `commands[0]` done; `observed.rendezvous` 5; `observed.properties[0].a_before_b`, computed from `am status`'s raw times (in place of `_load_run`): story A's last phase ends no later than story B's first starts |
| `test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection` | `parallel_two_lanes` | `observed.properties[0]`: `no_journal_file`, `events_strictly_increasing` (in `am events`' own order) and `phase_lines_interleave` (story B's first `phase_upsert` before story A's last). Not recorded: `rebuild_from_events` equal to the projection, which only `am`'s store writer can answer |
| `test_a_relaunch_after_the_escalation_finishes_and_skips_done_subtasks` | `parallel_relaunch_after_escalation` | Where lane B parks is pinned by two holds: a1's review waits until b1 is done and b2 is inside explore, and b2's explore waits until a1 is escalated (`commands[0]`). `commands[1]` exits 1; `observed.done_first` is [b1]; `stopped` has b2 before `mark_in_progress` (the step after explore). `commands[2]`: done under a new run id, `levels` [A, B] then [C], `completed` every subtask of A, B and C not in `done_first`, computed as `am`'s test computes it, `integrated.merged` [A, B, C]. `observed.launches[1]`: none for b1, some for c1. Every card `done`; a1 in a2, b1 in b2, a2 in c1; `main` unmoved; `observed.properties` all true |
| `test_the_lanes_await_drive_subtask_async_on_the_runs_loop` | not recorded | it spies on `am`'s private functions `cli.drive_subtask_async` and `cli.drive_subtask`; no command shows which function ran. That every subtask is driven and the run finishes is proved by `parallel_two_lanes` (`parallel_lanes_await_async`) |
| `test_no_rendezvous_is_left_armed_for_later_tests` | not recorded | hygiene of `am`'s in-process environment; a scenario sets the rendezvous per command in a fresh sandbox. No scenario to record |
```

Append to `tests/scenario/NOT_RECORDED.md`:

```markdown

## parallel_lanes_await_async

Re-expresses `tests/e2e/test_parallel_milestone.py::test_the_lanes_await_drive_subtask_async_on_the_runs_loop`, which
replaces `am`'s private functions `cli.drive_subtask_async` with a spy and `cli.drive_subtask` with one that fails, to
prove every lane awaits the first on the run's one event loop. Which of `am`'s functions ran is not shown by any
command, so only `am`'s internals could answer it. What a command can show, that every subtask is driven and the run
finishes, is proved by `parallel_two_lanes`.
```

- [ ] **Step 9: Run every gate**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q && uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass, no violation, no new `enforcement` finding.

- [ ] **Step 10: Commit**

```bash
git add tests/scenario/parallel_milestone.py tests/scenario/test_parallel_milestone.py tests/scenario/recorder.py tests/scenario/test_recorder.py \
  tests/scenario/test_recordings.py tests/scenario/TEST_MAP.md tests/scenario/NOT_RECORDED.md tests/scenario/recordings/parallel_two_lanes.json \
  tests/scenario/recordings/parallel_one_lane.json tests/scenario/recordings/parallel_relaunch_after_escalation.json
git commit -m "test: the parallel family, two lanes, one lane, relaunch after an escalation, recorded

recorded: parallel_two_lanes, parallel_one_lane, parallel_relaunch_after_escalation against am 74cc2a0, two identical
passes each; the two-lane cases in the lane form, with lane B's parking point pinned by two targeted holds. Not
recorded: parallel_lanes_await_async, which spies on am's private functions; the rendezvous hygiene test has no
scenario."
```

---
### Task 7: README, final verification and the closing commit

**Files:**
- Modify: `tests/scenario/README.md`: the file list (l. 5-18), the Families table (l. 145-153), "Order between processes" (l. 155-170), and "The test map" (l. 172-178)

**Interfaces:**
- Consumes: every name above; nothing new is produced.

- [ ] **Step 1: Update the file list**

In `tests/scenario/README.md`, replace the `fake_claude.py`, `drive.py` and families bullets with:

```markdown
- `fake_claude.py`: the scripted stand-in for `claude`, carried from `am`; its targeted hold (`FAKE_CLAUDE_HOLD_AT`)
  holds one named card in one named phase, or two cards in two phases.
- `drive.py`: what every scenario uses to drive `am` as a command and read what a run left behind: `run_am`, `start_am`
  and `finish_am`, `kill_am` (a `SIGKILL` of `am`'s process group), `Follower` for `am watch --follow`, `wait_until`,
  `Holds` (the targeted holds of one scenario), the board and git readers, `run_section`, `fake_log`,
  `launches_by_card`, `milestone_args` and `worktree_facts`.
- `lanes.py`: the lane form of a recording whose lanes ran at once (`lane_form`), and the orders `am` fixes, kept as
  named properties (`order_properties`).
```

and replace the families bullet with:

```markdown
- `production_wiring.py`, `story_run.py`, `feed_contract.py`, `milestone_run.py`, `milestone_resume.py`,
  `parallel_milestone.py`: the scenario families (see Families). `milestone_run.py` also holds what the three
  milestone families share.
```

- [ ] **Step 2: Extend the Families table**

Append these rows to the Families table:

```markdown
| `milestone_run.py`: `am`'s milestone board (as `story_run.py`) and its two-story board, A (a1) and B (b1) | `milestone_review_fail_relaunch`, `milestone_card_killed_in_plan`, `milestone_parked_continues` | `launches` (one `launches_by_card` per run), `between` (what a stop or a kill left: branches, b1's worktree status, c1's board status, or the launches), `properties` (the lane case) |
| `milestone_resume.py`: `am`'s merged-base board, A (a1) and B (b1) independent, C (c1) blocked by both, D (d1, d2, d3) | `resume_killed_milestone` | `launches`, `between` (the base's tip and merge count, the branches and the launches after the kill), `worktrees` (c1's and d3's status after the resume), `remotes`, `properties` |
| `parallel_milestone.py`: `am`'s parallel board, A (a1, a2) and B (b1, b2) independent, C (c1) blocked by A | `parallel_two_lanes`, `parallel_one_lane`, `parallel_relaunch_after_escalation` | `launches`, `rendezvous` (how many implement markers were left), `done_first` (the subtasks done after the escalation), `properties` |
```

Add, after the `wiring_usage_limit_waited` paragraph:

```markdown
The milestone families' cases take one to a few minutes per pass: each runs a whole milestone, and the two killed runs
also wait for the orphaned stand-in to finish before they resume.
```

- [ ] **Step 3: Rewrite "Order between processes"**

Replace the whole section body (everything from `Every case but one waits` down to the end of the paragraph ending `is reported, never masked.`) with:

```markdown
Most cases wait for each step before the next: a command's exit, a file the stand-in writes (a held phase's marker),
a status read that `wait_until` polls, or a line a follower prints. No case sleeps to order anything. Two kinds of case
do not run one step at a time.

`feed_snapshot_race` races, as `am`'s own test does: it takes a snapshot (`am runs --all-projects`) and starts a
follower from its `as_of_seq` while a write runs in the background. Where that snapshot lands, which runs it lists and
what its follower reads depend on timing, not on `am`. So the recording keeps neither that snapshot nor that
follower's lines: `commands` holds the two writes, the snapshot taken after the write and the final one-shot
`am watch --all`; `streams` holds the follower started after the write; `runs` holds both writes' runs. The contract
is kept instead as `observed.properties`, for each snapshot, every one of `feed_contract.RACE_PROPERTIES` computed from
the raw reads: `cursor_within_bounds`, `listing_matches_cursor`, `hello_agrees`, `feed_is_the_rest`, `partition` and
`since_seq_agrees`, each `true` in a passing recording.

The lane-form cases (`milestone_parked_continues`, `resume_killed_milestone`, `parallel_two_lanes`,
`parallel_relaunch_after_escalation`) run two or three stories at once. Within one lane `am` fixes the order: its
subtasks run one after the other, each through its phases in order. Between lanes it does not. Such a recording is
written in the lane form (`lanes.lane_form`), marked `observed.order: "lanes"`:

- each run's events, and the events of its `am events` read, are sorted by lane: the run's own events (`story` null)
  first, then each story in census order. Each lane keeps its own order; `seq` is renumbered 1..n, and `gseq` takes
  the run's raw `gseq`s in order;
- each git log is in graph order: depth first from the branch's tip, a first parent before a second;
- the linked worktrees follow the main one, sorted by branch, then path;
- nothing is dropped.

Their times are masked by `lane-time`, unranked, since ranks would shift with the interleaving. Every order between
lanes that `am` does promise is kept as a named property in `observed.properties`, one set per run. Each is computed
from the raw `am status` and `am events` reads before masking, and each is `true` in a passing recording:
`events_strictly_increasing`, `phases_in_order`, `subtasks_in_order` and `stories_after_blockers` for every lane-form
run, and the case-specific `implement_overlap`, `phase_lines_interleave` and `no_journal_file` (`parallel_two_lanes`).
`parallel_one_lane` runs one lane at a time and is recorded plainly, keeping `a_before_b` (story A ends before story B
starts) as its property.

Holds pin a point between processes that `am` does not fix. In `milestone_parked_continues` the holds are `am`'s own:
a1's review waits until b1 is in `plan`, and b1's plan waits until a1 is escalated. In
`parallel_relaunch_after_escalation`, `am`'s test reads where lane B parks out of the report; the case pins it
instead: a1's review waits until b1 is done and b2 is inside `explore`, and b2's explore waits until a1 is escalated.
`milestone_card_killed_in_plan` and `resume_killed_milestone` hold the stand-in inside a phase, `SIGKILL` `am`, release
the orphan and wait for its log line, then resume. Both start their first `am run` with `--isolation none`: under
`bwrap` (`--die-with-parent`), the held stand-in would die with `am` and never finish. `am resume` keeps the recorded
launcher.

One order comes from the board itself: `brd` reports `blocked_by` sorted by card id, and ids are random, so
`build_merged_base_board` draws B's id again until it sorts after A's. Every pass then merges C's base from A then B.

A real difference still fails. A property turns `false`, a lane's own order changes, or a count, a status or an
envelope differs. A difference the two-pass check still finds is reported, never masked.
```

- [ ] **Step 4: Update "The test map" section**

Replace its last sentence (`A later card appends its files ... that every recording but `one_card_run` is named in the map.`) with:

```markdown
A later card appends its files as new sections in the same shape. Card 03.0.2.2 added `test_milestone_run.py`,
`test_milestone_resume.py` and `test_parallel_milestone.py`; a row whose proof ends `Not recorded: ...` names the part
of `am`'s test that only `am`'s private tables answer. `test_recordings.py` checks the rows of the files it knows
(`AM_TESTS`), that every recording but `one_card_run` is named in the map, and that every `not recorded` row cites
exactly its own `NOT_RECORDED.md` entry (`UNRECORDED`), or none for a hygiene test of `am`'s own process.
```

- [ ] **Step 5: Run the suite without `am`**

Run: `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`
Expected: all pass, `0 skipped` (pytest prints no `skipped` count), no xfail.

- [ ] **Step 6: Record all seven again, as the closing check**

Leave a timestamp file to compare against: `touch /tmp/unlit-03-0-2-2-stamp`. Then run:

```bash
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin timeout 6000 uv run python -m tests.scenario.recorder milestone_review_fail_relaunch \
  milestone_card_killed_in_plan milestone_parked_continues resume_killed_milestone parallel_two_lanes parallel_one_lane \
  parallel_relaunch_after_escalation
```

Expected: seven `recorded ...` lines, exit 0. Then `git status --porcelain tests/scenario/recordings` prints nothing: a fresh recording equals the committed one. If a file changed, read `git diff` on it. That is a varying value or a lane order the earlier two passes happened to agree on: fix it as Task 4 Step 6 says, record again, and commit the fix with its reason.

Then run `uv run pytest tests/scenario -q` again: PASS.

- [ ] **Step 7: Check nothing outside the sandboxes moved**

Run:
`git -C /home/mtts/Code/agent-manager-pin status --porcelain`: prints nothing.
`git -C /home/mtts/Code/agent-manager-pin rev-parse --short HEAD`: prints `74cc2a0`.
`find ~/.local/share/agent-manager/runs -maxdepth 2 -name fake-claude.log -newer /tmp/unlit-03-0-2-2-stamp`: prints nothing. The stand-in writes that log into every run folder it serves, so a match would mean a scenario wrote to the real data folder. Other `am` runs of the maintainer may add folders there; they hold no `fake-claude.log`.

Then `rm /tmp/unlit-03-0-2-2-stamp`.

- [ ] **Step 8: Run every gate**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all pass; `xarch check --strict` reports no violation and no new `enforcement` finding.

Advisory, after the check is clean: `git diff --name-only e67c2cc | uv run xarch review --files-from - --pieces --format json`. If it refuses with exit 2 (no key), skip it. For a file it reads as doubtful, run `uv run xarch where <file>`. Then either leave it or move what does not fit, and say why in one line in the closing commit's body.

- [ ] **Step 9: Commit**

```bash
git add tests/scenario/README.md
git commit -m "docs: the milestone, resume and parallel families, the lane form and the targeted hold in the scenario README

recorded: milestone_review_fail_relaunch, milestone_card_killed_in_plan, milestone_parked_continues,
resume_killed_milestone, parallel_two_lanes, parallel_one_lane, parallel_relaunch_after_escalation against am 74cc2a0,
two identical passes each.
not recorded: resume_stale_checkpoint (plants a row in am's private checkpoints table), parallel_lanes_await_async
(spies on am's private functions); the kill-switch and rendezvous hygiene tests have no scenario.
new mask: lane-time, the unranked time of a lane-form recording, whose lanes interleave differently on each pass; the
real orders are kept as observed.properties.
stand-in: FAKE_CLAUDE_HOLD_AT, a targeted hold of one card in one phase or two cards in two phases.
The two killed runs start with --isolation none so the held stand-in outlives the SIGKILL of am."
```

---

## Self-review against the spec

- **B1** (targeted holds): Task 1. It covers the variable, its format, the folder requirement, the refusal beside `HOLD_PHASE_ENV`, the 120 s bound and its message, that the untargeted hold is off when the variable is set, and the docstring line. All four spec tests are there, plus a pinned-names test and a timeout test.
- **B2** (lane form and properties): Task 2, `lane_events`, `graph_order`, the worktree sort, `observed.order`, nothing dropped. `order_properties` covers the four properties and skips a missing side. All four spec tests are there, plus the Review Focus tests. Deviation (no `story_order` argument; blockers by id) is stated above.
- **B3** (`Holds`, `kill_am`, `launches_by_card`, `milestone_args`): Task 3, all three spec tests, plus `release_all` with nothing held and `milestone_args`. Deviation (`kill_am` takes `args`) is stated above.
- **B4** (`lane-time`): Task 2 Steps 5-8, after `heartbeat` in `MASKS`, only when `observed.order == "lanes"`, with the README row and the "why" bullet.
- **B5.1**: Task 4, all three cases with every clause of the table as one check line, and a test row per clause. The kill uses `--isolation none` and `SIGKILL`; the orphan is awaited before `resume`.
- **B5.2**: Task 5, every clause; the run-id probe is not recorded. `checkpoint_rows` is named as not recorded in the map row. The merged-base board redraws B until A's id sorts first, so `bases` reads `[A, B]` on every pass (`test_the_merged_base_board_puts_a_before_b_in_c_s_blockers`).
- **B5.3**: Task 6, all three cases, the rendezvous count, the holds that pin lane B (b2 parked before `mark_in_progress`), and `completed` computed from `done_first`.
- **Branch names before a run**: the `MILESTONE_SLUGS`, `TWO_STORY_SLUGS` and `PARALLEL_SLUGS` tables, each with a docstring citing pin `dag.py`. Each marker check compares `branch_of` with `planned_branch`. The `test_the_slugs_name_the_branches` tests re-derive each slug from its title.
- **Boards**: the milestone board (`story_run.build_board`), two-story, merged-base and parallel boards, in conftest's order, with the union attribute written first where conftest writes it.
- **B6**: the three map sections (Tasks 4-6), both `NOT_RECORDED.md` entries, and the hygiene rows with no entry.
- **B7**: the registry order is wiring, story, feed, then the run, resume and parallel families (Tasks 4-6, `test_recorder.py`).
- **B8**: a failing check raises `RecordingError(failures[0])` through `checked`; a hold never reached raises `timed out waiting for <short>:<phase> held` (`Holds.wait_held`). Every child is stopped and every hold released in a `finally`. The stand-in's refusals and its 120 s bound are Task 1.
- **Tests table**: every row has its test. `test_recordings.py` gains `AM_TESTS` (12 names), the `UNRECORDED` reshape and `test_the_lane_recordings_hold_their_properties` (with `parallel_one_lane`'s `a_before_b`).
- **README**: Task 2 (masks) and Task 7 (files, families, order between processes, test map).
- **Verification before finishing**: Task 7 Steps 5-8.
<!-- task-pipeline: validated -->
