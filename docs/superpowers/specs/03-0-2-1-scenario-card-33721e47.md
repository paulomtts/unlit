# 03.0.2.1 scenario: card and story runs (spec)

Card `33721e47`, story S2 of milestone 0 (Pin `am`) of phase 03. Built on `cf5e694`, after card `84c51990` (masking,
two-pass record).
Parent design: `docs/superpowers/specs/2026-11-30-phase-03-engine-design.md`, cited as *design* with line numbers.
Previous specs: `03-0-1-2-scenario-6f28f322.md` (*recorder spec*), `03-0-1-3-scenario-84c51990.md` (*masking spec*).
Reference source, read only: `/home/mtts/Code/agent-manager-pin` at `74cc2a0`, cited as *pin*. The `am` tests this card
re-expresses are `tests/e2e/test_production_wiring.py`, `tests/e2e/test_story_run.py` and
`tests/e2e/test_feed_contract.py` of the pin, cited as *wiring*, *story* and *feed*.

## Intent

Every test of those three `am` files (26 test functions; 30 cases counting parametrized rows) is re-expressed as a
command-level scenario that drives `am` only through its command line, recorded against the pin, and checked without
`am` by `uv run pytest tests/scenario -q`. Each `am` test gets one row in a new `tests/scenario/TEST_MAP.md`, naming
the scenario that proves the same thing, or `not recorded` with the reason.

Doing that needs four pieces the harness lacks today:

1. **A recording format that holds more than one finished run** (format 2): zero runs (a refused story), two runs in
   one repository (story A then story B), streamed `watch --follow` lines, and facts only the scenario can observe
   (the stand-in's launch log, the subtask worktree's files, a detached run's `report.json`).
2. **Driving helpers** the scenarios share: `am` with extra environment (the stand-in's switches), `am` in the
   background, a bounded reader of `am watch --follow`, waits that poll a condition without recording the polls.
3. **Four narrow new masks** for values that vary and no existing mask covers (lease heartbeats, usage-limit reset
   text, usage-limit distance).
4. **Three scenario families**, one module each, with their case tables, pass checks and recordings.

## Inherited constraints

| Constraint | Source |
|---|---|
| No engine code: nothing under `unlit/`; nothing imports `agent_manager` or `unlit`; `am` is driven only as `uv run --project <UNLIT_PIN_AM> am ...` | design l. 170; card |
| A recording holds the commands with envelope and exit code, the run's events in order, final statuses down to attempts, board changes, git changes, and the read commands' output at the end | design l. 212-219 |
| Ids, timestamps, paths, pids and host names are masked; masks are named and narrow; the same scenario recorded twice gives identical recordings | design l. 221-224, l. 267; masking spec B1 |
| A value that varies and no mask covers gets a new, narrow, named mask; an existing mask is never widened | masking spec B4; `tests/scenario/README.md` "Masking" |
| A scenario is recorded only if it passes against `am`; one that cannot, or whose check only `am`'s private tables answer, is listed with the reason | design l. 228-229; card |
| Recordings are committed; after milestone 0 they change only by a pull request that says why | design l. 230-231 |
| The recorder runs in temporary data folders; every `am` and `brd` call has `XDG_DATA_HOME` and every data folder inside the sandbox; never the real runs, board or this repository's git | design l. 232-233; card |
| Board changes are recorded as board state, not `brd` command lines | design l. 235-237 |
| The recording format and the layout under `tests/` are the builder's call | design l. 239-240 |
| The test map: each `am` test against the test that proves the same thing, or left behind with the reason; a behaviour nothing proves is a finding | design l. 186-191 |
| The paid harness is left out (`test_real_harness*.py`) | design l. 210; card |
| Everything under `tests/scenario/`; recordings plain files under `tests/scenario/recordings/`; `uv run pytest tests/scenario -q` passes without `am` and without skips; recording is started explicitly by the documented command | card |
| `UNLIT_PIN_AM` missing: recording fails with a clear message, never a skip | card; recorder spec |
| Never edit the pin, never `uv tool install`, never touch `~/.local` | card |
| `uv run xarch where tests/scenario/<file>` before creating a file; no `#` comments; contract-only docstrings; no `print`; never loosen the profile, a guard or a gate; if a rule blocks the work, stop and say so | card; `AGENTS.md` |
| Scenario code imports from `tests/scenario/` only; no test imports a `_` name from another file; every module is reached by a test | `xarch where tests/scenario/<file>`; `xarch check --strict` |
| Never `pkill`/`killall`/`kill` by pattern; signal only a pid the recorder started and recorded | run brief, "Process safety" |
| Gates `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict`; also `uv run pytest tests/scenario -q` and the record command for what this card added; the commit message says what was recorded | card |

## Files

`uv run xarch where` gives every file below kind `support` (or `test` for `test_*.py`), scenario tier, imports from
`tests/scenario/` only.

| File | New? | Holds |
|---|---|---|
| `tests/scenario/recording.py` | modified | format 2 (B1): `FORMAT = 2`, the new top keys, `STREAM_KEYS`, `RUN_KEYS`, and `problems` for them |
| `tests/scenario/drive.py` | new | what every family shares (B2): `Pin`, `RecordingError`, `am_environment`, `command_entry`, `run_am` (now with `env`), `start_am`, `Follower`, `wait_until`, `board_state`, `board_changes`, `git_state`, `git_changes`, `ok_data`, `phase_log_arguments`, `events_of`, `final_status_of`, `run_section`, `fake_log`, `worktree_facts`, `data_home`. Moved out of `recorder.py` so families can import them without a cycle |
| `tests/scenario/recorder.py` | modified | keeps `PIN_VARIABLE`, `RECORD_COMMAND`, `pin_checkout`, `one_card_run`, `one_card_run_failures`, `record`, `main`; `SCENARIOS` gains every new scenario, and a parallel `CHECKS` (B6) |
| `tests/scenario/masking.py` | modified | four new masks (B3); `as_unlit` keys on format 2's top keys |
| `tests/scenario/production_wiring.py` | new | the `wiring_*` family (B4.1) |
| `tests/scenario/story_run.py` | new | the `story_*` family (B4.2) |
| `tests/scenario/feed_contract.py` | new | the `feed_*` family (B4.3) |
| `tests/scenario/test_drive.py` | new | the driving helpers on local stand-ins, no `am` |
| `tests/scenario/test_production_wiring.py`, `test_story_run.py`, `test_feed_contract.py` | new | each family's pass checks on hand-built values, no `am` |
| `tests/scenario/test_recording.py`, `test_recorder.py`, `test_masking.py`, `test_recordings.py` | modified | format 2, the registry, the new masks, every committed recording |
| `tests/scenario/recordings/*.json` | new, and `one_card_run.json` rewritten | written only by the record command |
| `tests/scenario/TEST_MAP.md` | new | B5 |
| `tests/scenario/NOT_RECORDED.md` | new | B5 (created because it has entries) |
| `tests/scenario/README.md` | modified | format 2, the new masks, the families, how order-dependent cases are recorded, `TEST_MAP.md` |

`fake_claude.py` and `sandbox.py` do not change (the stand-in already carries every switch these scenarios need; the
sandbox already drops inherited `FAKE_CLAUDE_*` and `GIT_*`, `sandbox.py` l. 29-32). If a family needs a sandbox
helper `sandbox.py` lacks, it goes into `drive.py`.

## Behaviour

### B1. Recording format 2

`FORMAT` becomes `2`. A recording is one JSON object with exactly these top keys:

| Key | Holds |
|---|---|
| `format` | `2` |
| `scenario`, `am`, `cards` | as in format 1 |
| `commands` | every `am` command the scenario ran to act or to read mid-scenario, in order, each a command entry (format 1's shape, `COMMAND_KEYS`). Non-empty. Commands run by `wait_until`'s polling are **not** here (B2) |
| `streams` | each `am watch --follow` the scenario started, in start order: `{"argv": [...], "lines": [object, ...]}`, `lines` the JSON objects it read, in order, up to where it stopped. May be empty |
| `runs` | each run the scenario started, in start order: `{"run": <run id>, "events": [...], "final_status": {...}, "reads": {"status", "events", "logs"}}`. `events` and `final_status` keep format 1's shapes and rules (each run's `seq` is 1..n, `gseq` strictly increases); `reads.status` and `reads.events` are command entries; `reads.logs` is a list of command entries, which may be empty. `runs` may be empty (a refused run) |
| `listing` | the command entry of the final `am runs` read (`--repo-dir <root>`, or `--all-projects` for the feed family) |
| `board` | as in format 1 (`before`, `after`, `changes`) |
| `git` | as in format 1 (`before`, `after`, `changes`) |
| `observed` | an object, name to any JSON value: facts the scenario observed outside `am`'s output (B4 lists each family's names). May be `{}` |

`problems(value, name)` checks all of the above and reports each departure with its path, as today; it rejects
`format: 1`. `TOP_KEYS`, `READ_KEYS` change accordingly; new `STREAM_KEYS = {"argv", "lines"}`,
`RUN_KEYS = {"run", "events", "final_status", "reads"}`, `RUN_READ_KEYS = {"status", "events", "logs"}`. `dump` and
`load` do not change.

`one_card_run` is rewritten to return a format-2 body (its one run under `runs[0]`, its `runs` read as `listing`,
`streams: []`, `observed: {}`) and `one_card_run_failures` reads those places; `one_card_run.json` is re-recorded by
the command. Its content otherwise stays the same.

### B2. Driving helpers (`drive.py`)

- `run_am(sandbox, pin, *args, env=None, timeout=AM_TIMEOUT) -> dict`: as today, with `env` (a mapping) laid over
  `am_environment(sandbox)` for that one call. Only names starting `FAKE_CLAUDE_` are accepted in `env`; any other name
  raises `RecordingError` naming it (no scenario may reach the real data folders through it).
- `start_am(sandbox, pin, *args, env=None) -> subprocess.Popen`: the same command in the background, in a new session
  (`start_new_session=True`), stdout and stderr piped, stdin closed. The caller owns it.
- `Follower(sandbox, pin, *args)`: starts `am watch --all --follow *args` with `start_am`; `next_line(timeout=LINE_TIMEOUT)`
  returns the next stdout line parsed as a JSON object (a line that is not one, end of output, or no line within the
  timeout raises `RecordingError` naming the argv and what was read); `until_gseq(last)` reads lines up to and including
  the one with `gseq == last` and raises on a line past it; `lines` is every object read so far; `stop()` sends
  `SIGTERM` then, after `STOP_TIMEOUT`, `SIGKILL` to that child's process group only (`os.killpg` on the pid it
  started), reaps it, and joins its reader thread. A `Follower` is a context manager whose exit calls `stop()`.
  `LINE_TIMEOUT` is 60 seconds; it only bounds a broken child.
