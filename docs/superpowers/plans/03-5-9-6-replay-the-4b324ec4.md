<!-- The spec, prepended verbatim; the plan follows the rule below. -->

# 03.5.9.6 replay: the live, detached and signal families

Card `4b324ec4`, story S9 ("The replay") of milestone 5, the sixth of its seven cards; blocked by `5ca8f66f` (03.5.9.5,
the board families), which is done on this branch (`106f782`, `2191cbf`, `0290dcd`). Parent designs:
`docs/superpowers/specs/2026-12-03-phase-03-milestone-5-runs-design.md` (cited **M5**) and
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (cited **P3**). The sibling spec this card follows in shape
is `docs/superpowers/specs/03-5-9-5-replay-the-5ca8f66f.md` (**R5**). `<name>.json:N` is line `N` of
`tests/scenario/recordings/<name>.json`.

## 1. Goal

Replay every scenario of the live, detached and signal families (M5 §7 l. 167: `live_*`, `detached_*` other than the
board ones, `story_detached_*`, `signals_*`, `timeout_*`) against `unlit`; make each equal its recording's expected form,
or, where the form is not reproducible, run its own checks against `unlit` and record why in the replay map.

The ten scenarios, whose rows in `docs/project/engine-test-map/replay.md` (l. 64, 93, 95, 97-103) now read
`left | | card 03.5.9.6, live, detached and signals`:

- `story_detached_pause_resume` (`tests/scenario/story_run.py:344`, check `:224`);
- `detached_milestone` (`tests/scenario/detached_run.py:257`, check `:180`);
- `detached_milestone_pause_resume` (`tests/scenario/detached_pause_resume.py:190`, check `:144`);
- `live_pause_resume`, `live_cancel_relaunch`, `live_reset_relaunch` (`tests/scenario/live_control.py`, checks `:150`,
  `:192`, `:239`);
- `signals_unisolated_detached`, `signals_bwrap_foreground`, `signals_bwrap_detached` (`tests/scenario/agent_signals.py:281-296`,
  shared body `_signal_case`, checks `:180`, `:193`, `:205`);
- `timeout_killed_and_resumed` (`tests/scenario/harness_timeout.py:92`, check `:50`).

Observable result: `uv run pytest tests/scenario -k 'live_ or detached_ or story_detached or signals_ or timeout_' -q`
passes; each of the ten runs either as `test_the_replay_matches_its_recording[<name>]` or as
`test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]`; none of the ten rows still reads
`card 03.5.9.6, live, detached and signals`.

No `unlit` defect is expected: every scenario already passes its own checks against `unlit` once the replay gives it the
seams of section 5. The card is replay wiring, map rows and the CI job's `bwrap`.

## 2. What the spec author measured

Each scenario was run once through `replay()` against `unlit` at `0290dcd`, with the seams of section 5 set by hand
(a scratch script outside the repository, applying exactly what 5.1 and 5.2 add), checked with its own check renamed by
`as_am`, and compared with `expected_form()` under the `EXPECTATIONS` already there. The two detached milestone
scenarios were run three times; the five with a seam were also run once without it.

| scenario | own check (with seams) | diff lines vs expected | without the seam |
|---|---|---|---|
| `story_detached_pause_resume` | passes | 0 | check fails: `expected resume 'am resume <id>'`, got `unlit resume <id>` |
| `detached_milestone` | passes | 44, 59, 44 (git log order only) | check fails: `log '<tmp>/sandbox/data/agent-manager/runs/<id>/run.log'` expected, `unlit` printed `.../data/unlit/runs/<id>/run.log` |
| `detached_milestone_pause_resume` | passes | 59, 44, 56 (git log order only) | check fails: hello's `runs_dir` is `.../data/unlit/runs`, check expects `.../data/agent-manager/runs` |
| `live_pause_resume` | passes | 0 | check fails: `parked ... expected paused` (the `am resume <id>` clause, `live_control.py:163`) |
| `live_cancel_relaunch` | passes | 0 | passes, 0 (no seam needed) |
| `live_reset_relaunch` | passes | 0 | check fails: reset's message names `unlit resume`, check expects `am resume` (`live_control.py:258`) |
| `signals_unisolated_detached` | passes | 0 | not tried (no seam proposed) |
| `signals_bwrap_foreground` | passes | 0 | not tried |
| `signals_bwrap_detached` | passes | 0 | not tried |
| `timeout_killed_and_resumed` | passes | 0 | not tried |

The diffs of the two detached milestone scenarios are only the order of commits in the integrate branch's `git log`
and the `<sha:N>` ranks that follow from it: the same class as R5 §5.4 and the replay map's Findings entry 4. The three
runs differ from each other, so the forms are not reproducible.

Which `EXPECTATIONS` change each recording (each rewrite applied in order, kept when it changed the value):
`run-tree` and `iso-datetime` for all ten; `hello-version` also for `detached_milestone_pause_resume` (already in
`FOLLOWED`, `tests/scenario/test_replay_contract_feed.py:147-150`). `as_am(as_unlit(recording)) == recording` holds for
all ten.

This is evidence, not the proof: the plan re-runs every replay three times (section 7).

## 3. Inherited constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, masks (`masking.py`),
  checks, scenario modules (`story_run.py`, `detached_run.py`, `detached_pause_resume.py`, `live_control.py`,
  `agent_signals.py`, `harness_timeout.py`, `milestone_run.py`, `drive.py`, `sandbox.py`, `recorder.py`) and the
  stand-in (`fake_claude.py`) are never edited (M5 §7 l. 142-153, §7a l. 169-174, §10 Call 5 l. 215; card). The
  replay's own files `replay_subject.py`, `replay_seams.py` and `test_replay_runs.py` grow, as cards 03.5.9.2-5 grew them
  (`git show --stat 2191cbf` edits `replay_seams.py`, `replay_subject.py` and `test_replay_runs.py`; R5 §3). If the
  maintainer reads "no existing file there is modified" literally, the card stops here.
- The scenario functions and their checks are reused, not copied (M5 §7 l. 146).
- A difference is (a) an `unlit` defect: fixed in the owning module, failing test first; (b) an `am` defect or decided
  difference the recording carries: a section of `docs/project/engine-deviations.md` naming the scenario and the
  recording's line, and the replay's expected form says so; (c) a mask that hid something: a `## Findings` entry in the
  replay map, never a widened mask (M5 §7 l. 154-157).
- The replay map: one row per scenario, `replayed`, `deviation` with links, or `left` with the reason (M5 §7 l. 158-159).
  A `left` note matches `LEFT_NOTE` (`tests/scenario/test_replay_runs.py:57`), so this card's start `card 03.5.9.6, `.
- A fix may touch `unlit` code in any of the four modules and the composition root, failing test first (M5 §7a
  l. 170-171); another module is reached only through its `contract/` (M5 §3). A port lands only with its first user.
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card (M5 §7a l. 172-174).
- The engine speaks as `unlit` (P3 §5 l. 112-116): `unlit resume <id>` in the parked report and the reset message is the
  decided form, which is why the checks are given `am`'s names back (5.2), never the other way round.
- Waits are on events, files and pids, never a time budget (M5 §7 l. 160-161; `tests/architecture/test_no_wall_clock.py`).
  The replay adds no wait of its own: the scenarios' own `wait_until`s on files and statuses do the waiting.
- The replay runs in CI's `scenario` job, never under `uv run pytest -q` (M5 §7 l. 150-153, §10 Call 6 l. 216).
- No `#` comments, contract-only docstrings, no skip or xfail, no private name reached from a test; never loosen a guard,
  a gate, the profile or an existing test (`CLAUDE.md`).
