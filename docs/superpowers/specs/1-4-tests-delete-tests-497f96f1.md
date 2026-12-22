# 1.4 tests: delete tests/scenario, its CI job and its settings; the stand-in moves to tests/acceptance — design spec

Card `497f96f1`, story `76e7e625` ("1 The recordings and the stand-in move, the map follows, then the tier is
deleted"), milestone `058d0213` ("M11 The scenario tier goes"). Blocked by card `4daf52a6` (1.3, the other test-map
rows that name scenario tests become left; last commit `391df1be`).

## Parent constraints

M11 has no separate design document. The milestone card's description is the parent spec, as in
`docs/superpowers/specs/1-1-tests-the-92574380.md:6-8` and `docs/superpowers/specs/1-3-docs-the-other-test-4daf52a6.md:9-12`.
It is cited by paragraph: P1 "Goal", P2 "Why this is more than a deletion", P3 "Order", P4 "Decisions", P5 "Run
order". Repository rules are cited by line of `CLAUDE.md`.

- `tests/scenario/` is deleted, as the owner decided on 12-09. What real tests still need stays: the recordings (moved
  by 1.1 to `tests/recordings/`) and the stand-in agent (moved by this card) (milestone P1, P2).
- 1.4 comes after 1.1 to 1.3; each card leaves all three gates green (milestone P3; story description;
  `CLAUDE.md:9-20`, "Every card leaves all three green").
- The recordings were moved, not edited (milestone P4; card 1.1). This card edits no recording. `CLAUDE.md:34`
  ("`tests/scenario/` is frozen") is satisfied: nothing in the folder is edited; the folder is removed whole by the
  owner's decision. The sentence itself is a doc and belongs to card 1.5.
- No `#` comments in `tests/` (`CLAUDE.md:31-32`). Docstrings state the contract only (`CLAUDE.md:33`).
- Never loosen the profile, a guard, a gate or an existing test (`CLAUDE.md:38`). See "Guard and profile, not
  loosened" below for why the removals here are not loosening.
- Temporary files only through `tmp_path` or `tempfile` (`CLAUDE.md:39-41`).
- A card changes at most about 300 lines (`CLAUDE.md:24-27`). Edited lines here: about 40. The folder delete
  (95 tracked files) and the two renames edit no line of their content beyond what is listed below.
- STEP LIMIT RULE (card): no step runs the whole suite or a whole test folder beyond those the card names
  (`tests/acceptance`, `tests/architecture`). The run's own verify step runs the full gate.

## What must be true after this card

