# 03.5.9.4 replay: the milestone, story and parallel families

Card `3c8f5d48`, story S9 ("The replay") of milestone 5, the fourth of its seven cards; blocked by `7cdbb736`
(03.5.9.3, the one-card, wiring and integrate families), which is done on this branch (`42cd3d3`). Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling specs this card builds on are
`docs/superpowers/specs/03-5-9-2-replay-the-39a191fc.md` (**R2**) and
`docs/superpowers/specs/03-5-9-3-replay-the-one-7cdbb736.md` (**R3**). `<name>.json:N` is line `N` of
`tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay every scenario of the milestone, story and parallel families (M5 §7 l. 163-166) against `unlit`; make each equal
its recording's expected form, or, where a decided difference or a non-reproducible form keeps it from being compared,
run its own checks against `unlit` and record why in the replay map. Fix the one `unlit` defect the family exposes.

The nine scenarios, whose rows in `docs/project/engine-test-map/replay.md` now read
`left | card 03.5.9.4, milestone, story and parallel`:

- `story_*` (2, `tests/scenario/story_run.py`): `story_blocked_refused`, `story_two_in_sequence`;
- `milestone_*` (3, `tests/scenario/milestone_run.py`): `milestone_review_fail_relaunch`,
  `milestone_card_killed_in_plan`, `milestone_parked_continues`;
- `resume_killed_milestone` (1, `tests/scenario/milestone_resume.py`);
- `parallel_*` (3, `tests/scenario/parallel_milestone.py`): `parallel_two_lanes`, `parallel_one_lane`,
  `parallel_relaunch_after_escalation`.

`story_detached_pause_resume` is not this card's: its row stays `left | card 03.5.9.6, ...` (M5 §7 l. 166 puts
`story_detached_*` in the live and detached family).

Observable result: `uv run pytest tests/scenario -k "milestone or story or parallel or resume_killed" -q` passes; every
one of the nine runs either as `test_the_replay_matches_its_recording[<name>]` or as
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`, and none of the nine rows still names card
03.5.9.4 as the card that will replay it.

## 2. What the exploration measured

Each scenario was run through `replay()` against `unlit`, checked with its own check, and compared with
`expected_form()` under the expectations already in `EXPECTATIONS`:

| scenario | own check | form vs expected | class (M5 §7 l. 154-157) |
|---|---|---|---|
| `story_blocked_refused` | passes | equal | none |
| `story_two_in_sequence` | passes | equal, 4 runs | none |
| `milestone_card_killed_in_plan` | passes | equal, 4 runs | none |
| `parallel_two_lanes` | passes | equal, 4 runs | none |
| `milestone_review_fail_relaunch` | passes | 3492 diff lines | decided deviation (plan check) |
| `milestone_parked_continues` | passes | 2317 diff lines | decided deviation (plan check) |
| `parallel_relaunch_after_escalation` | passes | 5428 diff lines | decided deviation (plan check) |
| `parallel_one_lane` | passes | 156, 32, 29, 32, 160 diff lines over 5 runs | not reproducible (section 5.4) |
| `resume_killed_milestone` | raises | not reached | `unlit` defect (section 5.1) |

- **The plan-check three.** A relaunched or resumed card reuses its worktree, finds its own validated plan there and
  skips `spec`, `validate_spec`, `plan` and `validate_plan`: the decided deviation
  [The plan check looks in the worktree the plan phase writes to](../../project/engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to)
  (`docs/project/engine-deviations.md:767`). The launches list lacks those phases, the card's done comment names the
  found plan's absolute path and no `spec:` line (`unlit/modules/runs/application/logic/comments.py:156-158` prints a
  spec line only when a spec result exists), `as_of_seq` and every later sequence number shift (for example 156 against
  138), and the sha ranks of `git log` shift with them. No rewrite of the recording expresses a run with fewer events;
  this is `contract_resume`'s case (replay map, Findings 1).