- Process safety: the `signals_*` scenarios run real `pkill -f` from the stand-in, on a per-pass uuid pattern, and
  `pkill -f ''` only inside a `bwrap` PID namespace, which the stand-in's guard enforces (`fake_claude.py:649-667`). The
  guard is never edited or bypassed, and no `pkill` is ever run by hand. A stuck replay is stopped with `timeout` or by
  a recorded PID.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green.

## 4. Files

Run `uv run xarch where <path>` before touching any file; all of these exist, and `tests/scenario/*` is the scenario tier.

| File | Change |
|---|---|
| `tests/scenario/replay_seams.py` | `unlit_run_dir`, and the seams `UNLIT_RUN_DIR` and `UNLIT_PAUSE_RUNS` in `SEAMS` (5.1); the `SEAMS` docstring names them. |
| `tests/scenario/replay_subject.py` | `CHECK_SEAMS` gains four entries (5.2); `REPLAYED` and `CHECKED_ONLY` gain names (5.3). Nothing else. |
| `tests/scenario/test_replay_runs.py` | Two seam tests and one check-seam test (6.1). |
| `.github/workflows/ci.yml` | The `scenario` job installs `bwrap` and proves it can make a PID namespace (5.4). |
| `docs/project/engine-test-map/replay.md` | The ten rows and the Findings (section 8). |

No change to `unlit/`, `masking.py`, a recording, a check, a scenario module, the stand-in, `replay_expected.py` or
`engine-deviations.md` unless 6.3 finds a difference the measurement did not.

## 5. Behaviour

### 5.1 The detached milestone scenarios read `unlit`'s runs folder

