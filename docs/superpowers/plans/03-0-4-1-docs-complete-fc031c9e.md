# 03.0.4.1 docs: complete the test map and the recording guide — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Finish `tests/scenario/TEST_MAP.md` (findings first, every test of the pin's `tests/e2e/`, `tests/harness/test_launcher.py` and `tests/steps/` exactly once, a closing section for recordings with no `am` test), check it with one pure function that a test without `am` runs, finish `tests/scenario/README.md`, and run `uv run pytest tests/scenario -q` as its own CI job.

**Architecture:** The pin's test names become literals in a new support module, `tests/scenario/pin_inventory.py`, which also takes the shared names now in `test_recordings.py` and `test_seam_recordings.py`. A second support module, `tests/scenario/map_checks.py`, holds `map_failures(text, recorded, entries, defined, scenarios) -> list[str]`, which reads no file. `tests/scenario/test_test_map.py` feeds it the real inputs (must give `[]`) and one mutation per check (must give the check's phrase, naming what changed). The 560 new map rows are generated once by a script outside the repository that reads the pin; the script is not committed and nothing committed reads the pin.

**Tech Stack:** Python 3.13, pytest, ruff (line length 140), xarch; `git`, `brd` v0.1.0 and `uv` on `PATH`; the pin checkout at `/home/mtts/Code/agent-manager-pin` (read only while writing the map).

**Spec:** `docs/superpowers/specs/03-0-4-1-docs-complete-fc031c9e.md` (prepended in full below, under "The spec").

**How this plan was made:** every script and file below was run before it was written here, in a git copy of this worktree at `decce83`, each task applied in order: after Task 1 `uv run pytest tests/scenario -q` gave `2210 passed`; after Task 2 the map checks gave `[]` on the real inputs and each of the 18 mutations gave its phrase; the README and CI tests passed; `ruff check` and `xarch check --strict` were clean. The one-off scripts go in `/tmp/unlit-map-gen/`, outside the repository. If a script's `assert` or `index` fails, stop and report it: it means the file it edits is not in the state this plan expects.

## The spec (prepended verbatim)

The whole spec follows, unchanged, between the two rules. Where this plan departs from it, the departure is listed in
"Where the plan departs from the spec" right after it, with the reason.

---

# 03.0.4.1 docs: complete the test map and the recording guide

Card `fc031c9e`, subtask of S4 of milestone 0 ("Pin `am`"). Parent design:
`docs/superpowers/specs/2026-11-30-phase-03-engine-design.md` (below, "design"), sections 7 (l. 164-204) and 8
(l. 206-240).

This card adds no scenario, no seam case and no engine code. It finishes three documents and the checks that keep
them true: `tests/scenario/TEST_MAP.md` lists every test of the pinned `am`'s `tests/e2e/`, `tests/harness/test_launcher.py`
and `tests/steps/` exactly once; a test that needs no `am` fails when the map and the committed recordings disagree;
`tests/scenario/README.md` says how to record, how to record twice, what is masked, and how a recording may change;
CI runs `uv run pytest tests/scenario -q` as its own job.

"The pin" is the clean checkout of `am` at commit `74cc2a0`, `/home/mtts/Code/agent-manager-pin`. It is read for
reference while writing the map; it is never edited and nothing this card adds reads it at test time.

## 1. Inherited constraints

| Constraint | Source |
|---|---|
| The test map lists every `am` test of the code brought over against the `unlit` test or row that proves the same thing, or as left behind with the reason | design l. 186-190 |
| A behaviour nothing proves is a finding, not a footnote | design l. 191 |
| The maintainer reads the map; it is a document of the milestone's pull request | design l. 189-190, l. 276 |
| The fake-harness scenarios run as a separate CI job and must pass for a milestone to land | design l. 201-204 |
| `export`, `migrate` and the paid harness are left | design l. 209-210 |
| Recording the same scenario twice must give identical recordings; masking is tested | design l. 221-224 |
| A scenario is recorded only if it passes against `am`; otherwise listed with the reason | design l. 228-229 |
| Recordings are committed; after milestone 0 they change only by a pull request that says why, landed by the maintainer | design l. 230-231 |
| The recorder drives `am` as a command, in temporary data folders, never against real `am` or board data | design l. 232-233; card |
| Milestone 1 carries `steps/reducers` (the gates) | design l. 171 |
| Milestones 3 and 4 replay the launcher and steps seam recordings | design l. 173-174, l. 193-199 |
| Nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` only as `uv run --project $UNLIT_PIN_AM am ...` | card |
| `uv run pytest tests/scenario -q` passes without `am`, without `UNLIT_PIN_AM`, with no skip | card |
| `uv run xarch where <path>` before creating a file; no `#` comments; contract-only docstrings | card; `AGENTS.md` |
| Never loosen the profile, a guard or a gate; if a rule blocks, stop and say so | card; `AGENTS.md` |

## 2. Scope

In scope:

1. `tests/scenario/TEST_MAP.md`: a findings block at the top, a counting note, four kinds of new section (the
   stand-in's tests, the paid harness, the launcher seam, the steps seam) and a section for recordings with no `am`
   test.
2. The checks of the map, moved into a new `tests/scenario/test_test_map.py`, made strict ("exactly once"), extended to
   the new sections and to the seam recordings, each check proved able to fail.
3. `tests/scenario/README.md`: sections on recording twice, on changing a recording, on the CI job and the tools it
   needs, an updated test-map section.
4. `.github/workflows/ci.yml`: a second job, `scenario`.

Out of scope:

- Any new scenario, seam case or recording, and any change to an existing recording's content. The recording command
  is run only to confirm it still refuses cleanly without `UNLIT_PIN_AM` (section 7); nothing is re-recorded.
- The 540 tests of the pin's `tests/test_cli.py` outside the command-contract subset: mapped by the engine milestones
  that carry their code (already stated, `TEST_MAP.md` l. 10-12).
- The pin's `tests/` other than `tests/e2e/`, `tests/harness/test_launcher.py`, `tests/steps/`, `tests/test_cli.py`,
  `tests/test_cli_read_only.py` and `tests/test_cli_backup.py` (later milestones' maps).
- Replaying recordings against `unlit` (milestones 2-5).
- Proving the inventory against the pin at test time: the expected test names are literals (the pin is absent there).
- Sibling cards of S4 and the cards of S1-S3: their scenarios, seams and `NOT_RECORDED.md` entries are taken as
  committed; this card only maps them.

## 3. The inventory being mapped

Counted from the pin at `74cc2a0` (top-level `def test_` / `async def test_` in each file, not text inside strings):

| Pin file(s) | Functions | Already in the map |
|---|---|---|
| 18 unpaid `tests/e2e/test_*.py` other than `test_fake_claude.py` | 86 | yes, all (`AM_TESTS`) |
| `tests/e2e/test_fake_claude.py` | 99 | no |
| `tests/e2e/test_real_harness.py` (2), `_integrate.py` (1), `_milestone.py` (1), `_parallel.py` (1) | 5 | header sentence only |
| `tests/harness/test_launcher.py` | 61 | no |
| `tests/steps/test_docs_commit.py` 37, `test_integrate.py` 39, `test_plan_check.py` 41, `test_rollup.py` 35, `test_stale_base.py` 9, `test_verify.py` 87, `test_worktree.py` 44 | 292 | no |
| `tests/steps/test_reducers.py` | 100 | no |

**The 197.** The card says `tests/e2e/` has 197 tests. `grep -c 'def test_'` over the pin's `tests/e2e/*.py` gives 197,
but 7 of those lines are text inside string literals (`test_integrate.py` 3 of 6, `test_real_harness_integrate.py`
1 of 2, `test_real_harness_milestone.py` 1 of 2, `test_real_harness_parallel.py` 2 of 3). There are 190 test
functions: 86 + 99 + 5. The map says so in plain words (section 4.2) and invents no rows for the 7.

## 4. `TEST_MAP.md`: what it must contain

### 4.1 Findings, at the top

Right after the title and before the first `##` section, a `## Findings` section: one bullet per behaviour of `am` that
no recording or seam case records, each naming the pin test(s) that show it and the `NOT_RECORDED.md` entry or map row
that says why. At least these, from `NOT_RECORDED.md` and the map's `Not recorded:` proofs:

- the checkpoint walk and count, and `CheckpointMismatchError` on a changed workflow digest or verify suite;
- exactly-once adoption of an implement attempt on resume;
- `NotAcceptingError`, the finishing window of a control request;
- the in-process fault paths: lease lost mid-walk, claim race after the preflight, `EngineError` escaping the walk,
  reset race at `take_lease`, a detached child's handled error, a `watch --follow` start-read failure;
- store schema: a newer schema (`StoreSchemaError`), a null `store_id`, refusal of an unmigrated machine, a missing
  project row;
- refusal of an isolation mode the host cannot start, at the command (the launcher seam records `resolve_isolation`
  only);
- a non-UUID card id, a story cycle, `~` in `--repo-dir`;
- the seconds slept in a usage-limit wait;
- that rebuilding a run from its events equals the stored projection, and that a replayed load equals a direct one
  (the `Not recorded:` and "no command-level counterpart" proofs of the parallel and store-contention rows);
- cross-process git and board lock waiting, reentrancy and timeouts (the `steps:` entries);
- what the `## launcher:` and `## steps:` entries leave out;
- the pure gates of `tests/steps/test_reducers.py`, left to milestone 1 (stated as by design, not as a gap).

A bullet is a finding of fact: what `am` does and that nothing here records it. It does not propose a fix.

The findings section holds no table rows; the map checks ignore it except that it must exist and be the first `##`
heading (section 5, check F1).

### 4.2 Header text

The existing header (l. 1-15) is updated: it names all four kinds of sections, states the 197 / 190 count of
section 3, and drops the sentence that the paid harness is "left out" without rows (it now has rows).

### 4.3 Row grammar

Every mapped test is one table row `| `<test>[<case>]` | <proof cell> | <why> |`, `[<case>]` present only when the row
is one case of a table test. The second cell is one of:

| Cell | Means | Check |
|---|---|---|
| `` `<scenario>` `` | proved by a top-level recording | `recordings/<scenario>.json` exists |
| `` `launcher:<id>` `` or `` `steps:<id>` `` , several joined by `, ` | proved by these seam cases | each id is a case of `recordings/seams/<seam>.json`; an id ending `_*` names every case whose id starts with the text before `*` and must match at least one |
| `carried` | proved by a carried test of this repository | the third cell names `` `tests/scenario/<file>.py::<function>` `` and that file defines that function |
| `left` | left by the design, not a gap | the third cell gives the reason in words (paid harness, milestone 1, `am`'s own tier machinery) |
| `not recorded` | could not be recorded | the third cell cites its `NOT_RECORDED.md` entry, or none for a hygiene test of `am`'s own process (existing rule) |

The existing sections keep their rows; only the grammar the checks read widens to accept the new cells.

### 4.4 New sections

Each new section is `## <pin path>`, rows in the pin file's order.

1. `## tests/e2e/test_fake_claude.py`: 99 rows. 89 are `carried`, each naming its same-named function in
   `tests/scenario/test_fake_claude.py`. 8 are `carried` under a new name (the four renames and the four
   "conftest twin" replacements listed in `docs/superpowers/specs/03-0-1-1-scenario-09478393.md` l. 100-145; the
   third cell says the old and new name and why). 2 are `left`: `test_the_tier_set_here_is_the_root_conftests_tier_markers`
   and `test_each_test_here_carries_exactly_the_tier_its_helpers_touch`, reason: they test `am`'s tier machinery,
   which the profile replaces. The exact 89 / 8 / 2 split is whatever the carried file actually holds; every one of the
   99 has a row either way.
2. `## tests/e2e/test_real_harness.py`, `..._integrate.py`, `..._milestone.py`, `..._parallel.py`: 5 rows, all
   `left`, reason "the paid harness, left by the design (section 8)". `test_the_run_went_through_the_pygents_walk`
   appears here and in `test_production_wiring.py`; rows are keyed by `(file, test)`.
3. `## tests/harness/test_launcher.py`: 61 rows. A function the launcher driver records names its case ids, taken from
   the "pin tests" column of the table in `docs/superpowers/specs/03-0-3-1-scenario-seam-21630702.md` l. 220-275 and
   verified against `LAUNCHER_CASES` in `seam_recorder.py` (for example l. 176 `test_duration_is_positive_and_finite`
   → `launcher:direct_exit_zero_captures_stdout`; l. 469/487 → the `wrap_bwrap`, `wrap_unshare`, `wrap_direct`
   cases; l. 604 → `launcher:get_launcher_*`). Of the 7 `## launcher:` entries of `NOT_RECORDED.md`, 6 are
   `not recorded` rows citing their entry as `` `launcher: <test>` `` (even where the entry mentions a case that
   records a neighbouring behaviour). The seventh, `test_an_empty_argv_never_reaches_run_direct`, is recorded in half
   (seam table l. 620): its row names `launcher:bwrap_empty_argv_is_refused, launcher:unshare_empty_argv_is_refused`
   and cites its entry in the third cell. `test_the_outcome_argv_is_the_wrapped_argv` (l. 585) has no entry and names
   `launcher:bwrap_exit_zero_captures_stdout, launcher:unshare_exit_zero_captures_stdout`.
4. `## tests/steps/test_<x>.py` for each of the seven step files: one row per function (292). A recorded function
   names `steps:<group>.<name without test_>` or, for a table test, `steps:<group>.<name without test_>_*`.
   One table test does not follow that rule: `test_bad_arguments_raise_before_any_git_invocation` names
   `steps:worktree.bad_arguments_*` (its case ids drop the rest of the name). The 17 functions of the `## steps:`
   entries are `not recorded` rows citing `` `steps: <test>` ``.
   `test_set_status_never_overwrites_a_terminal_card` is split into one row per case, the `[MERGED]` row
   `not recorded` (citing its entry), the others naming their cases. The 24 `## steps, in part:` tests name their
   case and cite `` `steps, in part: <test>` `` in the third cell, saying what was left out.
5. `## tests/steps/test_reducers.py`: 100 rows, all `left`, reason "the pure gates; carried and reshaped by
   milestone 1 (design l. 171)".

### 4.5 Recordings with no `am` test

A last section, `## Recordings with no am test`, a table `| Recording | Why it is kept |`, one row per recording or
seam case no map row names. It holds at least `` `one_card_run` `` (the format-1 sample that the masking and format
tests read) and any seam case whose source in the seam spec is the design rather than a pin test. A recording that
no row names and this section does not list is a failure (check F4), so the old `one_card_run` exemption goes.

## 5. The map checks

All map checks move from `tests/scenario/test_recordings.py` into a new `tests/scenario/test_test_map.py` (scenario
tier, imports from `tests/scenario/` only; `xarch where` confirmed). A test file imports no other test file
(`docs/project/testing.md`, the `tiers` guard), so every constant the checks share goes to a new support module
`tests/scenario/pin_inventory.py` (`xarch where`: support, scenario tier): the literal inventory of pin test names
(section 3, every file; `AM_TESTS` and `CONTRACT_TESTS` as today, plus the new files, each a list in pin file order),
`UNRECORDED`, `SEAM_ENTRY_PREFIXES`, and `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED` and `STEPS_IN_PART` (moved out
of `test_seam_recordings.py`, which imports them from there; none is duplicated). `test_recordings.py` keeps only its
recording checks; nothing it checks today is dropped.

The checks are written as one pure function in a support module (planner's choice of module; `pin_inventory.py` or a
sibling). It reads no file: it takes the map's text, the set of recorded names, the `##` headings of
`NOT_RECORDED.md`, and the function names defined in each `tests/scenario/*.py` file (by path), and returns a list of
failure messages, each starting with a fixed phrase, the way `one_card_run_failures` does. F8 also uses the
registered scenario names (`recorder.SCENARIOS`). The real inputs must give `[]`; a changed input must give a failure
with the expected phrase that names the changed test or recording (one change may trip more than one check). The
recorded set is the stems of `recordings/*.json` plus `launcher:<id>` and `steps:<id>` for every case of
`recordings/seams/*.json`.

In an inventory section a row is every line starting with `|` other than the table's header and `|---` separator.
The row grammar accepts an empty third cell, so that F7 (not F10) reports an empty reason. The two-column table of
the no-test section is read separately.

| Id | Fails when | Failure starts with |
|---|---|---|
| F1 | `## Findings` is missing or is not the first `##` heading, or has no bullet | `findings:` |
| F2 | a section of the inventory is missing, or its rows' tests, deduplicated, are not exactly the inventory list in order | `missing test:` / `unknown test:` / `out of order:` (planner may merge into one phrase per kind) |
| F3 | a `(file, test, case)` appears in two rows, or a function has both a whole row and case rows | `twice:` |
| F4 | a recording or seam case is named by no row and not listed under `## Recordings with no am test` | `unmapped recording:` |
| F5 | a row or the no-test section names a recording or seam case that does not exist (including an `_*` that matches none) | `missing recording:` |
| F6 | a `carried` row's third cell names no `tests/scenario/<file>.py::<function>`, or that file has no such function | `carried:` |
| F7 | a `left` row has an empty reason | `left:` |
| F8 | the existing `not recorded` rule (every non-seam `not recorded` row in `UNRECORDED`, in map order, citing exactly its entry; the non-seam entries equal `UNRECORDED`'s values; none of them is a registered scenario name) fails | `not recorded:` |
| F9 | a seam section's `not recorded` row (its name is `<test>`, or `<test>[<case>]` for a case entry) is not a `LAUNCHER_NOT_RECORDED` / `STEPS_NOT_RECORDED` name, does not cite its `launcher: ` / `steps: ` heading, or a seam heading of `NOT_RECORDED.md` is cited by no row; an in-part test (`STEPS_IN_PART`) whose row does not cite its `steps, in part: ` heading | `seam entry:` |
| F10 | a row in an inventory section does not match the row grammar (a malformed row is never silently skipped) | `bad row:` |

`test_not_recorded_names_each_entry_once` (existing) is not a map check and stays in `test_recordings.py`.

Counts are asserted too: the inventory holds 99, 5 (2+1+1+1), 61, 37, 39, 41, 35, 9, 87, 44 and 100 names for the
new files, and the 86 of `AM_TESTS` stays 86.

## 6. README

`tests/scenario/README.md` gains or rewrites, keeping every existing section (the masks list is checked by
`test_masking.py::test_the_readme_lists_every_mask` and must stay complete):

1. **Running the tests** (l. 53): add the tools the tests need, `git`, `brd` (v0.1.0) and `uv`, and that CI runs them
   as the `scenario` job.
2. **Recording** (l. 62): add the tools recording needs besides those (`bwrap`, `unshare` for the isolation cases; the
   pin at `UNLIT_PIN_AM`), and that a missing `UNLIT_PIN_AM` fails with a clear message and a non-zero exit, never a
   skip. The seam recorder's command is given beside the scenario recorder's.
3. **Recording twice**, new section: every recording run already makes two passes and writes only if both masked
   passes are identical (existing text, l. 72-77, moved here); to check a committed recording by hand, re-run the
   command for its name and confirm `git diff --exit-code tests/scenario/recordings/` is clean; a difference means a
   mask is missing (add a named mask; never widen one), not that the recording should be replaced.
4. **Masking** (l. 162): unchanged except a one-line pointer from "Recording twice".
5. **Changing a recording**, new section, replacing the one sentence at l. 115-116: after milestone 0 lands, a
   recording under `recordings/` or `recordings/seams/` changes only in a pull request that says why, landed by the
   maintainer (design l. 230-231); the same pull request updates `TEST_MAP.md` and, when a scenario stops passing,
   `NOT_RECORDED.md`; no replay milestone edits a recording to make itself pass.
6. **The test map** (l. 421): rewritten from the per-card history into the rules of section 4 and the checks of
   section 5: what each cell form means, the findings section, the no-test section, where the inventory lives and
   that it is a literal because `am` is absent at test time. The card-by-card history may be shortened to one line.
7. A short **one_card_run** note: what it is for and that the map lists it under recordings with no `am` test.

## 7. CI

`.github/workflows/ci.yml` gains a second job, `scenario`, beside `check`:

- `runs-on: ubuntu-latest`; `actions/checkout@v7`, `astral-sh/setup-uv@v10.3.3`, `uv python install 3.13`,
  `uv sync --locked` as `check` does;
- installs `brd` from `git+https://github.com/paulomtts/brd@v0.1.0` (for example `uv tool install`, on the runner
  only; never run on this machine) so `brd` is on `PATH`;
- runs `uv run pytest tests/scenario -q`;
- sets no `UNLIT_PIN_AM`, installs no `am`, and has no `#` comments.

The job is independent of `check` (no `needs:`), so either can fail alone.

A test in the scenario tier reads `.github/workflows/ci.yml` as text and asserts it has a job running exactly
`uv run pytest tests/scenario -q`, a step installing `brd` at `v0.1.0`, and nowhere the text `UNLIT_PIN_AM` or
`agent-manager`. It lives in `tests/scenario/test_test_map.py` or a sibling `test_docs.py` (planner runs `xarch where`).

## 8. Error paths and observable behaviour

- With `UNLIT_PIN_AM` unset, `uv run python -m tests.scenario.recorder one_card_run` and the seam recorder exit
  non-zero with a message naming `UNLIT_PIN_AM`, writing nothing (existing behaviour; this card only confirms it and
  documents it).
- `uv run pytest tests/scenario -q` with `am` absent: passes, no skip, no `xfail`; the count of passed tests rises by
  the new checks only.
- A map edited to drop, duplicate, misorder or malform a row, or to name a missing recording, fails with the phrase of
  section 5, naming the test or recording.
- A recording file or seam case added without a map row fails F4.

## 9. Tests

| Test | Tier | Why this tier |
|---|---|---|
| `test_the_map_has_no_failures` (the real map and recordings give `[]`) | scenario | it reads the committed recordings under `tests/scenario/`, the tier the folder gives; needs no `am` |
| `test_each_map_check_names_its_failure` (parametrized: one mutation per F1-F10, at least: drop a fake_claude row, duplicate a launcher row, swap two steps rows, a `carried` row naming a missing function, a `left` row with an empty reason, a seam row naming `steps:no_such_case`, an `_*` matching nothing, a removed `## Findings`, a `## launcher:` heading cited by no row, a malformed row; plus two set-based ones: an extra recorded name, a removed recorded name) | scenario | same; each case proves a check can fail |
| `test_the_inventory_counts` (99, 5, 61, 292 split by file, 100, 86) | scenario | guards the literal against a lost or pasted-twice name |
| `test_not_recorded_names_each_entry_once` (unchanged, stays in `test_recordings.py`) | scenario | existing |
| `test_the_ci_runs_the_scenarios_without_am` | scenario | reads a committed file of the repository; no tier above has a reason to |
| `test_the_readme_has_its_sections` (headings `Recording twice`, `Changing a recording`, `The test map` present; text names `UNLIT_PIN_AM`, `git diff --exit-code`, `pull request`) | scenario | same |
| existing `test_recordings.py`, `test_seam_recordings.py`, `test_masking.py` | scenario | must still pass unchanged in what they assert |

No unit or integration test: nothing under `unlit/` changes.

## 10. Gates

`uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, and `uv run pytest tests/scenario -q`, all
green. The commit message says that nothing was recorded (no scenario or seam case added) and that the recorder was
run only to confirm its refusal without `UNLIT_PIN_AM`.

## 11. For the planner: review focus candidates

1. A map row in a new section whose second cell has a typo or a dot-name the old `MAP_ROW` regex would skip silently:
   F10 must catch it, not drop it.
2. A parametrized pin test mapped once in one place and by case in another: F3.
3. A seam case the seam spec traced to the design, not a pin test: must appear under recordings with no `am` test,
   not be exempted in code.
4. The CI runner has no global git identity and no `brd`: the tests already set `GIT_CONFIG_GLOBAL`
   (`tests/scenario/conftest.py` l. 12, `sandbox.py` l. 129); `brd` must be installed by the job.
5. Moving the checks out of `test_recordings.py` must not drop one: every existing map assertion has a successor in
   section 5.

---

## Where the plan departs from the spec

1. **`test_get_launcher_returns_each_implemented_mode` (pin l. 604)** names `launcher:get_launcher_direct, launcher:get_launcher_bwrap, launcher:get_launcher_unshare`, not `launcher:get_launcher_*` (spec 4.4.3, "for example"). The star would also claim `get_launcher_container_is_refused` and `get_launcher_unknown_is_refused`, which prove other pin tests (l. 309, l. 322), not this one.
2. **`test_a_bad_argument_raises_value_error_before_any_git_runs`** (an in-part test) names `steps:docs_commit.a_bad_argument_raises_value_error_before_any_git_runs_*`, all fifteen cases. Its `NOT_RECORDED.md` entry says `overrides6` carries the changed row and the other fourteen carry the rest unchanged; naming only `_overrides6` would leave fourteen cases unmapped (F4).
3. **Failure phrases.** Every phrase of section 5 is used as written. Two kinds of message are added under existing phrases: a `##` heading that is no inventory file and not one of the two named sections gives `unknown test: the section '<heading>' is not in the inventory` (F2); F8 names each difference (`... is not in UNRECORDED`, `... has no not recorded row`, `NOT_RECORDED.md lists <x>, which UNRECORDED does not`, `UNRECORDED names <x>, which NOT_RECORDED.md does not list`, `<x> is a registered scenario`, `... cites [...], not [...]`) instead of one assertion.
4. **The third cell of a seam row** is one fixed sentence for every plainly recorded row ("each case's `returned`, `raised` and `observed` hold what the test asserts of the same call" for the launcher; "each case's `returned` entries and `observed` hold what the test asserts" for the steps), and for a `not recorded` or in-part row the cited heading followed by that entry's text, joined onto one line. The spec fixes the cell's form, not its words.
5. **The CI job** has two steps the spec does not list: `echo "$(uv tool dir --bin)" >> "$GITHUB_PATH"` (so the `brd` that `uv tool install` puts in uv's tool folder is on `PATH` for the later steps, whatever `setup-uv` does by default) and `command -v brd` (so a missing `brd` fails as its own step, not as a sandbox error inside a test).
6. **The `one_card_run` note** (spec 6.7) is its own section, `## one_card_run`, right after `## Changing a recording`.
7. **Where the tests live.** `test_the_ci_runs_the_scenarios_without_am` and `test_the_readme_has_its_sections` go in a new sibling, `tests/scenario/test_docs.py` (`xarch where`: test, scenario tier). The map checks are in `tests/scenario/map_checks.py` (`xarch where`: support, scenario tier), beside `pin_inventory.py`.

## Global Constraints

- Nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` only as `uv run --project $UNLIT_PIN_AM am ...`.
- `uv run pytest tests/scenario -q` passes without `am`, without `UNLIT_PIN_AM`, with no skip and no `xfail`.
- Run `uv run xarch where <path>` before creating a file (results for this card's four new files are in "File structure").
- No `#` comments in any file this card writes, `.github/workflows/ci.yml` included; docstrings say only what the thing promises.
- Never loosen the profile, a guard or a gate; never edit `tests/architecture/test_rules.py`. If a rule blocks, stop and say so.
- The pin (`/home/mtts/Code/agent-manager-pin`, commit `74cc2a0`) is read only by the one-off scripts in `/tmp/unlit-map-gen/`; it is never edited and no committed file reads it.
- No new scenario, seam case or recording, and no change to any file under `tests/scenario/recordings/`.
- `brd` is installed by the CI job only (`uv tool install git+https://github.com/paulomtts/brd@v0.1.0`); never run that command on this machine.
- The CI job sets no `UNLIT_PIN_AM`, installs no `am`, has no `needs:`, and its text holds neither `UNLIT_PIN_AM` nor `agent-manager`.
- The last commit's message says that nothing was recorded (no scenario or seam case added) and that the recorder was run only to confirm its refusal without `UNLIT_PIN_AM`.
- Gates: `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`, `uv run pytest tests/scenario -q`, all green. Never run `git stash` bare.

## Review Focus

1. **A typo in the proof cell or a dot-name** (`` `launcher.direct_...` ``, `carryed`) in a new row must be reported as `bad row:`, never silently skipped as the old `MAP_ROW` did. Pinned by the mutations `F10-a-malformed-row` and `F10-a-typo-in-the-proof-cell` (Task 2).
2. **A table test mapped both whole and by case** (`test_x` and `test_x[case]` in one section) must give `twice: ... has a whole row and case rows`. Pinned by `F3-a-whole-row-and-a-case-row` (Task 2); the real map's one split, `test_set_status_never_overwrites_a_terminal_card`, has only case rows.
3. **A seam case traced to the design, not a pin test** (`launcher:bwrap_timeout_kills_the_tree`, `launcher:unshare_timeout_kills_the_tree`) must be listed under `## Recordings with no am test`, never exempted in code, and any new seam case without a row must fail. Pinned by `test_the_map_has_no_failures` (the two are in the tail section) and `F4-an-extra-recorded-name` (Task 2).
4. **The CI runner has no git identity and no `brd`.** The tests already set `GIT_CONFIG_GLOBAL` (`tests/scenario/conftest.py`); the job installs `brd`, puts uv's tool folder on `PATH` and checks `command -v brd`. Pinned by `test_the_ci_runs_the_scenarios_without_am` (Task 4), which asserts the install line.
5. **No map assertion is lost in the move.** Each of the three retired tests of `test_recordings.py` has a successor in `map_failures`: `test_the_map_has_a_row_for_every_am_test_in_its_order` → F2 (`_inventory`, now over `INVENTORY`, which holds `AM_TESTS` and `CONTRACT_TESTS`); `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped` → F4/F5 (`_recordings`, with `one_card_run` now listed in the map instead of exempted); `test_every_test_left_unrecorded_has_a_reason_and_an_entry` → F8 (`_not_recorded`, the same four assertions). Pinned by `F8-an-entry-no-row-cites`, `F5-a-removed-recorded-name` and `F2-drop-a-fake-claude-row` (Task 2).

---

## File structure

| File | Kind (`xarch where`) | Responsibility |
|---|---|---|
| `tests/scenario/pin_inventory.py` (new) | support, scenario tier | the literal pin test names (`AM_TESTS`, `CONTRACT_TESTS`, `PIN_TESTS`, `INVENTORY`), `UNRECORDED`, `SEAM_ENTRY_PREFIXES`, `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART` |
| `tests/scenario/map_checks.py` (new) | support, scenario tier | `map_failures`, the pure checks F1-F10 |
| `tests/scenario/test_test_map.py` (new) | test, scenario tier | the map has no failures; each mutation gives its phrase; the inventory counts |
| `tests/scenario/test_docs.py` (new) | test, scenario tier | the README has its sections; the CI runs the scenarios without `am` |
| `tests/scenario/test_recordings.py` | test | loses the inventory literals, `MAP_ROW`, `TEST_MAP` and the three map tests; keeps every recording check and `test_not_recorded_names_each_entry_once` |
| `tests/scenario/test_seam_recordings.py` | test | imports `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART` from `pin_inventory` instead of defining them |
| `tests/scenario/TEST_MAP.md` | doc | new header, `## Findings`, 14 new sections (560 rows), `## Recordings with no am test` |
| `tests/scenario/README.md` | doc | running, recording, recording twice, changing a recording, `one_card_run`, the test map |
| `.github/workflows/ci.yml` | CI | the `scenario` job |

The one-off scripts, all in `/tmp/unlit-map-gen/` and never committed: `inventory.py` (Task 1), `move.py` (Task 1), `gen.py`, `head.md`, `tail.md`, `assemble.py`, `retire.py` (Task 2), `readme.py` (Task 3).

---

### Task 1: The pin inventory

**Files:**
- Create: `tests/scenario/pin_inventory.py` (by `/tmp/unlit-map-gen/move.py`)
- Modify: `tests/scenario/test_recordings.py` (the literals move out; an import comes in)
- Modify: `tests/scenario/test_seam_recordings.py` (the seam entry names move out; an import comes in)
- Test: `tests/scenario/test_test_map.py` (new)

**Interfaces:**
- Consumes: nothing from other tasks.
- Produces, in `tests.scenario.pin_inventory`: `AM_TESTS: dict[str, list[str]]` and `CONTRACT_TESTS: dict[str, list[str]]` (moved unchanged), `UNRECORDED: dict[tuple[str, str], str | None]` (moved unchanged), `SEAM_ENTRY_PREFIXES: tuple[str, ...]` = `("launcher: ", "steps: ", "steps, in part: ")`, `LAUNCHER_NOT_RECORDED: list[str]`, `STEPS_NOT_RECORDED: list[str]`, `STEPS_IN_PART: dict[str, str]` (moved unchanged), `PIN_TESTS: dict[str, list[str]]` (14 files, new), `INVENTORY = {**AM_TESTS, **CONTRACT_TESTS, **PIN_TESTS}`.

- [ ] **Step 1: Confirm where the new files go**

Run: `uv run xarch where tests/scenario/pin_inventory.py && uv run xarch where tests/scenario/test_test_map.py`
Expected: `kind: support, scenario tier` for the first, `kind: test, scenario tier` for the second, both `test code: from tests/scenario/ only`.

- [ ] **Step 2: Write the failing test**

Create `tests/scenario/test_test_map.py`:

```python
"""The test map against the pinned `am`'s inventory, the committed recordings and `NOT_RECORDED.md`, read without `am`."""

from tests.scenario.pin_inventory import AM_TESTS, PIN_TESTS


def test_the_inventory_counts():
    assert {file: len(tests) for file, tests in PIN_TESTS.items()} == {
        "tests/e2e/test_fake_claude.py": 99,
        "tests/e2e/test_real_harness.py": 2,
        "tests/e2e/test_real_harness_integrate.py": 1,
        "tests/e2e/test_real_harness_milestone.py": 1,
        "tests/e2e/test_real_harness_parallel.py": 1,
        "tests/harness/test_launcher.py": 61,
        "tests/steps/test_docs_commit.py": 37,
        "tests/steps/test_integrate.py": 39,
        "tests/steps/test_plan_check.py": 41,
        "tests/steps/test_rollup.py": 35,
        "tests/steps/test_stale_base.py": 9,
        "tests/steps/test_verify.py": 87,
        "tests/steps/test_worktree.py": 44,
        "tests/steps/test_reducers.py": 100,
    }
    assert sum(len(tests) for file, tests in AM_TESTS.items() if file.startswith("tests/e2e/")) == 86
    assert [file for file, tests in PIN_TESTS.items() if len(set(tests)) != len(tests)] == []
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_test_map.py -q`
Expected: FAIL, `ModuleNotFoundError: No module named 'tests.scenario.pin_inventory'`.

- [ ] **Step 4: Write the inventory script**

Create `/tmp/unlit-map-gen/inventory.py` (outside the repository; never committed). It prints the `PIN_TESTS` literal: the top-level `def test_` / `async def test_` names of each new file, in file order, which leaves out the seven `def test_` lines inside string literals of `tests/e2e/`.

```python
"""One-off: print the `PIN_TESTS` literal, read from the pin's test files. Never committed."""

import ast
import sys
from pathlib import Path

PIN = Path(sys.argv[1])
FILES = [
    "tests/e2e/test_fake_claude.py",
    "tests/e2e/test_real_harness.py",
    "tests/e2e/test_real_harness_integrate.py",
    "tests/e2e/test_real_harness_milestone.py",
    "tests/e2e/test_real_harness_parallel.py",
    "tests/harness/test_launcher.py",
    "tests/steps/test_docs_commit.py",
    "tests/steps/test_integrate.py",
    "tests/steps/test_plan_check.py",
    "tests/steps/test_rollup.py",
    "tests/steps/test_stale_base.py",
    "tests/steps/test_verify.py",
    "tests/steps/test_worktree.py",
    "tests/steps/test_reducers.py",
]

lines = ["PIN_TESTS = {"]
for file in FILES:
    tree = ast.parse((PIN / file).read_text(encoding="utf-8"))
    names = [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")]
    lines.append(f'    "{file}": [')
    lines.extend(f'        "{name}",' for name in names)
    lines.append("    ],")
lines.append("}")
print("\n".join(lines))
```

- [ ] **Step 5: Write the move script**

Create `/tmp/unlit-map-gen/move.py`. It cuts `AM_TESTS`, `CONTRACT_TESTS` and `UNRECORDED` (with their docstrings, everything from `AM_TESTS = {` up to `MAP_ROW = re.compile(`) and `SEAM_ENTRY_PREFIXES` out of `test_recordings.py`, and `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART` out of `test_seam_recordings.py`; writes them, with `PIN_TESTS` and `INVENTORY`, to `tests/scenario/pin_inventory.py`; and makes both test files import what they still use. The old map tests in `test_recordings.py` stay for now (Task 2 retires them).

```python
"""One-off: move the map's shared names into `tests/scenario/pin_inventory.py` and add the new files' test names."""

import sys
from pathlib import Path

SCENARIO = Path("tests/scenario")
recordings_path = SCENARIO / "test_recordings.py"
seams_path = SCENARIO / "test_seam_recordings.py"
recordings = recordings_path.read_text(encoding="utf-8")
seams = seams_path.read_text(encoding="utf-8")
pin_tests = Path(sys.argv[1]).read_text(encoding="utf-8").rstrip("\n")


def cut(text, start, end):
    i, j = text.index(start), text.index(end)
    return text[i:j], text[:i] + text[j:]


inventory, recordings = cut(recordings, "AM_TESTS = {", "MAP_ROW = re.compile(")
prefixes, recordings = cut(recordings, "SEAM_ENTRY_PREFIXES = (", "def test_every_test_left_unrecorded_has_a_reason_and_an_entry():")
recordings = recordings.replace(
    "from tests.scenario.recorder import CHECKS, SCENARIOS, one_card_run_failures\n",
    "from tests.scenario.pin_inventory import AM_TESTS, CONTRACT_TESTS, SEAM_ENTRY_PREFIXES, UNRECORDED\n"
    "from tests.scenario.recorder import CHECKS, SCENARIOS, one_card_run_failures\n",
)
seam_names, seams = cut(seams, "LAUNCHER_NOT_RECORDED = [", "RAW_VALUES = [")
seams = seams.replace(
    "from tests.scenario.recording import RECORDINGS_DIR, dump, load\n",
    "from tests.scenario.pin_inventory import LAUNCHER_NOT_RECORDED, STEPS_IN_PART, STEPS_NOT_RECORDED\n"
    "from tests.scenario.recording import RECORDINGS_DIR, dump, load\n",
)

module = f'''"""The pinned `am`'s tests the test map lists, written out because the pin is absent at test time, and the
`NOT_RECORDED.md` names the map's rows cite."""

{inventory.rstrip()}

SEAM_ENTRY_PREFIXES = ("launcher: ", "steps: ", "steps, in part: ")
"""The headings of `NOT_RECORDED.md` that list a seam case, not a scenario."""

{seam_names.rstrip()}

{pin_tests}
"""The test functions of the pinned `am`'s files the map lists whole besides those of `AM_TESTS`: the stand-in's tests,
the paid harness, the launcher and the steps, by file, in each file's order."""

INVENTORY = {{**AM_TESTS, **CONTRACT_TESTS, **PIN_TESTS}}
"""Every section of the test map's inventory: an `am` file and its test functions, in the file's order."""
'''
(SCENARIO / "pin_inventory.py").write_text(module, encoding="utf-8")
recordings_path.write_text(recordings, encoding="utf-8")
seams_path.write_text(seams, encoding="utf-8")
```

- [ ] **Step 6: Run both scripts**

Run from the worktree root:

```bash
python3 /tmp/unlit-map-gen/inventory.py /home/mtts/Code/agent-manager-pin > /tmp/unlit-map-gen/pin_tests.txt
python3 /tmp/unlit-map-gen/move.py /tmp/unlit-map-gen/pin_tests.txt
git diff --stat
```

Expected: `pin_tests.txt` starts `PIN_TESTS = {` and is 587 lines; `git diff --stat` shows `test_recordings.py | 352` (351 deletions, 1 insertion) and `test_seam_recordings.py | 84` (83 deletions, 1 insertion); `tests/scenario/pin_inventory.py` exists (untracked) and has the names `AM_TESTS`, `CONTRACT_TESTS`, `UNRECORDED`, `SEAM_ENTRY_PREFIXES`, `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART`, `PIN_TESTS`, `INVENTORY` at the top level, in that order (`grep -n '^[A-Z_]* = ' tests/scenario/pin_inventory.py`).

- [ ] **Step 7: Run the test to see it pass, and the suite**

Run: `uv run pytest tests/scenario/test_test_map.py -q`
Expected: `1 passed`.

Run: `uv run ruff check && uv run pytest tests/scenario -q`
Expected: `All checks passed!` and `2210 passed` (2209 before, plus this one), no skip.

- [ ] **Step 8: Run the architecture check**

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.

- [ ] **Step 9: Commit**

```bash
git add tests/scenario/pin_inventory.py tests/scenario/test_test_map.py tests/scenario/test_recordings.py tests/scenario/test_seam_recordings.py
git commit -m "test: the pinned am's test names as one literal inventory

Moves AM_TESTS, CONTRACT_TESTS, UNRECORDED and the seam entry names into
tests/scenario/pin_inventory.py and adds PIN_TESTS: every test function of
the pin's test_fake_claude.py, the paid harness, test_launcher.py and
tests/steps/, in file order. Nothing was recorded.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 2: The map, its findings and its checks

**Files:**
- Create: `tests/scenario/map_checks.py`
- Modify: `tests/scenario/test_test_map.py` (whole file replaced)
- Modify: `tests/scenario/TEST_MAP.md` (header replaced; `## Findings`, 14 sections and `## Recordings with no am test` added)
- Modify: `tests/scenario/test_recordings.py` (the three map tests, `_map_sections`, `MAP_ROW`, `TEST_MAP` and the `pin_inventory` import go)

**Interfaces:**
- Consumes: from `tests.scenario.pin_inventory` (Task 1): `INVENTORY`, `AM_TESTS`, `PIN_TESTS`, `UNRECORDED`, `SEAM_ENTRY_PREFIXES`, `LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART`. From existing modules: `tests.scenario.recorder.SCENARIOS`, `tests.scenario.recording.RECORDINGS_DIR` and `load`, `tests.scenario.seam_recording.SEAMS_DIR`.
- Produces: `tests.scenario.map_checks.map_failures(text: str, recorded: set[str], entries: list[str], defined: dict[str, set[str]], scenarios: set[str]) -> list[str]`, each failure starting with one of `findings:`, `bad row:`, `missing test:`, `unknown test:`, `out of order:`, `twice:`, `missing recording:`, `unmapped recording:`, `carried:`, `left:`, `not recorded:`, `seam entry:`. Constants `FINDINGS = "Findings"`, `NO_TEST = "Recordings with no am test"`.

- [ ] **Step 1: Confirm where the checker goes**

Run: `uv run xarch where tests/scenario/map_checks.py`
Expected: `kind: support, scenario tier`, `test code: from tests/scenario/ only`.

- [ ] **Step 2: Write the failing tests**

Replace the whole of `tests/scenario/test_test_map.py` with:

```python
"""The test map against the pinned `am`'s inventory, the committed recordings and `NOT_RECORDED.md`, read without `am`."""

import ast

import pytest

from tests.scenario.map_checks import map_failures
from tests.scenario.pin_inventory import AM_TESTS, PIN_TESTS
from tests.scenario.recorder import SCENARIOS
from tests.scenario.recording import RECORDINGS_DIR, load
from tests.scenario.seam_recording import SEAMS_DIR

SCENARIO_DIR = RECORDINGS_DIR.parent
"""The folder of the scenario tests, the map and `NOT_RECORDED.md`."""


def _inputs():
    recorded = {path.stem for path in RECORDINGS_DIR.glob("*.json")}
    for path in SEAMS_DIR.glob("*.json"):
        recorded |= {f"{path.stem}:{case['id']}" for case in load(path)["cases"]}
    entries = [line[3:] for line in (SCENARIO_DIR / "NOT_RECORDED.md").read_text(encoding="utf-8").splitlines() if line.startswith("## ")]
    defined = {}
    for path in SCENARIO_DIR.glob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        defined[f"tests/scenario/{path.name}"] = {
            node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        }
    return {
        "text": (SCENARIO_DIR / "TEST_MAP.md").read_text(encoding="utf-8"),
        "recorded": recorded,
        "entries": entries,
        "defined": defined,
        "scenarios": set(SCENARIOS),
    }


def test_the_map_has_no_failures():
    assert map_failures(**_inputs()) == []


def _line(text, start):
    return next(line for line in text.splitlines() if line.startswith(start))


def _drop(start):
    def change(inputs):
        line = _line(inputs["text"], start)
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", "", 1)}

    return change


def _duplicate(start):
    def change(inputs):
        line = _line(inputs["text"], start)
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line}\n", 1)}

    return change


def _swap(first, second):
    def change(inputs):
        a, b = _line(inputs["text"], first), _line(inputs["text"], second)
        return {**inputs, "text": inputs["text"].replace(f"{a}\n{b}\n", f"{b}\n{a}\n", 1)}

    return change


def _edit(start, old, new):
    def change(inputs):
        line = _line(inputs["text"], start)
        assert old in line, f"{old!r} is not in {line!r}"
        return {**inputs, "text": inputs["text"].replace(line, line.replace(old, new, 1), 1)}

    return change


def _recorded(add=(), remove=()):
    def change(inputs):
        return {**inputs, "recorded": (inputs["recorded"] | set(add)) - set(remove)}

    return change


def _entry(name):
    def change(inputs):
        return {**inputs, "entries": [*inputs["entries"], name]}

    return change


def _case_row(start, case):
    def change(inputs):
        line = _line(inputs["text"], start)
        test = line.split("`")[1]
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line.replace(test, f'{test}[{case}]', 1)}\n", 1)}

    return change


def _renamed_row(start, name):
    def change(inputs):
        line = _line(inputs["text"], start)
        test = line.split("`")[1]
        return {**inputs, "text": inputs["text"].replace(f"{line}\n", f"{line}\n{line.replace(test, name, 1)}\n", 1)}

    return change


def _without_findings(inputs):
    return {**inputs, "text": inputs["text"].replace("## Findings\n", "## Findings, gone\n", 1)}


FAKE_ROW = "| `test_the_hold_names_are_pinned_and_are_the_conftest_twins` |"
LAUNCHER_ROW = "| `test_stderr_is_merged_into_the_same_log` |"
STEPS_FIRST = "| `test_worktree_paths_takes_only_the_worktree_lines` |"
STEPS_SECOND = "| `test_worktree_paths_of_empty_output_is_empty` |"
REDUCERS_ROW = "| `test_a_single_blocker_is_counted_and_named` |"
INTEGRATE_ROW = "| `test_bad_arguments_raise_before_any_git_invocation` | `steps:integrate."
PROBE_ROW = "| `test_only_the_isolating_modes_can_be_probed` |"
IN_PART_ROW = "| `test_a_missing_git_executable_becomes_a_git_error` |"

MUTATIONS = [
    pytest.param(
        _drop(FAKE_ROW), "missing test:", "test_the_hold_names_are_pinned_and_are_the_conftest_twins", id="F2-drop-a-fake-claude-row"
    ),
    pytest.param(_duplicate(LAUNCHER_ROW), "twice:", "test_stderr_is_merged_into_the_same_log", id="F3-duplicate-a-launcher-row"),
    pytest.param(_swap(STEPS_FIRST, STEPS_SECOND), "out of order:", "test_worktree_paths", id="F2-swap-two-steps-rows"),
    pytest.param(
        _edit(FAKE_ROW, "::test_the_hold_names_are_pinned`", "::test_no_such_function`"),
        "carried:",
        "test_no_such_function",
        id="F6-carried-names-a-missing-function",
    ),
    pytest.param(
        _edit(REDUCERS_ROW, "| the pure gates; carried and reshaped by milestone 1 (design l. 171) |", "|  |"),
        "left:",
        "test_a_single_blocker_is_counted_and_named",
        id="F7-left-with-an-empty-reason",
    ),
    pytest.param(
        _edit(INTEGRATE_ROW, "`steps:integrate.bad_arguments_raise_before_any_git_invocation_*`", "`steps:no_such_case`"),
        "missing recording:",
        "steps:no_such_case",
        id="F5-a-seam-row-names-a-missing-case",
    ),
    pytest.param(
        _edit(PROBE_ROW, "`launcher:probe_refuses_*`", "`launcher:probe_never_*`"),
        "missing recording:",
        "launcher:probe_never_*",
        id="F5-a-star-matching-nothing",
    ),
    pytest.param(_without_findings, "findings:", "Findings", id="F1-no-findings-section"),
    pytest.param(
        _entry("launcher: test_no_such_launcher_test"),
        "seam entry:",
        "test_no_such_launcher_test",
        id="F9-a-launcher-heading-cited-by-no-row",
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "`launcher.direct_stderr_is_merged_into_the_log`"),
        "bad row:",
        "test_stderr_is_merged_into_the_same_log",
        id="F10-a-malformed-row",
    ),
    pytest.param(
        _recorded(add={"steps:worktree.a_new_case"}), "unmapped recording:", "steps:worktree.a_new_case", id="F4-an-extra-recorded-name"
    ),
    pytest.param(_recorded(remove={"wiring_card_run"}), "missing recording:", "wiring_card_run", id="F5-a-removed-recorded-name"),
    pytest.param(_entry("an_unlisted_scenario"), "not recorded:", "an_unlisted_scenario", id="F8-an-entry-no-row-cites"),
    pytest.param(
        _case_row(LAUNCHER_ROW, "x"),
        "twice:",
        "test_stderr_is_merged_into_the_same_log has a whole row",
        id="F3-a-whole-row-and-a-case-row",
    ),
    pytest.param(
        _renamed_row(LAUNCHER_ROW, "test_no_such_pin_test"), "unknown test:", "test_no_such_pin_test", id="F2-a-row-for-an-unknown-test"
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "not recorded"),
        "seam entry:",
        "test_stderr_is_merged_into_the_same_log",
        id="F9-a-seam-row-not-recorded-without-an-entry",
    ),
    pytest.param(
        _edit(IN_PART_ROW, "`steps, in part: ", "`steps, partly: "),
        "seam entry:",
        "test_a_missing_git_executable_becomes_a_git_error",
        id="F9-an-in-part-row-without-its-entry",
    ),
    pytest.param(
        _edit(LAUNCHER_ROW, "`launcher:direct_stderr_is_merged_into_the_log`", "carryed"),
        "bad row:",
        "carryed",
        id="F10-a-typo-in-the-proof-cell",
    ),
]


@pytest.mark.parametrize("change, start, name", MUTATIONS)
def test_each_map_check_names_its_failure(change, start, name):
    failures = map_failures(**change(_inputs()))

    assert [failure for failure in failures if failure.startswith(start) and name in failure] != [], failures


def test_the_inventory_counts():
    assert {file: len(tests) for file, tests in PIN_TESTS.items()} == {
        "tests/e2e/test_fake_claude.py": 99,
        "tests/e2e/test_real_harness.py": 2,
        "tests/e2e/test_real_harness_integrate.py": 1,
        "tests/e2e/test_real_harness_milestone.py": 1,
        "tests/e2e/test_real_harness_parallel.py": 1,
        "tests/harness/test_launcher.py": 61,
        "tests/steps/test_docs_commit.py": 37,
        "tests/steps/test_integrate.py": 39,
        "tests/steps/test_plan_check.py": 41,
        "tests/steps/test_rollup.py": 35,
        "tests/steps/test_stale_base.py": 9,
        "tests/steps/test_verify.py": 87,
        "tests/steps/test_worktree.py": 44,
        "tests/steps/test_reducers.py": 100,
    }
    assert sum(len(tests) for file, tests in AM_TESTS.items() if file.startswith("tests/e2e/")) == 86
    assert [file for file, tests in PIN_TESTS.items() if len(set(tests)) != len(tests)] == []
```

- [ ] **Step 3: Run them to see them fail**

Run: `uv run pytest tests/scenario/test_test_map.py -q`
Expected: FAIL at collection, `ModuleNotFoundError: No module named 'tests.scenario.map_checks'`.

- [ ] **Step 4: Write the checker**

Create `tests/scenario/map_checks.py`:

```python
"""The checks of `TEST_MAP.md` against the inventory, the recordings and `NOT_RECORDED.md`, as one pure function."""

import re
from collections import Counter

from tests.scenario.pin_inventory import (
    INVENTORY,
    LAUNCHER_NOT_RECORDED,
    SEAM_ENTRY_PREFIXES,
    STEPS_IN_PART,
    STEPS_NOT_RECORDED,
    UNRECORDED,
)

FINDINGS = "Findings"
"""The heading of the section that must come first: what `am` does that nothing here records."""

NO_TEST = "Recordings with no am test"
"""The heading of the section that lists each recording or seam case no row names, with why it is kept."""

ITEM = r"`(?:(?:launcher|steps):[\w.]+\*?|\w+)`"
"""One named proof: a top-level recording, or a seam case (`launcher:<id>`, `steps:<id>`, `<prefix>_*` for several)."""

ROW = re.compile(
    rf"^\| `(?P<test>test_\w+)(?:\[(?P<case>[^\]]+)\])?` \| (?P<proof>{ITEM}(?:, {ITEM})*|carried|left|not recorded) \|(?P<why>.*)\|$"
)
"""One row of an inventory section: the `am` test (and its case), what proves it, and why."""

NO_TEST_ROW = re.compile(rf"^\| (?P<name>{ITEM}) \| (?P<why>.+) \|$")
"""One row of the section of recordings with no `am` test: the recording or seam case, and why it is kept."""

CARRIED = re.compile(r"`(?P<path>tests/scenario/\w+\.py)::(?P<function>test_\w+)`")
"""The carried test a `carried` row names in its third cell."""

SEAM_SECTIONS = {
    "tests/harness/test_launcher.py": "launcher",
    **{file: "steps" for file in INVENTORY if file.startswith("tests/steps/")},
}
"""The inventory sections whose rows a seam proves, with the seam's name."""

SEAM_NOT_RECORDED = {"launcher": LAUNCHER_NOT_RECORDED, "steps": STEPS_NOT_RECORDED}
"""The names a seam section's `not recorded` row may carry, by seam."""


def _sections(text):
    sections, current = [], None
    for line in text.splitlines():
        if line.startswith("## "):
            current = (line[3:].strip(), [])
            sections.append(current)
        elif current is not None:
            current[1].append(line)
    return sections


def _table(lines):
    headers = {index - 1 for index, line in enumerate(lines) if line.startswith("|---")}
    return [line for index, line in enumerate(lines) if line.startswith("|") and not line.startswith("|---") and index not in headers]


def _findings(sections):
    if not sections or sections[0][0] != FINDINGS:
        first = sections[0][0] if sections else "none"
        return [f"findings: the first ## heading is {first!r}, not {FINDINGS!r}"]
    if not any(line.startswith("- ") for line in sections[0][1]):
        return [f"findings: {FINDINGS!r} has no bullet"]
    return []


def _rows(sections):
    rows, failures = [], []
    for heading, lines in sections:
        if heading in (FINDINGS, NO_TEST):
            continue
        for line in _table(lines):
            found = ROW.match(line)
            if found is None:
                failures.append(f"bad row: {heading}: {line}")
            else:
                rows.append({"file": heading, **found.groupdict(), "why": found["why"].strip()})
    return rows, failures


def _no_test(sections):
    names, failures = [], []
    for heading, lines in sections:
        if heading != NO_TEST:
            continue
        for line in _table(lines):
            found = NO_TEST_ROW.match(line)
            if found is None:
                failures.append(f"bad row: {heading}: {line}")
            else:
                names.append(found["name"].strip("`"))
    return names, failures


def _inventory(sections, rows):
    failures, headings = [], [heading for heading, _ in sections]
    for heading in headings:
        if heading not in INVENTORY and heading not in (FINDINGS, NO_TEST):
            failures.append(f"unknown test: the section {heading!r} is not in the inventory")
    for file, tests in INVENTORY.items():
        if file not in headings:
            failures.append(f"missing test: {file}: the section is missing")
            continue
        got = list(dict.fromkeys(row["test"] for row in rows if row["file"] == file))
        failures += [f"missing test: {file}::{test}" for test in tests if test not in got]
        failures += [f"unknown test: {file}::{test}" for test in got if test not in tests]
        known = [test for test in got if test in tests]
        order = [test for test in tests if test in known]
        if known != order:
            first = next(mine for mine, theirs in zip(known, order) if mine != theirs)
            failures.append(f"out of order: {file}::{first}")
    return failures


def _twice(rows):
    failures, keys = [], Counter((row["file"], row["test"], row["case"]) for row in rows)
    failures += [f"twice: {file}::{test}{f'[{case}]' if case else ''}" for (file, test, case), count in keys.items() if count > 1]
    whole = {(file, test) for file, test, case in keys if case is None}
    cased = {(file, test) for file, test, case in keys if case is not None}
    failures += [f"twice: {file}::{test} has a whole row and case rows" for file, test in sorted(whole & cased)]
    return failures


def _expand(item, recorded):
    if item.endswith("*"):
        return {name for name in recorded if name.startswith(item[:-1])}
    return {item} & recorded


def _recordings(rows, no_test, recorded):
    failures, named = [], set()
    for row in rows:
        if row["proof"] in ("carried", "left", "not recorded"):
            continue
        for item in (part.strip("`") for part in row["proof"].split(", ")):
            found = _expand(item, recorded)
            if not found:
                failures.append(f"missing recording: {item} ({row['file']}::{row['test']})")
            named |= found
    for item in no_test:
        if item not in recorded:
            failures.append(f"missing recording: {item} ({NO_TEST})")
    failures += [f"unmapped recording: {name}" for name in sorted(recorded - named - set(no_test))]
    return failures


def _carried(rows, defined):
    failures = []
    for row in rows:
        if row["proof"] != "carried":
            continue
        found = CARRIED.search(row["why"])
        if found is None:
            failures.append(f"carried: {row['file']}::{row['test']} names no `tests/scenario/<file>.py::<function>`")
        elif found["function"] not in defined.get(found["path"], set()):
            failures.append(f"carried: {row['file']}::{row['test']} names {found['path']}::{found['function']}, which is not defined")
    return failures


def _left(rows):
    return [f"left: {row['file']}::{row['test']} gives no reason" for row in rows if row["proof"] == "left" and not row["why"]]


def _not_recorded(rows, entries, scenarios):
    failures = []
    found = [row for row in rows if row["proof"] == "not recorded" and row["file"] not in SEAM_SECTIONS]
    keys = [(row["file"], row["test"]) for row in found]
    expected = list(UNRECORDED)
    failures += [f"not recorded: {file}::{test} is not in UNRECORDED" for file, test in keys if (file, test) not in UNRECORDED]
    failures += [f"not recorded: {file}::{test} has no not recorded row" for file, test in expected if (file, test) not in keys]
    if not failures and keys != expected:
        failures.append("not recorded: the rows are not in UNRECORDED's order")
    listed = [name for name in entries if not name.startswith(SEAM_ENTRY_PREFIXES)]
    for row in found:
        cited = [name for name in listed if f"`{name}`" in row["why"]]
        wanted = [name for name in [UNRECORDED.get((row["file"], row["test"]))] if name is not None]
        if cited != wanted:
            failures.append(f"not recorded: {row['file']}::{row['test']} cites {cited}, not {wanted}")
    values = {name for name in UNRECORDED.values() if name is not None}
    failures += [f"not recorded: NOT_RECORDED.md lists {name}, which UNRECORDED does not" for name in sorted(set(listed) - values)]
    failures += [f"not recorded: UNRECORDED names {name}, which NOT_RECORDED.md does not list" for name in sorted(values - set(listed))]
    failures += [f"not recorded: {name} is a registered scenario" for name in listed if name in scenarios]
    return failures


def _seam_entries(rows, entries):
    failures = []
    for row in rows:
        seam = SEAM_SECTIONS.get(row["file"])
        if seam is None:
            continue
        name = f"{row['test']}[{row['case']}]" if row["case"] else row["test"]
        if row["proof"] == "not recorded":
            if name not in SEAM_NOT_RECORDED[seam]:
                failures.append(f"seam entry: {row['file']}::{name} is not a {seam} entry")
            if f"`{seam}: {name}`" not in row["why"]:
                failures.append(f"seam entry: {row['file']}::{name} does not cite `{seam}: {name}`")
        elif seam == "steps" and row["test"] in STEPS_IN_PART and f"`steps, in part: {row['test']}`" not in row["why"]:
            failures.append(f"seam entry: {row['file']}::{name} does not cite `steps, in part: {row['test']}`")
    cited = " ".join(row["why"] for row in rows)
    failures += [
        f"seam entry: {name} is cited by no row" for name in entries if name.startswith(SEAM_ENTRY_PREFIXES) and f"`{name}`" not in cited
    ]
    return failures


def map_failures(text: str, recorded: set[str], entries: list[str], defined: dict[str, set[str]], scenarios: set[str]) -> list[str]:
    """Every way the map `text` disagrees with the inventory, the `recorded` names (each recording's stem and each seam
    case as `<seam>:<id>`), the `##` headings of `NOT_RECORDED.md` (`entries`), the test functions `defined` in each
    `tests/scenario/*.py` (by path) and the registered `scenarios`; empty when none does."""
    sections = _sections(text)
    rows, failures = _rows(sections)
    no_test, more = _no_test(sections)
    return [
        *_findings(sections),
        *failures,
        *more,
        *_inventory(sections, rows),
        *_twice(rows),
        *_recordings(rows, no_test, recorded),
        *_carried(rows, defined),
        *_left(rows),
        *_not_recorded(rows, entries, scenarios),
        *_seam_entries(rows, entries),
    ]
```

- [ ] **Step 5: Run the tests to see the map fail its checks**

Run: `uv run pytest tests/scenario/test_test_map.py -q`
Expected: FAIL. `test_the_map_has_no_failures` lists, among others, `findings: the first ## heading is 'tests/e2e/test_production_wiring.py', not 'Findings'`, `missing test: tests/e2e/test_fake_claude.py: the section is missing` and `unmapped recording: launcher:...`; most mutation cases fail with `StopIteration` (the rows they edit do not exist yet); `test_the_inventory_counts` passes.

- [ ] **Step 6: Write the section generator**

Create `/tmp/unlit-map-gen/gen.py` (never committed). It prints the 14 new sections, rows in each pin file's order, by the rules of spec 4.4: the stand-in's tests `carried` (same name, or the eight renames with old and new name and why) or `left` (the two tier tests); the paid harness `left`; the launcher's tests by the case ids in `LAUNCHER` (taken from the "pin tests" column of the seam spec's table and checked against the recorded ids), the six `launcher:` entries `not recorded`, `test_an_empty_argv_never_reaches_run_direct` naming its two cases and citing its entry; the steps tests by `steps:<group>.<name>` when that case exists, `steps:<group>.<name>_*` when cases start with it, `steps:worktree.bad_arguments_*` for the one exception, the `steps:` entries `not recorded`, the in-part tests citing `steps, in part: <test>`, and `test_set_status_never_overwrites_a_terminal_card` split into four case rows; the reducers `left`. A cited entry's text is copied from `NOT_RECORDED.md`, joined onto one line.

```python
"""One-off: print the new sections of `TEST_MAP.md`, read from the pin, the seam recordings and `NOT_RECORDED.md`. Never committed."""

import ast
import json
import sys
from pathlib import Path

PIN = Path(sys.argv[1])
REPO = Path.cwd()
SCENARIO = REPO / "tests/scenario"

STEP_GROUPS = ["docs_commit", "integrate", "plan_check", "rollup", "stale_base", "verify", "worktree"]
NEW_FILES = [
    "tests/e2e/test_fake_claude.py",
    "tests/e2e/test_real_harness.py",
    "tests/e2e/test_real_harness_integrate.py",
    "tests/e2e/test_real_harness_milestone.py",
    "tests/e2e/test_real_harness_parallel.py",
    "tests/harness/test_launcher.py",
    *[f"tests/steps/test_{group}.py" for group in STEP_GROUPS],
    "tests/steps/test_reducers.py",
]

RENAMED = {
    "test_without_a_marker_the_review_passes_the_real_review_gate": (
        "test_without_a_marker_the_review_reports_a_clean_fully_tagged_branch",
        "renamed: `am`'s `review_gate` is replaced by the facts it checks (empty porcelain, `commit_count > 0`, every commit tagged)",
    ),
    "test_a_marker_naming_the_briefs_branch_makes_a_review_the_real_gate_blocks": (
        "test_a_marker_naming_the_briefs_branch_makes_the_review_report_a_dirty_tree",
        "renamed: `am`'s `review_gate` is replaced by the fact it blocks on (a non-empty porcelain)",
    ),
    "test_the_hold_names_are_pinned_and_are_the_conftest_twins": (
        "test_the_hold_names_are_pinned",
        "renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pins stay",
    ),
    "test_the_fakes_short_id_is_dags": (
        "test_the_fakes_short_id_is_the_first_eight_hex",
        "renamed: `am`'s `dag.short_id` is replaced by the eight-hex rule it applies",
    ),
    "test_the_implement_edits_marker_name_is_the_conftest_twin": (
        "test_the_implement_edits_marker_name_is_pinned",
        "renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pin stays",
    ),
    "test_the_resolver_keeps_both_sides_commits_and_the_real_gate_passes": (
        "test_the_resolver_keeps_both_sides_and_commits_a_finished_merge",
        "renamed: `am`'s `merge_completed_gate` is replaced by the facts it checks (no `MERGE_HEAD`, clean porcelain, no conflict markers)",
    ),
    "test_the_resolver_env_var_is_the_conftest_twin": (
        "test_the_resolver_env_var_is_pinned_with_its_mode",
        "renamed: its only assert was the comparison with `am`'s `tests/e2e/conftest.py`; it now pins `FAKE_CLAUDE_RESOLVER=refuse` to `resolver_mode()`",
    ),
    "test_the_pkill_marker_name_is_the_conftest_twin": (
        "test_the_pkill_marker_name_is_pinned",
        "renamed: the comparison with `am`'s `tests/e2e/conftest.py` goes, the literal pin stays",
    ),
}
TIER_TESTS = {
    "test_the_tier_set_here_is_the_root_conftests_tier_markers",
    "test_each_test_here_carries_exactly_the_tier_its_helpers_touch",
}
LAUNCHER = {
    "test_a_successful_command_reports_exit_zero_and_captures_stdout": ["direct_exit_zero_captures_stdout"],
    "test_stderr_is_merged_into_the_same_log": ["direct_stderr_is_merged_into_the_log"],
    "test_a_non_zero_exit_is_a_value_not_an_exception": ["direct_non_zero_exit_is_a_value"],
    "test_a_timeout_kills_the_child_and_returns_a_value": ["direct_timeout_keeps_the_partial_log"],
    "test_a_timeout_kills_the_processes_the_child_started": ["direct_timeout_kills_the_tree"],
    "test_the_timeout_kill_never_signals_the_managers_own_process_group": ["kill_tree_spares_the_own_group"],
    "test_the_child_runs_in_the_cwd_it_was_given": ["direct_runs_in_its_cwd"],
    "test_duration_is_positive_and_finite": ["direct_exit_zero_captures_stdout"],
    "test_a_missing_or_non_directory_cwd_is_refused": ["direct_missing_cwd_is_refused", "direct_file_cwd_is_refused"],
    "test_a_useless_timeout_is_refused": [
        "direct_zero_timeout_is_refused",
        "direct_negative_timeout_is_refused",
        "direct_nan_timeout_is_refused",
    ],
    "test_an_empty_argv_is_refused": ["direct_empty_argv_is_refused"],
    "test_a_missing_executable_propagates_rather_than_looking_like_an_exit": ["direct_missing_executable_raises"],
    "test_a_child_that_reads_stdin_gets_eof_instead_of_hanging": ["direct_stdin_is_at_eof"],
    "test_an_existing_log_from_a_previous_attempt_is_truncated": ["direct_old_log_is_truncated"],
    "test_get_launcher_direct_returns_the_direct_launcher": ["get_launcher_direct"],
    "test_the_unimplemented_modes_are_named_and_refuse": ["get_launcher_container_is_refused"],
    "test_an_unknown_launcher_name_raises_the_same_error_type": ["get_launcher_unknown_is_refused"],
    "test_on_spawn_is_called_once_with_the_live_process": ["direct_on_spawn_sees_the_live_process"],
    "test_passing_no_on_spawn_behaves_as_before": ["direct_no_on_spawn_is_plain"],
    "test_an_on_spawn_that_raises_kills_the_child_and_propagates": ["direct_raising_on_spawn_kills_the_child"],
    "test_wrap_argv_bwrap_is_the_design_form_then_the_argv": ["wrap_bwrap"],
    "test_wrap_argv_unshare_is_the_design_form_then_the_argv": ["wrap_unshare"],
    "test_wrap_argv_direct_is_an_equal_new_list": ["wrap_direct"],
    "test_wrap_argv_does_not_mutate_its_input": ["wrap_bwrap", "wrap_unshare", "wrap_direct"],
    "test_wrap_argv_passes_awkward_elements_through_one_for_one": ["wrap_awkward_*"],
    "test_wrap_argv_neither_uses_nor_validates_cwd": ["wrap_bwrap", "wrap_unshare", "wrap_direct"],
    "test_wrap_argv_refuses_an_empty_argv_for_every_mode": ["wrap_empty_argv_*"],
    "test_wrap_argv_refuses_container_as_the_seam_it_is": ["wrap_container_is_refused"],
    "test_wrap_argv_refuses_an_unknown_mode_naming_all_four": ["wrap_unknown_is_refused"],
    "test_the_outcome_argv_is_the_wrapped_argv": ["bwrap_exit_zero_captures_stdout", "unshare_exit_zero_captures_stdout"],
    "test_get_launcher_returns_each_implemented_mode": ["get_launcher_direct", "get_launcher_bwrap", "get_launcher_unshare"],
    "test_the_launchers_map_is_exactly_the_four_modes": ["launchers_map"],
    "test_an_empty_argv_never_reaches_run_direct": ["bwrap_empty_argv_is_refused", "unshare_empty_argv_is_refused"],
    "test_a_probe_that_exits_zero_means_available": ["probe_available_*"],
    "test_a_probe_that_exits_non_zero_names_the_argv_and_the_code": ["probe_non_zero_names_argv_and_code"],
    "test_a_probe_that_cannot_start_is_a_reason_not_an_exception": [
        "probe_missing_binary_is_a_reason",
        "probe_permission_denied_is_a_reason",
    ],
    "test_a_probe_that_times_out_is_a_reason": ["probe_timeout_is_a_reason"],
    "test_any_other_runner_error_propagates_and_is_not_cached": ["probe_other_error_propagates_uncached"],
    "test_a_probe_result_is_cached_per_process_including_a_failure": ["probe_caches_a_failure"],
    "test_only_the_isolating_modes_can_be_probed": ["probe_refuses_*"],
    "test_the_default_runner_returns_the_exit_code": ["default_runner_returns_the_exit_code"],
    "test_the_default_runner_lets_a_missing_binary_raise": ["default_runner_missing_binary_raises"],
    "test_auto_takes_bwrap_without_probing_unshare": ["auto_takes_bwrap"],
    "test_auto_falls_back_to_unshare_without_a_warning": ["auto_falls_back_to_unshare"],
    "test_auto_lands_on_direct_with_the_design_warning": ["auto_lands_on_direct_with_a_warning"],
    "test_none_is_direct_and_probes_nothing": ["none_probes_nothing"],
    "test_an_explicit_mode_that_cannot_start_raises_and_never_falls_back": [
        "explicit_bwrap_unavailable_raises",
        "explicit_unshare_unavailable_raises",
    ],
    "test_an_explicit_mode_that_starts_is_used_and_probes_only_itself": ["explicit_bwrap_available"],
    "test_an_unknown_isolation_request_is_refused": ["unknown_request_*"],
    "test_resolving_twice_probes_each_mode_once_in_total": ["resolve_twice_probes_once"],
    "test_a_probe_killed_by_a_signal_is_unavailable": ["probe_killed_by_a_signal"],
    "test_a_runner_that_mutates_its_argv_does_not_change_the_reason": ["probe_runner_mutating_argv"],
    "test_the_default_runner_runs_in_root_with_stdin_at_eof": ["default_runner_root_and_stdin_eof"],
    "test_the_default_runner_gives_up_on_a_hung_probe": ["default_runner_gives_up_on_a_hung_probe"],
    "test_the_default_runner_puts_the_probe_in_a_session_of_its_own": ["default_runner_own_session"],
}
HEADER = "| `am` test | Proof | Why |\n|---|---|---|"


def functions(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    return [node.name for node in tree.body if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")]


def entries():
    found, current = {}, None
    for line in (SCENARIO / "NOT_RECORDED.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            current = found.setdefault(line[3:], [])
        elif current is not None and line.strip():
            current.append(line.strip())
    return {name: " ".join(lines) for name, lines in found.items()}


def cases(seam):
    return [case["id"] for case in json.loads((SCENARIO / f"recordings/seams/{seam}.json").read_text(encoding="utf-8"))["cases"]]


def cell(ids, seam):
    return ", ".join(f"`{seam}:{case_id}`" for case_id in ids)


def row(test, proof, why):
    return f"| `{test}` | {proof} | {why} |"


def fake_claude_rows(names):
    carried = set(functions(SCENARIO / "test_fake_claude.py"))
    for name in names:
        if name in TIER_TESTS:
            yield row(name, "left", "it checks `am`'s marker-based test tiers; here a test's tier is its folder, checked by `xarch`'s `tiers` guard")
        elif name in RENAMED:
            new, why = RENAMED[name]
            yield row(name, "carried", f"`tests/scenario/test_fake_claude.py::{new}`, {why}")
        else:
            assert name in carried, name
            yield row(name, "carried", f"`tests/scenario/test_fake_claude.py::{name}`, the same test with no `agent_manager` call and no tier mark")


def launcher_rows(names, notes):
    for name in names:
        heading = f"launcher: {name}"
        if name == "test_an_empty_argv_never_reaches_run_direct":
            yield row(name, cell(LAUNCHER[name], "launcher"), f"the refusal is recorded; the rest is `{heading}`: {notes[heading]}")
        elif heading in notes:
            yield row(name, "not recorded", f"`{heading}`: {notes[heading]}")
        else:
            yield row(name, cell(LAUNCHER[name], "launcher"), "each case's `returned`, `raised` and `observed` hold what the test asserts of the same call")


def steps_rows(group, names, notes, recorded):
    for name in names:
        base = f"{group}.{name.removeprefix('test_')}"
        if group == "worktree" and name == "test_bad_arguments_raise_before_any_git_invocation":
            base_cell = "`steps:worktree.bad_arguments_*`"
        elif base in recorded:
            base_cell = f"`steps:{base}`"
        elif any(case_id.startswith(f"{base}_") for case_id in recorded):
            base_cell = f"`steps:{base}_*`"
        else:
            base_cell = None
        whole, in_part = f"steps: {name}", f"steps, in part: {name}"
        if name == "test_set_status_never_overwrites_a_terminal_card":
            for case in ["merged", "canceled", "archived"]:
                yield row(f"{name}[{case}]", f"`steps:{base}_{case}`", "the case's `returned` entries and `observed` hold what the test asserts")
            yield row(f"{name}[MERGED]", "not recorded", f"`steps: {name}[MERGED]`: {notes[f'steps: {name}[MERGED]']}")
        elif whole in notes:
            yield row(name, "not recorded", f"`{whole}`: {notes[whole]}")
        elif in_part in notes:
            assert base_cell is not None, name
            yield row(name, base_cell, f"recorded in part, `{in_part}`: {notes[in_part]}")
        else:
            assert base_cell is not None, name
            yield row(name, base_cell, "each case's `returned` entries and `observed` hold what the test asserts")


def sections():
    notes = entries()
    steps_recorded = set(cases("steps"))
    out = []
    for file in NEW_FILES:
        names = functions(PIN / file)
        if file == "tests/e2e/test_fake_claude.py":
            rows = list(fake_claude_rows(names))
        elif file.startswith("tests/e2e/test_real_harness"):
            rows = [row(name, "left", "the paid harness, left by the design (section 8)") for name in names]
        elif file == "tests/harness/test_launcher.py":
            rows = list(launcher_rows(names, notes))
        elif file == "tests/steps/test_reducers.py":
            rows = [row(name, "left", "the pure gates; carried and reshaped by milestone 1 (design l. 171)") for name in names]
        else:
            group = file.removeprefix("tests/steps/test_").removesuffix(".py")
            rows = list(steps_rows(group, names, notes, steps_recorded))
        out.append(f"## {file}\n\n{HEADER}\n" + "\n".join(rows) + "\n")
    return "\n".join(out)


print(sections())
```

- [ ] **Step 7: Write the new header and findings**

Create `/tmp/unlit-map-gen/head.md` with exactly this text. It replaces the map's first 15 lines (the title and the four header paragraphs): it names the four kinds of section, gives the 197 / 190 count, drops the sentence that the paid harness is left out without rows, and adds `## Findings` as the first `##` heading.

```markdown
# Test map

Each test of `am`'s own suite (the pin, `tests/` at `74cc2a0`) against what in this repository proves the same thing,
or why nothing does. One section per `am` file, its rows in the file's order; one row per test function, and one row
per case where the `am` test is a table and its cases are proved apart. The second column is one of:

- `` `<scenario>` ``: the scenario's recording, `recordings/<scenario>.json`; paths in the third column are into it.
- `` `launcher:<id>` `` or `` `steps:<id>` ``, several joined by `, `: these cases of the seam recording
  `recordings/seams/<seam>.json`; an id ending `_*` names every case whose id starts with the text before the `*`.
- `carried`: a test carried into this repository, named in the third column as `tests/scenario/<file>.py::<function>`.
- `left`: left by the design, not a gap; the third column says why (the paid harness, milestone 1, `am`'s own tier
  machinery).
- `not recorded`: it could not be recorded; the third column cites its `NOT_RECORDED.md` entry, or none for a hygiene
  test of `am`'s own process.

There are four kinds of section: the scenarios' (`tests/e2e/` and the three `tests/test_cli*.py` files), the
stand-in's and the paid harness's (`tests/e2e/test_fake_claude.py`, `tests/e2e/test_real_harness*.py`), the launcher
seam's (`tests/harness/test_launcher.py`) and the steps seam's (`tests/steps/`). `Findings` comes first; `Recordings
with no am test` comes last and lists each recording or seam case no row names.

`grep -c 'def test_'` over the pin's `tests/e2e/*.py` counts 197, but 7 of those lines are text inside string literals
(3 in `test_integrate.py`, 1 in `test_real_harness_integrate.py`, 1 in `test_real_harness_milestone.py`, 2 in
`test_real_harness_parallel.py`). `tests/e2e/` holds 190 test functions: 86 in the 18 scenario files, 99 in
`test_fake_claude.py` and 5 in the paid harness's four files. Every one of them has a row; the 7 strings have none.

The `tests/test_cli.py` section lists only that file's command-contract subset: the 108 tests that assert a `--help`
text, an exit 2 or a refusal envelope by its error type. The file's other 540 tests drive `am` in-process (factories
replaced, store rows planted, clocks injected) and are mapped by the engine milestone that carries the code they test.
`tests/test_cli_read_only.py` and `tests/test_cli_backup.py` are mapped in full. In these three sections a label such
as `unknown-card` names a command of the scenario by its entry in `observed.labels`; a label ending `-*` names the
commands `<label>-1`, `<label>-2`, ... one per row of the `am` test's table, in its order.

## Findings

What `am` does that no recording and no seam case here records. Each is a fact about `am`, with the pin tests that
show it and the entry or row that says why it is not recorded.

- The checkpoint walk and its count:
  `tests/e2e/test_production_wiring.py::test_the_run_went_through_the_pygents_walk` (`wiring_pygents_walk`), and the
  `Not recorded:` parts of the `test_a_killed_milestone_resumes_where_it_stopped` row
  (`tests/e2e/test_milestone_resume.py`) and the `test_two_lanes_overlap_in_implement_and_the_milestone_finishes` row
  (`tests/e2e/test_parallel_milestone.py`).
- `CheckpointMismatchError` when a resume meets a changed workflow digest or verify suite:
  `tests/e2e/test_milestone_resume.py::test_a_checkpoint_saved_under_another_task_refuses_the_resume_and_writes_nothing`
  (`resume_stale_checkpoint`) and, in `tests/test_cli.py`,
  `test_a_refused_task_resume_with_a_differing_verify_says_nothing_of_the_suite`,
  `test_a_refused_resume_with_a_differing_verify_leaves_the_record_unchanged`,
  `test_a_pygents_resume_across_a_workflow_change_is_an_envelope_at_exit_three` and
  `test_a_milestone_resume_across_a_workflow_change_is_exit_three_and_writes_nothing`
  (`contract_checkpoint_mismatch`).
- Exactly-once adoption of an implement attempt on resume:
  `tests/e2e/test_exactly_once.py::test_resume_after_implement_returns_adopts_it`; `exactly_once_adopt_implement`.
- `NotAcceptingError`, the finishing window in which a control request is refused:
  `tests/test_cli.py::test_a_request_to_a_run_whose_window_has_closed_is_refused` and
  `test_a_dead_lease_is_refused_as_dead_even_when_its_window_has_closed`; `contract_finishing_window`.
- The in-process fault paths, in `tests/test_cli.py`, all `contract_in_process_fault`: a failing parent lookup
  (`test_a_failing_parent_lookup_is_an_envelope_and_leaves_no_run_directory`), an `EngineError` escaping the walk
  (`test_an_engine_error_escaping_the_walk_reaches_the_operator`), a refused `status` closing its read connection
  (`test_status_error_paths_are_unchanged_and_close_the_snapshot`), a claim taken after the preflight
  (`test_a_claim_taken_after_the_preflight_is_refused_leaving_no_run_dir`), a lease lost mid-walk
  (`test_a_lease_lost_mid_walk_is_an_envelope_at_exit_3`), a `watch --follow` start-read failure
  (`test_watch_follow_start_read_failure_is_an_envelope`), a detached child's handled error
  (`test_the_detached_child_reports_a_handled_error_and_releases`), and a reset racing a live holder or a finishing
  run (`test_reset_is_refused_at_take_lease_when_a_live_holder_slips_past_the_check`,
  `test_reset_rereads_the_status_under_the_lease_and_never_overwrites_done`).
- The store schema, in `tests/test_cli_read_only.py`: a newer schema, `StoreSchemaError`
  (`test_runs_on_a_newer_machine_database_is_a_store_schema_error`), a null `store_id`
  (`test_runs_and_status_on_a_database_without_a_store_id_report_null_and_write_nothing`) and a missing project row
  (`test_status_run_without_repo_dir_reports_a_run_whose_project_row_is_missing`), all `contract_private_schema`; the
  refusal of an unmigrated machine (`test_every_store_command_refuses_an_unmigrated_machine_and_writes_nothing`,
  `test_status_run_without_repo_dir_refuses_an_unmigrated_machine`), `contract_legacy_store`.
- The refusal, at the command, of an isolation mode the host cannot start:
  `tests/test_cli.py::test_an_isolation_mode_this_host_cannot_start_is_refused_before_anything_is_written` and
  `test_a_resume_whose_recorded_mode_cannot_start_is_refused_and_writes_nothing`; `contract_isolation_host`. The
  launcher seam records `resolve_isolation` only.
- A card id that is not a UUID:
  `tests/test_cli.py::test_a_card_id_that_is_not_a_uuid_is_an_envelope_not_a_traceback`; `contract_non_uuid_card`.
- A story cycle: `tests/test_cli.py::test_a_story_cycle_from_the_board_is_an_envelope_naming_both_stories` and
  `test_a_story_cycle_in_the_census_is_named_as_a_trail_by_the_dag_check`; `contract_story_cycle`.
- A `~` in `--repo-dir`: the `~/a` case of
  `tests/test_cli_read_only.py::test_status_run_with_a_relative_or_home_repo_dir_stays_scoped`;
  `contract_home_repo_dir`.
- The legacy `cancelled` spelling of a run's status, refused by resume:
  `tests/test_cli.py::test_resume_refuses_run_canceled_in_either_spelling`; its row records the `canceled` spelling
  only.
- The seconds `am` sleeps in a usage-limit wait: the `Not recorded:` part of the
  `tests/e2e/test_production_wiring.py::test_a_usage_limit_hit_is_waited_out_and_the_same_phase_dispatches_again` row.
- That rebuilding a run from its events equals the stored projection, and that a replayed load equals a direct one:
  the `Not recorded:` part of the
  `tests/e2e/test_parallel_milestone.py::test_the_journal_of_a_two_lane_run_is_strictly_increasing_and_rebuilds_the_projection`
  row, and the "no command-level counterpart" part of the
  `tests/e2e/test_store_contention.py::test_two_am_processes_on_different_runs_keep_every_event_in_order` row.
- That every lane awaits one function on the run's one event loop:
  `tests/e2e/test_parallel_milestone.py::test_the_lanes_await_drive_subtask_async_on_the_runs_loop`;
  `parallel_lanes_await_async`.
- Waiting for, re-entering and timing out on the cross-process git and board locks, and the identity of those locks:
  in `tests/steps/test_worktree.py`, such as `test_worktree_add_waits_for_the_git_lock_of_another_process`,
  `test_a_git_lock_timeout_propagates_and_no_worktree_is_added` and `test_the_repository_lock_is_reentrant`; in
  `tests/steps/test_rollup.py`, such as `test_a_rollup_waits_for_another_process_holding_the_board_lock` and
  `test_a_board_lock_timeout_propagates_before_any_brd_call`. Their `steps:` and `steps, in part:` entries.
- The answers of concurrent rollups, which depend on scheduling:
  `tests/steps/test_rollup.py::test_concurrent_rollups_reach_done`; `steps: test_concurrent_rollups_reach_done`.
- The uppercase `MERGED` status, which the real `brd` refuses:
  `tests/steps/test_rollup.py::test_set_status_never_overwrites_a_terminal_card`;
  `steps: test_set_status_never_overwrites_a_terminal_card[MERGED]`.
- What else the `steps:` and `steps, in part:` entries leave out: private helpers and constants
  (`tests/steps/test_plan_check.py`, such as `test_the_marker_is_the_exact_literal_validate_writes`), a function's
  signature (`tests/steps/test_verify.py::test_run_suite_takes_explore_by_name_before_the_keyword_only_runner`), the
  runtime's argument binding (`test_the_engine_binds_the_real_explore_dump_into_the_run`), and each adaptation an
  `in part` entry names.
- What the `launcher:` entries leave out, in `tests/harness/test_launcher.py`: what the isolating launchers hand
  `run_direct` (`test_the_isolating_launchers_hand_run_direct_the_wrapped_argv`,
  `test_the_isolating_launchers_receive_the_bridge_spawn_hook`, `test_an_empty_argv_never_reaches_run_direct`), a probe
  with the default runner (`test_probe_without_a_runner_uses_the_default_runner`), a private alias
  (`test_kill_tree_is_public_and_the_old_name_is_an_alias`), and `am`'s own definitions and test marks
  (`test_every_launcher_literal_member_is_accounted_for`, `test_only_the_grandchild_kill_launcher_test_is_soak`).
- `am export`, which is not carried (design l. 44-45), so by design, not a gap: the two `tests/test_cli_read_only.py`
  rows citing `contract_not_carried`.
- The pure gates of `tests/steps/test_reducers.py`, all 100 tests: left to milestone 1, which carries and reshapes
  them (design l. 171). This is by design, not a gap.
```

- [ ] **Step 8: Write the closing section**

Create `/tmp/unlit-map-gen/tail.md` with exactly this text:

```markdown

## Recordings with no am test

| Recording | Why it is kept |
|---|---|
| `one_card_run` | the format-1 sample: `test_masking.py` and `test_recordings.py` read it for every mask and for the format, and it re-expresses no single `am` test |
| `launcher:bwrap_timeout_kills_the_tree` | traced to the design (l. 266), not to a pin test: a timeout under `bwrap` kills the whole process tree |
| `launcher:unshare_timeout_kills_the_tree` | traced to the design (l. 266), not to a pin test: a timeout under `unshare` kills the whole process tree |
```

- [ ] **Step 9: Write the assembler**

Create `/tmp/unlit-map-gen/assemble.py`. It keeps every existing section unchanged (from `## tests/e2e/test_production_wiring.py` to the end) and writes head, kept sections, new sections and tail, one blank line apart.

```python
"""One-off: rebuild `tests/scenario/TEST_MAP.md` from the new head, the kept sections, the generated ones and the tail."""

import sys
from pathlib import Path

gen = Path(sys.argv[1])
path = Path("tests/scenario/TEST_MAP.md")
text = path.read_text(encoding="utf-8")
kept = text[text.index("## tests/e2e/test_production_wiring.py\n") :].rstrip("\n")
head = (gen / "head.md").read_text(encoding="utf-8").rstrip("\n")
sections = (gen / "sections.md").read_text(encoding="utf-8").strip("\n")
tail = (gen / "tail.md").read_text(encoding="utf-8").strip("\n")
path.write_text(f"{head}\n\n{kept}\n\n{sections}\n\n{tail}\n", encoding="utf-8")
```

- [ ] **Step 10: Rebuild the map**

Run from the worktree root:

```bash
python3 /tmp/unlit-map-gen/gen.py /home/mtts/Code/agent-manager-pin > /tmp/unlit-map-gen/sections.md
grep -c '^| `test' /tmp/unlit-map-gen/sections.md
python3 /tmp/unlit-map-gen/assemble.py /tmp/unlit-map-gen
grep -n '^## ' tests/scenario/TEST_MAP.md | head -3
grep -n '^## ' tests/scenario/TEST_MAP.md | tail -3
```

Expected: `560` (557 tests, one of them split into 4 case rows); the first headings are `## Findings` then `## tests/e2e/test_production_wiring.py`; the last are `## tests/steps/test_worktree.py`, `## tests/steps/test_reducers.py`, `## Recordings with no am test`. `gen.py` raising `AssertionError` means a carried name or a step case is not where the spec says: stop and report it.

- [ ] **Step 11: Run the map tests to see them pass**

Run: `uv run pytest tests/scenario/test_test_map.py -q`
Expected: `20 passed`.

- [ ] **Step 12: See the old map checks fail on the new map**

Run: `uv run pytest tests/scenario/test_recordings.py -q`
Expected: FAIL in `test_every_test_left_unrecorded_has_a_reason_and_an_entry`: the old `MAP_ROW` now also reads the seam sections' `not recorded` rows, which are not in `UNRECORDED`. Its successor, F8 in `map_failures`, reads only the scenario sections.

- [ ] **Step 13: Write the retire script**

Create `/tmp/unlit-map-gen/retire.py`. It removes from `test_recordings.py` the `TEST_MAP` constant, `MAP_ROW`, `_map_sections` and the three map tests (`test_the_map_has_a_row_for_every_am_test_in_its_order`, `test_every_scenario_the_map_names_is_recorded_and_every_recording_is_mapped`, `test_every_test_left_unrecorded_has_a_reason_and_an_entry`), and the `pin_inventory` import only they used. `NOT_RECORDED`, `SCENARIOS` and `test_not_recorded_names_each_entry_once` stay.

```python
"""One-off: remove the map checks `test_test_map.py` replaces from `tests/scenario/test_recordings.py`."""

from pathlib import Path

path = Path("tests/scenario/test_recordings.py")
text = path.read_text(encoding="utf-8")


def drop(text, start, end):
    i, j = text.index(start), text.index(end)
    return text[:i] + text[j:]


text = drop(text, 'TEST_MAP = RECORDINGS_DIR.parent / "TEST_MAP.md"', "MAP_ROW = re.compile(")
text = drop(text, "MAP_ROW = re.compile(", "RAW_VALUES = [")
text = drop(text, "def _map_sections():", "LANE_RECORDINGS = (")
text = text.replace("from tests.scenario.pin_inventory import AM_TESTS, CONTRACT_TESTS, SEAM_ENTRY_PREFIXES, UNRECORDED\n", "")
path.write_text(text, encoding="utf-8")
```

- [ ] **Step 14: Retire the old checks and run the suite**

Run:

```bash
python3 /tmp/unlit-map-gen/retire.py
grep -n 'TEST_MAP\|MAP_ROW\|_map_sections\|pin_inventory' tests/scenario/test_recordings.py
uv run ruff check
uv run pytest tests/scenario -q
```

Expected: `grep` prints nothing; `All checks passed!`; `2226 passed` (2210, minus the 3 retired, plus 19 new), no skip.

- [ ] **Step 15: Run the architecture check**

Run: `uv run xarch check --strict`
Expected: `OK: no violations`.

- [ ] **Step 16: Commit**

```bash
git add tests/scenario/map_checks.py tests/scenario/test_test_map.py tests/scenario/TEST_MAP.md tests/scenario/test_recordings.py
git commit -m "test: the test map lists every pin test once, checked by map_failures

TEST_MAP.md opens with the findings, maps test_fake_claude.py, the paid
harness, test_launcher.py and tests/steps/ (560 rows) and closes with the
recordings no am test names. map_checks.map_failures checks the map
against the literal inventory, the recordings and NOT_RECORDED.md and
replaces the three map tests of test_recordings.py. Nothing was recorded.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 3: The recording guide

**Files:**
- Modify: `tests/scenario/README.md` (by `/tmp/unlit-map-gen/readme.py`)
- Test: `tests/scenario/test_docs.py` (new)

**Interfaces:**
- Consumes: the README's current text: the `TEST_MAP.md` bullet of the file list, `## Running the tests`, `## Recording`, the masking sentence that ends `## The format`, and `## The test map` up to `## The brd shim`.
- Produces: `tests/scenario/test_docs.py` with `SCENARIO_DIR`, `README` and `test_the_readme_has_its_sections` (Task 4 replaces the file with a superset).

- [ ] **Step 1: Confirm where the test goes**

Run: `uv run xarch where tests/scenario/test_docs.py`
Expected: `kind: test, scenario tier`, `test code: from tests/scenario/ only`.

- [ ] **Step 2: Write the failing test**

Create `tests/scenario/test_docs.py`:

```python
"""The scenario folder's documents and the CI job that runs it, read as text."""

from pathlib import Path

SCENARIO_DIR = Path(__file__).parent
"""The folder of the scenario tests and their README."""

README = SCENARIO_DIR / "README.md"
"""The scenario folder's README."""


def test_the_readme_has_its_sections():
    text = README.read_text(encoding="utf-8")
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]

    assert [
        name
        for name in ("Running the tests", "Recording", "Recording twice", "Changing a recording", "The test map")
        if name not in headings
    ] == []
    assert [words for words in ("UNLIT_PIN_AM", "git diff --exit-code", "pull request", "scenario` job", "brd") if words not in text] == []
```

- [ ] **Step 3: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_docs.py -q`
Expected: FAIL, the first assertion lists `['Recording twice', 'Changing a recording']`.

- [ ] **Step 4: Write the README script**

Create `/tmp/unlit-map-gen/readme.py`. Each `rep` replaces one passage that must occur exactly once; the test map section is replaced from `## The test map` up to `## The brd shim`. It adds the tools and the CI job to `## Running the tests`; gives the seam recorder's command beside the scenario recorder's and the exact refusal without `UNLIT_PIN_AM`; moves the two-pass text into a new `## Recording twice` with how to check a recording by hand; replaces the one sentence on changes with `## Changing a recording` and adds `## one_card_run`; rewrites `## The test map` into the rules of the map and its checks; and lists `pin_inventory.py` and `map_checks.py` among the files. `## Masking` and its masks table are untouched (`test_masking.py::test_the_readme_lists_every_mask` reads them).

````python
"""One-off: apply this card's edits to `tests/scenario/README.md`, each old text found exactly once. Never committed."""
from pathlib import Path
p = Path("tests/scenario/README.md"); s = p.read_text()

def rep(old, new):
    global s
    assert s.count(old) == 1, old[:60]
    s = s.replace(old, new)

rep('''They need no `am` and no `UNLIT_PIN_AM`, and they never skip. They check every committed recording without running
`am`.
''', '''They need no `am` and no `UNLIT_PIN_AM`, and they never skip. They check every committed recording without running
`am`. They need `git`, `brd` (v0.1.0: `uv tool install git+https://github.com/paulomtts/brd@v0.1.0`) and `uv` on
`PATH`. Every test runs git with a private global config (`conftest.py`), so the host's own git identity is never
needed. CI runs them as the `scenario` job of `.github/workflows/ci.yml`, beside the `check` job and independent of it:
it installs `brd`, sets no `UNLIT_PIN_AM` and installs no `am`. A milestone lands only when both jobs pass.
''')
rep('''`UNLIT_PIN_AM` must name a clean git checkout of `am` at commit `74cc2a0`. When it is unset, names another folder,
or the checkout is dirty or at another commit, the command fails with exit 1 and says why. It never skips. With no
names it records every scenario; an unknown name fails with exit 2.

Each scenario runs twice, each time in a fresh temporary sandbox, which is removed afterwards. `am` runs as
`uv run --project $UNLIT_PIN_AM am ...` with the sandbox's data folders, so the maintainer's own `am` and boards are
never read or written. Both passes are masked (see Masking), and the recording is written only when both pass their
checks and their masked texts are identical. A failing pass, or two passes that differ, is reported as
`<name>: <reason>` with exit 1 (a difference as `the two passes differ` and the first lines of their diff), and the
old recording is left untouched.

The command never edits the pin checkout. Do not install `am` with `uv tool install` for it.
''', '''```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder [SEAM ...]
```

The first command records scenarios, the second seam recordings (see Seam recordings). `UNLIT_PIN_AM` must name a
clean git checkout of `am` at commit `74cc2a0`. When it is unset, the command prints `UNLIT_PIN_AM is not set; record
with: ...`, exits 1 and writes nothing; when it names another folder, or the checkout is dirty or at another commit, it
fails with exit 1 and says why. It never skips. With no names it records every scenario; an unknown name fails with
exit 2.

Recording needs the tools the tests need (`git`, `brd` v0.1.0, `uv`), the pin, and for the launcher seam's isolated
cases `bwrap` and `unshare` that run on the host. `am` runs as `uv run --project $UNLIT_PIN_AM am ...` in temporary
sandboxes with their own data folders, so the maintainer's own `am` and boards are never read or written. The command
never edits the pin checkout. Do not install `am` with `uv tool install` for it.

## Recording twice

Every recording run already makes two passes. Each scenario runs twice, each time in a fresh temporary sandbox, which
is removed afterwards. Both passes are masked (see Masking), and the recording is written only when both pass their
checks and their masked texts are identical. A failing pass, or two passes that differ, is reported as
`<name>: <reason>` with exit 1 (a difference as `the two passes differ` and the first lines of their diff), and the
old recording is left untouched. A seam recording is made the same way.

To check a committed recording by hand, run the record command again for its name and confirm that
`git diff --exit-code tests/scenario/recordings/` is clean. A difference means a mask is missing, not that the
recording should be replaced: add a named mask for the value that moved (see Masking), never widen an existing one,
and record again.
''')
rep('''Recordings are masked: they hold placeholders, not `am`'s ids, timestamps, temporary paths, pids or host names. After
milestone 0 a recording changes only by a pull request that says why.
''', '''Recordings are masked: they hold placeholders, not `am`'s ids, timestamps, temporary paths, pids or host names. How
a recording may change is in Changing a recording.

## Changing a recording

The recordings under `recordings/` and `recordings/seams/` are committed. After milestone 0 lands, a recording changes
only in a pull request that says why, landed by the maintainer. The same pull request updates `TEST_MAP.md` and, when
a scenario stops passing against `am`, `NOT_RECORDED.md`. No replay milestone edits a recording to make itself pass:
the recording is what `am` does, and the code under test is what changes.

## one_card_run

`one_card_run` is the format-1 sample: one card driven to done. `test_masking.py` and `test_recordings.py` read it for
every mask and for the format. It re-expresses no single `am` test, so the test map lists it under
`Recordings with no am test`.
''')
start = s.index("## The test map\n"); end = s.index("## The brd shim\n")
s = s[:start] + '''## The test map

`TEST_MAP.md` lists every test of the pin's `tests/e2e/`, `tests/harness/test_launcher.py` and `tests/steps/`, and the
command-contract subset of its `tests/test_cli.py` with all of `tests/test_cli_read_only.py` and
`tests/test_cli_backup.py`, each exactly once, against what in this repository proves the same thing. It opens with
`## Findings`, one bullet per behaviour of `am` that no recording and no seam case records. Then comes one section per
`am` file, `## <pin path>`, its rows in the file's order: `` | `<test>[<case>]` | <proof> | <why> | ``, `[<case>]`
only when the row is one case of a table test. The proof is one of:

| Proof | Means |
|---|---|
| `` `<scenario>` `` | the recording `recordings/<scenario>.json` proves it |
| `` `launcher:<id>` `` or `` `steps:<id>` ``, several joined by `, ` | these cases of `recordings/seams/<seam>.json` prove it; an id ending `_*` names every case whose id starts with the text before the `*` |
| `carried` | a carried test of this repository proves it; the third cell names it as `` `tests/scenario/<file>.py::<function>` `` |
| `left` | left by the design, not a gap: the paid harness, the pure gates milestone 1 carries, `am`'s own tier machinery; the third cell says which |
| `not recorded` | it could not be recorded; the third cell cites its `NOT_RECORDED.md` entry, or none for a hygiene test of `am`'s own process |

The last section, `## Recordings with no am test`, is a table `| Recording | Why it is kept |` of each recording or
seam case no row names: `one_card_run` and the seam cases traced to the design rather than to a pin test.

`test_test_map.py` checks the map with `map_checks.map_failures`, a pure function of the map's text, the recorded
names, the headings of `NOT_RECORDED.md`, the functions each `tests/scenario/*.py` defines and the registered
scenarios. It fails when `## Findings` is missing or not first; when a section's tests are not exactly its inventory
list, in order; when a test or case has two rows; when a recording or seam case is named by no row and not listed in
the last section, or a row names one that does not exist; when a `carried` row's function is not defined; when a
`left` row gives no reason; when a `not recorded` row does not cite exactly its entry; and when a row does not match the
row grammar. A malformed row is never skipped.

The inventory, `pin_inventory.py`, is a literal: the pin's test names by file in each file's order, written out
because `am` is absent at test time. It also holds `UNRECORDED` (each scenario-section `not recorded` row with the
entry it cites) and the seam entries (`LAUNCHER_NOT_RECORDED`, `STEPS_NOT_RECORDED`, `STEPS_IN_PART`). A test added to
the pin's files after `74cc2a0` is a new pin, not an edit to this list. Cards 03.0.2.1 to 03.0.4.1 built the map in
that order; their history is in git.

''' + s[end:]
rep('''- `TEST_MAP.md`: each re-expressed `am` test against the scenario that proves it (see The test map).
''', '''- `TEST_MAP.md`: each test of the pin's files the map covers against what proves it, with the findings first (see The
  test map).
- `pin_inventory.py`: the pin's test names the map lists, as literals, and the `NOT_RECORDED.md` names its rows cite.
- `map_checks.py`: the checks of the map (`map_failures`).
''')
p.write_text(s)
````

- [ ] **Step 5: Apply it and look at the headings**

Run:

```bash
python3 /tmp/unlit-map-gen/readme.py
grep -n '^## ' tests/scenario/README.md | head -9
```

Expected: `## Running the tests`, `## Recording`, `## Recording twice`, `## The format`, `## Changing a recording`, `## one_card_run`, `## Seam recordings`, `## Masking`, `## \`as_unlit\`` in that order.

- [ ] **Step 6: Run the test to see it pass, with the mask list test**

Run: `uv run pytest tests/scenario/test_docs.py tests/scenario/test_masking.py -q`
Expected: all pass (`test_the_readme_has_its_sections` and `test_the_readme_lists_every_mask` among them).

- [ ] **Step 7: Run ruff and the architecture check**

Run: `uv run ruff check && uv run xarch check --strict`
Expected: `All checks passed!` and `OK: no violations`.

- [ ] **Step 8: Commit**

```bash
git add tests/scenario/README.md tests/scenario/test_docs.py
git commit -m "docs: how to record twice, how a recording may change, and the test map's rules

Nothing was recorded.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

### Task 4: The scenario job in CI, and the gates

**Files:**
- Modify: `.github/workflows/ci.yml` (a second job, `scenario`, appended after `check`)
- Modify: `tests/scenario/test_docs.py` (whole file replaced: adds `CI`, `_job` and `test_the_ci_runs_the_scenarios_without_am`)

**Interfaces:**
- Consumes: `tests/scenario/test_docs.py` from Task 3 (`SCENARIO_DIR`, `README`, `test_the_readme_has_its_sections`, kept unchanged).
- Produces: the CI job `scenario`; nothing later depends on it.

- [ ] **Step 1: Write the failing test**

Replace the whole of `tests/scenario/test_docs.py` with:

```python
"""The scenario folder's documents and the CI job that runs it, read as text."""

import re
from pathlib import Path

SCENARIO_DIR = Path(__file__).parent
"""The folder of the scenario tests and their README."""

CI = SCENARIO_DIR.parents[1] / ".github" / "workflows" / "ci.yml"
"""The repository's CI workflow."""

README = SCENARIO_DIR / "README.md"
"""The scenario folder's README."""


def _job(text, name):
    lines = text.splitlines()
    start = lines.index(f"  {name}:")
    end = next((index for index in range(start + 1, len(lines)) if re.match(r"^  \S", lines[index])), len(lines))
    return lines[start + 1 : end]


def test_the_ci_runs_the_scenarios_without_am():
    text = CI.read_text(encoding="utf-8")
    job = _job(text, "scenario")

    assert [line.strip() for line in job if line.strip().startswith("- run: uv run pytest tests/scenario")] == [
        "- run: uv run pytest tests/scenario -q"
    ]
    assert "      - run: uv tool install git+https://github.com/paulomtts/brd@v0.1.0" in job
    assert "    runs-on: ubuntu-latest" in job
    assert [line for line in job if line.strip().startswith("needs:")] == []
    assert [word for word in ("UNLIT_PIN_AM", "agent-manager") if word in text] == []
    assert [line for line in text.splitlines() if line.lstrip().startswith("#")] == []


def test_the_readme_has_its_sections():
    text = README.read_text(encoding="utf-8")
    headings = [line[3:] for line in text.splitlines() if line.startswith("## ")]

    assert [
        name
        for name in ("Running the tests", "Recording", "Recording twice", "Changing a recording", "The test map")
        if name not in headings
    ] == []
    assert [words for words in ("UNLIT_PIN_AM", "git diff --exit-code", "pull request", "scenario` job", "brd") if words not in text] == []
```

- [ ] **Step 2: Run it to see it fail**

Run: `uv run pytest tests/scenario/test_docs.py -q`
Expected: FAIL in `test_the_ci_runs_the_scenarios_without_am` with `ValueError: '  scenario:' is not in list`.

- [ ] **Step 3: Add the job**

Append exactly this to the end of `.github/workflows/ci.yml` (the file ends with `          test "$code" -eq 1` and a newline; the block starts with a blank line, and `scenario:` is indented two spaces like `check:`):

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
      - run: uv run pytest tests/scenario -q
```

- [ ] **Step 4: Run the test to see it pass**

Run: `uv run pytest tests/scenario/test_docs.py -q`
Expected: `2 passed`.

- [ ] **Step 5: Confirm the recorders still refuse without the pin**

Run from the worktree root (this records nothing; it only confirms the refusal the README now documents):

```bash
env -u UNLIT_PIN_AM uv run python -m tests.scenario.recorder one_card_run; echo "exit $?"
env -u UNLIT_PIN_AM uv run python -m tests.scenario.seam_recorder launcher; echo "exit $?"
git status --short tests/scenario/recordings
```

Expected: `UNLIT_PIN_AM is not set; record with: UNLIT_PIN_AM=<a clean checkout of am at 74cc2a0> uv run python -m tests.scenario.recorder [SCENARIO ...]` then `exit 1`; the same for `tests.scenario.seam_recorder [SEAM ...]` then `exit 1`; `git status` prints nothing (no recording changed).

- [ ] **Step 6: Run every gate**

Run:

```bash
uv run ruff check
uv run xarch check --strict
uv run pytest -q
env -u UNLIT_PIN_AM uv run pytest tests/scenario -q -rs
```

Expected: `All checks passed!`; `OK: no violations`; `uv run pytest -q` passes as before (it does not collect `tests/scenario`); the scenario run gives `2228 passed` (2226 plus the two `test_docs.py` tests), with no `skipped` and no `xfailed` in the summary.

- [ ] **Step 7: Check the job sits beside `check`**

Run: `git diff --check .github/workflows/ci.yml && grep -n '^  check:$\|^  scenario:$' .github/workflows/ci.yml`
Expected: no whitespace error from `git diff --check`; the two job headers, `  check:` at line 11 and `  scenario:` at line 35.

- [ ] **Step 8: Commit**

```bash
git add .github/workflows/ci.yml tests/scenario/test_docs.py
git commit -m "ci: run the scenario tests as their own job, without am

The scenario job installs brd v0.1.0 and runs uv run pytest tests/scenario -q,
independent of the check job; it sets no UNLIT_PIN_AM and installs no am.

Nothing was recorded: no scenario or seam case was added. The recorder and
the seam recorder were run only to confirm they refuse, with exit 1, when
UNLIT_PIN_AM is unset.

Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>"
```

---

## Self-review against the spec

| Spec | Where |
|---|---|
| 1, every inherited constraint | Global Constraints; Task 4 Step 5-6 |
| 2.1 / 4.1 findings first, the listed bullets, no rows | Task 2 Step 7 (`head.md`), check F1, mutation `F1-no-findings-section` |
| 4.2 header: four kinds, 197 / 190, no "left out" sentence | Task 2 Step 7 |
| 4.3 row grammar, five cell forms | `ROW` in `map_checks.py`, Task 2 Step 4; README table, Task 3 |
| 4.4.1 fake_claude 89 / 8 / 2 | `gen.py` `fake_claude_rows`, `RENAMED`, `TIER_TESTS` (Task 2 Step 6); F6 |
| 4.4.2 paid harness 5 rows `left`, keyed by `(file, test)` | `gen.py`; rows are keyed by file in `_twice` and `_inventory` |
| 4.4.3 launcher 61 rows, 6 `not recorded`, empty-argv half, l. 585 | `gen.py` `LAUNCHER`, `launcher_rows` (one departure, listed) |
| 4.4.4 steps 292 rows, `_*`, worktree exception, 17 entries, `[MERGED]` split, 24 in-part | `gen.py` `steps_rows`; F9 |
| 4.4.5 reducers 100 `left` | `gen.py` |
| 4.5 recordings with no am test | `tail.md`; F4, F5 |
| 5 checks moved, shared names in `pin_inventory.py`, pure function, F1-F10, counts | Tasks 1-2 |
| 6 README items 1-7 | Task 3 (`readme.py`) |
| 7 CI job | Task 4 Step 3; `test_the_ci_runs_the_scenarios_without_am` |
| 8 error paths | Task 4 Step 5 (refusal), Task 2 mutations (map edits), F4 mutation (new case) |
| 9 tests | `test_test_map.py` (3 tests, 18 mutation cases), `test_docs.py` (2 tests), existing tests kept |
| 10 gates and commit message | Task 4 Steps 6 and 8 |

<!-- task-pipeline: validated -->