- **`parallel_one_lane`.** Only the order of commits in the integrate branch's `git log`, and so the `<sha:N>` ranks the
  frozen mask hands out by first appearance, varies between runs: commits of concurrent lanes that land in the same
  second tie, and which second each lands in follows real time. No spec skip is involved. The replay of the same
  `unlit` commit is not reproducible against any one recording.
- **`resume_killed_milestone`.** The second command, `resume`, exits 3 with `NoRunOpenError` ("this process holds no run
  to record into"); the replay raises `RecordingError`. Section 5.1 traces it.

The exploration is evidence, not the proof: the plan re-runs every replay (section 7).

## 3. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks (`masking.py`),
  checks, scenario functions and the stand-in (`fake_claude.py`) are never edited (M5 §7 l. 142-153, §7a l. 169-174,
  §10 Call 5 l. 215; card). Section 4 says which existing replay files change and why.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 146).
- A difference is (a) an `unlit` defect: fixed in the owning module, failing test first; (b) an `am` defect or decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` naming the scenario and the
  recording's line, and the replay's expected form says so; (c) a mask that hid something: a `## Findings` entry in the
  replay map, never a widened mask (M5 §7 l. 154-157).
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason
  (M5 §7 l. 158-159).
- A fix may touch `unlit` code in any of the four modules and the composition root, failing test first (M5 §7a
  l. 170-171). Another module is reached only through its `contract/`; a use case `runs` needs that is missing from
  `runstore`'s contract is added there as a small change with its own test, and the map says so (card; M5 §3 l. 60-63).
- A port lands only with its first user; the dead-code guard refuses one no application file names (M5 §3 l. 74-75).
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card (M5 §7a l. 172-174).
- The engine speaks as `unlit` (P3 §5 l. 112-119); no other word changes.
- Waits are on events, files and pids, never a time budget (M5 §7 l. 160-161; `tests/architecture/test_no_wall_clock.py`).
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §7 l. 150-153, §10 Call 6 l. 216).
- No `#` comments, contract-only docstrings, no skip or xfail, no private name reached from a test; never loosen a guard,
  a gate, the profile or an existing test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

Run `uv run xarch where <path>` before creating any file. The placements below were checked:
`tests/modules/runstore/application/*` and `tests/modules/runs/application/services/*` are the integration tier,
`tests/modules/runstore/adapters/*` the unit tier, `tests/acceptance/*` the acceptance tier (fakes not allowed),
`tests/scenario/*` the scenario tier.