Both differences are the decided [run tree](../../project/engine-deviations.md) deviation ("The run tree lies in
`unlit`'s data folder"): `unlit` prints paths under `<data>/unlit/`, while the frozen modules build the path they compare
with from `<data>/agent-manager/`. The sandbox's `agent-manager` link to `unlit` (`replay_subject.py:29`, `:149-158`)
serves every module that only reads a file through it; it does not serve a module that compares a printed path as text.

- `detached_milestone`: `detached_run.detached_milestone` (`detached_run.py:265`, `:279`) records
  `observed.run_dir = str(run_dir(sandbox, run_id))`, where `run_dir` is `drive.run_dir` imported into `detached_run`
  (l. 30), and the check (l. 187) requires the detach envelope's `data.log` to equal `f"{run_dir}/run.log"`.
  The replay adds to `replay_seams.py`:
  - `unlit_run_dir(sandbox: Sandbox, run_id: str) -> Path`, returning `unlit_runs_folder(sandbox) / run_id`;
  - `UNLIT_RUN_DIR = Seam(detached_run, "run_dir", lambda _: unlit_run_dir)`;
  - `SEAMS["detached_milestone"] = (UNLIT_RUN_DIR,)`.
  The seam replaces the name only in `detached_run`'s namespace, so `drive.run_dir` and every other module that imported
  it are unchanged; every other use of `run_dir` inside `detached_run` during this scenario reads files, which the real
  folder serves as well as the link.
- `detached_milestone_pause_resume`: `detached_pause_resume` imports `runs_folder` from `detached_run`
  (`detached_pause_resume.py:12`) and records it as `observed.runs_dir` (l. 233), which the check compares with the
  follower's hello (`hello_failures`, l. 88, called at l. 151). The replay adds:
  - `UNLIT_PAUSE_RUNS = Seam(detached_pause_resume, "runs_folder", lambda _: unlit_runs_folder)`;
  - `SEAMS["detached_milestone_pause_resume"] = (UNLIT_PAUSE_RUNS,)`.

Each seam changes where the check looks, never what it checks. The `SEAMS` docstring gains one clause per scenario, in
the style of the existing ones ("`detached_milestone`'s check compares the detach's log with `unlit`'s run folder, and
`detached_milestone_pause_resume`'s the watch's runs folder with `unlit`'s runs folder (deviation "The run tree lies in
`unlit`'s data folder")").

### 5.2 The checks that read `am`'s names are given them

Four scenarios call their check through a module global (the scenario names `<name>_failures` when it runs, so the
name is resolved at call time), and the check compares a text `unlit` prints as `unlit`:

| scenario | `CHECK_SEAMS` entry | the text (frozen line) |
|---|---|---|
| `story_detached_pause_resume` | `(story_run, "story_detached_pause_resume_failures")` | `am resume {run_id}` (`story_run.py:253`) |
| `detached_milestone_pause_resume` | `(detached_pause_resume, "detached_milestone_pause_resume_failures")` | `am resume {run_id}` (`detached_pause_resume.py:166`) |
| `live_pause_resume` | `(live_control, "live_pause_resume_failures")` | `am resume {run_id}` (`live_control.py:163`) |
| `live_reset_relaunch` | `(live_control, "live_reset_relaunch_failures")` | reset's message (`:258`) and the canceled-resume refusal (`:269`) |

`CHECK_SEAMS` (`replay_subject.py:204`) gains these four; `_apply_seams` (`test_replay_runs.py`) already sets each to
`in_am_form` of itself while the scenario runs, so nothing else changes. `live_cancel_relaunch`, `detached_milestone`, the
three `signals_*` and `timeout_killed_and_resumed` get no entry: they ran clean without one (section 2), or their checks
name no `am` text a reading shows (`agent_signals.py:180-215`, `harness_timeout.py:50-89`). The test's final
`recorder.CHECKS[name](check_form(name)(value))` is unchanged; `check_form` gives these ten `as_am`.

### 5.3 `REPLAYED` and `CHECKED_ONLY`

`REPLAYED` gains every scenario whose replay equals its expected form on each of three re-runs (section 7). By the
measurement: `story_detached_pause_resume`, `live_pause_resume`, `live_cancel_relaunch`, `live_reset_relaunch`,
`signals_unisolated_detached`, `signals_bwrap_foreground`, `signals_bwrap_detached`, `timeout_killed_and_resumed`.

The order of `REPLAYED` is the order of the non-`left` rows of the replay map
(`test_the_replay_map_has_one_row_per_scenario`). So:

- `story_detached_pause_resume` goes right after `story_two_in_sequence`;
- `live_pause_resume`, `live_cancel_relaunch`, `live_reset_relaunch`, `signals_unisolated_detached`,
  `signals_bwrap_foreground`, `signals_bwrap_detached`, `timeout_killed_and_resumed`, in that order, go right after
  `detached_board_pause_resume` and before `contract_am`.

`CHECKED_ONLY` gains `detached_milestone` and `detached_milestone_pause_resume`, whose forms are not reproducible
(section 2; R5 §5.4's rule): a mask is never widened and an expectation never rewrites the replay's form. A name is in
one of the two tuples, never both (`test_a_checked_only_scenario_is_never_also_replayed`).

If a re-run of a name listed for `REPLAYED` differs, R5 §5.4 applies: diffs that differ between runs send it to
`CHECKED_ONLY` and Findings entry 4; the same non-empty diff every time is a real difference, classified by 6.3.

### 5.4 The CI `scenario` job has a working `bwrap`

`signals_bwrap_foreground` and `signals_bwrap_detached` run `unlit` with `--isolation bwrap`, and the scenario raises
`RecordingError` when `bwrap` is not on `PATH` (`agent_signals.require_bwrap`, l. 82-85: "these cases never skip"). The
`scenario` job (`.github/workflows/ci.yml:35-45`) installs `brd` but not `bwrap`, and the `ubuntu-latest` runner's
kernel may refuse an unprivileged user namespace (Ubuntu 24.04's AppArmor setting
`kernel.apparmor_restrict_unprivileged_userns`). Without both, the two replays fail in CI only. The job gains, before
`uv run pytest tests/scenario -q`:

```yaml
      - run: sudo apt-get update && sudo apt-get install -y bubblewrap
      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi
      - run: bwrap --unshare-pid --dev-bind / / true
```

The third step fails the job with `bwrap`'s own message when the namespace cannot be made, so a broken runner reads as
that, not as a scenario failure. This adds to the gate; it removes nothing. **Call** (the spec author's, for the
maintainer to overrule): the card owns this step because its replays are what need it; the alternative, listing the two
`bwrap` scenarios `left` for CI, would leave the isolation claim unproved where it matters.

## 6. Tests

### 6.1 The seams (scenario tier, `tests/scenario/test_replay_runs.py`)

Written before 5.1's, 5.2's and 5.3's code; each fails before (an `ImportError`, a `KeyError` or a failed assertion)
and passes after. Scenario tier
because the file is that tier's (`xarch where`), and they test the replay's own support; they are fast (no scenario
runs) and follow `test_the_detached_board_reads_unlits_boards_folder`.

| Test | Proves |
|---|---|
| `test_the_detached_milestone_reads_unlits_run_folder` | for a sandbox from `build_replay_sandbox(tmp_path)`: `unlit_run_dir(built, "r")` is `built.data_home / "unlit" / "runs" / "r"`; `SEAMS["detached_milestone"] == (UNLIT_RUN_DIR,)`; `(UNLIT_RUN_DIR.owner, UNLIT_RUN_DIR.name) == (detached_run, "run_dir")`; `UNLIT_RUN_DIR.wrap(detached_run.run_dir) is unlit_run_dir` |
| `test_the_detached_milestone_pause_resume_reads_unlits_runs_folder` | `SEAMS["detached_milestone_pause_resume"] == (UNLIT_PAUSE_RUNS,)`; owner and name are `(detached_pause_resume, "runs_folder")`; the wrap gives `unlit_runs_folder`, which names `built.data_home / "unlit" / "runs"` |
| `test_each_check_seam_names_a_check_of_its_scenario` | `set(CHECK_SEAMS)` is exactly `one_card_run`, `detached_board_pause_resume` and the four names of 5.2 (this is what fails before); and for every `name` in `CHECK_SEAMS`: `name` is in `REPLAYED` or `CHECKED_ONLY`, and `getattr(module, attribute)` is `recorder.CHECKS[name]` (the seam wraps the very check the recorder runs, so a typo in an attribute name fails here, not 4 minutes into a replay) |

The third test covers the existing two entries too; if either fails it (it should not: `recorder.CHECKS` maps each name to
its case's `check`), that is a finding to report, not a reason to drop the test.

### 6.2 The replays (scenario tier, CI `scenario` job)

`test_the_replay_matches_its_recording[<name>]` and `test_as_am_undoes_as_unlit[<name>]` for each name added to
`REPLAYED`; `test_a_scenario_whose_form_is_left_still_passes_its_checks[<name>]` for each added to `CHECKED_ONLY`.
Scenario tier because the proof is the whole run through real processes, process groups, signals, git and the board.
`test_the_replay_map_has_one_row_per_scenario` proves the map and `REPLAYED` agree.

### 6.3 If a re-run shows a difference the measurement did not

Classify it by section 3's rule. An `unlit` defect gets a failing test first in the tier its owning module's folder
gives it, the fix there, a deviation section only if it departs from `am`, and a note in the scenario's map row. A
decided difference an expectation can express (a rewrite of the recording's form, never the replay's) gets an
`Expectation` in `replay_expected.py` naming its deviation section, with cases written first in the style of
`test_each_new_expectation_rewrites_only_its_form`. A hiding mask or a non-reproducible form is a `## Findings` entry
ending with what closes it. A difference only a frozen-contract change could remove stops the card.

## 7. Verification

- Each of the ten replays runs three times against the final commit (the eight in `REPLAYED` through
  `test_the_replay_matches_its_recording`, the two in `CHECKED_ONLY` through
  `test_a_scenario_whose_form_is_left_still_passes_its_checks`, plus once each through `replay()` compared with
  `expected_form` to record the diff counts for Findings entry 4). A name stays in `REPLAYED` only if every run equals
  the expected form. Report every diff line count.
- `timeout 3600 uv run pytest tests/scenario -k 'live_ or detached_ or story_detached or signals_ or timeout_' -q`:
  report the counts and what it ran (the family's replays and checked-only cases, the two `detached_board*` replays the
  expression also matches, the frozen recording tests whose ids match, and the support tests whose ids match, such as
  the new seam tests).
- `uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not
  test_the_replay_matches_its_recording and not test_a_scenario_whose_form"`: the fast support tests, the map test and
  the expectation scopes included.
- The three gates.
- `git diff --stat 0290dcd -- tests/scenario` (the card's base; against `main` the list also holds files earlier cards
  added) lists only `replay_*.py` and `test_replay_*.py` files.
- `git diff 0290dcd -- .github/workflows/ci.yml` shows only the three added steps of 5.4.
- `tests/scenario/test_docs.py::test_the_ci_runs_the_scenarios_without_am`, which reads `ci.yml` as text, passes.

## 8. The replay map

The ten rows of `docs/project/engine-test-map/replay.md`, each in place (the map's row order does not change):

- a name in `REPLAYED`: verdict `deviation`, `unlit test` column
  `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[<name>]`, note
  `[run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t)`
  (both change every one of these recordings, section 2); `story_detached_pause_resume`, `live_pause_resume` and
  `live_reset_relaunch` add "; replay seam: its check is given `am`'s names".
- `detached_milestone`: verdict `left`, empty `unlit test`, note `card 03.5.9.6, the order of the integrate branch's
  `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not
  reproducible (Findings 4); replay seam: `detached_run.run_dir` reads `unlit`'s run folder;
  `test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone]` runs its own checks against `unlit``.
- `detached_milestone_pause_resume`: the same, with "replay seam: `detached_pause_resume.runs_folder` reads `unlit`'s
  runs folder, and its check is given `am`'s names" and its own test id.

`## Findings`:

- The first line names `4b324ec4` after `5ca8f66f`.
- Entry 4 is joined by `detached_milestone` and `detached_milestone_pause_resume` with their measured diff counts from
  section 7; it still ends `Milestone 5, the maintainer's call.`

No other entry; no deviation section.

## 9. Out of scope

- The other replay families: `board_*`, `detached_board*` (card 03.5.9.5, done); `multi_*`, `store_*` (card 03.5.9.7).
  Their rows stay as they are.
- Making the integrate branch's `git log` order reproducible (Findings 4, the maintainer's call).
- Any change to a mask, a recording, a check, a scenario module or the stand-in's `pkill` guard.
- The milestone-5 map README section and the done-when list (story S10).
- Any change to `unlit/`, unless 6.3 finds a defect.

---

# 03.5.9.6 Replay: the live, detached and signal families — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Replay the ten live, detached and signal scenarios against `unlit`: eight into `REPLAYED` (forms equal to
their recordings' expected forms), the two detached milestone scenarios into `CHECKED_ONLY` (forms not reproducible,
own checks run), with the replay seams their checks need and a CI `scenario` job that has a working `bwrap`.

**Architecture:** No `unlit` code changes. Two `Seam`s in `tests/scenario/replay_seams.py` point
`detached_run.run_dir` and `detached_pause_resume.runs_folder` at `unlit`'s run tree; four `CHECK_SEAMS` entries in
`tests/scenario/replay_subject.py` hand four checks `am`'s names back with `in_am_form`. Each scenario is then run three
times, classified, and recorded in `REPLAYED` / `CHECKED_ONLY` and the replay map. The CI `scenario` job installs
`bubblewrap` and proves it can make a PID namespace before the scenarios run.

**Tech Stack:** Python 3.13, pytest, `uv`, `ruff` (line length 140, `E`/`I` selected), `xarch`, GitHub Actions YAML.

**Spec:** `docs/superpowers/specs/03-5-9-6-replay-the-4b324ec4.md` (prepended above).

## Global Constraints

- New files under `tests/scenario/` are named `replay_*.py` or `test_replay_*.py`; recordings, `masking.py`, checks,
  scenario modules (`story_run.py`, `detached_run.py`, `detached_pause_resume.py`, `live_control.py`,
  `agent_signals.py`, `harness_timeout.py`, `milestone_run.py`, `drive.py`, `sandbox.py`, `recorder.py`) and
  `fake_claude.py` are never edited. This plan creates no file under `tests/scenario/`; it grows `replay_seams.py`,
  `replay_subject.py` and `test_replay_runs.py` only.
- `git diff --stat 0290dcd -- tests/scenario` lists only `replay_*.py` and `test_replay_*.py` files.
- `git diff 0290dcd -- .github/workflows/ci.yml` shows only the three added steps of spec 5.4.
- The scenario functions and their checks are reused, never copied.
- A difference is classified by spec section 3 / 6.3: `unlit` defect (failing test first, fix in the owning module), a
  decided difference (deviation section + `Expectation`), or a hiding mask / non-reproducible form (a `## Findings`
  entry ending with what closes it). Never widen a mask; never rewrite the replay's form.
- A `left` row's note starts `card 03.5.9.6, ` (`LEFT_NOTE`, `tests/scenario/test_replay_runs.py:57`).
- Frozen contracts: the event line, the envelope `{"ok": true, "data"}` / `{"ok": false, "error": {"type", "message"}}`,
  exit codes 0, 1, 3. A scenario that can only pass by changing one stops the card.
- The engine speaks as `unlit`: checks are given `am`'s names back, never the other way round.
- Waits are on events, files and pids, never a time budget; the replay adds no wait of its own.
- The replay runs in CI's `scenario` job, never under `uv run pytest -q`.
- No `#` comments in `unlit/` or `tests/` (tool directives stay); docstrings state the contract only; no skip or xfail;
  no private name of another module reached from a test; never loosen a guard, a gate, the profile or an existing test.
- Process safety: the `signals_*` scenarios run real `pkill -f` from the stand-in, guarded by `fake_claude.py:649-667`;
  the guard is never edited or bypassed, and no `pkill`, `killall` or pattern `kill` is ever run by hand. A stuck
  replay is stopped with `timeout` (`timeout 1800` per probe, `timeout 3600` per family run) or by a PID you recorded.
- Never bare `git stash`; use a WIP commit to set work aside.
- Run `uv run xarch where <path>` before touching any file.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, all green at the end of every task.

## Review Focus

1. **A `CHECK_SEAMS` entry naming the wrong module or a misspelt attribute**: `monkeypatch.setattr` would raise or,
   worse, wrap a function the scenario never calls, and the failure would only show minutes into a replay. Pinned by
   Task 3's `test_each_check_seam_names_a_check_of_its_scenario` (spec 6.1), which demands the wrapped attribute *is*
   `recorder.CHECKS[name]`.
2. **A seam that leaks beyond its own module**: `detached_run.run_dir` and `detached_pause_resume.runs_folder` are names
   imported from `drive` and `detached_run`; replacing them must not change `drive.run_dir`,
   `detached_pause_resume.run_dir` or `detached_run.runs_folder`, which other scenarios read files through. Pinned by
   Task 2's `test_the_detached_milestone_seams_change_only_their_own_modules`.
3. **The CI runner has no `bwrap`, or its kernel refuses an unprivileged user namespace**: the two `signals_bwrap_*`
   replays would raise `RecordingError` in CI only. Pinned by Task 1's
   `test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios` (the three steps exist and come before
   `uv run pytest tests/scenario -q`) and by the step `bwrap --unshare-pid --dev-bind / / true` itself in CI.
4. **A check wrapper left installed after a replay** (a later replay of the same session wrapping an already wrapped
   check, or a recording test calling the wrapped check): `monkeypatch` must restore it. Pinned by Task 3's
   `test_each_check_seam_names_a_check_of_its_scenario`, which is appended at the end of `test_replay_runs.py` and so
   runs after the parametrized replays in the same session; Task 4 Step 2 runs the whole file in order.
5. **A `REPLAYED` name whose form varies between runs** (a timing-dependent order, as Findings 4's `git log`): CI would
   flake. Pinned by the three-round rule of Task 3 Steps 4-5 and Task 4 Step 1: a name stays in `REPLAYED` only if every
   round equals the expected form.

---

### Task 1: The CI `scenario` job has a working `bwrap`

**Files:**
- Modify: `.github/workflows/ci.yml:35-45` (the `scenario` job: three steps before `- run: uv run pytest tests/scenario -q`)
- Test: `tests/scenario/test_replay_runs.py` (one fast support test, appended at the end of the file)

**Interfaces:**
- Consumes: `tests.scenario.replay_subject.REPOSITORY: Path` (already imported in `test_replay_runs.py`).
- Produces: `tests.scenario.test_replay_runs.CI: Path`, `BWRAP_STEPS: tuple[str, ...]` (module constants of the test
  file only; nothing else uses them).

- [ ] **Step 1: Write the failing test**

Run `uv run xarch where tests/scenario/test_replay_runs.py` and `uv run xarch where .github/workflows/ci.yml` first.

In `tests/scenario/test_replay_runs.py`, after the `DEVIATION_LINK` constant and its docstring (l. 60-61), add:

```python
CI = REPOSITORY / ".github" / "workflows" / "ci.yml"
"""The repository's CI workflow."""

BWRAP_STEPS = (
    "      - run: sudo apt-get update && sudo apt-get install -y bubblewrap",
    "      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then"
    " sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi",
    "      - run: bwrap --unshare-pid --dev-bind / / true",
)
"""The `scenario` job's steps that install `bwrap` and prove it can make a PID namespace, in order."""
```

Append at the end of the file:

```python
def test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios():
    lines = CI.read_text(encoding="utf-8").split("\n  scenario:\n", 1)[1].splitlines()
    steps = [line for line in lines if line.startswith("      - ")]
    scenarios = steps.index("      - run: uv run pytest tests/scenario -q")

    assert [step for step in steps[:scenarios] if step in BWRAP_STEPS] == list(BWRAP_STEPS)
```

(The `scenario` job is the last job of `ci.yml`, so everything after `  scenario:` is that job.)

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios`
Expected: FAIL, `assert [] == ['      - run: sudo apt-get update && sudo apt-get install -y bubblewrap', ...]`.

- [ ] **Step 3: Add the three steps**

In `.github/workflows/ci.yml`, in the `scenario` job, between `      - run: command -v brd` and
`      - run: uv run pytest tests/scenario -q`, insert (exactly these lines, six-space indent, no comments):

```yaml
      - run: sudo apt-get update && sudo apt-get install -y bubblewrap
      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi
      - run: bwrap --unshare-pid --dev-bind / / true
```

The job then reads:

```yaml
  scenario:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: astral-sh/setup-uv@v10.3.3
      - run: uv python install 3.13
      - run: uv sync --locked
      - run: uv tool install git+https://github.com/paulomtts/brd@v0.1.0
      - run: echo "$(uv tool dir --bin)" >> "$GITHUB_PATH"
      - run: command -v brd
      - run: sudo apt-get update && sudo apt-get install -y bubblewrap
      - run: if [ -e /proc/sys/kernel/apparmor_restrict_unprivileged_userns ]; then sudo sysctl -w kernel.apparmor_restrict_unprivileged_userns=0; fi
      - run: bwrap --unshare-pid --dev-bind / / true
      - run: uv run pytest tests/scenario -q
```

- [ ] **Step 4: Run the new test, the CI text test and a YAML parse**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_docs.py -q -k "test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios or test_the_ci_runs_the_scenarios_without_am"
uv run python -c "import yaml, pathlib; job = yaml.safe_load(pathlib.Path('.github/workflows/ci.yml').read_text())['jobs']['scenario']; print([s.get('run') for s in job['steps']][-4:])"
bwrap --unshare-pid --dev-bind / / true && echo bwrap-ok
git diff 0290dcd -- .github/workflows/ci.yml
```
Expected: 2 passed; the parse prints the three new commands then `uv run pytest tests/scenario -q` (if `yaml` is not
importable in the environment, use `uv run --with pyyaml python -c ...`); `bwrap-ok` locally; the diff shows only the
three added lines.

- [ ] **Step 5: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add .github/workflows/ci.yml tests/scenario/test_replay_runs.py
git commit -m "ci(scenario): install bwrap and prove it can make a PID namespace before the scenarios run"
```

---

### Task 2: The detached milestone replays read `unlit`'s run tree

**Files:**
- Modify: `tests/scenario/replay_seams.py` (the `from tests.scenario import (...)` block; a new function `unlit_run_dir`
  and the constants `UNLIT_RUN_DIR`, `UNLIT_PAUSE_RUNS` after `UNLIT_RUNS`; two `SEAMS` entries; the `SEAMS` docstring)
- Test: `tests/scenario/test_replay_runs.py` (imports; three fast support tests appended at the end)

**Interfaces:**
- Consumes: `tests.scenario.replay_seams.unlit_runs_folder(sandbox: Sandbox) -> Path` (exists, l. 133),
  `Seam(owner, name, wrap)` (exists), `tests.scenario.detached_run.run_dir` (the name `drive.run_dir` imported into
  `detached_run`, `(sandbox: Sandbox, run_id: str) -> Path`), `tests.scenario.detached_pause_resume.runs_folder`
  (the name `detached_run.runs_folder` imported into `detached_pause_resume`, `(sandbox: Sandbox) -> Path`),
  `_apply_seams(name, monkeypatch)` (the test file's own helper, l. 82).
- Produces: `tests.scenario.replay_seams.unlit_run_dir(sandbox: Sandbox, run_id: str) -> Path`,
  `UNLIT_RUN_DIR: Seam`, `UNLIT_PAUSE_RUNS: Seam`, `SEAMS["detached_milestone"] == (UNLIT_RUN_DIR,)`,
  `SEAMS["detached_milestone_pause_resume"] == (UNLIT_PAUSE_RUNS,)`.

- [ ] **Step 1: Write the failing tests**

Run `uv run xarch where tests/scenario/replay_seams.py` first.

In `tests/scenario/test_replay_runs.py`, change the two imports at l. 17 and l. 20 to:

```python
from tests.scenario import detached_board_pause_resume, detached_pause_resume, detached_run, drive, recorder, recording, sandbox
```

```python
from tests.scenario.replay_seams import (
    SEAMS,
    UNLIT_BOARDS,
    UNLIT_PAUSE_RUNS,
    UNLIT_RUN_DIR,
    UNLIT_RUNS,
    check_form,
    unlit_boards_folder,
    unlit_run_dir,
    unlit_runs_folder,
)
```

(that order is what `ruff`'s `I` rule wants; the planner checked it with `ruff check --select I --fix`).

Append at the end of the file:

```python
def test_the_detached_milestone_reads_unlits_run_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        unlit_run_dir(built, "r"),
        SEAMS["detached_milestone"],
        (UNLIT_RUN_DIR.owner, UNLIT_RUN_DIR.name),
        UNLIT_RUN_DIR.wrap(detached_run.run_dir),
    ) == (built.data_home / "unlit" / "runs" / "r", (UNLIT_RUN_DIR,), (detached_run, "run_dir"), unlit_run_dir)


def test_the_detached_milestone_pause_resume_reads_unlits_runs_folder(tmp_path):
    built = build_replay_sandbox(tmp_path)

    assert (
        SEAMS["detached_milestone_pause_resume"],
        (UNLIT_PAUSE_RUNS.owner, UNLIT_PAUSE_RUNS.name),
        UNLIT_PAUSE_RUNS.wrap(detached_pause_resume.runs_folder),
        unlit_runs_folder(built),
    ) == (
        (UNLIT_PAUSE_RUNS,), (detached_pause_resume, "runs_folder"), unlit_runs_folder, built.data_home / "unlit" / "runs",
    )


def test_the_detached_milestone_seams_change_only_their_own_modules(monkeypatch):
    kept = (drive.run_dir, detached_pause_resume.run_dir, detached_run.runs_folder)

    _apply_seams("detached_milestone", monkeypatch)
    _apply_seams("detached_milestone_pause_resume", monkeypatch)

    assert (detached_run.run_dir, detached_pause_resume.runs_folder) == (unlit_run_dir, unlit_runs_folder)
    assert (drive.run_dir, detached_pause_resume.run_dir, detached_run.runs_folder) == kept
```

- [ ] **Step 2: Run them to verify they fail**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k "detached_milestone"`
Expected: ERROR at collection, `ImportError: cannot import name 'UNLIT_PAUSE_RUNS' from 'tests.scenario.replay_seams'`.

- [ ] **Step 3: Add the seams**

In `tests/scenario/replay_seams.py`:

(a) The import block becomes:

```python
from tests.scenario import (
    contract_control,
    contract_reads,
    contract_run,
    detached_board_pause_resume,
    detached_pause_resume,
    detached_run,
    store_contention,
)
```

(b) After `UNLIT_RUNS = Seam(...)` and its docstring (l. 138-139), add:

```python


def unlit_run_dir(sandbox: Sandbox, run_id: str) -> Path:
    """The folder `unlit` keeps the run `run_id`'s files in, under the sandbox's data folder."""
    return unlit_runs_folder(sandbox) / run_id


UNLIT_RUN_DIR = Seam(detached_run, "run_dir", lambda _: unlit_run_dir)
"""`detached_run.run_dir`, which names a run's folder in `am`'s runs folder, made to name it in `unlit`'s."""

UNLIT_PAUSE_RUNS = Seam(detached_pause_resume, "runs_folder", lambda _: unlit_runs_folder)
"""`detached_pause_resume.runs_folder`, which names `am`'s runs folder, made to name `unlit`'s."""
```

(c) In `SEAMS`, after `"detached_board_pause_resume": (UNLIT_RUNS,),`, add:

```python
    "detached_milestone": (UNLIT_RUN_DIR,),
    "detached_milestone_pause_resume": (UNLIT_PAUSE_RUNS,),
```

(d) The `SEAMS` docstring's last sentence, from "`detached_board`'s check looks", becomes (the start of the docstring
is unchanged; rewrap to 120 columns as the rest of the file is):

```python
"""... the two replaced-database
feeds remove `runs.db`; `detached_board`'s check looks for the board's log and report in `unlit`'s boards folder,
`detached_board_pause_resume`'s for the watch's runs folder in `unlit`'s runs folder, `detached_milestone`'s compares
the detach's log with `unlit`'s run folder, and `detached_milestone_pause_resume`'s the watch's runs folder with
`unlit`'s runs folder (deviation "The run tree lies in `unlit`'s data folder")."""
```

- [ ] **Step 4: Run the support tests**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
```
Expected: all pass, the three new tests included.

- [ ] **Step 5: Gates**

Run: `uv run pytest -q && uv run ruff check && uv run xarch check --strict`
Expected: all green.

- [ ] **Step 6: Commit**

```bash
git add tests/scenario/replay_seams.py tests/scenario/test_replay_runs.py
git commit -m "test(scenario): the detached milestone replays read unlit's run folder and runs folder"
```

---

### Task 3: Give four checks `am`'s names, replay the ten scenarios and record them

**Files:**
- Modify: `tests/scenario/replay_subject.py` (the `from tests.scenario import ...` line; `CHECK_SEAMS` and its
  docstring; `REPLAYED`; `CHECKED_ONLY`)
- Modify: `docs/project/engine-test-map/replay.md` (rows l. 64, 93, 95, 97-103; `## Findings`)
- Test: `tests/scenario/test_replay_runs.py` (one fast support test appended at the end)
- Possibly modify (only per spec 6.3): `tests/scenario/replay_expected.py`, `docs/project/engine-deviations.md`, an
  `unlit` module with its failing test first
- Create outside the repository: `/tmp/replay-4b324ec4/probe.py`, `/tmp/replay-4b324ec4/links.py` (measuring scripts,
  never committed)

**Interfaces:**
- Consumes: Task 2's `SEAMS["detached_milestone"]`, `SEAMS["detached_milestone_pause_resume"]`;
  `tests.scenario.replay_subject.replay(name: str, folder: Path) -> dict`, `in_am_form`;
  `tests.scenario.replay_expected.expected_form(name) -> dict`, `EXPECTATIONS`; `tests.scenario.replay_seams.check_form`;
  `tests.scenario.recorder.CHECKS: dict[str, Callable[[dict], list[str]]]`; `tests.scenario.recording.dump`, `load`,
  `RECORDINGS_DIR`; `tests.scenario.masking.as_unlit`.
- Produces: `CHECK_SEAMS` with six entries; `REPLAYED` and `CHECKED_ONLY` together holding all ten names of this card,
  each exactly once.

- [ ] **Step 1: Write the failing check-seam test**

Append at the end of `tests/scenario/test_replay_runs.py`:

```python
def test_each_check_seam_names_a_check_of_its_scenario():
    assert set(CHECK_SEAMS) == {
        "one_card_run",
        "detached_board_pause_resume",
        "story_detached_pause_resume",
        "detached_milestone_pause_resume",
        "live_pause_resume",
        "live_reset_relaunch",
    }
    assert [name for name in CHECK_SEAMS if name not in REPLAYED and name not in CHECKED_ONLY] == []
    assert [name for name, (module, attribute) in CHECK_SEAMS.items() if getattr(module, attribute) is not recorder.CHECKS[name]] == []
```

- [ ] **Step 2: Run it to verify it fails**

Run: `uv run pytest tests/scenario/test_replay_runs.py -q -k test_each_check_seam_names_a_check_of_its_scenario`
Expected: FAIL on the first assertion: `Extra items in the right set: 'story_detached_pause_resume'`, ... (the four new
names).

- [ ] **Step 3: Add the four `CHECK_SEAMS` entries**

In `tests/scenario/replay_subject.py`:

(a) The import at l. 16 becomes:

```python
from tests.scenario import detached_board_pause_resume, detached_pause_resume, live_control, masking, recorder, recording, story_run
```

(b) `CHECK_SEAMS` and its docstring become:

```python
CHECK_SEAMS: dict[str, tuple[ModuleType, str]] = {
    "one_card_run": (recorder, "one_card_run_failures"),
    "story_detached_pause_resume": (story_run, "story_detached_pause_resume_failures"),
    "detached_milestone_pause_resume": (detached_pause_resume, "detached_milestone_pause_resume_failures"),
    "detached_board_pause_resume": (detached_board_pause_resume, "detached_board_pause_resume_failures"),
    "live_pause_resume": (live_control, "live_pause_resume_failures"),
    "live_reset_relaunch": (live_control, "live_reset_relaunch_failures"),
}
"""Each scenario the replay runs whose function calls its own check through a module attribute and whose check reads
`am`'s names, to that `(module, attribute)`: the replay sets it to `in_am_form` of itself while the scenario runs."""
```

The test still fails now (on the second assertion, `detached_milestone_pause_resume` and the three others are in
neither tuple); Step 6 makes it pass. Run `uv run ruff check tests/scenario/replay_subject.py` (expected: clean).

- [ ] **Step 4: Write the probe (outside the repository)**

```bash
mkdir -p /tmp/replay-4b324ec4/out
```

Create `/tmp/replay-4b324ec4/probe.py`. It applies the same seams `_apply_seams` in `test_replay_runs.py` applies (the
process ends after one scenario, so nothing is restored):

```python
import difflib
import sys
import tempfile
from pathlib import Path

from tests.scenario import recorder, recording
from tests.scenario.replay_expected import expected_form
from tests.scenario.replay_seams import SEAMS, check_form
from tests.scenario.replay_subject import CHECK_SEAMS, in_am_form, replay

name, out = sys.argv[1], Path(sys.argv[2])
for module, attribute in [CHECK_SEAMS[name]] if name in CHECK_SEAMS else []:
    setattr(module, attribute, in_am_form(getattr(module, attribute)))
for seam in SEAMS.get(name, ()):
    if isinstance(seam.owner, dict):
        seam.owner[seam.name] = seam.wrap(seam.owner[seam.name])
    else:
        setattr(seam.owner, seam.name, seam.wrap(getattr(seam.owner, seam.name)))
try:
    with tempfile.TemporaryDirectory() as folder:
        value = replay(name, Path(folder))
except Exception as error:
    print(f"{name}\traised={type(error).__name__}: {error}", flush=True)
    raise SystemExit(0)
failures = recorder.CHECKS[name](check_form(name)(value))
expected, replayed = recording.dump(expected_form(name)), recording.dump(value)
diff = list(difflib.unified_diff(expected.splitlines(), replayed.splitlines(), "expected", "replay", lineterm=""))
out.write_text("\n".join(diff), encoding="utf-8")
print(f"{name}\tcheck_failures={len(failures)}\tdiff_lines={len(diff)}\t{failures[:3]}", flush=True)
```

- [ ] **Step 5: Run each of the ten scenarios three times**

From the worktree root (`bwrap` must be on `PATH`: `command -v bwrap`; the two `signals_bwrap_*` scenarios raise
`RecordingError` without it):
```bash
for round in 1 2 3; do
  for name in story_detached_pause_resume detached_milestone detached_milestone_pause_resume \
      live_pause_resume live_cancel_relaunch live_reset_relaunch \
      signals_unisolated_detached signals_bwrap_foreground signals_bwrap_detached timeout_killed_and_resumed; do
    PYTHONPATH=. timeout 1800 uv run python /tmp/replay-4b324ec4/probe.py "$name" "/tmp/replay-4b324ec4/out/$name.$round.diff"
  done
done 2>&1 | tee /tmp/replay-4b324ec4/rounds.txt
```
Expected, by the spec's measurement (section 2): `check_failures=0` for all ten in every round; `diff_lines=0` in all
three rounds for the eight names of spec 5.3; `detached_milestone` and `detached_milestone_pause_resume` with non-zero
counts that differ between rounds (the spec author saw 44/59/44 and 59/44/56), each diff only `git log` order and the
`<sha:N>` ranks that follow. Keep `rounds.txt`: its counts go in the Findings and the report.

If a scenario raises, or a check fails: stop and classify by spec 6.3 using superpowers:systematic-debugging. An
`unlit` defect gets a failing test first in the tier its owning module's folder gives it (`uv run xarch where <path>`),
the fix there, a deviation section only if the fix departs from `am`, and a note in the scenario's map row; then re-run
this step for that scenario. Never run `pkill` by hand; a stuck probe is ended by its `timeout`.

- [ ] **Step 6: Classify each of the ten and extend `REPLAYED` and `CHECKED_ONLY`**

Rules, in order, per scenario over its three rounds:

1. `check_failures=0` and `diff_lines=0` in all three → `REPLAYED`.
2. `check_failures=0` and the counts differ between rounds → `CHECKED_ONLY`, not reproducible; it joins Findings entry 4.
3. The same non-zero count in every round: `diff /tmp/replay-4b324ec4/out/<name>.1.diff /tmp/replay-4b324ec4/out/<name>.2.diff`.
   Different content → rule 2. Identical → a real difference: classify by spec 6.3 (an `unlit` defect → failing test
   and fix; a decided difference an expectation can express → an `Expectation` in `replay_expected.py` naming its
   deviation section, its cases written first in `test_each_expectation_rewrites_only_its_form`; otherwise a Findings
   entry).
4. Anything else → spec 6.3.

If a rule-2 name has fewer than three rounds that disagree, run two more rounds of it before deciding. Never widen a
mask; never rewrite the replay's form.

Then, in `tests/scenario/replay_subject.py`, by the measurement's classification (adjust to the rules' result: a name
the rules send elsewhere moves, keeping map order):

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
    "story_detached_pause_resume",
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
    "board_two_independent",
    "board_escalated_blocks_dependent",
    "board_one_slot",
    "board_claim_refused",
    "board_two_blockers_refused",
    "board_relaunch_stacks",
    "integrate_clean",
    "integrate_conflict_resolved",
    "integrate_red_suite",
    "detached_board_pause_resume",
    "live_pause_resume",
    "live_cancel_relaunch",
    "live_reset_relaunch",
    "signals_unisolated_detached",
    "signals_bwrap_foreground",
    "signals_bwrap_detached",
    "timeout_killed_and_resumed",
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

```python
CHECKED_ONLY: tuple[str, ...] = (
    "contract_backup",
    "contract_resume",
    "milestone_review_fail_relaunch",
    "milestone_parked_continues",
    "parallel_one_lane",
    "parallel_relaunch_after_escalation",
    "board_blocked_pair",
    "board_stacks_on_blocker",
    "board_three_chain",
    "detached_board",
    "detached_milestone",
    "detached_milestone_pause_resume",
)
```

Both docstrings stay as they are. The order of `REPLAYED` is the order of the non-`left` rows of the replay map, which
is the order of `recorder.SCENARIOS`.

- [ ] **Step 7: Confirm each new `REPLAYED` name's links**

Create `/tmp/replay-4b324ec4/links.py`:

```python
import sys

from tests.scenario import recording
from tests.scenario.masking import as_unlit
from tests.scenario.replay_expected import EXPECTATIONS, expected_form


def without(name, dropped):
    renamed = as_unlit(recording.load(recording.RECORDINGS_DIR / f"{name}.json"))
    value = {key: item for key, item in renamed.items() if key != "am"}
    for expectation in EXPECTATIONS:
        if expectation is not dropped:
            value = expectation.rewrite(value)
    return value


for name in sys.argv[1:]:
    full = expected_form(name)
    print(name, [f"{e.name}#{e.deviation}" for e in EXPECTATIONS if without(name, e) != full])
```

Run:
```bash
PYTHONPATH=. uv run python /tmp/replay-4b324ec4/links.py story_detached_pause_resume live_pause_resume live_cancel_relaunch \
  live_reset_relaunch signals_unisolated_detached signals_bwrap_foreground signals_bwrap_detached timeout_killed_and_resumed
```
Expected (spec section 2): every name → `run-tree#the-run-tree-lies-in-unlits-data-folder` and
`iso-datetime#every-datetime-prints-as-iso-8601-with-a-t`. If an expectation was added in Step 6, re-run and use its
output for the rows.

- [ ] **Step 8: Update the replay map**

In `docs/project/engine-test-map/replay.md`:

(a) The Findings' first line becomes:

```markdown
None of the replays of cards `77cfa7d5`, `39a191fc`, `7cdbb736`, `3c8f5d48`, `5ca8f66f` and `4b324ec4` shows a
difference that a mask hid.
```

(b) Entry 4 becomes (the two new names' counts are the three `diff_lines` values of each in `rounds.txt`; the numbers
below are the spec author's and must be replaced by yours before the commit):

```markdown
4. `parallel_one_lane`'s, `board_blocked_pair`'s, `board_stacks_on_blocker`'s, `board_three_chain`'s,
   `detached_board`'s, `detached_milestone`'s and `detached_milestone_pause_resume`'s forms are not reproducible: the
   order of the integrate branch's `git log`, and so the `<sha:N>` ranks the mask hands out by first appearance, follows
   which second each concurrent lane's commits land in, so three replays of the same `unlit` commit differed from the
   expected form by 156, 162 and 162 diff lines (`parallel_one_lane`), 32, 52 and 32 (`board_blocked_pair`), 32, 34 and
   34 (`board_stacks_on_blocker`), 129, 152 and 52 (`board_three_chain`), 56, 52 and 52 (`detached_board`), 44, 59 and
   44 (`detached_milestone`) and 59, 44 and 56 (`detached_milestone_pause_resume`). Their own checks still run against
   `unlit`. Milestone 5, the maintainer's call.
```

(c) Replace row l. 64 with:

```markdown
| `story_detached_pause_resume` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[story_detached_pause_resume]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); replay seam: its check is given `am`'s names |
```

(d) Replace row l. 93 with:

```markdown
| `detached_milestone` | left | | card 03.5.9.6, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not reproducible (Findings 4); replay seam: `detached_run.run_dir` reads `unlit`'s run folder; `test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone]` runs its own checks against `unlit` |
```

(e) Replace row l. 95 with:

```markdown
| `detached_milestone_pause_resume` | left | | card 03.5.9.6, the order of the integrate branch's `git log`, and so its `<sha:N>` ranks, follows which second each concurrent lane's commits land in, so the form is not reproducible (Findings 4); replay seam: `detached_pause_resume.runs_folder` reads `unlit`'s runs folder, and its check is given `am`'s names; `test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone_pause_resume]` runs its own checks against `unlit` |
```

