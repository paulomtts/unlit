# 03.5.9.3 replay: the one-card, wiring and integrate families

Card `7cdbb736`, story S9 ("The replay") of milestone 5, the third of its seven cards; blocked by `39a191fc`
(03.5.9.2, the contract and feed families), which is done on this branch. Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling specs this card builds on are
`docs/superpowers/specs/03-5-9-1-replay-the-77cfa7d5.md` (**R1**) and
`docs/superpowers/specs/03-5-9-2-replay-the-39a191fc.md` (**R2**). `<name>.json:N` is line `N` of
`tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay every scenario of the one-card, wiring and integrate families (M5 §7 l. 163-165) against `unlit` and make each
equal its recording's expected form, or record why it cannot.

Two of the twelve are already replayed by 03.5.9.1 (`one_card_run`, `wiring_card_run`: rows `deviation` in
`docs/project/engine-test-map/replay.md`, names in `REPLAYED`). This card replays the other ten, whose map rows now say
`left | card 03.5.9.3, one-card, wiring and integrate`:

- `wiring_*` (7): `wiring_critic_spec_once`, `wiring_critic_plan_once`, `wiring_critic_spec_twice`,
  `wiring_critic_both_once`, `wiring_ignored_documents`, `wiring_usage_limit_far`, `wiring_usage_limit_waited`
  (scenario functions and checks in `tests/scenario/production_wiring.py`);
- `integrate_*` (3): `integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite`
  (`tests/scenario/integrate.py`).

Observable result: `uv run pytest tests/scenario/test_replay_runs.py -k "one_card or wiring or integrate" -q` passes
and runs twelve parametrised `test_the_replay_matches_its_recording` cases (the two already there and the ten above),
plus the cases of `test_as_am_undoes_as_unlit` for the same twelve names. All ten rows leave `left`.

## 2. What the exploration measured

Each of the ten was run through `replay()` against `unlit` and compared with `expected_form()`:

- **No `unlit` defect.** Every one passes its own check (`recorder.CHECKS[name](check_form(name)(value)) == []`) with
  the default check form; none needs a `CHECK_SEAMS` or `SEAMS` entry.
- **The seven `wiring_*` replays equal their expected form** with the expectations already in `EXPECTATIONS`. The
  expectations that change their recordings are `run-tree`, `iso-datetime`, `repo-docs-root` and `result-schemas`,
  the same four as `wiring_card_run`. They are therefore `deviation` rows, not `replayed` (the map's legend: `replayed`
  only when the replay equals the recording renamed, with no expectation applied).
- **The three `integrate_*` replays differ only in a time's form.** These bodies are in the lane form
  (`observed.order == LANE_ORDER`), so `masking.py` masks their times with the unranked `lane-time` mask
  (`masking.py:51`, `:182-185`, `:229`). The recordings hold `"<lane-time:space-offset>"` on `started_at` and `ended_at`
  (58, 62 and 58 values; first at `integrate_clean.json:507`, `integrate_conflict_resolved.json:549`,
  `integrate_red_suite.json:519`); `unlit` prints those values with a `T`, so the replay holds
  `"<lane-time:iso-offset>"`. This is the decided deviation
  [Every datetime prints as ISO 8601 with a `T`](../../project/engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t)
  (commit `265c5ed`). The `iso-datetime` expectation does not express it today: its pattern `SPACE_OFFSET` matches only
  the ranked `<time:N:space-offset>`. Every other line of the three diffs is equal.

The exploration is evidence, not the proof: the plan re-runs each replay (section 7).

## 3. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks
  (`masking.py`), checks, scenario functions and the stand-in (`fake_claude.py`) are never edited (M5 §7 l. 142-153,
  §7a l. 169-174, §10 Call 5 l. 215; card). Section 4 says which files this card changes and why.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 146).
- A difference is (a) an `unlit` defect: fixed in the owning module, failing test first; (b) an `am` defect or decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` naming the scenario and the
  recording's line, and an `Expectation` that names that section; (c) a mask that hid something: a `## Findings` entry
  in the replay map, never a widened mask (M5 §7 l. 154-157).
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason (M5 §7 l. 158-159).
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card (M5 §7a l. 172-174).
- The engine speaks as `unlit` (P3 §5 l. 112-119); no other word changes.
- Waits are on events, files and pids, never a time budget (M5 §7 l. 160-161; `tests/architecture/test_no_wall_clock.py`).
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §7 l. 150-153, §10 Call 6 l. 216).
- No `#` comments, contract-only docstrings, no skip or xfail, no private name reached from a test; never loosen a guard,
  a gate, the profile or an existing test (`CLAUDE.md`).
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

Each placement was checked with `uv run xarch where` (`tests/scenario/*`: support or test, scenario tier).