| File | Change |
|---|---|
| `unlit/modules/runstore/contract/commands.py`, `contract/results.py`, `contract/__init__.py` | `ShowRunCheckpoint` and its result alias (section 5.1). |
| `unlit/modules/runstore/application/ports/run_reads.py`, `adapters/db_run_reads.py` | `RunReads.latest_run_checkpoint` (section 5.1). |
| `unlit/modules/runstore/application/services/record_read_service.py`, `application/controller.py` | `show_run_checkpoint` (section 5.1). |
| `tests/fakes/fake_run_reads.py` | Answers `latest_run_checkpoint` like its other reads (given value or raised error). |
| `unlit/modules/runs/application/ports/run_records.py`, `unlit/bootstrap/runstore_run_records.py` | `RunRecords.run_checkpoint`; `latest_turn_checkpoint` removed (section 5.1). |
| `unlit/modules/runs/application/services/milestone_resume_service.py`, `milestone_engine_service.py` | The resume reads its checkpoints by run id, with nothing held (section 5.1). |
| `tests/fakes/fake_run_records.py` | `run_checkpoint`; the held-run reads refuse when nothing is held (section 5.2). |
| `tests/modules/runs/application/ports/test_run_records.py` | `test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn` reads `latest_checkpoint` and `latest_turn_checkpoint` on a fake that holds nothing; both change under 5.1 and 5.2: it reads through `run_checkpoint` (with and without `turn_only`) and a held fake for `latest_checkpoint`, same expectations (section 6.1). |
| `tests/scenario/replay_subject.py` (R1's) | `REPLAYED` and `CHECKED_ONLY` gain names (section 5.3). Nothing else. |
| `docs/project/engine-deviations.md` | The plan-check section's **Milestone 5** bullet names the three scenarios (section 5.5). |
| `docs/project/engine-test-map/replay.md` | The nine rows and the Findings (section 8). |

No change to `masking.py`, a recording, a check, a scenario module or the stand-in. `replay_expected.py` and
`test_replay_runs.py` change only if the plan's re-run shows a difference that a decided deviation explains and an
expectation can express (section 6.4).

**Why R1's file changes** (as R2 §3, R2 §10 Call 1, R3 §4). `test_the_replay_map_has_one_row_per_scenario` requires the
non-`left` rows of the map, in order, to equal `REPLAYED`, and `test_a_scenario_whose_form_is_left_still_passes_its_checks`
is parametrised over `CHECKED_ONLY`; no row can leave `left` and no checks can run without these tuples growing. The
frozen set is every file under `tests/scenario/` that is not a `replay_*.py` or `test_replay_*.py` file:
`git diff main -- tests/scenario` touches nothing else. If the maintainer reads "no existing file there is modified"
literally, the card stops here.

## 5. Behaviour

### 5.1 A milestone resume reads its checkpoints with nothing held (the `unlit` fix)

**The defect.** `MilestoneEngineService.recorded` (`unlit/modules/runs/application/services/milestone_engine_service.py:86`)
promises, on a resume, that the checkpoints of every open card are read first, before the hold, with nothing held
(its docstring, l. 89-94), and it does read them before `self._records.hold(...)` (l. 109-111 against l. 114). The read
goes `MilestoneResumeService.resume_point` → `RunRecords.latest_checkpoint` → `RunstoreRunRecords.latest_checkpoint`
(`unlit/bootstrap/runstore_run_records.py:211`) → runstore's `show_checkpoint` (`application/controller.py:386`), which
reads the store of the newest open hold of this process (`adapters/db_run_holds.py:165-168`, `_current` l. 213-217) and
refuses with `NoRunOpenError` when there is none. A fresh `unlit resume` of a milestone holds nothing at that point, so
every milestone resume with at least one open card fails with exit 3 before it does anything. The unit tests did not
catch it: `FakeRunRecords.latest_checkpoint` answers whether a hold is open or not.

`am` reads the checkpoints from the store it opened for the run id, before the lease
(`/home/mtts/Code/agent-manager-pin/src/agent_manager/orchestrate.py:2005-2013`). The fix restores that contract; it is
not a deviation from `am`, so it gets no section in `engine-deviations.md`, only a note in the scenario's map row.

**`runstore` contract (new use case).**

- `ShowRunCheckpoint(run_id: str, card_id: str, turn_only: bool = False)`: the highest-`seq` checkpoint of `card_id` in
  the run `run_id`, any reason, or of reason `turn` only with `turn_only`. It needs no hold and reads no other run.
- `controller.show_run_checkpoint(cmd) -> ShowRunCheckpointResult`, where
  `ShowRunCheckpointResult = CheckpointShown | ReadRefused`: `CheckpointShown(saved)` with the checkpoint as
  `show_checkpoint` gives it (`SavedEntry`), `CheckpointShown(None)` when the run holds none for the card (an unknown run
  included); `ReadRefused(kind, message)` for a store refusal (`StoreBusyError` and the other `_REFUSED` errors), as
  `show_open_checkpoint` does. It answers the same whether or not this process holds a run.
- Served by `RecordReadService.run_checkpoint(cmd)` over `RunReads.latest_run_checkpoint(run_id, card_id, *, turn_only)`,
  which `DbRunReads` answers in one reading connection from the checkpoint queries `DbRunStore` already uses for the
  held run (`latest_checkpoint` / `latest_turn_checkpoint` of the checkpoints port).
- `ShowCheckpoint` and `show_checkpoint` are unchanged (the card resume still reads inside its hold,
  `task_resume_service.py:84`).

**`runs`.**

- `RunRecords.run_checkpoint(run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None`: the
  highest-`seq` checkpoint of `card_id` in the run `run_id` (of reason `turn` only with `turn_only`), or `None`; reads
  only, and needs no hold. `RunstoreRunRecords` serves it through `ShowRunCheckpoint`, a refusal raised as
  `RecordsRefusedError(kind, message)` as `_shown` does.
- `MilestoneResumeService.resume_point(run_id, card_id, workflow, digest)` and
  `resume_checkpoints(run_id, cards, digests)` read through `run_checkpoint` with the run id; their answers and
  refusals are otherwise unchanged (no checkpoint or a newest `done` is `None`; a mismatched digest is
  `CheckpointMismatchError`; a newest checkpoint with no pending phase rewinds to the newest `turn` one).
- `MilestoneEngineService.recorded` passes `pre.run_id`; its docstring stays true as written.
- `RunRecords.latest_turn_checkpoint` has no user left: it is removed from the port, `RunstoreRunRecords` and
  `FakeRunRecords`. `RunRecords.latest_checkpoint` stays, its docstring saying it reads the run this process holds.

Observable: `unlit resume <run>` of a killed milestone run holding open cards gets past the checkpoint read; a stale
checkpoint is still refused with nothing held, refreshed or written (the docstring's promise, now true against the real
store).

### 5.2 The fake keeps the hold semantics the adapter has

`FakeRunRecords.latest_checkpoint` raises `RecordsRefusedError("NoRunOpenError", ...)` when the fake is not holding,
as `RunstoreRunRecords` does; `FakeRunRecords.run_checkpoint(run_id, card_id, *, turn_only=False)` answers from its
`checkpoints` filtered by `run_id` and `card_id`, holding or not. This is a tightening, not a loosening: a test that
read a held-run checkpoint outside a hold was passing on a fake that disagreed with the adapter.

### 5.3 `REPLAYED` and `CHECKED_ONLY`

`REPLAYED` gains the scenarios whose replay equals the expected form on every re-run (section 7); by the exploration,
`story_blocked_refused`, `story_two_in_sequence`, `milestone_card_killed_in_plan`, `parallel_two_lanes`, and
`resume_killed_milestone` if section 6.3 finds it equal. The order of `REPLAYED` is the order of the non-`left` rows of
the replay map, which the map test requires: the two `story_*` names after `wiring_usage_limit_waited`, the
milestone and parallel names after `feed_since_seq_resume`, in the map's row order.

`CHECKED_ONLY` gains `milestone_review_fail_relaunch`, `milestone_parked_continues`, `parallel_one_lane`,
`parallel_relaunch_after_escalation` (and `resume_killed_milestone` if section 6.3 puts it there). No name is in both
tuples; every one of the nine is in exactly one.

### 5.4 What a form that is not reproducible becomes

A scenario whose replay against the same `unlit` commit gives different masked forms on different runs cannot be
`replayed` or `deviation`: the comparison would flake in CI's `scenario` job. Widening the mask is forbidden (card,
M5 §7 l. 157), and an expectation rewrites only the recording, so neither can make it reproducible. It goes to
`CHECKED_ONLY` with a `left` row and a Findings entry (section 8). This applies to `parallel_one_lane` and to any other
scenario of the family whose re-runs disagree.

