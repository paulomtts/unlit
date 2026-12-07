<!-- The spec, prepended verbatim; the plan follows the rule below. -->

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

---

# 03.5.9.3 Replay: the one-card, wiring and integrate families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the ten remaining one-card, wiring and integrate scenarios against `unlit`, each equal to its
recording's expected form, and move their ten replay-map rows from `left` to `deviation`.

**Architecture:** The replay harness of 03.5.9.1 already runs a scenario against `unlit` (`replay_subject.replay`) and
compares it with `replay_expected.expected_form`. This card (1) teaches the existing `iso-datetime` expectation the
unranked lane form `<lane-time:space-offset>` that the frozen mask writes in the integrate recordings, (2) adds the ten
names to `REPLAYED`, and (3) records the result in the replay map and the deviation section. No `unlit/` source changes
unless the re-run of Task 2 finds a defect (then Task 2's Step 9 applies).

**Tech Stack:** Python 3, pytest, `uv`, `ruff` (line length 140), `xarch`.

**Spec:** `docs/superpowers/specs/03-5-9-3-replay-the-one-7cdbb736.md` (prepended above).

## Global Constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, `masking.py`, checks,
  scenario functions and `fake_claude.py` are never edited. This plan creates no file under `tests/scenario/`.
- `git diff --stat main -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.
- Scenario functions and their checks are reused, not copied.
- A difference is (a) an `unlit` defect: failing test first, fix in the owning module; (b) a decided difference: a
  section of `docs/project/engine-deviations.md` and an `Expectation` naming it; (c) a mask that hid something: a
  `## Findings` entry in the replay map, never a widened mask.
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card.
- Waits are on events, files and pids, never a time budget; no sleep is added.
- The replay runs in CI's `scenario` job, never under `uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/`; docstrings state the contract only; no skip, no xfail; no private name reached
  from a test; never loosen a guard, a gate, the profile or an existing test.
- Gates, all green at the end of every task: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`.
- Never use `pkill`, `killall` or a pattern `kill`; stop a long run with `timeout`.

## Review Focus

1. A lane placeholder that is only part of a longer string under `started_at` (e.g. `"<lane-time:space-offset> late"`)
   must stay unchanged: the rewrite matches whole strings only. Pinned in Task 1
   (`iso-datetime-leaves-a-lane-time-inside-a-longer-string`).
2. A value already in the `T` form (`<lane-time:iso-offset>`) under `ended_at` must stay as it is, so applying the
   expectation twice changes nothing. Pinned in Task 1 (`iso-datetime-leaves-a-lane-iso-offset`).
3. Lane times nested in lists of dicts (the `status` tree's `children`, a `runs` list) must be rewritten at every depth.
   Pinned in Task 1 (`iso-datetime-rewrites-a-lane-time-inside-a-list`).
4. A naive space-form lane time (`<lane-time:space-naive>`) is not the decided deviation (offsets stay `+00:00`) and must
   stay unchanged. Pinned in Task 1 (`iso-datetime-leaves-a-lane-space-naive`).
5. A lane-form time under an event's `ts` key is printed by both programs in the same form; the rewrite must not touch it.
   Pinned in Task 1 (`iso-datetime-leaves-a-lane-time-under-another-key`), and by the whole-recording comparison of
   the three `integrate_*` replays in Task 2.

---

### Task 1: `iso-datetime` also rewrites the unranked lane form

**Files:**
- Modify: `tests/scenario/replay_expected.py` (constants after `SPACE_OFFSET`, line 37-38; `_iso_datetimes`, lines 149-157)
- Test: `tests/scenario/test_replay_runs.py` (parametrisation of `test_each_expectation_rewrites_only_its_form`, lines 214-236)

**Interfaces:**
- Consumes: `EXPECTATIONS` (the `Expectation` named `iso-datetime`) and `TIMED_KEYS` from `replay_expected.py`.
- Produces: `LANE_SPACE_OFFSET: str = "<lane-time:space-offset>"` and `LANE_ISO_OFFSET: str = "<lane-time:iso-offset>"`
  in `tests/scenario/replay_expected.py`; the `iso-datetime` expectation's rewrite turns `LANE_SPACE_OFFSET` into
  `LANE_ISO_OFFSET` under a key of `TIMED_KEYS`. Task 2 relies on that through `expected_form`.

- [ ] **Step 1: Write the failing tests**

In `tests/scenario/test_replay_runs.py`, inside the `pytest.mark.parametrize` list of
`test_each_expectation_rewrites_only_its_form`, insert these params directly after the existing
`id="iso-datetime-leaves-another-key"` param (and before the first `repo-docs-root` param):

```python
        pytest.param("iso-datetime", {"ended_at": "<lane-time:space-offset>"}, {"ended_at": "<lane-time:iso-offset>"},
                     id="iso-datetime-rewrites-a-lane-ended-at"),
        pytest.param("iso-datetime", {"ts": "<lane-time:space-offset>"}, {"ts": "<lane-time:space-offset>"},
                     id="iso-datetime-leaves-a-lane-time-under-another-key"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:iso-z>"}, {"started_at": "<lane-time:iso-z>"},
                     id="iso-datetime-leaves-a-lane-iso-z"),
        pytest.param("iso-datetime", {"ended_at": "<lane-time:iso-offset>"}, {"ended_at": "<lane-time:iso-offset>"},
                     id="iso-datetime-leaves-a-lane-iso-offset"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:space-naive>"}, {"started_at": "<lane-time:space-naive>"},
                     id="iso-datetime-leaves-a-lane-space-naive"),
        pytest.param("iso-datetime", {"started_at": "<lane-time:space-offset> late"},
                     {"started_at": "<lane-time:space-offset> late"},
                     id="iso-datetime-leaves-a-lane-time-inside-a-longer-string"),
        pytest.param("iso-datetime", {"runs": [{"started_at": "<lane-time:space-offset>", "ts": "<lane-time:space-offset>"}]},
                     {"runs": [{"started_at": "<lane-time:iso-offset>", "ts": "<lane-time:space-offset>"}]},
                     id="iso-datetime-rewrites-a-lane-time-inside-a-list"),
```

The test body is unchanged: it asserts `(rewritten, before) == (after, kept)`, so each case also proves the input is
not mutated.

- [ ] **Step 2: Run the tests to verify the new ones fail**

Run: `uv run pytest tests/scenario/test_replay_runs.py -k "test_each_expectation_rewrites_only_its_form and iso-datetime" -v`
Expected: `iso-datetime-rewrites-a-lane-ended-at` and `iso-datetime-rewrites-a-lane-time-inside-a-list` FAIL (the
rewritten value still holds `<lane-time:space-offset>`); the other seven `iso-datetime` cases PASS (they pin what must
not change).

- [ ] **Step 3: Implement the lane form in `replay_expected.py`**

In `tests/scenario/replay_expected.py`, replace the `TIMED_KEYS` and `SPACE_OFFSET` block:

```python
TIMED_KEYS = frozenset({"started_at", "ended_at"})
"""The keys whose time a recording holds in the space form and `unlit` prints in the `T` form."""

SPACE_OFFSET = re.compile(r"<time:(?P<rank>\d+):space-offset>")
"""A masked time in the space form with an offset, as a whole string."""
```

with:

```python
TIMED_KEYS = frozenset({"started_at", "ended_at"})
"""The keys whose time a recording holds in the space form and `unlit` prints in the `T` form."""

SPACE_OFFSET = re.compile(r"<time:(?P<rank>\d+):space-offset>")
"""A masked time in the space form with an offset, as a whole string."""

LANE_SPACE_OFFSET = "<lane-time:space-offset>"
"""A time the mask writes unranked in a lane-form body, in the space form with an offset, as a whole string."""

LANE_ISO_OFFSET = "<lane-time:iso-offset>"
"""What `iso-datetime` turns `LANE_SPACE_OFFSET` into under a key of `TIMED_KEYS`."""
```

Then replace the function `_iso_datetimes`:

```python
def _iso_datetimes(value: object) -> object:
    if isinstance(value, list):
        return [_iso_datetimes(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    for key, item in value.items():
        found = SPACE_OFFSET.fullmatch(item) if key in TIMED_KEYS and isinstance(item, str) else None
        rebuilt[key] = f"<time:{found['rank']}:iso-offset>" if found is not None else _iso_datetimes(item)
    return rebuilt
```

with:

```python
def _iso_time(text: str) -> str | None:
    if text == LANE_SPACE_OFFSET:
        return LANE_ISO_OFFSET
    found = SPACE_OFFSET.fullmatch(text)
    return None if found is None else f"<time:{found['rank']}:iso-offset>"


def _iso_datetimes(value: object) -> object:
    if isinstance(value, list):
        return [_iso_datetimes(item) for item in value]
    if not isinstance(value, dict):
        return value
    rebuilt: dict[str, object] = {}
    for key, item in value.items():
        changed = _iso_time(item) if key in TIMED_KEYS and isinstance(item, str) else None
        rebuilt[key] = changed if changed is not None else _iso_datetimes(item)
    return rebuilt
```

No other line of the module changes. The `Expectation("iso-datetime", "every-datetime-prints-as-iso-8601-with-a-t",
_iso_datetimes)` entry of `EXPECTATIONS` stays as it is (same name, same anchor).

- [ ] **Step 4: Run the tests to verify they pass**

Run: `uv run pytest tests/scenario/test_replay_runs.py -k "test_each_expectation_rewrites_only_its_form" -v`
Expected: every case PASSES, including the nine `iso-datetime` ones.

- [ ] **Step 5: Prove no existing replay's expected form changed**

The rewrite must change nothing for the recordings already in `REPLAYED` (none holds a lane-form time). Run:

```bash
grep -l "lane-time:space-offset" $(uv run python -c "from tests.scenario.replay_subject import REPLAYED; print(' '.join(f'tests/scenario/recordings/{n}.json' for n in REPLAYED))") ; echo "exit=$?"
```

Expected: no file printed, `exit=1`.

- [ ] **Step 6: Run the fast support tests and the gates**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`
Expected: all PASS.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green.

- [ ] **Step 7: Commit**

```bash
git add tests/scenario/replay_expected.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): the iso-datetime expectation also turns the unranked lane-time space form into the T form"
```

---

### Task 2: Replay the ten scenarios and record them in the map and the deviation

**Files:**
- Modify: `tests/scenario/replay_subject.py` (`REPLAYED`, lines 44-65)
- Modify: `docs/project/engine-test-map/replay.md` (the `## Findings` first line; ten rows of `## Scenarios`)
- Modify: `docs/project/engine-deviations.md` (section `## Every datetime prints as ISO 8601 with a T`, lines 30-35)
- Test (existing, no change): `tests/scenario/test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario`,
  `::test_the_replay_matches_its_recording[<name>]`, `::test_as_am_undoes_as_unlit[<name>]`

**Interfaces:**
- Consumes: Task 1's `iso-datetime` lane form (through `expected_form`); `replay`, `REPLAYED`, `CHECKED_ONLY` from
  `tests/scenario/replay_subject.py`; `recorder.SCENARIOS` order.
- Produces: `REPLAYED` holding 30 names (the order below); ten map rows with verdict `deviation`.

- [ ] **Step 1: Re-check which expectations each of the ten needs**

Write this script outside the repository, at `/tmp/replay-used-expectations.py` (it is a scratch tool, not committed):

```python
from tests.scenario import recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS

NAMES = ("wiring_critic_spec_once", "wiring_critic_plan_once", "wiring_critic_spec_twice", "wiring_critic_both_once",
         "wiring_ignored_documents", "wiring_usage_limit_far", "wiring_usage_limit_waited", "integrate_clean",
         "integrate_conflict_resolved", "integrate_red_suite")


def apply(value, expectations):
    for expectation in expectations:
        value = expectation.rewrite(value)
    return value


for name in NAMES:
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    base = {key: item for key, item in renamed.items() if key != "am"}
    full = apply(base, EXPECTATIONS)
    used = [each.name for each in EXPECTATIONS if apply(base, [other for other in EXPECTATIONS if other is not each]) != full]
    print(name, used)
```

Run: `uv run python /tmp/replay-used-expectations.py`
Expected (with Task 1 in place):

```
wiring_critic_spec_once ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_critic_plan_once ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_critic_spec_twice ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_critic_both_once ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_ignored_documents ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_usage_limit_far ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
wiring_usage_limit_waited ['run-tree', 'iso-datetime', 'repo-docs-root', 'result-schemas']
integrate_clean ['run-tree', 'iso-datetime']
integrate_conflict_resolved ['run-tree', 'iso-datetime']
integrate_red_suite ['run-tree', 'iso-datetime']
```

These lists decide the links of each row in Step 5. If a list differs, the row's links follow the printed list, each
expectation linked to its `deviation` anchor in `EXPECTATIONS` (labels as in the existing rows: `run tree`,
`ISO datetimes`, `repo docs root`, `result schemas`).

- [ ] **Step 2: Extend `REPLAYED` (this makes the map test fail)**

In `tests/scenario/replay_subject.py`, replace the `REPLAYED` tuple with (one name per line, `recorder.SCENARIOS` order
restricted to non-`left` rows):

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
    "feed_snapshot_race",
    "feed_cursor_above_head",
    "feed_cursor_at_head",
    "feed_replaced_larger",
    "feed_replaced_smaller",
    "feed_from_now",
    "feed_refusals",
    "feed_since_seq_resume",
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
"""The scenarios the replay runs and compares with their recordings."""
```

`CHECKED_ONLY` stays `("contract_backup", "contract_resume")`.

- [ ] **Step 3: Run the map test to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py::test_the_replay_map_has_one_row_per_scenario -v`
Expected: FAIL on `assert tuple(row["scenario"].strip("`") for row in rows if row["verdict"] != "left") == REPLAYED`
(the map's non-`left` rows lack the ten names).

- [ ] **Step 4: Run the ten replays (and the two already there)**

Run: `timeout 1800 uv run pytest tests/scenario/test_replay_runs.py -k "test_the_replay_matches_its_recording and (one_card or wiring or integrate)" -v`
Expected: 12 PASSED: `one_card_run`, `wiring_card_run`, the seven `wiring_*` and the three `integrate_*`. Each asserts
the scenario's own check passes against `unlit` and the masked replay equals `expected_form(name)`.

If any case fails, go to Step 9 before continuing; do not edit the map until all twelve pass.

- [ ] **Step 5: Move the ten rows of the replay map to `deviation`**

In `docs/project/engine-test-map/replay.md`, replace each of these seven rows:

```
| `wiring_critic_spec_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_plan_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_spec_twice` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_critic_both_once` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_ignored_documents` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_far` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `wiring_usage_limit_waited` | left | | card 03.5.9.3, one-card, wiring and integrate |
```

with:

```
| `wiring_critic_spec_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_spec_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_plan_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_plan_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_spec_twice` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_spec_twice]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_critic_both_once` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_critic_both_once]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_ignored_documents` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_ignored_documents]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_usage_limit_far` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_far]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
| `wiring_usage_limit_waited` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[wiring_usage_limit_waited]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t), [repo docs root](../engine-deviations.md#the-walk-seeds-repo_documents-through-the-reader), [result schemas](../engine-deviations.md#a-result-schemas-descriptions-state-the-contract) |
```

and replace these three rows:

```
| `integrate_clean` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_conflict_resolved` | left | | card 03.5.9.3, one-card, wiring and integrate |
| `integrate_red_suite` | left | | card 03.5.9.3, one-card, wiring and integrate |
```

with:

```
| `integrate_clean` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_clean]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `integrate_conflict_resolved` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_conflict_resolved]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `integrate_red_suite` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[integrate_red_suite]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
```

If Step 1 printed a different list for a scenario, that row's links follow Step 1's list instead.

In the same file, under `## Findings`, replace the first line:

```
None of the replays of cards `77cfa7d5` and `39a191fc` shows a difference that a mask hid.
```

with:

```
None of the replays of cards `77cfa7d5`, `39a191fc` and `7cdbb736` shows a difference that a mask hid.
```

(If Step 9 adds a Findings entry for a hiding mask, drop `7cdbb736` from this line and add the entry as the next
numbered item instead.)

- [ ] **Step 6: Amend the deviation section**

In `docs/project/engine-deviations.md`, section `## Every datetime prints as ISO 8601 with a `T`` (heading unchanged),
replace:

```
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all), and
  `one_card_run` (`one_card_run.json:2595`) and `wiring_card_run` (`wiring_card_run.json:291`), 30 values each.
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at` (`replay_expected.py`, `iso-datetime`).
```

with:

```
- **Differs from.** The recordings that mask those values as `<time:N:space-offset>`: `contract_runs`, `contract_status`
  and the other `contract_*` and `board_*` recordings holding a `runs` or `status` read (3,593 values in all), and
  `one_card_run` (`one_card_run.json:2595`) and `wiring_card_run` (`wiring_card_run.json:291`), 30 values each. The
  lane-form recordings, whose times the mask writes unranked as `<lane-time:space-offset>`: `integrate_clean`
  (`integrate_clean.json:507`, 58 values), `integrate_conflict_resolved` (`integrate_conflict_resolved.json:549`,
  62 values) and `integrate_red_suite` (`integrate_red_suite.json:519`, 58 values).
