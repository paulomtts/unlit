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