(f) Replace rows l. 97-103 with:

```markdown
| `live_pause_resume` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[live_pause_resume]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); replay seam: its check is given `am`'s names |
| `live_cancel_relaunch` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[live_cancel_relaunch]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `live_reset_relaunch` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[live_reset_relaunch]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t); replay seam: its check is given `am`'s names |
| `signals_unisolated_detached` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[signals_unisolated_detached]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `signals_bwrap_foreground` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[signals_bwrap_foreground]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `signals_bwrap_detached` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[signals_bwrap_detached]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
| `timeout_killed_and_resumed` | deviation | `tests/scenario/test_replay_runs.py::test_the_replay_matches_its_recording[timeout_killed_and_resumed]` | [run tree](../engine-deviations.md#the-run-tree-lies-in-unlits-data-folder), [ISO datetimes](../engine-deviations.md#every-datetime-prints-as-iso-8601-with-a-t) |
```

Rules for adjusting a row to Steps 6-7: a `REPLAYED` name's links are exactly Step 7's output (`deviation`), or none
(`replayed`, empty note); a name Step 6 sent to `CHECKED_ONLY` gets a `left` row shaped like (d), with its reason and
seam, and joins entry 4 with its counts; a fixed `unlit` defect adds `; `unlit` fix: <what>` to the row.

