<!-- The spec, prepended verbatim; the plan follows the rule below. -->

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

---

# 03.5.9.4 Replay: the milestone, story and parallel families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the nine milestone, story and parallel scenarios against `unlit` (each `REPLAYED` or `CHECKED_ONLY`),
and fix the one `unlit` defect they expose: a milestone resume that reads its checkpoints with nothing held.

**Architecture:** `runstore` gains a hold-free use case, `ShowRunCheckpoint(run_id, card_id, turn_only)`, served by
`RecordReadService` over a new `RunReads.latest_run_checkpoint`. `runs`' port `RunRecords` gains `run_checkpoint(run_id,
card_id, *, turn_only)`, served by `RunstoreRunRecords` through that use case; `MilestoneResumeService` reads by run id,
and `RunRecords.latest_turn_checkpoint` is removed. `FakeRunRecords` refuses held-run reads outside a hold, as the real
adapter does. Then the nine replays are re-run, classified into `REPLAYED` / `CHECKED_ONLY`, and recorded in the replay
map and the plan-check deviation section.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff` (line length 140), `xarch`, SQLite.

**Spec:** `docs/superpowers/specs/03-5-9-4-replay-the-3c8f5d48.md` (prepended above).

## Global Constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, `masking.py`, checks,
  scenario functions and `fake_claude.py` are never edited. This plan creates no file under `tests/scenario/`.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.
- Another module is reached only through its `contract/`; `runs` reaches `runstore` only via `unlit/bootstrap/`.
- A port lands only with its first user (the dead-code guard refuses one no application file names).
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card.
- The engine speaks as `unlit`; no other word changes.
- Waits are on events, files and pids, never a time budget; no test asserts on the wall clock.
- The replay runs in CI's `scenario` job, never under `uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only; no skip or xfail;
  no private name reached from a test; never loosen a guard, a gate, the profile or an existing test.
- Run `uv run xarch where <path>` before creating any file.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.
- Every family run of the replays gets `timeout 3600`. Never `pkill`/`killall`; only signal a PID you recorded.
- Never `git stash` bare; use a WIP commit to set work aside.

## Review Focus

1. **A resume of a run whose card also has checkpoints under another run id** (a card relaunched by a later run, then
   that earlier run resumed): the resume must read only its own run's checkpoints. Pinned by Task 3's
   `test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held` and `test_resume_point_reads_only_the_named_run`,
   and Task 1's adapter case `test_a_run_checkpoint_is_the_named_runs_newest`.
2. **A checkpoint read when the run database does not exist yet** (a fresh data folder): it must answer `None` and create
   nothing. Pinned by Task 1's `test_a_run_checkpoint_of_a_missing_database_is_none_and_creates_nothing`.
3. **A busy store during the resume's checkpoint read**: refused as `ReadRefused("StoreBusyError", ...)` by the
   controller, raised as `RecordsRefusedError` by `runs`, never a traceback. Pinned by Task 1's controller case
   `refused`; `RunstoreRunRecords.run_checkpoint` passes the result through the existing `_shown`, whose `ReadRefused`
   branch raises `RecordsRefusedError(kind, message)` (no test tier mirrors `unlit/bootstrap/`, so the acceptance test
   of Task 2 is the end-to-end proof of the wiring).
4. **The hold-free read after the run's hold was released** (the exact path of a killed-then-resumed process): it must
   still see the checkpoint saved under the hold. Pinned by Task 2's acceptance test
   `test_a_run_checkpoint_saved_under_a_hold_is_read_back_with_nothing_held`.
5. **A card resume (`unlit resume` of a task run) still reading inside its hold**: unchanged; the fake's tightening must
   not break it. Pinned by the existing `tests/modules/runs/application/services/test_task_resume_service.py`, run in
   Task 3 Step 8.

---

### Task 1: `runstore` — the hold-free use case `ShowRunCheckpoint`

**Files:**
- Modify: `unlit/modules/runstore/contract/commands.py` (after `ShowCheckpoint`, ~l. 252-258)
- Modify: `unlit/modules/runstore/contract/results.py` (after `ListCheckpointCardsResult`, ~l. 363)
- Modify: `unlit/modules/runstore/contract/__init__.py` (imports and `__all__`)
- Modify: `unlit/modules/runstore/application/ports/run_reads.py`
- Modify: `unlit/modules/runstore/adapters/db_run_reads.py`
- Modify: `unlit/modules/runstore/application/services/record_read_service.py`
- Modify: `unlit/modules/runstore/application/controller.py` (imports; new method after `show_open_checkpoint`, ~l. 421)
- Modify: `tests/fakes/fake_run_reads.py`
- Create: `tests/modules/runstore/application/test_show_run_checkpoint.py`
- Modify: `tests/modules/runstore/adapters/test_db_run_reads.py` (new cases at the end)

**Interfaces:**
- Consumes: `DbCheckpoints.latest_checkpoint(run_id, card_id, *, connection)` and
  `DbCheckpoints.latest_turn_checkpoint(run_id, card_id, *, connection)` (exist); `saved_entry(row)` from
  `unlit.modules.runstore.application.logic.holders` (exists); `_REFUSED` in `controller.py` (exists).
- Produces:
  - `unlit.modules.runstore.contract.ShowRunCheckpoint(run_id: str, card_id: str, turn_only: bool = False)`
  - `unlit.modules.runstore.contract.ShowRunCheckpointResult = CheckpointShown | ReadRefused`
  - `RunstoreController.show_run_checkpoint(cmd: ShowRunCheckpoint) -> ShowRunCheckpointResult`
  - `RecordReadService.run_checkpoint(cmd: ShowRunCheckpoint) -> SavedEntry | None`
  - `RunReads.latest_run_checkpoint(run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None`
  - `FakeRunReads.latest_run_checkpoint(run_id, card_id, *, turn_only)` recording `("latest_run_checkpoint", (run_id,
    card_id, turn_only))`.

- [ ] **Step 1: Check the placements**

Run:
```bash
uv run xarch where tests/modules/runstore/application/test_show_run_checkpoint.py
uv run xarch where tests/modules/runstore/adapters/test_db_run_reads.py
```
Expected: the first is the integration tier (controller with fakes), the second the unit tier (adapter over a real SQLite
file). If either says otherwise, stop and report.

- [ ] **Step 2: Write the failing controller test**

Create `tests/modules/runstore/application/test_show_run_checkpoint.py`:

```python
"""Use case: show a named run's latest checkpoint of a card, with no hold."""
import pytest

from tests.fakes.fake_run_reads import FakeRunReads
from tests.modules.runstore.application.helpers import NOW, controller
from unlit.modules.runstore.contract import CheckpointEntry, CheckpointShown, ReadRefused, SavedEntry, ShowRunCheckpoint
from unlit.modules.runstore.domain.checkpoint_row import Checkpoint
from unlit.modules.runstore.domain.errors import StoreBusyError

BUSY = StoreBusyError("read", 1, 5.0)
WHEN = ShowRunCheckpoint("r1", "c1", turn_only=True)


@pytest.mark.parametrize("given, when, then", [
    pytest.param(FakeRunReads(), WHEN, CheckpointShown(None), id="none"),
    pytest.param(
        FakeRunReads({"latest_run_checkpoint": Checkpoint("r1", "c1", 2, "task", "d1", "turn", {}, NOW)}),
        WHEN,
        CheckpointShown(SavedEntry("r1", "c1", 2, CheckpointEntry("task", "d1", "turn", {}, NOW, None))),
        id="shown",
    ),
    pytest.param(
        FakeRunReads(raises={"latest_run_checkpoint": BUSY}), WHEN, ReadRefused("StoreBusyError", str(BUSY)),
        id="refused",
    ),
])
def test_show_run_checkpoint_result(given, when, then):
    assert controller(reads=given).show_run_checkpoint(when) == then


@pytest.mark.parametrize("when, asked", [
    pytest.param(ShowRunCheckpoint("r1", "c1"), ("r1", "c1", False), id="any-reason"),
    pytest.param(ShowRunCheckpoint("r2", "c9", turn_only=True), ("r2", "c9", True), id="turn-only"),
])
def test_the_checkpoint_asked_for_is_the_runs_the_cards_and_the_turn_only_flag(when, asked) -> None:
    reads = FakeRunReads()
    controller(reads=reads).show_run_checkpoint(when)
    assert reads.called("latest_run_checkpoint") == [asked]
```

Check `controller(reads=...)` is a keyword of `tests/modules/runstore/application/helpers.py::controller` (it is used so
by `test_show_open_checkpoint.py`), and that `NOW` is exported by that helpers module (same).

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/modules/runstore/application/test_show_run_checkpoint.py -q`
Expected: collection error, `ImportError: cannot import name 'ShowRunCheckpoint'`.

- [ ] **Step 4: Add the contract command and result**

In `unlit/modules/runstore/contract/commands.py`, directly after the `ShowCheckpoint` dataclass, add:

```python
@dataclass(frozen=True)
class ShowRunCheckpoint:
    """Show the highest-`seq` checkpoint of the card `card_id` in the run `run_id`, any reason, or of reason `turn`
    only with `turn_only`. Needs no hold and reads no other run."""

    run_id: str
    card_id: str
    turn_only: bool = False
```

In `unlit/modules/runstore/contract/results.py`, directly after `ListCheckpointCardsResult = CheckpointCardsShown |
ReadRefused`, add:

```python

ShowRunCheckpointResult = CheckpointShown | ReadRefused
```

In `unlit/modules/runstore/contract/__init__.py`: add `ShowRunCheckpoint` to the `from ...contract.commands import (...)`
list (alphabetical, after `ShowOpenCheckpoint`), `ShowRunCheckpointResult` to the `from ...contract.results import
(...)` list (after `ShowOpenCheckpointResult`), and to `__all__` add `"ShowRunCheckpoint",` after `"ShowOpenCheckpoint",`
and `"ShowRunCheckpointResult",` after `"ShowOpenCheckpointResult",` (the block at ~l. 210 and ~l. 225).

- [ ] **Step 5: Add the port method, the fake's answer and the service**

In `unlit/modules/runstore/application/ports/run_reads.py`, after `latest_open_checkpoint`, add:

```python
    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run `run_id`, of reason `turn` only with `turn_only`, or
        `None`; an unknown run is `None`."""
        ...
```

In `tests/fakes/fake_run_reads.py`, after `latest_open_checkpoint`, add:

```python
    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        answer = self._answer("latest_run_checkpoint", run_id, card_id, turn_only)
        return answer if isinstance(answer, Checkpoint) else None
```

In `unlit/modules/runstore/application/services/record_read_service.py`: add `ShowRunCheckpoint` to the
`from unlit.modules.runstore.contract import (...)` list (after `ShowOpenCheckpoint`), and after `open_checkpoint` add:

```python
    def run_checkpoint(self, cmd: ShowRunCheckpoint) -> SavedEntry | None:
        """The command's run's newest checkpoint of its card, of reason `turn` only with `turn_only`, or `None`."""
        row = self._reader.latest_run_checkpoint(cmd.run_id, cmd.card_id, turn_only=cmd.turn_only)
        return None if row is None else saved_entry(row)
```

- [ ] **Step 6: Add the controller method**

In `unlit/modules/runstore/application/controller.py`: add `ShowRunCheckpoint` and `ShowRunCheckpointResult` to the
`from unlit.modules.runstore.contract import (...)` list (alphabetical, after `ShowOpenCheckpointResult`). After
`show_open_checkpoint` add:

```python
    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> ShowRunCheckpointResult:
        """`CheckpointShown` with the run's checkpoint or `None` (an unknown run included); `ReadRefused` for a store
        refusal. Needs no hold: the answer is the same whether or not this process holds a run."""
        try:
            return CheckpointShown(self._reads.run_checkpoint(cmd))
        except _REFUSED as error:
            return ReadRefused(type(error).__name__, str(error))
```

- [ ] **Step 7: Run the controller test**

Run: `uv run pytest tests/modules/runstore/application/test_show_run_checkpoint.py -q`
Expected: 5 passed.

- [ ] **Step 8: Write the failing adapter tests**

Append to `tests/modules/runstore/adapters/test_db_run_reads.py` (it already imports `CheckpointEntry`, `NOW`, `RUN`,
`OTHER` and has the `world` fixture):

```python


def test_a_run_checkpoint_is_the_named_runs_newest(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {"name": "a"}, NOW, None))
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "escalated", {"name": "b"}, NOW, None))
    world.holds.release(token, failed=False)
    other = world.recorded(world.repo, run_id=OTHER)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "done", {"name": "c"}, NOW, None))
    world.holds.release(other, failed=False)

    newest = world.reads.latest_run_checkpoint(RUN, "c1", turn_only=False)
    turn = world.reads.latest_run_checkpoint(RUN, "c1", turn_only=True)

    assert (
        newest is not None and (newest.run_id, newest.reason, newest.agent),
        turn is not None and (turn.run_id, turn.reason, turn.agent),
    ) == ((RUN, "escalated", {"name": "b"}), (RUN, "turn", {"name": "a"}))


def test_a_run_checkpoint_of_an_unknown_run_or_card_is_none(world: World) -> None:
    token = world.recorded(world.repo)
    world.holds.save_checkpoint("c1", CheckpointEntry("task", "d1", "turn", {}, NOW, None))
    world.holds.release(token, failed=False)

    assert (
        world.reads.latest_run_checkpoint("20261204T000009Z-cccccccc", "c1", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c9", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c9", turn_only=True),
    ) == (None, None, None)


def test_a_run_checkpoint_of_a_missing_database_is_none_and_creates_nothing(world: World) -> None:
    answers = (
        world.reads.latest_run_checkpoint(RUN, "c1", turn_only=False),
        world.reads.latest_run_checkpoint(RUN, "c1", turn_only=True),
    )
    assert (answers, world.path.exists()) == ((None, None), False)
```

Before writing it, confirm that `World.recorded(repo, run_id=OTHER)` records a second run of the same project (it holds
`run_id`, records the run row, story `s1` and subtask `c1`): read `World.recorded` at the top of the file. If
`save_checkpoint` needs the subtask row of `c1` under the run, `recorded` provides it.

- [ ] **Step 9: Run them to see them fail**

Run: `uv run pytest tests/modules/runstore/adapters/test_db_run_reads.py -q -k run_checkpoint`
Expected: 3 failed, `AttributeError: 'DbRunReads' object has no attribute 'latest_run_checkpoint'`.

- [ ] **Step 10: Implement the adapter read**

In `unlit/modules/runstore/adapters/db_run_reads.py`, after `latest_open_checkpoint`, add:

```python
    def latest_run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool) -> Checkpoint | None:
        """`run_id`'s newest checkpoint of `card_id`, of reason `turn` only with `turn_only`, or `None`."""
        with self._database.reading() as connection:
            if turn_only:
                return self._checkpoints.latest_turn_checkpoint(run_id, card_id, connection=connection)
            return self._checkpoints.latest_checkpoint(run_id, card_id, connection=connection)