- `wait_until(probe, what, timeout=WAIT_TIMEOUT)`: calls `probe()` until it returns a non-`None` value and returns that
  value; between calls it waits `WAIT_POLL` (0.2 s). Past the timeout it raises `RecordingError("timed out waiting for
  <what>")`. The `am` commands a probe runs are not recorded; a scenario that needs the read that satisfied the
  condition records it by running it once more after the wait, or by returning that entry from the probe and appending
  it to `commands` itself. So the number of polls never reaches a recording.
- `run_section(sandbox, pin, run_id, root, logs=True) -> dict`: one `runs[]` item: `am status`, `am events`, and (when
  `logs`) the logs reads `one_card_run` makes today for each subtask of the run.
- `data_home(sandbox) -> Path`: `sandbox.env["XDG_DATA_HOME"]`; `<data_home>/agent-manager/runs/<run>/` is where the
  stand-in's `fake-claude.log` and a detached run's `report.json` are (pin `detach.py` l. 33, 108).
- `fake_log(sandbox, run_id) -> list[dict]`: the stand-in's launch log for the run, one `{"phase", "cwd",
  "result_path"}` per launch, `[]` when the file does not exist. This file is written by the stand-in, not by `am`.
- `worktree_facts(env, path, base="main") -> dict`: `{"status": <git status --porcelain>, "files": <git ls-files,
  sorted>, "commits": [{"subject", "body", "files": [names the commit touched]}, ...] oldest first over base..HEAD,
  "stray": [names of result.json, prompt.txt, stdout.log found anywhere in the worktree]}`.
- `board_state`, `board_changes`, `git_state`, `git_changes`, `ok_data`, `phase_log_arguments`, `events_of`,
  `final_status_of`, `command_entry`, `am_environment`, `Pin`, `RecordingError`: moved unchanged from `recorder.py`.

Every child a scenario starts is stopped by the scenario before it returns or raises (`try`/`finally` or the
context manager). A detached run (`am run --detach`) reports its pid in `data.pid`; when a scenario fails while that
run may still be alive, it signals that pid's process group only, the way `Follower.stop` does.

### B3. New masks

Appended to `MASKS` in this order, each with its name, description, test row and README line. Names stay as below.

| Name | Matches | Placeholder | Why |
|---|---|---|---|
| `heartbeat` | the value of a field named `heartbeat_at` that is a string; applied **before** times are ranked, so its instant takes no rank | `<heartbeat>` | the lease heartbeat moves every 5 s (pin `control.py` l. 36), so a mid-run `am runs`/`am status` read differs between passes and would shift every later time rank |
| `limit-reset-day` | `resets <Mon> <d>, ` with `<Mon>` three letters and `<d>` 1-2 digits | `resets <day>, ` | the far usage-limit line names a day relative to the record date |
| `limit-reset-clock` | `resets <h>:<mm><am\|pm> (UTC)` | `resets <clock> (UTC)` | the waited-out line names a clock time a minute or two after the record time |
| `limit-away` | `that is <N>.<N>h away` | `that is <hours>h away` | dispatch prints the distance to the reset with one decimal (pin `dispatch.py` l. 575), which moves between passes |

A `heartbeat_at` of `null` stays `null`. The reset instant in a usage-limit `detail`
(`2026-12-03T20:00:00+00:00`) is already covered by `time`. Existing masks do not change. If the two-pass check
shows another varying value, add another narrow named mask the same way and say so in the commit message.

`as_unlit` keeps the top-level `am` key on a value whose keys are format 2's top keys.

### B4. The scenarios

Each family module holds its case table (`CASES`), one scenario function per case (or one function the table
parametrizes), and one failures function per case returning every pass check the recording fails (empty when it
passed). A scenario runs its failures function on its own body and raises `RecordingError(failures[0])` when there is
one, as `one_card_run` does. Every case is a registered scenario and gets one recording,
`recordings/<name>.json`. Card titles are copied from the pin's fixtures where a test reads them.

Unless a case says otherwise the board is one milestone `Milestone 1`, one story `Story`, one subtask `Subtask`, and
the run is `am run --card <subtask> --repo-dir <root> --base-branch main --branch-prefix m1 --verify "git rev-parse
--verify HEAD"`. After the run each case records `runs[0] = run_section(...)`, `listing`, board and git before and
after.

#### B4.1 `production_wiring.py`: the `wiring_*` family (wiring)