1. **`tests/scenario/` does not exist.** `git ls-files tests/scenario` prints nothing, and the directory is absent from
   the tree. Before the card it holds 95 tracked files (the card's "92 .py files, TEST_MAP.md, NOT_RECORDED.md,
   README.md" is stale; the deliverable is "every tracked file"). It includes `__init__.py`, `conftest.py`,
   `CLAUDE.md` and `pyproject.toml` of the folder. Nothing outside the folder imports `tests.scenario` other than the
   paths fixed in item 3.

2. **The stand-in lives in `tests/acceptance/`.**
   - `tests/acceptance/fake_claude.py` is a rename of `tests/scenario/fake_claude.py` with no line changed (git shows a
     100% rename). It still imports only the standard library.
   - `tests/acceptance/test_fake_claude.py` is a rename of `tests/scenario/test_fake_claude.py`. Its changes are only:
     - line 19 `from tests.scenario import fake_claude` becomes `from tests.acceptance import fake_claude`;
     - the two deadline loops the wall-clock guard reports become a wait the guard accepts (item 6).
   - It needs no fixture from `tests/scenario/conftest.py`: it uses only `tmp_path`, `monkeypatch` and its own
     helpers, and sets `user.*` git config inside the repositories it builds. Nothing is copied from that conftest.
   - Every test of the moved file collects and passes from its new place, with the same test ids and the same
     assertions as before.

3. **Every reader of the stand-in points at its new place.** These four constants resolve to
   `tests/acceptance/fake_claude.py`, an existing file:
   - `tests/acceptance/test_card_recovery.py:17` `STAND_IN`
   - `tests/acceptance/test_workflow_profile.py:22` `STAND_IN`
   - `tests/acceptance/test_agent_temp.py:13` `STAND_IN`
   - `tests/acceptance/checker_stand_ins.py:25` `FAKE_CLAUDE`

   The form is `Path(__file__).parent / "fake_claude.py"` (or `HERE / "fake_claude.py"` in `checker_stand_ins.py`).
   `tests/acceptance/fake_fixer.py` and `tests/acceptance/fake_flow_agent.py` are not touched: their docstrings do not
   name the old folder, and they read a copy of the stand-in beside themselves.

4. **CI has no scenario job.** `.github/workflows/ci.yml` ends with the `check` job: the blank line 40 and the
   `scenario:` job, lines 41-55, are removed. No other line of the file names it, and no job `needs:` it. The file
   still parses as YAML and still ends with a newline.

5. **pytest has no scenario entry.** `pyproject.toml:32` reads `norecursedirs = ["soak"]`. `soak` stays.

6. **The wall-clock guard has no exemption and passes.** In `tests/architecture/test_no_wall_clock.py`:
   - the constant `FROZEN` (line 10) and its filter in `_scanned` (line 201) are gone; `_scanned` returns every `*.py`
     file under `tests/`;
   - the module docstring (line 1) reads: no test asserts on the wall clock, and none waits on it outside
     `wait_until`; the `_scanned` docstring (line 199) reads: every `*.py` file under `tests/`, keyed by its path from
     the repository root;
   - no parametrized case of the guard changes; `HELPER_FILE` and `HELPER` stay as they are.

   The guard now scans the moved files. Measured before the card, it reports exactly two offences in them:
   `test_fake_claude.py:874` (the `release_once_held` loop of `test_a_hold_waits_until_its_release_appears`) and
   `test_fake_claude.py:1847` (the `_wait_for` helper, used by `test_a_targeted_hold_waits_only_for_its_pair` and
   `test_two_targeted_holds_in_two_phases`). `fake_claude.py` itself reports none.

   The obvious fix, `wait_until` from `tests/modules/runstore/wait.py`, is not available: `xarch check --strict`
   refuses that import from `tests/acceptance/` ("move what tests.modules.runstore.wait holds into
   tests/acceptance/, or drop the import"; checked on this branch). Copying `wait_until` into `tests/acceptance/`
   would add a second deadline helper the guard does not exempt, so that is not allowed either.

   The required behavior is therefore:
   - the moved file has one helper, `_appears(path) -> bool`, that returns `True` as soon as `path` exists and `False`
     if it does not exist after `HANG_GUARD` seconds, a module constant of `30.0`, the timeout both loops used;
   - it reads no clock: a watcher thread checks `path.exists()` and sleeps between checks with
     `stop.wait(...)` on a `threading.Event`; the caller blocks on a second `threading.Event` with
     `seen.wait(HANG_GUARD)`; the watcher is stopped and joined before `_appears` returns, so no thread outlives the
     call. This is the hang-guard form the tier already uses (`tests/acceptance/test_workflow_board.py:506-518`,
     `held.wait(HANG_GUARD)`): the timeout only ends a hang, nothing measures or asserts a duration;
   - `_wait_for` is replaced by `_appears` at both call sites (lines 1886 and 1920); `release_once_held` calls
     `_appears(marker)` in place of its loop, and keeps setting `saw_marker` and writing the release as before;
   - every assertion of the three tests stays, unchanged. The `time.sleep(0.3)` at line 1888 stays (it is not a
     reported offence).

7. **The xarch profile has no scenario tier.** In `architecture/unlit/unlit.yaml`:
   - the `scenario:` tier block (lines 320-340, from `scenario:` through its `data:` line, plus the blank line that
     separates it from `soak:`) is removed;
   - line 289, git tier litmus: the sentence "If an agent runs as well, it is a scenario test." is removed; the
     preceding sentence keeps its full stop;
   - line 346, soak tier litmus: "it is a git, scenario or acceptance test" becomes "it is a git or acceptance test";
   - the `scenario-coverage` guard (line 388) is not touched: it is about `Result` variants, not this folder.
   - `architecture/unlit/testing.md:67` uses "scenario" in its plain sense and is not touched.
   - `uv run xarch profile check` and `uv run xarch check --strict` pass.

8. **A test fixture stops naming the folder.** `tests/modules/workflow/application/logic/test_prompt.py:74`
   `PROTECTED = ["unlit.toml", "tests/scenario/"]` becomes `PROTECTED = ["unlit.toml", "tests/recordings/"]`. The
   constant is data the tests pass in and compare out (lines 395, 515, 517); no assertion spells the old string, so
   every test keeps its meaning and its strength. The grep in item 9 is then clean.

9. **Nothing outside docs names the folder.**
   `grep -rn 'tests/scenario' tests unlit .github pyproject.toml architecture` prints nothing, and
   `grep -rn '"scenario"' tests unlit pyproject.toml` prints only parametrize argument names in
   `tests/modules/runs/adapters/test_grafo_graph_runner.py` and `tests/modules/runstore/adapters/test_recording_loads.py`
   (the word, not the folder). Docs that still name it (`CLAUDE.md:17-18,34,53`, `AGENTS.md`, `docs/`,
   `.claude/skills/audit/`, `.claude/workflows/audit.js`) are card 1.5.

10. **All three gates stay green.** The step checks run only the targeted parts (card STEP LIMIT RULE):
    `uv run pytest -q tests/acceptance tests/architecture tests/modules/workflow/application/logic/test_prompt.py`,
    `uv run ruff check`, `uv run xarch check --strict`. The full `uv run pytest -q -n 4` is the run's verify step.

## Error paths

- **The guard still reports an offence in a moved file** after item 6: the fix is in the moved file only. Do not add
  an exemption, change `HELPER_FILE`, or edit a guard case. If the offence cannot be removed without weakening an
  assertion of the moved test, stop and report.
- **xarch reports a moved file** (dead code, a file no test reaches, a duplicate, an import rule): follow the finding's
  `fix:` line inside the moved file or the four readers. Do not edit the profile beyond item 7. If the fix needs more
  than that, stop and report.
- **A moved test needs a fixture from the deleted `tests/scenario/conftest.py`** (not expected: none is named): copy
  only that fixture into `tests/acceptance/test_fake_claude.py` and say so in the commit message; if it needs more
  than one fixture, stop and report (card).
- **Something outside `tests/scenario/` turns out to import from it** (beyond items 2-3): stop and report; do not
  move a second file.
- **A reader constant points at a missing file**: the acceptance tests that start the stand-in fail at once on the
  missing executable; item 3's targeted run catches it.

## Guard and profile, not loosened

- The wall-clock guard scanned every test but `tests/scenario/`. After this card it scans every test, the moved
  stand-in included: strictly more files, no exemption. The two loops are not hidden from it; they are replaced by
  a wait that reads no clock and asserts no duration, the same form as an existing acceptance test.
- The profile loses a tier whose folder no longer exists, by the owner's decision (milestone P1). No rule of any
  remaining tier is relaxed; the two litmus edits only drop the name of the deleted tier.
- No test is deleted except the 93 files left in the deleted tier after the two moves (milestone P1, the owner decision of
  12-09); every test of the moved stand-in file is kept.

## Tests that prove it

| Test | Tier | Why this tier |
| --- | --- | --- |
| `tests/acceptance/test_fake_claude.py` (all, moved) | acceptance | It drives the stand-in executable that acceptance tests start; it lives beside it and keeps every test id and assertion. Its passing from the new place proves items 2 and 6. |
| `tests/acceptance/test_card_recovery.py`, `test_workflow_profile.py`, `test_agent_temp.py`, and the tests that import `checker_stand_ins.py` (`grep -l checker_stand_ins tests/acceptance`) | acceptance | They start the stand-in by path through `bootstrap/`; they fail if a reader constant points at a missing file. Proves item 3. |
| `tests/architecture/test_no_wall_clock.py` | architecture | The guard over every test file; with `FROZEN` gone it scans the moved files. Proves item 6. |
| `tests/architecture/test_map_rows_name_real_tests.py`, `test_findings_name_their_closing.py` | architecture | The audit meta-tests (`CLAUDE.md:50-55`); they must stay green with the scenario tests gone (1.2 and 1.3 made every row that named one `left`). |
| `tests/modules/workflow/application/logic/test_prompt.py` | unit | The one test whose data named the folder; proves item 8 keeps it green. |
| `uv run xarch check --strict`, `uv run xarch profile check` | gate | Prove item 7 and that the moved files meet the acceptance tier's rules. |
| `uv run ruff check` | gate | The edited files lint clean. |

No new test is added: the deliverable is a removal and a move, and the guard and the moved tests already pin every
item. Items 1, 4, 5 and 9 are checked by the commands in them (`git ls-files`, `grep`, YAML parse of `ci.yml` with
`uv run python -c "import yaml, sys; yaml.safe_load(open('.github/workflows/ci.yml'))"` if PyYAML is present, else by
reading the file's end).

## Order for the planner

1. `git mv` the two stand-in files; change the import (item 2) and the four readers (item 3); replace the two waits
   with `_appears` (item 6, the moved-file part). Run `uv run pytest -q tests/acceptance` and
   `uv run pytest -q tests/architecture/test_no_wall_clock.py` (the guard still exempts `tests/scenario/` but now sees
   the moved files).
2. `git rm -r tests/scenario`; edit `ci.yml`, `pyproject.toml`, the guard (item 6, guard part), the profile (item 7)
   and `test_prompt.py` (item 8). Run `uv run pytest -q tests/architecture
   tests/modules/workflow/application/logic/test_prompt.py`, `uv run ruff check`, `uv run xarch profile check`,
   `uv run xarch check --strict`, and the greps of item 9.

Each task is green on its own: after task 1 the old folder still exists but no longer holds the stand-in, and nothing
imports it.

## Out of scope

- Every doc that names the folder or the CI job: `CLAUDE.md` (lines 17-18, 34, 53), `AGENTS.md`, `docs/`
  (`engine-test-map/`, `engine-deviations.md`, the roadmap), `.claude/skills/audit/`, `.claude/workflows/audit.js`.
  Card 1.5.
- The recordings in `tests/recordings/` and their readers (card 1.1, done).
- The test-map rows (cards 1.2 and 1.3, done).
- `tests/soak/`, its `norecursedirs` entry, and the `scenario-coverage` guard.
- Any change to `fake_claude.py`'s behavior, or to `fake_fixer.py` / `fake_flow_agent.py`.
- The pinned `am` checkout (read only).