```

- [ ] **Step 11: Run the runstore tests and the gates**

Run:
```bash
uv run pytest tests/modules/runstore -q
uv run ruff check
uv run xarch check --strict
```
Expected: all pass; ruff and xarch clean. If `xarch` reports the new port method or use case as dead code (no
application user), it is a real finding: `RecordReadService.run_checkpoint` names the port method and the controller
names the service, so it must not; read the report and fix the naming, never the guard.

- [ ] **Step 12: Commit**

```bash
git add unlit/modules/runstore tests/fakes/fake_run_reads.py tests/modules/runstore/application/test_show_run_checkpoint.py tests/modules/runstore/adapters/test_db_run_reads.py
git commit -m "feat(runstore): show a named run's latest checkpoint of a card with no hold"
```

---

### Task 2: `runs` — `RunRecords.run_checkpoint`, served by `RunstoreRunRecords`

**Files:**
- Modify: `unlit/modules/runs/application/ports/run_records.py` (~l. 96-102)
- Modify: `unlit/bootstrap/runstore_run_records.py` (imports; `_Runstore`; new method after `latest_checkpoint`, ~l. 211;
  `_shown`'s type)
- Modify: `tests/fakes/fake_run_records.py` (new method `run_checkpoint`; docstring)
- Modify: `tests/acceptance/test_composition.py` (new child script and test)
- Modify: `tests/modules/runs/application/ports/test_run_records.py` (new case)

**Interfaces:**
- Consumes: Task 1's `ShowRunCheckpoint`, `ShowRunCheckpointResult`, `RunstoreController.show_run_checkpoint`.
- Produces:
  - `RunRecords.run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None`
  - `RunstoreRunRecords.run_checkpoint(...)` (same signature), a refusal raised as `RecordsRefusedError(kind, message)`.
  - `FakeRunRecords.run_checkpoint(run_id, card_id, *, turn_only=False)`: the highest-`seq` of `checkpoints` whose
    `run_id` and `card_id` match (and `reason == "turn"` with `turn_only`), holding or not; appends nothing.

The port method has no application user until Task 3. If `uv run xarch check --strict` refuses it as dead code at the
end of this task, do not commit Task 2 alone: carry on into Task 3 and make one commit at the end of Task 3 with both
tasks' files (the message of Task 3's Step 10).

- [ ] **Step 1: Check the placement**

Run: `uv run xarch where tests/acceptance/test_composition.py`
Expected: acceptance tier, fakes not allowed.

- [ ] **Step 2: Write the failing acceptance test**

In `tests/acceptance/test_composition.py`, after the `_QUEUED` script constant (~l. 153), add:

```python
_RUN_CHECKPOINT = _APP + textwrap.dedent(
    """
    from datetime import UTC, datetime
    from unlit.bootstrap.runstore_run_records import RunstoreRunRecords
    from unlit.modules.runs.contract import Run
    from unlit.modules.runs.domain.errors import RecordsRefusedError
    from unlit.modules.runstore.contract import CheckpointEntry, Recorded, SaveCheckpoint
    repo, run_id = Path(sys.argv[2]), sys.argv[3]
    records = RunstoreRunRecords(app.runstore)
    records.locate(repo)
    at = datetime(2026, 12, 4, 9, tzinfo=UTC)
    with records.hold(run_id, ()):
        records.record_run(Run(
            id=run_id, workflow="task", repo_dir=repo, base_branch="main", branch_prefix="m5",
            status="started", started_at="2026-12-04T09:00:00Z",
        ))
        for reason, name in (("turn", "first"), ("escalated", "second")):
            saved = app.runstore.save_checkpoint(SaveCheckpoint("c1", CheckpointEntry("task", "d1", reason, {"name": name}, at, None)))
            assert isinstance(saved, Recorded), saved
    newest = records.run_checkpoint(run_id, "c1")
    turn = records.run_checkpoint(run_id, "c1", turn_only=True)
    unknown = records.run_checkpoint("20261204T090000Z-0000aaaa", "c1")
    try:
        records.latest_checkpoint("c1")
        refused = None
    except RecordsRefusedError as error:
        refused = error.kind
    print(json.dumps({
        "newest": [newest.run_id, newest.reason, newest.agent],
        "turn": [turn.run_id, turn.reason, turn.agent],
        "unknown": unknown,
        "held_read_outside_a_hold": refused,
    }), flush=True)
    """
)
```

And after `test_a_queued_comment_is_pending_with_the_fields_it_was_queued_with`, add:

```python


def test_a_run_checkpoint_saved_under_a_hold_is_read_back_with_nothing_held(tmp_path: Path) -> None:
    repo, run_id = a_repository(tmp_path), "20261204T090000Z-a2a2a2a2"
    read = json.loads(finished(child(_RUN_CHECKPOINT, str(tmp_path / "data"), str(repo), run_id)))
    assert read == {
        "newest": [run_id, "escalated", {"name": "second"}],
        "turn": [run_id, "turn", {"name": "first"}],
        "unknown": None,
        "held_read_outside_a_hold": "NoRunOpenError",
    }
```

Before writing it, confirm: `SaveCheckpoint` and `CheckpointEntry` and `Recorded` are exported by
`unlit/modules/runstore/contract/__init__.py` (grep it), and `app.runstore.save_checkpoint` exists
(`controller.py:270`). If a checkpoint needs a subtask row first, add, inside the hold and before the loop,
`records.record_story(StoryRun(card_id="s1", title="Story", level=0))` and
`records.record_subtask("s1", SubtaskRun(card_id="c1", branch="m5/c1", base_branch="main"))`, importing `StoryRun` and
`SubtaskRun` from `unlit.modules.runs.contract` (as `test_db_run_reads.py`'s `World.recorded` does).

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/acceptance/test_composition.py -q -k run_checkpoint_saved_under_a_hold`
Expected: FAIL; the child exits non-zero with `AttributeError: 'RunstoreRunRecords' object has no attribute
'run_checkpoint'` in the assertion message.

- [ ] **Step 4: Write the failing fake case**

In `tests/modules/runs/application/ports/test_run_records.py`, after
`test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn`, add:

```python


def test_a_run_checkpoint_is_the_named_runs_highest_seq_holding_or_not():
    own_turn = a_checkpoint("c1", 1, "turn", phase="implement", run_id="r1")
    own_escalated = a_checkpoint("c1", 3, "escalated", run_id="r1")
    other_run = a_checkpoint("c1", 5, "done", run_id="r2")
    fake = FakeRunRecords(checkpoints=[other_run, own_escalated, own_turn])
    port: RunRecords = fake

    outside = (
        port.run_checkpoint("r1", "c1"), port.run_checkpoint("r1", "c1", turn_only=True),
        port.run_checkpoint("r2", "c1"), port.run_checkpoint("r2", "c1", turn_only=True), port.run_checkpoint("r9", "c1"),
    )
    with port.hold("r1", ()):
        inside = port.run_checkpoint("r1", "c1")

    assert (outside, inside) == ((own_escalated, own_turn, other_run, None, None), own_escalated)
```

- [ ] **Step 5: Run it to see it fail**

Run: `uv run pytest tests/modules/runs/application/ports/test_run_records.py -q -k run_checkpoint`
Expected: FAIL with `AttributeError: 'FakeRunRecords' object has no attribute 'run_checkpoint'`.

- [ ] **Step 6: Add the port method**

In `unlit/modules/runs/application/ports/run_records.py`, replace the `latest_checkpoint` method's docstring and add
`run_checkpoint` after it (leave `latest_turn_checkpoint` in place; Task 3 removes it):

```python
    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run this process holds, any reason, or `None`. Reads only.
        Outside a `hold` it raises `RecordsRefusedError` with kind `NoRunOpenError`."""
        ...

    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        """The highest-`seq` checkpoint of `card_id` in the run `run_id`, any reason, or of reason `turn` only with
        `turn_only`; `None` when there is none, an unknown run included. Reads only and needs no hold: the answer is
        the same inside or outside one. A store refusal raises `RecordsRefusedError` with its kind and message."""
        ...
```

- [ ] **Step 7: Serve it in the composition root**

In `unlit/bootstrap/runstore_run_records.py`:

1. Add `ShowRunCheckpoint` and `ShowRunCheckpointResult` to the `from unlit.modules.runstore.contract import (...)`
   list (alphabetical, after `ShowOpenCheckpointResult`).
2. In `class _Runstore(Protocol)`, after `def show_open_checkpoint(...)`, add:

```python
    def show_run_checkpoint(self, cmd: ShowRunCheckpoint) -> ShowRunCheckpointResult: ...
```

3. After `def latest_checkpoint(...)` in `RunstoreRunRecords`, add:

```python
    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        return _shown(self._runstore.show_run_checkpoint(ShowRunCheckpoint(run_id, card_id, turn_only)))
```

4. Widen `_shown`'s parameter type to accept the new result (its body already handles `CheckpointShown` and
   `ReadRefused`):

```python
def _shown(result: ShowCheckpointResult | ShowOpenCheckpointResult | ShowRunCheckpointResult) -> RunCheckpoint | None:
```

- [ ] **Step 8: Add the fake's answer**

In `tests/fakes/fake_run_records.py`, after `latest_turn_checkpoint`, add:

```python
    def run_checkpoint(self, run_id: str, card_id: str, *, turn_only: bool = False) -> RunCheckpoint | None:
        return highest(
            each for each in self.checkpoints
            if each.run_id == run_id and each.card_id == card_id and (not turn_only or each.reason == "turn")
        )
```

In the class docstring, after "`latest_open_checkpoint` answers ...", add the sentence: "`run_checkpoint(run_id,
card_id, turn_only=...)` answers the highest-`seq` checkpoint of `checkpoints` whose `run_id` and `card_id` match (of
reason `turn` only with `turn_only`), `None` when there is none, whether or not a `hold` block is open."

- [ ] **Step 9: Run the new tests**

Run:
```bash
uv run pytest tests/acceptance/test_composition.py -q -k run_checkpoint_saved_under_a_hold
uv run pytest tests/modules/runs/application/ports/test_run_records.py -q
```
Expected: both pass.

- [ ] **Step 10: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. If `xarch` refuses `RunRecords.run_checkpoint` as a port method no application file names, go on
to Task 3 without committing (see the note under **Interfaces**).

- [ ] **Step 11: Commit (only when the gates are green)**

```bash
git add unlit/modules/runs/application/ports/run_records.py unlit/bootstrap/runstore_run_records.py tests/fakes/fake_run_records.py tests/acceptance/test_composition.py tests/modules/runs/application/ports/test_run_records.py
git commit -m "feat(runs): read a named run's latest checkpoint of a card with no hold"
```

---

### Task 3: A milestone resume reads its checkpoints by run id, with nothing held

**Files:**
- Modify: `tests/fakes/fake_run_records.py` (`latest_checkpoint` refuses outside a hold; `latest_turn_checkpoint`
  removed; docstring)
- Modify: `unlit/modules/runs/application/services/milestone_resume_service.py` (`resume_point`, `resume_checkpoints`)
- Modify: `unlit/modules/runs/application/services/milestone_engine_service.py:110` (passes `pre.run_id`)
- Modify: `unlit/modules/runs/application/ports/run_records.py` (remove `latest_turn_checkpoint`)
- Modify: `unlit/bootstrap/runstore_run_records.py` (remove `latest_turn_checkpoint`)
- Modify: `tests/modules/runs/application/services/test_milestone_resume_service.py`
- Modify: `tests/modules/runs/application/services/test_milestone_engine_service.py` (new test after
  `test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens`, ~l. 671)
- Modify: `tests/modules/runs/application/ports/test_run_records.py`
  (`test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn`)

**Interfaces:**
- Consumes: Task 2's `RunRecords.run_checkpoint(run_id, card_id, *, turn_only=False)`.
- Produces:
  - `MilestoneResumeService.resume_point(self, run_id: str, card_id: str, workflow: str, digest: str) -> RunCheckpoint | None`
  - `MilestoneResumeService.resume_checkpoints(self, run_id: str, cards: Sequence[OpenCard], digests: Mapping[str, str]) -> dict[str, RunCheckpoint]`
  - `RunRecords.latest_turn_checkpoint` no longer exists anywhere.

- [ ] **Step 1: Tighten the fake (this makes existing tests fail first)**

In `tests/fakes/fake_run_records.py`:

1. Add a module constant after the imports:

```python
NO_RUN = "this process holds no run to record into: a run's records are written by the process that runs it"
```

2. Replace `latest_checkpoint` and delete `latest_turn_checkpoint`:

```python
    def latest_checkpoint(self, card_id: str) -> RunCheckpoint | None:
        if not self.holding:
            raise RecordsRefusedError("NoRunOpenError", NO_RUN)
        return highest(each for each in self.checkpoints if each.card_id == card_id)