### 5.5 The plan-check deviation names the three scenarios

`docs/project/engine-deviations.md`, section `## The plan check looks in the worktree the plan phase writes to`, heading
unchanged (its anchor is linked): the **Milestone 5** bullet also names `milestone_review_fail_relaunch`,
`milestone_parked_continues` and `parallel_relaunch_after_escalation`, each with the card that skips and the line of
the recording where `am`'s done comment for that card carries `spec: docs/...` (for example
`milestone_parked_continues.json:62` or `:172`, `parallel_relaunch_after_escalation.json:102`; the implementer reads the
diff to name the right card and line in each), and says the replay runs their own checks against `unlit`
(`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`) and the replay map leaves their form. No new
section: no new difference is decided.

## 6. Tests

### 6.1 The fix, failing test first

Written before section 5.1's code; each fails before it and passes after.

| Test | Tier and why | Proves |
|---|---|---|
| `tests/modules/runs/application/services/test_milestone_engine_service.py::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens` (existing) | integration (folder); unchanged test, now against the fake of 5.2 | fails once the fake refuses held-run reads outside a hold, until 5.1 reads by run id |
| same file, new: `test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held` | integration; the service with fakes | the checkpoints handed on are run `pre.run_id`'s: a checkpoint of the same card saved under another run id is not read; the reads happen before the hold |
| `tests/modules/runs/application/services/test_milestone_resume_service.py`: the existing `resume_point` / `resume_checkpoints` cases take a run id; new case `test_resume_point_reads_only_the_named_run` | integration | the run id selects the run; the rewind to `turn` reads the same run |
| `tests/modules/runstore/application/test_show_run_checkpoint.py` (new), parametrised like `test_show_open_checkpoint.py` | integration (folder); the controller with `FakeRunReads` | `CheckpointShown(None)`, `CheckpointShown(SavedEntry(...))`, `turn_only` passed through, `ReadRefused("StoreBusyError", ...)` |
| `tests/modules/runstore/adapters/test_db_run_reads.py`, new cases | unit (folder); the adapter over a real SQLite file as its other cases | newest of the run by `seq`; `turn_only`; another run's checkpoint of the same card is not returned; unknown run is `None` |
| `tests/acceptance/test_composition.py` (or a new `tests/acceptance/test_*.py`), new: a checkpoint saved under a hold is read back by `RunstoreRunRecords.run_checkpoint` after the hold is released | acceptance; the composition root's real runstore, the path the defect lived on, which no fake can stand for | the read needs no hold, end to end through `app.runstore` |
| `tests/modules/runs/application/services/test_milestone_resume_service.py`, new: `test_a_held_run_checkpoint_read_outside_a_hold_is_refused` | integration; pins the fake's 5.2 semantics where the service tests rely on them (no test file may live in `tests/fakes/`, `xarch where` says it is the fakes' folder) | `FakeRunRecords.latest_checkpoint` outside `hold` raises `RecordsRefusedError` with kind `NoRunOpenError`, as `RunstoreRunRecords` does over the real store |

