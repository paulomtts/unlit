# 03.0.2.4 scenario: integrate (spec)

Card `83c4dbcb`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `43705f0`, after card `f72addf9` (the board
form, the `claim-holder` mask, the `brd` shim, the board and comments families).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous specs: `03-0-2-2-scenario-9b5b2c33.md` (*milestone spec*: the lane form, `milestone_args`, the milestone
families) and `03-0-2-3-scenario-board-f72addf9.md` (*board spec*).
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` test file this
card re-expresses is the pin's `tests/e2e/test_integrate.py`, cited as *integrate*; its board is the pin's
`tests/e2e/conftest.py` `two_story_board` (l. 482-513) and its command `run_milestone_cli` (l. 549-584), cited as
*conftest*.

## Intent

Every test of *integrate* (3 test functions, l. 209-342) gets one row in `tests/scenario/TEST_MAP.md`: the
command-level scenario whose recording proves the same thing. All three are recorded against the pin, in one new
family `integrate_*`, and checked without `am` by `uv run pytest tests/scenario -q`. Nothing is expected in
`NOT_RECORDED.md`; a case that turns out not to pass against `am` goes there with its reason (B6), never forced.

Integrate is `am`'s last step of a clean milestone run: it merges every story tip, in census order, into
`<prefix>-integrate` with `--no-ff`, dispatches a resolver agent only on a textual conflict, and runs one final
verification of the merged branch. The three cases pin its three outcomes: a clean merge with no resolver, a conflict
resolved and verified, and a clean merge whose suite is red, escalated at `integrate`.

The harness needs no new form and no new mask. It needs:

1. **One driving change**: `drive.milestone_args` learns to replace the `--verify` list (B1), because the red case
   runs a suite of its own (*integrate* l. 316, *conftest* l. 574-576).
2. **One family module**, `tests/scenario/integrate.py`, with its case table, checks and three recordings (B2-B5),
   each recorded in the lane form, since stories A and B run at once under `am`'s default four slots.

## Inherited constraints

Everything in the milestone spec's and the board spec's "Inherited constraints" tables holds unchanged. The rows that
shape this card:

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` runs only as `uv run --project <UNLIT_PIN_AM> am ...` | design l. 170; card |
| A recording holds the commands with envelope and exit code, the run's events in order, final statuses down to attempts, board changes, git changes (branches created, what was merged where), and the read commands' output at the end | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; the same scenario recorded twice gives identical recordings | design l. 221-224 |
| Masks are named and narrow; a recording never hides a difference behind a placeholder | design l. 267; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason | design l. 228-229; card |
| Recordings are committed and change only by a pull request that says why | design l. 230-231 |
| Every `am` and `brd` call runs in the sandbox's data folders; never the real runs, board or this repository's git | design l. 232-233; card |
| Board changes are recorded as board state | design l. 235-237 |
| The format and the layout under `tests/` are the builder's call | design l. 239-240 |
| The test map: each `am` test against the scenario that proves it, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191 |
| The paid harness (`test_real_harness*.py`, here `test_real_harness_integrate.py`) is left out | design l. 210; card |
| Everything under `tests/scenario/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; recording is started by the documented command; `UNLIT_PIN_AM` missing fails recording with a clear message | card |
| Where the order between parallel workers is not fixed in `am`, record it in a form that does not depend on it, say how in the README, and do not hide a real difference | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; never loosen the profile, a guard or a gate | card; `AGENTS.md` |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started and recorded | run brief, "Process safety" |

## Files

`uv run xarch where tests/scenario/integrate.py` gives kind `support`, scenario tier, test code from `tests/scenario/`
only; `test_integrate.py` is kind `test`, same tier. Run it again for each file before creating it.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/drive.py` | modified | `milestone_args` gains `verify` (B1); nothing else changes |
| `tests/scenario/integrate.py` | new | the `integrate_*` family: sources, seeding, the suite probe, checks, scenarios, `CASES`, `SCENARIOS`, `CHECKS` (B2-B5) |
| `tests/scenario/recorder.py` | modified | `SCENARIOS` and `CHECKS` gain `integrate.SCENARIOS` / `integrate.CHECKS`, after `board_comments` (B7) |
| `tests/scenario/test_drive.py` | modified | the `milestone_args` rows (Tests) |
| `tests/scenario/test_integrate.py` | new | the family without `am` (Tests) |
| `tests/scenario/test_recorder.py` | modified | `test_every_scenario_is_registered_in_order_with_its_check` pins the order: `integrate.CASES` joins its families, after `board_comments.CASES` |
| `tests/scenario/test_recordings.py` | modified | `AM_TESTS` gains *integrate*; `LANE_RECORDINGS` gains the three names; the `AM_TESTS` docstring says cards 03.0.2.1 to 03.0.2.4 |
| `tests/scenario/recordings/integrate_clean.json`, `integrate_conflict_resolved.json`, `integrate_red_suite.json` | new | written only by the record command |
| `tests/scenario/TEST_MAP.md`, `tests/scenario/README.md` | modified | B6, README |