```

3. In the class docstring, replace "`latest_checkpoint` answers the highest-`seq` checkpoint of the card among
   `checkpoints`, `latest_turn_checkpoint` the highest-`seq` one whose `reason` is `turn`, each `None` when there is
   none;" with "`latest_checkpoint` answers, inside a `hold` block, the highest-`seq` checkpoint of the card among
   `checkpoints`, `None` when there is none, and outside one raises `RecordsRefusedError("NoRunOpenError", NO_RUN)`, as
   the records over the real store do;".

- [ ] **Step 2: Write the failing tests**

(a) In `tests/modules/runs/application/ports/test_run_records.py`, replace
`test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn` with (same checkpoints, same
expected answers, read through `run_checkpoint` and a held `latest_checkpoint`):

```python
def test_the_latest_checkpoint_is_the_highest_seq_and_the_latest_turn_the_highest_turn():
    first_turn = a_checkpoint("c1", 1, "turn", phase="implement")
    second_turn = a_checkpoint("c1", 2, "turn", phase="review")
    escalated = a_checkpoint("c1", 3, "escalated")
    other_card = a_checkpoint("c2", 4, "turn", phase="plan")
    fake = FakeRunRecords(checkpoints=[escalated, first_turn, other_card, second_turn])
    port: RunRecords = fake

    with port.hold("r1", ()):
        held = (port.latest_checkpoint("c1"), port.latest_checkpoint("c3"))

    assert (
        held,
        port.run_checkpoint("r1", "c1"), port.run_checkpoint("r1", "c1", turn_only=True),
        port.run_checkpoint("r1", "c3"), port.run_checkpoint("r1", "c3", turn_only=True), fake.journal,
    ) == ((escalated, None), escalated, second_turn, None, None, [("hold", "r1", ()), ("release", "lease-token")])
```

(`a_checkpoint`'s default `run_id` is `"r1"`; `FakeRunRecords`' default token is `"lease-token"`.)

(b) In `tests/modules/runs/application/services/test_milestone_resume_service.py`:

- add `from unlit.modules.runs.domain.errors import CheckpointMismatchError, RecordsRefusedError, UnknownRunError`
  (extend the existing import line) and `from tests.fakes.fake_run_records import NO_RUN, FakeRunRecords` (extend the
  existing import);
- add a constant after `RUN_ID`: `CHECKPOINT_RUN = "r1"` with the docstring
  `"""The run the builders' checkpoints are saved under."""`;
- in every existing call, pass the run id first:
  - `MilestoneResumeService(records).resume_checkpoints(the_open_cards(), DIGESTS)` →
    `MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), DIGESTS)` (three places,
    ~l. 67, 82, 94);
  - `MilestoneResumeService(records).resume_point(a_plan_id(31), "task", "task-digest")` →
    `MilestoneResumeService(records).resume_point(CHECKPOINT_RUN, a_plan_id(31), "task", "task-digest")` (~l. 105);
  - `MilestoneResumeService(records).resume_point(a_plan_id(12), "task", "task-digest")` →
    `MilestoneResumeService(records).resume_point(CHECKPOINT_RUN, a_plan_id(12), "task", "task-digest")` (~l. 115);
  - `MilestoneResumeService(records).resume_checkpoints(the_open_cards(), {"task": "task-digest"})` →
    `MilestoneResumeService(records).resume_checkpoints(CHECKPOINT_RUN, the_open_cards(), {"task": "task-digest"})`
    (~l. 127).
  No expected value changes.
- add, after `test_a_rewound_turn_under_another_digest_is_refused`:

```python


def test_resume_point_reads_only_the_named_run():
    own_turn = a_checkpoint(a_plan_id(12), 1, "turn", phase="implement", run_id="r1")
    later_run_turn = a_checkpoint(a_plan_id(12), 2, "turn", phase="review", run_id="r2")
    own_escalated = a_checkpoint(a_plan_id(12), 3, "escalated", run_id="r1")
    later_run_done = a_checkpoint(a_plan_id(12), 4, "done", run_id="r2")
    records = FakeRunRecords(checkpoints=[own_turn, later_run_turn, own_escalated, later_run_done])
    service = MilestoneResumeService(records)

    assert (
        service.resume_point("r1", a_plan_id(12), "task", "task-digest"),
        service.resume_point("r2", a_plan_id(12), "task", "task-digest"),
        service.resume_point("r3", a_plan_id(12), "task", "task-digest"),
    ) == (own_turn, None, None)


def test_a_held_run_checkpoint_read_outside_a_hold_is_refused():
    records = FakeRunRecords(checkpoints=[a_checkpoint(a_plan_id(12), 1, "turn", phase="implement")])

    with pytest.raises(RecordsRefusedError) as raised:
        records.latest_checkpoint(a_plan_id(12))

    assert (raised.value.kind, raised.value.message, records.journal) == ("NoRunOpenError", NO_RUN, [])
```

(c) In `tests/modules/runs/application/services/test_milestone_engine_service.py`, after
`test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens`, add:

```python


def test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held():
    rig = a_milestone_rig()
    closed_by_another_run = a_checkpoint(A1, 9, "done", digest=TASK_DIGEST, run_id="20260101T000000Z-0000beef")
    rig.records.checkpoints = (TURN_A1, closed_by_another_run)
    pre = rig.resumed_preflight(a_recorded_milestone_run([INTERRUPTED_A]))
    reads: list[tuple[str, str, bool, bool]] = []
    answer = rig.records.run_checkpoint

    def watched(run_id: str, card_id: str, *, turn_only: bool = False):
        reads.append((run_id, card_id, turn_only, rig.records.holding))
        return answer(run_id, card_id, turn_only=turn_only)

    rig.records.run_checkpoint = watched

    with rig.engine().recorded(pre) as recorded:
        pass

    assert recorded.checkpoints == {A1: TURN_A1}
    assert (MILESTONE_RUN_ID, A1, False, False) in reads
    assert [entry for entry in reads if entry[0] != MILESTONE_RUN_ID or entry[3]] == []
```

`a_milestone_rig`, `a_recorded_milestone_run`, `MILESTONE_RUN_ID`, `TASK_DIGEST`, `A1`, `INTERRUPTED_A`, `TURN_A1` and
`a_checkpoint` are already imported or defined in this file (check the imports at l. 14-41 and constants at
l. 150-160; add any missing name to the existing `from tests.modules.runs.application.services.story_rig import (...)`
list). `rig.records` is a `FakeRunRecords`, whose `holding` attribute is public.

- [ ] **Step 3: Run them to see them fail**

Run:
```bash
uv run pytest tests/modules/runs/application/ports/test_run_records.py tests/modules/runs/application/services/test_milestone_resume_service.py tests/modules/runs/application/services/test_milestone_engine_service.py tests/modules/runs/application/services/test_milestone_run_service.py -q
```
Expected failures:
- `test_milestone_resume_service.py`: the edited calls fail with `TypeError` (too many positional arguments), and
  `test_resume_point_reads_only_the_named_run` the same; `test_a_held_run_checkpoint_read_outside_a_hold_is_refused`
  passes (it pins the fake of Step 1).
- `test_milestone_engine_service.py::test_a_resume_reads_checkpoints_then_holds_then_refreshes_then_records_and_reopens`
  and `test_a_stale_checkpoint_refuses_the_resume_before_the_hold` fail with `RecordsRefusedError: NoRunOpenError: ...`
  (the service reads the held run's checkpoint with nothing held — the defect, now visible on the fake);
  `test_a_resume_reads_the_checkpoints_of_its_own_run_with_nothing_held` fails the same way.
- `test_milestone_run_service.py`'s resume cases that set `rig.records.checkpoints` fail the same way.
- `test_run_records.py` passes (it only needs Task 2's `run_checkpoint` and the held fake).

- [ ] **Step 4: Read by run id in `MilestoneResumeService`**

In `unlit/modules/runs/application/services/milestone_resume_service.py`, replace `resume_point` and
`resume_checkpoints` with:

```python
    def resume_point(self, run_id: str, card_id: str, workflow: str, digest: str) -> RunCheckpoint | None:
        """The checkpoint the resume of the run `run_id` continues `card_id` from, `None` to start it fresh, or a
        refusal.

        Only the checkpoints of the run `run_id` count. No checkpoint, or a newest one saved `done`, is `None`, whatever
        its digest. Any other newest checkpoint is judged against `digest`, the current digest of `workflow`, and
        refused with `CheckpointMismatchError` on a mismatch. One that holds a turn is the answer; one that does not is
        rewound to the card's newest `turn` checkpoint in the same run, judged the same way, or `None` when there is
        none. Reads only, and needs no hold.
        """
        newest = self._records.run_checkpoint(run_id, card_id)
        if newest is None or newest.reason == "done":
            return None
        refuse_changed_workflow(newest, workflow, digest)
        if pending_phase(newest.agent) is not None:
            return newest
        turn = self._records.run_checkpoint(run_id, card_id, turn_only=True)
        if turn is None:
            return None
        refuse_changed_workflow(turn, workflow, digest)
        return turn

    def resume_checkpoints(
        self, run_id: str, cards: Sequence[OpenCard], digests: Mapping[str, str]
    ) -> dict[str, RunCheckpoint]:
        """`resume_point` in the run `run_id` of every card of `cards`, in order, keyed by card id, only where there is
        one.

        `digests` maps a workflow's name to its current digest. A card whose workflow has no digest raises
        `ValueError` before any read. Reads only, and needs no hold: the first refusal, in card order, is raised and
        nothing is written.
        """
        cards = list(cards)
        for card in cards:
            if card.workflow not in digests:
                raise ValueError(f"no digest given for workflow {card.workflow!r}")
        found: dict[str, RunCheckpoint] = {}
        for card in cards:
            point = self.resume_point(run_id, card.card_id, card.workflow, digests[card.workflow])
            if point is not None:
                found[card.card_id] = point
        return found