- **Commit.** `265c5ed`.
- **Milestone 5.** The replay must expect the `T` form where a recording holds the space form for `started_at` and
  `ended_at`, in both the ranked `<time:N:...>` and the unranked `<lane-time:...>` placeholders (`replay_expected.py`,
  `iso-datetime`).
```

Confirm the cited lines and counts before saving:

```bash
for n in integrate_clean integrate_conflict_resolved integrate_red_suite; do
  echo "$n $(grep -n -m1 'lane-time:space-offset' tests/scenario/recordings/$n.json | cut -d: -f1) $(grep -o 'lane-time:space-offset' tests/scenario/recordings/$n.json | wc -l)"
done
```

Expected: `integrate_clean 507 58`, `integrate_conflict_resolved 549 62`, `integrate_red_suite 519 58`. If a number
differs, write the measured one in the section.

- [ ] **Step 7: Run the fast support tests (map test now passes)**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`
Expected: all PASS, including `test_the_replay_map_has_one_row_per_scenario`, `test_each_expectation_names_a_section_of_the_deviations`,
`test_every_schema_description_pair_is_found_in_a_replayed_recording` and `test_as_am_undoes_as_unlit[<name>]` for
all 30 names of `REPLAYED`.

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all three green (this includes `tests/architecture/test_map_rows_name_real_tests.py`, which checks the ten
new rows name tests that exist).

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/replay_subject.py docs/project/engine-test-map/replay.md docs/project/engine-deviations.md
git commit -m "test(scenario): replay the wiring and integrate scenarios against unlit and match their recordings"
```

- [ ] **Step 9: Only if Step 4 showed a failing case: classify and resolve it**

Skip this step when all twelve passed. Otherwise, for each failing case, read the diff the assertion prints and
classify it:

1. **An `unlit` defect** (the check fails, or `unlit` prints something wrong): find the owning module with
   `uv run xarch where <path>`, write a failing test in the tier that command names, run it to see it fail, fix the
   module, run it to see it pass, add a section to `docs/project/engine-deviations.md` if the fix departs from `am`,
   and append `; \`unlit\` fix: <what was fixed>` to the scenario's map row (as `contract_run`'s row does). Commit as
   `fix(<module>): <what>` with the test and the fix.