`fake_claude.py`, `lanes.py`, `masking.py`, `recording.py`, `sandbox.py` and `milestone_run.py` do not change. The
stand-in already writes the implement-edits marker's files (`fake_claude.implement_edits`, l. 735) and resolves a
conflict by keeping both sides (`keep_both_sides`, l. 772; `check_merge_head`, l. 836). No existing recording is
re-recorded.

## Behaviour

### B1. `drive.milestone_args` takes the verify list

`milestone_args(sandbox, milestone, *options, verify=(VERIFY,))`: `verify` is keyword-only, a sequence of command
strings; the argv carries one `--verify <command>` per item, in order, where `--verify VERIFY` stands today, followed
by `options`. Called without `verify`, the argv is exactly what it is today, so every existing caller and recording is
unchanged. An empty `verify` raises `RecordingError("milestone_args needs at least one verify command")`: `am` refuses a
run with no verification unless told otherwise, and no case here wants that.

### B2. Shared setup of the family (`integrate.py`)

**Board.** Each case builds the two-story board with `milestone_run.build_two_story_board` (union attribute, then
milestone, A, B, a1, b1, as *conftest* l. 482-513). Stories A and B are independent, so both are in the first level
and Integrate merges A's tip, then B's (census order).

**Seeding** (*integrate* l. 156-162). `seed(sandbox, files) -> str` writes each `{relative path: content}` under the
sandbox root, runs `git add -A` and `git commit -m "seed the scenario's base files"` in the root, and returns `main`'s
new tip. Seeding happens after the board is built and before the `before` board and git snapshot is taken, so
`git.before` already holds the seed commit and "`main` unmoved" compares against it.

**Implement edits** (*integrate* l. 165-171). `write_edits(sandbox, cards, edits)` writes
`<root>/.git/<fake_claude.IMPLEMENT_EDITS_MARKER>` as JSON: for each story name (`"A"`, `"B"`) in `edits`, the key is
`milestone_run.planned_branch(cards, TWO_STORY_SLUGS, <its subtask>)` (a1 for A, b1 for B) and the value is that
story's `{path: content}`. The marker stays in place for the whole run.

**The suite and its command.** The red case's repository carries its own suite, `check.py`, with `CHECK_SOURCE`
copied byte for byte from *integrate* l. 66-98 (it is file content held in a string, so the repo's "no `#` comments"
rule does not reach into it; it holds none anyway). `CALC_SOURCE`, `TEST_CALC_SOURCE`, `RENAMED_CALC_SOURCE`,
`RENAMED_TEST_SOURCE` and `EXTRA_TEST_SOURCE` are copied byte for byte from l. 35-63. The verify command is
`CHECK_COMMAND = "python3 -B check.py"`, not `am`'s `shlex.join([sys.executable, ...])` (l. 102): `sys.executable` is a
machine path that would reach the argv, the `run_upsert` config and the escalation detail. `am` splits it with `shlex`
and runs it without a shell in the worktree. The `python3` found need not be the same file for `am` and for the probe
below (`uv run --project <pin>` puts the pin's `.venv/bin` first on `am`'s `PATH`; the probe uses the sandbox's
`PATH`); `check.py` is stdlib-only and the lines a check reads do not depend on which one runs.