```

- [ ] **Step 5: Pass the run id in `MilestoneEngineService.recorded`**

In `unlit/modules/runs/application/services/milestone_engine_service.py` (~l. 110), change

```python
            checkpoints = self._resume.resume_checkpoints(cards, self._digests)
```

to

```python
            checkpoints = self._resume.resume_checkpoints(pre.run_id, cards, self._digests)
```

`recorded`'s docstring stays as written (it is now true against the real store).

- [ ] **Step 6: Remove `latest_turn_checkpoint`**

- `unlit/modules/runs/application/ports/run_records.py`: delete the method `latest_turn_checkpoint` (its `def`,
  docstring and `...`).
- `unlit/bootstrap/runstore_run_records.py`: delete `RunstoreRunRecords.latest_turn_checkpoint`.
- Confirm nothing else names it outside `runstore`:

```bash
grep -rn "latest_turn_checkpoint" unlit tests --include=*.py | grep -v "unlit/modules/runstore\|tests/modules/runstore"
```
Expected: no output. (`runstore`'s own `DbCheckpoints.latest_turn_checkpoint` and `DbRunStore.latest_turn_checkpoint`
stay: the held-run read and Task 1's adapter use them.)

- [ ] **Step 7: Run the tests of Step 3**

Run the same command as Step 3.
Expected: all pass.

- [ ] **Step 8: Run every `runs`, `runstore` and acceptance test, then the gates**

Run:
```bash
uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q
uv run pytest -q
uv run ruff check
uv run xarch check --strict
```
Expected: all green. `tests/modules/runs/application/services/test_task_resume_service.py` and
`test_resume_service.py` must pass unchanged: the card resume reads `latest_checkpoint` inside its hold
(`task_resume_service.py:84`). If one of them fails with `NoRunOpenError`, a card-resume path reads a held-run
checkpoint outside its hold: that is a second defect of the same kind; stop and classify it by spec section 6.4 (a
failing test is already there; fix the read in the owning service, never loosen the fake).

- [ ] **Step 9: Run the scenario this fixes**

Run (the frozen recording test is not under `uv run pytest -q`):
```bash
timeout 3600 uv run pytest tests/scenario/test_replay_runs.py -q -k "resume_killed_milestone" -p no:cacheprovider
```
This only runs `test_as_am_undoes_as_unlit` if the name is not yet in `REPLAYED`; that is fine. The proof that the
replay now gets past `resume` is Task 4's probe; nothing to assert here beyond the run passing.

- [ ] **Step 10: Commit**

If Task 2 was committed:
```bash
git add tests/fakes/fake_run_records.py unlit/modules/runs unlit/bootstrap/runstore_run_records.py tests/modules/runs
git commit -m "fix(runs): a milestone resume reads its checkpoints by run id, with nothing held"
```
If Task 2 was not committed (the dead-code guard refused its port method alone), add Task 2's files too:
```bash
git add unlit/modules/runs unlit/bootstrap/runstore_run_records.py tests/fakes/fake_run_records.py tests/acceptance/test_composition.py tests/modules/runs
git commit -m "fix(runs): a milestone resume reads its checkpoints by run id, with nothing held"
```

---

### Task 4: Replay the nine scenarios and record them

**Files:**
- Modify: `tests/scenario/replay_subject.py` (`REPLAYED` and `CHECKED_ONLY` only)
- Modify: `docs/project/engine-deviations.md` (section `## The plan check looks in the worktree the plan phase writes
  to`, its **Milestone 5** bullet, ~l. 784-789)
- Modify: `docs/project/engine-test-map/replay.md` (the nine rows and `## Findings`)
- Possibly modify (only per spec 6.4): `tests/scenario/replay_expected.py`, `tests/scenario/test_replay_runs.py`
- Create outside the repository: `/tmp/replay-3c8f5d48/probe.py` (a measuring script, never committed)

**Interfaces:**
- Consumes: Task 3's fix; `tests.scenario.replay_subject.replay(name, folder)`,
  `tests.scenario.replay_expected.expected_form(name)`, `tests.scenario.replay_seams.check_form(name)`,
  `tests.scenario.recorder.CHECKS`, `tests.scenario.recording.dump`.
- Produces: `REPLAYED` and `CHECKED_ONLY` holding all nine names, each exactly once across the two.

- [ ] **Step 1: Write the probe (outside the repository)**

Create `/tmp/replay-3c8f5d48/probe.py`:

```python
import difflib
import sys
import tempfile
from pathlib import Path

from tests.scenario import recorder, recording
from tests.scenario.replay_expected import expected_form
from tests.scenario.replay_seams import SEAMS, check_form
from tests.scenario.replay_subject import CHECK_SEAMS, replay

name, out = sys.argv[1], Path(sys.argv[2])
assert name not in CHECK_SEAMS and name not in SEAMS, f"{name} needs seams; run it through pytest instead"
with tempfile.TemporaryDirectory() as folder:
    value = replay(name, Path(folder))
failures = recorder.CHECKS[name](check_form(name)(value))
expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
diff = list(difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm=""))
out.write_text("\n".join(diff), encoding="utf-8")
print(f"{name}\tcheck_failures={len(failures)}\tdiff_lines={len(diff)}\t{failures[:3]}", flush=True)
```

- [ ] **Step 2: Run each of the nine three times**