The existing test `test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn` (`tests/modules/runs/application/ports/test_run_records.py`) reads the removed `latest_turn_checkpoint` and a hold-less `latest_checkpoint`; it is rewritten to read the fake through `run_checkpoint` (and `latest_checkpoint` inside a hold) with the same expected checkpoints, not loosened.

The scenario `resume_killed_milestone` is the end-to-end proof (6.2).

### 6.2 The replays (scenario tier, CI `scenario` job)

`test_the_replay_matches_its_recording[<name>]` for each name added to `REPLAYED`, and
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each added to `CHECKED_ONLY`. Scenario tier
because the proof is the whole run through the real wiring, real git and the real board with the scripted stand-in.
`test_as_am_undoes_as_unlit[<name>]` runs for each name added to `REPLAYED`; if it fails for one, that is a finding
(section 6.4), never a changed rename.

### 6.3 `resume_killed_milestone` after the fix

Re-run it. Its own check (`milestone_resume.py`, which expects `c1`'s `plan` twice and `d3`'s `implement` twice) must
pass against `unlit`. Then:

- form equal to the expected form on every re-run: `REPLAYED`, verdict by the expectations it needs;
- differs only as the plan-check deviation decides (a skip of `spec` to `validate_plan` by a card whose worktree holds
  its validated plan): `CHECKED_ONLY`, `left`, its name and line added to 5.5's bullet;
- its own check fails, or any other difference: classify by section 6.4.

### 6.4 If a re-run shows a difference the exploration did not

Classify it by section 3's rule. An `unlit` defect gets a failing test first in the tier its owning module's folder
gives it, the fix there, a deviation section only if it departs from `am`, and a note in the scenario's map row. A
decided difference an expectation can express (a rewrite of the recording's form, never of the replay's) gets an
`Expectation` in `replay_expected.py` naming its deviation section, with cases in
`test_each_expectation_rewrites_only_its_form` written first. A hiding mask or a non-reproducible form is a `## Findings`
entry ending with what closes it. A difference only a frozen-contract change could remove stops the card.

## 7. Verification

