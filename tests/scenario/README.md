# Scenarios

What `am` does on a whole run, recorded so `unlit` can be held to it.

- `fake_claude.py`: the scripted stand-in for `claude`, carried from `am`; its targeted hold (`FAKE_CLAUDE_HOLD_AT`)
  holds one named card in one named phase, or two cards in two phases.
- `sandbox.py`: a sandbox, a git repository that is a `brd` board, with private data folders and the stand-in first on
  `PATH`.
- `recording.py`: the recording format (`dump`, `load`, `problems`, `format_of`).
- `masking.py`: the masks applied to every recording before it is saved (`MASKS`, `mask`), and `as_unlit`.
- `drive.py`: what every scenario uses to drive `am` as a command and read what a run left behind: `run_am` (with `cwd=`) and
  `run_am_with_stdout` (the raw stdout too, for `--pretty`), `start_am` and `finish_am`, `kill_am` (a `SIGKILL` of `am`'s process group), `Follower` for `am watch --follow` (of every run,
  or of one with `target`; `interrupt` ends it as Ctrl-C does), `wait_until` and the waits it polls
  (`control_handled`, `lease_released`), `Holds` (the targeted holds of one scenario), the board and git readers,
  `run_section`, `fake_log`, `launches_by_card`, `milestone_args` and `worktree_facts`. It pins the terminal for
  `am` (`TERMINAL_VARIABLES` removed, `TERMINAL_PINS` set: 100 columns, no colour, `TERM=dumb`, UTF-8), and lets a
  scenario set one `AM_` variable, `AM_VERIFY_JSON` (`VERIFY_VARIABLE`), for `--verify-from-env`.
- `lanes.py`: the lane form of a recording whose lanes ran at once (`lane_form`), the board form of one whose runs ran
  at once (`board_form`), the watch form of an `am watch --all` read of such runs (`watch_form`), and the orders `am`
  fixes, kept as named properties (`order_properties` within a run; `story_before`, `spans_disjoint` and `phases_meet`
  between two runs).
- `recorder.py`: runs each scenario against the pinned `am` and writes its recording; `SCENARIOS` and `CHECKS` register
  every scenario and its check.
- `production_wiring.py`, `story_run.py`, `feed_contract.py`, `milestone_run.py`, `milestone_resume.py`,
  `parallel_milestone.py`, `board_run.py`, `board_comments.py`, `integrate.py`, `detached_run.py`,
  `detached_pause_resume.py`, `detached_board_pause_resume.py`, `live_control.py`, `agent_signals.py`,
  `harness_timeout.py`, `multi_process.py`, `store_contention.py`, `contract_run.py`, `contract_reads.py`,
  `contract_control.py`: the scenario families (see Families). `milestone_run.py` also holds what the milestone and
  board families share; `detached_run.py`, `detached_pause_resume.py` and `detached_board_pause_resume.py` also hold
  what the detached, live, signal and timeout families share; `board_comments.py` also holds the `brd` shim (see The
  brd shim). `multi_process.py` also holds what `store_contention.py` shares (the argv of `am`'s tests, two milestones
  started at once, their common checks); `store_contention.py` also holds `DbLock`, the child that holds `am.db`'s
  write lock.
- `contract_setup.py`: what the `contract_*` families share: the contract board, the setup runs (done, held, killed,
  canceled, a done milestone), `cancel_applied` (a held run is released only once it applied its cancel, so it stops
  at the next phase boundary), a second repository in the same store and the other folders a command names,
  `data_tree` (what a command created), the labelled `Log`, `Row` and the `Expect` each labelled command is held to.
- `recordings/`: one recording per scenario, committed.
- `seam_recording.py`: the seam recording format (`SEAMS_DIR`, `problems`).
- `seam_recorder.py`: runs each seam's driver against the pinned `am` and writes its seam recording; the launcher's
  cases (`LAUNCHER_CASES`) and their checks (`launcher_failures`).
- `seams/launcher_driver.py`: the launcher driver, run with the pin's interpreter.
- `seams/steps_driver.py`: the steps driver, run with the pin's interpreter.
- `steps_builders.py`: the builders the steps cases are written with (actions, runners, observations, checks).
- `steps_cases.py`: the steps seam's cases (`STEPS_CASES`, gathered from `steps_cases_<group>.py`, one module per group)
  and their checks (`CHECK_OPS`, `steps_failures`).
- `recordings/seams/`: one seam recording per seam, committed.
- `TEST_MAP.md`: each test of the pin's files the map covers against what proves it, with the findings first (see The
  test map).
- `pin_inventory.py`: the pin's test names the map lists, as literals, and the `NOT_RECORDED.md` names its rows cite.
- `map_checks.py`: the checks of the map (`map_failures`).
- `NOT_RECORDED.md`: the scenarios and seam cases that cannot be recorded, with the reason.

The gate's `uv run pytest -q` skips this folder (`norecursedirs` in `pyproject.toml`).

## Running the tests

```
uv run pytest tests/scenario -q
```