From the worktree root:
```bash
mkdir -p /tmp/replay-3c8f5d48/out
for round in 1 2 3; do
  for name in story_blocked_refused story_two_in_sequence milestone_review_fail_relaunch milestone_card_killed_in_plan \
      milestone_parked_continues resume_killed_milestone parallel_two_lanes parallel_one_lane parallel_relaunch_after_escalation; do
    PYTHONPATH=. timeout 3600 uv run python /tmp/replay-3c8f5d48/probe.py "$name" "/tmp/replay-3c8f5d48/out/$name.$round.diff"
  done
done 2>&1 | tee /tmp/replay-3c8f5d48/rounds.txt
```
Expected, by the exploration (spec section 2): `check_failures=0` for all nine (`resume_killed_milestone` included,
now that Task 3 has landed); `diff_lines=0` in all three rounds for `story_blocked_refused`, `story_two_in_sequence`,
`milestone_card_killed_in_plan`, `parallel_two_lanes`; thousands of lines for the plan-check three; a count that varies
between rounds for `parallel_one_lane`. Keep `rounds.txt`: its counts go in the report and the Findings.

If a run raises (a `RecordingError` or a traceback) or a check fails, stop and classify by spec section 6.4: an `unlit`
defect gets a failing test first in its owning module's tier and a fix, then re-run this step.

- [ ] **Step 3: Classify each of the nine**

Apply these rules in order:

1. `diff_lines=0` in all three rounds → `REPLAYED`.
2. Non-zero in every round, and the diff shows the plan-check skip — the replay lacks the `spec`, `validate_spec`,
   `plan`, `validate_plan` launches of one card, whose done comment has no `spec:` line and names an absolute plan path
   (`grep -n "spec: docs" /tmp/replay-3c8f5d48/out/<name>.1.diff` shows `-` lines only) → `CHECKED_ONLY`, plan-check.
3. Counts that differ between rounds, or a difference only in `<sha:N>` ranks / `git log` order → `CHECKED_ONLY`,
   not reproducible (spec 5.4).
4. Anything else → spec section 6.4 (an `Expectation` with test cases first if a decided deviation an expectation can
   express; otherwise a Finding; a frozen-contract change stops the card).

For `resume_killed_milestone` apply spec 6.3: rule 1 → `REPLAYED`; rule 2 → `CHECKED_ONLY` and its card and recording
line join Step 5's bullet (its done comments with `spec:` are at `resume_killed_milestone.json:60,73,86,99,114,129`;
c1's is l. 86, d3's l. 129).

For each plan-check scenario, confirm which card skipped by reading `<name>.1.diff` for the done comment that lost its
`spec:` line. The recording lines, from `grep -n "spec: docs" tests/scenario/recordings/<name>.json`:
- `milestone_review_fail_relaunch`: b1, `milestone_review_fail_relaunch.json:93` (repeated at l. 273);
- `milestone_parked_continues`: b1, `milestone_parked_continues.json:62` (repeated at l. 172);
- `parallel_relaunch_after_escalation`: b2, `parallel_relaunch_after_escalation.json:102` (repeated at l. 300).
If the diff names another card, use that card and its line instead.

For each `REPLAYED` name, find which expectations change its recording: for each `Expectation` in
`tests/scenario/replay_expected.py::EXPECTATIONS`, compare `expected_form(name)` with the form computed with that one
expectation dropped (read `expected_form` to see how it applies `EXPECTATIONS`; drop one by building the list without
it in a throwaway script under `/tmp/replay-3c8f5d48/`). The ones whose removal changes the form are the row's links.
By the exploration these include at least `run-tree` and `iso-datetime`.

- [ ] **Step 4: Extend `REPLAYED` and `CHECKED_ONLY`**

In `tests/scenario/replay_subject.py`, assuming the exploration's classification holds (adjust only per Step 3), make
`REPLAYED`:

```python
REPLAYED: tuple[str, ...] = (
    "one_card_run",
    "wiring_card_run",
    "wiring_critic_spec_once",
    "wiring_critic_plan_once",
    "wiring_critic_spec_twice",
    "wiring_critic_both_once",
    "wiring_ignored_documents",
    "wiring_usage_limit_far",
    "wiring_usage_limit_waited",
    "story_blocked_refused",
    "story_two_in_sequence",
    "feed_snapshot_race",
    "feed_cursor_above_head",
    "feed_cursor_at_head",
    "feed_replaced_larger",
    "feed_replaced_smaller",
    "feed_from_now",
    "feed_refusals",
    "feed_since_seq_resume",
    "milestone_card_killed_in_plan",
    "resume_killed_milestone",
    "parallel_two_lanes",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "contract_am",
    "contract_run",
    "contract_status",
    "contract_runs",
    "contract_events",
    "contract_logs",
    "contract_watch",
    "contract_pause",
    "contract_cancel",
    "contract_reset",
)
```

and `CHECKED_ONLY`:

```python
CHECKED_ONLY: tuple[str, ...] = (
    "contract_backup",
    "contract_resume",
    "milestone_review_fail_relaunch",
    "milestone_parked_continues",
    "parallel_one_lane",
    "parallel_relaunch_after_escalation",
)
```

If Step 3 put `resume_killed_milestone` in `CHECKED_ONLY`, remove it from `REPLAYED` and add it to `CHECKED_ONLY` after
`milestone_parked_continues`. If Step 3 moved `parallel_two_lanes` (or any other) to `CHECKED_ONLY`, do the same for it.
The order of `REPLAYED` must be the map's row order of non-`left` rows: `story_*` after `wiring_usage_limit_waited`,
the milestone/resume/parallel names after `feed_since_seq_resume`, in the order `milestone_review_fail_relaunch`,
`milestone_card_killed_in_plan`, `milestone_parked_continues`, `resume_killed_milestone`, `parallel_two_lanes`,
`parallel_one_lane`, `parallel_relaunch_after_escalation` restricted to the replayed ones. Docstrings stay.

- [ ] **Step 5: Name the three in the plan-check deviation**