| Case (scenario name) | Setup: cards and the stand-in's script | Must leave behind (pass checks) | `observed` |
|---|---|---|---|
| `wiring_card_run` | the default board; no switch | exit 0, `data.status == "done"`; the subtask `done` on the board; the seven agent phases (`explore, spec, validate_spec, plan, validate_plan, implement, review`) each `done` with every attempt `ok`; every `fake_log` entry's `cwd` is the subtask's worktree (the one `git worktree list` shows on the run's branch) and the seven phases appear in that order; the worktree's `status` is empty and `stray` is `[]`; every agent brief (the `prompt` artifact of `am logs ... --phase P --attempt 1`) holds the heading `## Result contract`, the path of that attempt's `result` artifact, and a fenced `json` block that parses to an object schema with `properties` (wiring l. 92-113; equality with `am`'s result model cannot be computed by command, so the schema text itself is held by the recording for the replay); the brief of `spec` names `spec_path`, the brief of `plan` names `plan_path`, both files exist in the worktree and are in its `files`; the oldest commit on the branch has subject `docs: add spec and plan for Subtask`, touches exactly those two files, and ends with a `Plan-Hash:` trailer; the docs commit's trailer value, implement's `plan_hash` and review's `plan_hash` (both read from the `result` artifact of their attempt) equal the first 8 hex of the sha256 of the plan file; every commit on the branch carries `Plan-Hash:`; review's result has `porcelain == ""` and `commit_count` and `tagged_count` both equal to the number of commits on the branch; the implement brief has a `## plan_hash` section with the same value; no brief holds a feedback section (the exact line `## feedback`, not the retry heading that only starts with it) | `launches` (the fake log), `worktree` (`worktree_facts` plus `"path"`), `documents` (`{"spec_path", "plan_path", "plan_hash"}`, `plan_hash` computed by the recorder from the file's bytes) |
| `wiring_critic_spec_once` | `FAKE_CLAUDE_CRITIC_BLOCKS` names a JSON file in the sandbox's temporary folder holding `{"validate_spec": 1}` | exit 0, done, the subtask done; the budget file reads `{"validate_spec": 0}`; the launched phases are `explore, spec, validate_spec, spec, validate_spec, plan, validate_plan, implement, review`; the two `spec` launches' result paths sit in `spec.1` and `spec.2`; the brief of `spec` attempt 2 has a `## feedback` section whose first line is the feedback title, holding `- validate_spec: ` and the stand-in's block reason; no other brief has a feedback section | `launches`, `budget` (the file's content after the run) |
| `wiring_critic_plan_once` | `{"validate_plan": 1}` | as above with `plan`: phases `explore, spec, validate_spec, plan, validate_plan, plan, validate_plan, implement, review`; feedback only in `plan` attempt 2, holding `- validate_plan: ` | `launches`, `budget` |
| `wiring_critic_spec_twice` | `{"validate_spec": 2}` | exit 1, `data.status == "escalated"`, `failed_phase == "validate_spec"`, `detail` holds `blocked=validation` and the block reason; budget `{"validate_spec": 0}`; phases `explore, spec, validate_spec, spec, validate_spec`; the subtask is not `done` | `launches`, `budget` |
| `wiring_critic_both_once` | `{"validate_spec": 1, "validate_plan": 1}` | exit 0, done; budget both 0; phases `explore, spec, validate_spec, spec, validate_spec, plan, validate_plan, plan, validate_plan, implement, review` | `launches`, `budget` |
| `wiring_ignored_documents` | before the run, the sandbox commits a `.gitignore` holding `docs/superpowers/` to `main` | exit 0, done; `spec_path` and `plan_path` exist in the worktree and are not in its `files`; every commit on the branch carries `Plan-Hash:`; no commit's subject starts with `docs: add spec and plan for ` | `launches`, `worktree`, `documents` |
| `wiring_usage_limit_far` | `FAKE_CLAUDE_USAGE_LIMIT` names a JSON file `{"explore": {"hits": 1, "line": "You've hit your weekly limit · resets <Mon> <d>, 8pm (UTC)"}}` with the day three days after the record time (UTC); the run adds `--max-limit-wait 6` | exit 1, `escalated`, `failed_phase == "explore"`; `detail` holds `usage limit hit (weekly`, the reset as `<YYYY-MM-DD>T20:00:00+00:00` (checked before masking) and `--max-limit-wait 6h`; the file's `explore.hits` is 0; `launches` is `[]`; the `run_upsert` payload's config in `am events` has `max_limit_wait_hours == 6` | `launches`, `limit` (the file's content after the run) |
| `wiring_usage_limit_waited` | the same file with `{"explore": {"hits": 1, "line": "You've hit your session limit · resets <h>:<mm><am\|pm> (UTC)"}}`, the clock time the next whole minute at least 90 s after the record time (UTC); the run adds `--max-limit-wait 1` | exit 0, done; `explore.hits` is 0; the only `explore` launch in `launches` has its result path in `explore.2`; `am logs ... --phase explore --attempt 1` has a `stdout` artifact holding `hit your session limit`. The pass takes about two to three minutes (the real wait is the reset plus 60 s, pin `dispatch.py` l. 369), so `AM_TIMEOUT` (600 s) bounds it | `launches`, `limit` |

Paths in `observed` are as `am` and the stand-in print them; the `temp-root` mask makes them stable.

#### B4.2 `story_run.py`: the `story_*` family (story)

Board, copied from the pin's `milestone_board` (pin `tests/e2e/conftest.py` l. 297-326): `Milestone 3: run a milestone
under a fake claude`; `Story A: the first level`; `Story B: blocked by story A` (blocked by A); `Story C: blocked by
story B` (blocked by B); `a1: first subtask of story A`, `a2: second subtask of story A` (blocked by a1), `b1: only
subtask of story B`, `c1: only subtask of story C`. Prefix `m3`, the same verify. `cards` holds all eight by name.

| Case | Setup and commands | Must leave behind | `observed` |
|---|---|---|---|
| `story_blocked_refused` | `am run --story <B> ...` | exit 3; `ok: false`, `error.type == "StoryBlockedError"`, the message names A and B; `runs` is `[]`; `listing` shows no run; `runs_dir` is `[]`; git: only `main`, unmoved, nothing created; board unchanged | `runs_dir` (the sorted entry names of `<data_home>/agent-manager/runs`, `[]` when it is absent or empty) |
| `story_two_in_sequence` | `am run --story <A id> ...`, then `am run --story "blocked by story A" ...` (B selected by a title piece) | both exit 0 with `done: true`; A's `completed` is `{a1, a2}`, B's is `{b1}`; neither data has the key `integrated` or `escalated`; a2's branch contains a1's; b1's branch is rooted on a2's tip; A's tips do not move during B's run; `main` unmoved; no `m3-integrate` branch and no c1 branch; board after A: A, a1, a2 done, B and b1 todo, C and c1 blocked; after B: B and b1 done, C and c1 todo; `listing` has exactly both runs, each with its own `story_id`, the milestone's `milestone_id`, status `done` and lease `null`; each run's launches hold each of the seven agent phases exactly once for each of its own subtasks (a1 and a2; then b1) and nothing else (the card is the result path's parent's parent name, story l. 149-157) | `between` (the board statuses and branch tips after A, read once between the runs), `launches` (a list of the two runs' fake logs, in run order) |
| `story_detached_pause_resume` | the stand-in's hold on (`FAKE_CLAUDE_HOLD_DIR` in the sandbox's temporary folder, phase `implement`), release files for a2, b1, c1 written first (by the first 8 hex of each id); `am run --story <A> ... --detach`; wait until a1's `.held` file exists; `am runs`; `am status`; `am pause <run>`; wait until `am status` shows one control request, `pause`, with `handled_at` set (then record that status once); write a1's release file; wait until `report.json` exists and `am runs` shows the run's lease `null` (then record that listing once); `am status`; `am resume <run> --repo-dir <root> --verify "git rev-parse --verify HEAD"` | the detach data has exactly the keys `run_id, pid, log, detached`, `detached: true`; the held listing has one row with the run id, A's `story_id`, the milestone's `milestone_id`, a live lease whose pid is `data.pid`; the held status is `started` with A's `story_id`; pause data `effective == "pause"`; `report.json` has `ok: true`, `data.paused: true`, `data.run_id`, `data.resume == "am resume <run>"`, and none of `integrated`, `escalated`; after it the status is `stopped`; resume exits 0 with `done`, `resumed`, the same run id, `completed` holding a1 and a2 and not b1 or c1, no `integrated` or `escalated`; final status `done` with A's `story_id`, lease `null`; one run in `listing`; no b1, c1 or `m3-integrate` branch; board A, a1, a2 done, B and b1 todo, C and c1 blocked; the launched cards in `launches` are exactly a1 and a2; `main` unmoved | `launches`, `report` (`report.json`'s content) |

The detached case orders its steps only by files and status reads, never by sleeping. The hold gives up after 20 s
(the stand-in's `RENDEZVOUS_TIMEOUT`), so the steps between `.held` and the release must finish inside it; if they do
not on this machine, the case goes to `NOT_RECORDED.md` with that reason. If the scenario fails while the detached
run lives, it signals only `data.pid`'s process group.

#### B4.3 `feed_contract.py`: the `feed_*` family (feed)

`am`'s tests write events with a Python child that imports `agent_manager` (feed l. 39-80); that is forbidden here.
A **write** is therefore one whole `am run --card <a fresh subtask> ...` (the default run, each on its own new
subtask under one story), which adds one run's events. The gseqs a case expects are read from `am`
(`am runs --all-projects` gives `as_of_seq` and `store_id`; `am watch --all [--since-seq N]` without `--follow` gives
`data.events`), never computed. Runs record `runs[i]` without logs (`logs=False`). Every subtask a case will run is
added to the board before its first write (so the story is not already `done` when a later one runs). Each
`runs[i]` is taken right after its write ends, before anything else happens: in the `feed_replaced_*` cases the
earlier runs no longer exist in the new database, so they cannot be read at the end.

| Case | Setup and commands | Must leave behind | `observed` |
|---|---|---|---|
| `feed_snapshot_race` | one seed write in the foreground (so `am.db` and its `store_id` exist: before that `am runs` reports `store_id: null`, pin `cli.py` l. 2597-2603) and the head after it read; then start one write in the background (`start_am`, its command entry built with `command_entry` from the finished process); while it runs, take snapshot 1 (`am runs --all-projects`) and start follower 1 from its `as_of_seq`; when the write exits, take snapshot 2 and follower 2 the same way; read each follower up to the final head (a follower whose cursor already equals that head reads no event line; `until_gseq` is not called for it); `am watch --all` | see "Order between workers" below | `properties` |
| `feed_cursor_above_head` | three writes; snapshot; follow `--since-seq <head + 5>`; one more write; read the follower to the new head; `am watch --all --since-seq <new head + 5>` | hello `cursor_reset: true`, `head` = the snapshot's `as_of_seq`, `store_id` the snapshot's; the follower's first line has `gseq == head + 1` and its lines equal `am watch --all --since-seq <head>`'s events; the last read returns no events | |
| `feed_cursor_at_head` | three writes; follow `--since-seq <head>`; one write; read to the new head | `cursor_reset: false`, `head` = head; the lines are exactly the write's events, the first `head + 1` | |
| `feed_replaced_larger` | one write; snapshot 1; delete `<data_home>/agent-manager/am.db`, `-wal`, `-shm`; two writes; snapshot 2; `am status <a new run>`; follow `--since-seq <snapshot 1's as_of_seq>` and read to the new head | snapshot 2's `as_of_seq` is above snapshot 1's; its `store_id` differs from snapshot 1's; `am status` shows snapshot 2's `store_id`; hello `cursor_reset: false`, `head` = snapshot 2's, `store_id` snapshot 2's; the lines equal the events above the old cursor | |
| `feed_replaced_smaller` | two writes; snapshot 1; delete the database files; one write; follow `--since-seq <snapshot 1's as_of_seq>` | the new head is below the old cursor; hello `cursor_reset: true`, `head` = the new head, `store_id` differs from snapshot 1's | |
| `feed_from_now` | three writes; snapshot; follow `--from-now`; two writes; read to the new head | hello `head` = snapshot's `as_of_seq`, `cursor_reset: false`, same `store_id`; every line's gseq is above it, and the lines are exactly the two writes' events | |
| `feed_refusals` | one write; then the four argv of feed l. 428-433 each as `am watch --all <args>`: `--from-now`; `--follow --from-now --since-seq 0`; `--follow --from-now --since 0`; `--follow --since-seq -1`; snapshot after | each exits 3 with one envelope, `ok: false`, `error.type == "CliError"`; `as_of_seq` after equals the head before | |
| `feed_since_seq_resume` | four writes (gseqs read back per write: the head after each); follow from the head after write 2, read to the head after write 4; two writes, read on to the new head; stop it; one write; follow from the last gseq read, read to the new head; `am watch --all --since-seq <head after write 2>` | `cursor_reset: false` on both hellos; follower 1's lines are exactly the events of writes 3 to 6, follower 2's exactly write 7's, disjoint from follower 1's; their concatenation equals the last one-shot read's events | |

Every follower's hello is checked as feed l. 245-252 does: `event == "watch"`, `schema == 2`, and exactly the keys
`event, schema, am, head, cursor_reset, store_id, runs_dir`. Hello and event lines are kept under `streams` and are
masked like everything else (their `pid` and `host` fields by the field masks, `store_id` by `hex32`).

**Order between workers.** In `feed_snapshot_race` the snapshot races the background write, so where `as_of_seq`
lands, which runs snapshot 1 lists, and what follower 1 reads depend on timing, not on `am`. The recording therefore
does **not** keep snapshot 1, follower 1's lines, or the raw gseqs they hold: `commands` keeps the write's entry and
snapshot 2 and the final one-shot read (the seed write's entry first); `streams` keeps only follower 2 (taken after
the write, so fixed: its hello and no event line); `runs` keeps both runs; and
`observed.properties` keeps, for each snapshot, the contract as named booleans, every one of which must be `true` in a
passing recording:

- `cursor_within_bounds`: the head before the racing write (after the seed) ≤ `as_of_seq` ≤ the head after it;
- `listing_matches_cursor`: the snapshot lists exactly the runs whose `run_upsert` gseq ≤ `as_of_seq`;
- `hello_agrees`: `cursor_reset` false, `store_id` the snapshot's, `head` ≥ `as_of_seq`;
- `feed_is_the_rest`: the follower's lines equal the final events above `as_of_seq`, with no gap and no repeat;
- `partition`: the events at or below `as_of_seq` and the follower's lines are disjoint and together are every event;
- `since_seq_agrees`: `am watch --all --since-seq <as_of_seq>` gives the follower's lines.

So a replay that breaks the contract shows `false`, and a timing difference shows nothing. The README says this, and
says that no other case in these families depends on an order between processes (every other step waits for the one
before it). If the two-pass check still finds a difference in this case, it is reported, not masked.

### B5. `TEST_MAP.md` and `NOT_RECORDED.md`

`tests/scenario/TEST_MAP.md` has one table per `am` file, one row per test function, and one row per parametrized
case where the `am` test has a table, in the file's order: the `am` test (`file::function[id]`), and the scenario
(case name and what of its recording proves it) or `not recorded: <reason>`. Expected rows:

| `am` test | Proves it |
|---|---|
| wiring `test_run_card_drives_every_phase_under_a_fake_claude_and_the_board_says_done` | `wiring_card_run` |
| wiring `test_every_agent_ran_in_the_subtask_worktree` | `wiring_card_run` (`observed.launches[].cwd`) |
| wiring `test_the_worktree_is_clean_after_the_run` | `wiring_card_run` (`observed.worktree.status`, `stray`) |
| wiring `test_the_brief_carries_the_result_path_and_the_schema` | `wiring_card_run` (the `prompt` artifacts in `runs[0].reads.logs`) |
| wiring `test_the_spec_and_plan_documents_exist_where_the_phases_declared_them` | `wiring_card_run` (`observed.documents`, `worktree.files`) |
| wiring `test_the_implement_commit_carries_a_plan_hash_trailer_review_agrees_with` | `wiring_card_run` |
| wiring `test_the_engine_authored_the_docs_commit_before_the_coder_ran` | `wiring_card_run` (`observed.worktree.commits[0]`) |
| wiring `test_the_run_went_through_the_pygents_walk` | `not recorded`: it reads `am`'s private checkpoints table; the walk order it implies is proved by `wiring_card_run`'s launches and phase statuses |
| wiring `test_a_critic_that_blocks_once_loops_back_and_the_run_finishes_done[validate_spec]` | `wiring_critic_spec_once` |
| wiring `...[validate_plan]` | `wiring_critic_plan_once` |
| wiring `test_a_critic_that_blocks_twice_escalates_validation_at_the_critic` | `wiring_critic_spec_twice` |
| wiring `test_both_critics_blocking_once_each_both_loop` | `wiring_critic_both_once` |
| wiring `test_with_no_critic_block_no_brief_carries_a_feedback_section` | `wiring_card_run` |
| wiring `test_a_repo_that_ignores_the_documents_finishes_done_without_committing_them` | `wiring_ignored_documents` |
| wiring `test_a_usage_limit_far_away_escalates_naming_the_reset_time` | `wiring_usage_limit_far` (the config is read from `am events`' `run_upsert`, not the store) |
| wiring `test_a_usage_limit_hit_is_waited_out_and_the_same_phase_dispatches_again` | `wiring_usage_limit_waited`, with one stated difference: the `am` test fakes the clock and asserts the slept sum (`3600 + LIMIT_MARGIN`); by command the wait is real and its length is not observable, so the row says that part is not recorded |
| story (3 rows) | `story_blocked_refused`, `story_two_in_sequence`, `story_detached_pause_resume` |
| feed (8 functions; the refusals table as 4 rows) | `feed_snapshot_race`, `feed_cursor_above_head`, `feed_cursor_at_head`, `feed_replaced_larger`, `feed_replaced_smaller`, `feed_from_now`, `feed_refusals` (4 rows, one per argv), `feed_since_seq_resume` |

A file-level note says `test_real_harness*.py` is left out by the design (paid agent). Where a case cannot be made
to pass against the pin, its row says `not recorded` with the reason and `NOT_RECORDED.md` gets its entry in the
README's shape (`## <name>`, then what fails and why); a recording and a `NOT_RECORDED.md` entry never share a name.
`NOT_RECORDED.md` also gets `## wiring_pygents_walk` for the checkpoints test.

### B6. Registry and checks

`recorder.SCENARIOS` holds `one_card_run` and every case of B4, in the order: `one_card_run`, the wiring cases, the
story cases, the feed cases (table order). `recorder.CHECKS` has the same keys, each the case's failures function
taking a whole recording value. `main`, `record` and the exit codes do not change; `main` also catches the errors
`drive.py` raises.

### B7. Errors

| Condition | Result |
|---|---|
| `UNLIT_PIN_AM` unset or wrong | exit 1, the existing message; nothing written (unchanged) |
| A case fails one of its pass checks | exit 1, `<name>: <first failure>`; nothing written |
| A follower line is not a JSON object, ends, or does not come within `LINE_TIMEOUT` | `RecordingError` naming the argv; the follower is stopped; exit 1 |
| A wait does not hold within `WAIT_TIMEOUT` | `RecordingError("timed out waiting for <what>")`; every child the case started is stopped; exit 1 |
| `run_am`/`start_am` given an `env` name not starting `FAKE_CLAUDE_` | `RecordingError` naming it |
| The two passes differ | exit 1, `the two passes differ` and the diff (unchanged); fix by a narrow mask or a stable form as B3/B4.3 say, never by dropping a field that holds a real difference |

## Tests

All in `tests/scenario/`, scenario tier; none needs `am` or `UNLIT_PIN_AM`; none skips. Tables use
`pytest.param(..., id=<a sentence>)` with comma-separated names.

| File | Test | Proves |
|---|---|---|
| `test_recording.py` | `test_a_format_2_value_is_well_formed` | a minimal format-2 value (one run, one stream, `observed`) has no problems |
| | `test_format_2_departures_are_named` (table) | rows: `format: 1`; a missing `listing`; an extra top key; `runs[0]` missing `reads`; `runs[0].events` seq not 1..n; a stream line that is not an object; `observed` a list; `reads.logs` not a list. Each yields a line starting with its path |
| | `test_zero_runs_and_empty_logs_are_allowed` | `runs: []` and `reads.logs: []` give no problem |
| `test_drive.py` | `test_run_am_lays_the_switches_over_the_sandbox_environment` | with `uv` replaced by a stand-in script on a test `PATH` that prints its environment, a `FAKE_CLAUDE_X` given in `env` reaches the child and `XDG_DATA_HOME` stays the sandbox's |
| | `test_run_am_refuses_other_variables` | `env={"XDG_DATA_HOME": ...}` raises `RecordingError` naming it |
| | `test_follower_reads_json_lines_until_a_gseq` | a stand-in printing a hello and gseq lines 1..5 then sleeping: `next_line` gives the hello, `until_gseq(3)` the lines 1..3, `stop()` ends the child (its pid no longer runs) |
| | `test_follower_fails_on_a_line_that_is_not_json` and `..._on_a_gseq_past_the_mark` and `..._when_no_line_comes` (small timeout) | `RecordingError`, child stopped |
| | `test_wait_until_returns_the_first_value_and_times_out` | a probe returning `None` twice then a value returns it; one always `None` raises `timed out waiting for <what>` |
| | `test_worktree_facts_and_fake_log` | on a git repo in `tmp_path`: porcelain, sorted files, commits oldest first with their files, `stray` finding a `prompt.txt`; `fake_log` parses a written log and gives `[]` for a missing one |
| `test_masking.py` | `test_each_mask_replaces_its_values` gains four rows | `{"heartbeat_at": <iso>}` → `<heartbeat>`; the far limit line → `resets <day>, 8pm (UTC)`; the session line → `resets <clock> (UTC)`; `that is 68.3h away` → `that is <hours>h away` |
| | `test_a_heartbeat_takes_no_time_rank` | a body with `acquired_at` T1 and `heartbeat_at` T2 > T1, and `finished_at` T3: T1 and T3 are ranks 1 and 2 whatever T2 is |
| | `test_the_readme_lists_every_mask` | updated to fourteen names in order |
| `test_production_wiring.py`, `test_story_run.py`, `test_feed_contract.py` | per case, `test_<case>_check_passes_a_passing_value` and `test_<case>_check_names_each_failure` (table) | each failures function returns `[]` on a hand-built passing value and, per row, names the broken check (one row per must-leave-behind clause of its table row in B4). Hand-built values only |
| | `test_the_cases_are_registered` | every `CASES` name is in `SCENARIOS` and `CHECKS` |
| `test_recorder.py` | `test_scenarios_are_registered_in_order` (replaces the `['one_card_run']` assertion, `test_recorder.py` l. 161) | `list(SCENARIOS)` is the B6 order and `CHECKS` has the same keys |
| | existing tests | adjusted to format 2 bodies; meaning unchanged |
| `test_recordings.py` | `test_each_recording_passes_its_check` (parametrized over files) | `CHECKS[stem]` of each committed recording is `[]` (this replaces the one-card-only check) |
| | `test_the_map_names_every_am_test` | `TEST_MAP.md` has a row for each of the 26 function names of B5 (the names listed in the test), every scenario it names is in `SCENARIOS` or `NOT_RECORDED.md`, and every recorded scenario except `one_card_run` (which re-expresses no test of these three files) is named in it |
| | `test_the_race_case_keeps_properties_not_timing` | `feed_snapshot_race.json`'s `observed.properties` has the six names for each snapshot, all `true`, and its `streams` has exactly one follower |
| | existing tests | well-formed (format 2), canonical text, no raw varying value, registered stem, not in `NOT_RECORDED.md` |

**Proved by the record command, not by `pytest`.** That each case passes against the pin and that two passes are
byte-identical. Run `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder <names>`
for every new case and for `one_card_run`; a zero exit is the proof.

## README

- File list: `drive.py`, the three family modules, `TEST_MAP.md`.
- The format section describes format 2 (B1).
- The masks table gains the four masks of B3.
- A section **Families** lists each family, its cases and its `observed` names (one line each).
- A section **Order between workers** says what B4.3 says: which case races, what is left out of its recording and
  why, which properties are kept instead, and that every other case waits step by step.
- A section on `TEST_MAP.md`.

## Out of scope

- Other `am` e2e files (sibling cards of S2 and later stories), seam recordings, the CI job (design l. 193-204).
- Replay against `unlit` and wiring `as_unlit` into it (milestones 2 to 5).
- `test_real_harness*.py` (design l. 210).
- Any change to `unlit/`, `pyproject.toml`, `ruff.toml`, the profile, guards, CI, `fake_claude.py`, `sandbox.py`, or
  the pin checkout.
- The exact slept seconds of a usage-limit wait (not observable by command; B5).

## Verification before finishing

- `env -u UNLIT_PIN_AM uv run pytest tests/scenario -q`: all pass, no skips.
- `UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder` exits 0 (every scenario,
  two identical passes each), then `uv run pytest tests/scenario -q` again on the committed files.
- `git -C /home/mtts/Code/agent-manager-pin status --porcelain` is empty and its HEAD is `74cc2a0`; nothing under
  `~/.local` changed.
- `uv run pytest -q`, `uv run ruff check`, `uv run xarch check --strict` green with no new `enforcement` finding.
- The commit message lists every scenario recorded (`recorded: ... against am 74cc2a0, two identical passes each`),
  every case sent to `NOT_RECORDED.md` and why, and each mask added.

## Notes for the planner

- Suggested tasks, in order:
  1. Format 2 in `recording.py` with `test_recording.py`; `drive.py` (moved helpers plus `env`, `start_am`,
     `Follower`, `wait_until`, `run_section`, `fake_log`, `worktree_facts`, `data_home`) with `test_drive.py`;
     `one_card_run` on format 2; `test_recorder.py` adjusted; re-record `one_card_run`.
  2. The four masks and their tests, README masks table.
  3. `production_wiring.py` with its tests and recordings (needs the pin).
  4. `story_run.py` with its tests and recordings.
  5. `feed_contract.py` with its tests and recordings.
  6. `TEST_MAP.md`, `NOT_RECORDED.md`, README families and order sections, `test_recordings.py` additions.
- A task that records commits only what the command wrote. If a case cannot pass against the pin, it moves to
  `NOT_RECORDED.md` with its reason and the map row says so; do not weaken its checks to make it pass.
- The brief fields the wiring checks read (the result heading, `## feedback`, `## plan_hash`, the feedback title)
  are literal strings in the pin's `prompt.py`; copy them as constants in the family module with a docstring naming
  their source; do not import the pin.
- The usage-limit times must be computed in UTC at the moment the case writes its file, and the waited case's clock
  time must be strictly after the time `am` reads the line (pin `harness/claude_limits.py` takes a bare time as its
  next occurrence after now).
- Never `pkill`; every child is stopped by the pid the recorder recorded for it.