They need no `am` and no `UNLIT_PIN_AM`, and they never skip. They check every committed recording without running
`am`. They need `git`, `brd` (v0.1.0: `uv tool install git+https://github.com/paulomtts/brd@v0.1.0`) and `uv` on
`PATH`. Every test runs git with a private global config (`conftest.py`), so the host's own git identity is never
needed. CI runs them as the `scenario` job of `.github/workflows/ci.yml`, beside the `check` job and independent of it:
it installs `brd`, sets no `UNLIT_PIN_AM` and installs no `am`. A milestone lands only when both jobs pass.

## Recording

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder [SCENARIO ...]
```

```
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

## The format

A recording is one JSON object in `recordings/<scenario>.json`. Its text is always `recording.dump(value)`: keys
sorted, two-space indent, non-ASCII kept, one final newline. A diff between two recordings therefore reads line by
line. There are two formats: format 1 holds one finished run (`one_card_run`); format 2 holds any number of runs,
the lines of `am watch --follow` and what the scenario observed outside `am` (every family). The recorder writes a
body in format 1 when its keys are format 1's, and in format 2 otherwise; `problems` checks a recording against the
format it names.

Format 1:

| Key | Holds |
|---|---|
| `format` | `1` |
| `scenario` | the scenario's name, equal to the file's stem |
| `am` | `{"commit": <full sha of the pin's HEAD>}` |
| `cards` | the scenario's names for the cards it made, mapped to their ids |
| `commands` | every command the scenario ran, in order: `{"argv", "exit_code", "envelope", "stdout", "stderr"}`. `argv` leaves out `uv run --project <pin> am`. `envelope` is stdout parsed when it is one JSON object, with `stdout` null; otherwise `envelope` is null and `stdout` is the raw text |
| `events` | the run's events in order, each `{"seq", "gseq", "event", "story", "card", "phase", "attempt"}`; the payloads are in `reads.events` |
| `final_status` | `{"run", "stories": [{"card_id", "status", "subtasks": [{"card_id", "status", "phases": [{"name", "kind", "status", "attempts": [{"n", "status", "exit_code"}]}]}]}]}` |
| `board` | `before` and `after`: every card in `brd list`'s order, `{"id", "title", "status", "parent_id", "blocked_by", "comments": [{"author", "body"}]}`. `changes`: each card whose status or comments moved, `{"id", "title", "status": [before or null, after], "comments_added": [...]}` |
| `git` | `before` and `after`: `{"branches": {name: sha}, "log": {name: [{"sha", "parents", "subject", "body"}]}, "contains": {name: [branches merged into it]}, "worktrees": [{"path", "head", "branch"}], "status": <git status --porcelain>}`. `changes`: `{"created": [...], "deleted": [...], "moved": {name: [old, new]}}`. Branch names are short names such as `main` |
| `reads` | the reads made after the run: `{"status", "runs", "events", "logs": [...]}`, each a command entry |

Format 2 keeps `format` (`2`), `scenario`, `am`, `cards`, `board` and `git` as format 1 does, and:

| Key | Holds |
|---|---|
| `commands` | every `am` command the scenario ran to act or to read along the way, in order, each a command entry. The reads a wait polls with are not recorded, so the number of polls never reaches a recording |
| `streams` | each `am watch --all --follow` the scenario kept, in order: `{"argv", "lines"}`, `lines` every JSON line it read (the hello first) up to where it stopped |
| `runs` | each run the scenario recorded, in order: `{"run", "events", "final_status", "reads": {"status", "events", "logs"}}`; `events` and `final_status` as in format 1, `logs` possibly empty. May be empty (a refused run) |
| `listing` | the command entry of the final `am runs` (`--repo-dir <root>`, or `--all-projects` for the feed family) |
| `observed` | facts the scenario saw outside `am`'s output, by name (see Families) |

Recordings are masked: they hold placeholders, not `am`'s ids, timestamps, temporary paths, pids or host names. How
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

## Seam recordings