In `docs/project/engine-deviations.md`, section `## The plan check looks in the worktree the plan phase writes to`
(heading unchanged), replace the **Milestone 5** bullet (the one starting "- **Milestone 5.** `contract_resume` holds
such a case") with:

```markdown
- **Milestone 5.** `contract_resume` holds such a case: its run L of s3 reuses K's worktree, finds K's validated plan
  there and skips `spec`, `validate_spec`, `plan`, `validate_plan` and `mark_validated`; its done comment names the
  found plan's path, absolute, and no spec, as `am`'s own comment does for a plan `plan_check` found. `am` re-planned.
  The events, heads and comment differ over the whole of run L, which no rewrite of the recording expresses, so the
  replay runs `contract_resume` against `unlit` and its own checks
  (`test_a_scenario_whose_form_is_left_still_passes_its_checks[contract_resume]`) and the replay map leaves its form.
  Three more scenarios hold the same case, each a relaunched or resumed card that finds its own validated plan in its
  reused worktree and skips `spec` to `validate_plan`, where `am` re-planned and its done comment names a spec:
  `milestone_review_fail_relaunch` (b1, `milestone_review_fail_relaunch.json:93`), `milestone_parked_continues` (b1,
  `milestone_parked_continues.json:62`) and `parallel_relaunch_after_escalation` (b2,
  `parallel_relaunch_after_escalation.json:102`). Their launches, sequence numbers and the sha ranks of `git log` shift
  with the skipped phases, so the replay runs each against `unlit` and its own checks
  (`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`) and the replay map leaves their form.
```

Use the cards and lines Step 3 confirmed; add `resume_killed_milestone` with its card and line if Step 3 classified it
plan-check.

- [ ] **Step 6: Update the replay map**

In `docs/project/engine-test-map/replay.md`:

(a) The Findings' first line becomes:

```markdown
None of the replays of cards `77cfa7d5`, `39a191fc`, `7cdbb736` and `3c8f5d48` shows a difference that a mask hid.
```

(b) Append two entries after entry 2 (fill the counts from `rounds.txt`; the example counts are the exploration's):

```markdown
3. `milestone_review_fail_relaunch`'s, `milestone_parked_continues`' and `parallel_relaunch_after_escalation`'s forms
   are left: a relaunched or resumed card (b1, b1 and b2) finds its own validated plan in its reused worktree and
   skips `spec` to `validate_plan` (the
   [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation),
   where `am` re-planned and its done comment names a spec (`milestone_review_fail_relaunch.json:93`,
   `milestone_parked_continues.json:62`, `parallel_relaunch_after_escalation.json:102`), so the launches, sequence
   numbers and `git log` sha ranks differ in ways no rewrite expresses, as entry 1 for `contract_resume`; their own
   checks still run against `unlit`. Milestone 5, the maintainer's call.
4. `parallel_one_lane`'s form is not reproducible: the order of the integrate branch's `git log`, and so the `<sha:N>`
   ranks the mask hands out by first appearance, follows which second each concurrent lane's commits land in, so three
   replays of the same `unlit` commit differed from the expected form by <N1>, <N2> and <N3> diff lines. Its own
   checks still run against `unlit`. Milestone 5, the maintainer's call.
```

Replace `<N1>`, `<N2>`, `<N3>` with `parallel_one_lane`'s three `diff_lines` from `rounds.txt` before committing (the
mechanical test `test_findings_name_their_closing.py` reads only the closing sentence, but no placeholder may be
committed). If Step 3 found another scenario non-reproducible, name it in entry 4 with its counts. If
`resume_killed_milestone` is plan-check, add it to entry 3.

(c) Replace the nine rows. For the exploration's classification:

```markdown
| `story_blocked_refused` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[story_blocked_refused]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `story_two_in_sequence` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[story_two_in_sequence]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
```

```markdown
| `milestone_review_fail_relaunch` | left | | card 03.5.9.4, the relaunched b1 reuses its validated plan and skips spec to validate_plan, as the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation decides; no rewrite of the recording expresses that run, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[milestone_review_fail_relaunch]` runs its own checks against `unlit` |
| `milestone_card_killed_in_plan` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[milestone_card_killed_in_plan]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `milestone_parked_continues` | left | | card 03.5.9.4, the resumed b1 reuses its validated plan and skips spec to validate_plan, as the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation decides; no rewrite of the recording expresses that run, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[milestone_parked_continues]` runs its own checks against `unlit` |
| `resume_killed_milestone` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[resume_killed_milestone]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); `unlit` fix: a milestone resume reads its checkpoints by run id, with nothing held |
| `parallel_two_lanes` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[parallel_two_lanes]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `parallel_one_lane` | left | | card 03.5.9.4, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not reproducible (Findings 4); `test_a_scenario_whose_form_is_left_still_passes_its_checks[parallel_one_lane]` runs its own checks against `unlit` |
| `parallel_relaunch_after_escalation` | left | | card 03.5.9.4, the relaunched b2 reuses its validated plan and skips spec to validate_plan, as the [plan check](../engine-deviations.md#the-plan-check-looks-in-the-worktree-the-plan-phase-writes-to) deviation decides; no rewrite of the recording expresses that run, so `test_a_scenario_whose_form_is_left_still_passes_its_checks[parallel_relaunch_after_escalation]` runs its own checks against `unlit` |
```

Each `deviation` row's links are exactly the expectations Step 3 found to change that recording (the anchors of the
other expectations are in `replay_expected.py`'s `EXPECTATIONS`, each naming its section); a row with none is
`replayed` with an empty note (or only the fix note for `resume_killed_milestone`). If `resume_killed_milestone` is
`CHECKED_ONLY`, its row is `left` with a note starting `card 03.5.9.4, ` in the form of the plan-check rows, ending
"(with the fix: a milestone resume reads its checkpoints by run id, with nothing held)".

- [ ] **Step 7: Run the fast support tests (the map test among them)**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
```
Expected: all pass, `test_the_replay_map_has_one_row_per_scenario` and
`test_a_checked_only_scenario_is_never_also_replayed` included.

- [ ] **Step 8: Run the family**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k "milestone or story or parallel or resume_killed" -q -rA 2>&1 | tee /tmp/replay-3c8f5d48/family.txt
```
Expected: all pass; the ids include `test_the_replay_matches_its_recording[<name>]` for each `REPLAYED` name of the
nine, `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each `CHECKED_ONLY` one,
`test_as_am_undoes_as_unlit[<name>]` for each `REPLAYED` one, and the frozen recording tests whose names match
(`story_detached_pause_resume`'s among them). If `test_as_am_undoes_as_unlit[<name>]` fails, that is a Finding
(spec 6.4), never a changed rename.

- [ ] **Step 9: Run the gates**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat main -- tests/scenario
```
Expected: all green; the diff lists only `tests/scenario/replay_subject.py` (and `replay_expected.py` /
`test_replay_runs.py` only if Step 3 needed an expectation).

- [ ] **Step 10: Commit**

```bash
git add tests/scenario/replay_subject.py docs/project/engine-deviations.md docs/project/engine-test-map/replay.md
git commit -m "test(scenario): replay the milestone, story and parallel scenarios against unlit; the plan-check and non-reproducible forms are left and their checks run"
```
(Add `tests/scenario/replay_expected.py` and `tests/scenario/test_replay_runs.py` if Step 3 changed them.)

---

### Task 5: Verify the whole card

**Files:** none changed unless a check fails.

- [ ] **Step 1: Reproducibility of `REPLAYED` names against the final commit**

Re-run Task 4 Step 2's loop restricted to the names now in `REPLAYED` among the nine (three rounds). Expected:
`diff_lines=0` every time. A name that disagrees once moves to `CHECKED_ONLY` per spec 5.4, joins Findings entry 4, and
Task 4 Steps 4, 6, 7, 9 and 10 are repeated for it.

- [ ] **Step 2: The family, the support tests, the module tests and the gates**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k "milestone or story or parallel or resume_killed" -q -rA
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
uv run pytest tests/modules/runstore tests/modules/runs tests/acceptance -q
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat main -- tests/scenario
```
Expected: all green; the last lists only `replay_*.py` / `test_replay_*.py` files.

- [ ] **Step 3: Report**

Report: the counts and test ids of the family run; the `diff_lines` of all rounds per scenario from `rounds.txt` and
Step 1; each scenario's final class (`REPLAYED` with its links, or `CHECKED_ONLY` with its reason); the `unlit` fix and
its tests; anything classified by spec 6.4. No commit in this task unless a step above changed a file, in which case
commit it with a message naming what changed.
<!-- task-pipeline: validated -->