2. **A decided difference no expectation expresses yet:** add a section to `docs/project/engine-deviations.md` (the
   same five bullets as its neighbours), an `Expectation` to `EXPECTATIONS` naming that section's anchor, and two
   params in `test_each_expectation_rewrites_only_its_form` (one rewritten, one left unchanged) written and run red
   first; link it from the row.
3. **A mask that hid something:** add a numbered `## Findings` entry in `replay.md` that ends with what closes it;
   never widen a mask.
4. **Only a frozen-contract change would remove it:** stop the card and report it.

Then re-run Step 4 and Step 7 and commit.

---

### Task 3: Verify the whole card

**Files:** none changed.

- [ ] **Step 1: The family run**

Run: `timeout 1800 uv run pytest tests/scenario/test_replay_runs.py -k "one_card or wiring or integrate" -v`
Expected: PASS for twelve `test_the_replay_matches_its_recording[...]` cases, twelve `test_as_am_undoes_as_unlit[...]`
cases (the same twelve names), and the `test_each_expectation_rewrites_only_its_form` cases whose ids contain those
words (none do; the `iso-datetime` ids do not match). Write the counts and test ids into the report.

- [ ] **Step 2: The card's form**

Run each, with `timeout 1800`, and report what each ran besides the replays (the frozen recording tests whose names
match):

```bash
timeout 1800 uv run pytest tests/scenario -k wiring -q
timeout 1800 uv run pytest tests/scenario -k integrate -q
timeout 1800 uv run pytest tests/scenario -k one_card -q
```

Expected: all PASS.

- [ ] **Step 3: The fast support tests and the gates**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`
Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all PASS, all three gates green.

- [ ] **Step 4: The frozen set is untouched**

Run: `git diff --stat main -- tests/scenario`
Expected: only `tests/scenario/replay_expected.py`, `tests/scenario/replay_subject.py`,
`tests/scenario/test_replay_runs.py` (plus `replay_*.py` / `test_replay_*.py` files from earlier cards on this branch);
no recording, `masking.py`, check, scenario module or `fake_claude.py`.

Run: `grep -rn "^\s*#[^!]" tests/scenario/replay_expected.py tests/scenario/replay_subject.py tests/scenario/test_replay_runs.py`
Expected: no output (no `#` comments).

No commit: nothing changed in this task.
<!-- task-pipeline: validated -->