**The suite probe.** `suite(env, cwd) -> dict` runs `python3 -B check.py` in `cwd` with the sandbox env (timeout
`drive.AM_TIMEOUT`) and returns `{"exit_code": int, "stdout": <last non-empty stdout line or "">, "stderr": <last
non-empty stderr line or "">}`. It never raises on a non-zero exit; a missing `check.py` is an ordinary non-zero
result that the check then rejects. A `python3` that cannot be started, or a timeout, raises `RecordingError`.

**Merge state.** `merge_in_progress(env, worktree) -> bool`: `git rev-parse --git-path MERGE_HEAD` in the worktree
(relative paths resolved against the worktree), then whether that file exists. Not `rev-parse --verify`, whose
non-zero exit `sandbox.git` turns into an error.

**Base untouched** (*integrate* l. 187-192), kept by every case: `main` unmoved (`milestone_run.main_unmoved`); the
root worktree, `git.after.worktrees[0]`, on branch `main`; `observed.remotes`, the lines of `git remote`, is `[]`;
`observed.remote_refs`, the lines of `git for-each-ref refs/remotes`, is `[]`.

**Running.** Each case runs one `am run --milestone` built by `milestone_args(sandbox, cards["milestone"])` (or with
`verify=(CHECK_COMMAND,)`), without `--max-concurrent`, exactly the argv shape of *conftest* l. 563-576. Then the body
is read as the milestone families read it: `milestone_run.sides`, `recorded_runs(..., logs=False)`, `listing` from
`am runs --repo-dir`, `observed.launches` from `drive.launches_by_card`.

**Order.** With four slots A's and B's lanes interleave differently on every pass, so every case is recorded in the
lane form: `lanes.lane_form(body, [cards["A"], cards["B"]])`, `observed.properties` from
`milestone_run.run_properties(runs, blockers)`, and its check includes `lane_order_failures` and
`properties_failures`. `blockers` is `{}`, except in the conflict case (B4). The merge order A then B is fixed by `am`
and is not touched by the lane form: it is in `data.integrated.merged` and in the graph-ordered log of `m3-integrate`.
`--max-concurrent 1` is not used: it would change what is recorded.

Each scenario ends in `milestone_run.checked(lane_form(body, ...), <case>_failures)`, so it raises `RecordingError` on
the first failure and is recorded only when it passes.

### B3. `integrate_clean` (*integrate* l. 209-245)

Setup: no seed. Edits: A writes `a.txt` = `"written by story A\n"`, B writes `b.txt` = `"written by story B\n"`.
Command: `milestone_args(sandbox, cards["milestone"])`.

`observed` holds, besides `launches`, `properties`, `remotes`, `remote_refs`: `files`, the content of `a.txt` and
`b.txt` on `m3-integrate` (`git show m3-integrate:<path>` in the root), and `merge_in_progress` for the integration
worktree.

The check, one failure per clause:

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 0, envelope ok, `data.done` true, no `escalated` key |
| integrated | `data.integrated` equals `{"branch": "m3-integrate", "worktree": worktree_of(git.after, "m3-integrate"), "merged": [A, B], "resolved": []}` |
| files | `observed.files` is `{"a.txt": "written by story A\n", "b.txt": "written by story B\n"}` |
| launches | `observed.launches[0]` is non-empty, and no entry of any card has phase `resolve` |
| run status | `runs[0].final_status.run` is `done` |
| no integrate story | no story of `runs[0].final_status` has card id `integrate`; no story of `runs[0].reads.status`'s data has title `Integrate` |
| no resolve phase | no phase of any subtask in `runs[0].final_status` is named `resolve` |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| merge | `observed.merge_in_progress` is false |
| base | `main` unmoved; root worktree on `main`; `remotes` and `remote_refs` empty |
| order | `lane_order_failures`; `properties_failures` |

### B4. `integrate_conflict_resolved` (*integrate* l. 248-293)