A seam recording holds what one seam of `am` returns for given inputs, recorded once against the pin so the part of
`unlit` that rebuilds that seam can be held to it before the whole-run recordings reach it. The first seam is the
launcher: given a command, a timeout and an isolation mode, what comes back. The second is the steps: given a
repository, a board or a plan folder built in a known state, what a step's public function returns and what the
repository, board or folder holds afterwards.

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.seam_recorder [SEAM ...]
```

The pin, the exit codes and an unknown name behave as for the record command above (an unknown name fails with
`unknown seam: <name>; known: launcher, steps`). Each seam has a driver under `seams/`, the one kind of file that imports
`agent_manager`: it calls only the seam's public functions, takes plain data and prints plain data, and is never
imported by a test. The recorder runs it as `uv run --project $UNLIT_PIN_AM python seams/<driver> <request.json>`,
with private data folders, in a session of its own, twice, each time in a fresh temporary folder. Both answers are
checked against the seam's cases, masked as scenarios are (see Masking), and the seam recording is written only when
both pass and their masked texts are identical; otherwise nothing is written and the old file is left as it was.

A seam recording is one JSON object in `recordings/seams/<seam>.json`, its text always `recording.dump(value)`:

| Key | Holds |
|---|---|
| `format` | `1` |
| `seam` | the seam's name, equal to the file's stem |
| `am` | `{"commit": <full sha of the pin's HEAD>}` |
| `cases` | one per case, in the driver's order: `{"id", "call", "given", "returned", "raised", "observed"}`. `given` is the case's input as requested; `raised` is null or `{"type", "message"}`, and `returned` is null when it is not; `observed` is what the driver saw besides the answer (the log, whether a hook ran, whether a process tree is gone) |

In `given` and in what the driver prints, `<python>` stands for the pin's interpreter and `<case>` for the case's own
folder; in the steps seam, `<card:NAME>` stands for the id of the board card a case made under `NAME`. The launcher's
isolated cases run real `bwrap` and `unshare`, so recording it needs a host where both run; on another host those
cases fail their checks and nothing is written. The tests read the committed seam recordings without `am`.

The steps seam's `given` is `{"do": [action, ...], "observe": {...}}`: plain-data actions build a repository, a board
or a plan folder (`repo`, `git`, `commit`, `write`, `board`, `card`, ...), call actions call a step's public function
(`call`, `threads`, `holding`), and `observe` names what the driver reads afterwards with plain `git`, the files and
`brd` (branches, commits, refs, worktrees, files, board statuses). `returned` is one entry per call,
`{"returned": value}` or `{"raised": {"type", "message", "attributes"}}`; a case whose setup failed has `raised`
`{"type": "SetupError", ...}` instead. The steps driver needs `git`, `brd` and `uv` on `PATH`. Every driver runs git
with a private global config (the identity `scenario tests <scenario@example.com>`, no signing), no system config, no
inherited `GIT_` variable, and the fixed author and committer date `2026-01-01T00:00:00 +0000`, so both passes make
the same commits.

## Masking

Before a recording is saved, every value that differs between two passes of one scenario is replaced by a
placeholder. The masks, in the order `mask` applies them:

| Mask | Matches | Placeholder |
|---|---|---|
| `heartbeat` | the string value of a field named `heartbeat_at` (`null` stays), replaced before times are ranked | `<heartbeat>` |
| `claim-holder` | inside any string value, the holder a `ClaimedError` message names, `(pid <digits> on <host>, heartbeat <number>s ago)`: `<host>` has no `,`, `(`, `)` or whitespace, `<number>` an optional fraction | `(pid <pid> on <host>, heartbeat <age>s ago)` |
| `run-is-live` | inside any string value, the holder a `RunIsLiveError` message names, `in pid <digits> on <host> (heartbeat <number>s ago)`: `<host>` has no `(`, `)` or whitespace, `<number>` an optional fraction | `in pid <pid> on <host> (heartbeat <age>s ago)` |
| `dead-lease` | inside any string value, the holder a `DeadRunError` message names for a dead lease, `held by pid <digits> on <host>, last heartbeat <digits>s ago`: `<host>` has no `,` or whitespace. Neither `claim-holder` nor `run-is-live` matches that text, and neither is widened | `held by pid <pid> on <host>, last heartbeat <age>s ago` |
| `lane-time` | in a body whose `observed.order` is `"lanes"` only, every ISO time `time` would match, unranked | `<lane-time:FORM>` |
| `temp-root` | the sandbox's temporary folder, as given and resolved, anywhere in a string | `<tmp>` |
| `board-file` | a detached board's file stem, `\d{8}T\d{6}Z-[0-9a-f]{64}` (the stamp, then the sha256 of the resolved root), as a whole token | `<board:N>` |
| `backup-stamp` | the file name of `am backup`'s default target, `am-\d{8}T\d{6}Z.db`, as a whole token: the stamp is neither a run id (no `-8hex`) nor an ISO time. `contract_backup` keeps `observed.default_stamp_near`, that the raw stamp lay between the times read just before and just after the command | `am-<stamp>.db` |
| `run-id` | `am`'s run id, `\d{8}T\d{6}Z-[0-9a-f]{8}`, as a whole token | `<run:N>` |
| `uuid` | a lowercase canonical uuid, as a whole token | `<uuid:N>` |
| `uuid-short` | the first 8 hex of a uuid found in the same recording, as a whole token | `<uuid8:N>` |
| `time` | an ISO date and time, with `T` or a space, an optional fraction and an optional `Z` or `±hh:mm`, as a whole token | `<time:N:FORM>` |
| `sha` | 40 lowercase hex, as a whole token | `<sha:N>` |
| `hex32` | 32 lowercase hex, as a whole token (lease tokens, store ids) | `<hex32:N>` |
| `timeout-seconds` | a decimal number with a fraction (`\d+\.\d+`) standing exactly between `timed out after ` and ` seconds`: the time a timed-out command had left | `<seconds>` |
| `stale-stamp` | the UTC stamp (`\d{8}T\d{6}Z`) of a preserved stale branch's ref, standing right after `/<8 lowercase hex>-` and followed by no letter, digit or `-` (`docs_commit` names the ref `refs/am/stale/<branch>/<tip[:8]>-<stamp>`) | `<stamp>` |
| `docs-scratch` | the 8-character random suffix (`[A-Za-z0-9_]{8}`) of the scratch folder `docs_commit`'s backfill makes with `tempfile`, standing right after `/agent-manager-docs-commit-` and followed by no letter, digit or `_` | `<scratch>` |
| `pid` | the integer value of a field named `pid` | `<pid:N>` |
| `host` | the string value of a field named `host` | `<host>` |
| `duration` | the number value of a field named `duration` (`null` stays) | `<duration>` |
| `limit-reset-day` | the day in a usage-limit line, `resets <Mon> <d>`, as a whole token | `resets <day>` |
| `limit-reset-clock` | the clock time in a usage-limit line, `resets <h>:<mm><am\|pm> (UTC)`, as a whole token | `resets <clock> (UTC)` |
| `limit-away` | the distance to a usage-limit reset, `that is <N>.<N>h away`, as a whole token | `that is <hours>h away` |
| `harness-killed` | the seconds a killed harness's detail names, `killed after <N>.<N>s`, as a whole token | `killed after <seconds>s` |
| `store-busy-elapsed` | the seconds a `StoreBusyError` message names, `over <N>.<N> s`, as a whole token | `over <seconds> s` |
| `control-claims` | the `claims` list of an object whose keys are exactly `lease`, `requests` and `claims` (`am status`'s control block) | the same items, sorted once masked |

A whole token is neither preceded nor followed by an ASCII letter or digit. `N` counts from 1 per mask and per
recording, in order of first appearance (object keys before their values); a short uuid takes its uuid's `N`. A
time's `N` is the rank of its instant, earliest first, a time without a zone read as UTC; `FORM` is `iso-z`,
`iso-offset`, `iso-naive`, `space-z`, `space-offset` or `space-naive`. One raw value gets one placeholder
everywhere: as a value, inside a longer string, or as a key. Masking that would merge two keys of one object fails.

A value that varies and no mask covers gets a new, narrow, named mask, by a pull request that says why; an existing
mask is never widened for it. Why `heartbeat`, `claim-holder`, `run-is-live`, `lane-time`, `board-file`, the
usage-limit masks, `harness-killed`, `store-busy-elapsed` and `control-claims` exist:

- `heartbeat`: a live lease's heartbeat moves every 5 seconds, so where it lands among the run's times depends on
  timing; masked first, it takes no time rank and shifts no other.
- `claim-holder`: when a board is refused because a live run holds one of its cards, `am` names the holder's pid,
  host and heartbeat age inside the message; all three differ on every pass. The run id beside them is masked by
  `run-id`. That the pid is the live holder's is kept as the raw property `holder_is_the_lease` (`board_claim_refused`).
- `run-is-live`: `am resume` of a run another live process holds is refused with a `RunIsLiveError` naming the holder's
  pid, host and heartbeat age, in a shape `claim-holder` does not match (`in pid N on H (heartbeat Xs ago)`, no comma);
  `claim-holder` is not widened for it. The run id in the same message is masked by `run-id`.
- `lane-time`: `time` numbers instants by rank across the whole recording; when two lanes run at once their instants
  interleave differently on each pass, so every rank after the first cross-lane step would shift. The orders that are
  real are kept as the lane form's properties, computed from the raw times before masking (see Order between
  processes).
- `board-file`: a detached board names its log and report after a stem of its own, the clock stamp then the sha256 of
  the sandbox's resolved root; both differ on every pass, and `run-id` needs exactly 8 hex, so it does not match. One
  stem keeps one placeholder, so a check still sees the log and the report share it.
- `limit-reset-day`, `limit-reset-clock`: a usage-limit line names a reset relative to the moment it is recorded (three
  days on; the next minute).
- `limit-away`: `am` says how far the reset is, to a tenth of an hour, from its own clock.
- `harness-killed`: a harness killed at its timeout is described with the seconds it ran, to a tenth (`killed after
  60.1s`), measured by `am`'s own clock. Whole seconds and the rest of the detail are kept.
- `store-busy-elapsed`: a write that stayed busy past `am`'s retry budget is described with the seconds since its first
  attempt, to a tenth (`over 30.1 s`), measured by `am`'s own clock. The attempt count and the budget are kept.
- `control-claims`: `am status` lists a live lease's claims ordered by their raw keys (`ORDER BY key`), which hold
  card ids; once the ids are masked that order is random. Only this block is sorted: a `lease_acquired` event lists
  its claims in census order, which is kept.

## `as_unlit`

`masking.as_unlit(value)` turns what `am` prints about itself into what `unlit` will print, in every string and key:
`am-key:` becomes `unlit-key:`; `AM_` at the start of a word and before an uppercase letter becomes `UNLIT_`; the
word `am` (not part of a longer word or of a name joined by `_` or `-`) becomes `unlit`. A whole recording keeps its
top-level `am` key and the pin's commit under it. It is never applied on save, so a recording says `am`; the replay
applies it when it compares `unlit` with a recording.

## Families

Each family is one module with its case table `CASES` (each case's setup and what it must leave behind) and one check
per case, registered in `recorder.CHECKS`. A scenario raises on the first failure of its check, so it is recorded only
when it passes against `am`; `test_recordings.py` runs every check again on the committed recordings, without `am`.

| Family | Cases | `observed` |
|---|---|---|
| `production_wiring.py`: one `am run --card` of the subtask `Subtask` | `wiring_card_run`, `wiring_critic_spec_once`, `wiring_critic_plan_once`, `wiring_critic_spec_twice`, `wiring_critic_both_once`, `wiring_ignored_documents`, `wiring_usage_limit_far`, `wiring_usage_limit_waited` | `launches` (the stand-in's log), `worktree` (its path, status, files, commits over `main`, run files left in it), `documents` (the spec and plan paths from their results, whether each is on disk, the plan's hash), `budget` (the critic file after the run), `limit` (the usage-limit file after the run and the reset it named) |
| `story_run.py`: `am`'s milestone board, A (a1, a2), B blocked by A (b1), C blocked by B (c1) | `story_blocked_refused`, `story_two_in_sequence`, `story_detached_pause_resume` | `runs_dir` (the run folders left), `between` (board statuses and branch tips between the two runs), `launches`, `report` (a detached run's `report.json`) |
| `feed_contract.py`: writes are `am run --card` on fresh subtasks that escalate at a usage limit at once | `feed_snapshot_race`, `feed_cursor_above_head`, `feed_cursor_at_head`, `feed_replaced_larger`, `feed_replaced_smaller`, `feed_from_now`, `feed_refusals`, `feed_since_seq_resume` | `properties` (the race case only) |
| `milestone_run.py`: `am`'s milestone board (as `story_run.py`) and its two-story board, A (a1) and B (b1) | `milestone_review_fail_relaunch`, `milestone_card_killed_in_plan`, `milestone_parked_continues` | `launches` (one `launches_by_card` per run), `between` (what a stop or a kill left: branches, b1's worktree status, c1's board status, or the launches), `properties` (the lane case) |
| `milestone_resume.py`: `am`'s merged-base board, A (a1) and B (b1) independent, C (c1) blocked by both, D (d1, d2, d3) | `resume_killed_milestone` | `launches`, `between` (the base's tip and merge count, the branches and the launches after the kill), `worktrees` (c1's and d3's status after the resume), `remotes`, `properties` |
| `parallel_milestone.py`: `am`'s parallel board, A (a1, a2) and B (b1, b2) independent, C (c1) blocked by A | `parallel_two_lanes`, `parallel_one_lane`, `parallel_relaunch_after_escalation` | `launches`, `rendezvous` (how many implement markers were left), `done_first` (the subtasks done after the escalation), `properties` |
| `board_run.py`: `am run --board` over milestones of one story and one subtask each, as `am`'s `_milestone` builds them | `board_two_independent`, `board_blocked_pair`, `board_escalated_blocks_dependent`, `board_one_slot`, `board_claim_refused`, `board_two_blockers_refused`, `board_stacks_on_blocker`, `board_three_chain`, `board_relaunch_stacks` | `launches` (one `launches_by_card` per run), `run_dirs` (the run folders, in the payload's run order), `properties` (one set per run, the cross-run ones on the last), `rendezvous`, `b1_before` (b1's board status before the board ran), `b_worktree` (whether b1's worktree is left and holds A's commit), `between` (what the claim case read around the refused board, or what the relaunch case read between its two boards), `holder_is_the_lease` |
| `board_comments.py`: `am`'s milestone board (as `story_run.py`) behind the `brd` shim | `board_down_comments` | `launches`, `between` (the board after the run with comments down), `after_second` (the board after the first relaunch) |
| `integrate.py`: `am`'s two-story board, A (a1) and B (b1) independent, with files seeded on `main` and the implement-edits marker | `integrate_clean`, `integrate_conflict_resolved`, `integrate_red_suite` | `launches`, `properties`, `files` (the clean case's files on `m3-integrate`), `shared` (`shared.txt` in the integration worktree and on the branch), `worktree_status` (the integration worktree's), `merge_in_progress`, `base_suite` (`check.py` on the seeded `main`), `suites` (`check.py` in a1's, b1's and the integration worktree), `remotes`, `remote_refs` |
| `detached_run.py`: `am`'s milestone board (as `story_run.py`), a1's implement held while the case looks at the live child | `detached_milestone`, `detached_board` | `run_dir` or `boards_dir` (where `am` writes the run's or the board's files), `held` (the child's pid alive, a session leader, and for the board whether its report existed before the release), `log_mode` and `report_mode` (`"0o600"`), `report` (the parsed report), `digest_matches` (the board's stem names this project) |
| `detached_pause_resume.py`: `am`'s milestone board, a1's implement held; one follower of the run, started once a1 is held | `detached_milestone_pause_resume` | `report` (the paused life's `report.json`), `runs_dir` (where the hello must say the runs are), `interrupt` (the follower's exit code and stderr after `SIGINT`) |
| `detached_board_pause_resume.py`: `am`'s `two_milestone_board`, first (A, B) and second (C, D), each story one subtask; a1's implement held | `detached_board_pause_resume` | `run_of` (first's and second's run), `runs_dir`, `report` (the board's report), `report_unchanged` (the resume did not rewrite it), `interrupt`, `properties` (one set per run, with `stream_equals_read` and `stream_seqs_increase`) |
| `live_control.py`: `am`'s two-story board, A (a1) and B (b1); b1 drawn after a1 for the reset case; a1's `plan` held, `am` in the foreground | `live_pause_resume`, `live_cancel_relaunch`, `live_reset_relaunch` | `launches_*` (`launches_by_card` after the pause or cancel, after the refused resume, after the resume or relaunch), `branches_*` (the local branch names at those points), `worktree_before`, `worktree_removed`, `branch_kept`, `worktree_after` (the reset case's a1 worktree), `properties` |
| `agent_signals.py`: `am`'s milestone board, story A (a1, a2); a1's implement held; a sleeper holding the per-pass verify text `test -n am-a6-<hex>` | `signals_unisolated_detached`, `signals_bwrap_foreground`, `signals_bwrap_detached` | `engine` (the five neutral command-line facts), `held` (the engine alive, and when detached a session leader and the envelope's pid), `stand_in` (the sleeper alive while held, its exit code at the end), `pkills` (each implement's pkill record), `report` (detached cases) |
| `harness_timeout.py`: `am`'s milestone board; a1's `explore` held and never released, the run and its resume under `--harness-timeout 60` | `timeout_killed_and_resumed` | `held_first` (a1's explore hold file existed after the first run), `killed` (for each explore attempt, whether its raw duration lay from the 60 s timeout to below the hold's 120 s give-up) |
| `multi_process.py`: `am`'s milestone board (as `story_run.py`) or its `two_milestone_board` (as `detached_board_pause_resume.py`), prefixes `m10`, `m10a`, `m10b`; a1's implement held in the held cases; one card for the refused console seam | `multi_repo_dir_refused`, `multi_claimed_card_refused`, `multi_two_prefixes`, `multi_prefix_in_use_refused`, `multi_resume_takes_over` | `launches`, `between` (the branches, and for the claim case the worktrees, read right after the refusal), `lease_in_group` (the held lease's pid is in the `uv` child's process group), `stand_in_apart` (the held stand-in is not), `arrived` (how many implement markers were left), `properties` (one set per run, `implements_meet` on first's) |
| `store_contention.py`: the milestone board for the busy case, the `two_milestone_board` for the two-process case | `store_two_processes_in_order`, `store_busy_exit_3` | `launches`, `arrived`, `properties`, `store` (the four journal facts: `seqs_from_one`, `gseqs_increase`, `gseqs_disjoint`, `gseqs_interleave`) |
| `contract_run.py`: the contract board, M (story S: s1-s4) and a loose card; a held run of s2; a run of s3 with no `--verify` | `contract_am`, `contract_run` | `labels` (one per command), `created` (what each probed command added under the data folder), `names` (the run and card ids fragments name) |
| `contract_reads.py`: the contract board; R (s1) and, for status and runs, B (t1) in a second repository sharing the store | `contract_status`, `contract_runs`, `contract_events`, `contract_logs`, `contract_watch`, `contract_backup` | `labels`, `created`, `pretty` (whether a `--pretty` command printed its envelope indented by two with sorted keys), `names`, `store_created` (am.db made by the first run), `size_matches` (an explicit backup's size), `default_stamp_near` (the default backup's raw stamp lay while the command ran) |
| `contract_control.py`: the contract board (and for resume a second milestone tree MM > MS > ms1); D done, C canceled, K killed, MD a done milestone, L held, Q resumed and canceled mid-phase | `contract_resume`, `contract_pause`, `contract_cancel`, `contract_reset` | `labels`, `created`, `names` |

`wiring_usage_limit_waited` waits out a real reset (the next minute plus `am`'s 60 s margin), so each of its passes
takes one to two and a half minutes.

The milestone families' cases take one to a few minutes per pass: each runs a whole milestone, and the two killed runs
also wait for the orphaned stand-in to finish before they resume.

A board case takes well under a minute per pass, though it runs several milestones, each a whole run; the comments case
runs the milestone board three times.

The red integrate case verifies with `python3 -B check.py`, not `am`'s own `shlex.join([sys.executable, ...])`: an
interpreter path is a machine path, and it would reach the argv, the run's config and the escalation detail.

`timeout_killed_and_resumed` waits out two real 60 s harness timeouts (the CLI's floor), so each of its passes takes
about two minutes. The signal cases need `bwrap` on `PATH` and able to start; without it they fail recording, never
skip.

`store_busy_exit_3` runs with `am`'s default retry budget (a 30 s busy timeout, 5 attempts within a 10 s deadline):
`am`'s own test shortens it through a custom `-c` entry, and no flag or `AM_` variable sets it, so each pass takes a
few minutes. The foreign lock is a child process the recorder starts (`store_contention.DbLock`): it opens `am.db` under
the sandbox's data folder and holds `BEGIN IMMEDIATE` until released. That is setup, not a read: it reads no table of
`am`'s. It is flagged here for the maintainer as the one place a recording touches `am`'s database file directly.

## Order between processes

Most cases wait for each step before the next: a command's exit, a file the stand-in writes (a held phase's marker),
a status read that `wait_until` polls, or a line a follower prints. No case sleeps to order anything. Two kinds of case
do not run one step at a time.

`feed_snapshot_race` races, as `am`'s own test does: it takes a snapshot (`am runs --all-projects`) and starts a
follower from its `as_of_seq` while a write runs in the background. Where that snapshot lands, which runs it lists and
what its follower reads depend on timing, not on `am`. So the recording keeps neither that snapshot nor that
follower's lines: `commands` holds the two writes, the snapshot taken after the write and the final one-shot
`am watch --all`; `streams` holds the follower started after the write; `runs` holds both writes' runs. The contract
is kept instead as `observed.properties`, for each snapshot, every one of `feed_contract.RACE_PROPERTIES` computed from
the raw reads: `cursor_within_bounds`, `listing_matches_cursor`, `hello_agrees`, `feed_is_the_rest`, `partition` and
`since_seq_agrees`, each `true` in a passing recording.

The lane-form cases (`milestone_parked_continues`, `resume_killed_milestone`, `parallel_two_lanes`,
`parallel_relaunch_after_escalation`) run two or three stories at once. Within one lane `am` fixes the order: its
subtasks run one after the other, each through its phases in order. Between lanes it does not. Such a recording is
written in the lane form (`lanes.lane_form`), marked `observed.order: "lanes"`:

- each run's events, and the events of its `am events` read, are sorted by lane: the run's own events (`story` null)
  first, then each story in census order. Each lane keeps its own order; `seq` is renumbered 1..n, and `gseq` takes
  the run's raw `gseq`s in order;
- each git log is in graph order: depth first from the branch's tip, a first parent before a second;
- the linked worktrees follow the main one, sorted by branch, then path;
- nothing is dropped.

Their times are masked by `lane-time`, unranked, since ranks would shift with the interleaving. Every order between
lanes that `am` does promise is kept as a named property in `observed.properties`, one set per run. Each is computed
from the raw `am status` and `am events` reads before masking, and each is `true` in a passing recording:
`events_strictly_increasing`, `phases_in_order`, `subtasks_in_order` and `stories_after_blockers` for every lane-form
run, and the case-specific `implement_overlap`, `phase_lines_interleave` and `no_journal_file` (`parallel_two_lanes`).
`parallel_one_lane` runs one lane at a time and is recorded plainly, keeping `a_before_b` (story A ends before story B
starts) as its property.

The three integrate cases are in the lane form too: their two lanes, A and B, run at once under the default four
slots, and no case passes `--max-concurrent`, since that would change what is recorded. The merge order, A then B, is
fixed by `am` and is not touched by the lane form: it is kept in `integrated.merged` and in the graph-ordered log of
`m3-integrate`. In `integrate_conflict_resolved`, `stories_after_blockers` is given the synthetic `integrate` story as
blocked by A and B, so the property keeps that the resolver's story starts only after both lanes end; the lane form
alone, which places its events after A's and B's, would not show it.

Holds pin a point between processes that `am` does not fix. In `milestone_parked_continues` the holds are `am`'s own:
a1's review waits until b1 is in `plan`, and b1's plan waits until a1 is escalated. In
`parallel_relaunch_after_escalation`, `am`'s test reads where lane B parks out of the report; the case pins it
instead: a1's review waits until b1 is done and b2 is inside `explore`, and b2's explore waits until a1 is escalated.
`milestone_card_killed_in_plan` and `resume_killed_milestone` hold the stand-in inside a phase, `SIGKILL` `am`, release
the orphan and wait for its log line, then resume. Both start their first `am run` with `--isolation none`: under
`bwrap` (`--die-with-parent`), the held stand-in would die with `am` and never finish. `am resume` keeps the recorded
launcher.

`am run --board` runs one milestone run per milestone, all in one store. `board_two_independent`,
`board_escalated_blocks_dependent` and `board_one_slot` dispatch two milestones in one level, and which one takes a slot
first is not fixed, even under one slot (`am`'s own one-slot test accepts either order). Such a recording is written in
the board form (`lanes.board_form`), also marked `observed.order: "lanes"`:

- `runs` is put in the payload's run order (the `run_id` of each dispatched entry of `data.milestones`, then any other
  run of the case); each run keeps its own events in `am events`' order and its `seq`, and `gseq` is renumbered over
  the runs in that order, as is each run's `am events` read;
- the `am runs` listing and `observed.run_dirs` are sorted by that order;
- git is formed as in the lane form;
- nothing is dropped. `head` and every `as_of_seq` are read once, after every run, and are kept as they are.

Their times are masked by `lane-time`. Within a run `am` fixes the order (one lane at a time, each milestone having
one story with one subtask); between runs it keeps only the orders its own tests assert, each kept as a property
computed from the raw `am status` of both runs: `blocker_before_dependent` (`board_blocked_pair`,
`board_stacks_on_blocker`), `a_before_b` and `b_before_c` (`board_three_chain`), `spans_disjoint` (`board_one_slot`)
and `implements_meet` (`board_two_independent`). The other board cases dispatch one milestone at a time and are
recorded plainly.

The payload's order is fixed: `am` orders a board's levels and milestones by `brd`'s root order, which is the
milestones' creation order. `build_two_blocker_board` draws B's id again until it sorts after A's, as the merged-base
board does, so C's `blocked_by` and the refusal naming it are in one order. `board_claim_refused` pins its order with a
hold: the card run holding b1's claim waits in `explore` while the board is refused and read around.

One order comes from the board itself: `brd` reports `blocked_by` sorted by card id, and ids are random, so
`build_merged_base_board` draws B's id again until it sorts after A's. Every pass then merges C's base from A then B.

The detached and live cases hold a1 with a targeted hold and send their control while it is held. Each follower that
must print a fixed hello starts at a still point: in `detached_milestone_pause_resume`, once a1 is held and nothing
else runs; in `detached_board_pause_resume`, once a1 is held, story B is done and second's run has ended. Then the
journal does not move, so the hello's `head` is the same on every pass. `am`'s own tests start the follower right after
the detach. The live cases and the board pause case wait for story B (and, on the board, second's run) to finish
before the control; in `am`'s tests b1 and second's run may be anywhere when the control lands, so what parks would
change from pass to pass. The map says so in each row.

`detached_board_pause_resume` runs two milestones at once, two stories in each, and is written in the lane form, then
the board form, then the watch form (`lanes.watch_form`): in its `am watch --all --follow` stream and its one-shot
`am watch --all` read, the hello stays first, the event lines are grouped by run in the payload's order, each run's
lines are sorted by lane, and `gseq` is renumbered over the runs as the board form renumbers them; its `am runs` reads
are sorted by that order. Lines equal in the raw stream and the raw read stay equal; the renumbering of `seq` and
`gseq` would hide a raw difference in those two fields, so the case keeps `stream_equals_read` and
`stream_seqs_increase`, computed from the raw lines before forming, among its properties. The live cases run their
two lanes at once and are in the lane form.

`live_reset_relaunch` draws b1 again until its id sorts after a1's, as the merged-base board does for B: `am reset`
lists its cards by card id. `signals_unisolated_detached` runs detached where `am`'s test runs in the foreground: the
recorder's foreground `am` is a child of `uv`, which keeps the verify text in its own command line, so the agent's
`pkill -f` on it would signal `uv`; detached, `uv` has exited before a1 is released.

`multi_two_prefixes` and `store_two_processes_in_order` run two `am` processes at once, one milestone each. Each
process's own order is fixed (one slot, one lane at a time); the order between them is not. So both are written in the
lane form, then the board form, in the order of the two commands' own run ids. What `am` promises across them is kept
as properties computed from the raw reads before forming: `implements_meet` (the two processes were inside `implement`
at once), the four `observed.store` facts (each run's `seq` is 1..n and its `gseq` strictly increases, the two runs'
`gseq`s are disjoint and interleave), and the rendezvous count. The held `multi_*` cases and `store_busy_exit_3` run one
`am` run at a time beside short commands that wait for it, and are recorded plainly.

A real difference still fails. A property turns `false`, a lane's own order changes, or a count, a status or an
envelope differs. A difference the two-pass check still finds is reported, never masked.

## Help and usage text

The `contract_*` families record what a person at the command line sees: each command's `--help`, each usage error
and each refusal. Help and usage errors are recorded as printed, rendered by Typer through Rich at 100 columns with no
colour (`drive.TERMINAL_PINS`); a recording that shows ANSI escapes or another width means the pins are wrong, and the
pins are fixed, never the text masked. A check reads help and usage text flattened: every `│` read as a space, every
run of whitespace as one. `as_unlit` renames `am` to `unlit` but cannot re-wrap a boxed panel, so the replay
(milestones 2 and 5) compares help text after normalising the box and the padding; that normalisation is the
replay's, not the recording's.

Two facts of `am` these recordings hold, which the card first said otherwise:

- A usage error exits 2, with its text on stderr and no envelope. The envelope's exit codes are 0, 1 and 3; exit 2 is
  outside it.
- A missing `--verify` is not refused: `am run` without `--verify` or `--allow-no-verification` records an empty suite
  and escalates at explore's verification gate (exit 1, ok true, `blocked=verification`). `am resume` without
  `--verify` uses the recorded suite; resuming that escalated task run is refused as `NotResumableError` because
  nothing is in flight.

## The test map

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

## The brd shim

`board_comments.BrdShim(sandbox)` writes a `brd` into the sandbox's `bin` folder, first on its `PATH`. While the flag
file `<sandbox>/brd-down` exists (`down()`), it fails every `brd comment ...` call with exit 1, no stdout and
`brd shim: the board is down for comments` on stderr, which `am` reads as the board being down; every other call, and
every call once the flag is gone (`up()`), is handed to the real `brd`, whose absolute path is baked in when the shim is
written. The switch is a file, not a variable, because only the stand-in's `FAKE_CLAUDE_*` variables reach `am`. The
recorder's own `brd` reads go through the shim too; they never call `brd comment`, so they are unaffected.

## NOT_RECORDED.md

A scenario that cannot be made to pass against `am`, or whose check only `am`'s private tables could answer, is not
recorded. It gets one entry in `NOT_RECORDED.md` instead:

```
## <scenario name>

What fails, and why.
```

A seam case is listed the same way under `## launcher: <test>`, naming the test of `am`'s
`tests/harness/test_launcher.py` that the launcher driver cannot reproduce from outside `am`, or the case that could
not be made to pass. The steps seam's entries are `## steps: <test>` for a test of `am`'s `tests/steps/` that is not
recorded at all, and `## steps, in part: <test>` for one recorded with a part left out or changed, saying what.

The file exists only when it has an entry. A scenario entry's name is the scenario's, never one that is also
recorded.