Then check nothing still names this card as a later replay:
```bash
grep -c "card 03.5.9.6, live, detached and signals" docs/project/engine-test-map/replay.md
```
Expected: `0`.

- [ ] **Step 9: Run the fast support tests and the architecture meta-tests**

Run:
```bash
uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
uv run pytest tests/architecture -q
```
Expected: all pass, `test_each_check_seam_names_a_check_of_its_scenario`,
`test_the_replay_map_has_one_row_per_scenario`, `test_a_checked_only_scenario_is_never_also_replayed` and
`test_as_am_undoes_as_unlit[<name>]` for the eight new `REPLAYED` names included; `test_findings_name_their_closing.py`
and `test_map_rows_name_real_tests.py` pass. A failing `test_as_am_undoes_as_unlit[<name>]` is a Finding (spec 6.3),
never a changed rename.

- [ ] **Step 10: Run the family**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k 'live_ or detached_ or story_detached or signals_ or timeout_' -q -rA 2>&1 | tee /tmp/replay-4b324ec4/family.txt
```
Expected: all pass; the ids include `test_the_replay_matches_its_recording[<name>]` and `test_as_am_undoes_as_unlit[<name>]`
for each of the eight, `test_a_scenario_whose_form_is_left_still_passes_its_checks[detached_milestone]` and
`[detached_milestone_pause_resume]`, the two `detached_board*` replays the expression also matches, the frozen recording
tests whose ids match, and the support tests whose ids match (the three seam tests of Task 2 among them).

- [ ] **Step 11: Gates and the diff's shape**

Run:
```bash
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat 0290dcd -- tests/scenario
```
Expected: all green; the diff lists only `tests/scenario/replay_seams.py`, `tests/scenario/replay_subject.py`,
`tests/scenario/test_replay_runs.py` (and `replay_expected.py` only if Step 6 added an expectation).

- [ ] **Step 12: Commit**

```bash
git add tests/scenario/replay_subject.py tests/scenario/test_replay_runs.py docs/project/engine-test-map/replay.md
git commit -m "test(scenario): replay the live, detached and signal scenarios against unlit; the detached milestone forms are left and their checks run"
```
(Add `tests/scenario/replay_expected.py`, `docs/project/engine-deviations.md` and any `unlit` fix with its test if
Steps 5-6 changed them; a separate `fix(...)` commit for an `unlit` fix, made before this one, is better.)

---

### Task 4: Verify the whole card

**Files:** none changed unless a check fails.

- [ ] **Step 1: Three rounds through the tests against the final commit**

Run:
```bash
for round in 1 2 3; do
  timeout 3600 uv run pytest tests/scenario/test_replay_runs.py -q -rA \
    -k "story_detached_pause_resume or detached_milestone or live_pause_resume or live_cancel_relaunch or live_reset_relaunch or signals_ or timeout_killed_and_resumed" \
    2>&1 | tail -40