| File | Change |
|---|---|
| `tests/scenario/replay_subject.py` (R1's) | `REPLAYED` gains the ten names, in `recorder.SCENARIOS` order (section 5.1). Nothing else. |
| `tests/scenario/replay_expected.py` (R1's) | The `iso-datetime` rewrite also turns the unranked lane form (section 5.2). Nothing else. |
| `tests/scenario/test_replay_runs.py` (R1's) | Three new parametrised cases in `test_each_expectation_rewrites_only_its_form` (section 6.2). No assertion removed or loosened. |
| `docs/project/engine-deviations.md` | The section `Every datetime prints as ISO 8601 with a T` names the integrate recordings (section 5.3). |
| `docs/project/engine-test-map/replay.md` | The ten rows (section 8). |

No `unlit/` source changes, no port, no contract change in any module: the exploration found no `unlit` defect. If the
plan's re-run finds one, section 6.3 applies.

**Why R1's files change** (the same call as R2 §3 and R2 §10 Call 1). `test_the_replay_map_has_one_row_per_scenario`
asserts that the non-`left` rows of the map, in order, equal `REPLAYED`; no row can leave `left` without `REPLAYED`
growing, and the lane-form times cannot be expected without the `iso-datetime` rewrite seeing them. The frozen set is
every file under `tests/scenario/` that is not a `replay_*.py` or `test_replay_*.py` file:
`git diff main -- tests/scenario` touches nothing else. Read literally, the card's "no existing file there is modified"
would forbid replaying any further scenario; R1 and R2 already extended these three files on the same reading, and the
card's own instruction to add the ten rows cannot be met otherwise. If the maintainer reads it literally, the card stops
here.

## 5. Behaviour

### 5.1 `REPLAYED`

`REPLAYED` holds, in this order: `one_card_run`, `wiring_card_run`, the seven `wiring_*` names of section 1 in the
order of section 1, the eight `feed_*` names (unchanged), `integrate_clean`, `integrate_conflict_resolved`,
`integrate_red_suite`, then the `contract_*` names (unchanged). This is the order of `recorder.SCENARIOS` restricted to
the non-`left` rows, which the map test requires. `CHECKED_ONLY` is unchanged; no name is in both.

Consequences a reader can observe, none of which needs new test code:

- `test_the_replay_matches_its_recording[<name>]` runs for each of the ten.
- `test_as_am_undoes_as_unlit[<name>]` runs for each of the ten (renaming back is lossless for their recordings).
- `test_every_schema_description_pair_is_found_in_a_replayed_recording` keeps passing (it reads more recordings).

### 5.2 The `iso-datetime` expectation covers the lane form

The expectation keeps its name (`iso-datetime`) and its deviation anchor
(`every-datetime-prints-as-iso-8601-with-a-t`): it is the same decided difference, met in a body the frozen mask
writes unranked. Its contract, as `replay_expected.py`'s docstrings must state it:

- Under a key of `TIMED_KEYS` (`started_at`, `ended_at`), a string that is exactly `<time:N:space-offset>` becomes
  `<time:N:iso-offset>` (as now), and a string that is exactly `<lane-time:space-offset>` becomes
  `<lane-time:iso-offset>`.
- Every other string is unchanged: the same placeholder under another key (for example `ts`), `<lane-time:iso-z>`,
  `<lane-time:iso-offset>`, and a placeholder that is only part of a longer string.
- Lists and dicts are rebuilt; the input is not changed (the module's existing promise).

The rewrite changes only the form part of the placeholder; it neither removes nor adds a placeholder and touches no
mask, so it cannot hide a difference the frozen mask lets through (it is an expectation, not a mask).

Side effect on later families, intended: thirteen other recordings hold `<lane-time:space-offset>` (`board_*`,
`parallel_*`, `milestone_parked_continues`, `resume_killed_milestone`, `live_*`, `multi_two_prefixes`,
`store_two_processes_in_order`, `detached_board_pause_resume`); their cards (03.5.9.4 to 03.5.9.7) inherit this
expectation. None of them is in `REPLAYED` today, and no recording now in `REPLAYED` holds a lane-form time, so no
existing replay's expected form changes.

### 5.3 The deviation section

`docs/project/engine-deviations.md`, section `## Every datetime prints as ISO 8601 with a T`, is amended, its heading
unchanged (the anchor must stay):

- **Differs from** also names the lane-form recordings, whose times the frozen mask writes unranked as
  `<lane-time:space-offset>`: `integrate_clean` (`integrate_clean.json:507`, 58 values), `integrate_conflict_resolved`
  (`integrate_conflict_resolved.json:549`, 62 values), `integrate_red_suite` (`integrate_red_suite.json:519`,
  58 values).
- **Milestone 5** line: the replay expects the `T` form for `started_at` and `ended_at` in both the ranked
  `<time:N:...>` and the unranked `<lane-time:...>` placeholders.

No new section: no new difference is decided.

## 6. Tests

### 6.1 The replays (scenario tier, CI `scenario` job)

`test_the_replay_matches_its_recording[<name>]` for the ten names. Scenario tier because the proof is the whole run
through the real wiring, real git and the real board with the scripted stand-in (`xarch where tests/scenario/...`). Each
asserts the scenario's own check passes against `unlit` and the masked replay equals `expected_form(name)`.

### 6.2 The expectation's own cases (scenario tier by folder; no `unlit` run, under a second)

Added to the parametrisation of `test_each_expectation_rewrites_only_its_form` in `test_replay_runs.py`, which pins
each rewrite and that its input is left unchanged:

| id | before | after |
|---|---|---|
| `iso-datetime-rewrites-a-lane-ended-at` | `{"ended_at": "<lane-time:space-offset>"}` | `{"ended_at": "<lane-time:iso-offset>"}` |
| `iso-datetime-leaves-a-lane-time-under-another-key` | `{"ts": "<lane-time:space-offset>"}` | unchanged |
| `iso-datetime-leaves-a-lane-iso-z` | `{"started_at": "<lane-time:iso-z>"}` | unchanged |

They are written first and the first one fails before 5.2 is implemented. They sit in the scenario tier only because
the file does; they are fast and need nothing but the module.

### 6.3 If the plan's re-run shows a difference the exploration did not

Classify it by section 3's rule. An `unlit` defect gets a failing test first in the tier its owning module's folder
gives it (`uv run xarch where`), the fix in that module, a deviation section if it departs from `am`, and a note in the
scenario's map row (as R2's `contract_run` row names its fix). A hiding mask is a `## Findings` entry in the replay map
ending with what closes it. A difference only a frozen-contract change could remove stops the card.

## 7. Verification

- `uv run pytest tests/scenario/test_replay_runs.py -k "one_card or wiring or integrate" -q`: report the counts and
  the test ids it ran (twelve replays, twelve `test_as_am_undoes_as_unlit` cases, and the expectation cases whose ids
  contain those words). Then the card's form, `uv run pytest tests/scenario -k wiring -q`,
  `uv run pytest tests/scenario -k integrate -q` and `uv run pytest tests/scenario -k one_card -q`, reporting what each
  ran besides the replays (the frozen recording tests whose names match).
- `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not
  test_a_scenario_whose_form"`: the fast support tests, including the map test.
- The three gates.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.

## 8. The replay map

The ten rows of `docs/project/engine-test-map/replay.md`, `unlit test` column
`tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`, verdict `deviation`:

- each `wiring_*`: links [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder),
  [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t),
  [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader),
  [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract), as `wiring_card_run`'s row;
- each `integrate_*`: links run tree and ISO datetimes.

The verdict and links follow what the expectations actually change in each recording (the expected form with an
expectation dropped differs from the one with it), not a guess; the plan re-checks that list for each of the ten.
`left` is allowed only for a scenario that cannot be driven without editing a frozen file (M5 §7 l. 148-149), with a
note that starts `card 03.5.9.3, ` and gives the reason; the name then stays out of `REPLAYED`.

`## Findings`: its first line names `7cdbb736` beside `77cfa7d5` and `39a191fc` as replays that showed no difference a
mask hid, unless section 6.3 adds an entry.

## 9. Calls for the maintainer

1. **R1's replay files are extended, not frozen** (as R2 Call 1). Overrule by reading "no existing file is modified"
   literally; then no further scenario can be replayed and every S9 card after 03.5.9.2 stops.
2. **The lane form is one more shape of an existing expectation, not a new expectation.** It is the same deviation; a
   separate `Expectation` would name the same anchor twice.
3. **The seven `wiring_*` rows are `deviation`, not `replayed`**, contrary to the exploration's suggestion: their
   expected forms need four expectations, as `wiring_card_run`'s does.

## 10. Out of scope

- The other 36 scenarios still `left`: cards 03.5.9.4 (milestone, story, parallel), 03.5.9.5 (board), 03.5.9.6 (live,
  detached, signals), 03.5.9.7 (multi-process and store). Their rows stay `left` even though 5.2 already serves their
  lane-form times.
- `one_card_run` and `wiring_card_run`: already replayed by 03.5.9.1; this card only re-runs them.
- Any edit to `masking.py`, a recording, a check, a scenario module or the stand-in.
- `CLAUDE.md`'s stale line that the run commands "do not exist yet"; the map README's milestone 5 section and the
  done-when list (card 03.5.10.1).

## 11. Risks

- The ten replays run serially for about 45 to 90 s each; give the family run `timeout 1800`.
- `wiring_usage_limit_waited` waits on the stand-in's usage-limit reset; it must wait on the event or file the scenario
  already waits on, never a sleep added by the replay.
- Siblings extend `REPLAYED`, `EXPECTATIONS`, the deviations file and the map in parallel; one name per line and one
  table row per scenario keep the merges mechanical.
