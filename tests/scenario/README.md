# Scenarios

What `am` does on a whole run, recorded so `unlit` can be held to it.

- `fake_claude.py`: the scripted stand-in for `claude`, carried from `am`.
- `sandbox.py`: a sandbox, a git repository that is a `brd` board, with private data folders and the stand-in first on
  `PATH`.
- `recording.py`: the recording format (`dump`, `load`, `problems`).
- `masking.py`: the masks applied to every recording before it is saved (`MASKS`, `mask`), and `as_unlit`.
- `recorder.py`: runs each scenario against the pinned `am` and writes its recording.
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
- `NOT_RECORDED.md`: what cannot be recorded, with the reason.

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
line.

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

Recordings are masked: they hold placeholders, not `am`'s ids, timestamps, temporary paths, pids or host names. After
milestone 0 a recording changes only by a pull request that says why.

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
| `temp-root` | the sandbox's temporary folder, as given and resolved, anywhere in a string | `<tmp>` |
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

A whole token is neither preceded nor followed by an ASCII letter or digit. `N` counts from 1 per mask and per
recording, in order of first appearance (object keys before their values); a short uuid takes its uuid's `N`. A
time's `N` is the rank of its instant, earliest first, a time without a zone read as UTC; `FORM` is `iso-z`,
`iso-offset`, `iso-naive`, `space-z`, `space-offset` or `space-naive`. One raw value gets one placeholder
everywhere: as a value, inside a longer string, or as a key. Masking that would merge two keys of one object fails.

A value that varies and no mask covers gets a new, narrow, named mask, by a pull request that says why; an existing
mask is never widened for it.

## `as_unlit`

`masking.as_unlit(value)` turns what `am` prints about itself into what `unlit` will print, in every string and key:
`am-key:` becomes `unlit-key:`; `AM_` at the start of a word and before an uppercase letter becomes `UNLIT_`; the
word `am` (not part of a longer word or of a name joined by `_` or `-`) becomes `unlit`. A whole recording keeps its
top-level `am` key and the pin's commit under it. It is never applied on save, so a recording says `am`; the replay
applies it when it compares `unlit` with a recording.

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

The file exists only when it has an entry.