done | tee /tmp/replay-4b324ec4/final.txt
```
Expected: every round all passed, the eight `test_the_replay_matches_its_recording[...]` and the two
`test_a_scenario_whose_form_is_left_still_passes_its_checks[...]` among them. A `REPLAYED` name that fails a round on a
diff moves to `CHECKED_ONLY` per spec 5.3 / R5 §5.4, joins Findings entry 4 with its counts (re-run Task 3 Step 5's
probe for it three times for the counts), and Task 3 Steps 6, 8, 9, 11 and 12 are repeated for it.

- [ ] **Step 2: The family, the support tests in file order, and the gates**

Run:
```bash
timeout 3600 uv run pytest tests/scenario -k 'live_ or detached_ or story_detached or signals_ or timeout_' -q
timeout 3600 uv run pytest tests/scenario/test_replay_runs.py -q -k "detached_milestone_pause_resume or live_pause_resume or test_each_check_seam_names_a_check_of_its_scenario"
uv run pytest tests/scenario/test_replay_runs.py tests/scenario/test_replay_contract_feed.py -q -k "not test_the_replay_matches_its_recording and not test_a_scenario_whose_form"
uv run pytest tests/scenario/test_docs.py::test_the_ci_runs_the_scenarios_without_am -q
uv run pytest -q
uv run ruff check
uv run xarch check --strict
git diff --stat 0290dcd -- tests/scenario
git diff 0290dcd -- .github/workflows/ci.yml
```
Expected: all green. The second line runs the check-seam test after two replays that wrap checks in the same session,
so it proves `monkeypatch` restored each wrapped check (Review Focus 4). The `tests/scenario` diff lists only
`replay_*.py` / `test_replay_*.py`; the `ci.yml` diff only the three steps of Task 1.

- [ ] **Step 3: Report**

Report: the counts and test ids of the family run; the `diff_lines` of all rounds per scenario from `rounds.txt`; the
three rounds of `final.txt`; each scenario's final class (`REPLAYED` with its links, `CHECKED_ONLY` with its reason);
anything classified by spec 6.3; the outcome of `bwrap --unshare-pid --dev-bind / / true` locally. No commit in this
task unless a step above changed a file, in which case commit it with a message naming what changed.

---

## Self-review against the spec

- §1 goal, the ten: Task 3 Steps 5-8 (eight `REPLAYED`, two `CHECKED_ONLY`, the rows); the observable result: Task 3
  Step 10 and Task 4 Step 2 (the `-k` expression), Task 3 Step 8's `grep -c` (no row still names the card as later).
- §2 measurement: re-run in Task 3 Step 5 and Task 4 Step 1.
- §3 constraints: Global Constraints; the diff-shape checks of Task 3 Step 11 and Task 4 Step 2.
- §4 files: `replay_seams.py` (Task 2), `replay_subject.py` (Task 3 Steps 3, 6), `test_replay_runs.py` (Tasks 1-3),
  `ci.yml` (Task 1), `replay.md` (Task 3 Step 8).
- §5.1: Task 2 (`unlit_run_dir`, `UNLIT_RUN_DIR`, `UNLIT_PAUSE_RUNS`, the two `SEAMS` entries, the docstring).
- §5.2: Task 3 Step 3 (four entries; the `CHECK_SEAMS` docstring now says "each scenario the replay runs", since
  `detached_milestone_pause_resume` is checked only).
- §5.3: Task 3 Step 6 (order checked against `recorder.SCENARIOS`: `story_detached_pause_resume` after
  `story_two_in_sequence`; the seven after `detached_board_pause_resume`, before `contract_am`), Task 4 Step 1.
- §5.4: Task 1 (the three steps verbatim, plus a test pinning their order before the scenarios).
- §6.1: Task 2 Step 1 (the two seam tests), Task 3 Step 1 (the check-seam test); each fails before (ImportError, set
  inequality). Added for the Review Focus: `test_the_detached_milestone_seams_change_only_their_own_modules` (Task 2)
  and `test_the_scenario_job_proves_bwrap_before_it_runs_the_scenarios` (Task 1); both fail before their task.
- §6.2: Task 3 Step 10. §6.3: Task 3 Steps 5-6. §7: Task 3 Steps 5, 9-11, Task 4. §8: Task 3 Step 8.
- §9 out of scope: no `multi_*`/`store_*`/board row, mask, recording, check, scenario module, stand-in or `unlit/` file
  is touched by any step except per 6.3.
<!-- task-pipeline: validated -->