- Each of the nine replays runs at least three times against the final commit; a name goes in `REPLAYED` only if every
  run equals the expected form. Report the diff line counts of any that do not.
- `timeout 3600 uv run pytest tests/scenario -k "milestone or story or parallel or resume_killed" -q`: report the counts
  and the test ids it ran (the replays and checked-only cases of the nine, and the frozen recording tests whose names
  match, `story_detached_pause_resume`'s recording test among them).
- `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not
  test_a_scenario_whose_form"`: the fast support tests, the map test included.
- `uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q`.
- The three gates.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.

## 8. The replay map

The nine rows of `docs/project/engine-test-map/replay.md`:

- a name in `REPLAYED`: `unlit test` column `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`;
  verdict `deviation` with a link for each expectation that changes its recording (checked by dropping it: the expected
  form with it differs from the one without), `replayed` only if none does. By the exploration these need at least
  run tree and ISO datetimes, as the `integrate_*` rows. `resume_killed_milestone`'s note adds
  "`unlit` fix: a milestone resume reads its checkpoints by run id, with nothing held".
- a name in `CHECKED_ONLY`: verdict `left`, empty `unlit test` column, note starting `card 03.5.9.4, ` (the map test's
  pattern), giving the reason and naming
  `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`, as the `contract_resume` row does; the three
  plan-check rows link the plan-check deviation.

`## Findings`:

- The first line names `3c8f5d48` beside `77cfa7d5`, `39a191fc` and `7cdbb736` as replays that showed no difference a
  mask hid.
- A new entry: the forms of `milestone_review_fail_relaunch`, `milestone_parked_continues` and
  `parallel_relaunch_after_escalation` are left for the plan-check deviation, as entry 1 for `contract_resume`, with the
  recording lines of 5.5. Ends `Milestone 5, the maintainer's call.`
- A new entry: `parallel_one_lane`'s form is not reproducible: the integrate branch's `git log` order, and so the
  `<sha:N>` ranks the mask gives, follows which second each concurrent lane's commits land in (the measured diff counts
  of section 7); its own checks still run. Ends `Milestone 5, the maintainer's call.` Any other scenario of the family
  found non-reproducible joins this entry.

## 9. Calls for the maintainer

1. **R1's replay files are extended, not frozen** (as R2 Call 1, R3 Call 1).
2. **The fix adds a hold-free checkpoint read to `runstore`'s contract** rather than moving the read inside the hold.
   Moving it would take the lease (and possibly displace a dead holder) before a stale checkpoint is refused, against
   `recorded`'s contract and `am`'s order.
3. **Decided-deviation scenarios are checked, not compared** (as `contract_resume`). The alternative, an expectation
   that rewrites a whole run's events, would be a second implementation of the engine inside the replay.
4. **A non-reproducible form is `left` with a finding**, not a flaky `REPLAYED` case and not a wider mask.

## 10. Out of scope

- `story_detached_pause_resume` (card 03.5.9.6) and every other family's rows: 03.5.9.5 (board), 03.5.9.6 (live,
  detached, signals), 03.5.9.7 (multi-process and store).
- Making the plan check skip less, or the parallel `git log` order deterministic: both are the maintainer's calls
  recorded as findings.
- The card resume's checkpoint read (`task_resume_service.py:84`), which reads inside its hold and works.
- Any edit to `masking.py`, a recording, a check, a scenario module or the stand-in.
- The map README's milestone 5 section and the done-when list (card 03.5.10.1).

## 11. Risks

- The family's replays take from seconds to several minutes each, about ten minutes in parallel and longer serially;
  give every family run `timeout 3600`, and three re-runs per scenario cost the most time of the card.
- `parallel_two_lanes` was equal over four runs but has concurrent lanes too; if it disagrees once in section 7's
  re-runs it follows section 5.4.
- After the fix `resume_killed_milestone` may meet the plan-check skip or a second defect; section 6.3 decides.
- Siblings extend `REPLAYED`, `CHECKED_ONLY`, the deviations file and the map in parallel; one name per line and one
  table row per scenario keep the merges mechanical.
