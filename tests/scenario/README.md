# Scenarios

What `am` does on a whole run, recorded so `unlit` can be held to it.

- `fake_claude.py`: the scripted stand-in for `claude`, carried from `am`.
- `sandbox.py`: a sandbox, a git repository that is a `brd` board, with private data folders and the stand-in first on
  `PATH`.
- `recording.py`: the recording format (`dump`, `load`, `problems`).
- `recorder.py`: runs each scenario against the pinned `am` and writes its recording.
- `recordings/`: one recording per scenario, committed.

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

Each scenario runs in a fresh temporary sandbox, which is removed afterwards. `am` runs as
`uv run --project $UNLIT_PIN_AM am ...` with the sandbox's data folders, so the maintainer's own `am` and boards are
never read or written. A scenario is written only when it passes its checks. A failing one is reported as
`<name>: <reason>`, and its old recording is left untouched.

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

Recordings hold raw values for now: ids, timestamps, `/tmp` paths, pids and host names stay as `am` printed them,
until masking lands. After milestone 0 a recording changes only by a pull request that says why.

## NOT_RECORDED.md

A scenario that cannot be made to pass against `am`, or whose check only `am`'s private tables could answer, is not
recorded. It gets one entry in `NOT_RECORDED.md` instead:

```
## <scenario name>

What fails, and why.
```

The file exists only when it has an entry.
