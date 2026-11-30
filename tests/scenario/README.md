# Scenarios

What `am` does on a whole run, recorded so `unlit` can be held to it.

- `fake_claude.py`: the scripted stand-in for `claude`, carried from `am`.
- `sandbox.py`: a sandbox, a git repository that is a `brd` board, with private data folders and the stand-in first on
  `PATH`.
- `recording.py`: the recording format (`dump`, `load`, `problems`, `format_of`).
- `masking.py`: the masks applied to every recording before it is saved (`MASKS`, `mask`), and `as_unlit`.
- `drive.py`: what every scenario uses to drive `am` as a command and read what a run left behind: `run_am`, `start_am`
  and `finish_am`, `Follower` for `am watch --follow`, `wait_until`, the board and git readers, `run_section`,
  `fake_log` and `worktree_facts`.
- `recorder.py`: runs each scenario against the pinned `am` and writes its recording; `SCENARIOS` and `CHECKS` register
  every scenario and its check.
- `production_wiring.py`, `story_run.py`, `feed_contract.py`: the scenario families (see Families).
- `recordings/`: one recording per scenario, committed.
- `TEST_MAP.md`: each re-expressed `am` test against the scenario that proves it (see The test map).
- `NOT_RECORDED.md`: the scenarios that cannot be recorded, with the reason.

The gate's `uv run pytest -q` skips this folder (`norecursedirs` in `pyproject.toml`).

## Running the tests

```
uv run pytest tests/scenario -q
```

They need no `am` and no `UNLIT_PIN_AM`, and they never skip. They check every committed recording without running
`am`.

## Recording

```
UNLIT_PIN_AM=/home/mtts/Code/agent-manager-pin uv run python -m tests.scenario.recorder [SCENARIO ...]
```

`UNLIT_PIN_AM` must name a clean git checkout of `am` at commit `74cc2a0`. When it is unset, names another folder,
or the checkout is dirty or at another commit, the command fails with exit 1 and says why. It never skips. With no
names it records every scenario; an unknown name fails with exit 2.

Each scenario runs twice, each time in a fresh temporary sandbox, which is removed afterwards. `am` runs as
`uv run --project $UNLIT_PIN_AM am ...` with the sandbox's data folders, so the maintainer's own `am` and boards are
never read or written. Both passes are masked (see Masking), and the recording is written only when both pass their
checks and their masked texts are identical. A failing pass, or two passes that differ, is reported as
`<name>: <reason>` with exit 1 (a difference as `the two passes differ` and the first lines of their diff), and the
old recording is left untouched.

The command never edits the pin checkout. Do not install `am` with `uv tool install` for it.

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

Recordings are masked: they hold placeholders, not `am`'s ids, timestamps, temporary paths, pids or host names. After
milestone 0 a recording changes only by a pull request that says why.

## Masking

Before a recording is saved, every value that differs between two passes of one scenario is replaced by a
placeholder. The masks, in the order `mask` applies them:

| Mask | Matches | Placeholder |
|---|---|---|
| `heartbeat` | the string value of a field named `heartbeat_at` (`null` stays), replaced before times are ranked | `<heartbeat>` |
| `lane-time` | in a body whose `observed.order` is `"lanes"` only, every ISO time `time` would match, unranked | `<lane-time:FORM>` |
| `temp-root` | the sandbox's temporary folder, as given and resolved, anywhere in a string | `<tmp>` |
| `run-id` | `am`'s run id, `\d{8}T\d{6}Z-[0-9a-f]{8}`, as a whole token | `<run:N>` |
| `uuid` | a lowercase canonical uuid, as a whole token | `<uuid:N>` |
| `uuid-short` | the first 8 hex of a uuid found in the same recording, as a whole token | `<uuid8:N>` |
| `time` | an ISO date and time, with `T` or a space, an optional fraction and an optional `Z` or `±hh:mm`, as a whole token | `<time:N:FORM>` |
| `sha` | 40 lowercase hex, as a whole token | `<sha:N>` |
| `hex32` | 32 lowercase hex, as a whole token (lease tokens, store ids) | `<hex32:N>` |
| `pid` | the integer value of a field named `pid` | `<pid:N>` |
| `host` | the string value of a field named `host` | `<host>` |
| `duration` | the number value of a field named `duration` (`null` stays) | `<duration>` |
| `limit-reset-day` | the day in a usage-limit line, `resets <Mon> <d>`, as a whole token | `resets <day>` |
| `limit-reset-clock` | the clock time in a usage-limit line, `resets <h>:<mm><am\|pm> (UTC)`, as a whole token | `resets <clock> (UTC)` |
| `limit-away` | the distance to a usage-limit reset, `that is <N>.<N>h away`, as a whole token | `that is <hours>h away` |
| `control-claims` | the `claims` list of an object whose keys are exactly `lease`, `requests` and `claims` (`am status`'s control block) | the same items, sorted once masked |

A whole token is neither preceded nor followed by an ASCII letter or digit. `N` counts from 1 per mask and per
recording, in order of first appearance (object keys before their values); a short uuid takes its uuid's `N`. A
time's `N` is the rank of its instant, earliest first, a time without a zone read as UTC; `FORM` is `iso-z`,
`iso-offset`, `iso-naive`, `space-z`, `space-offset` or `space-naive`. One raw value gets one placeholder
everywhere: as a value, inside a longer string, or as a key. Masking that would merge two keys of one object fails.

A value that varies and no mask covers gets a new, narrow, named mask, by a pull request that says why; an existing
mask is never widened for it. Why `heartbeat`, `lane-time` and the last five exist:

- `heartbeat`: a live lease's heartbeat moves every 5 seconds, so where it lands among the run's times depends on
  timing; masked first, it takes no time rank and shifts no other.
- `lane-time`: `time` numbers instants by rank across the whole recording; when two lanes run at once their instants
  interleave differently on each pass, so every rank after the first cross-lane step would shift. The orders that are
  real are kept as the lane form's properties, computed from the raw times before masking (see Order between
  processes).
- `limit-reset-day`, `limit-reset-clock`: a usage-limit line names a reset relative to the moment it is recorded (three
  days on; the next minute).
- `limit-away`: `am` says how far the reset is, to a tenth of an hour, from its own clock.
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

`wiring_usage_limit_waited` waits out a real reset (the next minute plus `am`'s 60 s margin), so each of its passes
takes one to two and a half minutes.

## Order between processes

Every case but one waits for each step before the next: a command's exit, a file the stand-in writes (a held phase's
marker), a status read that `wait_until` polls, or a line a follower prints. No case sleeps to order anything.

`feed_snapshot_race` is the one that races, as `am`'s own test does: it takes a snapshot (`am runs --all-projects`)
and starts a follower from its `as_of_seq` while a write runs in the background. Where that snapshot lands, which runs
it lists and what its follower reads depend on timing, not on `am`. So the recording keeps neither that snapshot nor
that follower's lines: `commands` holds the two writes, the snapshot taken after the write and the final one-shot
`am watch --all`; `streams` holds the follower started after the write; `runs` holds both writes' runs. The contract
is kept instead as `observed.properties`, for each snapshot, every one of `feed_contract.RACE_PROPERTIES` computed from
the raw reads: `cursor_within_bounds`, `listing_matches_cursor`, `hello_agrees`, `feed_is_the_rest`, `partition` and
`since_seq_agrees`, each `true` in a passing recording. A replay that breaks the contract shows a `false`; a timing
difference shows nothing. A difference the two-pass check still finds there is reported, never masked.

## The test map

`TEST_MAP.md` has one section per `am` test file and one row per test function (one per case for a table test): the
`am` test, the scenario that proves it or `not recorded`, and what in the recording proves it or why not. A test left
unrecorded because it cannot pass by command or only `am`'s private tables could answer it also has its entry in
`NOT_RECORDED.md`. A later card appends its files as new sections in the same shape; `test_recordings.py` checks the
rows of the files it knows and that every recording but `one_card_run` is named in the map.

## NOT_RECORDED.md

A scenario that cannot be made to pass against `am`, or whose check only `am`'s private tables could answer, is not
recorded. It gets one entry in `NOT_RECORDED.md` instead:

```
## <scenario name>

What fails, and why.
```

The file exists only when it has an entry. An entry's name is the scenario's, never one that is also recorded.