Setup: seed `shared.txt` = `"the line both stories rewrite\n"`. Edits: A writes `shared.txt` =
`"story A rewrote this line\n"`, B writes `"story B rewrote this line\n"`. Command: `milestone_args(sandbox,
cards["milestone"])`. Blockers for the properties: `{"integrate": [cards["A"], cards["B"]]}`, so
`stories_after_blockers` keeps, as a property, that the synthetic `integrate` story starts only after both lanes end
(the lane form places its events after A's and B's lanes by first appearance, which alone would not show this order).
The literal id `integrate` is not a uuid and survives masking.

`observed` holds `launches`, `properties`, `remotes`, `remote_refs`, `merge_in_progress`, and:
`shared` = `{"worktree": <shared.txt read from the integration worktree>, "branch": <git show m3-integrate:shared.txt>}`;
`worktree_status` = `git status --porcelain` of the integration worktree.

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 0, envelope ok, `data.done` true, no `escalated` key |
| integrated | `data.integrated` equals `{"branch": "m3-integrate", "worktree": <the integration worktree>, "merged": [A, B], "resolved": [B]}` |
| shared | both values of `observed.shared` equal `"story A rewrote this line\nstory B rewrote this line\n"` (A's side first, as A merged first; no conflict markers) |
| clean worktree | `observed.merge_in_progress` false and `observed.worktree_status` empty |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| one resolve | across all cards of `observed.launches[0]`, exactly one entry has phase `resolve`, and its `cwd` is the integration worktree (`worktree_of(git.after, "m3-integrate")`) |
| run status | `runs[0].final_status.run` is `done` |
| integrate story | exactly one story of `runs[0].final_status` has card id `integrate`, with status `done`; its title in `runs[0].reads.status` is `Integrate`; it has exactly one subtask, whose card id is B, whose phase names are `[resolve, verify]`, each `done` |
| base | as in B3 |
| order | `lane_order_failures`; `properties_failures` |

The resolve launch is grouped by `launches_by_card` under the name of the card whose id names its result folder; the
check does not depend on which name that is, only on there being one resolve launch in the run, in the integration
worktree.

### B5. `integrate_red_suite` (*integrate* l. 296-342)

Setup: seed `calc.py` = `CALC_SOURCE`, `test_calc.py` = `TEST_CALC_SOURCE`, `check.py` = `CHECK_SOURCE`; then
`observed.base_suite = suite(env, root)`, and when its `exit_code` is not 0 the scenario raises `RecordingError` naming
it before running `am` (*integrate* l. 307: the base is green). Edits: A writes `calc.py` = `RENAMED_CALC_SOURCE` and
`test_calc.py` = `RENAMED_TEST_SOURCE`; B writes `test_calc_extra.py` = `EXTRA_TEST_SOURCE`. Command:
`milestone_args(sandbox, cards["milestone"], verify=(CHECK_COMMAND,))`.

After the run, `observed.suites` = `{"a1": suite(<a1's worktree>), "b1": suite(<b1's worktree>), "integrate":
suite(<integration worktree>)}`, each worktree found by `worktree_of(git.after, <branch>)`; a worktree that is gone
raises `RecordingError` naming it. Plus `launches`, `properties`, `remotes`, `remote_refs`, `merge_in_progress`.

| Clause | Passes when |
|---|---|
| run | `commands[0]` exit 1 (`am`'s escalated exit), envelope ok |
| escalation | `data.escalated` true, `data.phase` `integrate`, `data.story` null, `data.files` `[]`, no `integrated` key |
| detail | `data.detail` contains `check.py` and `test_calc_extra.py` |
| merge | `observed.merge_in_progress` false |
| contained | a1's and b1's branches are in `m3-integrate`'s `contains` |
| base suite | `observed.base_suite.exit_code` 0 |
| green alone | `observed.suites.a1.exit_code` and `observed.suites.b1.exit_code` are 0 |
| red together | `observed.suites.integrate.exit_code` is not 0 and its `stderr` contains `test_calc_extra.py` |
| no resolve | no launch of any card has phase `resolve` |
| run status | `runs[0].final_status.run` is `escalated` |
| base | as in B3 |
| order | `lane_order_failures`; `properties_failures` |

`data.detail` and the suites' last lines may hold sandbox paths; the `tmp` mask replaces them. If the two passes
still differ (for example in a Python version string), the difference is reported, and the fix is a narrower read
(keep a different line), never a wider mask.

### B6. `TEST_MAP.md`, `NOT_RECORDED.md`

`TEST_MAP.md` gains a section `## tests/e2e/test_integrate.py` with the shared header, three rows in file order, each
matching `MAP_ROW`:

| `am` test | Scenario | Proof names |
|---|---|---|
| `test_stories_that_touch_different_files_integrate_with_no_resolver` | `integrate_clean` | B3's clauses; `am status` (`final_status`, the status read's titles) stands in for `_load_run`; the stand-in's log (`observed.launches`) for `read_fake_log` |
| `test_a_same_line_conflict_is_resolved_verified_and_left_on_the_integration_branch` | `integrate_conflict_resolved` | B4's clauses; `git.after.contains` for `_is_ancestor`; `am status` for `_load_run`; `stories_after_blockers` keeping the integrate story after both lanes |
| `test_a_clean_merge_that_breaks_the_suite_escalates_at_integrate` | `integrate_red_suite` | B5's clauses; the verify command is `python3 -B check.py`, not `am`'s interpreter path, so no machine path reaches the recording |

Every row says the case is in the lane form. `NOT_RECORDED.md` and `UNRECORDED` do not change. If, while recording,
a case cannot be made to pass against `am`, its row becomes `not recorded`, it gets a `NOT_RECORDED.md` entry with the
reason and an `UNRECORDED` key, and its scenario stays out of `SCENARIOS`; say so in the commit message.

### B7. Registry

`recorder.SCENARIOS` and `recorder.CHECKS` spread `integrate.SCENARIOS` and `integrate.CHECKS` after
`board_comments`'. The record command for this card:

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder integrate_clean integrate_conflict_resolved integrate_red_suite
```

It records each case twice and writes the recording only when the two masked passes are identical.

### B8. Errors

Nothing new: a scenario that departs from its check, a missing worktree, a red base or a suite probe that cannot run
raises `drive.RecordingError`; `sandbox.SandboxError` and `masking.MaskError` keep their meaning. `UNLIT_PIN_AM` missing fails
recording with the recorder's existing message, never a skip.

## Tests

All new and changed tests are in the **scenario tier** (`tests/scenario/`), because `xarch where` places every file
there in that tier and they check the scenario harness and its committed recordings; none of them runs `am`, so
`uv run pytest tests/scenario -q` passes without `am` and without skips.

`test_drive.py` (scenario tier, a pure helper of the harness):
- `milestone_args` without `verify` gives today's argv exactly (one `--verify`, `VERIFY`), options after it.
- `milestone_args(..., verify=("x", "y"))` carries `--verify x --verify y` in place of `--verify VERIFY`, options after.
- `milestone_args(..., verify=())` raises `RecordingError`.

`test_integrate.py` (scenario tier: checks the family's checks and helpers on hand-built values, as
`test_milestone_resume.py` does):
- For each case, a hand-built passing value (cards as fake uuids, a `/tmp/unlit-integrate-...` root, worktrees under
  it, shas, the lane-form `observed.order`) passes its check raw and after `masking.mask`.
- One parametrized row per check clause of each case (B3-B5 tables), each with an `id`, breaking exactly that clause
  and asserting the failure names it (by its message prefix). Every clause is broken by some row, including each side
  of a two-sided clause (for example `remotes` and `remote_refs`; `a1` and `b1` green alone; `worktree` and `branch` of
  `shared`).
- `seed` on a temp git repository commits the files on `main` and returns the new tip (scenario tier may touch real
  git in `tmp_path`).
- `write_edits` writes the marker keyed by the planned branches of a1 and b1 with the given files.
- `suite` returns exit 0 and `check.py: 1 passed` as `stdout` for `CHECK_SOURCE` with `CALC_SOURCE` and
  `TEST_CALC_SOURCE` in a temp folder, and a non-zero exit with `test_calc_extra.py` in `stderr` once
  `RENAMED_CALC_SOURCE` and `EXTRA_TEST_SOURCE` are written there.
- `merge_in_progress` is false in a fresh temp repository and true while a conflicting `git merge` is stopped.
- `CASES` names are exactly the three, in order; `SCENARIOS` and `CHECKS` have the same keys.

`test_recorder.py` (scenario tier, the registry):
- `test_every_scenario_is_registered_in_order_with_its_check` lists `integrate.CASES` last.

`test_recordings.py` (scenario tier, the committed recordings):
- The existing parametrized tests pick up the three recordings: well formed, canonical, no raw varying value,
  registered, passing their check.
- `AM_TESTS` gains *integrate*'s three names, so the map's section is checked row by row.
- `LANE_RECORDINGS` gains the three names, so each holds `observed.order == "lanes"`, no `<time:` placeholder, and
  only true properties.

## README

`tests/scenario/README.md`:
- the module list names `integrate.py`;
- the Families table gains a row: `integrate.py`: `am`'s two-story board, A (a1) and B (b1) independent, with files
  seeded on `main` and the implement-edits marker; cases `integrate_clean`, `integrate_conflict_resolved`,
  `integrate_red_suite`; `observed`: `launches`, `properties`, `files`, `shared`, `worktree_status`,
  `merge_in_progress`, `base_suite`, `suites`, `remotes`, `remote_refs`;
- "Order between processes": the three integrate cases are in the lane form, two lanes at once under the default four
  slots; the merge order A then B is fixed by `am` and kept in `integrated.merged` and the graph-ordered log; in the
  conflict case `stories_after_blockers` is given the synthetic `integrate` story as blocked by A and B;
- "The test map": card 03.0.2.4 added `test_integrate.py`;
- one sentence that the red case's verify command is `python3 -B check.py` and why (no machine path in a recording).

## Out of scope

- `test_real_harness_integrate.py` and every `test_real_harness*.py` (paid agent; design l. 210; card).
- The resolver's refusal mode (`FAKE_CLAUDE_RESOLVER=refuse`): no test of *integrate* uses it.
- `am logs` reads for the resolver (`logs=False`, as the milestone families).
- Any other `am` test file: later sibling cards of story S2 re-express them.
- Seam recordings of the steps or the launcher (design l. 193-199), replay against `unlit`, and any engine code under
  `unlit/`.
- Changes to the stand-in, the lane form, the masks, the recording format or any existing recording.

## Verification before finishing

- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`: all clean.
- `uv run pytest tests/scenario -q`: passes without `am`, no skips.
- The record command of B7, which writes the three recordings after two identical passes; then
  `uv run pytest tests/scenario -q` again.
- The commit message says what was recorded: `integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite`,
  against `am` at `74cc2a0`.

## Notes for the planner

- Tasks: (1) `milestone_args(verify=...)` with its `test_drive.py` rows; (2) `integrate.py` helpers, sources and the
  three checks with `test_integrate.py` (all runnable without `am`); (3) the three scenarios, the registry, the map,
  `test_recordings.py`, the README, and recording. A reviewer could reject (1) alone; (2) and (3) split where the
  `am`-free part ends.
- Follow `milestone_run.py` / `parallel_milestone.py` for the module's shape: module docstring naming the `am` file,
  `MilestoneCase` rows (`name`, `runs`, `leaves`, `scenario`, `check`), `SCENARIOS` and `CHECKS` dicts.
- Reuse, do not copy: `build_two_story_board`, `TWO_STORY_SLUGS`, `TWO_STORY_ORDER`, `planned_branch`, `sides`,
  `recorded_runs`, `run_properties`, `checked`, `run_id_of`, `contained`, `main_unmoved`, `worktree_of`,
  `lane_order_failures`, `properties_failures` from `milestone_run.py`; `INTEGRATION_BRANCH` from `story_run.py`;
  `IMPLEMENT_EDITS_MARKER` from `fake_claude.py`.
- Each clause's failure message starts with a stable prefix (`run:`, `integrated:`, `files:`, ...), as the other
  families do, so `test_integrate.py` rows can match on it.
- If a recording differs between passes, find the one value that varies and read it more narrowly; do not widen a
  mask. If `am` behaves differently from *integrate*'s assertions, stop and list the case (B6) rather than bend the
  check.
